"""The certificate: the lowest cut-off whose accepted answers are proven to be rarely wrong.

Method: "Learn then Test" (Angelopoulos, Bates, Candes, Jordan, Lei; arXiv 2110.01052) with
fixed-sequence testing and exact binomial p-values. docs/how-it-works.md explains every step, and
why the cut-offs may come from the scores of the same answers.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from .stats import binom_cdf, error_budget, fewest_cases


@dataclass(frozen=True)
class Step:
    """One cut-off that was tried."""

    cutoff: float
    accepted: int
    wrong: int
    p_value: float
    passed: bool


@dataclass(frozen=True)
class Certificate:
    """The result of a check.

    If `cutoff` is a number: with the stated confidence, fewer than `limit` of all future answers
    with a score of at least `cutoff` are wrong, as long as they come from the same source as the
    checked ones. If `cutoff` is None, nothing could be certified.
    """

    limit: float
    confidence: float
    cutoff: float | None
    tested: int
    accepted: int
    wrong: int
    steps: tuple[Step, ...] = ()

    @property
    def certified(self) -> bool:
        return self.cutoff is not None

    @property
    def accept_rate(self) -> float:
        """Share of the tested answers that the rule accepts."""
        return self.accepted / self.tested if self.tested else 0.0

    @property
    def error_rate(self) -> float:
        """Share of the accepted answers that were wrong in the test."""
        return self.wrong / self.accepted if self.accepted else 0.0

    def accepts(self, score: float) -> bool:
        """The rule itself: True to accept the answer, False to send it to a person."""
        return self.cutoff is not None and score >= self.cutoff

    def summary(self) -> str:
        if self.cutoff is None:
            return f"No certificate. Keep a person on every answer.\n{self._reason()}"
        return (
            f"Certified. Accept an answer when its score is {self.cutoff!r} or higher.\n"
            f"With {self.confidence:.0%} confidence, fewer than {self.limit:.1%} of the accepted "
            f"answers are wrong.\n"
            f"In the test, {self.accepted} of {self.tested} answers were accepted "
            f"({self.accept_rate:.1%}), and {self.wrong} of those were wrong "
            f"({self.error_rate:.2%})."
        )

    def _reason(self) -> str:
        """Why the strictest cut-off failed."""
        strictest = self.steps[0]
        needed = fewest_cases(self.limit, error_budget(self.confidence))
        if strictest.accepted < needed:
            return (
                f"There are too few checked answers for a limit of {self.limit:.1%}. At least "
                f"{needed} accepted ones are needed, even if every one of them is right."
            )
        share = strictest.wrong / strictest.accepted
        verdict = "more than" if share >= self.limit else "too close to"
        return (
            f"Even of the {strictest.accepted} answers it was most sure of, {strictest.wrong} were "
            f"wrong ({share:.1%}). That is {verdict} the limit of {self.limit:.1%}."
        )


def positions(checked: int, limit: float, confidence: float = 0.90) -> list[int]:
    """How many of the surest answers each step of a check accepts. Fixed before the check.

    The first step lies halfway, as a geometric mean, between the fewest answers that could ever
    pass and all of them. If it accepted fewer, one unlucky error could end the search; if it
    accepted more, it could miss an AI that is only safe when it is very sure. Then come steps of
    5%, until every answer is accepted.
    """
    fewest = fewest_cases(limit, error_budget(confidence))
    first = min(checked, math.floor(math.sqrt(fewest * checked) + 0.5))
    step = max(1, math.floor(checked / 20 + 0.5))
    return [*range(first, checked, step), checked]


def cutoffs_to_try(scores: Sequence[float], limit: float, confidence: float = 0.90) -> list[float]:
    """The scores at these positions, strictest first. Equal scores are accepted together."""
    ranked = sorted(scores, reverse=True)
    return list(dict.fromkeys(ranked[n - 1] for n in positions(len(ranked), limit, confidence)))


def certify(
    scores: Sequence[float],
    correct: Sequence[bool],
    limit: float,
    confidence: float = 0.90,
    cutoffs: Sequence[float] | None = None,
) -> Certificate:
    """Find the lowest cut-off that is certified to keep the error rate below `limit`.

    `scores[i]` says how sure the AI was about answer i (higher means more sure) and `correct[i]`
    whether a person judged it right. The order of the answers does not matter.

    Kasi tests the surest answers first, then more and more of them, and the first failure ends
    the search. That order is what allows trying many cut-offs without weakening the promise.

    `cutoffs` replaces the steps by fixed values, strictest first, such as the possible numbers of
    equal votes. They must not be chosen by looking at which of these answers are right.

    The promise is for one use. Adding answers and trying again until it passes breaks it.
    """
    if len(scores) != len(correct):
        raise ValueError("scores and correct must have the same length")
    if len(scores) == 0:
        raise ValueError("There are no checked answers.")
    if any(isinstance(value, str) for value in correct):
        raise ValueError("correct must contain True and False, not text")
    if not 0 < limit < 1:
        raise ValueError("limit must be between 0 and 1, for example 0.03")
    delta = error_budget(confidence)
    if cutoffs is None:
        cutoffs = cutoffs_to_try(scores, limit, confidence)
    if not cutoffs:
        raise ValueError("need at least one cut-off")
    if any(stricter <= looser for stricter, looser in pairwise(cutoffs)):
        raise ValueError("cutoffs must go down strictly, from strict to loose")

    steps = []
    alive = True
    for cutoff in cutoffs:
        accepted = [right for score, right in zip(scores, correct, strict=True) if score >= cutoff]
        wrong = sum(not right for right in accepted)
        p_value = binom_cdf(wrong, len(accepted), limit)
        alive = alive and p_value <= delta
        steps.append(Step(cutoff, len(accepted), wrong, p_value, alive))

    passed = [step for step in steps if step.passed]
    if not passed:
        return Certificate(limit, confidence, None, len(scores), 0, 0, tuple(steps))
    best = passed[-1]
    return Certificate(
        limit, confidence, best.cutoff, len(scores), best.accepted, best.wrong, tuple(steps)
    )
