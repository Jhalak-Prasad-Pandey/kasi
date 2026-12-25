"""Compare a strong AI with four older ones on MMLU-Pro and write it down: data/exam_questions.csv.

The makers of MMLU-Pro publish every answer they collected (Apache 2.0). Download the five files
named below from https://github.com/TIGER-AI-Lab/MMLU-Pro/tree/main/eval_results into one folder:

    python exam_answers.py eval_results ../data/exam_questions.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import zipfile
from pathlib import Path

STRONG = "model_outputs_gemini-3.1-pro_5-shots.zip"
OTHERS = [
    "model_outputs_claude-3-5-sonnet-20241022_5shots.json.zip",
    "model_outputs_gpt-4o-2024-08-06_5shots.zip",
    "model_outputs_gemini-1.5-pro-002_5shots.zip",
    "model_outputs_deepseek-chat-v2_5_5shots.zip",
]


def load(path: Path) -> dict[int, dict]:
    """The answers in one published file, by question number."""
    rows = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.endswith(".json") and not name.startswith("__MACOSX"):
                content = json.loads(archive.read(name))
                parts = [content] if isinstance(content, list) else content.values()
                rows += [row for part in parts if isinstance(part, list) for row in part]
    return {row["question_id"]: row for row in rows}


def same_question(first: dict, second: dict) -> bool:
    return all(first[part] == second[part] for part in ("question", "options", "answer"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    strong = load(args.folder / STRONG)
    others = [load(args.folder / name) for name in OTHERS]

    # The questions were corrected over time. Keep those that are the same in all five files.
    kept = [
        number
        for number, row in sorted(strong.items())
        if all(number in other and same_question(row, other[number]) for other in others)
    ]
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["question", "agreeing", "correct"])
        for number in kept:
            answer = strong[number]["pred"]  # empty if the AI gave no usable answer
            agreeing = sum(other[number]["pred"] == answer for other in others) if answer else 0
            correct = "yes" if answer == strong[number]["answer"] else "no"
            writer.writerow([number, agreeing, correct])
    print(f"{len(kept)} of {len(strong)} questions are the same in all five files")


if __name__ == "__main__":
    main()
