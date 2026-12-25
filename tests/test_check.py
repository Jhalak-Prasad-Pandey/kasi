import math
import random

import pytest

import kasi


def test_example_file(examples):
    result = kasi.check_file(examples / "bank_messages.csv", limit=0.03)
    assert result.certified
    assert result.tested == 500
    assert result.accepts(0.91)
    assert not result.accepts(0.2)


def test_the_same_model_passes_in_english_but_not_in_nepali(examples):
    english = kasi.check_file(examples / "reading_english.csv", limit=0.10)
    nepali = kasi.check_file(examples / "reading_nepali.csv", limit=0.10)
    newer = kasi.check_file(examples / "reading_nepali_new_ai.csv", limit=0.10)
    assert english.certified
    assert not nepali.certified
    assert newer.certified
    assert newer.accept_rate < 0.5 < english.accept_rate


def test_a_looser_limit_never_accepts_less_in_the_examples(examples):
    for path in examples.glob("*.csv"):
        shares = [
            kasi.check_file(path, limit).accept_rate
            for limit in (0.01, 0.02, 0.03, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.30)
        ]
        assert shares == sorted(shares), path.name


@pytest.mark.parametrize(
    ("limit", "expected", "confidence"),
    [(0.05, 0.0, 0.90), (0.05, 0.01, 0.90), (0.03, 0.01, 0.90), (0.20, 0.08, 0.95)],
)
def test_the_number_of_answers_to_check_is_enough(limit, expected, confidence):
    """That many answers must give a certificate in at least 90% of real checks."""
    checked = kasi.answers_to_check(limit, expected, confidence)
    rng = random.Random(checked)
    repeats = 600
    certified = 0
    for _ in range(repeats):
        scores = [rng.random() for _ in range(checked)]
        correct = [rng.random() >= expected for _ in range(checked)]
        certified += kasi.certify(scores, correct, limit, confidence).certified
    assert certified / repeats >= 0.90 - 3 * math.sqrt(0.90 * 0.10 / repeats)


def test_no_more_answers_than_needed():
    assert kasi.answers_to_check(0.03, 0.0) == 76
    assert kasi.answers_to_check(0.05, 0.01) < 0.6 * kasi.answers_to_check(0.05, 0.015)


def test_answers_to_check_when_the_expected_rate_is_close_to_the_limit():
    assert 10_000 < kasi.answers_to_check(0.03, 0.02) <= 200_000
    assert kasi.answers_to_check(0.03, 0.029) is None
    with pytest.raises(ValueError, match="expected < limit"):
        kasi.answers_to_check(0.03, 0.03)
