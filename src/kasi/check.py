"""Checking a file of answers, and how many answers such a file needs."""

from __future__ import annotations

import math
import os
from pathlib import Path

from .certify import Certificate, certify, positions
from .stats import binom_cdf, error_budget, fewest_cases
from .tables import read_cases


def check_file(path: str | os.PathLike[str], limit: float, confidence: float = 0.90) -> Certificate:
    """Read a CSV file of checked answers and find the lowest safe cut-off.

    >>> result = check_file("examples/bank_messages.csv", limit=0.03)
    >>> result.accepts(0.91)
    True
    """
    checked = read_cases(Path(path).read_bytes()).labelled
    scores = [score for score, _ in checked]
    correct = [right for _, right in checked]
    return certify(scores, correct, limit, confidence)


def answers_to_check(
    limit: float,
    expected: float,
    confidence: float = 0.90,
    power: float = 0.90,
    most: int = 200_000,
) -> int | None:
    """About how many answers people have to check to get a certificate with probability `power`.

    `expected` is the error rate that you believe the surest answers have: those that the first
    step of the check accepts, see `positions`. The number is for scores that are all different.
    If many answers share the highest score, as they do with votes, fewer are enough. Returns None
    if more than `most` would be needed, because `expected` is too close to the limit.
    """
    if not 0 <= expected < limit < 1:
        raise ValueError("need 0 <= expected < limit < 1")
    if not 0 < power < 1:
        raise ValueError("power must be between 0 and 1")
    delta = error_budget(confidence)
    fewest = fewest_cases(limit, delta)
    accepted, wrong = fewest, 0  # the test passes with up to `wrong` errors in `accepted` answers
    while accepted <= positions(most, limit, confidence)[0]:
        # More accepted answers give more room for errors only from a certain number on. Just
        # before that number, a certificate is least likely.
        more = accepted + 1
        while binom_cdf(wrong + 1, more, limit) > delta:
            more += 1
        if binom_cdf(wrong, more - 1, expected) >= power:
            checked = max(accepted, math.ceil((accepted - 0.5) ** 2 / fewest))
            unit = int(10 ** max(0, len(str(checked)) - 2))  # two digits are precise enough
            return math.ceil(checked / unit) * unit
        accepted, wrong = more, wrong + 1
    return None
