import random

import pytest

from kasi.stats import binom_cdf, error_budget, fewest_cases


def test_binom_cdf_agrees_with_scipy():
    binom = pytest.importorskip("scipy.stats").binom
    rng = random.Random(1)
    for _ in range(3000):
        n = rng.choice([1, 2, 5, 17, 60, 299, 1000, 5000, 40000])
        p = rng.choice([0.0, 1e-6, 0.001, 0.01, 0.05, 0.3, 0.5, 0.9, 0.999, 1.0])
        k = rng.randint(-1, n + 1)
        assert binom_cdf(k, n, p) == pytest.approx(float(binom.cdf(k, n, p)), abs=1e-9)


def test_error_budget_has_no_floating_point_dust():
    assert 1 - 0.9 != 0.1
    assert error_budget(0.9) == 0.1
    for confidence in (0, 1, -0.5, 1.5, 0.99999999):
        with pytest.raises(ValueError, match="confidence"):
            error_budget(confidence)


def test_fewest_cases_is_the_exact_rule_of_three():
    assert fewest_cases(limit=0.01, delta=0.05) == 299
    assert binom_cdf(0, 299, 0.01) <= 0.05 < binom_cdf(0, 298, 0.01)
    assert fewest_cases(limit=0.05, delta=0.05) == 59
