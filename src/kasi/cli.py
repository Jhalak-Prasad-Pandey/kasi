"""The command line: kasi check, kasi size, kasi audit."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from . import __version__
from .certify import certify, positions
from .check import answers_to_check
from .monitor import AuditMonitor
from .tables import decode_text, read_cases

GOOD, NOT_GOOD, FAILED = 0, 1, 2


def _share(text: str) -> float:
    """A share written as 0.03 or as 3%."""
    try:
        value = float(text[:-1]) / 100 if text.endswith("%") else float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a number") from None
    if not 0 <= value < 1:
        raise argparse.ArgumentTypeError(f"write a share such as 0.03 or 3%, not {text}")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kasi",
        description="Find out which AI answers can be accepted without a person checking them.",
    )
    parser.add_argument("--version", action="version", version=f"kasi {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="find the safe cut-off for a file of checked answers")
    check.add_argument("file", type=Path, help="CSV with the columns score and correct (yes/no)")
    check.set_defaults(run=_check)

    size = commands.add_parser("size", help="how many answers have to be checked")
    size.add_argument(
        "--expected",
        type=_share,
        required=True,
        help="error rate that you expect among the surest answers of the AI, 0.01 or 1%%",
    )
    size.set_defaults(run=_size)

    audit = commands.add_parser("audit", help="look for an alarm in a list of spot checks")
    audit.add_argument("file", type=Path, help="one word per line, right or wrong, oldest first")
    audit.set_defaults(run=_audit)

    for command, confidence in ((check, 0.90), (size, 0.90), (audit, 0.95)):
        command.add_argument(
            "--limit", type=_share, required=True, help="largest error rate allowed, 0.03 or 3%%"
        )
        command.add_argument(
            "--confidence", type=_share, default=confidence, help=f"default: {confidence}"
        )
    return parser


def _check(args: argparse.Namespace) -> int:
    cases = read_cases(args.file.read_bytes())
    scores = [score for score, _ in cases.labelled]
    correct = [right for _, right in cases.labelled]
    result = certify(scores, correct, args.limit, args.confidence)
    print(f"{len(scores)} checked answers, {sum(correct) / len(scores):.1%} right overall.")
    print(result.summary())
    return GOOD if result.certified else NOT_GOOD


def _size(args: argparse.Namespace) -> int:
    count = answers_to_check(args.limit, args.expected, args.confidence)
    if count is None:
        print("More than 200,000. The error rate you expect is too close to the limit.")
        return NOT_GOOD
    surest = positions(count, args.limit, args.confidence)[0] / count
    print(
        f"About {count:,} checked answers.\n"
        f"In 9 of 10 cases that is enough for a certificate for {args.limit:.1%}, if only "
        f"{args.expected:.1%} of the\nAI's surest answers are wrong. Surest means the top "
        f"{surest:.0%}."
    )
    return GOOD


def _audit(args: argparse.Namespace) -> int:
    monitor = AuditMonitor(args.limit, args.confidence)
    text = decode_text(args.file.read_bytes()).removeprefix("\ufeff")
    for number, line in enumerate(text.splitlines(), 1):
        word = line.strip().lower()
        if word == "":
            continue
        if word not in ("right", "wrong"):
            raise ValueError(f"Line {number}: expected 'right' or 'wrong', not '{word}'.")
        monitor.update(word == "wrong")
    print(f"{monitor.checked} spot checks, {monitor.wrong} wrong.")
    if monitor.alarm:
        print(f"ALARM at check {monitor.alarm_at}: more than {args.limit:.1%} are wrong. Stop.")
        return NOT_GOOD
    print("No alarm.")
    return GOOD


def main(argv: list[str] | None = None) -> int:
    """Exit codes: 0 certified or no alarm, 1 no certificate or alarm, 2 something went wrong."""
    args = _parser().parse_args(argv)
    run: Callable[[argparse.Namespace], int] = args.run
    try:
        return run(args)
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return FAILED
