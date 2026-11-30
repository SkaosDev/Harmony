"""Synthetic checks for R1, the queue bandit regret simulation (no real data)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import phase7_bandit as B                                        # noqa: E402


class CurrentBanditPortTests(unittest.TestCase):
    def test_reward_as_in_the_swift_tests(self):
        # QueueBanditTests.rewardFollowsTheAnswerThenTheSkips
        self.assertEqual(B.reward(["skip", "finish", "fitYes"]), 1)
        self.assertEqual(B.reward(["finish", "finish", "fitNo"]), 0)
        self.assertEqual(B.reward(["skip", "finish", "finish", "skip"]), .5)
        self.assertAlmostEqual(B.reward(["skip", "finish", "like"]), .7, places=12)
        self.assertEqual(B.reward(["finish", "like", "like"]), 1)
        self.assertIsNone(B.reward(["like"]))
        self.assertIsNone(B.reward([]))

    def test_every_strategy_keeps_at_least_fifteen_percent(self):
        # QueueBanditTests.everyStrategyKeepsAtLeastFifteenPercent: S1 always fitted, the others never.
        history = [pair for _ in range(30) for pair in ((0, 1.), (1, 0.), (2, 0.))]
        alpha, beta = B.posteriors(history)
        np.testing.assert_array_equal(alpha, [31, 1, 1])
        np.testing.assert_array_equal(beta, [1, 31, 31])
        bandit = B.Current()
        bandit.alpha, bandit.beta = alpha, beta
        rng = np.random.default_rng(2026)
        chosen = np.bincount([bandit.choose(None, rng) for _ in range(20000)], minlength=3) / 20000
        self.assertTrue(np.all(chosen[1:] > .14), chosen)
        self.assertGreater(chosen[0], .65)
        for arm in range(3):
            self.assertGreaterEqual(bandit.probability(arm, rng), .15)
        self.assertGreater(bandit.probability(0, rng), .65)
        self.assertLess(bandit.probability(1, rng), .2)
        # No history: a third each.
        fresh = B.Current()
        self.assertAlmostEqual(fresh.probability(0, rng), 1 / 3, delta=.03)

    def test_update_is_alpha_plus_r_beta_plus_one_minus_r(self):
        bandit = B.Current()
        bandit.update(1, None, .3)
        bandit.update(1, None, 1.)
        np.testing.assert_allclose(bandit.alpha, [1, 2.3, 1])
        np.testing.assert_allclose(bandit.beta, [1, 1.7, 1])


class LinearThompsonTests(unittest.TestCase):
    def test_posterior_matches_the_closed_form(self):
        # One observation on the intercept only: mean r / (s2 + 1), variance s2 / (1 + s2).
        bandit = B.LinearThompson()
        bandit.update(2, [1., 0., 0., 0.], .5)
        mean, cov = bandit.posterior(2)
        s2 = .1 ** 2
        self.assertAlmostEqual(mean[0], .5 / (s2 + 1), places=12)
        self.assertAlmostEqual(cov[0, 0], s2 / (1 + s2), places=12)
        np.testing.assert_allclose(mean[1:], 0, atol=1e-15)
        np.testing.assert_allclose(np.diag(cov)[1:], 1, rtol=1e-12)
        # Several observations: A = I + X'X / s2, mean = A^-1 X'r / s2, untouched arms keep the prior.
        rng = np.random.default_rng(1)
        x = np.column_stack([np.ones(3), rng.random((3, 3))])
        r = rng.random(3)
        bandit = B.LinearThompson()
        for xi, ri in zip(x, r):
            bandit.update(0, xi, ri)
        precision = np.eye(4) + x.T @ x / s2
        expected_cov = np.linalg.inv(precision)
        mean, cov = bandit.posterior(0)
        np.testing.assert_allclose(cov, expected_cov, rtol=1e-9, atol=1e-12)
        np.testing.assert_allclose(mean, expected_cov @ x.T @ r / s2, rtol=1e-9, atol=1e-12)
        mean1, cov1 = bandit.posterior(1)
        np.testing.assert_array_equal(mean1, 0)
        np.testing.assert_array_equal(cov1, np.eye(4))

    def test_floor_of_fifteen_percent(self):
        bandit = B.LinearThompson()
        x = np.array([1., .5, .5, .5])
        for _ in range(50):
            bandit.update(0, x, 1.)
            bandit.update(1, x, 0.)
            bandit.update(2, x, 0.)
        rng = np.random.default_rng(3)
        chosen = np.bincount([bandit.choose(x, rng) for _ in range(20000)], minlength=3) / 20000
        self.assertTrue(np.all(chosen[1:] > .14), chosen)
        self.assertTrue(np.all(chosen[1:] < .17), chosen)
        self.assertGreater(chosen[0], .65)


class RegretTests(unittest.TestCase):
    def test_oracle_has_zero_regret(self):
        for repetition in range(5):
            theta, contexts, observed, expected = B.world(repetition, queues=200)
            regret = B.simulate(B.Oracle(theta), contexts, observed, expected, np.random.default_rng(0))
            np.testing.assert_array_equal(regret, 0.)

    def test_regret_is_positive_for_a_wrong_choice(self):
        theta, contexts, observed, expected = B.world(0, queues=50)

        class Worst(B.Oracle):
            def choose(self, x, rng):
                return int(np.argmin(self.theta @ x))

        regret = B.simulate(Worst(theta), contexts, observed, expected, np.random.default_rng(0))
        self.assertTrue(np.all(regret > 0))
        np.testing.assert_allclose(regret, expected.max(axis=1) - expected.min(axis=1))

    def test_clipped_mean_matches_monte_carlo(self):
        rng = np.random.default_rng(4)
        for mu in (.02, .3, .5, .97):
            draws = np.clip(mu + .1 * rng.standard_normal(400_000), 0, 1)
            self.assertAlmostEqual(float(B.clipped_mean(mu)), float(draws.mean()), delta=1e-3)
        mus = np.linspace(.01, .99, 50)
        self.assertTrue(np.all(np.diff(B.clipped_mean(mus)) > 0))

    def test_world_is_fixed_by_the_seed_and_clipped(self):
        a, b = B.world(7, queues=30), B.world(7, queues=30)
        for left, right in zip(a, b):
            np.testing.assert_array_equal(left, right)
        theta, contexts, observed, expected = a
        self.assertEqual(theta.shape, (3, 4))
        np.testing.assert_array_equal(contexts[:, 0], 1)
        self.assertTrue(np.all((contexts[:, 1:] >= 0) & (contexts[:, 1:] < 1)))
        self.assertTrue(np.all((observed >= 0) & (observed <= 1)))
        self.assertFalse(np.array_equal(B.world(8, queues=30)[0], theta))

    def test_summary_and_criterion(self):
        result = B.summarize(B.run(repetitions=4, queues=40), repetitions=4, queues=40)
        for name in ("current", "thompson"):
            policy = result["policies"][name]
            self.assertEqual(len(policy["curve"]["mean"]), 40)
            self.assertLessEqual(policy["final_low"], policy["final_mean"])
            self.assertTrue(np.all(np.diff(policy["curve"]["mean"]) >= -1e-9))   # cumulative
        criterion = result["criterion"]
        self.assertEqual(criterion["passed"], criterion["thompson_final_mean"] <= criterion["current_final_mean"])


if __name__ == "__main__":
    unittest.main()
