"""Candidate rule (O4/O8 amendment): a pair of Developments is a candidate when it shares >= 2 non-hub PERSON/ORG principals
(strict). The looser variant needs >= 1 (comparison only). Hubs come from the frozen links/hubs.json. The rule proposes pairs;
it never creates an edge. Candidate recall is measured on the links development half per links/SPEC.md section 7.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from common import RR, SEED

STRICT_MIN, LOOSE_MIN = 2, 1
PRINCIPAL_TYPES = ("PERSON", "ORG")


def load_hubs(path: Path = RR / "links" / "hubs.json") -> frozenset:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return frozenset((h["key"], h["type"]) for h in d["hubs"])


def nonhub_po(principals, hubs) -> frozenset:
    """Non-hub PERSON/ORG principal keys of one Development. principals: iterable of (key, type)."""
    return frozenset(k for k in principals if k[1] in PRINCIPAL_TYPES and k not in hubs)


def shared_principals(po_a, po_b) -> list:
    return sorted(set(po_a) & set(po_b))


def is_candidate(po_a, po_b, rule: str = "strict") -> bool:
    n = len(set(po_a) & set(po_b))
    return n >= (STRICT_MIN if rule == "strict" else LOOSE_MIN)


# ---------------------------------------------------------------- candidate recall (links/SPEC.md section 7)

def recall_point(pools: dict, n: dict, t: dict, rule: str = "strict", n3_override: float | None = None):
    """pools: {S1, S2, S3} pool sizes; n/t: labelled non-CANNOT_TELL cases and true links per stratum.
    recall = sum_{s in rule} N_s p_s / sum_all N_s p_s. None when the denominator is 0."""
    p = {s: (t[s] / n[s] if n.get(s) else 0.0) for s in ("S1", "S2", "S3")}
    N = {"S1": pools["S1"], "S2": pools["S2"], "S3": pools["S3"] if n3_override is None else n3_override}
    num = N["S1"] * p["S1"] + (N["S2"] * p["S2"] if rule == "loose" else 0.0)
    den = sum(N[s] * p[s] for s in N)
    return (num / den) if den else None


def recall_bootstrap(pools: dict, cases: list[tuple[str, bool]], rule: str, n3_override=None,
                     reps: int = 2000, seed: int = SEED):
    """cases: [(stratum, is_true_link)] (CANNOT_TELL already removed). Stratified bootstrap, percentile 95% interval."""
    by = {s: [c[1] for c in cases if c[0] == s] for s in ("S1", "S2", "S3")}
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        n, t = {}, {}
        for s, v in by.items():
            if not v:
                n[s], t[s] = 0, 0
                continue
            r = [v[rng.randrange(len(v))] for _ in v]
            n[s], t[s] = len(r), sum(r)
        x = recall_point(pools, n, t, rule, n3_override)
        if x is not None:
            vals.append(x)
    vals.sort()
    if not vals:
        return None
    return vals[int(0.025 * (len(vals) - 1))], vals[int(round(0.975 * (len(vals) - 1)))], len(vals)
