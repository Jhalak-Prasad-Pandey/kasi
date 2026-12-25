import random

import pytest

import kasi


def test_count_votes():
    design = kasi.Design({"small": 3, "large": 2})
    answers = {"small": ["A", "a.", "B"], "large": ["A", "A", "ignored: only two votes count"]}
    assert kasi.count_votes(answers, design) == ("a", pytest.approx(2 / 3))
    assert kasi.count_votes({"small": ["", None, "?"], "large": ["", ""]}, design) == ("", 0.0)
    with pytest.raises(ValueError, match="'large' has 1 recorded answers, 2 are needed"):
        kasi.count_votes({"small": ["A"] * 3, "large": ["A"]}, design)


def test_design():
    design = kasi.Design({"small": 5, "large": 2})
    assert str(design) == "5 x small + 2 x large"
    assert design.calls == 7
    assert design.cutoffs() == [1.0, 0.8, 0.6]
    assert design.needed(0.8) == [4, 2]
    assert design == kasi.Design({"small": 5, "large": 2})
    for votes in ({}, {"small": 0}):
        with pytest.raises(ValueError, match="at least one"):
            kasi.Design(votes)


def test_asking_live_gives_the_decision_of_the_full_vote():
    rng = random.Random(3)
    saved = 0
    for _ in range(10_000):
        design = kasi.Design({f"ai{i}": rng.randint(1, 6) for i in range(rng.randint(1, 3))})
        accuracy = rng.choice([0.5, 0.8, 0.95])
        answers = {
            name: [
                "x" if rng.random() < accuracy else rng.choice(["y", "z", ""]) for _ in range(votes)
            ]
            for name, votes in design.votes
        }
        vote = kasi.count_votes(answers, design)
        for cutoff in design.cutoffs():
            replay = {name: iter(recorded) for name, recorded in answers.items()}
            live = kasi.ask_live(design, cutoff, lambda name, replay=replay: next(replay[name]))
            assert live.accepted == (vote.score >= cutoff - 1e-12)
            assert not live.accepted or live.answer == vote.answer
            assert live.calls <= design.calls
            saved += design.calls - live.calls
    assert saved > 0


def test_certify_design():
    cases = [{"answers": {"ai": ["A", "A", "A"]}, "gold": "a"}] * 60
    cases += [{"answers": {"ai": ["A", "B", "A"]}, "gold": "B"}] * 40
    cases += [{"answers": {"ai": ["A", "B", "A"]}, "gold": None}]  # nobody checked this one
    result = kasi.certify_design(cases, kasi.Design({"ai": 3}), limit=0.05)
    assert (result.cutoff, result.accepted, result.tested) == (1.0, 60, 100)


def test_certify_design_needs_usable_right_answers():
    design = kasi.Design({"ai": 1})
    with pytest.raises(ValueError, match="no checked cases"):
        kasi.certify_design([{"answers": {"ai": ["A"]}}], design, limit=0.05)
    with pytest.raises(ValueError, match="no letters or digits"):
        kasi.certify_design([{"answers": {"ai": ["A"]}, "gold": "?!"}], design, limit=0.05)
