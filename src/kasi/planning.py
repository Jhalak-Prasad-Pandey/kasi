"""Choosing the cheapest voting design without fooling yourself."""

from __future__ import annotations

import itertools
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from .certify import Certificate
from .text import normalise
from .votes import Case, Design, Normaliser, ask_live, certify_design

FEWEST_CHECKED = 20
FEWEST_PER_SIDE = 10


@dataclass(frozen=True)
class Option:
    """A design that was tried on the screening cases. Its numbers are not a promise."""

    design: Design
    screening: Certificate
    calls: float
    cost: float


@dataclass(frozen=True)
class Plan:
    """The design that was chosen, and its certificate from cases that played no part in that."""

    options: tuple[Option, ...]
    chosen: Design | None
    certificate: Certificate | None


def _replay(case: Case) -> Callable[[str], object]:
    """Stands in for the live AIs: every call returns the next recorded answer."""
    recorded = {name: iter(answers) for name, answers in case["answers"].items()}
    return lambda name: next(recorded[name])


def average_calls(
    cases: Sequence[Case], design: Design, cutoff: float, same: Normaliser = normalise
) -> float:
    """Calls per case when asking stops as soon as the decision is certain."""
    return sum(ask_live(design, cutoff, _replay(case), same).calls for case in cases) / len(cases)


def plan(
    cases: Sequence[Case],
    limit: float,
    confidence: float = 0.90,
    *,
    votes: Sequence[int] = (1, 3, 5),
    most_ais: int = 2,
    cost_per_call: float = 0.0,
    cost_per_person: float = 1.0,
    screening_share: float = 0.5,
    seed: int = 0,
    same: Normaliser = normalise,
) -> Plan:
    """Try many voting designs, choose the cheapest, and certify it honestly.

    The checked cases are split at random. The first part compares the designs. The second part
    is used once, to certify the one that was chosen. Choosing and certifying on the same cases
    would promise too much: the winner is partly a lucky one.

    The cost of a case is cost_per_call for each call plus cost_per_person if a person gets it.
    """
    checked = [case for case in cases if case.get("gold") is not None]
    if len(checked) < FEWEST_CHECKED:
        raise ValueError(f"at least {FEWEST_CHECKED} checked cases are needed")
    if not 0 < screening_share < 1:
        raise ValueError("screening_share must be between 0 and 1")

    random.Random(seed).shuffle(checked)
    cut = max(FEWEST_PER_SIDE, round(screening_share * len(checked)))
    cut = min(cut, len(checked) - FEWEST_PER_SIDE)
    screening, held_out = checked[:cut], checked[cut:]

    names = sorted({name for case in checked for name in case["answers"]})
    recorded = {name: min(len(case["answers"].get(name, ())) for case in checked) for name in names}
    options = []
    for size in range(1, most_ais + 1):
        for ais, count in itertools.product(itertools.combinations(names, size), votes):
            if any(recorded[name] < count for name in ais):
                continue
            design = Design(dict.fromkeys(ais, count))
            result = certify_design(screening, design, limit, confidence, same)
            calls = float(design.calls)
            if result.cutoff is not None:
                calls = average_calls(screening, design, result.cutoff, same)
            cost = cost_per_call * calls + cost_per_person * (1 - result.accept_rate)
            options.append(Option(design, result, calls, cost))

    passed = [option for option in options if option.screening.certified]
    if not passed:
        return Plan(tuple(options), None, None)
    best = min(passed, key=lambda option: (option.cost, option.calls)).design
    return Plan(tuple(options), best, certify_design(held_out, best, limit, confidence, same))
