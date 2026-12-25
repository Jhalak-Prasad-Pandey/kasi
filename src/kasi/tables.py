"""Reading a table of checked answers.

The reader is written by hand, instead of using the csv module, so that the web page
(web/kasi.js) and this package read every file in exactly the same way.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from typing import NamedTuple

from .text import normalise, trim

_YES = {"1", "1.0", "yes", "y", "true", "right", "correct", "ok"}
_NO = {"0", "0.0", "no", "n", "false", "wrong", "incorrect"}
_NUMBER = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
_COLUMNS = ("score", "correct", "answer", "gold")
_UNREADABLE = "\ufffd"
_SAVE_AS = "UTF-8 (in Excel: 'CSV UTF-8')"


class Cases(NamedTuple):
    """The content of a table."""

    labelled: list[tuple[float, bool]]  # (score, was the answer right?)
    unlabelled: list[float]  # scores of answers nobody checked


def decode_text(data: bytes) -> str:
    """The text of a file: UTF-8, or UTF-16 if it starts with the usual mark (Excel uses both)."""
    if data[:2] == b"\xff\xfe":
        return data.decode("utf-16-le", "replace")
    if data[:2] == b"\xfe\xff":
        return data.decode("utf-16-be", "replace")
    return data.decode("utf-8", "replace")


def _separator(text: str) -> str:
    """Comma, semicolon or tab: whichever the first line has most of (the comma wins a tie)."""
    lines = re.split(r"\r\n|\n|\r", text)
    first = next((line for line in lines if trim(line) != ""), "")
    return max(",;\t", key=first.count)


def _parse_csv(text: str, separator: str) -> list[tuple[int, list[str]]]:
    """The rows of a CSV text as (line number, cells), without empty rows.

    A cell counts as quoted only if the quotation mark is the first thing in it, so inch marks
    and other stray quotation marks do no harm.
    """
    rows: list[tuple[int, list[str]]] = []
    row: list[str] = []
    cell = ""
    in_quotes = was_quoted = False
    line = row_line = quote_line = 1

    i = 0
    while i < len(text):
        char = text[i]
        following = text[i + 1 : i + 2]
        if in_quotes:
            if char != '"':
                cell += char
                if char == "\n" or (char == "\r" and following != "\n"):
                    line += 1
            elif following == '"':  # a doubled quotation mark stands for one
                cell += '"'
                i += 1
            else:
                in_quotes = False
        elif char == '"' and not was_quoted and cell.strip(" ") == "":
            in_quotes = was_quoted = True
            cell = ""
            quote_line = line
        elif char == separator:
            row.append(cell)
            cell, was_quoted = "", False
        elif char in "\r\n":
            if char == "\r" and following == "\n":
                i += 1
            row.append(cell)
            rows.append((row_line, row))
            row, cell, was_quoted = [], "", False
            line += 1
            row_line = line
        else:
            cell += char
        i += 1

    if in_quotes:
        raise ValueError(f"Line {quote_line}: a quotation mark is opened but never closed.")
    if cell != "" or row:
        row.append(cell)
        rows.append((row_line, row))
    return [(number, cells) for number, cells in rows if any(trim(c) != "" for c in cells)]


def _find_columns(header: list[str], text: str) -> dict[str, int]:
    names = [trim(name).lower() for name in header]
    for name in _COLUMNS:
        if names.count(name) > 1:
            raise ValueError(f"The column '{name}' appears more than once.")
    columns = {name: names.index(name) for name in _COLUMNS if name in names}
    has_labels = "correct" in columns or ("answer" in columns and "gold" in columns)
    if "score" in columns and has_labels:
        return columns
    if _UNREADABLE in text or "\0" in text:
        raise ValueError(f"The file could not be read as text. Save it as {_SAVE_AS}.")
    raise ValueError(
        "The file needs a 'score' column, and either a 'correct' column (yes/no) "
        "or both 'answer' and 'gold'."
    )


def _read_score(cell: str, line: int, separator: str) -> float:
    """A number such as 0.93, 1e-3 or 93%. Files with semicolons may have a decimal comma: 0,93."""
    percent = cell.endswith("%")
    number = trim(cell[:-1]) if percent else cell
    if separator == ";" and "." not in number:
        number = number.replace(",", ".", 1)
    score = float(number) if _NUMBER.match(number) else math.inf
    if math.isinf(score):
        raise ValueError(f"Line {line}: the score '{cell}' is not a number. Write it like 0.93.")
    return score / 100 if percent else score


def _read_yes_no(cell: str, line: int) -> bool:
    word = cell.lower()
    if word not in _YES and word not in _NO:
        raise ValueError(f"Line {line}: 'correct' must be yes or no, not '{word}'.")
    return word in _YES


def _compare(answer: str, gold: str, line: int) -> bool:
    if _UNREADABLE in gold + answer:  # two different unreadable letters would look equal
        raise ValueError(
            f"Line {line}: 'answer' or 'gold' has unreadable letters. Save the file as {_SAVE_AS}."
        )
    right = normalise(gold)
    if right == "":
        raise ValueError(f"Line {line}: the right answer '{gold}' has no letters or digits.")
    return normalise(answer) == right


def read_cases(source: str | bytes | Iterable[str]) -> Cases:
    """Read a table with a 'score' column and either 'correct' (yes/no) or 'answer' and 'gold'.

    `source` is the text of the file, its bytes, an open text file or a list of lines. Rows
    without a judgement become unlabelled cases. Raises ValueError with the line number if
    something cannot be read; nothing is skipped silently.
    """
    if isinstance(source, (bytes, bytearray)):
        text = decode_text(bytes(source))
    elif isinstance(source, str):
        text = source
    else:
        text = "".join(line if line.endswith(("\n", "\r")) else line + "\n" for line in source)

    text = text.removeprefix("\ufeff")
    separator = _separator(text)
    rows = _parse_csv(text, separator)
    if not rows:
        raise ValueError("The file is empty.")
    columns = _find_columns(rows[0][1], text)

    cases = Cases([], [])
    percent_signs = set()
    for line, cells in rows[1:]:
        values = {
            name: trim(cells[index]) if index < len(cells) else ""
            for name, index in columns.items()
        }
        score = _read_score(values["score"], line, separator)
        percent_signs.add(values["score"].endswith("%"))
        if len(percent_signs) == 2:
            raise ValueError(f"Line {line}: some scores have a % sign and others do not.")
        label = values["correct"] if "correct" in columns else values["gold"]
        if label == "":
            cases.unlabelled.append(score)
        elif "correct" in columns:
            cases.labelled.append((score, _read_yes_no(label, line)))
        else:
            cases.labelled.append((score, _compare(values["answer"], label, line)))
    return cases
