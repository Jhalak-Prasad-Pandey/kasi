"""Comparing and parsing short text answers."""

from __future__ import annotations

import re

# Every character that counts as blank space. Written out so that Python and the web page agree.
BLANK = "\t\n\x0b\x0c\r \x1c-\x1f\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
_BLANKS = re.compile(f"[{BLANK}]+")
_ENDS = re.compile(f"^[{BLANK}]+|[{BLANK}]+$")
_OPENING = re.compile(r"^(?:[ ,:;!?\"'`*()\[\]{}]|\.(?!\d))+")  # keeps the point in ".5"
_CLOSING = re.compile(r"[ .,:;!?\"'`*()\[\]{}]+$")


def trim(text: str) -> str:
    """Remove blank space at both ends."""
    return _ENDS.sub("", text)


def normalise(answer: object) -> str:
    """The default way to decide that two answers are the same.

    Ignores upper and lower case, extra spaces, and punctuation at both ends.
    """
    text = "" if answer is None else str(answer)
    text = trim(_BLANKS.sub(" ", text)).lower()
    return _CLOSING.sub("", _OPENING.sub("", text))


def extract_choice(answer: object, letters: str = "ABCD") -> str:
    """The option letter in a short reply: 'b)', '(B) because ...', 'The answer is B'.

    Returns '' if there is none.
    """
    text = "" if answer is None else str(answer).strip()
    text = re.sub(
        r"(?i)^\W*(the\s+)?(correct\s+|best\s+)?(answer|option|choice)\s*(is|:)?\s*", "", text
    )
    found = re.match(rf"\W*([{letters}{letters.lower()}])(?![A-Za-z])", text)
    if not found:  # no letter at the start: look for a capital that stands alone
        found = re.search(rf"(?<![A-Za-z])([{letters}])(?![A-Za-z])", text)
    return found.group(1).upper() if found else ""


def extract_number(answer: object) -> str:
    """The number given as the final answer, always written the same way ('' if none).

    That is the first number after the last 'ANSWER:', or the last number without that marker.
    """
    text = "" if answer is None else str(answer)
    marker = text.upper().rfind("ANSWER:")
    if marker >= 0:
        text = text[marker + len("ANSWER:") :]
    numbers = re.findall(r"-?\d[\d,]*(?:\.\d+)?", text)
    if not numbers:
        return ""
    value = float((numbers[0] if marker >= 0 else numbers[-1]).replace(",", ""))
    return str(int(value)) if value.is_integer() and abs(value) < 1e15 else repr(value)
