"""M2, personal stress (Phase 7 design §3 M2; PROJECT.md §3, "Précisions Phase 7").

Chronological simulation on D-1 + D-2: 5 participant folds, 2 sampled answers a day, seeds 0, 1, 2.
All candidates are scored against the same past-only stress label (a sampled stress answer above
the mean of the sampled stress answers of the 14 previous days, at least 5):
  a  rank of sigma(z_S) among the person's grid predictions of the stress models (app rule, as
     CurrentState.stressRank: at least 32 grid points, else the probability);
  b  1 - sigma(z_V + b_V), b_V learned from the sampled valence answers (tau_V = 1.5);
  c  sigma(z_S + b_S), b_S learned from the sampled stress answers (tau_S = 2);
  d  sigma(w1 * -(z_V + b_V) + w2 * (z_E + b_E)), (w1, w2) a logistic regression without
     intercept fitted on the chronological outputs of the training participants, obtained
     through inner folds (inner common models never saw the inner test people).
Main series: answers on 3 levels, pure personal layer. Secondary: 7 levels, and "rank then
personal" (the candidate once 5 labelled answers exist, else a). Criterion (pre-registered): per
outer fold, AUROC on days 4-14 minus a's; a candidate passes with >= +0.05 in >= 4 of 5 folds;
if several pass, b, then d, then c. If only c passes, the owner decides (a new stress question).

    .venv/bin/python -W ignore ml/phase7_stress.py --out data/results/phase7-m2-cv.json
    .venv/bin/python -W ignore ml/phase7_stress.py --out data/results/phase7-m2-cv.json --figures-only
    .venv/bin/python -W ignore ml/phase7_stress.py --out data/results/phase7-m2-cv.json --confirm-d3

--confirm-d3 opens wave D-3 once for c, adopted by the owner on 30 Nov. 2026 (reported, it decides
nothing): a and c on the D-3 people, models fitted on D-1 + D-2 only; proof data/results/phase7-m2.json,
refused if it exists.

Only aggregates are printed or written (JSON in data/, figure in docs/figures/).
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
from sklearn.linear_model import LogisticRegression

import features as F
from phase7_common import (DECAY, EMOPHONE, MINIMUM, RATE, RESULTS, SEEDS, TAU_E, TAU_V, TIME, auroc,
                           auroc_by_bin, auroc_by_fold, chronological, common_logits, criterion,
                           held_out, load_waves, person_ranks, quantized, run, sigmoid, write_json,
                           write_proof)

TAU_S = 2.0
LEVELS = (3, 7)                        # 3 = main series (notification levels), 7 = secondary
CANDIDATES = ("a", "b", "c", "d")
PREFERENCE = ("b", "d", "c")           # least asked of the user first
GAIN, MIN_FOLDS = .05, 4
DAYS = (4, 14)
FIGURE_BINS = ("1–3", "4–7", "8–14", "15+")
PROOF = RESULTS / "phase7-m2.json"


def answers(person: pd.DataFrame, column: str, take, levels: int) -> np.ndarray:
    values = person[column].to_numpy()[take]
    return quantized(values) if levels == 3 else values


def add_logits(train: pd.DataFrame, test: pd.DataFrame):
    """Held-out app-rule logits of energy, valence and stress for `test` (fitted on `train` only).
    Returns the table and the stress (body, time) models."""
    test["z_E"], _ = common_logits(train, test, "arousal")
    test["z_V"], _ = common_logits(train, test, "valence")
    test["z_S"], stress = common_logits(train, test, "stress")
    return test, stress


def personal(person: pd.DataFrame, take, levels: int) -> dict:
    """Past-only label, personal logit and labelled count for stress (S), valence (V), energy (E)."""
    t = person.t.to_numpy()[take]
    return {key: chronological(t, answers(person, column, take, levels), person[z].to_numpy()[take],
                               tau, DECAY)
            for key, column, z, tau in (("S", "stress", "z_S", TAU_S), ("V", "valence", "z_V", TAU_V),
                                        ("E", "arousal", "z_E", TAU_E))}


def inner_score(person: pd.DataFrame, take, levels: int) -> dict:
    """Inputs of d (-(z_V + b_V), z_E + b_E) with the past-only stress label."""
    layers = personal(person, take, levels)
    return {"label": layers["S"][0], "x_V": -layers["V"][1], "x_E": layers["E"][1]}


def fit_weights(rows: pd.DataFrame) -> np.ndarray:
    """(w1, w2) of d: logistic regression without intercept on the labelled rows."""
    labelled = rows[rows.label.notna()]
    model = LogisticRegression(fit_intercept=False, C=1e6, max_iter=1000)
    model.fit(labelled[["x_V", "x_E"]].to_numpy(), labelled.label.astype(int).to_numpy())
    return model.coef_[0].copy()


def candidate_d(logit_v, logit_e, weights) -> np.ndarray:
    return sigmoid(weights[0] * -np.asarray(logit_v) + weights[1] * np.asarray(logit_e))


def score(person: pd.DataFrame, take, levels: int) -> dict:
    """The four candidates (pure) and their "rank then personal" variants for the sampled answers."""
    layers = personal(person, take, levels)
    label, logit_s, count = layers["S"]
    # The labelled count depends on the answer times only: it is the same for S, V and E.
    out = {"label": label, "count": count, "a": person.stress_rank.to_numpy()[take],
           "b": 1 - sigmoid(layers["V"][1]), "c": sigmoid(logit_s),
           "d": candidate_d(layers["V"][1], layers["E"][1], (person.w1.iloc[0], person.w2.iloc[0]))}
    ready = count >= MINIMUM
    for name in ("b", "c", "d"):
        out[name + "_switch"] = np.where(ready, out[name], out["a"])
    return out


def simulate(table: pd.DataFrame, levels: int, data: Path = EMOPHONE, log=None):
    """Outer rows of the simulation at `levels`, and the weights of d fitted in each outer fold."""
    weights = []

    def prepare(train, test):
        inner = run(train, lambda a, b: add_logits(a, b)[0], partial(inner_score, levels=levels))
        if set(inner.participant) & set(test.participant):
            raise ValueError("the weights of d must not see the evaluated people")
        w = fit_weights(inner)
        weights.append({"w1": float(w[0]), "w2": float(w[1]),
                        "labelled_rows": int(inner.label.notna().sum()),
                        "participants": int(inner.participant.nunique())})
        test, stress = add_logits(train, test)
        test["stress_rank"] = person_ranks(test, stress, "z_S", data)
        test["w1"], test["w2"] = w
        return test

    rows = run(table, prepare, partial(score, levels=levels), seeds=SEEDS, rate=RATE, on_fold=log)
    return rows, weights


def decide(criteria: dict) -> dict:
    """Preference b, then d, then c. Only c passing is not an adoption: the owner decides."""
    passed = [name for name in PREFERENCE if criteria[name]["passed"]]
    only_c = passed == ["c"]
    return {"passed": passed, "adopted": None if only_c or not passed else passed[0],
            "only_c_passed_ask_owner": only_c}


def summarize(rows: pd.DataFrame, columns: dict) -> dict:
    """`columns` maps a candidate to its column. Per-fold AUROC on days 4-14, deltas against a,
    the pre-registered criterion (it decides for the main series only), and the pooled AUROC by
    day bin."""
    by_fold = {name: auroc_by_fold(rows, col, *DAYS) for name, col in columns.items()}
    deltas = {name: {k: by_fold[name][k] - by_fold["a"][k] for k in by_fold["a"]}
              for name in columns if name != "a"}
    criteria = {name: criterion(delta, GAIN, MIN_FOLDS) for name, delta in deltas.items()}
    bins = auroc_by_bin(rows, list(columns.values()))
    rename = {col: name for name, col in columns.items()}
    return {"auroc_days_4_14_by_fold": by_fold, "criteria": criteria,
            "by_bin": {b: {rename.get(k, k): v for k, v in cell.items()} for b, cell in bins.items()}}


def confirm_d3(features: Path, data: Path) -> dict:
    """The single D-3 check of c (3 levels): a and c on the D-3 people, logits and grid ranks from
    models fitted on D-1 + D-2 only; AUROC on days 4-14 pooled over people and seeds."""
    def prepare(train, test):
        test, stress = add_logits(train, test)
        test["stress_rank"] = person_ranks(test, stress, "z_S", data)
        return test

    def score_ac(person, take):
        label, logit, count = personal(person, take, 3)["S"]
        a = person.stress_rank.to_numpy()[take]
        return {"label": label, "a": a, "c": sigmoid(logit), "c_switch": np.where(count >= MINIMUM, sigmoid(logit), a)}

    rows = held_out(load_waves(features, ("D1", "D2")), load_waves(features, ("D3",)), prepare, score_ac)
    window = rows[rows.day.between(*DAYS) & rows.label.notna()]
    result = {name: auroc(window.label, window[name]) for name in ("a", "c", "c_switch")}
    return {"track": "M2", "candidate": "c", "wave": "D3", "common_models_on": ["D1", "D2"],
            "participants": int(rows.participant.nunique()), "labelled_days_4_14": int(len(window)),
            "auroc_days_4_14": result, "delta_c": result["c"] - result["a"],
            "delta_c_switch": result["c_switch"] - result["a"],
            "by_days": auroc_by_bin(rows, ["a", "c", "c_switch"]),
            "note": "reported only: D-3 decides nothing for M2 (PROJECT.md section 3)"}


def figure(result: dict) -> None:
    import make_figures as mf
    plt = mf.plt
    bins = result["main"]["by_bin"]
    style = {"a": (mf.SHARED, "s", "a  stress rank (now)"), "b": (mf.OURS, "o", "b  1 − personal valence"),
             "c": ("#f47230", "^", "c  personal stress offset"), "d": ("#00b894", "D", "d  valence + energy")}
    fig, ax = plt.subplots(figsize=(mf.COL, 2.1))
    x = np.arange(len(FIGURE_BINS))
    ends = []
    for name in CANDIDATES:
        colour, marker, label = style[name]
        y = np.array([bins[b][name] for b in FIGURE_BINS], dtype=float)
        ax.plot(x, y, marker=marker, color=colour, lw=1.6 if name != "a" else 1.3, ms=4.5,
                mec="white", mew=0.6, label=label, zorder=3)
        ends.append((y[-1] if np.isfinite(y[-1]) else np.nanmax(y), name))
    # Direct labels at the right end, nudged apart when close.
    placed = []
    for value, name in sorted(ends):
        y = value if not placed or value - placed[-1] >= .015 else placed[-1] + .015
        placed.append(y)
        ax.annotate(name, (x[-1], value), xytext=(x[-1] + .12, y), textcoords="data",
                    va="center", color=mf.INK, fontsize=7, fontweight="bold")
    mf.chance_line(ax, label="")
    ax.annotate("chance", (1.5, .5), xytext=(0, -2), textcoords="offset points", ha="center", va="top",
                fontsize=6.5, color=mf.INK2)
    ax.set_xticks(x, FIGURE_BINS)
    ax.set_xlim(-0.25, len(x) - 0.55)
    ax.set_xlabel("Days of use")
    ax.set_ylabel("Stress AUROC (past-only label)")
    ax.legend(loc="center left", bbox_to_anchor=(0.45, 0.6), fontsize=6.3, handlelength=1.6)
    mf.light_grid(ax)
    fig.tight_layout()
    mf.save(fig, "m2-stress")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True, help="aggregate JSON (inside data/)")
    ap.add_argument("--features", type=Path, default=Path("data/features"))
    ap.add_argument("--data", type=Path, default=EMOPHONE, help="EmoPhone sensor archives")
    ap.add_argument("--figures-only", action="store_true", help="redraw the figure from --out")
    ap.add_argument("--confirm-d3", action="store_true", help="open D-3 once for c (proof file)")
    args = ap.parse_args()
    if args.confirm_d3:
        proof = write_proof(PROOF, lambda: confirm_d3(args.features, args.data))
        print(json.dumps({k: proof[k] for k in ("participants", "labelled_days_4_14", "auroc_days_4_14",
                                                 "delta_c", "delta_c_switch")}, indent=2))
        return
    if args.figures_only:
        figure(json.loads(args.out.read_text(encoding="utf-8")))
        return
    start = time.time()
    table = load_waves(args.features)
    result = {"track": "M2", "settings": {
        "waves": ["D1", "D2"], "seeds": list(SEEDS), "answers_per_day": RATE, "T_days": DECAY,
        "tau_S": TAU_S, "tau_V": TAU_V, "tau_E": TAU_E, "minimum": MINIMUM, "criterion_days": list(DAYS),
        "gain": GAIN, "min_folds": MIN_FOLDS, "preference": list(PREFERENCE),
        "d_fit": "LogisticRegression(fit_intercept=False, C=1e6) on all labelled inner rows"},
        "series": {}, "d_weights": {}}
    for levels in LEVELS:
        log = lambda fold, levels=levels: print(f"M2 ({levels} levels): fold {fold} done, "
                                                f"{time.time() - start:.0f} s", file=sys.stderr, flush=True)
        rows, weights = simulate(table, levels, args.data, log)
        result["d_weights"][str(levels)] = weights
        result["series"][f"pure_{levels}"] = summarize(rows, {name: name for name in CANDIDATES})
        result["series"][f"switch_{levels}"] = summarize(
            rows, {"a": "a", **{name: name + "_switch" for name in ("b", "c", "d")}})
    result["main"] = result["series"]["pure_3"]
    result["decision"] = decide(result["main"]["criteria"])
    result["run_seconds"] = round(time.time() - start, 1)
    write_json(args.out, result)
    figure(result)
    print(f"M2 done in {result['run_seconds']:.0f} s")
    for key, series in result["series"].items():
        print(f"[{key}] days 4–14 pooled AUROC: "
              + ", ".join(f"{n} {series['by_bin']['4–14'][n]:.3f}" for n in CANDIDATES))
        for name, crit in series["criteria"].items():
            print(f"  {name} − a by fold: " + " ".join(f"{d:+.3f}" for d in crit["deltas"].values())
                  + f"  ({crit['folds_meeting']}/5 ≥ +{GAIN}) {'PASS' if crit['passed'] else 'fail'}")
    decision = result["decision"]
    print(f"Main decision (3 levels, pure): passed {decision['passed']}, adopted {decision['adopted']}")
    if decision["only_c_passed_ask_owner"]:
        print("ONLY c PASSED: adopting it means a stress question; the owner must decide.")


if __name__ == "__main__":
    main()
