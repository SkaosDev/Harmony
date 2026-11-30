"""M6: an ordinal personal layer (Phase 7 spec §3 M6, PROJECT.md §3 "Précisions Phase 7").

Cumulative logit P(Y <= k) = sigma(theta_k - gamma * z - b). In each outer fold, the increasing
thresholds theta and the scale gamma are fitted by maximum likelihood (b = 0) on every answer of the
training participants, with out-of-sample common logits z (cross-fitted on inner folds of those
participants). The personal offset b is the MAP (Newton, 10 steps from 0, prior N(0, tau_E^2),
weights exp(-age/T)) over the levels of the sampled answers of the 14 days before t (age > 0). The
output is P(Y > m), m the mean of those answers (at least 5, else no prediction), i.e. the same
"above the habit" label as the binary layer. Reference: the binary pure personal layer
(`chronological`) on the same answers. Series: 7 levels (main, decides) and 3 levels (reported
only). Only aggregates leave this file (data/results, git-ignored, and docs/figures).

    .venv/bin/python -W ignore ml/phase7_ordinal.py --out data/results/phase7-m6-cv.json
    .venv/bin/python -W ignore ml/phase7_ordinal.py --out data/results/phase7-m6-cv.json --figures-only
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

import features as F
from phase7_common import (DECAY, MINIMUM, RATE, RESULTS, SEEDS, TAU_E, auroc, auroc_by_bin,
                           auroc_by_fold, chronological, common_logits, criterion, load_waves,
                           quantized, run, sigmoid, write_json)
from train import folds

# Fixed before the results (PROJECT.md §3, "Précisions Phase 7", M6).
GAIN, MIN_FOLDS, DAYS = .01, 4, (4, 7)
NEWTON = 10
WINDOW = 14                                 # days
SERIES = {"7": np.asarray, "3": quantized}  # main (decides), secondary (reported only)
LEVELS = {"7": np.arange(-3, 4), "3": np.array([-2, 0, 2])}
COUNT_BINS = {"0": (0, 0), "1–4": (1, 4), "5–9": (5, 9), "10–14": (10, 14), "15–19": (15, 19),
              "20+": (20, None)}


# --- Cumulative logit model --------------------------------------------------------------------

def cut_points(params):
    """Increasing thresholds from (theta_0, log of each following gap)."""
    params = np.asarray(params, dtype=float)
    return np.cumsum(np.r_[params[:1], np.exp(params[1:])])


def _edges(theta):
    return np.r_[-np.inf, theta], np.r_[theta, np.inf]      # lower and upper edge of each category


def category_probabilities(theta, eta):
    """P(Y = k | eta), eta = gamma * z + b; the last axis runs over the categories."""
    eta = np.asarray(eta, dtype=float)
    return np.diff(sigmoid(np.r_[-np.inf, theta, np.inf] - eta[..., None]), axis=-1)


def negative_log_likelihood(params, z, k):
    """Summed -log P(Y = k | z) with b = 0, and its gradient; params = (theta_0, log gaps, gamma)."""
    theta, gamma = cut_points(params[:-1]), params[-1]
    lower, upper = _edges(theta)
    eta = gamma * z
    hi, lo = sigmoid(upper[k] - eta), sigmoid(lower[k] - eta)
    p = np.clip(hi - lo, 1e-300, None)
    f_hi, f_lo = hi * (1 - hi), lo * (1 - lo)
    # d(-log p)/d theta_j: -f_hi/p for the category's upper threshold, +f_lo/p for its lower one.
    n = len(theta)
    grad_theta = (np.bincount(k[k > 0] - 1, f_lo[k > 0] / p[k > 0], minlength=n)
                  - np.bincount(k[k < n], f_hi[k < n] / p[k < n], minlength=n))
    grad_gamma = np.sum(z * (f_hi - f_lo) / p)
    # theta_j = a_0 + sum_{1 <= i <= j} exp(a_i).
    tail = np.cumsum(grad_theta[::-1])[::-1]
    grad = np.r_[tail[0], np.exp(params[1:-1]) * tail[1:], grad_gamma]
    return -np.sum(np.log(p)), grad


def fit_cumulative(z, answers, levels):
    """Maximum-likelihood (theta, gamma) of the cumulative logit on the answers' levels."""
    z = np.asarray(z, dtype=float)
    k = np.searchsorted(levels, np.asarray(answers))
    share = np.cumsum(np.bincount(k, minlength=len(levels)))[:-1] / len(k)
    start = np.log(np.clip(share, 1e-3, 1 - 1e-3) / np.clip(1 - share, 1e-3, 1 - 1e-3))
    params = np.r_[start[0], np.log(np.maximum(np.diff(start), 1e-2)), 1.0]
    fitted = minimize(negative_log_likelihood, params, args=(z, k), jac=True, method="BFGS",
                      options={"gtol": 1e-6, "maxiter": 1000})
    return cut_points(fitted.x[:-1]), float(fitted.x[-1])


def ordinal_offsets(times, answers, z, theta, gamma, levels, *, tau=TAU_E, decay=DECAY, steps=NEWTON):
    """MAP of b at each sampled answer, from the levels of the earlier sampled answers of the 14 days
    before it (age > 0), weights exp(-age/T), prior N(0, tau^2): Newton, `steps` steps from b = 0."""
    times, z = np.asarray(times), np.asarray(z, dtype=float)
    k = np.searchsorted(levels, np.asarray(answers))
    lower, upper = _edges(theta)
    lower, upper = lower[k][None, :], upper[k][None, :]
    age = (times[:, None] - times[None, :]) / F.DAY_MS
    past = (age > 0) & (age <= WINDOW)
    weights = past * np.exp(-np.where(past, age, 0) / decay)
    b = np.zeros(len(times))
    for _ in range(steps):
        eta = gamma * z[None, :] + b[:, None]
        hi, lo = sigmoid(upper - eta), sigmoid(lower - eta)
        f_hi, f_lo = hi * (1 - hi), lo * (1 - lo)
        p = np.clip(hi - lo, 1e-300, None)
        first = (f_lo - f_hi) / p                                        # d log p / d b
        second = (f_hi * (1 - 2 * hi) - f_lo * (1 - 2 * lo)) / p - first**2
        gradient = -(weights * first).sum(axis=1) + b / tau**2
        hessian = -(weights * second).sum(axis=1) + 1 / tau**2
        b = b - gradient / hessian
    return b


def penalized_objective(b, times_past, answers_past, z_past, now, theta, gamma, levels, *, tau=TAU_E,
                        decay=DECAY):
    """The objective `ordinal_offsets` minimises at time `now` (for the tests)."""
    age = (now - np.asarray(times_past)) / F.DAY_MS
    keep = (age > 0) & (age <= WINDOW)
    k = np.searchsorted(levels, np.asarray(answers_past))
    p = category_probabilities(theta, gamma * np.asarray(z_past, dtype=float) + b)[np.arange(len(k)), k]
    return -np.sum(np.where(keep, np.exp(-np.where(keep, age, 0) / decay) * np.log(p), 0.)) + b**2 / (2 * tau**2)


def above(theta, gamma, levels, z, b, m):
    """P(Y > m) = 1 - P(Y <= the highest level not above m)."""
    highest = np.searchsorted(levels, np.asarray(m, dtype=float), side="right") - 1
    return 1 - sigmoid(np.r_[-np.inf, theta, np.inf][highest + 1] - (gamma * np.asarray(z) + b))


# --- Simulation --------------------------------------------------------------------------------

def cross_fitted(train):
    """Out-of-sample common energy logits of the training participants: each inner group is scored
    by models fitted on the other training participants only."""
    z = np.full(len(train), np.nan)
    for fit_on, score_on in folds(train.participant):
        z[score_on], _ = common_logits(train.iloc[fit_on], train.iloc[score_on], "arousal")
    return z


def score_person(person, take, models):
    t = person.t.to_numpy()[take]
    z = person.z.to_numpy()[take]
    columns = {}
    for series, levels_of in SERIES.items():
        answers = levels_of(person.arousal.to_numpy()[take])
        theta, gamma = models[series]
        label, binary, count = chronological(t, answers, z, TAU_E, DECAY)
        b = ordinal_offsets(t, answers, z, theta, gamma, LEVELS[series])
        age = (t[:, None] - t[None, :]) / F.DAY_MS
        past = (age > 0) & (age <= WINDOW)
        n = past.sum(axis=1)
        mean = (past @ answers) / n.clip(1)                  # as in chronological's label
        p = above(theta, gamma, LEVELS[series], z, b, mean)
        columns[f"label{series}"] = label
        columns[f"binary{series}"] = binary
        columns[f"ordinal{series}"] = np.where(n >= MINIMUM, p, np.nan)
        columns[f"answer{series}"] = answers
        columns[f"likely{series}"] = LEVELS[series][np.argmax(category_probabilities(theta, gamma * z + b), axis=1)]
        columns["count"] = count                             # labelled earlier answers (both series)
    columns["label"] = columns["label7"]
    return columns


def simulate(table, seeds=SEEDS, log=None):
    """Outer rows, and per outer fold {series: (theta, gamma)} fitted on its training people only."""
    fitted = []

    def prepare(train, test):
        z_train = cross_fitted(train)
        fitted.append({series: fit_cumulative(z_train, levels_of(train.arousal.to_numpy()), LEVELS[series])
                       for series, levels_of in SERIES.items()})
        test["z"], _ = common_logits(train, test, "arousal")
        return test

    rows = run(table, prepare, lambda person, take: score_person(person, take, fitted[-1]), seeds=seeds,
               on_fold=log)
    return rows, fitted


def summarize(rows, fitted) -> dict:
    result = {"track": "M6", "settings": {
        "waves": ["D1", "D2"], "seeds": list(SEEDS), "answers_per_day": RATE, "T_days": DECAY,
        "tau_E": TAU_E, "window_days": WINDOW, "minimum": MINIMUM, "newton_steps": NEWTON,
        "criterion": f"AUROC days {DAYS[0]}-{DAYS[1]}: ordinal - binary >= {GAIN} in >= {MIN_FOLDS}/5 folds",
        "main_series": "7", "thresholds_fit": "maximum likelihood, b = 0, all answers of the training "
                                              "participants, cross-fitted common logits",
        "count_bins": {k: list(v) for k, v in COUNT_BINS.items()}},
        "models": [{series: {"theta": [float(v) for v in theta], "gamma": gamma}
                    for series, (theta, gamma) in models.items()} for models in fitted],
        "series": {}}
    for series in SERIES:
        part = rows.assign(label=rows[f"label{series}"])
        binary = auroc_by_fold(part, f"binary{series}", *DAYS)
        ordinal = auroc_by_fold(part, f"ordinal{series}", *DAYS)
        deltas = {fold: ordinal[fold] - binary[fold] for fold in binary}
        labelled = part[part.label.notna()]
        by_count = {}
        for bin_name, (lo, hi) in COUNT_BINS.items():
            cell = labelled[(labelled["count"] >= lo) & ((labelled["count"] <= hi) if hi is not None else True)]
            by_count[bin_name] = {"n": int(len(cell)), "binary": auroc(cell.label, cell[f"binary{series}"]),
                                  "ordinal": auroc(cell.label, cell[f"ordinal{series}"])}
        levels = LEVELS[series]
        counts = np.zeros((len(levels), len(levels)), dtype=int)
        np.add.at(counts, (np.searchsorted(levels, labelled[f"answer{series}"].to_numpy()),
                           np.searchsorted(levels, labelled[f"likely{series}"].to_numpy())), 1)
        result["series"][series] = {
            "decides": series == "7",
            "folds": [{"fold": fold, "auroc_binary": binary[fold], "auroc_ordinal": ordinal[fold],
                       "delta": deltas[fold]} for fold in sorted(binary)],
            "criterion": criterion(deltas, GAIN, MIN_FOLDS),
            "pooled_by_day": auroc_by_bin(part, [f"binary{series}", f"ordinal{series}"]),
            "pooled_by_labelled_count": by_count,
            "confusion": {"levels": [int(v) for v in levels], "rows": "answered level",
                          "columns": "most likely level", "counts": counts.tolist()},
        }
    return result


# --- Figures -----------------------------------------------------------------------------------

def figures(result) -> None:
    import make_figures as mf
    import matplotlib.pyplot as plt

    main = result["series"]["7"]
    bins = list(COUNT_BINS)
    cells = [main["pooled_by_labelled_count"][b] for b in bins]
    x = np.arange(len(bins))
    fig, ax = plt.subplots(figsize=(mf.COL, 1.9))
    ax.plot(x, [c["binary"] for c in cells], "s-", color=mf.SHARED, lw=1.2, ms=4, mec="white", mew=0.6,
            label="Binary layer (above / below the habit)")
    ax.plot(x, [c["ordinal"] for c in cells], "o-", color=mf.OURS, lw=1.6, ms=4.5, mec="white", mew=0.6,
            label="Ordinal layer (7 levels)")
    for i, c in enumerate(cells):
        ax.annotate(f"n={c['n']}", (i, 0.45), xytext=(0, 2), textcoords="offset points", ha="center",
                    va="bottom", fontsize=5.5, color=mf.INK2)
    mf.chance_line(ax)
    top = max(v for c in cells for v in (c["binary"], c["ordinal"]) if np.isfinite(v))
    ax.set_ylim(0.45, max(0.9, top + 0.05))
    ax.set_xticks(x, bins)
    ax.set_xlabel("Labelled earlier answers available")
    ax.set_ylabel("AUROC (energy, 7 levels)")
    ax.legend(loc="upper left", handletextpad=0.3)
    mf.light_grid(ax)
    mf.save(fig, "m6-ordinal")

    confusion = main["confusion"]
    counts = np.array(confusion["counts"], dtype=float)
    share = counts / np.clip(counts.sum(axis=1, keepdims=True), 1, None)
    levels = confusion["levels"]
    fig, ax = plt.subplots(figsize=(mf.COL, 2.9))
    image = ax.imshow(share, cmap="Blues", vmin=0, vmax=1)
    for i in range(len(levels)):
        for j in range(len(levels)):
            ax.text(j, i, f"{share[i, j]:.2f}", ha="center", va="center", fontsize=6,
                    color="white" if share[i, j] > 0.55 else mf.INK)
    ax.set_xticks(range(len(levels)), [f"{v:+d}" if v else "0" for v in levels])
    ax.set_yticks(range(len(levels)), [f"{v:+d}" if v else "0" for v in levels])
    ax.set_xlabel("Most likely level (ordinal layer)")
    ax.set_ylabel("Answered energy level")
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    bar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.03)
    bar.set_label("Share of the answered level (row)")
    bar.outline.set_visible(False)
    mf.save(fig, "m6-confusion")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=RESULTS / "phase7-m6-cv.json")
    ap.add_argument("--figures-only", action="store_true", help="only re-draw the figures from --out")
    args = ap.parse_args()
    if not args.figures_only:
        start = time.time()
        log = lambda fold: print(f"M6: fold {fold} done ({time.time() - start:.0f} s)", file=sys.stderr, flush=True)
        rows, fitted = simulate(load_waves(), log=log)
        result = summarize(rows, fitted)
        result["runtime_seconds"] = round(time.time() - start, 1)
        write_json(args.out, result)
        print(json.dumps({series: {"deltas": value["criterion"]["deltas"], "passed": value["criterion"]["passed"]}
                          for series, value in result["series"].items()}, indent=2))
    figures(json.loads(Path(args.out).read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
