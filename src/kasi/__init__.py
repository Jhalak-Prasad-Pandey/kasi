"""Kasi: find out which AI answers can be accepted without a person checking them.

Kasi (कसी) is Nepali for touchstone, the dark stone on which a goldsmith tests gold.

>>> import kasi
>>> result = kasi.check_file("answers.csv", limit=0.03)
>>> result.accepts(0.91)
True
"""

__version__ = "0.1.0"

from .certify import Certificate, Step, certify
from .check import answers_to_check, check_file
from .monitor import AuditMonitor
from .planning import Option, Plan, plan
from .retries import RetryExposure, retry_exposure
from .tables import Cases, read_cases
from .text import extract_choice, extract_number, normalise
from .votes import Decision, Design, Vote, ask_live, certify_design, count_votes

__all__ = [
    "AuditMonitor",
    "Cases",
    "Certificate",
    "Decision",
    "Design",
    "Option",
    "Plan",
    "RetryExposure",
    "Step",
    "Vote",
    "answers_to_check",
    "ask_live",
    "certify",
    "certify_design",
    "check_file",
    "count_votes",
    "extract_choice",
    "extract_number",
    "normalise",
    "plan",
    "read_cases",
    "retry_exposure",
]
