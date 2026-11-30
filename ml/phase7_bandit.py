"""R1: a contextual bandit for the queue strategy, regret in a synthetic world (Phase 7 spec §5 R1,
PROJECT.md §3 "Précisions Phase 7").

ILLUSTRATIVE ONLY. There is no real queue data: the world below is made up, and the result only shows
how the two choice rules behave in it.

The world, in plain words. A person starts 500 queues, one after the other. Each queue comes with a
context: the starting energy e0, the starting pleasantness v0 and the stress level, each drawn
uniformly between 0 and 1, independently for each queue. There are 3 strategies. How well a strategy
fits depends on the context through a hidden logistic curve: its mean reward is
sigma(theta_s . [1, e0, v0, stress]), the four numbers theta_s of each strategy drawn once per world
from a standard normal. The reward the bandit sees is that mean plus Gaussian noise of standard
deviation 0.1, CLIPPED to [0, 1] (the app's reward is in [0, 1], and the current bandit's Beta update
alpha += r, beta += 1 - r needs it). A new world is drawn for each of 200 repetitions, with fixed
seeds; both bandits face the same worlds, contexts and noise, each with its own random stream.

Regret of a queue = expected reward of the best strategy for its context minus expected reward of the
strategy chosen; the expectation is that of the clipped reward (closed form, `clipped_mean`), which
keeps the same best strategy as sigma(theta . x). Cumulated over the 500 queues; mean over the 200
worlds with a 95% band (mean +/- 1.96 standard errors).

Bandits, fixed before the run:
- current: a port of app/Harmony/Core/Queue/QueueBandit.swift (the Swift lines mirrored are quoted
  next to the code): Beta(1, 1) per strategy, alpha += r, beta += 1 - r; with probability 0.45 a
  uniform draw, else the strategy with the highest Beta draw. It does not read the context (all
  queues are one situation here);
- candidate: linear Thompson sampling, one Bayesian linear regression of the reward per strategy on
  [1, e0, v0, stress], prior N(0, I), known noise variance 0.1^2: posterior precision
  A = I + X'X / 0.1^2, mean A^-1 X'r / 0.1^2; draw a coefficient vector per strategy from its
  posterior and take the strategy with the highest draw . context. The 0.15 floor is applied as the
  app applies it: with probability 0.45 a uniform draw over the 3 strategies, else the Thompson
  choice, so P(s) = 0.45 / 3 + 0.55 P_TS(s) >= 0.15.

Criterion (fixed before the run): adopted if the final mean cumulative regret of Thompson sampling is
not higher than the current bandit's (the Swift QueueBandit tests are checked separately).

    .venv/bin/python ml/phase7_bandit.py --out data/results/phase7-r1.json
    .venv/bin/python ml/phase7_bandit.py --out data/results/phase7-r1.json --figures-only
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import norm

from phase7_common import RESULTS, sigmoid, write_json

ARMS, DIM = 3, 4                 # S1, S2, S3; context [1, e0, v0, stress]
QUEUES, REPETITIONS = 500, 200
NOISE_SD = .1
SEED = 2026
# QueueBandit.swift: `static let uniformShare = 0.45` ("0.45 / 3 = 0.15 per strategy at least"),
# `static let likeBonus = 0.2`, `static let draws = 2000`.
UNIFORM_SHARE = .45
LIKE_BONUS = .2
DRAWS = 2000


def reward(events):
    """r in [0, 1] of a queue from its events, as `QueueBandit.reward`:
        if let fit = events.last(where: { $0 == .fitYes || $0 == .fitNo }) { base = fit == .fitYes ? 1 : 0 }
        else if !decided.isEmpty { base = 1 - Double(decided.filter { $0 == .skip }.count) / Double(decided.count) }
        else { return nil }
        return min(1, base + likeBonus * likes)
    In the synthetic world the reward is given directly (it plays the role of this r)."""
    likes = sum(event == "like" for event in events)
    decided = [event for event in events if event in ("skip", "finish")]
    fits = [event for event in events if event in ("fitYes", "fitNo")]
    if fits:
        base = 1. if fits[-1] == "fitYes" else 0.
    elif decided:
        base = 1 - sum(event == "skip" for event in decided) / len(decided)
    else:
        return None
    return min(1., base + LIKE_BONUS * likes)


def posteriors(history, arms=ARMS):
    """(alpha, beta) per strategy from (strategy, r) pairs, as `QueueBandit.posteriors`:
        posteriors[item.strategy]!.alpha += item.reward
        posteriors[item.strategy]!.beta += 1 - item.reward
    from `struct Posterior { var alpha = 1.0; var beta = 1.0 }`."""
    alpha, beta = np.ones(arms), np.ones(arms)
    for strategy, r in history:
        alpha[strategy] += r
        beta[strategy] += 1 - r
    return alpha, beta


class Current:
    """The app's bandit today (QueueBandit.swift), context-free."""

    def __init__(self, arms=ARMS):
        self.alpha, self.beta = posteriors([], arms)

    def thompson(self, rng) -> int:
        # `let draws = QueueStrategy.allCases.map { ($0, beta(posteriors[$0]!, using: &rng)) }`
        # `return draws.max { $0.1 < $1.1 }!.0`
        return int(np.argmax(rng.beta(self.alpha, self.beta)))

    def choose(self, x, rng) -> int:
        # `let strategy = Double.random(in: 0..<1, using: &rng) < uniformShare`
        # `    ? arms.randomElement(using: &rng)! : thompson(posteriors, using: &rng)`
        if rng.random() < UNIFORM_SHARE:
            return int(rng.integers(len(self.alpha)))
        return self.thompson(rng)

    def probability(self, arm: int, rng, draws=DRAWS) -> float:
        # `probability: uniformShare / Double(arms.count) + (1 - uniformShare) * share`, the share of
        # `draws` Thompson draws won by the strategy.
        won = np.argmax(rng.beta(self.alpha[:, None], self.beta[:, None], (len(self.alpha), draws)), axis=0)
        return UNIFORM_SHARE / len(self.alpha) + (1 - UNIFORM_SHARE) * float(np.mean(won == arm))

    def update(self, arm: int, x, r: float) -> None:
        self.alpha[arm] += r
        self.beta[arm] += 1 - r


class LinearThompson:
    """Linear Thompson sampling per strategy, prior N(0, I), known noise variance, 0.15 floor."""

    def __init__(self, arms=ARMS, dim=DIM, noise_sd=NOISE_SD):
        self.noise_var = noise_sd ** 2
        self.precision = np.tile(np.eye(dim), (arms, 1, 1))     # A = I + X'X / noise_var
        self.target = np.zeros((arms, dim))                     # X'r / noise_var
        self._draw = [None] * arms                              # (mean, Cholesky of cov) per arm

    def posterior(self, arm: int):
        cov = np.linalg.inv(self.precision[arm])
        cov = (cov + cov.T) / 2
        return cov @ self.target[arm], cov

    def thompson(self, x, rng) -> int:
        values = np.empty(len(self.target))
        for arm in range(len(self.target)):
            if self._draw[arm] is None:
                mean, cov = self.posterior(arm)
                self._draw[arm] = (mean, np.linalg.cholesky(cov))
            mean, factor = self._draw[arm]
            values[arm] = (mean + factor @ rng.standard_normal(len(mean))) @ x
        return int(np.argmax(values))

    def choose(self, x, rng) -> int:
        if rng.random() < UNIFORM_SHARE:                         # the app's floor: 0.45 / 3 = 0.15
            return int(rng.integers(len(self.target)))
        return self.thompson(x, rng)

    def update(self, arm: int, x, r: float) -> None:
        x = np.asarray(x, dtype=float)
        self.precision[arm] += np.outer(x, x) / self.noise_var
        self.target[arm] += r * x / self.noise_var
        self._draw[arm] = None


class Oracle:
    """Always the best strategy of the context (knows theta): zero regret."""

    def __init__(self, theta):
        self.theta = np.asarray(theta, dtype=float)

    def choose(self, x, rng) -> int:
        return int(np.argmax(self.theta @ x))

    def update(self, arm, x, r) -> None:
        pass


def clipped_mean(mu, sd=NOISE_SD):
    """E[clip(mu + sd * N(0, 1), 0, 1)], increasing in mu."""
    mu = np.asarray(mu, dtype=float)
    a, b = -mu / sd, (1 - mu) / sd
    return mu * (norm.cdf(b) - norm.cdf(a)) + sd * (norm.pdf(a) - norm.pdf(b)) + norm.sf(b)


def world(repetition: int, queues=QUEUES, seed=SEED):
    """theta (arms x 4), contexts (queues x 4), observed clipped rewards and expected rewards
    (queues x arms) of one repetition."""
    rng = np.random.default_rng([seed, repetition])
    theta = rng.standard_normal((ARMS, DIM))
    contexts = np.column_stack([np.ones(queues), rng.random((queues, DIM - 1))])
    mean = sigmoid(contexts @ theta.T)
    observed = np.clip(mean + NOISE_SD * rng.standard_normal((queues, ARMS)), 0., 1.)
    return theta, contexts, observed, clipped_mean(mean)


def simulate(policy, contexts, observed, expected, rng) -> np.ndarray:
    """Regret of each queue, in order: choose, see the reward, learn."""
    best = expected.max(axis=1)
    regret = np.empty(len(contexts))
    for t, x in enumerate(contexts):
        arm = policy.choose(x, rng)
        policy.update(arm, x, observed[t, arm])
        regret[t] = best[t] - expected[t, arm]
    return regret


POLICIES = {"current": lambda theta: Current(), "thompson": lambda theta: LinearThompson()}


def run(repetitions=REPETITIONS, queues=QUEUES, seed=SEED) -> dict:
    """{policy: cumulative regret (repetitions x queues)}, plus the share of queues whose best
    strategy differs from the world's best strategy on average (what a context-free rule misses)."""
    out = {name: np.empty((repetitions, queues)) for name in POLICIES}
    other_best = []
    for repetition in range(repetitions):
        theta, contexts, observed, expected = world(repetition, queues, seed)
        other_best.append(np.mean(expected.argmax(axis=1) != expected.mean(axis=0).argmax()))
        for k, (name, make) in enumerate(POLICIES.items(), start=1):
            rng = np.random.default_rng([seed, repetition, k])
            out[name][repetition] = np.cumsum(simulate(make(theta), contexts, observed, expected, rng))
    return {"cumulative": out, "share_best_differs_from_average_best": float(np.mean(other_best))}


def band(values) -> dict:
    values = np.asarray(values, dtype=float)
    mean = values.mean(axis=0)
    half = 1.96 * values.std(axis=0, ddof=1) / np.sqrt(len(values))
    return {"mean": mean, "low": mean - half, "high": mean + half}


def summarize(simulated, repetitions=REPETITIONS, queues=QUEUES, seed=SEED) -> dict:
    cumulative = simulated["cumulative"]
    result = {"track": "R1", "illustrative": True, "settings": {
        "strategies": ARMS, "context": "[1, e0, v0, stress], e0, v0, stress ~ U(0, 1) per queue",
        "theta": "N(0, I) per strategy per repetition",
        "reward": "sigmoid(theta_s . context) + N(0, 0.1^2), clipped to [0, 1]",
        "regret": "best expected clipped reward - expected clipped reward of the chosen strategy",
        "queues": queues, "repetitions": repetitions, "seed": seed, "uniform_share": UNIFORM_SHARE,
        "floor_per_strategy": UNIFORM_SHARE / ARMS,
        "thompson": "Bayesian linear regression per strategy, prior N(0, I), noise variance 0.1^2",
        "band": "mean +/- 1.96 standard errors over repetitions",
        "criterion": "final mean cumulative regret of Thompson <= current"},
        "share_best_differs_from_average_best": simulated["share_best_differs_from_average_best"],
        "policies": {}}
    for name, values in cumulative.items():
        curve = band(values)
        final = values[:, -1]
        per_queue = np.diff(values, axis=1, prepend=0.)
        result["policies"][name] = {
            "final_mean": float(curve["mean"][-1]), "final_low": float(curve["low"][-1]),
            "final_high": float(curve["high"][-1]), "final_sd": float(final.std(ddof=1)),
            "final_quantiles": {q: float(np.quantile(final, float(q) / 100)) for q in ("2.5", "50", "97.5")},
            "mean_regret_per_queue_last_100": float(per_queue[:, -100:].mean()),
            "curve": {key: [round(float(v), 5) for v in value] for key, value in curve.items()}}
    difference = band(cumulative["thompson"][:, -1:] - cumulative["current"][:, -1:])
    result["final_difference_thompson_minus_current"] = {k: float(v[0]) for k, v in difference.items()}
    thompson, current = (result["policies"][k]["final_mean"] for k in ("thompson", "current"))
    result["criterion"] = {"thompson_final_mean": thompson, "current_final_mean": current,
                           "passed": bool(thompson <= current)}
    return result


def figure(result) -> None:
    """r1-regret: mean cumulative regret of both bandits with their 95% bands."""
    import make_figures as mf
    plt = mf.plt

    style = {"current": (mf.SHARED, "Current bandit (Beta, no context)"),
             "thompson": (mf.OURS, "Linear Thompson sampling")}
    fig, ax = plt.subplots(figsize=(mf.COL, 2.1))
    for name, (colour, label) in style.items():
        curve = result["policies"][name]["curve"]
        x = np.arange(1, len(curve["mean"]) + 1)
        ax.fill_between(x, curve["low"], curve["high"], color=colour, alpha=.22, lw=0)
        ax.plot(x, curve["mean"], color=colour, lw=1.6, label=label)
    ax.set_xlim(0, len(x))
    ax.set_ylim(0, None)
    ax.set_xlabel("Queues")
    ax.set_ylabel("Cumulative regret")
    n = result["settings"]["repetitions"]
    ax.legend(loc="upper left", handletextpad=0.4, fontsize=6.3,
              title=f"Synthetic world, mean of {n} (95% band)", title_fontsize=6.3, alignment="left")
    mf.light_grid(ax)
    fig.tight_layout()
    mf.save(fig, "r1-regret")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=RESULTS / "phase7-r1.json")
    ap.add_argument("--figures-only", action="store_true", help="only re-draw the figure from --out")
    args = ap.parse_args()
    if not args.figures_only:
        start = time.time()
        result = summarize(run())
        result["runtime_seconds"] = round(time.time() - start, 1)
        write_json(args.out, result)
        print(json.dumps({"criterion": result["criterion"],
                          "final": {name: {k: value[k] for k in ("final_mean", "final_low", "final_high",
                                                                 "mean_regret_per_queue_last_100")}
                                    for name, value in result["policies"].items()},
                          "difference": result["final_difference_thompson_minus_current"],
                          "share_best_differs_from_average_best": result["share_best_differs_from_average_best"],
                          "runtime_seconds": result["runtime_seconds"]}, indent=2))
    figure(json.loads(Path(args.out).read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
