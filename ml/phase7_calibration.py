"""M7, calibration and confidence (Phase 7 design §3 M7; PROJECT.md §3, "Précisions Phase 7").

Probability judged = the app's energy probability, "rank then personal", answers on 3 levels:
sigma(z_E + b_E) once 5 labelled past answers exist, else the energy rank e0 (grid of the person,
at least 32 points, else the probability). v = 1/H of b_E (Laplace, `chronological_laplace`) when
the personal probability is used, 0 otherwise; p~ = sigma(logit(p) / sqrt(1 + pi v / 8)); the
confidence is s = |p~ - 1/2|.

Split conformal, in each outer fold: s of the training participants through inner folds (their
common logits and grid ranks from inner models that never saw them); threshold of a coverage q =
quantile (1 - q) of those s; q in {60, 70, 80, 90} % chosen by the best covered AUROC on the inner
runs (tie: the larger q); the threshold is applied to the outer fold. Adopted (pre-registered) if
the covered AUROC over the 5 outer folds pooled exceeds the AUROC at 100 % coverage by >= +0.02.
Quantiles, coverages and AUROCs are taken over the labelled sampled answers (past-only label).

Also: reliability diagrams and ECE (10 equal-width bins) of (i) the shared model, out of fold, on
all D-1 + D-2 answers (label arousal_high) and (ii) the pure personal layer sigma(z_E + b_E) in the
simulation (past-only label); the selective curve (coverage 10 %..100 % by s, AUROC on the covered
part, pooled). 7 levels are reported as a secondary series, without deciding.

    .venv/bin/python -W ignore ml/phase7_calibration.py --out data/results/phase7-m7-cv.json
    .venv/bin/python -W ignore ml/phase7_calibration.py --out data/results/phase7-m7-cv.json --figures-only
    .venv/bin/python -W ignore ml/phase7_calibration.py --out data/results/phase7-m7-cv.json --confirm-d3

--confirm-d3 opens wave D-3 once for the adopted rule (reported, it decides nothing): the app's
threshold (`app_threshold` of --out, 4 decimals) on the D-3 people, common models refitted on D-1 + D-2
only; proof data/results/phase7-m7.json, refused if it exists.

Only aggregates are printed or written (JSON in data/, figures in docs/figures/).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from phase7_common import (DECAY, EMOPHONE, MINIMUM, RATE, RESULTS, SEEDS, TAU_E, auroc,
                           chronological_laplace, common_logits, held_out, load_waves, person_ranks,
                           quantized, run, sigmoid, write_json, write_proof)
from train import folds

QS = (.6, .7, .8, .9)
GAIN = .02
LEVELS = (3, 7)                        # 3 = main series, 7 = secondary (reported, not deciding)
COVERAGES = tuple(float(c) for c in np.round(np.arange(.10, 1.0001, .05), 2))
N_BINS = 10
CLIP = 1e-6
PROOF = RESULTS / "phase7-m7.json"


def prepare(train: pd.DataFrame, test: pd.DataFrame, data: Path = EMOPHONE) -> pd.DataFrame:
    """Held-out energy logits (app rule) and energy ranks e0 of `test`, from `train` only."""
    test["z"], models = common_logits(train, test, "arousal")
    test["e0"] = person_ranks(test, models, "z", data)
    return test


def moderated(p, v):
    """p~ = sigma(logit(p) / sqrt(1 + pi v / 8)), p clipped to [1e-6, 1 - 1e-6]."""
    p = np.clip(np.asarray(p, dtype=float), CLIP, 1 - CLIP)
    return sigmoid(np.log(p / (1 - p)) / np.sqrt(1 + np.pi * np.asarray(v, dtype=float) / 8))


def confidence(p, v):
    return np.abs(moderated(p, v) - .5)


def score(person: pd.DataFrame, take, levels: int = 3) -> dict:
    """The app's probability p, its variance v, the confidence s and the pure personal layer."""
    values = person.arousal.to_numpy()[take]
    answers = quantized(values) if levels == 3 else values
    label, logit, count, variance = chronological_laplace(person.t.to_numpy()[take], answers,
                                                          person.z.to_numpy()[take], TAU_E, DECAY)
    use_personal = count >= MINIMUM
    pure = sigmoid(logit)
    p = np.where(use_personal, pure, person.e0.to_numpy()[take])
    v = np.where(use_personal, variance, 0.)
    return {"label": label, "p": p, "v": v, "s": confidence(p, v), "pure": pure,
            "personal": use_personal}


def threshold(s, q: float) -> float:
    """Confidence threshold of a coverage q: the (1 - q) quantile of s."""
    return float(np.quantile(np.asarray(s, dtype=float), 1 - q))


def covered(rows: pd.DataFrame, limit: float) -> tuple[float, float]:
    """AUROC of p on the answers with s >= limit, and the share of answers covered."""
    keep = rows.s.to_numpy() >= limit
    return auroc(rows.label.to_numpy()[keep], rows.p.to_numpy()[keep]), float(keep.mean())


def choose(rows: pd.DataFrame) -> dict:
    """q of best covered AUROC on `rows` (tie: the larger q) and its threshold."""
    rows = rows[rows.label.notna()]
    by_q = {q: covered(rows, threshold(rows.s, q))[0] for q in QS}
    q = max(QS, key=lambda q: (np.nan_to_num(by_q[q], nan=-np.inf), q))
    return {"q": q, "threshold": threshold(rows.s, q), "covered_auroc_by_q": {str(k): v for k, v in by_q.items()},
            "labelled_rows": int(len(rows))}


def conformal(table: pd.DataFrame, levels: int, data: Path = EMOPHONE, log=None):
    """Outer rows with the threshold chosen on the training participants of their fold."""
    choices = []

    def outer_prepare(train, test):
        inner = run(train, partial(prepare, data=data), partial(score, levels=levels))
        choices.append(choose(inner))
        return prepare(train, test, data)

    rows = run(table, outer_prepare, partial(score, levels=levels), seeds=SEEDS, rate=RATE, on_fold=log)
    rows["threshold"] = rows.fold.map({fold: c["threshold"] for fold, c in enumerate(choices, start=1)})
    return rows, choices


def selective_curve(rows: pd.DataFrame, coverages=COVERAGES) -> list:
    """AUROC of p on the most confident share c of the labelled answers, for each c."""
    rows = rows[rows.label.notna()]
    order = np.argsort(-rows.s.to_numpy(), kind="stable")
    label, p, s = (rows[col].to_numpy()[order] for col in ("label", "p", "s"))
    out = []
    for c in coverages:
        k = int(np.ceil(c * len(order) - 1e-9))
        out.append({"coverage": c, "auroc": auroc(label[:k], p[:k]), "s_min": float(s[k - 1])})
    return out


def reliability(probability, label, bins: int = N_BINS) -> dict:
    """Equal-width reliability bins on [0, 1] and the expected calibration error."""
    probability, label = np.asarray(probability, dtype=float), np.asarray(label, dtype=float)
    keep = np.isfinite(probability) & np.isfinite(label)
    probability, label = probability[keep], label[keep]
    index = np.minimum((probability * bins).astype(int), bins - 1)
    cells, ece = [], 0.
    for b in range(bins):
        inside = index == b
        n = int(inside.sum())
        cell = {"lo": b / bins, "hi": (b + 1) / bins, "n": n, "mean_p": None, "observed": None}
        if n:
            cell["mean_p"], cell["observed"] = float(probability[inside].mean()), float(label[inside].mean())
            ece += n / len(probability) * abs(cell["observed"] - cell["mean_p"])
        cells.append(cell)
    return {"bins": cells, "ece": float(ece), "n": int(len(probability))}


def common_reliability(table: pd.DataFrame) -> dict:
    """Shared energy model (app rule), out-of-fold probability against arousal_high, all answers."""
    probability, label = [], []
    for train, test in folds(table.participant):
        z, _ = common_logits(table.iloc[train], table.iloc[test], "arousal")
        probability.append(sigmoid(z))
        label.append(table.iloc[test].arousal_high.to_numpy())
    probability, label = np.concatenate(probability), np.concatenate(label)
    return {**reliability(probability, label), "auroc": auroc(label, probability)}


def evaluate(rows: pd.DataFrame, choices: list) -> dict:
    """Outer result of the conformal rule, the selective curve and the personal reliability."""
    labelled = rows[rows.label.notna()]
    keep = labelled.s >= labelled.threshold
    per_fold = {}
    for fold, group in labelled.groupby("fold"):
        inside = keep[group.index]
        per_fold[int(fold)] = {**choices[int(fold) - 1], "coverage": float(inside.mean()),
                               "covered_auroc": auroc(group.label[inside], group.p[inside]),
                               "full_auroc": auroc(group.label, group.p)}
    covered_auroc = auroc(labelled.label[keep], labelled.p[keep])
    full_auroc = auroc(labelled.label, labelled.p)
    return {"labelled_rows": int(len(labelled)), "personal_share": float(labelled.personal.mean()),
            "mean_v_when_personal": float(labelled.v[labelled.personal.astype(bool)].mean()),
            "folds": per_fold,
            "pooled": {"coverage": float(keep.mean()), "covered_auroc": covered_auroc,
                       "full_auroc": full_auroc, "gain": covered_auroc - full_auroc,
                       "adopted": bool(covered_auroc - full_auroc >= GAIN)},
            # The same rule on all D-1 + D-2: the out-of-fold s of everyone (for the app, if adopted).
            "app_threshold": choose(labelled),
            "selective": selective_curve(labelled),
            "reliability_personal": reliability(labelled.pure, labelled.label)}


def app_threshold(result: dict) -> float | None:
    """The threshold the app uses (4 decimals), or None if the main series was not adopted."""
    return round(result["main"]["app_threshold"]["threshold"], 4) if result["decision"]["adopted"] else None


def confirm_d3(features: Path, data: Path, limit: float) -> dict:
    """The single D-3 check: the D-3 people simulated as in the criterion (3 levels), their e0 from
    models fitted on D-1 + D-2 only, the app threshold applied; AUROC pooled over people and seeds."""
    rows = held_out(load_waves(features, ("D1", "D2")), load_waves(features, ("D3",)),
                    partial(prepare, data=data), partial(score, levels=3))
    labelled = rows[rows.label.notna()]
    keep = labelled.s >= limit
    covered_auroc, full_auroc = auroc(labelled.label[keep], labelled.p[keep]), auroc(labelled.label, labelled.p)
    return {"track": "M7", "wave": "D3", "common_models_on": ["D1", "D2"], "threshold": limit,
            "participants": int(rows.participant.nunique()), "labelled": int(len(labelled)),
            "coverage": float(keep.mean()), "covered_auroc": covered_auroc, "full_auroc": full_auroc,
            "gain": covered_auroc - full_auroc,
            "note": "reported only: D-3 decides nothing for M7 (PROJECT.md section 3)"}


def figures(result: dict) -> None:
    import make_figures as mf
    plt = mf.plt
    fig, axes = plt.subplots(1, 2, figsize=(mf.COL, 1.9), sharey=True)
    panels = (("(a) Shared model, out of fold", result["reliability_common"], mf.SHARED, "s"),
              ("(b) Personal layer, simulated", result["main"]["reliability_personal"], mf.OURS, "o"))
    for ax, (title, rel, colour, marker) in zip(axes, panels):
        cells = [c for c in rel["bins"] if c["n"]]
        x = [c["mean_p"] for c in cells]
        y = [c["observed"] for c in cells]
        ax.plot([0, 1], [0, 1], color=mf.INK2, lw=0.7, ls=(0, (1.5, 2)), zorder=1)
        ax.plot(x, y, color=colour, lw=1.2, zorder=2)
        sizes = [12 + 60 * c["n"] / rel["n"] for c in cells]
        ax.scatter(x, y, s=sizes, color=colour, marker=marker, edgecolors="white", linewidths=0.6, zorder=3)
        ax.annotate(f"ECE {rel['ece']:.3f}", (0.04, 0.93), xycoords="axes fraction", fontsize=7,
                    color=mf.INK, va="top")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.set_xticks([0, .5, 1])
        ax.set_yticks([0, .5, 1])
        ax.set_xlabel("Predicted probability")
        ax.set_title(title, loc="left", color=mf.INK, fontsize=7)
        mf.light_grid(ax, "both")
    axes[0].set_ylabel("Observed frequency")
    fig.tight_layout(w_pad=1.0)
    mf.save(fig, "m7-reliability")

    main = result["main"]
    curve = main["selective"]
    fig, ax = plt.subplots(figsize=(mf.COL, 2.0))
    x = [100 * c["coverage"] for c in curve]
    y = [c["auroc"] for c in curve]
    full = main["pooled"]["full_auroc"]
    ax.axhline(full, color=mf.SHARED, lw=0.9, ls=(0, (3, 2)), zorder=1)
    ax.annotate(f"all answers {full:.3f}", (11, full), xytext=(0, 2), textcoords="offset points",
                va="bottom", fontsize=6.5, color=mf.INK2)
    ax.plot(x, y, "o-", color=mf.OURS, lw=1.6, ms=3.5, mec="white", mew=0.5, zorder=3,
            label="Most confident share, pooled")
    app = main["app_threshold"]
    ax.axvline(100 * app["q"], color=mf.INK2, lw=0.7, ls=(0, (1.5, 2)), zorder=1)
    ax.annotate(f"chosen q = {100 * app['q']:.0f} %", (100 * app["q"], 1), xycoords=("data", "axes fraction"),
                xytext=(3, -2), textcoords="offset points", va="top", fontsize=6.5, color=mf.INK2)
    pooled = main["pooled"]
    ax.plot(100 * pooled["coverage"], pooled["covered_auroc"], "D", color=mf.INK, ms=5, mec="white",
            mew=0.6, zorder=4, label=f"Split conformal, 5 folds (gain {pooled['gain']:+.3f})")
    ax.set_xlim(5, 102)
    ax.set_xticks([10, 30, 50, 70, 90, 100])
    ax.set_xlabel("Coverage (% of answers kept)")
    ax.set_ylabel("Energy AUROC on kept answers")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.12), fontsize=6.3)
    mf.light_grid(ax)
    fig.tight_layout()
    mf.save(fig, "m7-coverage")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True, help="aggregate JSON (inside data/)")
    ap.add_argument("--features", type=Path, default=Path("data/features"))
    ap.add_argument("--data", type=Path, default=EMOPHONE, help="EmoPhone sensor archives")
    ap.add_argument("--figures-only", action="store_true", help="redraw the figures from --out")
    ap.add_argument("--confirm-d3", action="store_true", help="open D-3 once for the adopted rule (proof file)")
    args = ap.parse_args()
    if args.confirm_d3:
        limit = app_threshold(json.loads(args.out.read_text(encoding="utf-8")))
        if limit is None:
            raise SystemExit("M7 was not adopted, D-3 stays closed")
        proof = write_proof(PROOF, lambda: confirm_d3(args.features, args.data, limit))
        print(json.dumps({k: v for k, v in proof.items() if k not in ("note", "common_models_on")}, indent=2))
        return
    if args.figures_only:
        figures(json.loads(args.out.read_text(encoding="utf-8")))
        return
    start = time.time()
    table = load_waves(args.features)
    result = {"track": "M7", "settings": {
        "waves": ["D1", "D2"], "seeds": list(SEEDS), "answers_per_day": RATE, "T_days": DECAY,
        "tau_E": TAU_E, "minimum": MINIMUM, "qs": list(QS), "gain": GAIN, "bins": N_BINS,
        "clip": CLIP, "probability": "sigma(z_E + b_E) if >= 5 labelled past answers, else rank e0",
        "quantiles_over": "labelled sampled answers"},
        "reliability_common": common_reliability(table), "series": {}}
    for levels in LEVELS:
        log = lambda fold, levels=levels: print(f"M7 ({levels} levels): fold {fold} done, "
                                                f"{time.time() - start:.0f} s", file=sys.stderr, flush=True)
        rows, choices = conformal(table, levels, args.data, log)
        result["series"][str(levels)] = evaluate(rows, choices)
    result["main"] = result["series"]["3"]
    result["decision"] = result["main"]["pooled"]
    result["run_seconds"] = round(time.time() - start, 1)
    write_json(args.out, result)
    figures(result)
    print(f"M7 done in {result['run_seconds']:.0f} s")
    print(f"ECE shared model (out of fold) {result['reliability_common']['ece']:.3f}, "
          f"AUROC {result['reliability_common']['auroc']:.3f}")
    for levels, series in result["series"].items():
        pooled = series["pooled"]
        print(f"[{levels} levels] ECE personal {series['reliability_personal']['ece']:.3f}; "
              f"q by fold {[f['q'] for f in series['folds'].values()]}; coverage {pooled['coverage']:.3f}; "
              f"covered AUROC {pooled['covered_auroc']:.3f} vs all {pooled['full_auroc']:.3f} "
              f"(gain {pooled['gain']:+.3f}, needs +{GAIN}) -> "
              f"{('ADOPTED' if pooled['adopted'] else 'not adopted') if levels == '3' else 'secondary, not deciding'}"
              f"; app q {series['app_threshold']['q']}, threshold {series['app_threshold']['threshold']:.4f}")
    print(f"Main decision (3 levels): {'adopted' if result['decision']['adopted'] else 'not adopted'}")


if __name__ == "__main__":
    main()
