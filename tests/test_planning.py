"""plan() on simulated AIs whose true error rate is known exactly."""

import math
import random

import pytest

import kasi
from kasi import planning

ANSWERS = ("right", "x", "y")
# A world is a list of (share of cases, {AI: probability of each answer}).
NOISY = [
    (0.75, {"cheap": (0.92, 0.05, 0.03), "strong": (0.97, 0.02, 0.01)}),
    (0.20, {"cheap": (0.45, 0.45, 0.10), "strong": (0.70, 0.25, 0.05)}),
    (0.05, {"cheap": (0.05, 0.90, 0.05), "strong": (0.10, 0.85, 0.05)}),  # both wrong together
]


def each_ai_at_the_limit(rate: float) -> list:
    """Every AI has its own trap cases, so each one alone is wrong in exactly this share."""
    right, trapped, names = (1, 0, 0), (0, 1, 0), "abcd"
    traps = [(rate, {n: trapped if n == victim else right for n in names}) for victim in names]
    return [(1 - len(names) * rate, dict.fromkeys(names, right)), *traps]


def draw_cases(world: list, n: int, recorded: int, rng: random.Random, unlabelled: int = 0):
    kinds = rng.choices([ais for _, ais in world], [share for share, _ in world], k=n + unlabelled)
    return [
        {
            "id": i,
            "gold": "right" if i < n else None,
            "answers": {name: rng.choices(ANSWERS, p, k=recorded) for name, p in ais.items()},
        }
        for i, ais in enumerate(kinds)
    ]


def true_error(world: list, design: kasi.Design, cutoff: float) -> float:
    """Exact error rate among accepted answers on fresh cases."""
    accepted = wrong = 0.0
    for share, ais in world:
        for answer in range(3):
            chance = share
            for (name, votes), needed in zip(design.votes, design.needed(cutoff), strict=True):
                p = ais[name][answer]
                chance *= sum(
                    math.comb(votes, k) * p**k * (1 - p) ** (votes - k)
                    for k in range(needed, votes + 1)
                )
            accepted += chance
            wrong += chance if answer else 0.0
    return wrong / accepted if accepted else 0.0


@pytest.mark.parametrize("share", [0.3, 0.5, 0.7])
@pytest.mark.parametrize(
    ("world", "votes", "limit", "finds_one"),
    [
        (each_ai_at_the_limit(0.02), (1,), 0.10, True),
        (NOISY, (1, 3), 0.15, True),
        (NOISY, (1, 3), 0.001, False),
    ],
)
def test_choosing_and_certifying_never_share_a_case(
    monkeypatch, world, votes, limit, finds_one, share
):
    calls = []

    def spy(cases, design, *rest):
        calls.append((design, {case["id"] for case in cases}))
        return kasi.certify_design(cases, design, *rest)

    monkeypatch.setattr(planning, "certify_design", spy)
    cases = draw_cases(world, 200, max(votes), random.Random(3), unlabelled=40)
    result = kasi.plan(cases, limit, votes=votes, screening_share=share)

    screening = calls[: len(result.options)]
    seen = screening[0][1]
    assert all(ids == seen for _, ids in screening)
    assert len(seen) == round(share * 200)
    assert (result.chosen is not None) == finds_one
    if finds_one:
        assert len(calls) == len(screening) + 1  # the held-out cases are used once
        design, held_out = calls[-1]
        assert design == result.chosen
        assert not seen & held_out
        assert seen | held_out == set(range(200))


@pytest.mark.parametrize(
    ("world", "limit", "checked", "votes", "repeats"),
    [
        (each_ai_at_the_limit(0.10), 0.10, 400, (1,), 200),
        (each_ai_at_the_limit(0.05), 0.05, 300, (1,), 200),
        (NOISY, 0.10, 300, (1, 3), 100),
    ],
)
def test_the_promise_survives_the_choice(world, limit, checked, votes, repeats):
    rng = random.Random(11)
    allowed = 0.10
    broken = trusted_screening = certified = 0
    for seed in range(repeats):
        result = kasi.plan(
            draw_cases(world, checked, max(votes), rng), limit, votes=votes, seed=seed
        )
        if result.chosen is None:
            continue
        screened = next(o.screening for o in result.options if o.design == result.chosen)
        trusted_screening += true_error(world, result.chosen, screened.cutoff) >= limit - 1e-12
        if result.certificate.certified:
            certified += 1
            error = true_error(world, result.chosen, result.certificate.cutoff)
            broken += error >= limit - 1e-12
    assert broken / repeats <= allowed + 3 * math.sqrt(allowed * (1 - allowed) / repeats)
    assert certified / repeats > 0.3  # the test is not empty
    if world is not NOISY:  # without held-out cases the promise would be broken far more often
        assert trusted_screening / repeats > broken / repeats + 0.05


def test_wrong_settings_give_a_clear_message():
    cases = draw_cases(NOISY, 60, 3, random.Random(1))
    with pytest.raises(ValueError, match="at least 20"):
        kasi.plan(cases[:19], 0.10)
    for share in (0, 1, -0.25, 1.5):
        with pytest.raises(ValueError, match="screening_share"):
            kasi.plan(cases, 0.10, screening_share=share)
    for share in (0.001, 0.999):  # both parts keep at least 10 cases
        result = kasi.plan(cases, 0.10, screening_share=share)
        assert result.options[0].screening.tested in (10, 50)
