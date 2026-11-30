"""M5, random-intercept logistic model of the personal layer's prior (PROJECT.md §3, "Précisions
Phase 7"; Phase 7 design §3, M5).

    y_ij ~ Bernoulli(sigmoid(z_ij + c + u_i)),   u_i ~ N(0, sigma^2)

z = held-out common logit (app rule, `phase7_common.common_logits`), used as an offset; y = the past
label at 3 levels computed on all the answers of the person (`chronological` fed with all of them).
c and sigma maximize the Laplace approximation of the marginal likelihood (scipy). ICC = sigma^2 /
(sigma^2 + pi^2/3) and tau = sigma. The reported sigma and ICC come from all of D-1 + D-2, each
person's z from a model that did not see them.

Criterion, separately for tau_E (energy) and tau_V (pleasantness): in each outer fold, sigma is fitted
on the training participants only (their z from inner folds); the chronological simulation of the
test participants (`phase7_common.run`: 2 answers a day, seeds 0-2, 3 levels, T = 2, pure personal
score) with tau = that sigma is compared with the tuned tau. The learned tau is adopted if the mean
AUROC delta is >= -0.005 and at most one fold has a delta < -0.01.

    .venv/bin/python -W ignore ml/phase7_hierarchical.py --out data/results/phase7-m5-cv.json
    .venv/bin/python -W ignore ml/phase7_hierarchical.py --figures-only
    .venv/bin/python -W ignore ml/phase7_hierarchical.py --confirm-d3 pleasantness

--confirm-d3 opens wave D-3 once for a dimension whose learned tau passed the criterion (PROJECT.md §3:
reported, it decides nothing for M5) and writes the proof data/results/phase7-m5.json, refused if it
exists.

Only aggregates leave this script: the JSON (in data/) and the figures. The per-person modes of the
shrinkage figure are never written to a file; --figures-only recomputes them.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import logsumexp

import features as F
import phase7_common as P
from train import folds

DIMENSIONS = {"energy": "arousal", "pleasantness": "valence", "stress": "stress"}
TUNED = {"energy": P.TAU_E, "pleasantness": P.TAU_V}       # the taus the criterion is about
LATENT_VARIANCE = np.pi ** 2 / 3                            # variance of the standard logistic
MEAN_FLOOR, FOLD_FLOOR, MAX_FOLDS_BELOW = -.005, -.01, 1    # pre-registered criterion
BOUNDS = ((-10., 10.), (np.log(1e-3), np.log(20.)))          # c and log sigma
DEFAULT_OUT = P.RESULTS / "phase7-m5-cv.json"
PROOF = P.RESULTS / "phase7-m5.json"


def icc(sigma):
    """Share of the latent variance that belongs to the person."""
    return sigma ** 2 / (sigma ** 2 + LATENT_VARIANCE)


# --- Labels and offsets -----------------------------------------------------------------------

def past_labels(table, target):
    """3-level past label of every row of `table`, in its row order: `chronological` fed with all
    the answers of the person (answer above the mean of the person's answers of the previous 14
    days, at least 5; else NaN). Neither z nor tau enters the label."""
    out = np.full(len(table), np.nan)
    positions = np.arange(len(table))
    for _, rows in table.assign(_row=positions).groupby("participant", sort=True):
        rows = rows.sort_values("t", kind="stable")
        times = rows.t.to_numpy()
        label, _, _ = P.chronological(times, P.quantized(rows[target].to_numpy()), np.zeros(len(times)),
                                      P.TAU_E, P.DECAY)
        out[rows._row.to_numpy()] = label
    return out


def held_out_logits(table, target):
    """Common logit (app rule) of every row, from a model fitted on the other folds of `table`."""
    z = np.full(len(table), np.nan)
    for train, test in folds(table.participant):
        z[test], _ = P.common_logits(table.iloc[train], table.iloc[test], target)
    return z


def people_arrays(z, label, participant):
    """Labelled answers only: (z, y, person index 0..G-1, G)."""
    z, label = np.asarray(z, dtype=float), np.asarray(label, dtype=float)
    keep = np.isfinite(z) & np.isfinite(label)
    names, group = np.unique(np.asarray(participant)[keep], return_inverse=True)
    return z[keep], label[keep], group, len(names)


# --- Marginal likelihood ----------------------------------------------------------------------

def person_modes(c, sigma, z, y, group, people, *, steps=100):
    """Posterior mode u_i of each person (Newton, steps clipped to +-1), the curvature H_i there
    and the log-likelihood log p(y_i | u_i)."""
    u = np.zeros(people)
    precision = 1 / sigma ** 2
    for _ in range(steps):
        p = P.sigmoid(z + c + u[group])
        gradient = np.bincount(group, y - p, people) - u * precision
        hessian = np.bincount(group, p * (1 - p), people) + precision
        step = np.clip(gradient / hessian, -1, 1)
        u += step
        if np.max(np.abs(step)) < 1e-12:
            break
    eta = z + c + u[group]
    p = P.sigmoid(eta)
    hessian = np.bincount(group, p * (1 - p), people) + precision
    loglik = np.bincount(group, y * eta - np.logaddexp(0, eta), people)
    return u, hessian, loglik


def laplace_loglik(c, sigma, z, y, group, people):
    """Laplace approximation of log p(y_i | c, sigma), per person:
    log p(y_i|u) + log N(u; 0, sigma^2) - 0.5 log(H_i / 2 pi) at the mode u."""
    u, hessian, loglik = person_modes(c, sigma, z, y, group, people)
    return loglik - u ** 2 / (2 * sigma ** 2) - .5 * np.log(sigma ** 2 * hessian)


def gauss_hermite_loglik(c, sigma, z, y, group, people, *, nodes=100):
    """The same marginal log-likelihood by (non-adaptive) Gauss-Hermite quadrature, per person.
    For checks on small toys: it builds an (answers x nodes) matrix."""
    x, w = np.polynomial.hermite.hermgauss(nodes)
    eta = z[:, None] + c + np.sqrt(2) * sigma * x[None, :]
    terms = np.zeros((people, nodes))
    np.add.at(terms, group, y[:, None] * eta - np.logaddexp(0, eta))
    return logsumexp(terms + np.log(w)[None, :], axis=1) - .5 * np.log(np.pi)


def fit(z, y, group, people, *, loglik=laplace_loglik):
    """c and sigma of maximal marginal likelihood (L-BFGS-B over c and log sigma), with the
    posterior modes and curvatures at the optimum."""
    z, y = np.asarray(z, dtype=float), np.asarray(y, dtype=float)
    objective = lambda theta: -float(np.sum(loglik(theta[0], np.exp(theta[1]), z, y, group, people)))
    result = minimize(objective, np.zeros(2), method="L-BFGS-B", bounds=BOUNDS)
    c, sigma = float(result.x[0]), float(np.exp(result.x[1]))
    u, hessian, _ = person_modes(c, sigma, z, y, group, people)
    p = P.sigmoid(z + c + u[group])
    return {"c": c, "sigma": sigma, "icc": float(icc(sigma)), "loglik": -float(result.fun),
            "converged": bool(result.success), "people": int(people), "answers": int(len(y)),
            "modes": u, "hessian": hessian, "counts": np.bincount(group, minlength=people),
            "mean_weight": float(np.mean(p * (1 - p)))}


def fit_frame(frame, target, z):
    """Fit on the rows of `frame` (past labels in column past_<target>, offsets `z`)."""
    return fit(*people_arrays(z, frame[f"past_{target}"].to_numpy(), frame.participant.to_numpy()))


def summary(result):
    """The aggregates of a fit (no per-person value)."""
    counts = result["counts"]
    return {key: result[key] for key in ("c", "sigma", "icc", "loglik", "converged", "people", "answers")} | {
        "labelled_per_person": {"min": int(counts.min()), "median": float(np.median(counts)),
                                "max": int(counts.max())}}


# --- Criterion ---------------------------------------------------------------------------------

def decide(deltas):
    """Pre-registered rule: mean delta >= -0.005 and at most one fold with a delta < -0.01."""
    values = np.array([deltas[k] for k in sorted(deltas)], dtype=float)
    mean, below = float(np.mean(values)), int(np.sum(values < FOLD_FLOOR))
    return {"mean_delta": mean, "folds_below_floor": below, "mean_floor": MEAN_FLOOR,
            "fold_floor": FOLD_FLOOR, "max_folds_below": MAX_FOLDS_BELOW,
            "passed": bool(mean >= MEAN_FLOOR and below <= MAX_FOLDS_BELOW)}


def criterion(table, dimension, log=lambda text: None):
    """Outer folds: sigma from the training participants (inner-fold offsets), then the
    chronological simulation of the test participants with tau = sigma against the tuned tau."""
    target, tuned = DIMENSIONS[dimension], TUNED[dimension]
    fits = []

    def prepare(train, test):
        test["z"], _ = P.common_logits(train, test, target)
        fits.append(fit_frame(train, target, held_out_logits(train, target)))
        test["tau"] = fits[-1]["sigma"]
        return test

    def score(person, take):
        times, z = person.t.to_numpy()[take], person.z.to_numpy()[take]
        answers = P.quantized(person[target].to_numpy()[take])
        label, learned, count = P.chronological(times, answers, z, float(person.tau.iloc[0]), P.DECAY)
        _, reference, _ = P.chronological(times, answers, z, tuned, P.DECAY)
        return {"label": label, "learned": learned, "tuned": reference, "count": count}

    rows = P.run(table, prepare, score,
                 on_fold=lambda fold: log(f"M5 {dimension}: fold {fold}, sigma {fits[-1]['sigma']:.3f}"))
    learned, reference = P.auroc_by_fold(rows, "learned"), P.auroc_by_fold(rows, "tuned")
    deltas = {fold: learned[fold] - reference[fold] for fold in learned}
    return {"tuned_tau": tuned,
            "folds": [{"fold": fold, **summary(fits[fold - 1]), "auroc_learned": learned[fold],
                       "auroc_tuned": reference[fold], "delta": deltas[fold]} for fold in sorted(deltas)],
            "by_days": P.auroc_by_bin(rows, ["learned", "tuned"]),
            "decision": decide(deltas)}


def adopted_tau(result, dimension):
    """The tau the app would use: sigma on all of D-1 + D-2, two decimals; None if it did not pass."""
    criterion = result["criterion"][dimension]
    return round(criterion["tau_if_adopted"], 2) if criterion["decision"]["passed"] else None


def confirm_d3(features, dimension, tau):
    """The single D-3 check of a learned tau that passed: common models refitted on D-1 + D-2 only,
    the D-3 participants simulated as in the criterion (2 answers a day, seeds 0-2, 3 levels, T = 2),
    learned tau against the tuned one, AUROC pooled over people and seeds."""
    target, tuned = DIMENSIONS[dimension], TUNED[dimension]
    train, test = P.load_waves(features, ("D1", "D2")), P.load_waves(features, ("D3",)).copy()
    test["z"], _ = P.common_logits(train, test, target)
    frames = []
    for _, person in test.groupby("participant", sort=True):
        person = person.sort_values("t", kind="stable")
        days = F.local_minute(person.t.to_numpy()) // 1440
        for seed in P.SEEDS:
            take = P.sample(days, P.RATE, np.random.default_rng(seed))
            times, z = person.t.to_numpy()[take], person.z.to_numpy()[take]
            answers = P.quantized(person[target].to_numpy()[take])
            label, learned, _ = P.chronological(times, answers, z, tau, P.DECAY)
            _, reference, _ = P.chronological(times, answers, z, tuned, P.DECAY)
            frames.append(pd.DataFrame({"label": label, "learned": learned, "tuned": reference,
                                        "day": days[take] - days.min() + 1}))
    rows = pd.concat(frames, ignore_index=True)
    learned, reference = P.auroc(rows.label, rows.learned), P.auroc(rows.label, rows.tuned)
    return {"track": "M5", "dimension": dimension, "wave": "D3", "common_models_on": ["D1", "D2"],
            "tau_learned": tau, "tau_tuned": tuned, "participants": int(test.participant.nunique()),
            "labelled": int(rows.label.notna().sum()), "auroc_learned": learned, "auroc_tuned": reference,
            "delta": learned - reference, "by_days": P.auroc_by_bin(rows, ["learned", "tuned"]),
            "note": "reported only: D-3 decides nothing for M5 (PROJECT.md section 3)"}


def with_labels(table):
    return table.assign(**{f"past_{target}": past_labels(table, target) for target in DIMENSIONS.values()})


def compute(table, log=lambda text: None):
    """All aggregates of M5, and the energy fit on all data (for the shrinkage figure)."""
    table = with_labels(table)
    overall, energy = {}, None
    for dimension, target in DIMENSIONS.items():
        result = fit_frame(table, target, held_out_logits(table, target))
        overall[dimension] = summary(result)
        log(f"M5 {dimension}: all D-1 + D-2, sigma {result['sigma']:.3f}, ICC {result['icc']:.3f}")
        if dimension == "energy":
            energy = result
    criteria = {dimension: criterion(table, dimension, log) for dimension in TUNED}
    for dimension, result in criteria.items():
        result["tau_if_adopted"] = overall[dimension]["sigma"]
    return {"waves": ["D1", "D2"], "levels": 3, "rate": P.RATE, "seeds": list(P.SEEDS),
            "decay_days": P.DECAY, "all_data": overall, "criterion": criteria}, energy


def energy_fit(table):
    table = with_labels(table)
    return fit_frame(table, "arousal", held_out_logits(table, "arousal"))


# --- Figures -----------------------------------------------------------------------------------

def figure_icc(result, mf, plt):
    names = (("energy", "Energy"), ("pleasantness", "Pleasantness"), ("stress", "Stress"))
    values = [result["all_data"][key]["icc"] for key, _ in names]
    sigmas = [result["all_data"][key]["sigma"] for key, _ in names]
    fig, ax = plt.subplots(figsize=(mf.COL, 1.7))
    ax.bar(range(len(names)), values, width=.55, color=mf.OURS, zorder=2)
    for x, (value, sigma) in enumerate(zip(values, sigmas)):
        ax.annotate(f"{value:.2f}", (x, value), xytext=(0, 3), textcoords="offset points", ha="center",
                    va="bottom", fontsize=6.8, color=mf.INK, fontweight="bold")
        ax.annotate(f"$\\sigma$ = {sigma:.2f}", (x, 0), xytext=(0, -17), textcoords="offset points",
                    ha="center", va="top", fontsize=6.3, color=mf.INK2)
    ax.set_xticks(range(len(names)), [label for _, label in names])
    ax.set_ylim(0, max(values) * 1.3)
    ax.set_xlim(-.6, len(names) - .4)
    ax.set_ylabel("ICC, latent scale")
    ax.tick_params(axis="x", length=0)
    mf.light_grid(ax)
    mf.save(fig, "m5-icc")


def figure_shrinkage(energy, mf, plt):
    counts, modes, sigma = energy["counts"], energy["modes"], energy["sigma"]
    fig, ax = plt.subplots(figsize=(mf.COL, 2.0))
    ax.scatter(counts, modes, s=5, color=mf.SHARED, alpha=.45, lw=0, zorder=2,
               label="People (posterior mode $u_i$)")
    n = np.geomspace(1, counts.max() * 1.1, 300)
    # Normal approximation: the mode of a person with n answers is the person's own estimate times
    # k(n) = sigma^2 / (sigma^2 + 1 / (n w)), so the modes spread as +-sigma sqrt(k(n)). The curve
    # starts at n = 1 (first days of use), below the fewest answers of an EmoPhone participant.
    spread = sigma * np.sqrt(sigma ** 2 / (sigma ** 2 + 1 / (n * energy["mean_weight"])))
    ax.plot(n, spread, color=mf.OURS, lw=1.4, zorder=3, label="Expected spread, $\\pm\\sigma\\sqrt{k(n)}$")
    ax.plot(n, -spread, color=mf.OURS, lw=1.4, zorder=3)
    for sign in (1, -1):
        ax.axhline(sign * sigma, color=mf.INK2, lw=.7, ls=(0, (3, 2)), zorder=1)
    ax.annotate(f"$\\pm\\sigma$ = {sigma:.2f}", (0, sigma), xycoords=("axes fraction", "data"), xytext=(3, 2),
                textcoords="offset points", ha="left", va="bottom", fontsize=6.3, color=mf.INK2)
    ax.axhline(0, color=mf.INK2, lw=.5, zorder=1)
    ax.set_xscale("log")
    ax.set_xlim(1, n[-1])
    ax.set_xticks([1, 3, 10, 30, 100, 300], ["1", "3", "10", "30", "100", "300"])
    ax.set_xlabel("Labelled energy answers of the person (log scale)")
    ax.set_ylabel("Personal intercept (logit)")
    ax.legend(loc="lower left", handletextpad=.3, borderaxespad=.1)
    mf.light_grid(ax)
    mf.save(fig, "m5-shrinkage")


def figures(result, energy):
    import make_figures as mf          # sets the report style on import
    import matplotlib.pyplot as plt
    figure_icc(result, mf, plt)
    figure_shrinkage(energy, mf, plt)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--features", type=Path, default=P.DATA / "features")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="aggregate JSON (inside data/)")
    parser.add_argument("--figures-only", action="store_true",
                        help="redraw the figures from --out (the energy fit is recomputed)")
    parser.add_argument("--confirm-d3", choices=sorted(TUNED),
                        help="open D-3 once for a dimension whose learned tau passed (proof file)")
    args = parser.parse_args()
    log = lambda text: print(text, file=sys.stderr, flush=True)
    if args.confirm_d3:
        tau = adopted_tau(json.loads(args.out.read_text(encoding="utf-8")), args.confirm_d3)
        if tau is None:
            raise SystemExit(f"{args.confirm_d3}: the learned tau did not pass, D-3 stays closed")
        proof = P.write_proof(PROOF, lambda: confirm_d3(args.features, args.confirm_d3, tau))
        print(json.dumps({k: proof[k] for k in ("dimension", "tau_learned", "tau_tuned", "participants",
                                                 "labelled", "auroc_learned", "auroc_tuned", "delta")}, indent=2))
        return
    table = P.load_waves(args.features)
    if args.figures_only:
        result = json.loads(args.out.read_text(encoding="utf-8"))
        energy = energy_fit(table)
    else:
        start = time.time()
        result, energy = compute(table, log)
        result["seconds"] = round(time.time() - start, 1)
        P.write_json(args.out, result)
        log(f"wrote {args.out}")
    figures(result, energy)
    print(json.dumps({"all_data": {k: {"sigma": v["sigma"], "icc": v["icc"]} for k, v in result["all_data"].items()},
                      "criterion": {k: {"deltas": [f["delta"] for f in v["folds"]], **v["decision"]}
                                    for k, v in result["criterion"].items()}}, indent=2))


if __name__ == "__main__":
    main()
