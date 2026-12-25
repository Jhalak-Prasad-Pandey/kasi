import pytest

from kasi import extract_choice, extract_number, normalise


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("  Card  Lost. ", "card lost"),
        ("(5).", "5"),
        (".5", ".5"),
        ("काठमाडौँ ।", "काठमाडौँ ।"),
        ("?!", ""),
        (None, ""),
        (7, "7"),
    ],
)
def test_normalise(answer, expected):
    assert normalise(answer) == expected


@pytest.mark.parametrize(
    ("answer", "letter"),
    [
        ("B", "B"),
        ("b)", "B"),
        ("(D)", "D"),
        ("The answer is C.", "C"),
        ("Answer: A", "A"),
        ("C. because", "C"),
        ("I think B", "B"),
        ("It is a hard one", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_extract_choice(answer, letter):
    assert extract_choice(answer) == letter


@pytest.mark.parametrize(
    ("answer", "number"),
    [
        ("ANSWER: 7", "7"),
        ("a 3\nANSWER: 1,250.50 dollars", "1250.5"),
        ("it is 42.", "42"),
        ("ANSWER: -3", "-3"),
        ("ANSWER: 7.0", "7"),
        ("none", ""),
        (None, ""),
    ],
)
def test_extract_number(answer, number):
    assert extract_number(answer) == number
