"""Make the files in examples/ and web/examples.js from the data in experiments/data.

python experiments/make_examples.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA = ROOT / "experiments" / "data"
CHECKED = 500  # so many bank messages come with the right answer, the other 1,000 without
READING_TESTS = {
    "reading_english.csv": ("Qwen 2.5 3B", "English"),
    "reading_nepali.csv": ("Qwen 2.5 3B", "Nepali"),
    "reading_nepali_new_ai.csv": ("Qwen 3.5 4B", "Nepali"),
}


def read(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write(name: str, header: list[str], rows: list[list]) -> None:
    with (ROOT / "examples" / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def bank_messages() -> dict:
    rows = read("bank_messages.csv")
    checked, later = rows[:CHECKED], rows[CHECKED:]
    header = list(rows[0])
    unanswered = [row | {"gold": ""} for row in later]
    write("bank_messages.csv", header, [list(row.values()) for row in checked + unanswered])
    write("bank_messages_later.csv", header, [list(row.values()) for row in later])
    return {
        "labelled": [[float(r["score"]), int(r["answer"] == r["gold"])] for r in checked],
        "unlabelled": [float(r["score"]) for r in later],
        "later": [int(r["answer"] == r["gold"]) for r in later],
    }


def reading_test(name: str) -> dict:
    """The score is the probability of the letter that the model finds most likely."""
    cases = []
    for row in read("reading_test.csv"):
        if (row["model"], row["language"]) == READING_TESTS[name]:
            letter = max("ABCD", key=lambda option: float(row[option]))
            cases.append([float(row[letter]), int(letter == row["right"])])
    rows = [[score, "yes" if right else "no"] for score, right in cases]
    write(name, ["score", "correct"], rows)
    return {"labelled": cases, "unlabelled": []}


def main() -> None:
    examples = {"bank_messages.csv": bank_messages()}
    examples |= {name: reading_test(name) for name in READING_TESTS}
    lines = [
        f"  {json.dumps(name)}: {json.dumps(e, separators=(',', ':'))},"
        for name, e in examples.items()
    ]
    (ROOT / "web" / "examples.js").write_text(
        "// Made by experiments/make_examples.py from experiments/data. Do not edit by hand.\n"
        "// labelled: [score, right]; unlabelled: scores; later: was the unlabelled answer right?\n"
        "const EXAMPLES = {\n" + "\n".join(lines) + "\n};\n\n"
        'if (typeof module !== "undefined") module.exports = EXAMPLES;\n',
        encoding="utf-8",
        newline="\n",
    )
    print("wrote examples/ and web/examples.js")


if __name__ == "__main__":
    main()
