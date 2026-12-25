"""The web page and the Python package must agree, to the last digit. Needs Node."""

import math
import random

import pytest
from test_tables import ENCODED, READABLE, TABLE, UNREADABLE

import kasi
from kasi.stats import binom_cdf, fewest_cases


def read_in_python(source) -> dict:
    """The result of read_cases in the form in which the web page returns it."""
    try:
        cases = kasi.read_cases(source)
    except ValueError as error:
        return {"error": str(error)}
    return {"labelled": [list(case) for case in cases.labelled], "unlabelled": cases.unlabelled}


def random_cases(rng: random.Random) -> list[tuple[float, bool]]:
    """Checked answers, sometimes with many equal scores."""
    accuracy = rng.uniform(0.5, 0.99)
    steps = rng.choice([1_000_000, 1_000_000, 5, 5, 1])
    cases = []
    for _ in range(rng.choice([1, 10, 40, 200, 700])):
        score = math.ceil(rng.random() ** 0.4 * steps) / steps
        cases.append((score, rng.random() < accuracy + (1 - accuracy) * score))
    return cases


def random_file(rng: random.Random) -> str:
    """Something that looks like a CSV file but often is broken."""
    headers = [
        *("score,correct", "correct,score,note", "answer,gold,score", "score;correct", "x,y"),
        *(
            "note\tscore\tcorrect",
            '"score","correct"',
            "gold,answer,score,x",
            "score,score,correct",
        ),
    ]
    pieces = [
        *(",", ",", ",", "\n", "\n", "\r\n", "\r", '"', '"', '""', " ", ";", "\t", "yes", "no"),
        *("0.9", "0.25", "-3", "1e2", "x", ".5", "(B)", "b", "é", "क", "İ", "Σ", "?", "\0"),
        *("\ufeff", "\u2028", "\x85", "\x1c", "\ufffd", "%", "5%", "0,5", "1.0", "0.0"),
    ]
    rows = [
        *("0.9,yes", "0.1,no", "yes,0.4,n", "b,(B),0.7", "0.3;no", "q\t0.2\tyes", '"0.6","yes"'),
        *("0,3;yes", "93%,yes", "7 %;no", "0.9,1.0"),
        "".join(rng.choice(pieces) for _ in range(rng.randint(0, 7))),
    ]
    body = [rng.choice(rows) for _ in range(rng.randint(0, 5))]
    return rng.choice(headers) + rng.choice(["\n", "\r\n", "\r"]) + "\n".join(body)


def test_same_decisions(web):
    rng = random.Random(9)
    calls, expected = [], []
    for _ in range(400):
        cases = random_cases(rng)
        limit = rng.choice([0.01, 0.03, 0.05, 0.1, 0.2])
        confidence = rng.choice([0.90, 0.95, 0.99])
        calls.append(("certify", cases, limit, confidence))
        result = kasi.certify(*zip(*cases, strict=True), limit, confidence)
        steps = [
            {"cutoff": s.cutoff, "accepted": s.accepted, "wrong": s.wrong, "passed": s.passed}
            for s in result.steps
        ]
        summary = {
            name: getattr(result, name) for name in ("cutoff", "tested", "accepted", "wrong")
        }
        expected.append(summary | {"steps": steps})
    assert web(calls) == expected
    assert 50 < sum(result["cutoff"] is not None for result in expected) < 350


def test_same_alarms(web):
    rng = random.Random(10)
    calls, expected = [], []
    for limit in [0.0005, 0.01, 0.03, 0.1, 0.3, 0.5, 0.9, 0.998, 0.999, 0.9995] * 20:
        rate = min(1, limit * rng.choice([0.5, 1, 3]))
        results = [rng.random() < rate for _ in range(300)]
        monitor = kasi.AuditMonitor(limit)
        for wrong in results:
            monitor.update(wrong)
        calls.append(("monitor", results, limit, 0.95))
        expected.append({"checked": 300, "wrong": monitor.wrong, "alarmAt": monitor.alarm_at})
    assert web(calls) == expected


def test_same_digits(web):
    rng = random.Random(2)
    points = [(2, 5, 0.5), (0, 1, 0.999)]
    for _ in range(4000):
        n = rng.choice([1, 7, 60, 400, 5000, 40000])
        p = rng.choice([0.5, 0.03, 0.001, 0.999, rng.random()])
        k = int(n * p + rng.gauss(0, 3) * (n * p * (1 - p)) ** 0.5)
        points.append((k, n, p))
    assert web([("binomCdf", *point) for point in points]) == [binom_cdf(*p) for p in points]

    limits = [
        (rng.choice([0.5, 0.03, 0.01, 0.999, rng.uniform(0.001, 0.999)]), rng.uniform(0.001, 0.9))
        for _ in range(1000)
    ]
    assert web([("fewestCases", *x) for x in limits]) == [fewest_cases(*x) for x in limits]


def test_same_reading_of_files(web, examples):
    rng = random.Random(4)
    texts = [text for text, *_ in READABLE.values()] + list(UNREADABLE)
    texts += [path.read_text("utf-8") for path in examples.glob("*.csv")]
    texts += [random_file(rng) for _ in range(4000)]
    expected = [read_in_python(text) for text in texts]
    for text, page, python in zip(
        texts, web([("readCases", text) for text in texts]), expected, strict=True
    ):
        assert page == python, repr(text[:200])
    assert sum("error" not in result for result in expected) > 500


def test_same_reading_of_encodings(web):
    files = [
        *ENCODED.values(),
        TABLE.encode("utf-16-le"),  # no mark: refused by both
        "score;correct\n0.9;yesé".encode("cp1252"),
        "answer;gold;score\né;è;0.9".encode("cp1252"),
        b"\xff",
        b"",
    ]
    assert web([("readBytes", data.hex()) for data in files]) == [read_in_python(d) for d in files]


@pytest.mark.parametrize(
    "name",
    [
        "bank_messages.csv",
        "reading_english.csv",
        "reading_nepali.csv",
        "reading_nepali_new_ai.csv",
    ],
)
def test_the_page_shows_the_example_files(web, examples, name):
    """web/examples.js is made from the files in examples/ and must not go out of date."""
    shown = web([("exampleCases", name)])[0]
    assert shown == read_in_python((examples / name).read_bytes())
