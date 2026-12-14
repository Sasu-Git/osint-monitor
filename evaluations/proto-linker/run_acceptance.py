"""ONE-TIME acceptance run of the loose candidate rule + P1 on the links ACCEPTANCE cases. Frozen code only (FROZEN-PROPOSER.md).
Reads cases.json, key.json (dev ids only) and split.json. Never reads labels.yaml or label-history.jsonl. Writes the append-only
ledger acceptance-ledger.jsonl. A fresh run refuses if the ledger has any entry; --resume (after a crash) skips completed cases."""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone

import candidates as C
import proposers as P
from common import HERE, SNAPSHOT, L, RR
from data import member_items
from run_links import pair_context

LEDGER = HERE / "acceptance-ledger.jsonl"
SET = RR / "links"


def now():
    return datetime.now(timezone.utc).isoformat()


def append(rec):
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    existing = [json.loads(x) for x in LEDGER.read_text(encoding="utf-8").splitlines()] if LEDGER.exists() else []
    if a.resume:
        if not existing or existing[0]["event"] != "start" or any(e["event"] == "end" for e in existing):
            raise SystemExit("resume refused: ledger missing a start entry or already complete")
        done = {e["case"] for e in existing if e["event"] == "case"}
        append({"event": "resume", "t": now(), "completed_cases": len(done)})
    else:
        if existing:
            raise SystemExit("REFUSED: acceptance-ledger.jsonl already has an entry; the acceptance run is one-time")
        done = set()
    acc = json.loads((SET / "split.json").read_text(encoding="utf-8"))["acceptance"]
    cases = {c["case_id"]: c for c in json.loads((SET / "cases.json").read_text(encoding="utf-8"))["cases"] if c["case_id"] in set(acc)}
    keys = {k["case_id"]: k for k in json.loads((SET / "key.json").read_text(encoding="utf-8"))["cases"] if k["case_id"] in set(acc)}
    hubs = C.load_hubs()
    if not a.resume:
        append({"event": "start", "t": now(), "n_acceptance": len(acc), "snapshot": str(SNAPSHOT),
                "hubs_sha256": hashlib.sha256((SET / "hubs.json").read_bytes().replace(b"\r\n", b"\n")).hexdigest()})
    with L.open_snapshot(SNAPSHOT) as conn:
        snap = L.Snapshot(conn, load_vectors=False)
        assert {k for k in snap.hubs} == set(hubs), "hub list differs from frozen hubs.json"
        for cid in sorted(acc):
            if cid in done:
                continue
            shared, gap, ai, bi = pair_context(conn, snap, hubs, keys[cid])
            rec = {"event": "case", "case": cid, "n_shared": len(shared), "gap_days": round(gap, 3), "candidate": len(shared) >= 1}
            if not rec["candidate"]:
                rec.update(label="NOT_CANDIDATE", status="not_candidate")
                append({**rec, "t": now()})
                continue
            passages = P.p0_propose(ai, bi, shared, gap)["passages"]
            try:
                r = P.p1_propose(cases[cid]["a"]["items"], cases[cid]["b"]["items"], passages, gap)
            except Exception as e:  # not a result; resume will redo this case
                append({"event": "error", "case": cid, "t": now(), "error": repr(e)})
                print(cid, "ERROR", repr(e), flush=True)
                continue
            append({**rec, **r, "t": now()})
            print(cid, r["label"], r["status"], round(r["timing"]["wall_s"], 1), flush=True)
    final = [json.loads(x) for x in LEDGER.read_text(encoding="utf-8").splitlines()]
    got = {e["case"] for e in final if e["event"] == "case"}
    if got == set(acc):
        append({"event": "end", "t": now(), "n_cases": len(got)})
        print("END", len(got))
    else:
        print("INCOMPLETE", len(got), "of", len(acc))


if __name__ == "__main__":
    main()
