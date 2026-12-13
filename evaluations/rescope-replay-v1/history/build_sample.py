"""Sample builder for the historical-context set (O5). frozen 2026-12-13, see SPEC.md.

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> build_sample.py \
        --snapshot <gold-snap.db> --lh-key <long-horizon key.json> [--sha256 <expected>] [--out DIR] [--seed N]

Case = one recent stored Development R plus 5 candidate earlier reports (raw items) published before R's earliest report,
within the prior 90 days (clipped to the snapshot start) and not members of R:
  2 retrieved by shared principals  (items mentioning R's non-hub PERSON/ORG principals; rank: most shared, then most recent)
  2 retrieved by embedding          (cosine of the item embedding to R's centroid; highest first, not already chosen)
  1 random                          (seeded draw from the remaining prior pool)
The order is shuffled and the retrieval source is never shown (it lives only in key.json). Candidates have distinct
normalised titles and none repeats a title of R. Nothing here labels or scores.
Writes cases.json, key.json, split.json, manifest.json next to this script.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import replaylib as L  # noqa: E402

SEED = 20261216
LOOKBACK_D = 90
MIN_HISTORY_D = 30                   # R must open at least this long after the snapshot's first item
N_PRINCIPAL, N_EMBED, N_RANDOM = 2, 2, 1
SIZE_TIERS = [("S_3_5", 3, 5), ("M_6_10", 6, 10), ("L_11_plus", 11, 10 ** 9)]
PER_TIER = 10                        # 30 cases
MIN_TITLE_CHARS = 20
SHOW_R = 2                           # R shown with its earliest 2 and latest 2 reports


def size_tier(n: int) -> str:
    return next(name for name, lo, hi in SIZE_TIERS if lo <= n <= hi)


def load_items(conn, snap: L.Snapshot):
    """All items with a time: id -> dict; plus item -> entity keys (PERSON/ORG only) and key -> item ids."""
    from datetime import datetime
    items = {}
    for i, t, sname, title, content, emb in conn.execute(
            "select r.id, coalesce(r.published_at, r.fetched_at), s.name, r.title, r.content, r.embedding "
            "from raw_items r left join sources s on s.id = r.source_id"):
        if t is None or not title:
            continue
        items[i] = {"id": i, "t": datetime.fromisoformat(str(t)), "source": sname or "?", "title": title, "content": content,
                    "vec": L.unit(np.frombuffer(emb, dtype=np.float32)) if emb else None}
    ent_inv: dict[tuple, set] = defaultdict(set)
    for i, eid in conn.execute("select item_id, entity_id from item_entities"):
        k = snap.keys.get(eid)
        if k and k[1] in L.PRINCIPAL_TYPES and i in items:
            ent_inv[k].add(i)
    return items, ent_inv


def build(snap: L.Snapshot, items: dict, ent_inv: dict, seed: int) -> dict:
    rng = random.Random(f"{seed}-history")
    t_start = min(m["t"] for m in items.values())
    t_min_r = t_start + timedelta(days=MIN_HISTORY_D)
    order = sorted(items, key=lambda i: (items[i]["t"], i))
    times = [items[i]["t"] for i in order]
    import bisect

    pools = defaultdict(list)
    for e in snap.eligible:
        d = snap.dev[e]
        if d["n"] < 3 or d["t0"] < t_min_r or not snap.po.get(e) or snap.centroid(e) is None:
            continue
        pools[size_tier(d["n"])].append(e)
    pool_sizes = {k: len(v) for k, v in sorted(pools.items())}

    picked = []
    for tier, _, _ in SIZE_TIERS:
        lst = sorted(pools.get(tier, []))
        rng.shuffle(lst)
        got = 0
        for e in lst:
            if got >= PER_TIER:
                break
            r = candidates_for(snap, items, ent_inv, e, order, times, rng)
            if r is None:
                continue
            picked.append((tier, e, r))
            got += 1
    rng.shuffle(picked)

    cases, keys = [], []
    for n_, (tier, e, r) in enumerate(picked, 1):
        cid = f"HX{n_:03d}"
        mem = snap.members[e]
        shown = mem if len(mem) <= 2 * SHOW_R else mem[:SHOW_R] + mem[-SHOW_R:]
        cand = list(r)
        rng.shuffle(cand)
        cases.append({"case_id": cid, "n_reports": len(mem), "first_report": snap.fmt_time(snap.dev[e]["t0"]),
                      "last_report": snap.fmt_time(snap.dev[e]["t_last"]),
                      "development": [snap.show_item(m) for m in shown],
                      "candidates": [{"cand_id": f"c{j}", **{k: v for k, v in c["show"].items()}}
                                     for j, c in enumerate(cand, 1)]})
        keys.append({"case_id": cid, "development_id": e, "size_tier": tier, "situation_id": snap.dev[e]["situation_id"],
                     "r_items_shown": [m["id"] for m in shown],
                     "candidates": [{"cand_id": f"c{j}", "item_id": c["id"], "method": c["method"], "score": c["score"],
                                     "also_retrieved_by": c["also"]} for j, c in enumerate(cand, 1)]})
    uf = L.UnionFind()
    owner = {}
    for k in keys:
        uf.find(f"D{k['development_id']}")
        if k["situation_id"] is not None:
            uf.union(f"D{k['development_id']}", f"S{k['situation_id']}")
        for c in k["candidates"]:           # cases that cite the same earlier item stay together
            if c["item_id"] in owner:
                uf.union(f"D{k['development_id']}", owner[c["item_id"]])
            else:
                owner[c["item_id"]] = f"D{k['development_id']}"
    by_id = {k["case_id"]: k for k in keys}
    split = L.split_groups([{"case_id": k["case_id"]} for k in keys],
                           lambda c: uf.find(f"D{by_id[c['case_id']]['development_id']}"),
                           lambda c: by_id[c["case_id"]]["size_tier"], f"{seed}-history")
    side_of = {c: s for s, v in split.items() for c in v}
    counts = defaultdict(int)
    for k in keys:
        k["split"] = side_of[k["case_id"]]
        counts[f"{k['size_tier']}:{k['split']}"] += 1
    return {"cases": cases, "keys": keys, "split": split, "pools": pool_sizes, "counts": dict(sorted(counts.items())),
            "snapshot_first_item": snap.fmt_time(t_start)}


def candidates_for(snap, items, ent_inv, e, order, times, rng):
    """5 candidates for Development e or None when the prior pool cannot supply them."""
    import bisect
    d = snap.dev[e]
    lo = bisect.bisect_left(times, d["t0"] - timedelta(days=LOOKBACK_D))
    hi = bisect.bisect_left(times, d["t0"])                       # strictly before R's earliest report
    members = {m["id"] for m in snap.members[e]}
    r_titles = {L.norm_title(m["title"]) for m in snap.members[e]}
    prior = [i for i in order[lo:hi] if i not in members and len(items[i]["title"]) >= MIN_TITLE_CHARS
             and L.norm_title(items[i]["title"]) not in r_titles]
    if len(prior) < 50:
        return None
    pset = set(prior)
    used_titles, chosen = set(), []

    def take(i, method, score):
        nt = L.norm_title(items[i]["title"])
        if nt in used_titles:
            return False
        used_titles.add(nt)
        chosen.append({"id": i, "method": method, "score": score, "also": [],
                       "show": snap.show_item(items[i])})
        return True

    # principals
    score = defaultdict(int)
    for k in snap.po[e]:
        for i in ent_inv.get(k, ()):
            if i in pset:
                score[i] += 1
    ranked = sorted(score, key=lambda i: (-score[i], -items[i]["t"].timestamp(), i))
    for i in ranked:
        if sum(c["method"] == "principal" for c in chosen) >= N_PRINCIPAL:
            break
        take(i, "principal", score[i])
    if sum(c["method"] == "principal" for c in chosen) < N_PRINCIPAL:
        return None
    # embedding
    cen = snap.centroid(e)
    emb_ids = [i for i in prior if items[i]["vec"] is not None]
    if len(emb_ids) < 10:
        return None
    sims = np.stack([items[i]["vec"] for i in emb_ids]) @ cen
    eo = np.argsort(-sims, kind="stable")
    emb_rank = [emb_ids[j] for j in eo]
    emb_score = {emb_ids[j]: float(sims[j]) for j in eo[:200]}
    n_e = 0
    for i in emb_rank:
        if n_e >= N_EMBED:
            break
        if any(c["id"] == i for c in chosen):
            continue
        if take(i, "embedding", round(emb_score.get(i, 0.0), 4)):
            n_e += 1
    if n_e < N_EMBED:
        return None
    # note items that the other method would also have returned (kept for the scorer, never shown)
    top_p = set(ranked[:N_PRINCIPAL * 5])
    top_e = set(emb_rank[:N_EMBED * 5])
    for c in chosen:
        if c["method"] == "principal" and c["id"] in top_e:
            c["also"].append("embedding_top10")
        if c["method"] == "embedding" and c["id"] in top_p:
            c["also"].append("principal_top10")
    # random
    rest = [i for i in prior if not any(c["id"] == i for c in chosen)]
    rng.shuffle(rest)
    n_r = 0
    for i in rest:
        if take(i, "random", None):
            n_r = 1
            break
    return chosen if n_r else None


def write_outputs(out: Path, r: dict, snap: L.Snapshot, seed: int, expected: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    L.write_text(out / "cases.json", L.dumps({"cases": r["cases"]}))
    L.write_text(out / "key.json", L.dumps({"cases": r["keys"], "pools": r["pools"]}))
    L.write_text(out / "split.json", L.dumps(r["split"]))
    m = L.base_manifest(Path(__file__), seed, snap, {
        "LOOKBACK_D": LOOKBACK_D, "MIN_HISTORY_D": MIN_HISTORY_D, "N_PRINCIPAL": N_PRINCIPAL, "N_EMBED": N_EMBED,
        "N_RANDOM": N_RANDOM, "SIZE_TIERS": SIZE_TIERS, "PER_TIER": PER_TIER, "MIN_TITLE_CHARS": MIN_TITLE_CHARS,
        "SHOW_R": SHOW_R, "TEXT_CHARS": L.TEXT_CHARS}, expected)
    m.update({"pools": r["pools"], "counts": r["counts"], "n_cases": len(r["cases"]),
              "snapshot_first_item": r["snapshot_first_item"],
              "split_sizes": {k: len(v) for k, v in r["split"].items()},
              "outputs": {f: L.sha256_text_file(out / f) for f in ("cases.json", "key.json", "split.json")}})
    L.write_text(out / "manifest.json", L.dumps(m))


def main():
    ap = argparse.ArgumentParser()
    L.common_args(ap)
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else SEED
    out = Path(a.out) if a.out else HERE
    with L.open_snapshot(a.snapshot, a.sha256) as conn:
        snap = L.Snapshot(conn, L.load_exclusion(a.lh_key))
        items, ent_inv = load_items(conn, snap)
        r = build(snap, items, ent_inv, seed)
        write_outputs(out, r, snap, seed, a.sha256)
    print(json.dumps({"pools": r["pools"], "counts": r["counts"]}, indent=1))


if __name__ == "__main__":
    main()
