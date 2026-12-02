"""Pilot figures (TODO 7.21 C1 and 7.1 M1): aggregates of the pilot export only, PDF + SVG in
docs/figures/, no date and no raw value.

    python ml/pilot_figures.py data/pilot/harmony-pilot.json

Reads the export (format harmony-pilot-2, data/pilot/, never committed) through pilot_analysis and
draws:
- pilot-week: skip rate and "Yes" to "Did it fit?" over the week, 95 % intervals (days resampled),
  and the same without the queues that log no start point (sensitivity, protocol section 10.8);
- pilot-m1: chronological AUROC of the common model and of the personal layer by days of use, with
  their intervals, and the WP-B0 simulation (EmoPhone, 2 answers a day) dashed where it has a value;
- pilot-strategies: mean reward of each queue strategy, with intervals;
- pilot-watch: watch coverage (nights with sleep, hours with a heart rate, queues from the time only).
The pilot asks about energy only (protocol section 10.1), so M1 has no pleasantness series.
"""
import argparse
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                  # noqa: E402

import make_figures as mf                                        # noqa: E402
import pilot_analysis as P                                       # noqa: E402

# WP-B0 simulation, PROJECT.md section 6.8 (model v3, T = 2, tau_E = 2, 3 levels, 2 answers a day):
# (common model, personal layer in shadow). The simulation has no "first week" bin.
SIMULATION = {"Days 1–3": (0.511, 0.511), "Days 4–7": (0.534, 0.736)}


def _finite(value):
    return value is not None and not math.isnan(value)


def _errorbar(ax, x, y, ci, color, label=None, marker="o"):
    """A point with its interval; nothing drawn for an undefined value (NaN)."""
    if not _finite(y):
        return False
    low, high = ci
    yerr = [[y - low], [high - y]] if _finite(low) and _finite(high) else None
    ax.errorbar([x], [y], yerr=yerr, fmt=marker, color=color, ms=4, lw=0.9, capsize=2, label=label)
    return True


def week(result):
    """Skip rate and "Yes" rate over the week, with the sensitivity of protocol section 10.8 (queues
    with a logged start point only) as hollow markers just below."""
    table, kept = result["week"], result["sensitivity"]
    names = ("Songs skipped (< 30 s)", "“Yes” to Did it fit?")
    rows = [(names[0], table["skip_rate"], table["skip_ci"]), (names[1], table["fit_rate"], table["fit_ci"])]
    sensitivity = [(names[0], kept["skip_rate"], kept["skip_ci"]), (names[1], kept["fit_rate"], kept["fit_ci"])]
    fig, ax = plt.subplots(figsize=(mf.COL, 1.7))
    drawn = set()
    for offset, series, face, label in ((0, rows, mf.OURS, f"All {table['queues']} queues (protocol)"),
                                        (0.25, sensitivity, "white",
                                         f"Without the {kept['left_out']} queues with no start point (sensitivity)")):
        for y, (_, value, ci) in enumerate(series):
            if _finite(value):
                low, high = ci
                ax.errorbar([value], [y + offset], xerr=[[value - low], [high - value]] if _finite(low) else None,
                            fmt="o", color=mf.OURS, mfc=face, ms=4, lw=0.9, capsize=2,
                            label=None if label in drawn else label)
                drawn.add(label)
    ax.set_yticks(range(len(rows)), list(names))
    ax.set_ylim(-0.6, len(rows) - 0.15)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel(f"Share over the week, 95 % interval (days resampled); {table['days']} days with a queue")
    mf.light_grid(ax, "x")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=1, fontsize=6.5)
    mf.save(fig, "pilot-week")
    return {**{name: value for name, value, _ in rows},
            **{f"{name}, sensitivity": value for name, value, _ in sensitivity}}


def m1(result):
    """TODO 7.1: chronological AUROC of the common model and of the personal layer by days of use."""
    rows = result["checkins"]["auroc"]
    fig, ax = plt.subplots(figsize=(mf.COL, 2.1))
    drawn = {}
    for x, row in enumerate(rows):
        common = _errorbar(ax, x - 0.12, row["common"], row["common_ci"], mf.SHARED,
                           "Common model (pilot)" if "common" not in drawn else None)
        personal = _errorbar(ax, x + 0.12, row["personal"], row["personal_ci"], mf.OURS,
                             "Personal layer (pilot)" if "personal" not in drawn else None)
        if common:
            drawn["common"] = True
        if personal:
            drawn["personal"] = True
        if row["bin"] in SIMULATION:
            for offset, value, color in zip((-0.12, 0.12), SIMULATION[row["bin"]], (mf.SHARED, mf.OURS)):
                ax.plot([x + offset - 0.1, x + offset + 0.1], [value, value], color=color, lw=1, ls=(0, (3, 2)),
                        label="Simulation, EmoPhone (2 answers a day)" if "sim" not in drawn else None)
                drawn["sim"] = True
    mf.chance_line(ax)
    ax.set_xticks(range(len(rows)), [f"{row['bin']}\nn = {row['n']}" for row in rows])
    ax.set_xlim(-0.5, len(rows) - 0.5)
    ax.set_ylim(0, 1)
    ax.set_ylabel("AUROC, “more energy than usual”")
    mf.light_grid(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=6.5)
    mf.save(fig, "pilot-m1")
    return {row["bin"]: (row["common"], row["personal"]) for row in rows}


def strategies(result):
    """Mean reward of each queue strategy chosen by the bandit."""
    rows = result["strategies"]
    fig, ax = plt.subplots(figsize=(mf.COL, 0.5 + 0.35 * max(len(rows), 1)))
    for y, row in enumerate(rows):
        if _finite(row["mean"]):
            low, high = row["ci"]
            ax.errorbar([row["mean"]], [y], xerr=[[row["mean"] - low], [high - row["mean"]]] if _finite(low) else None,
                        fmt="o", color=mf.OURS, ms=4, lw=0.9, capsize=2)
    ax.set_yticks(range(len(rows)), [f"{row['strategy'].upper()} (n = {row['n']})" for row in rows])
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("Mean reward of a queue, 95 % interval (days resampled)")
    mf.light_grid(ax, "x")
    mf.save(fig, "pilot-strategies")
    return {row["strategy"]: row["mean"] for row in rows}


def watch(result):
    """Watch coverage over the week."""
    watch = result["watch"]
    rows = [("Nights with known sleep", watch["nights_known"]),
            ("Hours with a heart rate", watch["hours_with_hr"]),
            ("Queues from the time of day only", watch["time_fallback"])]
    shares = [P.ratio(num, den) for _, (num, den) in rows]
    fig, ax = plt.subplots(figsize=(mf.COL, 1.4))
    for y, ((name, (num, den)), share) in enumerate(zip(rows, shares)):
        if _finite(share):
            ax.barh(y, share, color=mf.OURS, height=0.55)
        ax.annotate(f"{num} / {den}", (min(share, 1) if _finite(share) else 0, y), xytext=(3, 0),
                    textcoords="offset points", va="center", color=mf.INK, fontsize=6.5)
    ax.set_yticks(range(len(rows)), [name for name, _ in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.15)
    ax.set_xlabel("Share over the pilot")
    mf.light_grid(ax, "x")
    mf.save(fig, "pilot-watch")
    return dict(zip([name for name, _ in rows], shares))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("export", nargs="?", default="data/pilot/harmony-pilot.json")
    args = parser.parse_args()
    result = P.summary(P.load(args.export))
    for figure in (week, m1, strategies, watch):
        figure(result)


if __name__ == "__main__":
    main()
