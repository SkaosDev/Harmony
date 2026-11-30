"""Synthetic checks for the M3 recent-state term (no real data)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))      # test_phase7_common, as ml.tests.*
import features as F                                             # noqa: E402
import phase7_recent as R                                        # noqa: E402
from simulate_wp_b0 import chronological, sample                 # noqa: E402
from test_phase7_common import synthetic_table                   # noqa: E402

HOUR = R.HOUR_MS


def hours(*values):
    return np.array([int(v * HOUR) for v in values], dtype=np.int64)


class RecentStateTests(unittest.TestCase):
    def test_no_term_without_five_earlier_answers(self):
        times = hours(0, 5, 10, 15, 20, 25)
        answers = np.array([2, 0, -2, 0, 2, 0])
        d, dt = R.recent_state(times, answers)
        self.assertTrue(np.all(np.isnan(d[:5])) and np.all(np.isnan(dt[:5])))
        self.assertTrue(np.isfinite(d[5]))
        np.testing.assert_array_equal(R.term(d, dt, 3., .5)[:5], 0.)
        # Answers older than 14 days do not count towards the five.
        old = hours(0, 1, 2, 3, 24 * 14 + 2.5)
        d, _ = R.recent_state(np.r_[old[:4], hours(24 * 14 + 2), old[4:]], np.array([1, 1, 1, 1, 1, 1]))
        self.assertTrue(np.isnan(d[-1]))

    def test_values_of_d_and_dt(self):
        times = hours(0, 2, 4, 6, 8, 11)
        answers = np.array([0, 0, 2, 0, -2, 1])
        d, dt = R.recent_state(times, answers)
        self.assertAlmostEqual(d[5], -2 - 0.0)            # last earlier answer -2, mean of five = 0
        self.assertAlmostEqual(dt[5], 3.0)

    def test_term_uses_only_answers_strictly_before_t(self):
        rng = np.random.default_rng(1)
        times = np.sort(rng.integers(0, 10 * 24, 30)).astype(np.int64) * HOUR
        times[20] = times[19]                              # an answer at the same moment as t
        answers = rng.integers(-3, 4, 30)
        d, dt = R.recent_state(times, answers)
        i = 19
        changed = answers.copy()
        changed[i:] = rng.integers(-3, 4, 30 - i) + 7      # t itself, the same moment and later
        d2, dt2 = R.recent_state(times, changed)
        np.testing.assert_array_equal(d[:i + 1], d2[:i + 1])
        np.testing.assert_array_equal(dt[:i + 1], dt2[:i + 1])
        self.assertGreater(dt[i], 0)
        # The hours since the last answer do not depend on the order of the rows.
        order = rng.permutation(30)
        _, dt3 = R.recent_state(times[order], answers[order])
        np.testing.assert_allclose(dt3, dt[order])

    def test_decay(self):
        d, dt = np.array([1.5, -2., np.nan]), np.array([0., 3., np.nan])
        np.testing.assert_allclose(R.term(d, dt, 3., .2), [.2 * 1.5, .2 * -2. * np.exp(-1), 0.])
        values = R.term(np.ones(6), np.array([0, .5, 1, 3, 6, 24.]), 1., .3)
        self.assertTrue(np.all(np.diff(values) < 0))
        self.assertAlmostEqual(values[0], .3)

    def test_beta_zero_equals_the_baseline_exactly(self):
        table = synthetic_table(people=1)
        person = table.assign(z=np.random.default_rng(2).normal(0, .7, len(table)))
        days = F.local_minute(person.t.to_numpy()) // 1440
        take = sample(days, 2, np.random.default_rng(0))
        columns = R.score(person, take)
        for series in R.SERIES:
            for h in R.HOURS:
                np.testing.assert_array_equal(columns[R.column(series, (h, 0.))], columns[f"s{series}:base"])
            answers = R.SERIES[series](person.arousal.to_numpy()[take])
            label, adjusted, _ = chronological(person.t.to_numpy()[take], answers, person.z.to_numpy()[take],
                                               2., 2.)
            np.testing.assert_array_equal(columns[f"s{series}:base"], adjusted)
            np.testing.assert_array_equal(np.isnan(columns[f"label{series}"]), np.isnan(label))
        # A non-zero beta changes some labelled answers.
        labelled = np.isfinite(columns["label3"])
        self.assertTrue(np.any(columns[R.column("3", (6., .5))][labelled] != columns["s3:base"][labelled]))

    def test_ties_prefer_smaller_beta_then_smaller_h(self):
        losses = {pair: (10., 5) for pair in R.PAIRS}
        self.assertEqual(R.choose(losses), (1., 0.))
        losses.update({(6., .1): (9., 5), (3., .1): (9., 5), (1., .3): (9., 5)})
        self.assertEqual(R.choose(losses), (3., .1))


class NestedSelectionTests(unittest.TestCase):
    def test_nested_selection_never_uses_outer_people(self):
        table = synthetic_table()
        seen = []
        original = R.inner_losses

        def recording(train, seeds=R.SEEDS):
            seen.append(set(train.participant))
            return original(train, seeds)

        with patch.object(R, "inner_losses", recording):
            rows, selections = R.simulate(table)
        self.assertEqual(len(seen), 5)
        everyone = set(table.participant)
        for fold, people in enumerate(seen, start=1):
            outer = set(rows.loc[rows.fold == fold, "participant"])
            self.assertFalse(people & outer)
            self.assertEqual(people | outer, everyone)
        # Changing the answers of the outer people of fold 1 leaves fold 1's selection unchanged.
        outer = set(rows.loc[rows.fold == 1, "participant"])
        changed = table.copy()
        mask = changed.participant.isin(outer)
        changed.loc[mask, "arousal"] = -changed.loc[mask, "arousal"]
        _, again = R.simulate(changed)
        self.assertEqual(again[0], selections[0])
        result = R.summarize(rows, selections)
        self.assertEqual(sorted(result["series"]), ["3", "7"])
        self.assertEqual(len(result["series"]["3"]["criterion"]["deltas"]), 5)


if __name__ == "__main__":
    unittest.main()
