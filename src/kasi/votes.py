"""Scores from agreement: ask an AI several times, or ask several AIs, and count the votes.

Use this when an AI gives no confidence of its own. Agreement is only a score like any other. It
says how sure the AI is, not that it is right, so it needs a certificate too.

A case is a dict with the recorded answers of each AI and, if a person checked it, the right one:

    {"answers": {"small": ["A", "A", "B"], "large": ["A"]}, "gold": "A"}
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple

from .certify import Certificate, certify
from .text import normalise

Case = Mapping[str, Any]
Normaliser = Callable[[object], str]


@dataclass(frozen=True, init=False)
class Design:
    """Which AIs vote, and how many votes each one casts. Put the cheapest AI first.

    >>> Design({"small": 3, "large": 1})

    An answer is accepted when every AI gives it in at least a certain share of its votes. That
    share is the cut-off, and a certificate chooses it.
    """

    votes: tuple[tuple[str, int], ...]

    def __init__(self, votes: Mapping[str, int]) -> None:
        if not votes or any(count < 1 for count in votes.values()):
            raise ValueError("a design needs at least one AI, and at least one vote from each")
        object.__setattr__(self, "votes", tuple(votes.items()))

    def __str__(self) -> str:
        return " + ".join(f"{count} x {name}" for name, count in self.votes)

    @property
    def calls(self) -> int:
        """Votes in total."""
        return sum(count for _, count in self.votes)

    def cutoffs(self) -> list[float]:
        """Every cut-off above one half that makes a difference, strictest first.

        They depend on the design alone, never on the data, so all of them may be tried.
        """
        shares = {
            agreeing / count
            for _, count in self.votes
            for agreeing in range(count // 2 + 1, count + 1)
        }
        return sorted(shares, reverse=True)

    def needed(self, cutoff: float) -> list[int]:
        """How many votes each AI must give to the same answer."""
        if cutoff <= 0.5:
            raise ValueError("the cut-off must be above one half")
        return [max(count // 2 + 1, math.ceil(cutoff * count - 1e-9)) for _, count in self.votes]


class Vote(NamedTuple):
    """The most common answer and the smallest share of votes that any AI gave to it."""

    answer: str
    score: float


class Decision(NamedTuple):
    """The outcome of asking live."""

    answer: str | None
    accepted: bool
    calls: int


def count_votes(
    answers: Mapping[str, Sequence[object]], design: Design, same: Normaliser = normalise
) -> Vote:
    """Answer and agreement score of one case, from the first recorded answers of each AI.

    `same` turns an answer into the form in which answers are compared. An answer that becomes
    '' (nothing usable) never counts as agreement.
    """
    counts = []
    for name, votes in design.votes:
        recorded = answers[name][:votes]
        if len(recorded) < votes:
            raise ValueError(f"{name!r} has {len(recorded)} recorded answers, {votes} are needed")
        counts.append((Counter(same(answer) for answer in recorded), votes))
    pooled = sum((count for count, _ in counts), Counter())
    del pooled[""]
    if not pooled:
        return Vote("", 0.0)
    answer, _ = pooled.most_common(1)[0]  # the first one seen wins a tie
    return Vote(answer, min(count[answer] / votes for count, votes in counts))


def ask_live(
    design: Design, cutoff: float, ask: Callable[[str], object], same: Normaliser = normalise
) -> Decision:
    """Ask for one vote at a time and stop as soon as the decision is certain.

    `ask(name)` must return one fresh answer from that AI. The decision is always the one that
    all votes together would give; only the number of calls is smaller.
    """
    candidate = None
    calls = 0
    for (name, votes), needed in zip(design.votes, design.needed(cutoff), strict=True):
        counts: Counter[str] = Counter()
        for still_to_come in reversed(range(votes)):
            counts[same(ask(name))] += 1
            counts[""] = 0  # nothing usable: not a vote for anything
            calls += 1
            leader = candidate if candidate is not None else max(counts, key=counts.__getitem__)
            if counts[leader] >= needed:
                candidate = leader
                break
            if counts[leader] + still_to_come < needed:
                return Decision(candidate, False, calls)
    return Decision(candidate, True, calls)


def is_right(answer: str, case: Case, same: Normaliser = normalise) -> bool:
    """Whether a normalised answer equals the right one."""
    right = same(case["gold"])
    if right == "":
        raise ValueError(f"the right answer {case['gold']!r} has no letters or digits")
    return answer == right


def certify_design(
    cases: Sequence[Case],
    design: Design,
    limit: float,
    confidence: float = 0.90,
    same: Normaliser = normalise,
) -> Certificate:
    """Certificate for one design, chosen in advance. To choose between designs, use `plan`."""
    scores, correct = [], []
    for case in cases:
        if case.get("gold") is not None:
            vote = count_votes(case["answers"], design, same)
            scores.append(vote.score)
            correct.append(is_right(vote.answer, case, same))
    if not scores:
        raise ValueError("no checked cases: at least some need a 'gold' answer")
    return certify(scores, correct, limit, confidence, design.cutoffs())
