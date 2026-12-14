"""History DEV: scores for the 5 shown candidates of each of the 15 development cases (O5). Computes retrieval signals
(principal overlap, embedding cosine) and P0 / P1 link proposals with the candidate as side A and the Development R as side B.
Writes outputs/history-signals.json (no labels involved). Never reads acceptance cases."""
from __future__ import annotations

import argparse
import json
import time

import numpy as np

import candidates as C
import proposers as P
from common import HERE, SNAPSHOT, L, load_history_dev
from data import member_items, raw_item
from sampler import Sampler

OUT = HERE / "outputs"
P1_BUDGET_S = 1200      # ~20 min of the qwen budget (links run used the rest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p1", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    dev = load_history_dev()
    hubs = C.load_hubs()
    res = {}
    with L.open_snapshot(SNAPSHOT) as conn:
        snap = L.Snapshot(conn, load_vectors=True)
        item_keys: dict[int, set] = {}
        for i, eid in conn.execute("select item_id, entity_id from item_entities"):
            k = snap.keys.get(eid)
            if k:
                item_keys.setdefault(i, set()).add(k)
        for cid, d in dev.items():
            key, case = d["key"], d["case"]
            R = key["development_id"]
            po_r = C.nonhub_po(snap.principals.get(R, ()), hubs)
            cen = snap.centroid(R)
            r_items = member_items(conn, snap, R)
            t0 = snap.dev[R]["t0"]
            cands = {}
            shown = {c["cand_id"]: c for c in case["candidates"]}
            for kc in key["candidates"]:
                it = raw_item(conn, kc["item_id"])
                emb = conn.execute("select embedding from raw_items where id=?", (kc["item_id"],)).fetchone()[0]
                cos = float(L.unit(np.frombuffer(emb, dtype=np.float32)) @ cen) if emb is not None and cen is not None else None
                shared = C.shared_principals(C.nonhub_po(item_keys.get(kc["item_id"], ()), hubs), po_r)
                gap = (t0 - it["t"]).total_seconds() / 86400
                p0 = P.p0_propose([it], r_items, shared, gap) if shared else P.p0_propose([it], r_items, [], gap)
                cands[kc["cand_id"]] = {"item_id": kc["item_id"], "n_shared_principals": len(shared), "t": it["t"].isoformat(),
                                        "emb_cos": cos, "gap_days": round(gap, 3), "p0": p0}
            res[cid] = {"R": R, "cands": cands}
        (OUT / "history-signals.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        print("signals done")
        if not a.p1:
            return
        samp = Sampler()
        samp.start()
        t_start = time.perf_counter()
        n = 0
        with open(OUT / "history-p1.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for cid in sorted(dev):
                case = dev[cid]["case"]
                shown = {c["cand_id"]: c for c in case["candidates"]}
                for cand_id, c in res[cid]["cands"].items():
                    if time.perf_counter() - t_start > P1_BUDGET_S:
                        f.write(json.dumps({"case": cid, "cand": cand_id, "label": "NOT_RUN", "status": "time_budget"}) + "\n")
                        continue
                    s = shown[cand_id]
                    r = P.p1_propose([s], case["development"], c["p0"]["passages"], c["gap_days"])
                    f.write(json.dumps({"case": cid, "cand": cand_id, **r}, ensure_ascii=False) + "\n")
                    f.flush()
                    n += 1
                    print(cid, cand_id, r["label"], r["status"], round(r["timing"]["wall_s"], 1), flush=True)
        meta = {"wall_total_s": round(time.perf_counter() - t_start, 1), "n_calls": n, **samp.finish()}
        (OUT / "history-p1-meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        print(meta)


if __name__ == "__main__":
    main()
