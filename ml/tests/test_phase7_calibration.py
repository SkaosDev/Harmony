"""Synthetic checks for M7, calibration and confidence (no real data)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import features as F
import phase7_calibration as C
import phase7_common as P
from simulate_wp_b0 import quantized, sample
from test_phase7_common import synthetic_table


def stub_ranks(test, models, z_col, data=None):
    return 1 / (1 + np.exp(-test[z_col].to_numpy()))


class CalibrationTests(unittest.TestCase):
    def test_moderation_shrinks_confidence_as_the_variance_grows(self):
        for p in (.1, .3, .8, .97):
            s = C.confidence(np.full(5, p), [0., .2, 1., 4., 16.])
            self.assertTrue(np.all(np.diff(s) < 0), p)
            self.assertTrue(np.all(s <= abs(p - .5) + 1e-12))
        np.testing.assert_allclose(C.confidence([.5, .5], [0., 9.]), 0., atol=1e-12)
        # The moderation never crosses 1/2: the side of the prediction is kept.
        low, high = C.moderated([.2, .8], [50., 50.])
        self.assertTrue(low < .5 < high)

    def test_zero_variance_keeps_the_probability(self):
        p = np.array([1e-9, .05, .3, .5, .77, 1.])
        np.testing.assert_allclose(C.moderated(p, 0.), np.clip(p, 1e-6, 1 - 1e-6), atol=1e-12)
        np.testing.assert_allclose(C.confidence(p, 0.), np.abs(np.clip(p, 1e-6, 1 - 1e-6) - .5), atol=1e-12)

    def test_score_uses_the_rank_then_the_personal_layer_with_its_variance(self):
        table = synthetic_table(people=1, seed=3)
        rng = np.random.default_rng(3)
        table["z"], table["e0"] = rng.normal(0, .5, len(table)), rng.random(len(table))
        person = table.sort_values("t", kind="stable")
        take = sample(F.local_minute(person.t.to_numpy()) // 1440, 2, np.random.default_rng(0))
        out = C.score(person, take, 3)
        label, logit, count, variance = P.chronological_laplace(
            person.t.to_numpy()[take], quantized(person.arousal.to_numpy()[take]), person.z.to_numpy()[take],
            P.TAU_E, P.DECAY)
        early = count < 5
        self.assertTrue(early.any() and (~early).any())
        np.testing.assert_array_equal(out["p"][early], person.e0.to_numpy()[take][early])
        np.testing.assert_array_equal(out["v"][early], 0.)
        np.testing.assert_allclose(out["p"][~early], 1 / (1 + np.exp(-logit[~early])))
        np.testing.assert_allclose(out["v"][~early], variance[~early])
        np.testing.assert_allclose(out["s"], C.confidence(out["p"], out["v"]))
        np.testing.assert_array_equal(out["label"], label)
        self.assertEqual({len(v) for v in out.values()}, {len(take)})

    def test_threshold_keeps_the_requested_coverage(self):
        s = np.arange(1000) / 1000
        rows = pd.DataFrame({"s": s, "label": np.arange(1000) % 2, "p": np.random.default_rng(1).random(1000)})
        for q in C.QS:
            _, share = C.covered(rows, C.threshold(s, q))
            self.assertAlmostEqual(share, q, delta=.002)

    def test_choose_prefers_the_best_covered_auroc_then_the_larger_coverage(self):
        rng = np.random.default_rng(2)
        n = 4000
        s = rng.random(n)
        label = rng.integers(0, 2, n).astype(float)
        # Confident answers are well ranked, unsure ones are noise: the smallest q wins.
        p = np.where(s > .35, label * .5 + rng.random(n) * .6, rng.random(n))
        rows = pd.DataFrame({"s": s, "label": label, "p": p})
        choice = C.choose(rows)
        self.assertEqual(choice["q"], .6)
        self.assertAlmostEqual(choice["threshold"], np.quantile(s, .4))
        # All coverages perfect: tie, the larger coverage is kept.
        self.assertEqual(C.choose(rows.assign(p=label))["q"], .9)
        # Unlabelled answers are ignored.
        with_nan = pd.concat([rows, rows.assign(label=np.nan, s=10.)], ignore_index=True)
        self.assertEqual(C.choose(with_nan)["threshold"], choice["threshold"])

    def test_ece_is_zero_when_calibrated_and_large_when_not(self):
        centres = (np.arange(10) + .5) / 10
        probability = np.repeat(centres, 20)
        label = np.concatenate([np.arange(20) < round(c * 20) for c in centres]).astype(float)
        result = C.reliability(probability, label)
        self.assertAlmostEqual(result["ece"], 0., places=12)
        self.assertEqual([b["n"] for b in result["bins"]], [20] * 10)
        self.assertAlmostEqual(C.reliability(np.full(50, .9), np.zeros(50))["ece"], .9)
        # A probability of exactly 1 falls in the last bin; empty bins stay empty.
        edge = C.reliability([1., 0.], [1., 0.])
        self.assertEqual((edge["bins"][9]["n"], edge["bins"][0]["n"], edge["bins"][5]["mean_p"]), (1, 1, None))

    def test_selective_curve_coverage_and_full_auroc(self):
        rng = np.random.default_rng(6)
        rows = pd.DataFrame({"s": rng.random(500), "label": rng.integers(0, 2, 500).astype(float),
                             "p": rng.random(500)})
        curve = C.selective_curve(rows, (.1, .5, 1.))
        self.assertAlmostEqual(curve[-1]["auroc"], roc_auc_score(rows.label, rows.p))
        top = rows.sort_values("s", ascending=False).iloc[:50]
        self.assertAlmostEqual(curve[0]["auroc"], roc_auc_score(top.label, top.p))
        self.assertEqual(curve[0]["s_min"], top.s.min())

    def test_thresholds_come_from_the_training_people_only(self):
        table = synthetic_table()
        seen = []
        real = C.choose

        def spy(rows):
            seen.append(set(rows.participant))
            return real(rows)

        with patch.object(C, "choose", spy), patch.object(C, "person_ranks", stub_ranks):
            rows, choices = C.conformal(table, 3)
        self.assertEqual(len(choices), 5)
        everyone = set(table.participant)
        for fold, fitted in enumerate(seen, start=1):
            evaluated = set(rows[rows.fold == fold].participant)
            self.assertFalse(fitted & evaluated)
            self.assertEqual(fitted | evaluated, everyone)
            self.assertEqual(rows[rows.fold == fold].threshold.unique().tolist(), [choices[fold - 1]["threshold"]])
        result = C.evaluate(rows, choices)
        labelled = rows[rows.label.notna()]
        kept = labelled.s >= labelled.threshold
        self.assertAlmostEqual(result["pooled"]["coverage"], kept.mean())
        self.assertAlmostEqual(result["pooled"]["gain"],
                               result["pooled"]["covered_auroc"] - result["pooled"]["full_auroc"])
        self.assertEqual(result["pooled"]["adopted"], result["pooled"]["gain"] >= C.GAIN)

    def test_app_threshold_only_after_adoption(self):
        result = {"main": {"app_threshold": {"threshold": 0.152427}}, "decision": {"adopted": True}}
        self.assertEqual(C.app_threshold(result), 0.1524)
        self.assertIsNone(C.app_threshold({**result, "decision": {"adopted": False}}))

    def test_d3_check_applies_the_app_threshold_to_the_new_wave(self):
        d12, d3 = synthetic_table(people=8, seed=1), synthetic_table(people=3, seed=2)
        d3["participant"] = d3.participant.str.replace("D1_", "D3_")
        waves = {("D1", "D2"): d12, ("D3",): d3}
        with patch.object(C, "load_waves", side_effect=lambda folder, w: waves[tuple(w)]), \
                patch.object(C, "person_ranks", stub_ranks):
            proof = C.confirm_d3(Path("unused"), Path("unused"), 0.15)
        self.assertEqual((proof["participants"], proof["threshold"]), (3, 0.15))
        self.assertTrue(0 < proof["coverage"] <= 1)
        self.assertAlmostEqual(proof["gain"], proof["covered_auroc"] - proof["full_auroc"])
        self.assertNotIn("D3_P", str(proof))             # aggregates only


if __name__ == "__main__":
    unittest.main()
