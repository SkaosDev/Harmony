"""M8: the shared energy model fine-tuned on the person's answers, the Python side of a Core ML
updatable layer (Phase 7 spec §3 M8, PROJECT.md §3 "Précisions Phase 7").

Settings fixed before any run:
- frame of the other Phase 7 tracks (`phase7_common.run`): D-1 + D-2, outer participant folds of
  `train.folds`, 3 seeds, 2 sampled answers a day, energy answers quantized to 3 levels, past-only
  label (above the mean of the sampled answers of the 14 days before, at least 5);
- reference: the current offset b_E (`chronological`, tau_E = 2, T = 2 days), score sigma(z + b);
- candidate, residual form: score = z_app + Delta(x), Delta(x) = (w - w0) . x~ + (b - b0), where x~
  is the 17 inputs as LR v3 sees them (median-imputed and standardized by the fold's fitted
  pipeline). Delta starts at 0, i.e. from LR v3. For a body-mode answer, z_app = w0 . x~ + b0, so the
  score is exactly the fine-tuned dense layer w . x~ + b; for a time-only answer (no raw_hr_30),
  z_app is the time model's logit and the same Delta is added to it;
- at each sampled answer time t, Delta is refitted from 0 on the usable labelled answers of
  [t - 14 days, t) (ages in (0, 14] days, as `chronological`): full-batch gradient descent on the
  weighted log-loss of sigma(z_app + Delta), sample weights exp(-age / T), T = 2 days, learning
  rate 0.05, 20 epochs, no prior and no L2. With no labelled answer, Delta = 0 (score = z_app);
- variants: (a) bias only, the main series of the pre-registration; (b) bias and weights, what a
  Core ML updatable dense layer actually does;
- "weighted log-loss" is the weighted MEAN, sum_j w_j l_j / sum_j w_j (main, decides): Core ML
  loss layers average over the batch, and with unit weights this is that mean. The weighted SUM
  (the personal layer's Newton objective, without its prior) is run as a secondary series,
  reported only, never deciding;
- criterion, per variant: energy AUROC (past-only label, all days, each outer fold pooling its
  people and seeds) beats the offset by >= +0.01 in >= 4 of 5 folds (`phase7_common.criterion`,
  no floor). AUROC by day bins is secondary.

Only aggregates leave this file (data/results, git-ignored, and docs/figures). D-3 is not read.

    .venv/bin/python -W ignore ml/phase7_sgd.py --out data/results/phase7-m8-cv.json
    .venv/bin/python -W ignore ml/phase7_sgd.py --out data/results/phase7-m8-cv.json --figures-only
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

import features as F
from phase7_common import (DECAY, MINIMUM, RATE, RESULTS, SEEDS, TAU_E, auroc_by_bin, auroc_by_fold,
                           chronological, common_logits, criterion, load_waves, quantized, run,
                           sigmoid, write_json)

# Settings and criterion fixed before the results (PROJECT.md §3, "Précisions Phase 7", M8).
LEARNING_RATE = .05
EPOCHS = 20
WINDOW = 14                                  # days
GAIN, MIN_FOLDS = .01, 4
INPUTS = [f"x{i}" for i in range(len(F.FEATURES_V2))]
# column -> (update the weights too, weighted mean loss); "sum" series are reported only.
VARIANTS = {"sgd_bias": (False, True), "sgd_full": (True, True),
            "sgd_bias_sum": (False, False), "sgd_full_sum": (True, False)}
MAIN = ("sgd_bias", "sgd_full")
LABELS = {"offset": "Current offset $b_E$", "sgd_bias": "(a) SGD, bias only",
          "sgd_full": "(b) SGD, bias and weights"}


def sample_weights(times, label, decay=DECAY):
    """w[i, j], the weight of answer j when fitting at the time of answer i: exp(-age / T) for the
    labelled answers j aged (0, 14] days at t_i (as `chronological`), 0 for every other answer."""
    times = np.asarray(times, dtype=np.int64)
    age = (times[:, None] - times[None, :]) / F.DAY_MS
    usable = (age > 0) & (age <= WINDOW) & np.isfinite(np.asarray(label, dtype=float))[None, :]
    return np.where(usable, np.exp(-np.where(usable, age, 0.) / decay), 0.)


def fine_tune(weights, label, z, x, *, weights_too: bool, mean: bool = True, rate=LEARNING_RATE,
              epochs=EPOCHS):
    """(dw, db) for each answer time i: `epochs` full-batch gradient steps from (0, 0) on the
    weighted log-loss of sigma(z_j + dw . x_j + db) over the answers j with weights[i, j] > 0, the
    loss being the weighted mean (`mean`) or the weighted sum. Bias only: dw stays 0. No usable
    answer: (0, 0)."""
    weights = np.asarray(weights, dtype=float)
    z, x = np.asarray(z, dtype=float), np.asarray(x, dtype=float)
    y = np.nan_to_num(np.asarray(label, dtype=float))
    n = len(z)
    dw, db = np.zeros((n, x.shape[1])), np.zeros(n)
    total = weights.sum(axis=1) if mean else np.ones(n)
    scale = np.where(total > 0, 1 / np.where(total > 0, total, 1.), 0.)
    for _ in range(epochs):
        p = sigmoid(z[None, :] + dw @ x.T + db[:, None])
        residual = weights * (p - y[None, :]) * scale[:, None]      # 0 where the weight is 0
        db = db - rate * residual.sum(axis=1)
        if weights_too:
            dw = dw - rate * (residual @ x)
    return dw, db


def fine_tuned_logits(times, label, z, x, *, weights_too: bool, mean: bool = True, decay=DECAY):
    """z_app + Delta(x) at each answer, Delta fitted on that answer's past only."""
    dw, db = fine_tune(sample_weights(times, label, decay), label, z, x, weights_too=weights_too,
                       mean=mean)
    return np.asarray(z, dtype=float) + np.einsum("ik,ik->i", dw, np.asarray(x, dtype=float)) + db


def prepare(train, test):
    """Held-out app-rule energy logits and the 17 inputs as the fold's LR v3 sees them."""
    test["z"], (body, _) = common_logits(train, test, "arousal")
    inputs = body[:-1].transform(test[list(F.FEATURES_V2)].to_numpy())     # imputer + scaler
    test[INPUTS] = inputs
    return test


def score(person, take):
    t = person.t.to_numpy()[take]
    z = person.z.to_numpy()[take]
    x = person[INPUTS].to_numpy()[take]
    answers = quantized(person.arousal.to_numpy()[take])
    label, offset, count = chronological(t, answers, z, TAU_E, DECAY)
    columns = {"label": label, "common": z, "offset": offset, "count": count}
    for name, (weights_too, mean) in VARIANTS.items():
        columns[name] = fine_tuned_logits(t, label, z, x, weights_too=weights_too, mean=mean)
    return columns


def summarize(rows) -> dict:
    labelled = rows[rows.label.notna()]
    shift = {name: float(np.mean(np.abs(labelled[name] - labelled.common)))
             for name in ["offset", *VARIANTS]}
    base = auroc_by_fold(rows, "offset")
    result = {"track": "M8", "settings": {
        "waves": ["D1", "D2"], "seeds": list(SEEDS), "answers_per_day": RATE, "levels": 3,
        "reference": f"offset b_E, chronological, tau_E = {TAU_E}, T = {DECAY} days",
        "learning_rate": LEARNING_RATE, "epochs": EPOCHS, "window_days": WINDOW, "T_days": DECAY,
        "minimum_for_label": MINIMUM, "prior": None, "l2": None,
        "loss": "weighted mean (main); weighted sum (secondary, reported only)",
        "criterion": f"AUROC all days: delta >= {GAIN} in >= {MIN_FOLDS}/5 folds (no floor)",
        "main": list(MAIN)},
        "n_labelled": int(len(labelled)), "auroc_offset_by_fold": base, "variants": {},
        "mean_abs_logit_shift_from_z_app": shift,
        "pooled_by_day": auroc_by_bin(rows, ["common", "offset", *VARIANTS])}
    for name in VARIANTS:
        candidate = auroc_by_fold(rows, name)
        deltas = {fold: candidate[fold] - base[fold] for fold in base}
        result["variants"][name] = {"decides": name in MAIN, "auroc_by_fold": candidate,
                                    "criterion": criterion(deltas, GAIN, MIN_FOLDS)}
    return result


def figure(result) -> None:
    """m8-sgd: chronological energy AUROC, offset against the two SGD variants, by days of use."""
    import make_figures as mf
    plt = mf.plt

    bins = ["1–3", "4–7", "8–14", "15+"]
    cells = [result["pooled_by_day"][b] for b in bins]
    x = np.arange(len(bins))
    style = {"offset": (mf.SHARED, "s", "-", 1.3), "sgd_bias": (mf.OURS, "o", "-", 1.6),
             "sgd_full": ("#0f4a96", "^", "--", 1.6)}
    fig, ax = plt.subplots(figsize=(mf.COL, 2.1))
    for name, (colour, marker, line, width) in style.items():
        ax.plot(x, [c[name] for c in cells], marker=marker, ls=line, color=colour, lw=width, ms=4.5,
                mec="white", mew=0.6, label=LABELS[name], zorder=3)
    for i, c in enumerate(cells):
        ax.annotate(f"n={c['n']}", (i, 0.45), xytext=(0, 2), textcoords="offset points", ha="center",
                    va="bottom", fontsize=5.5, color=mf.INK2)
    mf.chance_line(ax)
    top = max(c[name] for c in cells for name in style if np.isfinite(c[name]))
    ax.set_ylim(0.45, max(0.9, top + 0.05))
    ax.set_xticks(x, bins)
    ax.set_xlabel("Days of use")
    ax.set_ylabel("AUROC (energy, past-only label)")
    ax.legend(loc="upper left", handletextpad=0.3, fontsize=6.3)
    mf.light_grid(ax)
    fig.tight_layout()
    mf.save(fig, "m8-sgd")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=RESULTS / "phase7-m8-cv.json")
    ap.add_argument("--figures-only", action="store_true", help="only re-draw the figure from --out")
    args = ap.parse_args()
    if not args.figures_only:
        start = time.time()
        log = lambda fold: print(f"M8: fold {fold} done ({time.time() - start:.0f} s)", file=sys.stderr, flush=True)
        rows = run(load_waves(), prepare, score, on_fold=log)
        result = summarize(rows)
        result["runtime_seconds"] = round(time.time() - start, 1)
        write_json(args.out, result)
        print(json.dumps({"offset": result["auroc_offset_by_fold"],
                          **{name: {"auroc": value["auroc_by_fold"],
                                    "deltas": value["criterion"]["deltas"],
                                    "folds_meeting": value["criterion"]["folds_meeting"],
                                    "passed": value["criterion"]["passed"], "decides": value["decides"]}
                             for name, value in result["variants"].items()},
                          "runtime_seconds": result["runtime_seconds"]}, indent=2))
    figure(json.loads(Path(args.out).read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
