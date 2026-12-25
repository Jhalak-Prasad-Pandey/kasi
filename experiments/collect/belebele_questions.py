"""Turn the Belebele reading test into prompts: the same questions in several languages.

Download the files of your languages first, from the folder `data` of the dataset
facebook/belebele on Hugging Face (CC BY-SA 4.0). Then give each one a name:

    python belebele_questions.py english=eng_Latn.jsonl nepali=npi_Deva.jsonl --output questions
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path) -> dict[tuple[str, int], dict]:
    """Questions by their identity, which is the same in every language."""
    rows = (json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip())
    return {(row["link"], row["question_number"]): row for row in rows}


def prompt(row: dict) -> str:
    options = "".join(f"\n{letter}. {row[f'mc_answer{i}']}" for i, letter in enumerate("ABCD", 1))
    return f"Passage: {row['flores_passage']}\n\nQuestion: {row['question']}{options}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", metavar="name=file", help="one for each language")
    parser.add_argument("--output", type=Path, default=Path("questions"))
    args = parser.parse_args()

    names, paths = zip(*(file.split("=", 1) for file in args.files), strict=True)
    tables = [load(Path(path)) for path in paths]
    shared = sorted(set.intersection(*(set(table) for table in tables)))
    args.output.mkdir(parents=True, exist_ok=True)
    for name, table in zip(names, tables, strict=True):
        with (args.output / f"{name}.jsonl").open("w", encoding="utf-8") as out:
            for number, identity in enumerate(shared):
                row = table[identity]
                question = {
                    "id": number,
                    "prompt": prompt(row),
                    "right": "ABCD"[int(row["correct_answer_num"]) - 1],
                }
                out.write(json.dumps(question, ensure_ascii=False) + "\n")
        print(f"{name}: {len(shared)} questions")


if __name__ == "__main__":
    main()
