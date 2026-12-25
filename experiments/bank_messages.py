"""Does the promise hold on new messages?

1,500 messages to a bank, each sorted into one of 77 topics by a simple classifier. People know
the right topic of all of them, so we can check afterwards whether a certificate kept its word.
"""

from __future__ import annotations

import bisect
import random
from itertools import accumulate
from typing import NamedTuple

from common import percent, read, table

import kasi

LIMITS = (0.05, 0.03, 0.02)
CONFIDENCE = 0.90
CHECKED = 500
REPEATS = 1000


class Repeated(NamedTuple):
    certified: float  # share of the checks that gave a certificate
    accepted: float  # share of all messages accepted, on average
    broken: float  # share of the checks whose certificate was wrong
    errors: list[float]  # true error rate of each certificate


def load() -> list[tuple[float, bool]]:
    return [
        (float(row["score"]), row["answer"] == row["gold"]) for row in read("bank_messages.csv")
    ]


def once(limit: float) -> list[str]:
    """Certificate from the first 500 messages, applied to the other 1,000."""
    messages = load()
    checked, new = messages[:CHECKED], messages[CHECKED:]
    rule = kasi.certify(*zip(*checked, strict=True), limit, CONFIDENCE)
    accepted = [right for score, right in new if rule.accepts(score)]
    wrong = accepted.count(False)
    return [
        f"fewer than {percent(limit, 0)}",
        f"{len(accepted)} of {len(new)}",
        f"{wrong}",
        f"**{percent(wrong / len(accepted))}**",
    ]


def many_times(limit: float, checked: int) -> Repeated:
    """1,000 checks, each with another random draw. The truth is known from all 1,500 messages."""
    messages = sorted(load())
    scores = [score for score, _ in messages]
    wrong_below = [0, *accumulate(not right for _, right in messages)]
    rng = random.Random(f"{limit} {checked}")
    accepted = broken = 0.0
    errors = []
    for _ in range(REPEATS):
        sample = rng.choices(messages, k=checked)
        rule = kasi.certify(*zip(*sample, strict=True), limit, CONFIDENCE)
        if rule.cutoff is not None:
            first = bisect.bisect_left(scores, rule.cutoff)
            count = len(scores) - first
            error = (wrong_below[-1] - wrong_below[first]) / count
            errors.append(error)
            accepted += count / len(scores)
            broken += error >= limit
    return Repeated(len(errors) / REPEATS, accepted / REPEATS, broken / REPEATS, errors)


def report() -> str:
    repeated = []
    for limit in LIMITS:
        for checked in (200, 500):
            result = many_times(limit, checked)
            repeated.append(
                [
                    f"fewer than {percent(limit, 0)}, {checked} checked",
                    percent(result.certified, 0),
                    percent(result.accepted, 0),
                    f"**{percent(result.broken)}**",
                ]
            )
    return "\n\n".join(
        [
            "## Does the promise hold on new messages?",
            "500 messages are checked, then the rule is used on 1,000 new ones.",
            table(["Promised error rate", "Accepted", "Wrong", "Error rate"], map(once, LIMITS)),
            "One success could be luck. So the whole check is repeated 1,000 times, each time with "
            "another random draw from the 1,500 messages. At 90% confidence, up to 10% of the "
            "checks may end with a wrong certificate.",
            table(["Promise", "Certified", "Accepted", "Checks with a wrong one"], repeated),
        ]
    )


if __name__ == "__main__":
    print(report())
