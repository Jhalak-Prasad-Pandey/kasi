"""Answer bank messages with a small classifier and write them down: data/bank_messages.csv.

The classifier is a linear model on words, pairs of words and groups of letters. It stands in for
any cheap AI that gives an answer and a score.

Needs NumPy and SciPy, and two files of Banking77 (CC BY 4.0), train.csv and test.csv, from
https://github.com/PolyAI-LDN/task-specific-datasets/tree/master/banking_data

    python bank_classifier.py train.csv test.csv ../data/bank_messages.csv
"""

from __future__ import annotations

import argparse
import csv
import random
import re
from collections import Counter
from itertools import pairwise
from pathlib import Path

import numpy as np
from scipy import sparse

CASES = 1500  # how many of the 3,080 test messages to keep, in random order
SEED = 20261225
STEPS = 150
STEP_SIZE = 40.0
MOMENTUM = 0.9
SHRINKAGE = 1e-5


def read(path: Path) -> list[tuple[str, str]]:
    """Messages with their right answers."""
    with path.open(encoding="utf-8", newline="") as file:
        return [(row["text"], row["category"]) for row in csv.DictReader(file)]


def simplify(message: str) -> str:
    return re.sub(r"[^a-z0-9' ]+", " ", message.lower()).strip()


def features(message: str) -> Counter[str]:
    """Words, pairs of words, and groups of three to five letters."""
    words = simplify(message).split()
    text = f" {' '.join(words)} "
    return Counter(
        [f"word:{word}" for word in words]
        + [f"pair:{first} {second}" for first, second in pairwise(words)]
        + [f"part:{text[i : i + n]}" for n in (3, 4, 5) for i in range(len(text) - n + 1)]
    )


def to_matrix(messages: list[Counter[str]], weights: dict[str, float]) -> sparse.csr_matrix:
    """One row for each message: TF-IDF weights, scaled to length one."""
    column = {feature: i for i, feature in enumerate(weights)}
    rows, columns, values = [], [], []
    for row, counts in enumerate(messages):
        for feature, count in counts.items():
            if feature in weights:
                rows.append(row)
                columns.append(column[feature])
                values.append((1 + np.log(count)) * weights[feature])
    matrix = sparse.csr_matrix((values, (rows, columns)), shape=(len(messages), len(weights)))
    length = np.sqrt(matrix.multiply(matrix).sum(axis=1)).A1
    return (sparse.diags(1 / np.where(length > 0, length, 1)) @ matrix).tocsr()


def probabilities(matrix: sparse.csr_matrix, model: np.ndarray) -> np.ndarray:
    scores = matrix @ model
    scores = np.exp(scores - scores.max(axis=1, keepdims=True))
    return scores / scores.sum(axis=1, keepdims=True)


def train(matrix: sparse.csr_matrix, answers: np.ndarray, kinds: int) -> np.ndarray:
    """Logistic regression, fitted by gradient descent with Nesterov momentum."""
    target = np.eye(kinds)[answers]
    model = np.zeros((matrix.shape[1], kinds))
    speed = np.zeros_like(model)
    transposed = matrix.T.tocsr()
    for _ in range(STEPS):
        error = probabilities(matrix, model + MOMENTUM * speed) - target
        slope = transposed @ error / len(answers) + SHRINKAGE * model
        speed = MOMENTUM * speed - STEP_SIZE * slope
        model += speed
    return model


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("train", type=Path)
    parser.add_argument("test", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    test = read(args.test)
    random.Random(SEED).shuffle(test)
    test = test[:CASES]

    # A message that is also in the test part would give its answer away.
    seen = {simplify(message) for message, _ in test}
    examples = [(m, answer) for m, answer in read(args.train) if simplify(m) not in seen]

    kinds = sorted({answer for _, answer in examples}, key=str.lower)
    counted = [features(message) for message, _ in examples]
    spread = Counter(feature for counts in counted for feature in counts)
    weights = {
        feature: float(np.log((1 + len(counted)) / (1 + messages)) + 1)
        for feature, messages in spread.items()
        if messages >= 2
    }
    model = train(
        to_matrix(counted, weights),
        np.array([kinds.index(answer) for _, answer in examples]),
        len(kinds),
    )

    result = probabilities(to_matrix([features(message) for message, _ in test], weights), model)
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["case", "message", "answer", "score", "gold"])
        for case, ((message, gold), row) in enumerate(zip(test, result, strict=True), 1):
            answer = kinds[int(row.argmax())]
            writer.writerow([case, message, answer, round(float(row.max()), 4), gold])

    right = np.mean([kinds[i] == gold for i, (_, gold) in zip(result.argmax(1), test, strict=True)])
    print(f"trained on {len(examples)} messages, right on {right:.1%} of {len(test)} new ones")


if __name__ == "__main__":
    main()
