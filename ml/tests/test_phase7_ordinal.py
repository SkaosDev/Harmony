"""Synthetic checks for the M6 ordinal personal layer (no real data)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.optimize import check_grad, minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))      # test_phase7_common, as ml.tests.*
import features as F                                             # noqa: E402
import phase7_ordinal as O                                       # noqa: E402
from simulate_wp_b0 import chronological, sample                 # noqa: E402
from test_phase7_common import synthetic_table                   # noqa: E402

LEVELS = O.LEVELS["7"]
THETA = np.array([-2.5, -1.4, -.5, .4, 1.3, 2.6])


def draw(rng, theta, gamma, z, b=0.):
    """Answers on -3..3 from the cumulative logit."""
    p = O.category_probabilities(theta, gamma * z + b)
    return LEVELS[(rng.random(len(z))[:, None] > np.cumsum(p, axis=1)).sum(axis=1)]


class CumulativeModelTests(unittest.TestCase):
    def test_thresholds_increase_and_are_recovered(self):
        rng = np.random.default_rng(0)
        z = rng.normal(0, 1, 20_000)
        theta, gamma = O.fit_cumulative(z, draw(rng, THETA, 1.2, z), LEVELS)
        self.assertTrue(np.all(np.diff(theta) > 0))
        np.testing.assert_allclose(theta, THETA, atol=.08)
        self.assertAlmostEqual(gamma, 1.2, delta=.05)
        # Increasing whatever the parameters, and the analytic gradient matches the numerical one.
        self.assertTrue(np.all(np.diff(O.cut_points(rng.normal(0, 3, 6))) > 0))
        k = np.searchsorted(LEVELS, draw(rng, THETA, 1.2, z[:500]))
        params = np.r_[-1., np.log(np.full(5, .7)), .5]
        error = check_grad(lambda x: O.negative_log_likelihood(x, z[:500], k)[0],
                           lambda x: O.negative_log_likelihood(x, z[:500], k)[1], params)
        self.assertLess(error, 1e-3)

    def test_empty_middle_levels_keep_thresholds_increasing(self):
        rng = np.random.default_rng(4)
        z = rng.normal(0, 1, 3000)
        answers = draw(rng, THETA, 1., z)
        answers[answers == 1] = 2
        theta, _ = O.fit_cumulative(z, answers, LEVELS)
        self.assertTrue(np.all(np.diff(theta) > 0))


class OffsetTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(1)
        self.times = np.sort(rng.integers(0, 12 * 24, 25)).astype(np.int64) * 3_600_000
        self.z = rng.normal(0, .6, 25)
        self.answers = draw(rng, THETA, 1., self.z, b=1.)

    def test_no_past_answers_gives_b_zero(self):
        b = O.ordinal_offsets(self.times, self.answers, self.z, THETA, 1., LEVELS)
        self.assertEqual(b[0], 0.)
        # Only later answers or answers older than 14 days: b = 0 too.
        times = np.array([0, 15 * F.DAY_MS, 15 * F.DAY_MS + 1], dtype=np.int64)
        b = O.ordinal_offsets(times[::-1], np.array([3, 3, 3]), np.zeros(3), THETA, 1., LEVELS)
        self.assertEqual(b[2], 0.)
        self.assertNotEqual(b[0], 0.)

    def test_newton_reaches_the_optimum_of_the_penalized_objective(self):
        b = O.ordinal_offsets(self.times, self.answers, self.z, THETA, 1.1, LEVELS)
        for i in (8, 16, 24):
            best = minimize_scalar(O.penalized_objective, bracket=(-3, 3), tol=1e-12,
                                   args=(self.times, self.answers, self.z, self.times[i], THETA, 1.1, LEVELS))
            self.assertAlmostEqual(b[i], best.x, places=6)
        # The same for answers all at the top level, the hardest case for Newton.
        top = np.full(25, 3)
        b = O.ordinal_offsets(self.times, top, self.z, THETA, 1.1, LEVELS)
        best = minimize_scalar(O.penalized_objective, bracket=(-3, 3), tol=1e-12,
                               args=(self.times, top, self.z, self.times[24], THETA, 1.1, LEVELS))
        self.assertAlmostEqual(b[24], best.x, places=6)

    def test_above_the_mean_is_a_probability_monotone_in_b(self):
        bs = np.linspace(-6, 6, 61)
        for m in (-3, -1.4, 0, .5, 2.99, 3):
            p = O.above(THETA, 1., LEVELS, .3, bs, m)
            self.assertTrue(np.all((p >= 0) & (p <= 1)))
            self.assertTrue(np.all(np.diff(p) >= 0))
        self.assertTrue(np.all(np.diff(O.above(THETA, 1., LEVELS, .3, bs, 0.)) > 0))
        # Y > m means Y >= floor(m) + 1: the sum of the probabilities of those levels.
        p = O.category_probabilities(THETA, .3 + .7)
        self.assertAlmostEqual(float(O.above(THETA, 1., LEVELS, .3, .7, .5)), p[4:].sum())
        self.assertAlmostEqual(float(O.above(THETA, 1., LEVELS, .3, .7, -1.)), p[3:].sum())
        self.assertEqual(float(O.above(THETA, 1., LEVELS, .3, .7, 3.)), 0.)
        # Three levels: above a mean of -0.4 means 0 or +2.
        theta3 = np.array([-1., 1.])
        p3 = O.category_probabilities(theta3, .2)
        self.assertAlmostEqual(float(O.above(theta3, 1., O.LEVELS["3"], .2, 0., -.4)), p3[1:].sum())


class SimulationTests(unittest.TestCase):
    def test_people_apart_and_the_label_of_the_binary_layer(self):
        table = synthetic_table()
        seen = []
        original = O.cross_fitted

        def recording(train):
            seen.append(set(train.participant))
            return original(train)

        with patch.object(O, "cross_fitted", recording):
            rows, fitted = O.simulate(table)
        self.assertEqual(len(seen), 5)
        self.assertEqual(rows.groupby("participant").fold.nunique().max(), 1)
        for fold, people in enumerate(seen, start=1):
            self.assertFalse(people & set(rows.loc[rows.fold == fold, "participant"]))
        for models in fitted:
            for series, (theta, _) in models.items():
                self.assertEqual(len(theta), len(O.LEVELS[series]) - 1)
                self.assertTrue(np.all(np.diff(theta) > 0))
        # A prediction exactly where the binary layer has its past-only label.
        for series in O.SERIES:
            np.testing.assert_array_equal(rows[f"ordinal{series}"].isna(), rows[f"label{series}"].isna())
        result = O.summarize(rows, fitted)
        self.assertEqual(len(result["series"]["7"]["criterion"]["deltas"]), 5)
        self.assertEqual(np.array(result["series"]["7"]["confusion"]["counts"]).sum(),
                         int(rows.label7.notna().sum()))

    def test_score_matches_chronological_for_the_binary_reference(self):
        person = synthetic_table(people=1)
        person["z"] = np.random.default_rng(3).normal(0, .5, len(person))
        take = sample(F.local_minute(person.t.to_numpy()) // 1440, 2, np.random.default_rng(0))
        models = {"7": (THETA, 1.), "3": (np.array([-1., 1.]), 1.)}
        columns = O.score_person(person, take, models)
        answers = person.arousal.to_numpy()[take]
        label, binary, _ = chronological(person.t.to_numpy()[take], answers, person.z.to_numpy()[take], 2., 2.)
        np.testing.assert_array_equal(columns["binary7"], binary)
        np.testing.assert_array_equal(np.isnan(columns["label7"]), np.isnan(label))
        known = np.isfinite(columns["ordinal7"])
        self.assertTrue(np.all((columns["ordinal7"][known] >= 0) & (columns["ordinal7"][known] <= 1)))


if __name__ == "__main__":
    unittest.main()
