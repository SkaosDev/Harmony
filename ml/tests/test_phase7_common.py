"""Synthetic checks for the shared Phase 7 simulation pieces (no real data)."""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import features as F
import phase7_common as P
from personal_layer import Observation, estimate, past_label, posterior_variance
from simulate_wp_b0 import chronological


def synthetic_table(people=10, days=16, per_day=5, seed=7):
    """Random features and 7-point energy, pleasantness and stress answers; no real person."""
    rng = np.random.default_rng(seed)
    n = days * per_day
    frames = []
    for i in range(people):
        table = pd.DataFrame(rng.normal(size=(n, 17)), columns=F.FEATURES_V2)
        table["participant"] = f"D1_P{i:02d}"
        table["t"] = (np.repeat(np.arange(days), per_day) * F.DAY_MS
                      + np.tile(np.arange(per_day), days) * 2 * 3600 * 1000 + 9 * 3600 * 1000 - F.KST_MS)
        for target in ("arousal", "valence", "stress"):
            table[target] = rng.integers(-3, 4, n)
            table[target + "_high"] = (table[target] > table[target].mean()).astype(int)
        table.loc[rng.random(n) < .2, "raw_hr_30"] = np.nan
        frames.append(table)
    return pd.concat(frames, ignore_index=True)


def energy_prepare(train, test):
    test["z"], _ = P.common_logits(train, test, "arousal")
    return test


def energy_score(person, take):
    answers = P.quantized(person.arousal.to_numpy()[take])
    label, logit, count = chronological(person.t.to_numpy()[take], answers,
                                        person.z.to_numpy()[take], P.TAU_E, P.DECAY)
    return {"label": label, "common": person.z.to_numpy()[take], "personal": logit, "count": count}


class Phase7CommonTests(unittest.TestCase):
    def test_laplace_variant_matches_chronological_and_the_scalar_layer(self):
        rng = np.random.default_rng(3)
        start = datetime(2026, 11, 1, 9)
        moments = [start + timedelta(hours=float(h)) for h in np.sort(rng.uniform(0, 24 * 12, 30))]
        times = np.array([int(m.timestamp() * 1000) for m in moments])
        answers = rng.integers(-3, 4, len(times))
        z = rng.normal(0, .5, len(times))
        label, logit, count, variance = P.chronological_laplace(times, answers, z, 2., 2.)
        ref_label, ref_logit, ref_count = chronological(times, answers, z, 2., 2.)
        np.testing.assert_array_equal(np.isnan(label), np.isnan(ref_label))
        np.testing.assert_allclose(logit, ref_logit, atol=0)
        np.testing.assert_array_equal(count, ref_count)
        self.assertTrue(np.all(variance > 0) and np.all(variance <= 4.))
        # Without any labelled past answer, b = 0 and the variance is the prior's, tau^2.
        self.assertAlmostEqual(variance[0], 4.)
        # The scalar layer gives the same offset at a time with labelled answers.
        observations = []
        for moment, value, zi in zip(moments, answers, z):
            observations.append(Observation(moment, int(value), float(zi), past_label(moment, int(value), observations)))
        index = len(moments) - 1
        offset, _, _ = estimate(moments[index], 0.0, observations[:index])
        self.assertAlmostEqual(logit[index] - z[index], offset, places=9)
        # And the same posterior variance (the app's, TODO 7.7).
        self.assertAlmostEqual(variance[index], posterior_variance(moments[index], offset, observations[:index]),
                               places=7)

    def test_run_keeps_people_apart_and_counts_days_from_the_first_answer(self):
        table = synthetic_table()
        rows = P.run(table, energy_prepare, energy_score)
        self.assertEqual(sorted(rows.fold.unique()), [1, 2, 3, 4, 5])
        self.assertEqual(rows.groupby("participant").fold.nunique().max(), 1)
        self.assertEqual(sorted(rows.seed.unique()), [0, 1, 2])
        self.assertEqual(rows.day.min(), 1)
        # Two answers a day for each person, seed and day.
        self.assertEqual(rows.groupby(["participant", "seed", "day"]).size().max(), 2)
        self.assertTrue(rows.label.isna().any() and rows.label.notna().any())

    def test_held_out_simulates_another_wave_with_models_of_the_first(self):
        train, test = synthetic_table(people=8, seed=1), synthetic_table(people=3, seed=2)
        test["participant"] = test.participant.str.replace("D1_", "D3_")
        rows = P.held_out(train, test, energy_prepare, energy_score)
        self.assertEqual(sorted(rows.participant.unique()), sorted(test.participant.unique()))
        self.assertEqual((set(rows.fold), sorted(rows.seed.unique()), rows.day.min()), ({0}, [0, 1, 2], 1))
        self.assertEqual(rows.groupby(["participant", "seed", "day"]).size().max(), 2)

    def test_common_logits_refuse_overlapping_people(self):
        table = synthetic_table(people=6)
        with self.assertRaises(ValueError):
            P.common_logits(table, table.iloc[:10], "arousal")

    def test_auroc_by_fold_and_by_bin(self):
        rows = pd.DataFrame({"fold": [1, 1, 1, 1, 2, 2, 2, 2], "day": [1, 2, 5, 6, 4, 5, 9, 20],
                             "label": [0, 1, 0, 1, 0, 1, 0, np.nan],
                             "s": [.1, .9, .2, .8, .9, .1, .5, .5]})
        self.assertEqual(P.auroc_by_fold(rows, "s"), {1: 1.0, 2: 0.0})
        self.assertEqual(P.auroc_by_fold(rows, "s", 4, 7), {1: 1.0, 2: 0.0})
        bins = P.auroc_by_bin(rows, ["s"])
        self.assertEqual(bins["all"]["n"], 7)
        self.assertEqual(bins["15+"]["n"], 0)
        self.assertTrue(np.isnan(bins["15+"]["s"]))

    def test_criterion(self):
        deltas = {1: .02, 2: .011, 3: .01, 4: .03, 5: -.005}
        self.assertTrue(P.criterion(deltas, .01, floor=-.01)["passed"])
        self.assertFalse(P.criterion(deltas, .01, floor=0)["passed"])
        self.assertFalse(P.criterion({**deltas, 4: 0}, .01)["passed"])
        self.assertEqual(P.criterion(deltas, .05)["folds_meeting"], 0)

    def test_log_loss_skips_unlabelled_answers(self):
        loss, n = P.log_loss([1, 0, np.nan], [0., 0., 5.])
        self.assertEqual(n, 2)
        self.assertAlmostEqual(loss, 2 * np.log(2))

    def test_proof_is_written_once_inside_data_and_only_after_the_computation(self):
        with tempfile.TemporaryDirectory(dir=P.DATA if P.DATA.exists() else None) as folder:
            with patch.object(P, "DATA", Path(folder)):
                path = Path(folder) / "results" / "phase7-test.json"
                with self.assertRaises(RuntimeError):
                    P.write_proof(path, lambda: (_ for _ in ()).throw(RuntimeError("boom")))
                self.assertFalse(path.exists())
                self.assertEqual(P.write_proof(path, lambda: {"d3": 1}), {"d3": 1})
                with self.assertRaises(FileExistsError):
                    P.write_proof(path, lambda: {"d3": 2})
                with self.assertRaises(ValueError):
                    P.write_proof(Path(tempfile.gettempdir()) / "outside.json", lambda: {})


if __name__ == "__main__":
    unittest.main()
