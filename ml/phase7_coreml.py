"""M8 on the phone (TODO 7.8): the updatable Core ML model that runs in shadow (Phase 7 spec §3
M8, PROJECT.md §3 "Précisions Phase 7" and §6.9). It is the shipped energy LR v3, ready to be
fine-tuned by `MLUpdateTask` on the person's labelled answers; the app computes it, logs it and
shows it in Debug, and never uses it.

Core ML rules that shape it (checked with coremltools 8.3 and Core ML on macOS 27):
- every weight and bias of an updatable dense layer must be updatable ("has a weight/bias param
  which is not marked as updatable"): the bias alone, variant (a) of `phase7_sgd.py`, cannot be
  learned, so the model learns bias and weights, variant (b);
- only dense, convolution, LSTM, flatten, pooling, batchnorm and ReLU / sigmoid / tanh pass the
  gradient: nothing can be added to the logits after the updatable layer;
- the losses are categorical cross-entropy (on a softmax) and mean squared error: no binary
  cross-entropy, so two classes and a softmax;
- no sample weights: the app repeats each answer in proportion to its forgetting weight.

The model (neural network, float32 weights):
- inputs `features`, the 17 LR v3 inputs already median-imputed and standardized (as
  `LogisticParams` and `export.predict`; unknown is the median, never 0), and `logitShift`, one
  value; a concat upstream gives the 18 inputs of the dense layer;
- `energy`, dense 18 -> 2: row 0 = 0, row 1 = (LR coefficients, 1), bias (0, LR intercept). The
  softmax gives P(high) = sigma(logit1 - logit0) = sigma(w . x~ + b + logitShift): with
  `logitShift` = 0 it is the LR itself. The app passes z_app - (LR logit) so that every answer
  starts from the app's own logit (the time model's for a time-only answer), as the residual form
  of `phase7_sgd.py`; its weight (1 at start) is learned too, and only moves on rows where the
  shift is not 0;
- update: categorical cross-entropy, SGD, mini-batch = the whole batch (the app sets it, so one
  step per epoch, as `phase7_sgd.fine_tune`), 20 epochs, no momentum, no shuffle. Core ML updates
  both rows: the step on logit1 - logit0 is twice the step of the LR, so the Core ML rate is
  0.05 / 2 = 0.025, the pre-registered 0.05 on the LR logit.

    .venv/bin/python ml/phase7_coreml.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PARAMS = ROOT / "app/Harmony/Resources/model_params.json"
OUT = ROOT / "app/Harmony/Resources/EnergyShadowModel.mlmodel"

# Pre-registered (PROJECT.md §3, M8): rate 0.05 on the LR logit, 20 epochs.
LEARNING_RATE = .05
CORE_ML_RATE = LEARNING_RATE / 2
EPOCHS = 20
# Largest mini-batch the model accepts (Core ML wants the allowed sizes); the app sends a few
# hundred rows at most (14 days of answers, each repeated by its forgetting weight).
MAX_BATCH = 100_000


def standardized(params: dict, row) -> np.ndarray:
    """The LR inputs of a row in `params["features"]` order: unknown (None, NaN) -> median, then
    (x - mean) / scale."""
    x = np.array([np.nan if v is None else v for v in row], dtype=float)
    x = np.where(np.isnan(x), params["medians"], x)
    return (x - np.asarray(params["means"])) / np.asarray(params["scales"])


def build(params: dict):
    """The updatable model spec, equal at start to the energy LR of `params`."""
    from coremltools.models import datatypes
    from coremltools.models.neural_network import NeuralNetworkBuilder, SgdParams

    n = len(params["features"])
    builder = NeuralNetworkBuilder(
        [("features", datatypes.Array(n)), ("logitShift", datatypes.Array(1))],
        [("probabilities", datatypes.Array(2))])
    builder.add_elementwise("inputs", ["features", "logitShift"], "inputs", mode="CONCAT")
    high = np.append(np.asarray(params["coefficients"], dtype=float), 1.)
    builder.add_inner_product("energy", W=np.vstack([np.zeros(n + 1), high]),
                              b=np.array([0., params["intercept"]]), input_channels=n + 1, output_channels=2,
                              has_bias=True, input_name="inputs", output_name="logits")
    builder.add_softmax("softmax", "logits", "probabilities")

    builder.make_updatable(["energy"])
    builder.set_categorical_cross_entropy_loss("loss", input="probabilities")
    sgd = SgdParams(lr=CORE_ML_RATE, batch=1)
    builder.set_sgd_optimizer(sgd)
    batch = builder.nn_spec.updateParams.optimizer.sgdOptimizer.miniBatchSize
    batch.ClearField("set")
    batch.range.minValue, batch.range.maxValue = 1, MAX_BATCH
    builder.set_epochs(EPOCHS)
    builder.nn_spec.updateParams.shuffle.defaultValue = False

    spec = builder.spec
    spec.description.metadata.shortDescription = (
        "Harmony M8 shadow (TODO 7.8): the energy LR v3 of model_params.json as an updatable dense "
        "layer. Computed and shown in Debug only, never used by the app.")
    spec.description.input[0].shortDescription = "The 17 LR v3 inputs, median-imputed and standardized"
    spec.description.input[1].shortDescription = "Added to the LR logit: 0 = the LR itself"
    spec.description.output[0].shortDescription = "(P(energy not high), P(energy high))"
    return spec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--params", type=Path, default=PARAMS)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    import coremltools as ct

    params = json.loads(args.params.read_text())
    ct.models.MLModel(build(params)).save(str(args.out))
    print(f"{args.out.name}: {len(params['features'])} features + shift, rate {CORE_ML_RATE}, {EPOCHS} epochs")


if __name__ == "__main__":
    main()
