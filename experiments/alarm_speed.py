"""How quickly do spot checks notice that an AI has become worse?"""

from __future__ import annotations

import random
from statistics import median

from common import percent, table

import kasi

LIMIT = 0.03
GOOD_RATE = 0.01
GOOD_CHECKS = 2000
RUNS = 300
MOST_CHECKS = 20_000


def checks_until_alarm(rate: float, good_checks: int, rng: random.Random) -> int:
    """Spot checks from the moment the error rate rises until the alarm (0: a false alarm)."""
    monitor = kasi.AuditMonitor(LIMIT)
    for _ in range(good_checks):
        if monitor.update(rng.random() < GOOD_RATE):
            return 0
    for _ in range(MOST_CHECKS):
        if monitor.update(rng.random() < rate):
            break
    return monitor.checked - good_checks


def report() -> str:
    rng = random.Random("alarm speed")
    rows = []
    for factor in (3, 2, 1.5):
        waits = [
            median(checks_until_alarm(factor * LIMIT, good, rng) for _ in range(RUNS))
            for good in (0, GOOD_CHECKS)
        ]
        rows.append(
            [f"{factor} times the limit ({percent(factor * LIMIT)})"]
            + [f"{wait:,.0f}" for wait in waits]
        )
    false_alarms = 0
    for _ in range(RUNS):
        monitor = kasi.AuditMonitor(LIMIT)
        false_alarms += any(monitor.update(rng.random() < LIMIT) for _ in range(5000))
    return "\n\n".join(
        [
            "## How quickly does the alarm come?",
            f"The limit is {percent(LIMIT, 0)}. Typical number of random spot checks until the "
            f"alarm (the median of {RUNS} simulated watches):",
            table(["Error rate rises to", "From the start", "After 2,000 good checks"], rows),
            "If the error rate stays exactly at the limit, at most 5% of all watches may ever give "
            f"a false alarm. In {RUNS} simulated watches of 5,000 checks each, "
            f"{percent(false_alarms / RUNS)} did.",
        ]
    )


if __name__ == "__main__":
    print(report())
