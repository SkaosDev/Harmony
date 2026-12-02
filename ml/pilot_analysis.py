"""Pilot analysis (TODO 4.7-4.9, 6.15, docs/pilot-protocol.md section 7): aggregate tables only.

Reads the anonymous export of the app (Settings > Debug > Pilot > Export pilot data, format
harmony-pilot-2, kept in data/pilot/, never committed) and prints Markdown tables:
skip rate and "Did it fit?" over the week (4.7), MuSe suggestions (4.8), watch coverage (4.9),
check-ins (6.15, analysis WP-P of the design v2): answer rate, chronological AUROC of the common
model and of the personal layer by days of use, reward by queue strategy. Then a sensitivity table,
not in the protocol (protocol section 10.8): the week without the queues that log no start point.
Then, as exploratory (protocol sections 10.6-10.7, TODO 7.22): queues by start point (e0Source) and
before / after each installation during the pilot.

    python ml/pilot_analysis.py data/pilot/harmony-pilot.json [--install "label=day:HH:MM" ...]
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

FORMAT = "harmony-pilot-2"
RESAMPLES = 2000
SEED = 406
# Days of use of the chronological AUROC, fixed before the data (protocol section 7.3).
DAY_BINS = (("Days 1–3", 1, 3), ("Days 4–7", 4, 7), ("Whole week", 1, math.inf))
LIKE_BONUS = 0.2


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format") != FORMAT:
        raise ValueError(f"{path}: format {data.get('format')!r}, expected {FORMAT!r}")
    return data


def ratio(num, den):
    return num / den if den else math.nan


def decisions(queues, suggestion=None):
    """Skip and finish events of the queues (a song left between 30 s and its end gives none);
    `suggestion` keeps only MuSe suggestions (True) or library songs (False)."""
    events = []
    for queue in queues:
        is_suggestion = {item["position"]: item["suggestion"] for item in queue["items"]}
        events += [e["event"] for e in queue["events"]
                   if e["event"] in ("skip", "finish") and suggestion in (None, is_suggestion[e["position"]])]
    return events


def skip_rate(queues, suggestion=None):
    events = decisions(queues, suggestion)
    return ratio(events.count("skip"), len(events))


def answered(queues):
    return [q for q in queues if q.get("fit") in ("yes", "no")]


def fit_rate(queues):
    answers = answered(queues)
    return ratio(sum(q["fit"] == "yes" for q in answers), len(answers))


def bootstrap(queues, metric, key="day", seed=SEED):
    """95 % interval of metric over the week, days resampled (protocol section 7.4): pilot days for
    the queues, days of use (`key="dayOfUse"`) for the check-ins."""
    days = sorted({q[key] for q in queues})
    if not days:
        return (math.nan, math.nan)
    groups = [[q for q in queues if q[key] == day] for day in days]
    rng = np.random.default_rng(seed)
    values = np.asarray([metric([q for i in rng.integers(len(groups), size=len(groups)) for q in groups[i]])
                         for _ in range(RESAMPLES)])
    values = values[~np.isnan(values)]
    if not len(values):
        return (math.nan, math.nan)
    low, high = np.percentile(values, [2.5, 97.5])
    return (float(low), float(high))


def week(queues):
    """TODO 4.7: skip and fit rates over the week; every pilot day uses the watch (TODO 4.4)."""
    return {
        "days": len({q["day"] for q in queues}),
        "queues": len(queues),
        "decided": len(decisions(queues)),
        "skip_rate": skip_rate(queues),
        "skip_ci": bootstrap(queues, skip_rate),
        "answer_rate": ratio(len(answered(queues)), len(queues)),
        "fit_rate": fit_rate(queues),
        "fit_ci": bootstrap(queues, fit_rate),
    }


def auroc(pairs, probability):
    """AUROC of `probability` ("pCommonBefore" or "pPersonalBefore") against the label; NaN with a
    single label value."""
    above = np.asarray([p[probability] for p in pairs if p["labelEnergy"]])
    below = np.asarray([p[probability] for p in pairs if not p["labelEnergy"]])
    if not len(above) or not len(below):
        return math.nan
    # Share of (above, below) pairs ranked in the right order, ties counted half (Mann-Whitney).
    diff = above[:, None] - below[None, :]
    return float(((diff > 0).sum() + 0.5 * (diff == 0).sum()) / diff.size)


def gain(pairs):
    return auroc(pairs, "pPersonalBefore") - auroc(pairs, "pCommonBefore")


def labelled(pairs):
    """Answers with a label and both probabilities (an answer given on the lock screen gets them
    at the next opening of the app)."""
    return [p for p in pairs if p.get("labelEnergy") is not None
            and p.get("pCommonBefore") is not None and p.get("pPersonalBefore") is not None]


def chronological(pairs):
    """TODO 6.15: AUROC of the common model and of the personal layer, each answer predicted from
    the earlier ones only (decision D8), by days of use; same resamples for the three intervals."""
    rows = []
    for name, first, last in DAY_BINS:
        part = [p for p in labelled(pairs) if first <= p["dayOfUse"] <= last]
        rows.append({
            "bin": name, "n": len(part), "above": sum(p["labelEnergy"] for p in part),
            "common": auroc(part, "pCommonBefore"),
            "common_ci": bootstrap(part, lambda ps: auroc(ps, "pCommonBefore"), key="dayOfUse"),
            "personal": auroc(part, "pPersonalBefore"),
            "personal_ci": bootstrap(part, lambda ps: auroc(ps, "pPersonalBefore"), key="dayOfUse"),
            "difference": gain(part),
            "difference_ci": bootstrap(part, gain, key="dayOfUse"),
        })
    return rows


def reward(queue):
    """Reward of a queue, rule of the app (`QueueBandit.reward`, design v2 section 4.6): "Did it
    fit?" yes 1, no 0; without an answer, 1 - share of skips among skipped or finished songs;
    +0.2 per like, at most 1. None with neither an answer nor a skipped or finished song."""
    events = [e["event"] for e in queue["events"]]
    decided = [e for e in events if e in ("skip", "finish")]
    if queue.get("fit") in ("yes", "no"):
        base = 1.0 if queue["fit"] == "yes" else 0.0
    elif decided:
        base = 1 - decided.count("skip") / len(decided)
    else:
        return None
    return min(1.0, base + LIKE_BONUS * events.count("like"))


def mean_reward(queues):
    rewards = [r for r in map(reward, queues) if r is not None]
    return float(np.mean(rewards)) if rewards else math.nan


def strategies(queues):
    """TODO 6.15: mean reward of the queues of each logged strategy (S1 only during the pilot)."""
    rows = []
    for strategy in sorted({q["strategy"] for q in queues if q.get("strategy")}):
        part = [q for q in queues if q.get("strategy") == strategy]
        rows.append({"strategy": strategy, "n": sum(reward(q) is not None for q in part),
                     "mean": mean_reward(part), "ci": bootstrap(part, mean_reward)})
    return rows


# Sensitivity, not in the protocol (added after the export, protocol section 10.8): the scripted
# Stress queue of Debug › Video (made for the presentation video, not real use) logs no start point,
# so the week is measured again without the queues that have none. The tables above keep every queue.
def sensitivity(queues):
    kept = [q for q in queues if q.get("e0Source") is not None]
    return {**week(kept), "left_out": len(queues) - len(kept),
            "reward": mean_reward(kept), "reward_ci": bootstrap(kept, mean_reward)}


# Exploratory part (protocol sections 10.6 and 10.7, TODO 7.22), marked as such in the tables.
SOURCES = ("rank", "raw", "personal")        # where a queue's start point came from (e0Source)
NOT_LOGGED = "not logged"                    # queues exported before the field existed
# Installations during the pilot: (label, pilot day, hour, minute). Section 10.7 lists the others,
# given on the command line.
INSTALLS = (("Active build (§10.6)", 1, 18, 20),)


def queue_measures(queues):
    """Skip rate, "Yes" rate and mean reward of some queues, with their 95 % intervals (days)."""
    return {"n": len(queues),
            "skip_rate": skip_rate(queues), "skip_ci": bootstrap(queues, skip_rate),
            "fit_rate": fit_rate(queues), "fit_ci": bootstrap(queues, fit_rate),
            "reward": mean_reward(queues), "reward_ci": bootstrap(queues, mean_reward)}


def by_source(queues):
    """Exploratory: queues that start from the rank, the raw probability or the personal estimate."""
    sources = [s for s in SOURCES if any(q.get("e0Source") == s for q in queues)]
    sources += sorted({q["e0Source"] for q in queues if q.get("e0Source") not in (None, *SOURCES)})
    rows = [{"source": s, **queue_measures([q for q in queues if q.get("e0Source") == s])} for s in sources]
    missing = [q for q in queues if q.get("e0Source") is None]
    return rows + ([{"source": NOT_LOGGED, **queue_measures(missing)}] if missing else [])


def queue_side(queue, day, hour, minute):
    """"before" or "after" an installation at (day, hour:minute). The export keeps the hour only, so
    a queue of the installation's hour is left out (None), unless the installation was on the hour."""
    when = (queue["day"], queue["hour"])
    if when < (day, hour):
        return "before"
    if when > (day, hour) or minute == 0:
        return "after"
    return None


def check_in_side(pair, day, hour, minute):
    """Same for an answer, which keeps its day of use only: the day of the installation is left out
    unless it was at midnight. The day of use is taken as the pilot day: both start on 26 Nov
    (questions switched on that day, section 10)."""
    if pair["dayOfUse"] < day:
        return "before"
    if pair["dayOfUse"] > day or (hour, minute) == (0, 0):
        return "after"
    return None


def before_after(data, install):
    """Exploratory: queues and answers before and after one installation."""
    label, day, hour, minute = install
    rows = []
    for side in ("before", "after"):
        queues = [q for q in data["queues"] if queue_side(q, day, hour, minute) == side]
        pairs = labelled([p for p in data["checkIns"] if check_in_side(p, day, hour, minute) == side])
        rows.append({"install": label, "side": side, **queue_measures(queues), "labelled": len(pairs),
                     "common": auroc(pairs, "pCommonBefore"), "personal": auroc(pairs, "pPersonalBefore")})
    return rows


def parse_install(text):
    """"label=day:HH:MM" of the command line, one per installation listed in section 10.7."""
    label, _, when = text.rpartition("=")
    day, hour, minute = (int(part) for part in when.split(":"))
    if not (day >= 1 and 0 <= hour < 24 and 0 <= minute < 60):
        raise ValueError(f"{text!r}: expected label=day:HH:MM")
    return (label or f"Day {day}, {hour:02d}:{minute:02d}", day, hour, minute)


def summary(data, installs=INSTALLS):
    queues = data["queues"]
    items = [item for q in queues for item in q["items"]]
    watch = data["watch"]
    pairs, prompts = data["checkIns"], data["prompts"]
    sent = prompts["answered"] + prompts["notNow"] + prompts["ignored"]
    return {
        "week": week(queues),
        "muse": {  # TODO 4.8
            "queues_with_suggestion": (sum(any(i["suggestion"] for i in q["items"]) for q in queues), len(queues)),
            "suggested_songs": (sum(i["suggestion"] for i in items), len(items)),
            "skip_suggestions": (decisions(queues, True).count("skip"), len(decisions(queues, True))),
            "skip_library": (decisions(queues, False).count("skip"), len(decisions(queues, False))),
        },
        "watch": {  # TODO 4.9
            "nights_known": (watch["nightsKnown"], data["days"]),
            "hours_with_hr": (watch["hoursWithHR"], watch["hours"]),
            "time_fallback": (sum(q.get("stateMode") == "timeOnly" for q in queues), len(queues)),
        },
        "checkins": {  # TODO 6.15
            "prompts": prompts,
            "answer_rate": ratio(prompts["answered"], sent),
            "sent": sent,
            "answers": len(pairs),
            "labelled": len(labelled(pairs)),
            "auroc": chronological(pairs),
        },
        "strategies": strategies(queues),  # TODO 6.15
        "sensitivity": sensitivity(queues),  # not in the protocol (section 10.8)
        "exploratory": {  # TODO 7.22
            "sources": by_source(queues),
            "installs": [row for install in installs for row in before_after(data, install)],
        },
    }


def number(value):
    return "–" if math.isnan(value) else f"{value:.2f}"


def interval(value, ci):
    return f"{number(value)} [{number(ci[0])}, {number(ci[1])}]"


def cell(value, ci):
    return "–" if math.isnan(value) else interval(value, ci)


def week_table(table, title):
    rows = [
        ("Days with a queue", table["days"]),
        ("Queues", table["queues"]),
        ("Songs skipped or finished", table["decided"]),
        ("Skip rate (< 30 s)", interval(table["skip_rate"], table["skip_ci"])),
        ("\"Did it fit?\" answered", number(table["answer_rate"])),
        ("\"Yes\" among answers", interval(table["fit_rate"], table["fit_ci"])),
    ]
    lines = [f"**{title}**", "", "| | Week [95 % CI, days] |", "|---|---:|"]
    return "\n".join(lines + [f"| {name} | {value} |" for name, value in rows])


def sensitivity_table(table, title):
    return "\n".join([week_table(table, title),
                      f"| Queues left out (no start point logged) | {table['left_out']} |",
                      f"| Mean reward | {cell(table['reward'], table['reward_ci'])} |"])


def count_table(rows, title):
    lines = [f"**{title}**", "", "| | Count | Share |", "|---|---:|---:|"]
    lines += [f"| {name} | {num}/{den} | {number(ratio(num, den))} |" for name, (num, den) in rows]
    return "\n".join(lines)


def auroc_table(rows, title):
    lines = [f"**{title}**", "",
             "| Days of use | Labelled answers | Above the usual | Common [95 % CI] | Personal [95 % CI] "
             "| Personal − common [95 % CI] |",
             "|---|---:|---:|---:|---:|---:|"]
    lines += [f"| {r['bin']} | {r['n']} | {r['above']} | {cell(r['common'], r['common_ci'])} "
              f"| {cell(r['personal'], r['personal_ci'])} | {cell(r['difference'], r['difference_ci'])} |"
              for r in rows]
    return "\n".join(lines)


def strategy_table(rows, title):
    lines = [f"**{title}**", "", "| Strategy | Queues with a reward | Mean reward [95 % CI, days] |", "|---|---:|---:|"]
    return "\n".join(lines + [f"| {r['strategy']} | {r['n']} | {cell(r['mean'], r['ci'])} |" for r in rows])


def source_table(rows, title):
    lines = [f"**{title}**", "", "| Start point | Queues | Skip rate [95 % CI] | \"Yes\" [95 % CI] "
             "| Mean reward [95 % CI] |", "|---|---:|---:|---:|---:|"]
    return "\n".join(lines + [f"| {r['source']} | {r['n']} | {cell(r['skip_rate'], r['skip_ci'])} "
                              f"| {cell(r['fit_rate'], r['fit_ci'])} | {cell(r['reward'], r['reward_ci'])} |"
                              for r in rows])


def install_table(rows, title):
    lines = [f"**{title}**", "", "| Installation | Side | Queues | Skip rate [95 % CI] | \"Yes\" [95 % CI] "
             "| Mean reward [95 % CI] | Labelled answers | Common AUROC | Personal AUROC |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    return "\n".join(lines + [f"| {r['install']} | {r['side']} | {r['n']} | {cell(r['skip_rate'], r['skip_ci'])} "
                              f"| {cell(r['fit_rate'], r['fit_ci'])} | {cell(r['reward'], r['reward_ci'])} "
                              f"| {r['labelled']} | {number(r['common'])} | {number(r['personal'])} |"
                              for r in rows])


def markdown(result):
    muse, watch, checkins = result["muse"], result["watch"], result["checkins"]
    prompts, sent = checkins["prompts"], checkins["sent"]
    return "\n\n".join([
        week_table(result["week"], "TODO 4.7 — over the week"),
        sensitivity_table(result["sensitivity"],
                          "Sensitivity, not in the protocol (added after the export, §10.8) — queues with a "
                          "logged start point only (the scripted Debug › Video queues have none)"),
        count_table([("Queues with ≥ 1 MuSe suggestion", muse["queues_with_suggestion"]),
                     ("Songs that are MuSe suggestions", muse["suggested_songs"]),
                     ("Skip rate, MuSe suggestions", muse["skip_suggestions"]),
                     ("Skip rate, library songs", muse["skip_library"])], "TODO 4.8 — MuSe fallback"),
        count_table([("Nights with known sleep", watch["nights_known"]),
                     ("Hours with a heart rate", watch["hours_with_hr"]),
                     ("Queues started from the time of day only", watch["time_fallback"])],
                    "TODO 4.9 — watch coverage"),
        count_table([("Answered", (prompts["answered"], sent)),
                     ("\"Not now\"", (prompts["notNow"], sent)),
                     ("Ignored", (prompts["ignored"], sent)),
                     ("Answers with a label", (checkins["labelled"], checkins["answers"]))],
                    f"TODO 6.15 — questions (still waiting at the export: {prompts['waiting']})"),
        auroc_table(checkins["auroc"], "TODO 6.15 — chronological AUROC, \"above the usual\""),
        strategy_table(result["strategies"], "TODO 6.15 — reward by queue strategy"),
        source_table(result["exploratory"]["sources"],
                     "Exploratory (protocol §10.6) — queues by start point (e0Source)"),
        install_table(result["exploratory"]["installs"],
                      "Exploratory (protocol §10.6–10.7) — before and after each installation "
                      "(queues of the installation's hour and answers of its day left out)"),
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("export", nargs="?", default="data/pilot/harmony-pilot.json")
    parser.add_argument("--install", action="append", default=[], type=parse_install,
                        metavar="LABEL=DAY:HH:MM",
                        help="an installation of protocol §10.7 (pilot day and time), repeatable")
    args = parser.parse_args()
    print(markdown(summary(load(args.export), INSTALLS + tuple(args.install))))


if __name__ == "__main__":
    main()
