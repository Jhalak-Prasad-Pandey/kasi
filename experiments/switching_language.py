"""What if the customers switch language?

A rule is certified on questions in English. Then the same questions arrive in Nepali. The promise
only holds for answers of the same kind, so it breaks. How soon do spot checks notice?
"""

from __future__ import annotations

import random
from statistics import median

from common import percent, table
from reading_test import LANGUAGES, load

import kasi

LIMIT = 0.10
RUNS = 1000
MOST_CHECKS = 1000


def checks_until_alarm(accepted: list[bool], rng: random.Random) -> int | None:
    monitor = kasi.AuditMonitor(LIMIT)
    for _ in range(MOST_CHECKS):
        if monitor.update(not rng.choice(accepted)):
            return monitor.alarm_at
    return None


def report() -> str:
    data = load()
    rng = random.Random("switching language")
    rows = []
    for model in dict.fromkeys(model for model, _ in data):
        rule = kasi.certify(*zip(*data[model, "English"].scored(), strict=True), LIMIT)
        for language in LANGUAGES:
            scored = data[model, language].scored()
            accepted = [right for score, right in scored if rule.accepts(score)]
            error = accepted.count(False) / len(accepted)
            if error < LIMIT:
                alarm = "none needed"
            else:
                waits = [checks_until_alarm(accepted, rng) for _ in range(RUNS)]
                found = [wait for wait in waits if wait is not None]
                alarm = f"{median(found):.0f} checks" if len(found) > RUNS / 2 else "rarely"
            rows.append(
                [
                    f"{model}, {language}",
                    percent(len(accepted) / len(scored), 0),
                    f"**{percent(error)}**",
                    alarm,
                ]
            )
    return "\n\n".join(
        [
            "## What if the customers switch language?",
            "For each AI, a rule is certified on the English questions: fewer than "
            f"{percent(LIMIT, 0)} of the accepted answers wrong. Then it is used in all three "
            "languages. The last column says how many random spot checks it typically takes until "
            "the alarm.",
            table(["", "Accepted", "Wrong", "Alarm after"], rows),
        ]
    )


if __name__ == "__main__":
    print(report())
