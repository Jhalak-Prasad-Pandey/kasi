import itertools
import math
import random
from fractions import Fraction

import pytest

import kasi


def at_least(needed: int, votes: int, p: float) -> float:
    """Chance of at least `needed` successes in `votes` tries."""
    return sum(
        math.comb(votes, k) * p**k * (1 - p) ** (votes - k) for k in range(needed, votes + 1)
    )


def chance_of_wrong(design: kasi.Design, cutoff: float, ais: dict) -> float:
    """Chance that one try has a wrong answer accepted. Answer 0 is right, 1 and 2 are wrong."""
    needs = list(zip(design.votes, design.needed(cutoff), strict=True))
    return sum(
        math.prod(at_least(needed, votes, ais[name][wrong]) for (name, votes), needed in needs)
        for wrong in (1, 2)
    )


@pytest.mark.parametrize(
    ("votes", "per_vote"),
    [({"a": 2}, 3), ({"a": 3}, 2), ({"a": 1, "b": 1}, 4), ({"a": 2, "b": 1}, 3)],
)
def test_the_bound_holds_on_simulated_ais(votes, per_vote):
    """docs/retry-bound.md: risk within n tries <= share <= risk within n^K tries."""
    rng = random.Random(8)
    design = kasi.Design(votes)
    cutoff = design.cutoffs()[-1]
    kinds = []
    for _ in range(5):
        ais = {}
        for name in votes:
            weights = [rng.random() ** 3 + 1e-6 for _ in range(3)]
            ais[name] = [w / sum(weights) for w in weights]
        kinds.append((ais, chance_of_wrong(design, cutoff, ais)))

    n = 6000
    cases = []
    few = many = 0.0
    for _ in range(n):
        ais, chance = rng.choice(kinds)
        answers = {a: rng.choices("012", ais[a], k=k * per_vote) for a, k in design.votes}
        cases.append({"gold": "0", "answers": answers})
        few += 1 - (1 - chance) ** per_vote
        many += 1 - (1 - chance) ** (per_vote**design.calls)

    exposure = kasi.retry_exposure(cases, design, cutoff)
    noise = 4 * math.sqrt(0.25 / n)
    assert (exposure.few, exposure.many) == (per_vote, per_vote**design.calls)
    assert few / n - noise <= exposure.share <= many / n + noise


@pytest.mark.parametrize(("votes", "recorded"), [(2, 2), (2, 3), (3, 2)])
def test_the_proof_in_exact_fractions(votes, recorded):
    """Any rule, any probabilities: (1-q)^(n^K) <= P(not exposed) <= (1-q)^n, without rounding."""
    rng = random.Random(f"{votes} {recorded}")
    slots = [(vote, place) for vote in range(votes) for place in range(recorded)]
    combinations = list(itertools.product(range(recorded), repeat=votes))
    for _ in range(60):
        chance = [Fraction(rng.randint(1, 9), 10) for _ in range(votes)]  # P(answer 1) per vote
        failing = {a for a in itertools.product((0, 1), repeat=votes) if rng.random() < 0.4}

        def probability(answers, voters, chance=chance):
            return math.prod(
                chance[v] if a else 1 - chance[v] for a, v in zip(answers, voters, strict=True)
            )

        q = sum(probability(answers, range(votes)) for answers in failing)
        not_exposed = Fraction(0)
        for answers in itertools.product((0, 1), repeat=len(slots)):
            log = dict(zip(slots, answers, strict=True))
            if not any(tuple(log[v, c[v]] for v in range(votes)) in failing for c in combinations):
                not_exposed += probability(answers, [vote for vote, _ in slots])
        assert (1 - q) ** (recorded**votes) <= not_exposed <= (1 - q) ** recorded


def test_a_wrong_answer_that_can_be_combined():
    design = kasi.Design({"a": 2})
    risky = {"gold": "A", "answers": {"a": ["A", "B", "B", "A"]}}  # B is possible in both votes
    safe = {"gold": "A", "answers": {"a": ["A", "B", "A", "C"]}}  # no wrong answer in both votes
    unchecked = {"gold": None, "answers": {"a": ["B", "B", "B", "B"]}}
    exposure = kasi.retry_exposure([risky, safe, unchecked], design, cutoff=1.0)
    assert (exposure.share, exposure.cases, exposure.few, exposure.many) == (0.5, 2, 2, 4)


def test_not_enough_recorded_answers():
    cases = [{"gold": "A", "answers": {"a": ["A"]}}]
    with pytest.raises(ValueError, match="not enough recorded answers"):
        kasi.retry_exposure(cases, kasi.Design({"a": 2}), cutoff=1.0)
