"""Synthetic checks for the E1 and E2 report figures (no real data)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import features as F
import phase7_explain as E
from export import predict


def synthetic_params(seed=0, features=F.FEATURES_V2):
    """A made-up model_params block (same fields as the exported one)."""
    rng = np.random.default_rng(seed)
    n = len(features)
    return {"features": list(features), "medians": rng.normal(size=n).tolist(),
            "means": rng.normal(size=n).tolist(), "scales": rng.uniform(.5, 2, n).tolist(),
            "coefficients": rng.normal(0, .3, n).tolist(), "intercept": float(rng.normal(0, .3))}


def logit_of(probability):
    return np.log(probability) - np.log1p(-probability)


def at(hour):
    """A UTC timestamp (ms) at `hour` local time (KST) on some day."""
    return int(20_000 * F.DAY_MS + hour * 3_600_000 - F.KST_MS)


class ContributionTests(unittest.TestCase):
    def test_contributions_and_intercept_give_the_exported_logit(self):
        rng = np.random.default_rng(1)
        for seed in range(5):
            params = synthetic_params(seed)
            for _ in range(20):
                row = rng.normal(size=17)
                row[rng.random(17) < .3] = np.nan
                self.assertAlmostEqual(params["intercept"] + E.contributions(params, row).sum(),
                                       logit_of(predict(params, row)), delta=1e-12)
                self.assertAlmostEqual(E.logit(params, row), logit_of(predict(params, row)), delta=1e-12)

    def test_an_unknown_input_contributes_the_term_of_its_median(self):
        params = synthetic_params(2)
        row = np.random.default_rng(2).normal(size=17)
        row[5] = np.nan
        j = 5
        expected = params["coefficients"][j] * (params["medians"][j] - params["means"][j]) / params["scales"][j]
        self.assertEqual(E.contributions(params, row)[j], expected)
        row[5] = params["medians"][j]
        np.testing.assert_array_equal(E.contributions(params, row), E.contributions(params, np.where(
            np.arange(17) == j, np.nan, row)))

    def test_groups_hold_the_17_features_once(self):
        grouped = [feature for _, members in E.GROUPS for feature, _ in members]
        self.assertEqual(sorted(grouped), sorted(F.FEATURES_V2))
        self.assertEqual(len(grouped), len(set(grouped)))

    def test_curves_set_only_their_inputs(self):
        params = synthetic_params(3)
        clock_only = synthetic_params(4, F.FEATURES[:3])
        # The clock-only curve is the exported prediction of (hour_sin, hour_cos, weekend = 0).
        for hour in (0., 7.5, 15., 23.):
            row = [np.sin(2 * np.pi * hour / 24), np.cos(2 * np.pi * hour / 24), 0.]
            self.assertAlmostEqual(E.hour_curve(clock_only, [hour])[0], predict(clock_only, row), places=14)
        # Other inputs sit at their mean: they contribute 0.
        terms = E.contributions(params, E.row_at_means(params, **E.clock(15.), raw_hr_30=90, raw_hr_60=90))
        moved = {"hour_sin", "hour_cos", "weekend", "raw_hr_30", "raw_hr_60"}
        for name, term in zip(params["features"], terms):
            if name not in moved:
                self.assertEqual(term, 0.)
        self.assertAlmostEqual(E.heart_rate_curve(params, [90])[0], E.sigmoid(params["intercept"] + terms.sum()))
        # The clock matches features.time_features at a weekday 15:00.
        reference = F.time_features(np.array([at(15)]))
        for name in ("hour_sin", "hour_cos"):
            self.assertAlmostEqual(E.clock(15.)[name], reference[name][0])


class RhythmTests(unittest.TestCase):
    def test_per_person_offsets_then_spread_across_people_with_gaps(self):
        rows = []
        for i in range(12):
            # Everyone: 10:00 -> i + 1, twice at 14:00 -> i - 1 and i + 1 (mean i); overall mean = i.
            rows += [(f"P{i}", at(10), i + 1), (f"P{i}", at(14), i - 1), (f"P{i}", at(14), i + 1)]
            if i < 3:
                rows.append((f"P{i}", at(21.5), i))          # 21:00: only 3 people
        table = pd.DataFrame(rows, columns=["participant", "t", "arousal"])
        rhythm = E.energy_rhythm(table)
        by_hour = {row["hour"]: row for row in rhythm}
        self.assertEqual(len(rhythm), 24)
        self.assertEqual(by_hour[21]["participants"], 3)
        self.assertIsNone(by_hour[21]["mean"])                  # a gap, not 0
        self.assertIsNone(by_hour[21]["answers"])
        self.assertIsNone(by_hour[3]["mean"])
        self.assertEqual(by_hour[3]["participants"], 0)
        self.assertEqual(by_hour[14]["participants"], 12)       # one value per person, not per answer
        self.assertEqual(by_hour[14]["answers"], 24)
        # Offsets: person i (no 21:00 answer) has mean (i+1 + i-1 + i+1)/3 = i + 1/3, so 10:00 -> 2/3,
        # 14:00 -> -1/3; persons 0-2 have mean i + 1/4.
        offsets_10 = np.r_[[3 / 4] * 3, [2 / 3] * 9]
        self.assertAlmostEqual(by_hour[10]["mean"], offsets_10.mean())
        self.assertAlmostEqual(by_hour[10]["q25"], np.percentile(offsets_10, 25))
        self.assertAlmostEqual(by_hour[10]["q75"], np.percentile(offsets_10, 75))
        self.assertAlmostEqual(by_hour[14]["mean"], np.r_[[-1 / 4] * 3, [-1 / 3] * 9].mean())


if __name__ == "__main__":
    unittest.main()
