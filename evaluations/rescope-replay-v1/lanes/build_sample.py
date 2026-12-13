"""Sample builder for the surfacing-lane set (O8). frozen 2026-12-13, see SPEC.md.

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> build_sample.py \
        --snapshot <gold-snap.db> --lh-key <long-horizon key.json> [--sha256 <expected>] [--out DIR] [--seed N]

Case = one stored Development. About 50 drawn, stratified by stored corroboration class (confirmed / probable / possible),
Development size tier and stored region (cells; round-robin over cells in seeded order). The class, size tier and region are
sampling aids only: they are written to key.json and never shown. The labelling page shows reports, dates and the
independent-origin count (the stored `source_count`); no rank, type, summary, class or other system output.
Writes cases.json, key.json, split.json, manifest.json next to this script.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import replaylib as L  # noqa: E402

SEED = 20261215
QUOTA = {"confirmed": 20, "probable": 20, "possible": 10}    # stored confidence_class; `disputed` (6) is out of frame
SIZE_TIERS = [("S_2_3", 1, 3), ("M_4_10", 4, 10), ("L_11_plus", 11, 10 ** 9)]
SHOW_FIRST, SHOW_LAST = 5, 3         # reports shown: earliest 5 and latest 3 when the Development has more than 8
REGION_NONE = "unassigned"


def size_tier(n: int) -> str:
    return next(name for name, lo, hi in SIZE_TIERS if lo <= n <= hi)


def shown_reports(snap: L.Snapshot, dev_id: int) -> list[dict]:
    mem = snap.members[dev_id]
    pick = mem if len(mem) <= SHOW_FIRST + SHOW_LAST else mem[:SHOW_FIRST] + mem[-SHOW_LAST:]
    return [snap.show_item(m) for m in pick]


def build(snap: L.Snapshot, seed: int) -> dict:
    rng = random.Random(f"{seed}-lanes")
    pool = defaultdict(list)           # class -> cell -> devs
    for e in snap.eligible:
        d = snap.dev[e]
        if d["class"] not in QUOTA:
            continue
        cell = (size_tier(d["n"]), d["region"] or REGION_NONE)
        pool.setdefault(d["class"], defaultdict(list))[cell].append(e)
    picked = []
    pool_sizes = {}
    for cls, want in QUOTA.items():
        cells = pool.get(cls, {})
        pool_sizes[cls] = sum(len(v) for v in cells.values())
        for v in cells.values():
            v.sort()
            rng.shuffle(v)
        order = sorted(cells)
        rng.shuffle(order)
        got = 0
        while got < want and any(cells[c] for c in order):
            for c in order:
                if got >= want:
                    break
                if cells[c]:
                    picked.append((cls, c, cells[c].pop()))
                    got += 1
    rng.shuffle(picked)
    cases, keys = [], []
    for i, (cls, cell, e) in enumerate(picked, 1):
        cid = f"LN{i:03d}"
        d = snap.dev[e]
        cases.append({"case_id": cid, "n_reports": d["n"], "independent_origins": d["source_count"],
                      "first_report": snap.fmt_time(d["t0"]), "last_report": snap.fmt_time(d["t_last"]),
                      "reports": shown_reports(snap, e)})
        keys.append({"case_id": cid, "development_id": e, "class": cls, "size_tier": cell[0], "region": cell[1],
                     "n_reports": d["n"], "source_count": d["source_count"], "situation_id": d["situation_id"],
                     "shown_items": [m["id"] for m in (snap.members[e] if d["n"] <= SHOW_FIRST + SHOW_LAST else
                                                       snap.members[e][:SHOW_FIRST] + snap.members[e][-SHOW_LAST:])]})
    uf = L.UnionFind()
    for k in keys:
        uf.union(f"D{k['development_id']}", f"D{k['development_id']}")
        if k["situation_id"] is not None:
            uf.union(f"D{k['development_id']}", f"S{k['situation_id']}")
    by_id = {k["case_id"]: k for k in keys}
    split = L.split_groups([{"case_id": k["case_id"]} for k in keys],
                           lambda c: uf.find(f"D{by_id[c['case_id']]['development_id']}"),
                           lambda c: by_id[c["case_id"]]["class"], f"{seed}-lanes")
    side_of = {c: s for s, v in split.items() for c in v}
    counts = defaultdict(int)
    for k in keys:
        k["split"] = side_of[k["case_id"]]
        counts[f"{k['class']}:{k['split']}"] += 1
        counts[f"size {k['size_tier']}:{k['split']}"] += 1
        counts[f"region {k['region']}:{k['split']}"] += 1
    return {"cases": cases, "keys": keys, "split": split, "pools": pool_sizes, "counts": dict(sorted(counts.items()))}


def write_outputs(out: Path, r: dict, snap: L.Snapshot, seed: int, expected: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    L.write_text(out / "cases.json", L.dumps({"cases": r["cases"]}))
    L.write_text(out / "key.json", L.dumps({"cases": r["keys"], "pools": r["pools"]}))
    L.write_text(out / "split.json", L.dumps(r["split"]))
    m = L.base_manifest(Path(__file__), seed, snap, {"QUOTA": QUOTA, "SIZE_TIERS": SIZE_TIERS, "SHOW_FIRST": SHOW_FIRST,
                                                     "SHOW_LAST": SHOW_LAST, "TEXT_CHARS": L.TEXT_CHARS}, expected)
    m.update({"pools": r["pools"], "counts": r["counts"], "n_cases": len(r["cases"]),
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
        r = build(snap, seed)
        write_outputs(out, r, snap, seed, a.sha256)
    print(json.dumps({"pools": r["pools"], "counts": r["counts"]}, indent=1))


if __name__ == "__main__":
    main()
