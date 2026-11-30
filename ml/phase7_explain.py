"""E1 and E2 report figures (Phase 7 design §4).

E1, "what weighs": the public coefficients of app/Harmony/Resources/model_params.json only.
  e1-importances  standardized coefficients of the energy, pleasantness and stress blocks (the
                  pipeline standardizes its inputs: a coefficient is the change of the logit for
                  one standard deviation of the feature);
  e1-hour         probability of "above one's usual" over the 24 h of a weekday, other inputs at
                  their mean (contribution 0), watch model and clock-only model;
  e1-hr           the same against the heart rate of the last 30 and 60 min (raw_hr_30 = raw_hr_60),
                  other inputs at their mean, at 15:00 on a weekday.
  Contribution of feature j, as in the app: coef_j * (x_j - mean_j) / scale_j, an unknown x_j
  replaced by median_j; logit = intercept + sum of the contributions.
E2, "energy rhythm": the D-1 and D-2 feature tables (v2_D1.csv, v2_D2.csv), aggregates only.
  e2-rhythm       per participant, mean energy answer per local hour (KST) minus the participant's
                  mean; per hour, mean and interquartile range across participants, only for hours
                  with at least 10 participants (other hours are gaps, never 0). Counts per hour go
                  to data/results/phase7-e2-rhythm.json.

    .venv/bin/python -W ignore ml/phase7_explain.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import features as F

ROOT = Path(__file__).resolve().parent.parent
PARAMS = ROOT / "app" / "Harmony" / "Resources" / "model_params.json"
FEATURE_TABLES = ROOT / "data" / "features"
RHYTHM_JSON = ROOT / "data" / "results" / "phase7-e2-rhythm.json"
MIN_PARTICIPANTS = 10
FIXED_HOUR = 15.                     # e1-hr: 15:00 on a weekday

# The 17 features in four groups, with readable labels (within the group).
GROUPS = (
    ("Time of day", (("hour_sin", "Hour (sine)"), ("hour_cos", "Hour (cosine)"), ("weekend", "Weekend"))),
    ("Heart rate", (("z_hr_15", "Last 15 min, vs. usual"), ("z_hr_30", "Last 30 min, vs. usual"),
                    ("z_hr_60", "Last 60 min, vs. usual"), ("zb_hr_30", "Last 30 min, vs. usual at that time"),
                    ("raw_hr_30", "Last 30 min, bpm"), ("raw_hr_60", "Last 60 min, bpm"))),
    ("Steps", (("z_log_steps_15", "Last 15 min, vs. usual"), ("z_log_steps_30", "Last 30 min, vs. usual"),
               ("z_log_steps_60", "Last 60 min, vs. usual"), ("raw_log_steps_30", "Last 30 min, log count"),
               ("raw_log_steps_60", "Last 60 min, log count"))),
    ("Sleep", (("z_sleep_min", "Last night, vs. usual"), ("hours_since_wake", "Hours since waking"),
               ("sleep_unknown", "Night not recorded"))),
)
# Report name -> (watch block, clock-only block) of model_params.json; energy is the top level.
BLOCKS = {"Energy": (None, "time_only"), "Pleasantness": ("valence", "valence_time_only"),
          "Stress": ("stress", "stress_time_only")}


def sigmoid(z):
    return 1 / (1 + np.exp(-np.asarray(z, dtype=float)))


def block(params: dict, key: str | None) -> dict:
    return params if key is None else params[key]


# --- E1 ------------------------------------------------------------------------------------------

def contributions(params: dict, row) -> np.ndarray:
    """Term of each feature in the logit, as in the app: unknown (NaN) -> median, then
    coef * (x - mean) / scale."""
    x = np.asarray(row, dtype=float)
    x = np.where(np.isnan(x), params["medians"], x)
    return np.asarray(params["coefficients"]) * (x - np.asarray(params["means"])) / np.asarray(params["scales"])


def logit(params: dict, row) -> float:
    return float(params["intercept"] + contributions(params, row).sum())


def row_at_means(params: dict, **values) -> np.ndarray:
    """A row of the block's features at their training means (contribution 0), some of them set."""
    row = np.array(params["means"], dtype=float)
    for name, value in values.items():
        row[params["features"].index(name)] = value
    return row


def clock(hour: float, weekend: int = 0) -> dict:
    """hour_sin, hour_cos and weekend of a local hour, as `features.time_features`."""
    return {"hour_sin": np.sin(2 * np.pi * hour / 24), "hour_cos": np.cos(2 * np.pi * hour / 24),
            "weekend": weekend}


def hour_curve(params: dict, hours, weekend: int = 0) -> np.ndarray:
    """Probability over the hours of the day, other features at their mean."""
    return np.array([sigmoid(logit(params, row_at_means(params, **clock(h, weekend)))) for h in hours])


def heart_rate_curve(params: dict, bpm, hour: float = FIXED_HOUR, weekend: int = 0) -> np.ndarray:
    """Probability against raw_hr_30 = raw_hr_60 = bpm, at a fixed hour, others at their mean."""
    return np.array([sigmoid(logit(params, row_at_means(params, **clock(hour, weekend),
                                                         raw_hr_30=b, raw_hr_60=b))) for b in bpm])


def largest(params: dict, count: int = 3) -> list:
    """The `count` largest standardized coefficients (by size) of a block, with their sign."""
    order = np.argsort(-np.abs(params["coefficients"]))[:count]
    return [(params["features"][i], round(float(params["coefficients"][i]), 3)) for i in order]


# --- E2 ------------------------------------------------------------------------------------------

def energy_rhythm(table: pd.DataFrame, minimum: int = MIN_PARTICIPANTS) -> list:
    """Per local hour (KST): participants and answers, and across participants the mean and the
    25-75 % range of (person's mean answer in that hour - person's mean answer), only when at least
    `minimum` participants answered in that hour (else None)."""
    hour = (F.local_minute(table.t.to_numpy()) % 1440) // 60
    frame = pd.DataFrame({"participant": table.participant.to_numpy(), "hour": hour,
                          "energy": table.arousal.to_numpy(dtype=float)})
    frame["centred"] = frame.energy - frame.groupby("participant").energy.transform("mean")
    per_person = frame.groupby(["hour", "participant"]).centred.mean()
    answers = frame.groupby("hour").size()
    out = []
    for h in range(24):
        values = per_person.loc[h].to_numpy() if h in answers.index else np.array([])
        enough = len(values) >= minimum
        stat = lambda f: float(f(values)) if enough else None
        out.append({"hour": h, "participants": int(len(values)),
                    "answers": int(answers.get(h, 0)) if enough else None,     # never one person's count
                    "mean": stat(np.mean), "q25": stat(lambda v: np.percentile(v, 25)),
                    "q75": stat(lambda v: np.percentile(v, 75))})
    return out


def load_energy(folder: Path = FEATURE_TABLES) -> pd.DataFrame:
    """participant, t and energy answer of D-1 and D-2 (never D-3)."""
    return pd.concat([pd.read_csv(Path(folder) / f"v2_{wave}.csv", usecols=["participant", "t", "arousal"])
                      for wave in ("D1", "D2")], ignore_index=True)


# --- Figures -------------------------------------------------------------------------------------

def figure_importances(params, mf, plt):
    rows = []                                    # (label, feature or None for a group header)
    for name, members in GROUPS:
        rows.append((name, None))
        rows.extend(("   " + label, feature) for feature, label in members)
    y = np.arange(len(rows))[::-1]
    fig, axes = plt.subplots(1, len(BLOCKS), figsize=(mf.FULL, 3.0), sharey=True, sharex=True)
    for ax, (title, (key, _)) in zip(axes, BLOCKS.items()):
        coefficients = dict(zip(block(params, key)["features"], block(params, key)["coefficients"]))
        for yi, (_, feature) in zip(y, rows):
            if feature is not None:
                ax.barh(yi, coefficients[feature], height=.62, color=mf.OURS, zorder=2)
            elif yi != y[0]:
                ax.axhline(yi + .5, color=mf.INK2, lw=.4, zorder=1)      # between two groups
        ax.axvline(0, color=mf.INK2, lw=.6, zorder=1)
        ax.set_title(title, loc="left", color=mf.INK)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        mf.light_grid(ax, "x")
    axes[0].set_yticks(y, [label for label, _ in rows])
    for tick, (_, feature) in zip(axes[0].get_yticklabels(), rows):
        if feature is None:
            tick.set_fontweight("bold")
    axes[0].set_ylim(-.6, len(rows) - .4)
    axes[1].set_xlabel("Standardized coefficient (change of the logit for +1 s.d. of the input)")
    fig.tight_layout(w_pad=1.2)
    mf.save(fig, "e1-importances")


def figure_hour(params, mf, plt):
    hours = np.linspace(0, 24, 241)
    fig, axes = plt.subplots(1, 2, figsize=(mf.FULL, 1.9), sharey=True)
    for ax, (letter, title) in zip(axes, (("a", "Energy"), ("b", "Stress"))):
        watch, clock_only = (block(params, key) for key in BLOCKS[title])
        ax.plot(hours, hour_curve(watch, hours), color=mf.OURS, lw=1.6,
                label="Watch model, other inputs at their mean")
        ax.plot(hours, hour_curve(clock_only, hours), color=mf.SHARED, lw=1.2, label="Clock-only model")
        mf.chance_line(ax, label="")
        ax.set_xticks(range(0, 25, 3), [f"{h:02d}:00" for h in range(0, 25, 3)])
        ax.set_xlim(0, 24)
        ax.set_xlabel("Local time (weekday)")
        ax.set_title(f"({letter}) {title}", loc="left", color=mf.INK)
        mf.light_grid(ax)
    axes[0].set_ylabel("P(above one's usual)")
    axes[0].legend(loc="upper left", handlelength=1.6)
    fig.tight_layout(w_pad=1.5)
    mf.save(fig, "e1-hour")


def figure_heart_rate(params, mf, plt):
    bpm = np.linspace(50, 130, 161)
    fig, ax = plt.subplots(figsize=(mf.COL, 1.9))
    for title, colour, style in (("Energy", mf.OURS, "-"), ("Stress", mf.INK2, (0, (4, 2)))):
        p = heart_rate_curve(block(params, BLOCKS[title][0]), bpm)
        ax.plot(bpm, p, color=colour, lw=1.6 if title == "Energy" else 1.1, ls=style, label=title)
        ax.annotate(title, (bpm[-1], p[-1]), xytext=(4, 0), textcoords="offset points", va="center",
                    fontsize=7, color=mf.INK)
    mf.chance_line(ax, label="")
    ax.set_xlim(50, 130)
    ax.set_xlabel("Mean heart rate of the last 30 and 60 min (bpm)")
    ax.set_ylabel("P(above one's usual)")
    ax.set_title("15:00 on a weekday, other inputs at their mean", loc="left", color=mf.INK, fontsize=7)
    ax.legend(loc="upper left", handlelength=1.8)
    mf.light_grid(ax)
    mf.save(fig, "e1-hr")


def figure_rhythm(rhythm, mf, plt):
    x = np.array([row["hour"] for row in rhythm]) + .5
    value = lambda key: np.array([np.nan if row[key] is None else row[key] for row in rhythm])
    fig, ax = plt.subplots(figsize=(mf.COL, 1.9))
    ax.fill_between(x, value("q25"), value("q75"), color=mf.OURS, alpha=.18, lw=0,
                    label="Middle half of participants (25–75 %)")
    ax.plot(x, value("mean"), "o-", color=mf.OURS, lw=1.6, ms=3, mec="white", mew=.5,
            label="Mean across participants")
    ax.axhline(0, color=mf.INK2, lw=.6, zorder=0)
    shown = [row["participants"] for row in rhythm if row["mean"] is not None]
    ax.set_xticks(range(0, 25, 3), [f"{h:02d}" for h in range(0, 25, 3)])
    ax.set_xlim(0, 24)
    ax.set_xlabel(f"Local hour (hours with ≥ {MIN_PARTICIPANTS} participants; "
                  f"{min(shown)}–{max(shown)} per hour)")
    ax.set_ylabel("Energy answer minus\nthe person's mean")
    first = min(row["hour"] for row in rhythm if row["mean"] is not None)
    ax.annotate(f"fewer than {MIN_PARTICIPANTS}\nparticipants answered", (first / 2, 0), xytext=(0, -6),
                textcoords="offset points", ha="center", va="top", fontsize=6.3, color=mf.INK2)
    ax.legend(loc="upper left", handlelength=1.6)
    mf.light_grid(ax)
    mf.save(fig, "e2-rhythm")


def main():
    import make_figures as mf            # sets the report style on import
    import matplotlib.pyplot as plt
    from phase7_common import write_json

    params = json.loads(PARAMS.read_text(encoding="utf-8"))
    figure_importances(params, mf, plt)
    figure_hour(params, mf, plt)
    figure_heart_rate(params, mf, plt)
    rhythm = energy_rhythm(load_energy())
    write_json(RHYTHM_JSON, {"waves": ["D1", "D2"], "time_zone": "KST (UTC+9)",
                             "value": "mean energy answer in the hour minus the participant's mean",
                             "minimum_participants": MIN_PARTICIPANTS, "hours": rhythm})
    print(f"wrote {RHYTHM_JSON.relative_to(ROOT)}")
    figure_rhythm(rhythm, mf, plt)
    print(json.dumps({"largest_coefficients": {title: largest(block(params, key))
                                               for title, (key, _) in BLOCKS.items()},
                      "rhythm_hours_shown": [row["hour"] for row in rhythm if row["mean"] is not None]}))


if __name__ == "__main__":
    main()
