"""Small helpers shared by the experiments."""

from __future__ import annotations

import csv
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "experiments" / "data"
sys.path.insert(0, str(ROOT / "src"))  # so that the experiments run without installing kasi


def read(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def percent(share: float, digits: int = 1) -> str:
    return f"{100 * share:.{digits}f}%"


def table(header: list[str], rows: Iterable[list[str]]) -> str:
    """A Markdown table: the first column is text, the others are numbers."""
    lines = [header, ["---"] + ["---:"] * (len(header) - 1), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)
