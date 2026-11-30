"""Synthetic checks for M2, personal stress (no real data)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import features as F
import phase7_stress as S
from evaluate_v2 import TIME, fit, mixed_logits
from simulate_wp_b0 import chronological, quantized, rank_rows, sample
from test_phase7_common import synthetic_table


def scored_person(seed=0):
    """One synthetic person with the columns `score` reads."""
    table = synthetic_table(people=1, seed=seed)
    rng = np.random.default_rng(seed)
    for z in ("z_E", "z_V", "z_S"):
        table[z] = rng.normal(0, .5, len(table))
    table["stress_rank"] = rng.random(len(table))
    table["w1"], table["w2"] = .8, -.3
    person = table.sort_values("t", kind="stable")
    take = sample(F.local_minute(person.t.to_numpy()) // 1440, 2, np.random.default_rng(seed))
    return person, take


def stub_ranks(test, models, z_col, data=None):
    return 1 / (1 + np.exp(-test[z_col].to_numpy()))


class StressTests(unittest.TestCase):
    def test_candidates_have_one_value_per_sampled_answer(self):
        person, take = scored_person()
        out = S.score(person, take, 3)
        for name in ("label", "count", "a", "b", "c", "d", "b_switch", "c_switch", "d_switch"):
            self.assertEqual(len(out[name]), len(take), name)
        np.testing.assert_array_equal(out["a"], person.stress_rank.to_numpy()[take])
        early = out["count"] < 5
        self.assertTrue(early.any() and (~early).any())
        for name in ("b", "c", "d"):
            np.testing.assert_array_equal(out[name + "_switch"][early], out["a"][early])
            np.testing.assert_array_equal(out[name + "_switch"][~early], out[name][~early])

    def test_label_is_the_past_only_stress_label_for_all_candidates(self):
        person, take = scored_person(1)
        t = person.t.to_numpy()[take]
        for levels in (3, 7):
            stress = person.stress.to_numpy()[take]
            stress = quantized(stress) if levels == 3 else stress
            label, logit, _ = chronological(t, stress, person.z_S.to_numpy()[take], S.TAU_S, S.DECAY)
            out = S.score(person, take, levels)
            np.testing.assert_array_equal(out["label"], label)
            np.testing.assert_allclose(out["c"], 1 / (1 + np.exp(-logit)))

    def test_b_is_one_minus_the_personal_valence_probability(self):
        person, take = scored_person(2)
        valence = quantized(person.valence.to_numpy()[take])
        _, logit, _ = chronological(person.t.to_numpy()[take], valence, person.z_V.to_numpy()[take],
                                    S.TAU_V, S.DECAY)
        np.testing.assert_allclose(S.score(person, take, 3)["b"], 1 - 1 / (1 + np.exp(-logit)))

    def test_d_has_no_intercept(self):
        rng = np.random.default_rng(4)
        x = rng.normal(size=(20000, 2))
        label = (rng.random(20000) < 1 / (1 + np.exp(-(1.0 * x[:, 0] - .5 * x[:, 1])))).astype(float)
        label[:50] = np.nan
        rows = pd.DataFrame({"x_V": x[:, 0], "x_E": x[:, 1], "label": label})
        weights = S.fit_weights(rows)
        self.assertEqual(weights.shape, (2,))
        np.testing.assert_allclose(weights, [1.0, -.5], atol=.08)
        # Without intercept, neutral inputs give exactly 1/2, whatever the weights.
        self.assertEqual(S.candidate_d(0., 0., weights), .5)
        # An all-positive label cannot be absorbed by an intercept: the weights must carry it.
        biased = rows.assign(label=(rng.random(20000) < .8).astype(float), x_V=0., x_E=0.)
        self.assertAlmostEqual(S.candidate_d(0., 0., S.fit_weights(biased)), .5)

    def test_decision_follows_the_preference_and_flags_c_alone(self):
        crit = lambda *names: {n: {"passed": n in names} for n in ("b", "c", "d")}
        self.assertEqual(S.decide(crit("b", "c", "d"))["adopted"], "b")
        self.assertEqual(S.decide(crit("c", "d"))["adopted"], "d")
        alone = S.decide(crit("c"))
        self.assertIsNone(alone["adopted"])
        self.assertTrue(alone["only_c_passed_ask_owner"])
        self.assertEqual(S.decide(crit())["passed"], [])
        self.assertFalse(S.decide(crit("b", "c"))["only_c_passed_ask_owner"])

    def test_summary_measures_deltas_against_a_on_days_4_to_14(self):
        rng = np.random.default_rng(5)
        n = 400
        label = rng.integers(0, 2, n).astype(float)
        rows = pd.DataFrame({"fold": np.repeat([1, 2, 3, 4, 5], n // 5), "day": rng.integers(1, 20, n),
                             "label": label, "a": rng.random(n), "b": label + rng.random(n) * .1,
                             "c": rng.random(n), "d": 1 - label})
        summary = S.summarize(rows, {name: name for name in S.CANDIDATES})
        crit = summary["criteria"]
        self.assertTrue(crit["b"]["passed"])
        self.assertFalse(crit["c"]["passed"] or crit["d"]["passed"])
        part = rows[rows.day.between(4, 14) & (rows.fold == 2)]
        from sklearn.metrics import roc_auc_score
        expected = roc_auc_score(part.label, part.b) - roc_auc_score(part.label, part.a)
        self.assertAlmostEqual(crit["b"]["deltas"][2], expected)
        self.assertEqual(S.decide(crit)["adopted"], "b")
        self.assertEqual(set(summary["by_bin"]["4–14"]), {"n", "a", "b", "c", "d"})

    def test_weights_of_d_never_see_the_evaluated_people(self):
        table = synthetic_table()
        seen = []
        real = S.fit_weights

        def spy(rows):
            seen.append(set(rows.participant))
            return real(rows)

        with patch.object(S, "fit_weights", spy), patch.object(S, "person_ranks", stub_ranks):
            rows, weights = S.simulate(table, 3)
        self.assertEqual(len(seen), 5)
        self.assertEqual(len(weights), 5)
        everyone = set(table.participant)
        for fold, fitted in enumerate(seen, start=1):
            evaluated = set(rows[rows.fold == fold].participant)
            self.assertTrue(evaluated)
            self.assertFalse(fitted & evaluated)
            self.assertEqual(fitted | evaluated, everyone)
        for name in S.CANDIDATES:
            self.assertTrue(rows[name].between(0, 1).all(), name)

    def test_person_ranks_follow_rank_rows_whatever_the_row_order(self):
        table = synthetic_table(people=2, seed=11)
        train = synthetic_table(people=4, seed=12)
        models = fit(train, F.FEATURES_V2, "stress"), fit(train, TIME, "stress")
        table["z_S"] = mixed_logits(*models, table, F.FEATURES_V2)
        rng = np.random.default_rng(13)
        minutes = np.arange(table.t.min() - 16 * F.DAY_MS, table.t.max(), F.MIN_MS)
        hr = pd.DataFrame({"timestamp": minutes, "value": 65 + 10 * np.sin(minutes / 3.6e6)
                           + rng.normal(0, 3, len(minutes))})
        steps = pd.DataFrame({"timestamp": minutes, "value": rng.integers(0, 40, len(minutes))})
        shuffled = table.sample(frac=1, random_state=3)
        with patch("simulate_wp_b0.read_participant", return_value=(hr, steps)):
            ranks = pd.Series(S.person_ranks(shuffled, models, "z_S"), index=shuffled.index)
            for _, person in table.groupby("participant"):
                person = person.sort_values("t", kind="stable")
                renamed = person.assign(energy_z=person.z_S,
                                        time_z=models[1].decision_function(person[list(TIME)].to_numpy()))
                expected = [r for r, _ in rank_rows(renamed, Path("unused"), models, F.FEATURES_V2)]
                np.testing.assert_array_equal(ranks[person.index].to_numpy(), expected)
        # The grid was used (not the raw-probability fallback) for most answers.
        raw = 1 / (1 + np.exp(-table.z_S.to_numpy()))
        self.assertGreater(np.mean(ranks[table.index].to_numpy() != raw), .5)

    def test_d3_check_scores_a_and_c_with_models_without_d3(self):
        d12, d3 = synthetic_table(people=8, seed=1), synthetic_table(people=3, seed=2)
        d3["participant"] = d3.participant.str.replace("D1_", "D3_")
        waves = {("D1", "D2"): d12, ("D3",): d3}
        with patch.object(S, "load_waves", side_effect=lambda folder, w: waves[tuple(w)]), \
                patch.object(S, "person_ranks", stub_ranks):
            proof = S.confirm_d3(Path("unused"), Path("unused"))
        self.assertEqual(proof["participants"], 3)
        auroc = proof["auroc_days_4_14"]
        self.assertAlmostEqual(proof["delta_c"], auroc["c"] - auroc["a"])
        self.assertAlmostEqual(proof["delta_c_switch"], auroc["c_switch"] - auroc["a"])
        self.assertNotIn("D3_P", str(proof))             # aggregates only


if __name__ == "__main__":
    unittest.main()
