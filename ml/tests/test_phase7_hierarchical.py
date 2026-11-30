"""Synthetic checks for M5, the random-intercept logistic model (no real data)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase7_common as P
import phase7_hierarchical as H
from simulate_wp_b0 import chronological, quantized
from test_phase7_common import synthetic_table
from train import folds


def simulate(people, per_person, sigma, c, seed):
    """Answers of a known random-intercept model: z ~ N(0, 0.7^2), u_i ~ N(0, sigma^2)."""
    rng = np.random.default_rng(seed)
    group = np.repeat(np.arange(people), per_person)
    z = rng.normal(0, .7, len(group))
    u = rng.normal(0, sigma, people)
    y = (rng.random(len(group)) < P.sigmoid(z + c + u[group])).astype(float)
    return z, y, group, people


class LaplaceFitTests(unittest.TestCase):
    def test_recovers_a_known_sigma_and_intercept(self):
        for seed in (0, 1):
            result = H.fit(*simulate(300, 40, 1.0, -.3, seed))
            self.assertTrue(result["converged"])
            self.assertAlmostEqual(result["sigma"], 1.0, delta=.12)
            self.assertAlmostEqual(result["c"], -.3, delta=.12)
        self.assertLess(H.fit(*simulate(300, 40, 0., -.3, 0))["sigma"], .2)

    def test_laplace_is_close_to_gauss_hermite(self):
        data = simulate(30, 25, .8, -.2, 3)
        quadrature = H.gauss_hermite_loglik(-.2, .8, *data)
        # The quadrature itself has converged ...
        np.testing.assert_allclose(quadrature, H.gauss_hermite_loglik(-.2, .8, *data, nodes=200), atol=1e-8)
        # ... and Laplace is close to it, person by person and at the optimum.
        np.testing.assert_allclose(H.laplace_loglik(-.2, .8, *data), quadrature, atol=.01)
        laplace, exact = H.fit(*data), H.fit(*data, loglik=H.gauss_hermite_loglik)
        self.assertAlmostEqual(laplace["sigma"], exact["sigma"], delta=.01)
        self.assertAlmostEqual(laplace["c"], exact["c"], delta=.005)

    def test_modes_solve_the_posterior_equation(self):
        z, y, group, people = simulate(20, 15, 1.5, .4, 5)
        y[group == 0] = 1                        # a person who always answers "above": finite mode
        u, hessian, _ = H.person_modes(.4, 1.5, z, y, group, people)
        p = P.sigmoid(z + .4 + u[group])
        np.testing.assert_allclose(np.bincount(group, y - p, people), u / 1.5 ** 2, atol=1e-9)
        np.testing.assert_allclose(hessian, np.bincount(group, p * (1 - p), people) + 1 / 1.5 ** 2)
        self.assertTrue(np.isfinite(u[0]) and u[0] > 0)

    def test_icc(self):
        self.assertEqual(H.icc(0.), 0.)
        self.assertAlmostEqual(H.icc(np.pi / np.sqrt(3)), .5)


class DataTests(unittest.TestCase):
    def test_labels_are_the_past_labels_of_all_the_answers_in_any_row_order(self):
        table = synthetic_table(people=6)
        shuffled = table.sample(frac=1, random_state=0)
        labels = H.past_labels(shuffled, "arousal")
        for name, person in shuffled.assign(label=labels).groupby("participant"):
            person = person.sort_values("t", kind="stable")
            expected, _, _ = chronological(person.t.to_numpy(), quantized(person.arousal.to_numpy()),
                                           np.zeros(len(person)), 1., 2.)
            np.testing.assert_array_equal(person.label.to_numpy(), expected)
            self.assertTrue(np.isnan(person.label.to_numpy()[:5]).all())

    def test_held_out_logits_come_from_models_without_the_person(self):
        table = synthetic_table(people=10)
        z = H.held_out_logits(table, "valence")
        self.assertTrue(np.isfinite(z).all())
        for train, test in folds(table.participant):
            expected, _ = P.common_logits(table.iloc[train], table.iloc[test], "valence")
            np.testing.assert_allclose(z[test], expected)


class CriterionTests(unittest.TestCase):
    def test_decision_rule(self):
        self.assertTrue(H.decide({1: 0., 2: -.004, 3: -.012, 4: .01, 5: -.005})["passed"])
        self.assertFalse(H.decide({1: 0., 2: -.011, 3: -.012, 4: .02, 5: .01})["passed"])   # two folds below
        self.assertFalse(H.decide({1: -.006, 2: -.006, 3: -.006, 4: -.006, 5: -.006})["passed"])
        self.assertTrue(H.decide({1: -.004, 2: -.004, 3: -.004, 4: -.004, 5: -.004})["passed"])
        self.assertFalse(H.decide({1: np.nan, 2: 0., 3: 0., 4: 0., 5: 0.})["passed"])

    def test_criterion_runs_on_synthetic_people(self):
        table = H.with_labels(synthetic_table(people=10))
        result = H.criterion(table, "energy")
        self.assertEqual([fold["fold"] for fold in result["folds"]], [1, 2, 3, 4, 5])
        self.assertEqual(result["tuned_tau"], P.TAU_E)
        for fold in result["folds"]:
            self.assertEqual(fold["people"], 8)          # sigma from the training people only
            self.assertAlmostEqual(fold["delta"], fold["auroc_learned"] - fold["auroc_tuned"])
        self.assertIn("passed", result["decision"])

    def test_adopted_tau_only_after_a_pass(self):
        passed = {"criterion": {"pleasantness": {"tau_if_adopted": 1.3241, "decision": {"passed": True}}}}
        failed = {"criterion": {"energy": {"tau_if_adopted": 1.199, "decision": {"passed": False}}}}
        self.assertEqual(H.adopted_tau(passed, "pleasantness"), 1.32)
        self.assertIsNone(H.adopted_tau(failed, "energy"))

    def test_d3_check_uses_models_without_d3_and_compares_both_taus(self):
        d12, d3 = synthetic_table(people=8, seed=1), synthetic_table(people=4, seed=2)
        d3["participant"] = d3.participant.str.replace("D1_", "D3_")
        waves = {("D1", "D2"): d12, ("D3",): d3}
        with patch.object(P, "load_waves", side_effect=lambda folder, w: waves[tuple(w)]):
            proof = H.confirm_d3(Path("unused"), "pleasantness", 1.32)
        self.assertEqual((proof["participants"], proof["tau_learned"], proof["tau_tuned"]), (4, 1.32, P.TAU_V))
        self.assertAlmostEqual(proof["delta"], proof["auroc_learned"] - proof["auroc_tuned"])
        self.assertGreater(proof["labelled"], 0)
        self.assertNotIn("D3_P00", str(proof))           # aggregates only


if __name__ == "__main__":
    unittest.main()
