"""Calibration rule (owner rule 2026-12-13: fitted by a RULE over development records only; stated before it was run).

RULE R1 "max-coverage at precision >= 0.90 on both bases":
  Candidate boundaries are the distinct development scores of emitted (non-abstained) records, descending.
  For a candidate c, the consumable set is {emitted records with score >= c}  (high + medium together).
  c is feasible when precision of that set >= 0.90 on the primary basis AND on the secondary basis.
  medium_min = the smallest feasible c, i.e. the one with the highest coverage.
  high_min   = the smallest candidate c' >= medium_min whose set {score >= c'} has precision == 1.0 on both bases
               (tightest 'no error' tier); falls back to medium_min when none exists above it.
  If no candidate is feasible, both boundaries are set above every score (nothing is consumable) and the report says so.
Records see only: case id, label, score, abstain flag, correct flags per basis (harness calibrate()); never gold values.
"""
from __future__ import annotations

from upstream_harness.model import Bands

PRECISION_FLOOR = 0.90


def _prec(rs, basis):
    return sum(bool(r[f"correct_{basis}"]) for r in rs) / len(rs)


def max_coverage_rule(records) -> Bands:
    em = [r for r in records if not r["abstain"]]
    if not em:
        return Bands(1.0e9, 1.0e9)
    cands = sorted({r["score"] for r in em}, reverse=True)
    feasible = [c for c in cands
                if all(_prec([r for r in em if r["score"] >= c], b) >= PRECISION_FLOOR for b in ("primary", "secondary"))]
    if not feasible:
        top = max(cands) * 2 + 1.0
        return Bands(top, top)
    med = min(feasible)
    perfect = [c for c in cands if c >= med
               and all(_prec([r for r in em if r["score"] >= c], b) == 1.0 for b in ("primary", "secondary"))]
    return Bands(min(perfect) if perfect else med, med)
