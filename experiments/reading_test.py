"""When an AI agrees with itself, is it right?

The same 900 reading questions in three languages, answered by free AIs on a laptop. The data
holds the probability that an AI gives to each option, so nothing has to be sampled: it gives the
same answer ten times out of ten with probability A^10 + B^10 + C^10 + D^10.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from common import percent, read, table

TIMES = 10
TEMPERATURE, TOP_P = 0.8, 0.9  # common settings of programs that run AIs on a laptop
VERY_SURE = 0.99
FEWEST = 20  # with fewer answers than this, a share says nothing
RESAMPLES = 2000
LANGUAGES = ("English", "Nepali", "Romanized Nepali")


@dataclass(frozen=True)
class Answers:
    """The answers of one AI in one language."""

    right: list[int]  # position of the right option for each question
    probabilities: list[list[float]]

    def scored(self) -> list[tuple[float, bool]]:
        """(probability of the most likely option, is that option right?)"""
        return [
            (max(p), p.index(max(p)) == right)
            for p, right in zip(self.probabilities, self.right, strict=True)
        ]


@dataclass(frozen=True)
class Agreement:
    """What happens when the AI gives the same answer every time."""

    happens: float
    expected: float  # share of wrong answers if the AI's own probabilities were right
    wrong: float  # the real share
    low: float
    high: float


def load() -> dict[tuple[str, str], Answers]:
    answers: dict[tuple[str, str], Answers] = {}
    for row in read("reading_test.csv"):
        entry = answers.setdefault((row["model"], row["language"]), Answers([], []))
        entry.right.append("ABCD".index(row["right"]))
        entry.probabilities.append([float(row[option]) for option in "ABCD"])
    return answers


def expected_wrong(probabilities: list[list[float]], times: int = TIMES) -> float:
    """Share of wrong answers among those that always agree, if the AI judged itself correctly."""
    options = [p for question in probabilities for p in question]
    return sum(p**times * (1 - p) for p in options) / sum(p**times for p in options)


def narrowed(probabilities: list[float]) -> list[float]:
    """How often each option comes out at a temperature below 1 and with a top-p limit."""
    powers = [p ** (1 / TEMPERATURE) for p in probabilities]
    chances = [power / sum(powers) for power in powers]
    kept = [0.0] * len(chances)
    for i in sorted(range(len(chances)), key=lambda i: -chances[i]):
        kept[i] = chances[i]
        if sum(kept) > TOP_P:
            break
    return [chance / sum(kept) for chance in kept]


def wrong_when_narrowed(answers: Answers) -> float:
    """Share of wrong answers among those that always agree, with these other settings."""
    agree = wrong = 0.0
    for probabilities, right in zip(answers.probabilities, answers.right, strict=True):
        same = [p**TIMES for p in narrowed(probabilities)]
        agree += sum(same)
        wrong += sum(same) - same[right]
    return wrong / agree


def agreement(answers: Answers, times: int = TIMES) -> Agreement:
    """How often all answers agree, and how often that shared answer is wrong.

    The range says how much the result could change with other questions of the same kind: the
    middle 95% of 2,000 samples of the questions, drawn with replacement.
    """
    agree, wrong = [], []
    for probabilities, right in zip(answers.probabilities, answers.right, strict=True):
        same = [p**times for p in probabilities]
        agree.append(sum(same))
        wrong.append(sum(same) - same[right])
    rng = random.Random("agreement")
    questions = range(len(agree))
    shares = []
    for _ in range(RESAMPLES):
        sample = rng.choices(questions, k=len(agree))
        shares.append(sum(wrong[i] for i in sample) / sum(agree[i] for i in sample))
    shares.sort()
    return Agreement(
        happens=sum(agree) / len(agree),
        expected=expected_wrong(answers.probabilities, times),
        wrong=sum(wrong) / sum(agree),
        low=shares[round(0.025 * RESAMPLES)],
        high=shares[round(0.975 * RESAMPLES) - 1],
    )


def report() -> str:
    agreeing, sure = [], []
    without_rest = 0.0
    data = load()
    for (model, language), answers in data.items():
        result = agreement(answers)
        scaled = [[p / sum(question) for p in question] for question in answers.probabilities]
        without_rest = max(without_rest, result.expected - expected_wrong(scaled))
        scored = answers.scored()
        agreeing.append(
            [
                f"{model}, {language}",
                percent(sum(score for score, _ in scored) / len(scored)),
                percent(sum(right for _, right in scored) / len(scored)),
                percent(result.happens),
                percent(result.expected),
                f"**{percent(result.wrong)}**",
                f"{percent(result.low)} to {percent(result.high)}",
            ]
        )
        confident = [right for score, right in scored if score >= VERY_SURE]
        wrong = confident.count(False)
        sure.append(
            [
                f"{model}, {language}",
                f"{len(confident)} of {len(scored)}",
                f"{wrong}",
                f"**{percent(wrong / len(confident))}**" if len(confident) >= FEWEST else "too few",
            ]
        )
    others = [percent(wrong_when_narrowed(data["Qwen 3.5 4B", language])) for language in LANGUAGES]
    return "\n\n".join(
        [
            "## When an AI agrees with itself, is it right?",
            "The same 900 questions of the Belebele reading test in each language. "
            "Asked ten times, how often would the AI give the same answer every time, and how "
            "often would that answer be wrong? Both are computed exactly from its probabilities. "
            '"Expects" is what would happen if these probabilities were right: an AI that judges '
            "itself well is wrong as often as it expects.",
            table(
                [
                    "",
                    "Expects right",
                    "Is right",
                    "10 of 10 agree",
                    "Then expects wrong",
                    "Then is wrong",
                    "95% range",
                ],
                agreeing,
            ),
            "The first two columns are about all 900 answers, the last three only about those that "
            "agree ten times out of ten.",
            "This is for a temperature of 1, where an AI follows its own probabilities. Many "
            "programs let it choose more narrowly. Then it repeats itself more often, and is "
            f"wrong more often when it does: with temperature {TEMPERATURE} and top-p {TOP_P}, "
            f"Qwen 3.5 4B would be wrong in {others[0]} of these cases in English, {others[1]} in "
            f"Nepali and {others[2]} in Romanized Nepali.",
            "The probabilities of A, B, C and D add up to a little less than 1, because other "
            "words get the rest. It counts as wrong here. Without it, an AI would expect up to "
            f"{100 * without_rest:.1f} percentage points fewer wrong answers.",
            "And when the AI gives its answer a probability of at least 99%:",
            table(["", "Answers", "Wrong", "Share wrong"], sure),
        ]
    )


if __name__ == "__main__":
    print(report())
