"""Pure reference implementation of the pilot's energy-only personal layer.

This deliberately does not train or alter the shared state model.  It implements
the fixed ``L_past`` label and the decaying one-dimensional MAP offset from the
v2 design, so the JSON fixture can protect the Python/Swift boundary.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable

WINDOW = timedelta(days=14)
MIN_LABEL_RESPONSES = 5
DECAY_DAYS = 2.0
ENERGY_PRIOR_STD = 2.0                  # TODO 6.5: nested selection, PROJECT.md §6.8
PLEASANTNESS_PRIOR_STD = 1.32           # TODO 7.5 (M5): sigma of the random intercept, PROJECT.md §6.9
STRESS_PRIOR_STD = 2.0                  # TODO 7.2 (M2 c): tau_S of the simulation, PROJECT.md §6.9
NEWTON_STEPS = 5


@dataclass(frozen=True)
class Observation:
    answered_at: datetime
    energy: int
    z_energy: float
    label: bool | None
    usable: bool = True


def sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def past_label(answered_at: datetime, energy: int, prior: Iterable[Observation]) -> bool | None:
    """The label fixed when a response is recorded; future answers never enter it."""
    values = [item.energy for item in prior
              if answered_at - WINDOW <= item.answered_at < answered_at]
    if len(values) < MIN_LABEL_RESPONSES:
        return None
    return energy > sum(values) / len(values)


def _usable(now: datetime, observations: Iterable[Observation]) -> list[Observation]:
    return [item for item in observations
            if item.usable and item.label is not None and now - WINDOW <= item.answered_at < now]


def _weight(now: datetime, item: Observation) -> float:
    return math.exp(-(now - item.answered_at).total_seconds() / 86_400 / DECAY_DAYS)


def estimate(now: datetime, z_energy: float, observations: Iterable[Observation],
             prior_std: float = ENERGY_PRIOR_STD) -> tuple[float, float, int]:
    """Return (offset, personalised probability, usable labelled response count); the pleasantness
    layer is the same with `prior_std=PLEASANTNESS_PRIOR_STD`."""
    usable = _usable(now, observations)
    if not usable:
        return 0.0, sigmoid(z_energy), 0
    offset = 0.0
    for _ in range(NEWTON_STEPS):
        gradient = offset / prior_std ** 2
        hessian = 1.0 / prior_std ** 2
        for item in usable:
            weight = _weight(now, item)
            probability = sigmoid(item.z_energy + offset)
            gradient += weight * (probability - int(item.label))
            hessian += weight * probability * (1.0 - probability)
        offset -= gradient / hessian
    return offset, sigmoid(z_energy + offset), len(usable)


def posterior_variance(now: datetime, offset: float, observations: Iterable[Observation],
                       prior_std: float = ENERGY_PRIOR_STD) -> float:
    """1/H at `offset` (Laplace, TODO 7.7 M7): H = sum of w p(1 - p) over the answers `estimate`
    uses, plus 1/prior_std^2; prior_std^2 without answers."""
    hessian = 1.0 / prior_std ** 2
    for item in _usable(now, observations):
        probability = sigmoid(item.z_energy + offset)
        hessian += _weight(now, item) * probability * (1.0 - probability)
    return 1.0 / hessian


def confidence(probability: float, variance: float) -> float:
    """M7: |p~ - 1/2| with p~ = sigmoid(logit(p) / sqrt(1 + pi v / 8)), p clipped to [1e-6, 1 - 1e-6]."""
    p = min(max(probability, 1e-6), 1 - 1e-6)
    return abs(sigmoid(math.log(p / (1 - p)) / math.sqrt(1 + math.pi * variance / 8)) - 0.5)
