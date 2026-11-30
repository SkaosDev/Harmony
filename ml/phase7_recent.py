"""M3: a recent-state term in the personal energy layer (Phase 7 spec §3 M3, PROJECT.md §3
"Précisions Phase 7").

Baseline: the pure personal layer z + b (chronological, tau_E = 2, T = 2 days). Candidate:
z + b + beta * d * exp(-dt / h), where d is the last sampled answer strictly before t minus the mean
of the sampled answers of the 14 days before t (at least 5, else no term) and dt the hours since that
last answer; b is learned as today, the term is added at prediction only. In each outer fold, (h, beta)
is the pair of lowest summed energy log-loss on inner folds made of the fold's training participants
only. Series: 3 levels (main, decides) and 7 levels (reported only). Only aggregates leave this file
(data/results, git-ignored, and docs/figures).

    .venv/bin/python -W ignore ml/phase7_recent.py --out data/results/phase7-m3-cv.json
    .venv/bin/python -W ignore ml/phase7_recent.py --out data/results/phase7-m3-cv.json --figures-only
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

import features as F
from phase7_common import (DECAY, MINIMUM, RATE, RESULTS, SEEDS, TAU_E, auroc, auroc_by_bin,
                           auroc_by_fold, chronological, common_logits, criterion, load_waves,
                           log_loss, quantized, run, write_json)

# Grid and criterion fixed before the results (PROJECT.md §3, "Précisions Phase 7", M3).
HOURS = (1., 3., 6.)
BETAS = (0., .1, .2, .3, .5)
PAIRS = tuple((h, beta) for beta in BETAS for h in HOURS)
GAIN, MIN_FOLDS, FLOOR = .01, 4, -.01
WINDOW = 14                                 # days
HOUR_MS = 3_600_000
SERIES = {"3": quantized, "7": np.asarray}  # main (decides), secondary (reported only)
DT_BINS = {"<1 h": (0, 1), "1–3 h": (1, 3), "3–6 h": (3, 6), "6–12 h": (6, 12),
           "12–24 h": (12, 24), ">24 h": (24, np.inf)}


def name(pair) -> str:
    return f"h={pair[0]:g},beta={pair[1]:g}"


def column(series: str, pair) -> str:
    return f"s{series}:{name(pair)}"


def recent_state(times, answers, *, minimum=MINIMUM):
    """(d, dt) for each sampled answer: the last earlier answer (age > 0, within 14 days) minus the
    mean of the answers of the 14 days before t, and the hours since that last answer. NaN when fewer
    than `minimum` answers are in that window (no term)."""
    times = np.asarray(times, dtype=np.int64)
    answers = np.asarray(answers, dtype=float)
    age = (times[:, None] - times[None, :]) / F.DAY_MS
    past = (age > 0) & (age <= WINDOW)
    count = past.sum(axis=1)
    mean = (past @ answers) / count.clip(1)
    latest = np.where(past, times[None, :], np.iinfo(np.int64).min)
    last = len(times) - 1 - np.argmax(latest[:, ::-1], axis=1)   # latest time, then latest index
    enough = count >= minimum
    d = np.where(enough, answers[last] - mean, np.nan)
    dt = np.where(enough, (times - times[last]) / HOUR_MS, np.nan)
    return d, dt


def term(d, dt, h, beta):
    """beta * d * exp(-dt / h), 0 where there is no recent state."""
    d, dt = np.asarray(d, dtype=float), np.asarray(dt, dtype=float)
    known = np.isfinite(d)
    return np.where(known, beta * np.where(known, d, 0.) * np.exp(-np.where(known, dt, 0.) / h), 0.)


def prepare(train, test):
    test["z"], _ = common_logits(train, test, "arousal")
    return test


def score(person, take):
    t = person.t.to_numpy()[take]
    z = person.z.to_numpy()[take]
    columns = {}
    for series, levels in SERIES.items():
        answers = levels(person.arousal.to_numpy()[take])
        label, adjusted, _ = chronological(t, answers, z, TAU_E, DECAY)
        d, dt = recent_state(t, answers)
        columns[f"label{series}"] = label
        columns[f"s{series}:base"] = adjusted
        for pair in PAIRS:
            columns[column(series, pair)] = adjusted + term(d, dt, *pair)
    columns["label"] = columns["label3"]
    columns["dt"] = dt                      # the same for both series: it depends on times only
    return columns


def inner_losses(train, seeds=SEEDS):
    """{series: {pair: (summed log-loss, count)}} over the labelled answers of inner folds made of
    `train` only (run() refits the common models without each inner test group)."""
    rows = run(train, prepare, score, seeds=seeds)
    return {series: {pair: log_loss(rows[f"label{series}"], rows[column(series, pair)]) for pair in PAIRS}
            for series in SERIES}


def choose(losses) -> tuple:
    """Lowest summed log-loss; ties: smaller beta, then smaller h."""
    return min(PAIRS, key=lambda pair: (losses[pair][0], pair[1], pair[0]))


def simulate(table, seeds=SEEDS, log=None):
    """Outer rows of every pair, and per outer fold {series: (chosen pair, inner losses)}."""
    selections = []

    def prepare_outer(train, test):
        losses = inner_losses(train, seeds)
        selections.append({series: (choose(value), value) for series, value in losses.items()})
        return prepare(train, test)

    rows = run(table, prepare_outer, score, seeds=seeds, on_fold=log)
    return rows, selections


def with_chosen(rows, selections, series):
    """The series' rows with `label` = its label and `with_term` = the chosen pair of each fold."""
    part = rows.assign(label=rows[f"label{series}"], with_term=np.nan)
    for fold, selection in enumerate(selections, start=1):
        mask = part.fold == fold
        part.loc[mask, "with_term"] = part.loc[mask, column(series, selection[series][0])]
    return part


def summarize(rows, selections) -> dict:
    result = {"track": "M3", "settings": {
        "waves": ["D1", "D2"], "seeds": list(SEEDS), "answers_per_day": RATE, "T_days": DECAY,
        "tau_E": TAU_E, "window_days": WINDOW, "minimum": MINIMUM, "h_hours": list(HOURS),
        "beta": list(BETAS), "tie": "smaller beta, then smaller h",
        "criterion": f"AUROC all days: delta >= {GAIN} in >= {MIN_FOLDS}/5 folds, none below {FLOOR}",
        "main_series": "3", "dt_bins_hours": {k: [lo, None if hi == np.inf else hi]
                                              for k, (lo, hi) in DT_BINS.items()}}, "series": {}}
    for series in SERIES:
        part = with_chosen(rows, selections, series)
        base, chosen = auroc_by_fold(part, f"s{series}:base"), auroc_by_fold(part, "with_term")
        deltas = {fold: chosen[fold] - base[fold] for fold in base}
        labelled = part[part.label.notna()]
        by_dt, fixed = {}, {f"{beta:g}": {} for beta in BETAS[1:]}
        for bin_name, (lo, hi) in {**DT_BINS, "all": (0, np.inf)}.items():
            cell = labelled[(labelled.dt >= lo) & (labelled.dt < hi)]
            without, with_ = auroc(cell.label, cell[f"s{series}:base"]), auroc(cell.label, cell.with_term)
            by_dt[bin_name] = {"n": int(len(cell)), "baseline": without, "with_term": with_,
                               "gain": with_ - without}
            # Exploratory, not selected: the gain of each fixed beta > 0 at h = 3 h.
            for beta in BETAS[1:]:
                fixed[f"{beta:g}"][bin_name] = auroc(cell.label, cell[column(series, (3., beta))]) - without
        result["series"][series] = {
            "decides": series == "3",
            "folds": [{"fold": fold, "chosen": {"h": selection[series][0][0], "beta": selection[series][0][1]},
                       "inner_log_loss": {name(pair): {"sum": loss, "n": n}
                                          for pair, (loss, n) in selection[series][1].items()},
                       "auroc_baseline": base[fold], "auroc_with_term": chosen[fold], "delta": deltas[fold]}
                      for fold, selection in enumerate(selections, start=1)],
            "criterion": criterion(deltas, GAIN, MIN_FOLDS, floor=FLOOR),
            "pooled_by_dt": by_dt,
            "fixed_h3_gain_by_dt": fixed,
            "pooled_by_day": auroc_by_bin(part, [f"s{series}:base", "with_term"]),
        }
    return result


def figure(result) -> None:
    """m3-recent: AUROC with and without the term, and the gain, by time since the last answer."""
    import make_figures as mf
    import matplotlib.pyplot as plt

    main = result["series"]["3"]
    bins = list(DT_BINS)
    cells = [main["pooled_by_dt"][b] for b in bins]
    x = np.arange(len(bins))
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(mf.COL, 3.2), sharex=True,
                                 gridspec_kw={"height_ratios": [1.3, 1]})
    # The baseline is drawn on top, thin and dashed, so that it stays visible where the lines coincide.
    ax.plot(x, [c["with_term"] for c in cells], "o-", color=mf.OURS, lw=2.4, ms=6, mec="white", mew=0.6,
            label="With the recent-state term")
    ax.plot(x, [c["baseline"] for c in cells], "s--", color=mf.SHARED, lw=1.0, ms=3, mec="white", mew=0.4,
            label="Personal layer, z + b")
    mf.chance_line(ax)
    ax.set_ylim(0.45, max(0.9, max(c["with_term"] for c in cells) + 0.03))
    ax.set_ylabel("AUROC")
    ax.set_title("(a) Energy, 3 levels, 5 folds pooled", loc="left", color=mf.INK)
    ax.legend(loc="center left", handletextpad=0.3)
    mf.light_grid(ax)

    gains = [c["gain"] for c in cells]
    bx.plot(x, gains, "o-", color=mf.OURS, lw=2.4, ms=5, mec="white", mew=0.6, zorder=3)
    bx.axhline(0, color=mf.INK2, lw=0.6)
    fixed = main.get("fixed_h3_gain_by_dt", {})
    shades = ["#bcd8f5", "#8ab8ea", "#5b93d6", "#2f5f9e"]
    for shade, (beta, by_bin) in zip(shades, fixed.items()):
        bx.plot(x, [by_bin[b] for b in bins], "--", color=shade, lw=1, marker=".", ms=3,
                label=f"β = {beta}")
    values = gains + [v for by_bin in fixed.values() for b, v in by_bin.items() if b in bins]
    span = max(0.02, max(abs(v) for v in values) * 1.25)
    for i, c in enumerate(cells):
        bx.annotate(f"n={c['n']}", (i, -span), xytext=(0, 2), textcoords="offset points", ha="center",
                    va="bottom", fontsize=5.5, color=mf.INK2)
    bx.set_ylim(-span, span * 0.6)
    if fixed:
        bx.legend(loc="lower right", bbox_to_anchor=(1, 0.1), fontsize=5.5, ncol=2, handlelength=1.6,
                  title="Fixed β, h = 3 h (not selected)", title_fontsize=5.5)
    pairs = [(f["chosen"]["h"], f["chosen"]["beta"]) for f in main["folds"]]
    if len(set(pairs)) == 1:
        chosen = f"({pairs[0][0]:g} h, {pairs[0][1]:g}) chosen in all {len(pairs)} folds"
    else:
        chosen = "per fold: " + ", ".join(f"({h:g} h, {beta:g})" for h, beta in pairs)
    bx.set_title(f"(b) Gain of the term; (h, β) {chosen}", loc="left", color=mf.INK, fontsize=7)
    bx.set_ylabel("AUROC gain")
    bx.set_xticks(x, bins)
    bx.set_xlabel("Time since the last answer")
    mf.light_grid(bx)
    fig.tight_layout(h_pad=0.6)
    mf.save(fig, "m3-recent")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=RESULTS / "phase7-m3-cv.json")
    ap.add_argument("--figures-only", action="store_true", help="only re-draw the figure from --out")
    args = ap.parse_args()
    if not args.figures_only:
        start = time.time()
        log = lambda fold: print(f"M3: fold {fold} done ({time.time() - start:.0f} s)", file=sys.stderr, flush=True)
        rows, selections = simulate(load_waves(), log=log)
        result = summarize(rows, selections)
        result["runtime_seconds"] = round(time.time() - start, 1)
        write_json(args.out, result)
        print(json.dumps({series: {"chosen": [f["chosen"] for f in value["folds"]],
                                   "deltas": value["criterion"]["deltas"],
                                   "passed": value["criterion"]["passed"]}
                          for series, value in result["series"].items()}, indent=2))
    figure(json.loads(Path(args.out).read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
