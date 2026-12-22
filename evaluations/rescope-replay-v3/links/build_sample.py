"""replay-v3 links set: sample builder (binary P1 test). Run AFTER p1_run.py finished. No labels, no scoring.

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> build_sample.py

Reads pool.json and p1-ledger.jsonl (must have start+end and one pair entry per pool pair, pool sha matching).
Size check: |S1| (P1-linked proposals) >= 40, else writes size-check.json only and stops (nothing is frozen).
S1 = all P1 link proposals (FOLLOW_UP, SAME_EPISODE, RECURRING). S2 = seeded sample of P1 DIFFERENT candidates, |S2| = |S1|.
S3 = 15 seeded non-candidate pairs (gap <= 30 d, no shared non-hub PERSON/ORG principal, no touched Development excluded).
Seed 20261222. P1 output goes to key.json only; cases.json is stratum-blind; ids shuffled.
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path

import p1_run as R
from p1_run import C, L, SNAPSHOT, SNAPSHOT_SHA256, sha

HERE = Path(__file__).resolve().parent
SEED = 20261222
MIN_LINKED = 40
N_S3 = 15
MAX_PER_DEV = 4
LINKS = ["SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE"]


def main():
    pool = json.loads((HERE / "pool.json").read_text(encoding="utf-8"))
    led = [json.loads(x) for x in (R.LEDGER).read_text(encoding="utf-8").splitlines()]
    assert led[0]["event"] == "start" and led[-1]["event"] == "end", "ledger incomplete"
    assert led[0]["pool_sha256"] == sha(HERE / "pool.json"), "pool sha mismatch"
    pairs = [e for e in led if e["event"] == "pair"]
    assert len(pairs) == len(pool["pairs"]) and [(e["dev_a"], e["dev_b"]) for e in pairs] == [(p["dev_a"], p["dev_b"]) for p in pool["pairs"]]
    by_label = Counter(e["label"] for e in pairs)
    by_status = Counter((e["label"], e["status"]) for e in pairs)
    s1 = [e for e in pairs if e["label"] in LINKS]
    chk = {"pool": len(pairs), "p1_by_label": dict(by_label), "p1_by_label_status": {f"{a}/{b}": n for (a, b), n in sorted(by_status.items())},
           "s1_total": len(s1), "s1_follow_up": by_label["FOLLOW_UP_SAME_STORYLINE"], "min_linked": MIN_LINKED,
           "size_check_passed": len(s1) >= MIN_LINKED}
    (HERE / "size-check.json").write_text(json.dumps(chk, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(chk, indent=1))
    if not chk["size_check_passed"]:
        sys.exit("SIZE CHECK FAILED: nothing frozen")

    rng2 = random.Random(f"{SEED}-v3-s2")
    diff = [e for e in pairs if e["label"] == "DIFFERENT"]
    s2 = rng2.sample(diff, min(len(s1), len(diff)))
    hubs = C.load_hubs()
    ex = R.excluded_devs()
    exall = set().union(*ex.values())
    with L.open_snapshot(SNAPSHOT, SNAPSHOT_SHA256) as conn:
        snap = L.Snapshot(conn, load_vectors=True)
        po, allpairs = R.build_pool(snap, hubs)   # no freshness cutoff: S3 non-candidate = not a loose-rule pair (v2 rule)
        cand = set(allpairs)
        ids = sorted((e for e in snap.dev if e not in exall), key=lambda e: (snap.dev[e]["t0"], e))
        per_dev = defaultdict(int)
        picked = []
        for st, lst in (("S1", s1), ("S2", s2)):
            for e in lst:
                per_dev[e["dev_a"]] += 1
                per_dev[e["dev_b"]] += 1
                picked.append({"dev_a": e["dev_a"], "dev_b": e["dev_b"], "stratum": st, "p1_label": e["label"], "p1_status": e["status"],
                               "p1_quote": e["quote"]})
        rng3 = random.Random(f"{SEED}-v3-s3")
        s3, seen = [], set()
        tries = 0
        while len(s3) < N_S3 and tries < 1_000_000:
            tries += 1
            x, y = rng3.sample(ids, 2)
            a, b = (x, y) if (snap.dev[x]["t0"], x) <= (snap.dev[y]["t0"], y) else (y, x)
            gap = (snap.dev[b]["t0"] - snap.dev[a]["t0"]).total_seconds() / 86400
            if not (0 < gap <= R.MAX_GAP_D) or (a, b) in cand or (a, b) in seen:
                continue
            if per_dev[a] >= MAX_PER_DEV or per_dev[b] >= MAX_PER_DEV:
                continue
            seen.add((a, b))
            per_dev[a] += 1
            per_dev[b] += 1
            s3.append({"dev_a": a, "dev_b": b, "stratum": "S3", "p1_label": "NOT_CANDIDATE", "p1_status": "", "p1_quote": ""})
        assert len(s3) == N_S3
        picked += s3
        random.Random(f"{SEED}-v3-order").shuffle(picked)
        cases, keys = [], []
        for n, c in enumerate(picked, 1):
            cid = f"LW{n:03d}"
            a, b = c["dev_a"], c["dev_b"]
            sh = [k[0] for k in C.shared_principals(po[a], po[b])]
            ra, rb = snap.representative(a, 3), snap.representative(b, 3)
            cases.append({"case_id": cid, "a": {"items": [{k: v for k, v in it.items() if k != "_id"} for it in ra]},
                          "b": {"items": [{k: v for k, v in it.items() if k != "_id"} for it in rb]}})
            keys.append({"case_id": cid, **c, "gap_days": round((snap.dev[b]["t0"] - snap.dev[a]["t0"]).total_seconds() / 86400, 3),
                         "shared_principals": sh, "a_items": [it["_id"] for it in ra], "b_items": [it["_id"] for it in rb]})
    strata = Counter(k["stratum"] for k in keys)
    L.write_text(HERE / "cases.json", L.dumps({"cases": cases}))
    L.write_text(HERE / "key.json", L.dumps({"cases": keys, "strata": dict(strata), "p1_by_label": dict(by_label),
                                             "pool_info": pool["info"]}))
    L.write_text(HERE / "split.json", L.dumps({"development": [], "acceptance": [c["case_id"] for c in cases]}))
    man = {"status": "FROZEN (see SPEC-FREEZE.md)", "snapshot_sha256": SNAPSHOT_SHA256, "seed": SEED, "pool_info": pool["info"],
           "p1_by_label": dict(by_label), "strata": dict(strata), "s1_by_p1_label": dict(Counter(k["p1_label"] for k in keys if k["stratum"] == "S1")),
           "n_cases": len(cases), "n_s2_pool_different": len(diff), "parameters": {"MIN_LINKED": MIN_LINKED, "N_S3": N_S3, "MAX_PER_DEV": MAX_PER_DEV, "SIDE_ITEMS": 3},
           "script_sha256": {f: sha(HERE / f) for f in ("p1_run.py", "build_sample.py", "label_server.py", "labelkit.py")},
           "outputs": {f: sha(HERE / f) for f in ("pool.json", "p1-ledger.jsonl", "size-check.json", "cases.json", "key.json", "split.json")}}
    L.write_text(HERE / "manifest.json", L.dumps(man))
    print(json.dumps({"strata": dict(strata), "n_cases": len(cases)}))


if __name__ == "__main__":
    main()
