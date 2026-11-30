"""Shared pieces of the Phase 7 simulations (PROJECT.md §3, "Précisions Phase 7").

Each track (M2, M3, M5, M6, M7, ...) gives two functions to `run`:
- `prepare(train, test)` returns the test rows with the columns the track needs (for example the
  held-out common logits of `common_logits`), fitted on `train` only;
- `score(person, take)` returns a dict of arrays for the sampled answers `take` of one person,
  sorted by time, with at least a "label" array (NaN = no label yet).
`run` adds the fold, the seed, the participant and the day of use, and returns one row per
sampled answer. Nothing here prints a row of data: only aggregates leave these functions.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import features as F
from evaluate_v2 import TIME, fit, load, mixed_logits
from simulate_wp_b0 import chronological, quantized, rank_rows, sample
from train import folds

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = DATA / "results"
EMOPHONE = DATA / "emophone_data"          # the default of simulate_wp_b0.py does not exist

SEEDS = (0, 1, 2)
RATE = 2                                    # answers a day, the reference rhythm
DECAY = 2.0                                 # T (days), TODO 6.5
TAU_E, TAU_V = 2.0, 1.5                     # priors of the personal layer, TODO 6.5
MINIMUM = 5
BINS = {"1–3": (1, 3), "4–7": (4, 7), "4–14": (4, 14), "8–14": (8, 14), "15+": (15, None),
        "all": (1, None)}

__all__ = ["BINS", "DECAY", "EMOPHONE", "RATE", "RESULTS", "SEEDS", "TAU_E", "TAU_V", "TIME",
           "auroc", "auroc_by_bin", "auroc_by_fold", "chronological", "chronological_laplace",
           "common_logits", "criterion", "grid_ranks", "held_out", "load_waves", "log_loss",
           "person_ranks", "quantized", "run", "sigmoid", "write_json", "write_proof"]


def sigmoid(z):
    return 1 / (1 + np.exp(-np.asarray(z, dtype=float)))


def load_waves(folder: Path = DATA / "features", waves=("D1", "D2")) -> pd.DataFrame:
    return pd.concat([load(Path(folder), wave) for wave in waves], ignore_index=True)


def common_logits(train: pd.DataFrame, test: pd.DataFrame, target: str):
    """App-rule logits of `target` (arousal, valence or stress) for `test`: 17 features when
    raw_hr_30 is known, else time only, both fitted on `train` only. Returns (logits, models)."""
    if set(train.participant) & set(test.participant):
        raise ValueError("training and test participants overlap")
    body, time = fit(train, F.FEATURES_V2, target), fit(train, TIME, target)
    return mixed_logits(body, time, test, F.FEATURES_V2), (body, time)


def chronological_laplace(times, answers, z, tau, decay, *, minimum=MINIMUM):
    """`simulate_wp_b0.chronological` plus the posterior variance 1/H of b at its final value
    (Laplace). The label, logit and count are computed by `chronological` itself."""
    label, adjusted, count = chronological(times, answers, z, tau, decay, minimum=minimum)
    times, z = np.asarray(times), np.asarray(z, dtype=float)
    age = (times[:, None] - times[None, :]) / F.DAY_MS
    past = (age > 0) & (age <= 14)
    eligible = past & np.isfinite(label)[None, :]
    weights = eligible * np.exp(-np.where(eligible, age, 0) / decay)
    b = adjusted - z
    p = sigmoid(z[None, :] + b[:, None])
    hessian = (weights * p * (1 - p)).sum(axis=1) + 1 / tau**2
    return label, adjusted, count, 1 / hessian


def grid_ranks(person: pd.DataFrame, data: Path, models, columns, z_col: str, time_col: str):
    """Ranks of `z_col` (and of `time_col`) among the person's grid predictions of `models`, by the
    WP-B0 rule (`rank_rows`, at least 32 grid points, else the probability)."""
    renamed = person.assign(energy_z=person[z_col].to_numpy(), time_z=person[time_col].to_numpy())
    return np.array(list(rank_rows(renamed, data, models, columns))).reshape(-1, 2).T


def person_ranks(test: pd.DataFrame, models, z_col: str, data: Path = EMOPHONE) -> np.ndarray:
    """App rank of `z_col` for every row of `test`, person by person (`grid_ranks`: among the
    person's grid predictions of `models`, at least 32 points, else the probability)."""
    test = test.assign(_time_z=models[1].decision_function(test[list(TIME)].to_numpy()))
    out = pd.Series(np.nan, index=test.index)
    for _, person in test.groupby("participant", sort=True):
        person = person.sort_values("t", kind="stable")
        out.loc[person.index] = grid_ranks(person, data, models, F.FEATURES_V2, z_col, "_time_z")[0]
    return out.to_numpy()


def run(table: pd.DataFrame, prepare: Callable, score: Callable, *, seeds=SEEDS, rate=RATE,
        on_fold: Callable | None = None) -> pd.DataFrame:
    """Chronological simulation over the participant folds of `table` (see the module doc)."""
    frames = []
    for fold, (train, test) in enumerate(folds(table.participant), start=1):
        train, test = table.iloc[train], table.iloc[test]
        frames += _people(prepare(train, test.copy()), score, seeds, rate, fold)
        if on_fold:
            on_fold(fold)
    return pd.concat(frames, ignore_index=True)


def held_out(train: pd.DataFrame, test: pd.DataFrame, prepare: Callable, score: Callable, *, seeds=SEEDS,
             rate=RATE) -> pd.DataFrame:
    """`run` on another wave: models from `train` only, the people of `test` simulated as in a fold
    (fold 0). For the single D-3 check of a final candidate."""
    return pd.concat(_people(prepare(train, test.copy()), score, seeds, rate, 0), ignore_index=True)


def _people(prepared: pd.DataFrame, score: Callable, seeds, rate, fold: int) -> list:
    frames = []
    for participant, person in prepared.groupby("participant", sort=True):
        person = person.sort_values("t", kind="stable")
        days = F.local_minute(person.t.to_numpy()) // 1440
        for seed in seeds:
            take = sample(days, rate, np.random.default_rng(seed))
            columns = score(person, take)
            if "label" not in columns:
                raise ValueError("score() must return a 'label' array")
            frame = pd.DataFrame(columns)
            if len(frame) != len(take):
                raise ValueError("score() must return one value per sampled answer")
            frame.insert(0, "day", days[take] - days.min() + 1)
            frame.insert(0, "participant", participant)
            frame.insert(0, "seed", seed)
            frame.insert(0, "fold", fold)
            frames.append(frame)
    return frames


def _days(rows: pd.DataFrame, lo: int, hi: int | None) -> pd.DataFrame:
    keep = rows.day >= lo if hi is None else rows.day.between(lo, hi)
    return rows[keep & rows.label.notna()]


def auroc(label, score) -> float:
    label, score = np.asarray(label, dtype=float), np.asarray(score, dtype=float)
    keep = np.isfinite(label) & np.isfinite(score)
    if len(np.unique(label[keep])) < 2:
        return float("nan")
    return float(roc_auc_score(label[keep], score[keep]))


def auroc_by_fold(rows: pd.DataFrame, column: str, lo: int = 1, hi: int | None = None) -> dict:
    """AUROC of `column` per fold, pooling the fold's people and seeds, on days lo..hi."""
    part = _days(rows, lo, hi)
    return {int(fold): auroc(group.label, group[column]) for fold, group in part.groupby("fold")}


def auroc_by_bin(rows: pd.DataFrame, columns) -> dict:
    """Pooled AUROC (all folds) of each column per day bin of BINS, with the labelled count."""
    out = {}
    for name, (lo, hi) in BINS.items():
        part = _days(rows, lo, hi)
        out[name] = {"n": int(len(part)), **{col: auroc(part.label, part[col]) for col in columns}}
    return out


def log_loss(label, logit) -> tuple[float, int]:
    """Summed logistic log-loss and count over the labelled answers."""
    label, logit = np.asarray(label, dtype=float), np.asarray(logit, dtype=float)
    keep = np.isfinite(label)
    loss = np.logaddexp(0, logit[keep]) - label[keep] * logit[keep]
    return float(loss.sum()), int(keep.sum())


def criterion(deltas: dict, gain: float, min_folds: int = 4, floor: float | None = None) -> dict:
    """`gain` reached in at least `min_folds` folds and, when `floor` is given, no fold below it."""
    values = np.array([deltas[k] for k in sorted(deltas)], dtype=float)
    meeting = int(np.sum(values >= gain))
    passed = meeting >= min_folds and (floor is None or bool(np.all(values >= floor)))
    return {"deltas": {int(k): float(deltas[k]) for k in sorted(deltas)}, "folds_meeting": meeting,
            "min_folds": min_folds, "gain": gain, "floor": floor, "passed": bool(passed)}


def _inside_data(path: Path) -> Path:
    path = Path(path)
    if not path.resolve().is_relative_to(DATA.resolve()):
        raise ValueError(f"{path} must stay in data/ (git-ignored)")
    return path


def write_json(path: Path, payload) -> None:
    """Aggregates of a CV run (may be rewritten), always inside data/."""
    path = _inside_data(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_proof(path: Path, compute: Callable[[], dict]) -> dict:
    """The single D-3 result of a track: refused if the file exists; computed before the file is
    created, so an error leaves nothing that would block the retry."""
    path = _inside_data(path)
    if path.exists():
        raise FileExistsError(f"{path} exists: D-3 is evaluated only once per final candidate")
    payload = compute()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as proof:
        json.dump(payload, proof, indent=2, ensure_ascii=False)
    return payload
