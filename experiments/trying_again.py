"""What if you add answers and try again until it passes?

The AI is wrong in exactly 3% of all cases and the limit is 3%, so every certificate is a wrong
one. Someone checks 100 answers, gets no certificate, checks 50 more, and so on. Nothing has to be
simulated: the chances are followed from one answer to the next.
"""

from __future__ import annotations

from collections.abc import Collection

from common import percent, table

import kasi

LIMIT = ERROR_RATE = 0.03
FIRST, STEP = 100, 50
SIZES = (100, 500, 1000, 2000)


def most_wrong(size: int) -> int:
    """With how many wrong answers among this many does Kasi still give a certificate?"""
    wrong = 0
    while kasi.certify([1.0] * size, [i >= wrong for i in range(size)], LIMIT).certified:
        wrong += 1
    return wrong - 1


def chance_of_certificate(looks: Collection[int]) -> dict[int, float]:
    """For each look, the chance that a certificate was given by then."""
    waiting = [1.0]  # waiting[k]: the chance of k wrong answers so far and no certificate yet
    given = 0.0
    chances = {}
    for size in range(1, max(looks) + 1):
        waiting = [
            right * (1 - ERROR_RATE) + wrong * ERROR_RATE
            for right, wrong in zip([*waiting, 0.0], [0.0, *waiting], strict=True)
        ]
        if size in looks:
            allowed = most_wrong(size) + 1
            given += sum(waiting[:allowed])
            waiting[:allowed] = [0.0] * allowed
            chances[size] = given
    return chances


def report() -> str:
    again = chance_of_certificate(range(FIRST, max(SIZES) + 1, STEP))
    rows = [
        [f"{size:,}", percent(chance_of_certificate([size])[size]), f"**{percent(again[size])}**"]
        for size in SIZES
    ]
    return "\n\n".join(
        [
            "## What if you add answers and try again until it passes?",
            "The AI is wrong in exactly 3% of all cases and the limit is 3%, so every certificate "
            "is a wrong one. At most 10% of the checks may end with one. Looking once is safe. "
            "Looking after every 50 more answers, and stopping at the first success, is not. "
            "These chances are computed exactly, not simulated.",
            table(["Answers checked", "One look at the end", "Look after every 50"], rows),
        ]
    )


if __name__ == "__main__":
    print(report())
