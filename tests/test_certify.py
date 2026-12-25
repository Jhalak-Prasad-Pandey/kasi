import math
import random

import pytest

import kasi
from kasi.certify import positions

REPEATS = 1500
CONFIDENCE = 0.90
SCORES = (1.0, 0.8, 0.6, 0.4)
# For each situation: how common each score is, and how often answers with that score are wrong.
SITUATIONS = {
    "strictest cut-off exactly at the limit": ((0.5, 0.2, 0.2, 0.1), (0.05, 0.05, 0.05, 0.5)),
    "second cut-off exactly at the limit": ((0.4, 0.4, 0.1, 0.1), (0.02, 0.08, 0.05, 0.5)),
    "third cut-off exactly at the limit": ((0.4, 0.2, 0.3, 0.1), (0.01, 0.05, 0.31 / 3, 0.5)),
    "every cut-off too bad": ((0.6, 0.2, 0.1, 0.1), (0.10, 0.2, 0.3, 0.5)),
    "upside down, the surest are the worst": ((0.2, 0.5, 0.2, 0.1), (0.15, 0.01, 0.05, 0.5)),
}
ALLOWED = (1 - CONFIDENCE) + 3 * math.sqrt(CONFIDENCE * (1 - CONFIDENCE) / REPEATS)  # with noise


@pytest.mark.parametrize("checked", [150, 600])
@pytest.mark.parametrize("cutoffs", [None, SCORES[:3]], ids=["usual steps", "fixed cut-offs"])
@pytest.mark.parametrize("situation", SITUATIONS)
def test_the_promise(situation, cutoffs, checked):
    """At most one check in ten may end with a wrong certificate, when it is hardest to call."""
    common, wrong_rate = SITUATIONS[situation]
    limit = 0.05
    rng = random.Random(f"{situation} {checked}")

    true_error = {}  # among all answers at or above each score
    accepted = wrong = 0.0
    for score, share, rate in zip(SCORES, common, wrong_rate, strict=True):
        accepted += share
        wrong += share * rate
        true_error[score] = wrong / accepted

    broken = 0
    for _ in range(REPEATS):
        picks = rng.choices(range(4), common, k=checked)
        scores = [SCORES[i] for i in picks]
        correct = [rng.random() >= wrong_rate[i] for i in picks]
        result = kasi.certify(scores, correct, limit, CONFIDENCE, cutoffs)
        broken += result.certified and true_error[result.cutoff] >= limit - 1e-12
    assert broken / REPEATS <= ALLOWED


@pytest.mark.parametrize("checked", [45, 300])
@pytest.mark.parametrize("good", [0.3, 0.6, 1.0])
def test_the_promise_with_scores_that_are_all_different(good, checked):
    """The less sure, the more often wrong. The rule may accept at most the share `good`."""
    limit = 0.05
    rng = random.Random(f"{good} {checked}")
    broken = 0
    for _ in range(REPEATS):
        scores = [rng.random() for _ in range(checked)]
        # Of the answers above a score s, the share limit * (1 - s) / good is wrong.
        correct = [rng.random() >= 2 * limit * (1 - score) / good for score in scores]
        result = kasi.certify(scores, correct, limit, CONFIDENCE)
        broken += result.certified and 1 - result.cutoff >= good
    assert broken / REPEATS <= ALLOWED


@pytest.mark.parametrize("values", [1_000_000, 5, 1], ids=["different", "votes", "all equal"])
def test_the_order_of_the_answers_does_not_matter(values):
    """Or people could sort their file again and again until it passes."""
    rng = random.Random(values)
    cases = [(math.ceil(rng.random() * values) / values, rng.random() < 0.97) for _ in range(300)]
    orders = [
        cases,
        cases[::-1],
        sorted(cases),
        sorted(cases, key=lambda case: case[1]),
        sorted(cases, key=lambda case: (-case[0], not case[1])),
        rng.sample(cases, len(cases)),
    ]
    assert len({kasi.certify(*zip(*order, strict=True), 0.05) for order in orders}) == 1


def test_the_search_stops_at_the_first_failure():
    # Cut-off 0.8 fails, so 0.6 must not be used even though it looks good on its own.
    scores = [0.9] * 100 + [0.7] * 40 + [0.5] * 2000
    correct = [True] * 100 + [False] * 40 + [True] * 2000
    result = kasi.certify(scores, correct, limit=0.05, cutoffs=[0.8, 0.6, 0.4])
    assert [step.passed for step in result.steps] == [True, False, False]
    assert result.steps[2].p_value < 0.1
    assert result.cutoff == 0.8


def test_the_certificate_is_the_rule():
    scores, correct = [0.9] * 100 + [0.2] * 50, [True] * 100 + [False] * 50
    result = kasi.certify(scores, correct, limit=0.05)
    assert result.certified
    assert (result.accepted, result.wrong, result.tested) == (100, 0, 150)
    assert result.accepts(0.9)
    assert not result.accepts(0.89)
    assert "0.9 or higher" in result.summary()


@pytest.mark.parametrize(
    ("answers", "wrong", "reason"),
    [
        (44, 0, "At least 45 accepted ones are needed"),
        (100, 2, "Even of the 100 answers it was most sure of, 2 were wrong (2.0%)."),
        (100, 2, "That is too close to the limit of 5.0%."),
        (100, 9, "9 were wrong (9.0%). That is more than the limit of 5.0%"),
    ],
)
def test_no_certificate_accepts_nothing_and_says_why(answers, wrong, reason):
    correct = [i >= wrong for i in range(answers)]
    result = kasi.certify([0.9] * answers, correct, limit=0.05)
    assert not result.certified
    assert not result.accepts(1.0)
    assert result.summary().startswith("No certificate")
    assert reason in result.summary()


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"correct": [True]}, "same length"),
        ({"correct": ["yes", "no"]}, "True and False"),
        ({"limit": 3}, "limit"),
        ({"confidence": 90}, "confidence"),
        ({"cutoffs": [0.5, 0.9]}, "strict to loose"),
        ({"cutoffs": []}, "at least one cut-off"),
        ({"scores": [], "correct": []}, "no checked answers"),
    ],
)
def test_wrong_input_gives_a_clear_message(changes, message):
    arguments = {
        "scores": [0.9, 0.8],
        "correct": [True, False],
        "cutoffs": [0.8],
        "limit": 0.05,
    }
    with pytest.raises(ValueError, match=message):
        kasi.certify(**arguments | changes)


@pytest.mark.parametrize(
    ("checked", "expected"),
    [
        (1000, [212, 262, 312, 962, 1000]),  # 45 could pass; 212 is 45 x 4.7, and 1000 / 4.7
        (5000, [474, 724, 974, 4974, 5000]),
        (60, [52, 55, 58, 58, 60]),
        (44, [44]),  # too few for this limit: one step with all of them
    ],
)
def test_the_steps_are_fixed_in_advance(checked, expected):
    steps = positions(checked, limit=0.05)
    assert steps[:3] + steps[-2:] == expected or steps == expected


def test_equal_scores_are_accepted_together():
    scores = [1.0] * 60 + [0.5] * 40
    result = kasi.certify(scores, [True] * 100, limit=0.05)
    assert [(step.cutoff, step.accepted) for step in result.steps] == [(0.5, 100)]
    result = kasi.certify(scores * 3, [True] * 300, limit=0.05)
    assert [(step.cutoff, step.accepted) for step in result.steps] == [(1.0, 180), (0.5, 300)]
