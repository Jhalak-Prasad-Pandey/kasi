"""Recompute every number and every chart of this project from the data in experiments/data.

    python experiments/reproduce.py            write RESULTS.md and the charts
    python experiments/reproduce.py --check    fail if any of them would change

Needs nothing but Python. Takes less than a minute.
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor

import alarm_speed
import bank_messages
import exam_questions
import reading_test
import skipping_the_check
import switching_language
import trying_again
from charts import DARK, LIGHT, Gap, Stone, gaps, histogram, stones
from common import ROOT, percent

import kasi

SECTIONS = [
    reading_test.report,
    skipping_the_check.report,
    switching_language.report,
    bank_messages.report,
    trying_again.report,
    alarm_speed.report,
    exam_questions.report,
]
INTRODUCTION = """\
# Results

Made by `python experiments/reproduce.py` from the files in [`data`](data). Do not edit by hand:
the continuous integration recomputes this page and fails if a single digit differs."""


def results() -> str:
    with ProcessPoolExecutor() as pool:
        jobs = [pool.submit(section) for section in SECTIONS]
    return "\n\n".join([INTRODUCTION, *(job.result() for job in jobs)]) + "\n"


def stone(model: str, language: str, title: str, limit: float) -> Stone:
    scored = reading_test.load()[model, language].scored()
    rule = kasi.certify(*zip(*scored, strict=True), limit)
    ranked = [right for _, right in sorted(scored, key=lambda case: -case[0])]
    if not rule.certified:
        return Stone(title, "no safe cut-off", ranked, None)
    return Stone(title, f"Kasi accepts {percent(rule.accept_rate, 0)}", ranked, rule.accepted)


def charts() -> dict[str, str]:
    limit = 0.10
    rows = [
        stone("Qwen 2.5 3B", "English", "Small AI from 2024, in English", limit),
        stone("Qwen 2.5 3B", "Nepali", "The same AI, in Nepali", limit),
        stone("Qwen 3.5 4B", "Nepali", "Small AI from 2026, in Nepali", limit),
    ]
    data = reading_test.load()
    ais = {
        "Qwen 3.5 4B": "Qwen 3.5 4B, from 2026",
        "Qwen 2.5 7B": "Qwen 2.5 7B, from 2024",
        "Qwen 2.5 3B": "Qwen 2.5 3B, from 2024",
    }
    names = {"Romanized Nepali": "Nepali in Latin letters"}
    groups = {}
    for model, heading in ais.items():
        found = {
            language: reading_test.agreement(data[model, language])
            for language in reading_test.LANGUAGES
        }
        groups[heading] = [
            Gap(names.get(language, language), one.expected, one.wrong, one.low, one.high)
            for language, one in found.items()
        ]
    repeated = bank_messages.many_times(limit=0.03, checked=500)
    count = len(repeated.errors)
    broken = sum(error >= 0.03 for error in repeated.errors)

    files = {}
    for theme in (LIGHT, DARK):
        files[f"stones-{theme.name}.svg"] = stones(
            "How many answers can be accepted if at most 10% of them may be wrong?",
            "Each streak is one answer, the surest on the left. Kasi accepts up to the white line.",
            rows,
            theme,
        )
        files[f"agreement-{theme.name}.svg"] = gaps(
            "The AI gives the same answer 10 times out of 10. How often is it wrong?",
            "Three small AIs, the same 900 reading questions in each language.",
            ("what the AI expects, by its own probabilities", "the truth, with its 95% range"),
            ("expects", "is wrong"),
            groups,
            theme,
        )
        files[f"promise-{theme.name}.svg"] = histogram(
            f"{count} certificates, {broken} of them wrong",
            [
                "1,000 checks with 500 bank messages each. A certificate promises an error rate "
                "below 3%.",
                "At 90% confidence, up to 100 of the 1,000 checks may give a wrong one.",
            ],
            repeated.errors,
            0.03,
            theme,
        )
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare instead of writing")
    args = parser.parse_args()

    files = {ROOT / "experiments" / "RESULTS.md": results()}
    files |= {ROOT / "docs" / "images" / name: svg for name, svg in charts().items()}
    different = []
    for path, content in files.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                different.append(path)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
            print(f"wrote {path.relative_to(ROOT)}")
    for path in different:
        print(f"{path.relative_to(ROOT)} is out of date", file=sys.stderr)
    if args.check and not different:
        print(f"all {len(files)} files are reproduced exactly")
    return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main())
