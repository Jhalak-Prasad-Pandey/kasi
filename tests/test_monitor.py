import math
import random

import pytest

from kasi import AuditMonitor


def first_alarm(monitor: AuditMonitor, error_rate: float, checks: int, rng: random.Random):
    """How many checks it takes until the alarm, or None."""
    before = monitor.checked
    for _ in range(checks):
        if monitor.update(rng.random() < error_rate):
            return monitor.checked - before
    return None


@pytest.mark.parametrize(("limit", "error_rate"), [(0.05, 0.05), (0.02, 0.02), (0.05, 0.03)])
def test_false_alarms_are_rare_however_long_you_watch(limit, error_rate):
    rng = random.Random(1)
    repeats, allowed = 250, 0.10
    alarms = sum(
        first_alarm(AuditMonitor(limit, 1 - allowed), error_rate, 1500, rng) is not None
        for _ in range(repeats)
    )
    assert alarms / repeats <= allowed + 3 * math.sqrt(allowed * (1 - allowed) / repeats)


def test_a_big_problem_is_found_quickly():
    rng = random.Random(2)
    waits = sorted(first_alarm(AuditMonitor(0.05), 0.15, 1500, rng) for _ in range(250))
    assert waits[125] < 100


def test_a_long_good_period_does_not_hide_a_later_problem():
    rng = random.Random(4)
    waits = []
    for _ in range(100):
        monitor = AuditMonitor(limit=0.03)
        first_alarm(monitor, 0.01, 2000, rng)
        waits.append(first_alarm(monitor, 0.15, 1000, rng))
    assert None not in waits
    assert sorted(waits)[50] < 150


def test_the_alarm_stays_on():
    monitor = AuditMonitor(limit=0.03)
    while not monitor.update(wrong=True):
        assert not monitor.alarm
    at = monitor.alarm_at
    assert all(monitor.update(wrong=False) for _ in range(500))
    assert monitor.alarm_at == at


def test_extreme_limits():
    assert not AuditMonitor(limit=0.9995).update(wrong=True)
    with pytest.raises(ValueError, match="limit"):
        AuditMonitor(limit=3)


def test_the_word_right_is_not_taken_for_a_mistake():
    with pytest.raises(ValueError, match="True or False"):
        AuditMonitor(limit=0.03).update("right")
