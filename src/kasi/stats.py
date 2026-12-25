"""Exact binomial statistics in pure Python.

Nothing here uses a normal approximation, so the results also hold for small samples and for
error rates close to zero.
"""

from __future__ import annotations

import math

_NEGLIGIBLE = 1e-30


def error_budget(confidence: float) -> float:
    """The allowed chance of a wrong claim: 1 - confidence, without floating-point dust.

    (1 - 0.9 is 0.09999999999999998 on a computer; this returns 0.1.)
    """
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1, for example 0.9")
    delta = round(1 - confidence, 6)
    if not 0 < delta < 1:
        raise ValueError("confidence must be between 0.000001 and 0.999999")
    return delta


def _tails(k: int, n: int, p: float) -> tuple[float, float]:
    """Weights of the counts <= k and of the counts > k for Binomial(n, p), up to a common factor.

    The sum starts at the most likely count and works outwards using only +, -, * and /. The web
    page (web/kasi.js) takes the same steps in the same order, so both get the same number to the
    last digit on every computer. Logarithms and exponentials would not guarantee that.
    """
    odds = p / (1.0 - p)
    mode = min(n, int((n + 1) * p))
    low, high = (1.0, 0.0) if mode <= k else (0.0, 1.0)

    weight = 1.0
    for count in range(mode + 1, n + 1):
        weight = weight * (n - count + 1) / count * odds
        if weight < _NEGLIGIBLE:
            break
        if count <= k:
            low += weight
        else:
            high += weight

    weight = 1.0
    for count in range(mode - 1, -1, -1):
        weight = weight * (count + 1) / (n - count) / odds
        if weight < _NEGLIGIBLE:
            break
        if count <= k:
            low += weight
        else:
            high += weight

    return low, high


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p).

    With p set to the error limit this is the exact p-value for "the true error rate is at or
    above the limit" after seeing k wrong answers among n.
    """
    if k < 0:
        return 0.0
    if k >= n or p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    low, high = _tails(k, n, p)
    return low / (low + high) if low <= high else 1.0 - high / (low + high)


def _power(x: float, n: int) -> float:
    """x to a whole power by repeated multiplication (same digits as the web page)."""
    result = 1.0
    while n > 0:
        if n % 2 == 1:
            result *= x
        x *= x
        n //= 2
    return result


def fewest_cases(limit: float, delta: float) -> int:
    """How many cases are needed to certify `limit` if not a single one is wrong."""
    # Logarithms give a first guess; multiplications settle the final answer.
    n = max(1, math.ceil(math.log(delta) / math.log1p(-limit)))
    for _ in range(3):
        if n > 1 and _power(1.0 - limit, n - 1) <= delta:
            n -= 1
    for _ in range(3):
        if _power(1.0 - limit, n) > delta:
            n += 1
    return n
