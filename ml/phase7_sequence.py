"""M4: the minute-by-minute heart rate and steps of the last hour (Phase 7 spec §3 M4, PROJECT.md §3
"Précisions Phase 7").

Sequences, cached in data/features/seq_<wave>.npz (git-ignored): one per row of v2_<wave>.csv, in its
order. The 60 one-minute bins of (t − 60 min, t]: bin k = (t − (60 − k) min, t − (59 − k) min], k = 0 oldest.
- hr: mean of the raw heart-rate readings of the bin (Fitbit, 1 / 5 s), z-scored with the reference of
  z_hr_30 (features.past_reference on the 30-min grid of the 14 days before t, >= 7 distinct days). Unknown
  (NaN) without a reading in the bin; without a reference, the whole channel is unknown.
- steps: log(1 + steps of the bin); 0 when the watch is worn in the bin (a heart rate in it) without a step
  record, unknown (NaN) with neither: the rule of features.window_values, per minute.
- hr_known, steps_known: the masks (ref_known: the reference exists). Unknown is never 0.
Models, target arousal_high. As in the app, only the rows with recent heart rate (raw_hr_30 known: the app
uses its body model) are scored by a sequence model, which is fitted on those rows only; the other rows
keep the LR v3 time-only logit in every model, LR v3 included.
- (i) MLPClassifier on [hr, steps, hr_known, steps_known, hour_sin, hour_cos, weekend] (243 inputs), hidden
  (16,) or (32,), alpha in {1e-3, 1e-2, 1e-1}, adam, max_iter 200, random_state 0.
- (ii) fixed filters: in windows of 5, 15 and 30 min (stride 5 min, the last one ending at t: 12 + 10 + 7
  windows), the mean, the least-squares slope (per minute) and the sd (ddof 0) of each channel on its known
  minutes only (mean unknown without a known minute; slope and sd with fewer than two), and the coverage
  (share of known minutes), + the 3 time features (235 inputs) -> LogisticRegression, C in {0.01, 0.1, 1}.
Unknown values: an unknown heart rate (a minute or a window mean) enters as 0, the personal usual level
after z-scoring; any other unknown input as the mean of the training rows, i.e. 0 after standardization
(SimpleImputer then StandardScaler, fitted on the training rows only). Its mask or coverage is always an
input as well.
Selection: in each outer fold (train.folds on D-1 + D-2), the setting of best mean inner AUROC (app rule)
over inner folds made of the outer training participants only (train.folds again); ties: grid order.
Reference: LR v3, app rule (evaluate_v2.fit + mixed_logits), refitted on each outer training set.
Criterion (fixed before the results): candidate = the better of (i) and (ii) by mean outer AUROC; it goes
to D-3 only if its AUROC beats LR v3 by >= +0.01 in >= 4 of the 5 folds; then, once, D-3 AUROC >= LR v3.
Only aggregates leave this file (data/results, git-ignored, and docs/figures).

    .venv/bin/python -W ignore ml/phase7_sequence.py --out data/results/phase7-m4-cv.json
    .venv/bin/python -W ignore ml/phase7_sequence.py --out data/results/phase7-m4-cv.json --figures-only
    # Lead only, once, and only if the CV criterion passed:
    .venv/bin/python -W ignore ml/phase7_sequence.py --out data/results/phase7-m4-cv.json --confirm-d3
"""
from __future__ import annotations

import argparse
import json
import sys
import time as clock
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import features as F
from evaluate_v2 import fit, logits, mixed_logits
from explore_d1 import read_participant
from phase7_common import DATA, EMOPHONE, RESULTS, TIME, auroc, criterion, load_waves, write_json, write_proof
from train import folds

# The outer MLPs' iteration counts are reported instead (max_iter reached or not).
warnings.filterwarnings("ignore", category=ConvergenceWarning)
warnings.filterwarnings("ignore", message="Unknown solver options: iprint")

# Settings fixed before the results (PROJECT.md §3, "Précisions Phase 7", M4).
MINUTES = 60
WINDOWS = (5, 15, 30)                       # filter lengths, minutes
STRIDE = 5                                  # filter stride, minutes
HIDDEN = ((16,), (32,))
ALPHAS = (1e-3, 1e-2, 1e-1)
CS = (.01, .1, 1.)
MAX_ITER = 200                              # MLPClassifier default
SEED = 0
GAIN, MIN_FOLDS = .01, 4
BLOCK = 5                                   # permutation importance: blocks of 5 minutes ...
REPEATS = 5                                 # ... each permuted 5 times
GATE, LABEL = "raw_hr_30", "arousal_high"
CHANNELS = ("hr", "steps", "hr_known", "steps_known")
SEQ_KEYS = CHANNELS + ("ref_known",)
SEQ_DIR = DATA / "features"
EMPTY = pd.DataFrame({"timestamp": np.array([], dtype=np.int64), "value": np.array([])})


# --- Sequences ---------------------------------------------------------------------------------------

def binned(ts, values, t, minutes=MINUTES):
    """Count and sum of the readings (ts sorted) in each one-minute bin of (t − minutes, t], per answer."""
    t = np.asarray(t, dtype=np.int64)
    edges = t[:, None] - (minutes - np.arange(minutes + 1))[None, :] * F.MIN_MS
    index = np.searchsorted(np.asarray(ts, dtype=np.int64), edges, "right")
    total = np.r_[0., np.cumsum(np.asarray(values, dtype=float))]
    return np.diff(index, axis=1), np.diff(total[index], axis=1)


def answer_sequences(answer_t, hr_ts, hr_v, st_ts, st_v):
    """The sequences of one participant at each answer time (ms UTC); see the module doc."""
    answer_t = np.asarray(answer_t, dtype=np.int64)
    hr_ts, st_ts = np.asarray(hr_ts, dtype=np.int64), np.asarray(st_ts, dtype=np.int64)
    order, st_order = np.argsort(hr_ts, kind="stable"), np.argsort(st_ts, kind="stable")
    hr_ts, hr_v = hr_ts[order], np.asarray(hr_v, dtype=float)[order]
    st_ts, st_v = st_ts[st_order], np.asarray(st_v, dtype=float)[st_order]
    hr_count, hr_sum = binned(hr_ts, hr_v, answer_t)
    st_count, st_sum = binned(st_ts, st_v, answer_t)

    # The reference of z_hr_30, exactly as features.participant_features computes it.
    hr5_ts, hr5_v = F.resample_hr(hr_ts, hr_v)
    grid_t = F.grid_points(answer_t.min() - F.REFERENCE_DAYS * F.DAY_MS, answer_t.max())
    grid = F.window_values(hr5_ts, hr5_v, st_ts, st_v, grid_t)["hr_30"]
    grid_days = F.local_minute(grid_t) // 1440
    ref = np.array([F.past_reference(t, grid_t, grid, grid_days) for t in answer_t], dtype=float).reshape(-1, 2)

    with np.errstate(invalid="ignore", divide="ignore"):
        minute_hr = np.where(hr_count > 0, hr_sum / np.maximum(hr_count, 1), np.nan)
    hr = F.zscore(minute_hr, ref[:, :1], ref[:, 1:])
    steps_known = (hr_count > 0) | (st_count > 0)
    return {"hr": hr, "steps": np.where(steps_known, np.log1p(st_sum), np.nan),
            "hr_known": np.isfinite(hr), "steps_known": steps_known,
            "ref_known": np.isfinite(ref).all(axis=1) & (ref[:, 1] > 0)}


def _participant(wave, participant, t, data):
    pcode = participant.split("_", 1)[1]
    hr, st = read_participant(Path(data) / wave / "Sensor" / f"{wave}_Sensor_{pcode}.tar.gz")
    if hr is None:
        raise ValueError(f"{participant}: no heart-rate table")       # build_features skips them
    st = EMPTY if st is None else st
    return answer_sequences(t, hr.timestamp.to_numpy(), hr.value.to_numpy(),
                            st.timestamp.to_numpy(), st.value.to_numpy())


def build_sequences(wave, table, data=EMOPHONE, n_jobs=1):
    """Sequences of the rows of `table` (one wave), in its order, read from the raw archives."""
    table = table.reset_index(drop=True)
    groups = [(p, rows.index.to_numpy()) for p, rows in table.groupby("participant", sort=False)]
    parts = Parallel(n_jobs=n_jobs)(delayed(_participant)(wave, p, table.t.to_numpy()[rows], data)
                                    for p, rows in groups)
    n = len(table)
    out = {"hr": np.full((n, MINUTES), np.nan), "steps": np.full((n, MINUTES), np.nan),
           "hr_known": np.zeros((n, MINUTES), bool), "steps_known": np.zeros((n, MINUTES), bool),
           "ref_known": np.zeros(n, bool)}
    for (_, rows), part in zip(groups, parts):
        for key in SEQ_KEYS:
            out[key][rows] = part[key]
    return out


def load_sequences(wave, table, folder=SEQ_DIR, data=EMOPHONE, n_jobs=1):
    """Sequences of the rows of `table` (one wave, in its order): from seq_<wave>.npz when it holds exactly
    these rows, else built from the archives and cached there (inside data/, git-ignored)."""
    path = Path(folder) / f"seq_{wave}.npz"
    participant, t = table.participant.to_numpy(dtype=str), table.t.to_numpy(dtype=np.int64)
    if path.exists():
        with np.load(path) as cached:
            if np.array_equal(cached["participant"], participant) and np.array_equal(cached["t"], t):
                return {key: cached[key] for key in SEQ_KEYS}
    if not path.resolve().is_relative_to(DATA.resolve()):
        raise ValueError(f"{path} must stay in data/ (git-ignored)")
    seq = build_sequences(wave, table, data, n_jobs)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, participant=participant, t=t, **seq)
    return seq


def load_all(waves=("D1", "D2"), n_jobs=1):
    """The v2 rows of `waves` (load_waves order) and their sequences, aligned row by row."""
    table = load_waves(waves=waves)
    parts = [load_sequences(wave, table[table.participant.str.startswith(wave + "_")].reset_index(drop=True),
                            n_jobs=n_jobs) for wave in waves]
    seq = {key: np.concatenate([part[key] for part in parts]) for key in SEQ_KEYS}
    if len(seq["hr"]) != len(table):
        raise ValueError("sequences and rows differ")
    return table, seq


# --- Model inputs and models -------------------------------------------------------------------------

def mlp_inputs(seq, time):
    """[hr, steps, hr_known, steps_known, time]: unknown hr = 0 (usual level), unknown steps = NaN (imputed)."""
    hr = np.where(seq["hr_known"], seq["hr"], 0.)
    steps = np.where(seq["steps_known"], seq["steps"], np.nan)
    return np.hstack([hr, steps, seq["hr_known"], seq["steps_known"], time]).astype(float)


def windows():
    """(start, end) bins of the filter windows: lengths 5, 15, 30 min, stride 5 min, the last ending at t."""
    return [(end - w, end) for w in WINDOWS for end in range(MINUTES, w - 1, -STRIDE)]


def window_stats(values, known, start, end):
    """Mean, least-squares slope (per minute), sd (ddof 0) on the known minutes, and coverage, per row.
    The mean is NaN without a known minute, the slope and the sd with fewer than two."""
    v, k = values[:, start:end], known[:, start:end].astype(bool)
    n = k.sum(axis=1)
    position = np.arange(end - start, dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(k, v, 0.).sum(axis=1) / n
        dp = np.where(k, position - ((k * position).sum(axis=1) / n)[:, None], 0.)
        dv = np.where(k, v - mean[:, None], 0.)
        slope = (dp * dv).sum(axis=1) / (dp ** 2).sum(axis=1)
        sd = np.sqrt((dv ** 2).sum(axis=1) / n)
    two = n >= 2
    return np.where(n > 0, mean, np.nan), np.where(two, slope, np.nan), np.where(two, sd, np.nan), n / (end - start)


def filter_inputs(seq, time):
    """Per window and channel: mean, slope, sd, coverage; then the time. Unknown hr mean = 0 (usual level)."""
    columns = []
    for start, end in windows():
        for channel in ("hr", "steps"):
            mean, slope, sd, coverage = window_stats(seq[channel], seq[channel + "_known"], start, end)
            if channel == "hr":
                mean = np.where(np.isnan(mean), 0., mean)
            columns += [mean, slope, sd, coverage]
    return np.column_stack(columns + [time]).astype(float)


def make_mlp(config):
    return make_pipeline(SimpleImputer(strategy="mean", keep_empty_features=True), StandardScaler(),
                         MLPClassifier(hidden_layer_sizes=config["hidden"], alpha=config["alpha"],
                                       max_iter=MAX_ITER, random_state=SEED))


def make_filters(config):
    return make_pipeline(SimpleImputer(strategy="mean", keep_empty_features=True), StandardScaler(),
                         LogisticRegression(C=config["C"], max_iter=5000))


# Grid order is the tie-break order: smaller network and stronger penalty first, then smaller C.
KINDS = {
    "mlp": {"configs": tuple({"hidden": h, "alpha": a} for h in HIDDEN for a in sorted(ALPHAS, reverse=True)),
            "inputs": mlp_inputs, "make": make_mlp, "name": "MLP"},
    "filters": {"configs": tuple({"C": c} for c in CS), "inputs": filter_inputs, "make": make_filters,
                "name": "Fixed filters + LR"},
}


def label(config) -> str:
    return ",".join(f"{k}={v[0] if isinstance(v, tuple) else v:g}" for k, v in config.items())


def model_logits(model, x):
    if hasattr(model, "decision_function"):
        return model.decision_function(x)
    p = np.clip(model.predict_proba(x)[:, 1], 1e-12, 1 - 1e-12)
    return np.log(p) - np.log1p(-p)


def app_logits(kind, config, table, x, train_rows, test_rows):
    """App-rule logits of `test_rows`: the LR v3 time-only logit, replaced on the rows with recent heart rate
    (raw_hr_30 known) by the sequence model `kind`, fitted on those rows of `train_rows` only.
    Returns (logits, sequence model)."""
    train, test = table.iloc[train_rows], table.iloc[test_rows]
    if set(train.participant) & set(test.participant):
        raise ValueError("training and test participants overlap")
    z = logits(fit(train, TIME, "arousal"), test, TIME)
    fit_rows = np.asarray(train_rows)[train[GATE].notna().to_numpy()]
    model = KINDS[kind]["make"](config).fit(x[fit_rows], table[LABEL].to_numpy()[fit_rows])
    gated = test[GATE].notna().to_numpy()
    if gated.any():
        z[gated] = model_logits(model, x[np.asarray(test_rows)[gated]])
    return z, model


def _inner_auroc(kind, config, table, x, train_rows, test_rows):
    z, _ = app_logits(kind, config, table, x, train_rows, test_rows)
    return auroc(table[LABEL].to_numpy()[test_rows], z)


def select(kind, table, x, rows, n_jobs=1):
    """Nested selection inside the outer training rows `rows`: inner folds = train.folds on these rows'
    participants only; the setting of best mean inner AUROC (app rule; ties: grid order).
    Returns (setting, {label: [AUROC of each inner fold]})."""
    rows = np.asarray(rows)
    table = table[["participant", *TIME, GATE, LABEL]]
    inner = [(rows[a], rows[b]) for a, b in folds(table.participant.to_numpy()[rows])]
    configs = KINDS[kind]["configs"]
    values = Parallel(n_jobs=n_jobs)(delayed(_inner_auroc)(kind, config, table, x, a, b)
                                     for config in configs for a, b in inner)
    scores = {label(c): values[i * len(inner):(i + 1) * len(inner)] for i, c in enumerate(configs)}
    return max(configs, key=lambda c: np.mean(scores[label(c)])), scores


# --- Cross-validation, D-3 ---------------------------------------------------------------------------

def cross_validate(table, seq, n_jobs=1, log=None):
    """LR v3 and the two sequence models on the outer folds (nested selection inside each).
    Returns (logits by model, splits, per-fold settings, fitted sequence models by kind)."""
    time = table[list(TIME)].to_numpy(dtype=float)
    x = {kind: spec["inputs"](seq, time) for kind, spec in KINDS.items()}
    z = {name: np.full(len(table), np.nan) for name in ("lr_v3", *KINDS)}
    splits = folds(table.participant)
    settings, models = [], {kind: [] for kind in KINDS}
    for fold, (train, test) in enumerate(splits, start=1):
        a, b = table.iloc[train], table.iloc[test]
        if set(a.participant) & set(b.participant):
            raise ValueError("training and test participants overlap")
        z["lr_v3"][test] = mixed_logits(fit(a, F.FEATURES_V2, "arousal"), fit(a, TIME, "arousal"), b, F.FEATURES_V2)
        entry = {}
        for kind in KINDS:
            config, inner = select(kind, table, x[kind], train, n_jobs)
            z[kind][test], model = app_logits(kind, config, table, x[kind], train, test)
            models[kind].append(model)
            entry[kind] = {"chosen": label(config),
                           "inner_auroc": {k: {"mean": float(np.mean(v)), "folds": [float(s) for s in v]}
                                           for k, v in inner.items()}}
            if kind == "mlp":
                entry[kind]["n_iter"] = int(model[-1].n_iter_)
        settings.append(entry)
        if log:
            log(fold)
    return z, splits, settings, models


def confirm_d3(kind, out=RESULTS / "phase7-m4.json", n_jobs=1):
    """The single D-3 check of the CV candidate `kind` (lead only, once, after the CV criterion passed).
    The setting is chosen on participant-disjoint folds of D-1 + D-2 and every model (sequence, LR v3,
    time-only fallback) is fitted on D-1 + D-2 only; D-3 is only scored. Passed: candidate AUROC >= LR v3.
    Written once with write_proof (exclusive creation, computed first)."""
    train, train_seq = load_all(("D1", "D2"), n_jobs)
    test, test_seq = load_all(("D3",), n_jobs)
    if set(train.participant) & set(test.participant):
        raise ValueError("D-3 participants overlap D-1 + D-2")
    table = pd.concat([train, test], ignore_index=True)
    seq = {key: np.concatenate([train_seq[key], test_seq[key]]) for key in SEQ_KEYS}
    train_rows, test_rows = np.arange(len(train)), np.arange(len(train), len(table))

    def compute():
        x = KINDS[kind]["inputs"](seq, table[list(TIME)].to_numpy(dtype=float))
        config, inner = select(kind, table, x, train_rows, n_jobs)
        z, _ = app_logits(kind, config, table, x, train_rows, test_rows)
        reference = mixed_logits(fit(train, F.FEATURES_V2, "arousal"), fit(train, TIME, "arousal"), test,
                                 F.FEATURES_V2)
        y = test[LABEL].to_numpy()
        candidate, lr_v3 = auroc(y, z), auroc(y, reference)
        return {"track": "M4", "candidate": kind, "chosen": label(config),
                "inner_auroc": {k: float(np.mean(v)) for k, v in inner.items()},
                "d3": {"rows": int(len(test)), "participants": int(test.participant.nunique()),
                       "body_rows": int(test[GATE].notna().sum()), "auroc_lr_v3": lr_v3,
                       "auroc_candidate": candidate, "delta": candidate - lr_v3},
                "criterion": "D-3 AUROC of the candidate >= LR v3 (app rule)", "passed": bool(candidate >= lr_v3)}

    return write_proof(out, compute)


# --- Aggregates --------------------------------------------------------------------------------------

def minute_importance(kind, table, seq, splits, models, repeats=REPEATS, seed=SEED):
    """AUROC drop of `kind` (its outer models, pooled outer test sets, rows with recent heart rate) when the
    minutes of one 5-min block are permuted across those rows of each test set: the four channels of the
    block move together, the rest of the row stays."""
    rng = np.random.default_rng(seed)
    y, time = table[LABEL].to_numpy(), table[list(TIME)].to_numpy(dtype=float)
    gated = table[GATE].notna().to_numpy()
    parts = [test[gated[test]] for _, test in splits]
    subsets = [{c: seq[c][rows] for c in CHANNELS} for rows in parts]
    inputs, labels = KINDS[kind]["inputs"], y[np.concatenate(parts)]

    def pooled(seqs):
        return auroc(labels, np.concatenate([model_logits(m, inputs(s, time[rows]))
                                             for m, s, rows in zip(models, seqs, parts)]))

    base, blocks = pooled(subsets), []
    for start in range(0, MINUTES, BLOCK):
        drops = []
        for _ in range(repeats):
            shuffled = []
            for s in subsets:
                order = rng.permutation(len(s["hr"]))
                moved = {c: v.copy() for c, v in s.items()}
                for c in CHANNELS:
                    moved[c][:, start:start + BLOCK] = s[c][order, start:start + BLOCK]
                shuffled.append(moved)
            drops.append(base - pooled(shuffled))
        blocks.append({"minutes_before": [MINUTES - start, MINUTES - start - BLOCK],
                       "drop_mean": float(np.mean(drops)), "drop_sd": float(np.std(drops))})
    return {"model": kind, "base_auroc": base, "rows": int(len(labels)), "repeats": repeats, "blocks": blocks}


def summarize(table, seq, z, splits, settings, models) -> dict:
    y = table[LABEL].to_numpy()
    gated = table[GATE].notna().to_numpy()
    ref = seq["ref_known"]
    wave = table.participant.str[:2].to_numpy()
    names = ("lr_v3", *KINDS)

    def count(rows):
        return {"answers": int(rows.sum()), "participants": int(table.participant[rows].nunique()),
                "body_rows": int((rows & gated).sum()), "fallback_rows": int((rows & ~gated).sum()),
                "body_rows_with_hr_reference": int((rows & gated & ref).sum())}

    folds_out = []
    for fold, ((_, test), entry) in enumerate(zip(splits, settings), start=1):
        g, gr = test[gated[test]], test[gated[test] & ref[test]]
        folds_out.append({"fold": fold, "rows": int(len(test)), "body_rows": int(len(g)),
                          "participants": int(table.participant.iloc[test].nunique()),
                          "auroc": {n: auroc(y[test], z[n][test]) for n in names},
                          "auroc_body_rows": {n: auroc(y[g], z[n][g]) for n in names},
                          "auroc_body_rows_with_hr_reference": {n: auroc(y[gr], z[n][gr]) for n in names},
                          **entry})
    mean = {n: float(np.mean([f["auroc"][n] for f in folds_out])) for n in names}
    candidate = max(KINDS, key=lambda k: mean[k])
    deltas = {f["fold"]: f["auroc"][candidate] - f["auroc"]["lr_v3"] for f in folds_out}
    last30 = np.nanmean(np.where(seq["hr_known"], seq["hr"], np.nan)[:, -30:], axis=1)
    both = gated & np.isfinite(last30) & table.z_hr_30.notna().to_numpy()
    return {
        "track": "M4",
        "settings": {
            "waves": ["D1", "D2"], "target": LABEL, "minutes": MINUTES,
            "bins": "bin k = (t - (60 - k) min, t - (59 - k) min], k = 0 oldest",
            "hr": "mean raw heart rate of the minute, z-scored with the z_hr_30 reference (30-min grid, 14 days "
                  "before t, >= 7 days); unknown without a reading or a reference",
            "steps": "log(1 + steps of the minute); 0 if worn (a heart rate) without a step record; unknown with neither",
            "fill": "unknown hr (minute or window mean) = 0, the personal usual level; other unknown inputs = "
                    "training mean (0 after standardization); masks or coverage always inputs",
            "gate": "sequence models score (and are fitted on) the rows with raw_hr_30 known; other rows keep "
                    "the LR v3 time-only logit",
            "mlp": {"hidden": [list(h) for h in HIDDEN], "alpha": list(ALPHAS), "max_iter": MAX_ITER,
                    "random_state": SEED, "solver": "adam"},
            "filters": {"windows_min": list(WINDOWS), "stride_min": STRIDE, "n_windows": len(windows()),
                        "stats": ["mean", "slope", "sd (ddof 0)", "coverage"], "C": list(CS)},
            "selection": "best mean inner AUROC (app rule) on train.folds of the outer training participants; "
                         "ties: grid order",
            "criterion": f"candidate = better mean outer AUROC of mlp and filters; delta vs LR v3 >= {GAIN} "
                         f"in >= {MIN_FOLDS}/5 folds, then D-3 once: AUROC >= LR v3",
        },
        "counts": {**{w: count(wave == w) for w in ("D1", "D2")}, "total": count(np.ones(len(table), bool))},
        "coverage_body_rows": {
            "mean_known_hr_minutes": float(seq["hr_known"][gated].sum(axis=1).mean()),
            "mean_known_hr_minutes_with_reference": float(seq["hr_known"][gated & ref].sum(axis=1).mean()),
            "mean_known_step_minutes": float(seq["steps_known"][gated].sum(axis=1).mean()),
        },
        "checks": {
            "body_rows_reference_known_equals_z_hr_30_known": float(np.mean(ref[gated] == table.z_hr_30.notna().to_numpy()[gated])),
            "corr_mean_last_30_min_hr_vs_z_hr_30": float(np.corrcoef(last30[both], table.z_hr_30.to_numpy()[both])[0, 1]),
        },
        "folds": folds_out,
        "mean_auroc": mean,
        "candidate": candidate,
        "criterion": criterion(deltas, GAIN, MIN_FOLDS),
        "minute_importance": minute_importance(candidate, table, seq, splits, models[candidate]),
    }


# --- Figures -----------------------------------------------------------------------------------------

def figure_folds(result) -> None:
    """m4-folds: AUROC per outer fold, LR v3 against the two sequence models, and the gain."""
    import make_figures as mf
    import matplotlib.pyplot as plt

    folds_ = result["folds"]
    x = np.arange(1, len(folds_) + 1)
    style = {"lr_v3": ("LR v3 (app rule)", mf.SHARED, "s", -.16), "mlp": ("MLP", mf.BLUES[1], "^", 0.),
             "filters": ("Fixed filters + LR", mf.OURS, "o", .16)}
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(mf.COL, 3.1), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
    for name, (text, colour, marker, dx) in style.items():
        ax.plot(x + dx, [f["auroc"][name] for f in folds_], marker, color=colour, ms=5, mec="white", mew=0.6,
                label=f"{text}, mean {result['mean_auroc'][name]:.3f}")
    values = [f["auroc"][n] for f in folds_ for n in style]
    ax.set_ylim(min(values) - .02, max(values) + .03)
    ax.set_ylabel("AUROC")
    ax.set_title("(a) Energy, outer folds (people kept apart)", loc="left", color=mf.INK)
    ax.legend(loc="upper left", ncol=1, fontsize=6, handletextpad=0.3)
    mf.light_grid(ax)

    for name in KINDS:
        text, colour, marker, dx = style[name]
        bx.plot(x + dx, [f["auroc"][name] - f["auroc"]["lr_v3"] for f in folds_], marker, color=colour, ms=5,
                mec="white", mew=0.6)
    bx.axhline(0, color=mf.INK2, lw=0.6)
    bx.axhline(GAIN, color=mf.INK2, lw=0.7, ls="--")
    bx.annotate(f"+{GAIN:g} needed in ≥ {MIN_FOLDS}/5", (1, GAIN), xycoords=("axes fraction", "data"),
                xytext=(0, 2), textcoords="offset points", ha="right", va="bottom", fontsize=6, color=mf.INK2)
    crit = result["criterion"]
    verdict = "passes" if crit["passed"] else "fails"
    bx.set_title(f"(b) Gain over LR v3; candidate {KINDS[result['candidate']]['name']} {verdict} "
                 f"({crit['folds_meeting']}/5)", loc="left", color=mf.INK, fontsize=7)
    bx.set_ylabel("Δ AUROC")
    bx.set_xticks(x, [f"Fold {i}" for i in x])
    mf.light_grid(bx)
    fig.tight_layout(h_pad=0.6)
    mf.save(fig, "m4-folds")


def figure_minutes(result) -> None:
    """m4-minutes: AUROC drop of the candidate when a 5-min block of the hour is permuted."""
    import make_figures as mf
    import matplotlib.pyplot as plt

    imp = result["minute_importance"]
    centers = [-(b["minutes_before"][0] + b["minutes_before"][1]) / 2 for b in imp["blocks"]]
    fig, ax = plt.subplots(figsize=(mf.COL, 1.9))
    ax.bar(centers, [b["drop_mean"] for b in imp["blocks"]], width=BLOCK * .8, color=mf.OURS,
           yerr=[b["drop_sd"] for b in imp["blocks"]], error_kw={"elinewidth": 0.6, "capsize": 1.5, "ecolor": mf.INK2})
    ax.axhline(0, color=mf.INK2, lw=0.6)
    ax.set_xticks(range(-MINUTES, 1, 10))
    ax.set_xlim(-MINUTES - 1, 1)
    ax.set_xlabel("Minutes before the answer (5-min blocks)")
    ax.set_ylabel("AUROC drop")
    ax.set_title(f"{KINDS[imp['model']]['name']}: {imp['rows']} rows with recent heart rate, 5 folds pooled, "
                 f"AUROC {imp['base_auroc']:.3f}", loc="left", color=mf.INK, fontsize=7)
    mf.light_grid(ax)
    fig.tight_layout()
    mf.save(fig, "m4-minutes")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=RESULTS / "phase7-m4-cv.json")
    ap.add_argument("--jobs", type=int, default=6, help="parallel processes")
    ap.add_argument("--figures-only", action="store_true", help="only re-draw the figures from --out")
    ap.add_argument("--confirm-d3", action="store_true",
                    help="the single D-3 check (lead only), allowed only if the CV criterion in --out passed")
    args = ap.parse_args()
    if args.confirm_d3:
        cv = json.loads(Path(args.out).read_text(encoding="utf-8"))
        if not cv["criterion"]["passed"]:
            ap.error("the CV criterion did not pass: D-3 stays closed")
        print(json.dumps(confirm_d3(cv["candidate"], n_jobs=args.jobs), indent=2))
        return
    if not args.figures_only:
        start = clock.time()
        table, seq = load_all(n_jobs=args.jobs)
        print(f"M4: sequences ready ({clock.time() - start:.0f} s)", file=sys.stderr, flush=True)
        log = lambda fold: print(f"M4: fold {fold} done ({clock.time() - start:.0f} s)", file=sys.stderr, flush=True)
        z, splits, settings, models = cross_validate(table, seq, args.jobs, log)
        result = summarize(table, seq, z, splits, settings, models)
        result["runtime_seconds"] = round(clock.time() - start, 1)
        write_json(args.out, result)
        print(json.dumps({"counts": result["counts"], "mean_auroc": result["mean_auroc"],
                          "folds": [{"fold": f["fold"], **{n: round(v, 4) for n, v in f["auroc"].items()},
                                     "mlp_chosen": f["mlp"]["chosen"], "filters_chosen": f["filters"]["chosen"]}
                                    for f in result["folds"]],
                          "candidate": result["candidate"], "criterion": result["criterion"]}, indent=2))
    result = json.loads(Path(args.out).read_text(encoding="utf-8"))
    figure_folds(result)
    figure_minutes(result)


if __name__ == "__main__":
    main()
