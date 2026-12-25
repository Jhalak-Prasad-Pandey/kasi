"""How many answers can skip the human check?

The tool is used as intended. Suppose that people have checked the 900 answers of one AI in one
language, and that at most 10% of the accepted answers may be wrong. With other questions of the
same kind the result would differ a little. To see how much, the check is repeated with 200
samples of the questions, drawn with replacement.
"""

from __future__ import annotations

import random

from common import percent, table
from reading_test import load

import kasi

LIMIT = 0.10
SAMPLES = 200


def accepted_share(scored: list[tuple[float, bool]]) -> float:
    return kasi.certify(*zip(*scored, strict=True), LIMIT).accept_rate


def shown(share: float) -> str:
    return percent(share, 0) if share else "none"


def report() -> str:
    rng = random.Random("skipping the check")
    rows = []
    for (model, language), answers in load().items():
        scored = answers.scored()
        samples = [rng.choices(scored, k=len(scored)) for _ in range(SAMPLES)]
        shares = sorted(map(accepted_share, samples))
        low, high = (shares[round(q * (SAMPLES - 1))] for q in (0.05, 0.95))
        rows.append(
            [
                f"{model}, {language}",
                f"**{shown(accepted_share(scored))}**",
                f"{shown(low)} to {shown(high)}" if high else "none",
            ]
        )
    return "\n\n".join(
        [
            "## How many answers can skip the human check?",
            "Suppose that people have checked the 900 answers of each AI in each language, and "
            f"that at most {percent(LIMIT, 0)} of the accepted answers may be wrong. This is the "
            "share of the answers that Kasi then accepts. The range says how much it would change "
            f"with other questions of the same kind: the middle 90% of {SAMPLES} samples of the "
            "questions, drawn with replacement.",
            table(["", "Accepted", "90% range"], rows),
        ]
    )


if __name__ == "__main__":
    print(report())
