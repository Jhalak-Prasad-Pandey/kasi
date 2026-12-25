"""How exposed is a voting rule to someone who simply tries again?

A certificate speaks about one use per case. But a person who does not like the outcome can ask
again until a wrong answer slips through. This module measures that from a few recorded test runs,
without running all those retries. The mathematics is in docs/retry-bound.md.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from .text import normalise
from .votes import Case, Design, Normaliser


@dataclass(frozen=True)
class RetryExposure:
    """Two-sided bound on the risk of retries.

    `share` is the share of cases whose recorded answers can be combined into an accepted wrong
    answer. If the AIs answer independently each time, then on average over cases

        risk within `few` tries  <=  share  <=  risk within `many` tries,

    where the risk is the chance that at least one of the tries has a wrong answer accepted.
    """

    share: float
    cases: int
    few: int
    many: int


def retry_exposure(
    cases: Sequence[Case], design: Design, cutoff: float, same: Normaliser = normalise
) -> RetryExposure:
    """Measure the exposure of `design` at `cutoff` from the recorded answers of checked cases.

    With n recorded answers for each of the K votes, `few` is n and `many` is n to the power K.
    Every vote needs its own recorded answers: an AI that casts 3 votes needs at least 3.
    """
    checked = [case for case in cases if case.get("gold") is not None]
    if not checked:
        raise ValueError("no checked cases: at least some need a 'gold' answer")
    per_vote = min(
        len(case["answers"][name]) // votes for case in checked for name, votes in design.votes
    )
    if per_vote < 1:
        raise ValueError("not enough recorded answers for this design")

    exposed = 0
    for case in checked:
        right = same(case["gold"])
        reachable = []  # for each AI, the wrong answers that enough of its votes could give
        for (name, votes), needed in zip(design.votes, design.needed(cutoff), strict=True):
            recorded = [same(answer) for answer in case["answers"][name]]
            slots = [set(recorded[i * per_vote : (i + 1) * per_vote]) for i in range(votes)]
            support = Counter(answer for slot in slots for answer in slot)
            reachable.append({a for a, n in support.items() if n >= needed} - {"", right})
        exposed += bool(set.intersection(*reachable))
    return RetryExposure(exposed / len(checked), len(checked), per_vote, per_vote**design.calls)
