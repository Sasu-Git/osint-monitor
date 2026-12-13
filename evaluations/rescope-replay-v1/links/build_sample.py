"""Sample builder for the cross-Development link set (O6). frozen 2026-12-13, see SPEC.md.

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> build_sample.py \
        --snapshot <gold-snap.db> --lh-key <long-horizon key.json> [--sha256 <expected>] [--out DIR] [--seed N]

Case = pair of distinct stored Developments (A earlier than B by earliest member time, gap <= 30 days).
Strata (label-free; shared principals = non-hub PERSON/ORG principals, key rules in replaylib.py):
  S1_STRICT  >= 2 shared principals. Sub-tiers by evidence strength (sum of idf of the shared principals; tertiles of the pool).
  S2_NEAR    exactly 1 shared principal.
  S3_RANDOM  gap <= 7 days and NO shared principal of any type (hub or not, any entity type).
Nothing here labels or scores. Writes cases.json (blind label input), key.json (never read by the label server),
split.json, manifest.json, hubs.json next to this script.
"""

from __future__ import annotations

import argparse
import bisect
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import replaylib as L  # noqa: E402

SEED = 20261214
GAP_MAX_D = 30.0
S3_GAP_MAX_D = 7.0
SIDE_ITEMS = 3
MAX_PER_DEV = 4                      # one Development appears in at most this many cases of the set
QUOTA = {"S1_STRICT": 80, "S2_NEAR": 50, "S3_RANDOM": 30}
S1_TIERS = ["S1_strong", "S1_mid", "S1_weak"]      # tertiles of evidence strength, equal quota (27/27/26)


def build(snap: L.Snapshot, seed: int) -> dict:
    rng = random.Random(f"{seed}-links")
    ids = sorted(snap.eligible, key=lambda e: (snap.dev[e]["t0"], e))
    t0 = [snap.dev[e]["t0"].timestamp() / 86400.0 for e in ids]
    pos = {e: i for i, e in enumerate(ids)}

    def gap(a, b):
        return t0[pos[b]] - t0[pos[a]]

    def ordered(a, b):
        return (a, b) if (t0[pos[a]], a) <= (t0[pos[b]], b) else (b, a)

    # ---- pairs sharing a non-hub PERSON/ORG principal, within 30 days
    inv = defaultdict(list)
    for e in ids:
        for k in snap.po.get(e, ()):
            inv[k].append(e)
    shared: dict[tuple[int, int], list] = defaultdict(list)
    for k, lst in inv.items():
        for x in range(len(lst)):
            for y in range(x + 1, len(lst)):
                a, b = ordered(lst[x], lst[y])
                if 0 < gap(a, b) <= GAP_MAX_D:
                    shared[(a, b)].append(k)
    s1_pool = {p: sorted(v) for p, v in shared.items() if len(v) >= 2}
    s2_pool = {p: v for p, v in shared.items() if len(v) == 1}

    # ---- S3 pool: same-week pairs with no shared principal of any type
    inv_all = defaultdict(list)
    for e in ids:
        for k in snap.all_principals.get(e, ()):
            inv_all[k].append(e)
    any_shared30 = set()
    for k, lst in inv_all.items():
        for x in range(len(lst)):
            for y in range(x + 1, len(lst)):
                a, b = ordered(lst[x], lst[y])
                if 0 < gap(a, b) <= GAP_MAX_D:
                    any_shared30.add((a, b))
    total30 = 0
    s3_pool = []
    n = len(ids)
    for i in range(n):
        j30 = bisect.bisect_right(t0, t0[i] + GAP_MAX_D)
        j07 = bisect.bisect_right(t0, t0[i] + S3_GAP_MAX_D)
        for j in range(i + 1, j30):
            if t0[j] > t0[i]:
                total30 += 1
        for j in range(i + 1, j07):
            if t0[j] > t0[i] and (ids[i], ids[j]) not in any_shared30:
                s3_pool.append((ids[i], ids[j]))
    pool30_noshared = total30 - len(any_shared30)

    # ---- S1 evidence strength tiers (tertiles of the pool, label-free)
    strength = {p: sum(snap.idf(k) for k in v) for p, v in s1_pool.items()}
    order = sorted(s1_pool, key=lambda p: (strength[p], p))
    third = len(order) / 3.0
    tier_of = {p: S1_TIERS[min(2, int(i // third))] if third else S1_TIERS[0] for i, p in enumerate(order)}
    tier_pool = {t: sorted(p for p in order if tier_of[p] == t) for t in S1_TIERS}

    # ---- draw
    per_dev = defaultdict(int)
    picked: list[dict] = []

    def draw(pool: list, want: int, stratum: str, tier: str, meta):
        pool = list(pool)
        rng.shuffle(pool)
        got = 0
        for p in pool:
            if got >= want:
                break
            a, b = p
            if per_dev[a] >= MAX_PER_DEV or per_dev[b] >= MAX_PER_DEV:
                continue
            per_dev[a] += 1
            per_dev[b] += 1
            picked.append({"dev_a": a, "dev_b": b, "stratum": stratum, "tier": tier, **meta(p)})
            got += 1
        return got

    want_tier = {"S1_strong": 27, "S1_mid": 27, "S1_weak": QUOTA["S1_STRICT"] - 54}
    for t in S1_TIERS:
        draw(tier_pool[t], want_tier[t], "S1_STRICT", t,
             lambda p: {"shared_principals": [k[0] for k in s1_pool[p]], "strength": round(strength[p], 3)})
    draw(sorted(s2_pool), QUOTA["S2_NEAR"], "S2_NEAR", "S2",
         lambda p: {"shared_principals": [s2_pool[p][0][0]], "strength": round(snap.idf(s2_pool[p][0]), 3)})
    draw(sorted(s3_pool), QUOTA["S3_RANDOM"], "S3_RANDOM", "S3", lambda p: {"shared_principals": [], "strength": None})

    rng.shuffle(picked)
    cases, keys = [], []
    for n_, c in enumerate(picked, 1):
        cid = f"LK{n_:03d}"
        ra, rb = snap.representative(c["dev_a"], SIDE_ITEMS), snap.representative(c["dev_b"], SIDE_ITEMS)
        cases.append({"case_id": cid,
                      "a": {"items": [{k: v for k, v in it.items() if k != "_id"} for it in ra]},
                      "b": {"items": [{k: v for k, v in it.items() if k != "_id"} for it in rb]}})
        keys.append({"case_id": cid, "dev_a": c["dev_a"], "dev_b": c["dev_b"], "stratum": c["stratum"], "tier": c["tier"],
                     "gap_days": round(gap(c["dev_a"], c["dev_b"]), 3), "shared_principals": c["shared_principals"],
                     "strength": c["strength"], "a_items": [it["_id"] for it in ra], "b_items": [it["_id"] for it in rb],
                     "situation_a": snap.dev[c["dev_a"]]["situation_id"], "situation_b": snap.dev[c["dev_b"]]["situation_id"]})

    # ---- split by group: cases sharing a Development stay together (a Situation union was tried and chains most S1 cases
    # into one giant component, so it is not used; Situation ids are kept in key.json for the scorer)
    uf = L.UnionFind()
    for k in keys:
        uf.union(f"D{k['dev_a']}", f"D{k['dev_b']}")
    by_id = {k["case_id"]: k for k in keys}
    split = L.split_groups([{"case_id": k["case_id"]} for k in keys],
                           lambda c: uf.find(f"D{by_id[c['case_id']]['dev_a']}"),
                           lambda c: by_id[c["case_id"]]["tier"], f"{seed}-links")
    side_of = {c: s for s, v in split.items() for c in v}
    for k in keys:
        k["split"] = side_of[k["case_id"]]

    pools = {"S1_STRICT": len(s1_pool), "S2_NEAR": len(s2_pool), "S3_RANDOM_7d": len(s3_pool),
             "S3_no_shared_principal_30d": pool30_noshared, "all_pairs_30d": total30,
             "S1_tiers": {t: len(tier_pool[t]) for t in S1_TIERS},
             "pairs_sharing_only_hub_or_other_principal_uncovered_30d": total30 - len(s1_pool) - len(s2_pool) - pool30_noshared}
    counts = defaultdict(int)
    for k in keys:
        counts[f"{k['stratum']}:{k['split']}"] += 1
        counts[k["tier"] + ":" + k["split"]] += 1
    devs_used = len({d for k in keys for d in (k["dev_a"], k["dev_b"])})
    return {"cases": cases, "keys": keys, "split": split, "pools": pools, "counts": dict(sorted(counts.items())),
            "devs_used": devs_used, "gap_days_max": GAP_MAX_D}


def main():
    ap = argparse.ArgumentParser()
    L.common_args(ap)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else SEED
    out = Path(a.out) if a.out else HERE
    exclude = L.load_exclusion(a.lh_key)
    with L.open_snapshot(a.snapshot, a.sha256) as conn:
        snap = L.Snapshot(conn, exclude)
        r = build(snap, seed)
        write_outputs(out, r, snap, seed, a.sha256)
    print(json.dumps({"pools": r["pools"], "counts": r["counts"], "hubs": len(snap.hubs)}, indent=1))


def write_outputs(out: Path, r: dict, snap: L.Snapshot, seed: int, expected: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    L.write_text(out / "cases.json", L.dumps({"cases": r["cases"]}))
    L.write_text(out / "key.json", L.dumps({"cases": r["keys"], "pools": r["pools"]}))
    L.write_text(out / "split.json", L.dumps(r["split"]))
    hubs = [{"key": k[0], "type": k[1], "df": snap.df[k]} for k in sorted(snap.hubs, key=lambda k: (-snap.df[k], k))]
    L.write_text(out / "hubs.json", L.dumps({"hub_df_threshold": snap.hub_df, "hubs": hubs}))
    m = L.base_manifest(Path(__file__), seed, snap, {
        "GAP_MAX_D": GAP_MAX_D, "S3_GAP_MAX_D": S3_GAP_MAX_D, "SIDE_ITEMS": SIDE_ITEMS, "MAX_PER_DEV": MAX_PER_DEV,
        "QUOTA": QUOTA, "S1_TIERS": S1_TIERS, "TEXT_CHARS": L.TEXT_CHARS}, expected)
    m.update({"pools": r["pools"], "counts": r["counts"], "n_cases": len(r["cases"]), "n_developments_used": r["devs_used"],
              "split_sizes": {k: len(v) for k, v in r["split"].items()},
              "outputs": {f: L.sha256_text_file(out / f) for f in ("cases.json", "key.json", "split.json", "hubs.json")}})
    L.write_text(out / "manifest.json", L.dumps(m))


if __name__ == "__main__":
    main()
