"""M8 on the phone (TODO 7.8): the updatable Core ML model starts as the shipped energy LR and
carries the pre-registered update settings. Golden rows only (ml/fixtures), no real data."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export as E                                               # noqa: E402
import phase7_coreml as M                                        # noqa: E402

PARAMS = json.loads(M.PARAMS.read_text())
CASES = json.loads((M.ROOT / "ml/fixtures/state_cases.json").read_text())["cases"]

try:
    import coremltools                                           # noqa: F401
    HAS_COREML = sys.platform == "darwin"                        # predict() only runs on macOS
except ImportError:
    HAS_COREML = False


def logit(p):
    return math.log(p / (1 - p))


class StandardizedTests(unittest.TestCase):
    def test_inputs_are_those_of_the_lr(self):
        for case in CASES:
            row = [case["features"][name] for name in PARAMS["features"]]
            x = M.standardized(PARAMS, row)
            lr = 1 / (1 + math.exp(-(x @ np.asarray(PARAMS["coefficients"]) + PARAMS["intercept"])))
            self.assertAlmostEqual(lr, E.predict(PARAMS, [np.nan if v is None else v for v in row]), places=12)

    def test_unknown_is_the_median_not_zero(self):
        x = M.standardized(PARAMS, [None] * len(PARAMS["features"]))
        expected = (np.asarray(PARAMS["medians"]) - PARAMS["means"]) / np.asarray(PARAMS["scales"])
        np.testing.assert_allclose(x, expected)
        self.assertFalse(np.allclose(x, M.standardized(PARAMS, [0.] * len(PARAMS["features"]))))


@unittest.skipUnless(HAS_COREML, "needs macOS and coremltools")
class UpdatableModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import coremltools as ct
        cls.ct = ct
        cls.folder = tempfile.TemporaryDirectory()
        path = Path(cls.folder.name) / "EnergyShadowModel.mlmodel"
        ct.models.MLModel(M.build(PARAMS)).save(str(path))
        cls.spec = ct.utils.load_spec(str(path))
        cls.model = ct.models.MLModel(str(path), compute_units=ct.ComputeUnit.CPU_ONLY)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def probability(self, x, shift=0.):
        out = self.model.predict({"features": np.asarray(x, dtype=float), "logitShift": np.array([shift])})
        return float(np.ravel(out["probabilities"])[1])

    def test_untrained_model_is_the_lr_on_the_golden_rows(self):
        for case in CASES:
            x = M.standardized(PARAMS, [case["features"][name] for name in PARAMS["features"]])
            self.assertAlmostEqual(self.probability(x), case["probability"], delta=1e-5, msg=case["name"])

    def test_the_shift_starts_a_time_only_answer_from_the_time_model(self):
        for case in CASES:
            x = M.standardized(PARAMS, [case["features"][name] for name in PARAMS["features"]])
            shift = logit(case["time_only_probability"]) - (x @ np.asarray(PARAMS["coefficients"]) + PARAMS["intercept"])
            self.assertAlmostEqual(self.probability(x, shift), case["time_only_probability"], delta=1e-5,
                                   msg=case["name"])

    def test_pre_registered_update_settings(self):
        nn = self.spec.neuralNetwork
        self.assertTrue(self.spec.isUpdatable)
        self.assertEqual([layer.name for layer in nn.layers if layer.isUpdatable], ["energy"])
        energy = next(layer for layer in nn.layers if layer.name == "energy").innerProduct
        self.assertTrue(energy.weights.isUpdatable and energy.bias.isUpdatable)
        update = nn.updateParams
        self.assertEqual(update.lossLayers[0].categoricalCrossEntropyLossLayer.input, "probabilities")
        sgd = update.optimizer.sgdOptimizer
        # 0.05 on the LR logit: Core ML moves both logits, so half of it on each.
        self.assertAlmostEqual(sgd.learningRate.defaultValue * 2, 0.05)
        self.assertEqual(sgd.momentum.defaultValue, 0)
        self.assertEqual((sgd.miniBatchSize.range.minValue, sgd.miniBatchSize.range.maxValue), (1, M.MAX_BATCH))
        self.assertEqual(update.epochs.defaultValue, 20)
        self.assertEqual(list(update.epochs.set.values), [20])
        self.assertFalse(update.shuffle.defaultValue)
        self.assertEqual([i.name for i in self.spec.description.trainingInput],
                         ["features", "logitShift", "probabilities_true"])

    def test_the_app_ships_this_model(self):
        shipped = self.ct.utils.load_spec(str(M.OUT))
        self.assertEqual(shipped.SerializeToString(deterministic=True),
                         self.spec.SerializeToString(deterministic=True))


if __name__ == "__main__":
    unittest.main()
