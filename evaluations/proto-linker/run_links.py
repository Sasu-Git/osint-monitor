"""Run P0 and P1 on links DEVELOPMENT candidate pairs (loose rule: >= 1 shared non-hub PERSON/ORG principal; strict is the
subset with >= 2). Writes outputs/links-p0.json and (with --p1) outputs/links-p1.jsonl + outputs/links-p1-meta.json.
Never reads acceptance cases (common.load_links_dev filters by split.json first)."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import candidates as C
import proposers as P
from common import HERE, SNAPSHOT, L, load_links_dev
from data import member_items
from sampler import Sampler

OUT = HERE / "outputs"
P1_BUDGET_S = 3600


def pair_context(conn, snap, hubs, key):
    a, b = key["dev_a"], key["dev_b"]
    po_a, po_b = C.nonhub_po(snap.principals.get(a, ()), hubs), C.nonhub_po(snap.principals.get(b, ()), hubs)
    shared = C.shared_principals(po_a, po_b)
    gap = (snap.dev[b]["t0"] - snap.dev[a]["t0"]).total_seconds() / 86400
    return shared, gap, member_items(conn, snap, a), member_items(conn, snap, b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p1", action="store_true")
    ap.add_argument("--resume", action="store_true", help="append only cases missing from links-p1.jsonl")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    dev = load_links_dev()
    hubs = C.load_hubs()
    with L.open_snapshot(SNAPSHOT) as conn:
        snap = L.Snapshot(conn, load_vectors=False)
        assert {k for k in snap.hubs} == set(hubs), "hub list differs from frozen hubs.json"
        ctx, p0 = {}, {}
        for cid, d in dev.items():
            shared, gap, ai, bi = pair_context(conn, snap, hubs, d["key"])
            ctx[cid] = (shared, gap, ai, bi)
            want = {"S1_STRICT": lambda n: n >= 2, "S2_NEAR": lambda n: n == 1, "S3_RANDOM": lambda n: n == 0}[d["key"]["stratum"]]
            assert want(len(shared)), f"{cid}: rule/stratum mismatch"
            p0[cid] = {"stratum": d["key"]["stratum"], "n_shared": len(shared), "gap_days": round(gap, 3), "strict": len(shared) >= 2, "loose": len(shared) >= 1,
                       **(P.p0_propose(ai, bi, shared, gap) if shared else {"label": "NOT_CANDIDATE", "passages": []})}
        (OUT / "links-p0.json").write_text(json.dumps(p0, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        print("P0 done", sum(1 for v in p0.values() if v["loose"]), "loose candidates")
        if not a.p1:
            return
        samp = Sampler()
        samp.start()
        t_start = time.perf_counter()
        rows = []
        done = set()
        if a.resume:
            done = {json.loads(x)["case"] for x in (OUT / "links-p1.jsonl").read_text(encoding="utf-8").splitlines()
                    if json.loads(x).get("label") != "NOT_RUN"}
        with open(OUT / "links-p1.jsonl", "a" if a.resume else "w", encoding="utf-8", newline="\n") as f:
            for cid in sorted(dev):
                if not p0[cid]["loose"] or cid in done:
                    continue
                if time.perf_counter() - t_start > P1_BUDGET_S:
                    f.write(json.dumps({"case": cid, "label": "NOT_RUN", "status": "time_budget"}) + "\n")
                    continue
                case = dev[cid]["case"]
                r = P.p1_propose(case["a"]["items"], case["b"]["items"], p0[cid]["passages"], p0[cid]["gap_days"])
                f.write(json.dumps({"case": cid, **r}, ensure_ascii=False) + "\n")
                f.flush()
                rows.append(r)
                print(cid, r["label"], r["status"], round(r["timing"]["wall_s"], 1), flush=True)
        meta = {"wall_total_s": round(time.perf_counter() - t_start, 1), "n_calls": len(rows), **samp.finish()}
        (OUT / "links-p1-meta-resume.json" if a.resume else "links-p1-meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        print(meta)


if __name__ == "__main__":
    main()
