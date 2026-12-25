"""Watching a running system through random spot checks.

The monitor is a test martingale: a betting game against the claim "the error rate is within the
limit" (see Ramdas, Grunwald, Vovk, Shafer; arXiv 2210.01948). If the claim is true, the chance
that the winnings ever reach 1/delta is at most delta, however long you watch and however often
you look.
"""

from __future__ import annotations

from .stats import error_budget

# The bets are tuned to error rates this many times the limit.
_WORSE = (1.5, 2.0, 3.0, 5.0)
# A new bet starts every so many checks, so that a long good period cannot hide a later change.
_BLOCK = 50


class AuditMonitor:
    """Raises an alarm when accepted answers have become worse than the limit.

    >>> monitor = AuditMonitor(limit=0.03)
    >>> for wrong in results:           # one True or False per spot check, oldest first
    ...     if monitor.update(wrong):
    ...         print("Stop accepting automatically. Alarm at check", monitor.alarm_at)

    `confidence` 0.95 means that at most 5% of all monitors ever give a false alarm.
    """

    def __init__(self, limit: float, confidence: float = 0.95):
        if not 0 < limit < 1:
            raise ValueError("limit must be between 0 and 1, for example 0.03")
        self.limit = limit
        self.confidence = confidence
        self.checked = 0
        self.wrong = 0
        self.alarm_at: int | None = None
        self._delta = error_budget(confidence)
        rates = (min(0.999, limit * factor) for factor in _WORSE)
        self._rates = [rate for rate in rates if rate > limit]
        self._winnings = [0.0] * len(self._rates)
        self._reserve = 1.0

    def update(self, wrong: bool) -> bool:
        """Record one spot check. Returns True if the alarm is on (it stays on)."""
        if isinstance(wrong, str):
            raise ValueError("wrong must be True or False, not text")
        # The starting money is spread over blocks with weights 1/2, 1/6, 1/12, ... which sum to
        # one. What later blocks will still receive is the reserve.
        block, position = divmod(self.checked, _BLOCK)
        fresh = 1.0 / ((block + 1) * (block + 2)) if position == 0 else 0.0
        self._reserve = 1.0 / (block + 2)
        self.checked += 1
        self.wrong += bool(wrong)
        for i, rate in enumerate(self._rates):
            odds = rate / self.limit if wrong else (1 - rate) / (1 - self.limit)
            self._winnings[i] = (self._winnings[i] + fresh) * odds
        if self.alarm_at is None and self.evidence >= 1 / self._delta:
            self.alarm_at = self.checked
        return self.alarm

    @property
    def alarm(self) -> bool:
        return self.alarm_at is not None

    @property
    def evidence(self) -> float:
        """Current winnings. An alarm is raised when they reach 1 / (1 - confidence)."""
        if not self._rates:
            return 0.0
        total = 0.0
        for amount in self._winnings:  # the built-in sum rounds differently from the web page
            total += amount
        return total / len(self._winnings) + self._reserve
