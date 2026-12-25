"""Do strong AIs need this too?

Difficult exam questions (MMLU-Pro). The answer comes from Gemini 3.1 Pro. The score is the number
of other AIs, out of four, that chose the same option.
"""

from __future__ import annotations

import random

from common import percent, read, table

import kasi

LIMITS = (0.08, 0.06, 0.05)
CHECKED = 1500
REPEATS = 500


def load() -> list[tuple[int, bool]]:
    return [(int(row["agreeing"]), row["correct"] == "yes") for row in read("exam_questions.csv")]


def report() -> str:
    questions = load()
    truth = {}  # cut-off -> (share accepted, error rate)
    for least in range(5):
        accepted = [right for agreeing, right in questions if agreeing >= least]
        truth[least] = (len(accepted) / len(questions), accepted.count(False) / len(accepted))
    names = {4: "all 4", 0: "any number"}
    agreement = [
        [names.get(least, f"{least} or more"), percent(share, 0), percent(error)]
        for least, (share, error) in sorted(truth.items(), reverse=True)
    ]

    rng = random.Random("exam questions")
    repeated = []
    for limit in LIMITS:
        certified = broken = 0
        accepted_share = 0.0
        for _ in range(REPEATS):
            sample = rng.choices(questions, k=CHECKED)
            scores, correct = zip(*sample, strict=True)
            rule = kasi.certify(scores, correct, limit, cutoffs=[4, 3, 2, 1, 0])
            if rule.cutoff is not None:
                share, error = truth[rule.cutoff]
                certified += 1
                accepted_share += share
                broken += error >= limit
        repeated.append(
            [
                f"fewer than {percent(limit, 0)}",
                percent(certified / REPEATS, 0),
                percent(accepted_share / REPEATS, 0),
                f"**{percent(broken / REPEATS)}**",
            ]
        )
    return "\n\n".join(
        [
            "## Do strong AIs need this too?",
            f"{len(questions):,} difficult exam questions (MMLU-Pro) answered by Gemini 3.1 Pro. "
            "Four older AIs answered them as well. The more of them agree, the safer the answer:",
            table(["Other AIs that agree", "Questions", "Wrong"], agreement),
            f"The check is repeated {REPEATS} times with {CHECKED:,} questions, drawn at random. "
            "Up to 10% of the checks may end with a wrong certificate:",
            table(["Promise", "Certified", "Accepted", "Checks with a wrong one"], repeated),
        ]
    )


if __name__ == "__main__":
    print(report())
