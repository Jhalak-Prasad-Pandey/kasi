"""Add the answers of ask_model.py to the table experiments/data/reading_test.csv.

python add_answers.py "Qwen 3.5 4B" Nepali questions/nepali.jsonl answers_nepali.jsonl
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

TABLE = Path(__file__).resolve().parent.parent / "data" / "reading_test.csv"
HEADER = ["model", "language", "question", "right", "A", "B", "C", "D"]


def load(path: Path) -> dict[int, dict]:
    return {row["id"]: row for row in map(json.loads, path.read_text("utf-8").splitlines())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", help="name to show in the tables")
    parser.add_argument("language", help="name to show in the tables")
    parser.add_argument("questions", type=Path)
    parser.add_argument("answers", type=Path)
    args = parser.parse_args()

    questions, answers = load(args.questions), load(args.answers)
    if missing := set(questions) - set(answers):
        parser.error(f"{len(missing)} questions have no answer yet: run ask_model.py again")

    with TABLE.open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.reader(file) if row[:2] != [args.model, args.language]]
    for number, question in sorted(questions.items()):
        probabilities = [f"{answers[number]['probs'][option]:.10g}" for option in "ABCD"]
        rows.append([args.model, args.language, str(number), question["right"], *probabilities])
    with TABLE.open("w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([HEADER, *rows[1:]])
    print(f"{args.model}, {args.language}: {len(questions)} answers added to {TABLE.name}")


if __name__ == "__main__":
    main()
