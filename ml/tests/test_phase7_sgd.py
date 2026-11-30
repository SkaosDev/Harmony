"""Synthetic checks for M8, the fine-tuned energy layer (no real data)."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))      # test_phase7_common, as ml.tests.*
import features as F                                             # noqa: E402
import phase7_common as P                                        # noqa: E402
import phase7_sgd as S                                           # noqa: E402
from simulate_wp_b0 import chronological, sample                 # noqa: E402
from test_phase7_common import synthetic_table                   # noqa: E402

DAY = F.DAY_MS


def sig(v):
    return 1 / (1 + math.exp(-v))


class FineTuneTests(unittest.TestCase):
    times = np.array([0, DAY, 2 * DAY], dtype=np.int64)
    label = np.array([1., 0., np.nan])
    z = np.array([.3, -.2, .1])
    x = np.array([[1., 2.], [-1., .5], [0., 0.]])

    def test_one_gradient_step_matches_a_hand_computation(self):
        weights = S.sample_weights(self.times, self.label)
        dw, db = S.fine_tune(weights, self.label, self.z, self.x, weights_too=True, epochs=1)
        # At t = day 2: answers 0 (age 2 days, y = 1) and 1 (age 1 day, y = 0).
        w0, w1 = math.exp(-2 / 2), math.exp(-1 / 2)
        r0, r1 = w0 * (sig(.3) - 1), w1 * (sig(-.2) - 0)
        total = w0 + w1
        self.assertAlmostEqual(db[2], -.05 * (r0 + r1) / total, places=15)
        self.assertAlmostEqual(dw[2, 0], -.05 * (r0 * 1. + r1 * -1.) / total, places=15)
        self.assertAlmostEqual(dw[2, 1], -.05 * (r0 * 2. + r1 * .5) / total, places=15)
        # At t = day 1: answer 0 alone, its weight cancels in the mean.
        self.assertAlmostEqual(db[1], -.05 * (sig(.3) - 1), places=15)
        np.testing.assert_array_equal(dw[1], -.05 * (sig(.3) - 1) * self.x[0])
        # At t = day 0: nothing before, nothing moves.
        self.assertEqual(db[0], 0.)
        np.testing.assert_array_equal(dw[0], 0.)
        # The weighted sum: the same step without dividing by the total weight.
        _, db_sum = S.fine_tune(weights, self.label, self.z, self.x, weights_too=True, mean=False, epochs=1)
        self.assertAlmostEqual(db_sum[2], -.05 * (r0 + r1), places=15)

    def test_two_steps_use_the_updated_parameters(self):
        weights = S.sample_weights(self.times, self.label)
        _, db = S.fine_tune(weights, self.label, self.z, self.x, weights_too=False, epochs=2)
        b = -.05 * (sig(.3) - 1)
        b -= .05 * (sig(.3 + b) - 1)
        self.assertAlmostEqual(db[1], b, places=15)

    def test_bias_only_keeps_the_weights(self):
        rng = np.random.default_rng(3)
        times = np.sort(rng.integers(0, 20 * 24, 40)).astype(np.int64) * 3_600_000
        label = np.where(rng.random(40) < .2, np.nan, rng.integers(0, 2, 40).astype(float))
        z, x = rng.normal(size=40), rng.normal(size=(40, 17))
        weights = S.sample_weights(times, label)
        dw, db = S.fine_tune(weights, label, z, x, weights_too=False)
        np.testing.assert_array_equal(dw, 0.)
        self.assertTrue(np.any(db != 0))
        # Delta does not depend on the inputs: other inputs, the same bias.
        _, db2 = S.fine_tune(weights, label, z, rng.normal(size=(40, 17)), weights_too=False)
        np.testing.assert_array_equal(db, db2)
        logits = S.fine_tuned_logits(times, label, z, x, weights_too=False)
        np.testing.assert_allclose(logits, z + db, rtol=0, atol=1e-15)
        # Bias and weights: the weights move.
        dw_full, _ = S.fine_tune(weights, label, z, x, weights_too=True)
        self.assertTrue(np.any(dw_full != 0))

    def test_without_a_labelled_past_answer_the_score_is_z_app(self):
        rng = np.random.default_rng(4)
        times = np.arange(10, dtype=np.int64) * DAY // 2
        z, x = rng.normal(size=10), rng.normal(size=(10, 17))
        for weights_too in (False, True):
            for mean in (True, False):
                logits = S.fine_tuned_logits(times, np.full(10, np.nan), z, x, weights_too=weights_too, mean=mean)
                np.testing.assert_array_equal(logits, z)
        # In the simulation: the answers before the first labelled one keep z exactly.
        table = synthetic_table(people=6)
        rows = P.run(table, S.prepare, S.score, seeds=(0,))
        person = rows[rows.participant == rows.participant.iloc[0]]
        first = np.flatnonzero(person.label.notna().to_numpy())[0]
        for name in S.VARIANTS:
            np.testing.assert_array_equal(person[name].to_numpy()[:first + 1], person.common.to_numpy()[:first + 1])

    def test_weights_follow_exp_minus_age_over_t(self):
        ages = np.array([14.5, 14., 3., 1., .5, 0.])               # days before the last answer
        times = ((15 - ages) * DAY).astype(np.int64)
        times = np.r_[times[:3], times[3] - 1, times[3:]]           # an unlabelled answer
        label = np.array([1., 0., 1., np.nan, 0., 1., 0.])
        weights = S.sample_weights(times, label)
        last = weights[-1]
        expected = [0., math.exp(-14 / 2), math.exp(-3 / 2), 0., math.exp(-1 / 2), math.exp(-.5 / 2), 0.]
        np.testing.assert_allclose(last, expected, rtol=1e-12, atol=0)
        # Another T gives other weights: exp(-age / T).
        np.testing.assert_allclose(S.sample_weights(times, label, decay=4.)[-1, 2], math.exp(-3 / 4), rtol=1e-12)

    def test_gradient_descent_lowers_the_weighted_loss(self):
        rng = np.random.default_rng(5)
        times = np.sort(rng.integers(0, 10 * 24, 30)).astype(np.int64) * 3_600_000
        label = (rng.random(30) < .8).astype(float)
        z, x = rng.normal(size=30) - 1, rng.normal(size=(30, 17))
        weights = S.sample_weights(times, label)
        for weights_too in (False, True):
            dw, db = S.fine_tune(weights, label, z, x, weights_too=weights_too)
            logit = z[None, :] + dw @ x.T + db[:, None]
            before = (weights * (np.logaddexp(0, z) - label * z)[None, :]).sum(axis=1)
            after = (weights * (np.logaddexp(0, logit) - label[None, :] * logit)).sum(axis=1)
            used = weights.sum(axis=1) > 0
            self.assertTrue(np.all(after[used] < before[used]))

    def test_score_uses_only_the_past(self):
        table = synthetic_table(people=1)
        person = table.assign(z=np.random.default_rng(2).normal(0, .7, len(table)))
        person[S.INPUTS] = np.random.default_rng(3).normal(size=(len(person), 17))
        days = F.local_minute(person.t.to_numpy()) // 1440
        take = sample(days, 2, np.random.default_rng(0))
        columns = S.score(person, take)
        i = 15
        changed = person.copy()
        later = changed.index[take[i:]]
        changed.loc[later, "arousal"] = -changed.loc[later, "arousal"] + 1
        changed.loc[changed.index[take[i + 1:]], S.INPUTS] = 9.
        again = S.score(changed, take)
        for name in ["offset", *S.VARIANTS]:
            np.testing.assert_array_equal(columns[name][:i + 1], again[name][:i + 1])
        # The reference is the current offset of WP-B0.
        answers = P.quantized(person.arousal.to_numpy()[take])
        label, adjusted, _ = chronological(person.t.to_numpy()[take], answers, person.z.to_numpy()[take], 2., 2.)
        np.testing.assert_array_equal(columns["offset"], adjusted)
        np.testing.assert_array_equal(np.isnan(columns["label"]), np.isnan(label))


class PipelineTests(unittest.TestCase):
    def test_inputs_are_what_lr_v3_sees_and_delta_zero_is_lr_v3(self):
        table = synthetic_table(people=8)
        participants = sorted(set(table.participant))
        train = table[table.participant.isin(participants[:6])]
        test = table[~table.participant.isin(participants[:6])].copy()
        prepared = S.prepare(train, test)
        _, (body, _) = P.common_logits(train, test, "arousal")
        x = prepared[S.INPUTS].to_numpy()
        expected = body[-1].coef_[0]
        body_mode = prepared.raw_hr_30.notna().to_numpy()
        # Body mode: z_app = w0 . x~ + b0, so Delta = 0 gives LR v3 itself.
        np.testing.assert_allclose(prepared.z.to_numpy()[body_mode], x[body_mode] @ expected + body[-1].intercept_[0],
                                   rtol=0, atol=1e-10)
        self.assertFalse(np.isnan(x).any())                   # imputed

    def test_summary_has_five_folds_per_variant(self):
        rows = P.run(synthetic_table(), S.prepare, S.score)
        result = S.summarize(rows)
        self.assertEqual(sorted(result["variants"]), sorted(S.VARIANTS))
        for name, value in result["variants"].items():
            self.assertEqual(len(value["criterion"]["deltas"]), 5)
            self.assertEqual(value["decides"], name in S.MAIN)
            self.assertIsNone(value["criterion"]["floor"])
        self.assertIn("4–7", result["pooled_by_day"])


if __name__ == "__main__":
    unittest.main()
