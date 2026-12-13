"""Mechanical AWAITING step and the L0 rule proposer."""
from __future__ import annotations

L0_N = None   # set by run_dev.py from the development-only sweep; documented in RESULTS-DEV.md
TRIGGER_RAISE = ("T1", "T2", "T3", "T4", "T5", "T7")   # T6 is a logged flag only
L0_MAIN_TRIGGERS = ("T1", "T2", "T3", "T4", "T5")


def threshold(fired: dict) -> int:
    return 3 if any(t in fired for t in TRIGGER_RAISE) else 2


def awaiting(n_lineages: int, fired: dict) -> bool:
    """Mechanical: lineages below the Development's threshold."""
    return n_lineages < threshold(fired)


def l0_lane(fired: dict, new_lineages_24h: int, n: int) -> str:
    """MAIN if a T1-T5 trigger fired or >= n reports carry a new lineage in the last 24 h, else NOTABLE."""
    if any(t in fired for t in L0_MAIN_TRIGGERS) or new_lineages_24h >= n:
        return "MAIN_UPDATE"
    return "NOTABLE"
