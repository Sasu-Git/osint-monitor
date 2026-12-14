"""replay-v2 links set: pool build + ONE frozen-P1 run over the whole pool (brief 2026-12-14). Never scores, never reads labels.

    OLLAMA_URL=http://127.0.0.1:11435/api/chat HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> p1_run.py

Pool = loose candidate rule (>= 1 shared non-hub PERSON/ORG principal, A.t0 < B.t0, gap <= 30 d, frozen hubs) over all Developments
of the replay-v1 snapshot, minus every pair touching a Development that appears in: replay-v1 links set (all 133 cases), replay-v1
history set (ids only), proto-linker load-check output. Frozen P1 code is imported from the proto-linker worktree unchanged; hashes
and the model digest are verified before the run. Append-only ledger p1-ledger.jsonl; a second run refuses; any call error aborts
the run (record it, rename the ledger to p1-ledger-crashN.jsonl, restart the whole run). No resume.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTO = Path(r"C:\Users\EugenioVardiero\osint-monitor-protolink\evaluations\proto-linker")
sys.path.insert(0, str(PROTO))
import candidates as C  # noqa: E402  (frozen)
import proposers as P  # noqa: E402  (frozen)
import prompt as PR  # noqa: E402  (frozen)
from common import SNAPSHOT, L  # noqa: E402
from data import member_items  # noqa: E402

LEDGER = HERE / "p1-ledger.jsonl"
MAX_GAP_D = 30
FROZEN = {  # FROZEN-PROPOSER.md (e3c01ed), sha256 of LF-folded content
    "prompt.py": "17559e1017fc3e882bdd1007e940adfdedf6b238c724013539641e4afd129eea",
    "proposers.py": "847652df00a25523701fa661c28d1aa82c319bf6820f844c65920a82f2cb5bfe",
    "candidates.py": "4ba2d53f52155007fa989afe0d29971fd41849481670b9d6016c24f9bb9b5870",
    "evidence.py": "bb30388a32adbfd57718d4ff331d76868c3241548e84be8096dd18b08fae45e2",
    "common.py": "7c170dc203edaa67e4285189aa5de9a5bc9f831fb222ed30eaf50bf2b707ce53",
    "data.py": "97fcd66fdec228041e058463fc230a25af935edec9b0beb54756d7c3e0b616e6",
}
DIGEST_PREFIX = "359d7dd4bcda"
V1 = PROTO.parent / "rescope-replay-v1"
HUBS_SHA = "58c34bb5fe68883f51b2bfba7e9d0fc7b7ea96a97a141cc1377886e11ef05b7e"


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def append(rec):
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()


def verify_frozen():
    for f, h in FROZEN.items():
        got = sha(PROTO / f)
        if got != h:
            raise SystemExit(f"STOP: frozen file {f} hash mismatch {got}")
    if sha(V1 / "links" / "hubs.json") != HUBS_SHA:
        raise SystemExit("STOP: hubs.json hash mismatch")
    url = os.environ.get("OLLAMA_URL", "")
    tags = json.loads(urllib.request.urlopen(url.replace("/api/chat", "/api/tags"), timeout=30).read())
    dig = [m["digest"] for m in tags["models"] if m["name"] == PR.MODEL]
    if not dig or not dig[0].startswith(DIGEST_PREFIX):
        raise SystemExit(f"STOP: model digest mismatch {dig}")
    ver = json.loads(urllib.request.urlopen(url.replace("/api/chat", "/api/version"), timeout=30).read())["version"]
    return dig[0], ver


def excluded_devs() -> dict:
    ex = {"replay_v1_links": set(), "replay_v1_history": set(), "load_check": set()}
    for k in json.loads((V1 / "links" / "key.json").read_text(encoding="utf-8"))["cases"]:
        ex["replay_v1_links"] |= {k["dev_a"], k["dev_b"]}
    for k in json.loads((V1 / "history" / "key.json").read_text(encoding="utf-8"))["cases"]:
        ex["replay_v1_history"].add(k["development_id"])
    for line in (PROTO / "outputs" / "load-check-p1.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        ex["load_check"] |= {d["dev_a"], d["dev_b"]}
    return ex


def build_pool(snap, hubs):
    po = {e: C.nonhub_po(snap.principals.get(e, ()), hubs) for e in snap.dev}
    inv = defaultdict(list)
    for e, s in po.items():
        for k in s:
            inv[k].append(e)
    pairs = set()
    for b in snap.dev:
        tb = snap.dev[b]["t0"]
        for k in po[b]:
            for a in inv[k]:
                if a != b and snap.dev[a]["t0"] < tb and (tb - snap.dev[a]["t0"]) <= timedelta(days=MAX_GAP_D):
                    pairs.add((a, b))
    return po, sorted(pairs)


def main():
    if LEDGER.exists():
        raise SystemExit("REFUSED: p1-ledger.jsonl exists; the run is one-shot, no resume (rename a crashed ledger to p1-ledger-crashN.jsonl)")
    digest, ver = verify_frozen()
    hubs = C.load_hubs()
    ex = excluded_devs()
    exall = set().union(*ex.values())
    with L.open_snapshot(SNAPSHOT) as conn:
        snap = L.Snapshot(conn, load_vectors=True)
        assert set(snap.hubs) == set(hubs), "hub list differs from frozen hubs.json"
        po, allpairs = build_pool(snap, hubs)
        pool = [p for p in allpairs if p[0] not in exall and p[1] not in exall]
        excl_pairs = len(allpairs) - len(pool)
        info = {"n_developments": len(snap.dev), "pairs_before_exclusion": len(allpairs), "pairs_excluded": excl_pairs,
                "pool": len(pool), "excluded_developments": {k: len(v) for k, v in ex.items()}, "excluded_developments_union": len(exall)}
        pool_rows = [{"dev_a": a, "dev_b": b, "shared": [k[0] for k in C.shared_principals(po[a], po[b])],
                      "gap_days": round((snap.dev[b]["t0"] - snap.dev[a]["t0"]).total_seconds() / 86400, 3)} for a, b in pool]
        (HERE / "pool.json").write_text(json.dumps({"info": info, "pairs": pool_rows}, indent=1, ensure_ascii=False) + "\n",
                                        encoding="utf-8", newline="\n")
        print(info, flush=True)
        append({"event": "start", "t": now(), **info, "snapshot_sha256": L.SNAPSHOT_SHA256, "model": PR.MODEL, "model_digest": digest,
                "ollama_version": ver, "prompt_version": PR.PROMPT_VERSION, "frozen_hashes": FROZEN, "hubs_sha256": HUBS_SHA,
                "pool_sha256": sha(HERE / "pool.json")})
        t_start = time.perf_counter()
        for i, (a, b) in enumerate(pool, 1):
            shared = C.shared_principals(po[a], po[b])
            gap = (snap.dev[b]["t0"] - snap.dev[a]["t0"]).total_seconds() / 86400
            ai, bi = member_items(conn, snap, a), member_items(conn, snap, b)
            passages = P.p0_propose(ai, bi, shared, gap)["passages"]
            ash = [{k: v for k, v in it.items() if k != "_id"} for it in snap.representative(a, 3)]
            bsh = [{k: v for k, v in it.items() if k != "_id"} for it in snap.representative(b, 3)]
            try:
                r = P.p1_propose(ash, bsh, passages, gap)
            except Exception as e:
                append({"event": "error", "i": i, "dev_a": a, "dev_b": b, "t": now(), "error": repr(e)})
                print("ERROR", i, repr(e), flush=True)
                raise SystemExit("run aborted; record crash, rename ledger, restart whole run")
            append({"event": "pair", "i": i, "dev_a": a, "dev_b": b, "label": r["label"], "status": r["status"], "quote": r["quote"],
                    "raw": r["raw"], "wall_s": round(r["timing"]["wall_s"], 2), "t": now()})
            print(i, len(pool), r["label"], r["status"], round(r["timing"]["wall_s"], 1), flush=True)
        append({"event": "end", "t": now(), "n_pairs": len(pool), "wall_total_s": round(time.perf_counter() - t_start, 1)})
        print("END", len(pool))


if __name__ == "__main__":
    main()
