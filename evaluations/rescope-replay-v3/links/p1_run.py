"""replay-v3 links set (binary P1 test): pool build + ONE frozen-P1 run over the whole pool. Never scores, never reads labels.

    python p1_run.py --pool-only      build pool.json and stop (committed before the run)
    OLLAMA_URL=http://127.0.0.1:11435/api/chat HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> p1_run.py

Snapshot: VM backup-final-20261222-115107.db copy, sha256 876092087631b8923c759d836868e936202eed1608f5292e9fc03af690f33a85.
Pool = loose candidate rule (>= 1 shared non-hub PERSON/ORG principal, A.t0 < B.t0, gap <= 30 d, frozen hubs) with B.t0 later than the
maximum Development first_reported_at of the gold snapshot (pairs with a new later side), minus every pair touching a Development
listed in exclusions.json (replay-v1 links + history, replay-v2 pool + cases, load check, acceptance ledger). Frozen P1 code is the
vendored copy in frozen-src/ (hash-checked against FROZEN-PROPOSER.md e3c01ed before the run). Append-only ledger p1-ledger.jsonl; a
second run refuses; any call error aborts the run (rename the ledger to p1-ledger-crashN.jsonl, log it, restart the whole run). No resume.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTO = HERE / "frozen-src" / "proto-linker"
sys.path.insert(0, str(PROTO))
import candidates as C  # noqa: E402  (frozen)
import proposers as P  # noqa: E402  (frozen)
import prompt as PR  # noqa: E402  (frozen)
from common import L  # noqa: E402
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
SNAPSHOT = Path(r"C:\Users\EugenioVardiero\osint-monitor\data\eval\rescope-replay-v3\snap.db")
SNAPSHOT_SHA256 = "876092087631b8923c759d836868e936202eed1608f5292e9fc03af690f33a85"
GOLD = Path(r"C:\Users\EugenioVardiero\osint-monitor\data\eval\upstream-gold-20261123\gold-snap.db")
GOLD_SHA256 = "7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c"
HUBS_SHA = "58c34bb5fe68883f51b2bfba7e9d0fc7b7ea96a97a141cc1377886e11ef05b7e"


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def append(rec):
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()


def verify_frozen(check_model=True):
    for f, h in FROZEN.items():
        got = sha(PROTO / f)
        if got != h:
            raise SystemExit(f"STOP: frozen file {f} hash mismatch {got}")
    if sha(V1 / "links" / "hubs.json") != HUBS_SHA:
        raise SystemExit("STOP: hubs.json hash mismatch")
    if not check_model:
        return None, None
    url = os.environ.get("OLLAMA_URL", "")
    tags = json.loads(urllib.request.urlopen(url.replace("/api/chat", "/api/tags"), timeout=30).read())
    dig = [m["digest"] for m in tags["models"] if m["name"] == PR.MODEL]
    if not dig or not dig[0].startswith(DIGEST_PREFIX):
        raise SystemExit(f"STOP: model digest mismatch {dig}")
    ver = json.loads(urllib.request.urlopen(url.replace("/api/chat", "/api/version"), timeout=30).read())["version"]
    return dig[0], ver


def excluded_devs() -> dict:
    """Development ids per source, read from the committed copies in exclusion-src/ (git-show extracts, sources in SPEC)."""
    X = HERE / "exclusion-src"
    ex = {"replay_v1_links": set(), "replay_v1_history": set(), "load_check": set(), "replay_v2_pool": set(), "replay_v2_cases": set(),
          "acceptance_ledger_cases": set()}
    v1k = {k["case_id"]: k for k in json.loads((X / "v1-links-key.json").read_text(encoding="utf-8"))["cases"]}
    for k in v1k.values():
        ex["replay_v1_links"] |= {k["dev_a"], k["dev_b"]}
    for k in json.loads((X / "v1-history-key.json").read_text(encoding="utf-8"))["cases"]:
        ex["replay_v1_history"].add(k["development_id"])
    for line in (X / "load-check-p1.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        ex["load_check"] |= {d["dev_a"], d["dev_b"]}
    for pr in json.loads((X / "v2-pool.json").read_text(encoding="utf-8"))["pairs"]:
        ex["replay_v2_pool"] |= {pr["dev_a"], pr["dev_b"]}
    for k in json.loads((X / "v2-key.json").read_text(encoding="utf-8"))["cases"]:
        ex["replay_v2_cases"] |= {k["dev_a"], k["dev_b"]}
    for line in (X / "acceptance-ledger.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        if d.get("event") == "case":
            k = v1k[d["case"]]   # acceptance case ids are replay-v1 links ids
            ex["acceptance_ledger_cases"] |= {k["dev_a"], k["dev_b"]}
    return ex


def gold_cutoff() -> str:
    """Max Development first_reported_at of the gold snapshot (sha256 verified, opened mode=ro, query_only)."""
    got = L.sha256_file(GOLD)
    if got != GOLD_SHA256:
        raise SystemExit(f"STOP: gold snapshot sha256 mismatch {got}")
    c = sqlite3.connect(f"file:{GOLD.as_posix()}?mode=ro", uri=True)
    c.execute("pragma query_only=1")
    try:
        return c.execute("select max(first_reported_at) from events").fetchone()[0]
    finally:
        c.close()


def build_pool(snap, hubs, cutoff=None):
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
                if a != b and snap.dev[a]["t0"] < tb and (tb - snap.dev[a]["t0"]) <= timedelta(days=MAX_GAP_D) and (cutoff is None or tb > cutoff):
                    pairs.add((a, b))
    return po, sorted(pairs)


def main():
    pool_only = "--pool-only" in sys.argv
    if LEDGER.exists() and not pool_only:
        raise SystemExit("REFUSED: p1-ledger.jsonl exists; the run is one-shot, no resume (rename a crashed ledger to p1-ledger-crashN.jsonl)")
    digest, ver = verify_frozen(check_model=not pool_only)
    hubs = C.load_hubs()
    ex = excluded_devs()
    exall = set().union(*ex.values())
    cutoff_s = gold_cutoff()
    cutoff = datetime.fromisoformat(cutoff_s)
    with L.open_snapshot(SNAPSHOT, SNAPSHOT_SHA256) as conn:
        snap = L.Snapshot(conn, load_vectors=True)
        hubs_new = sorted(set(snap.hubs) - set(hubs))
        hubs_gone = sorted(set(hubs) - set(snap.hubs))
        po, loose = build_pool(snap, hubs)
        po, fresh = build_pool(snap, hubs, cutoff)
        pool = [p for p in fresh if p[0] not in exall and p[1] not in exall]
        info = {"snapshot_sha256": SNAPSHOT_SHA256, "gold_snapshot_sha256": GOLD_SHA256, "gold_max_first_reported_at": cutoff_s,
                "n_developments": len(snap.dev), "pairs_loose_rule_all": len(loose), "pairs_before_exclusion": len(fresh),
                "pairs_excluded": len(fresh) - len(pool), "pool": len(pool),
                "excluded_developments": {k: len(v) for k, v in ex.items()}, "excluded_developments_union": len(exall),
                "hubs_sha256": HUBS_SHA, "live_df_hubs_not_in_frozen": [list(k) for k in hubs_new],
                "frozen_hubs_not_live_df": [list(k) for k in hubs_gone]}
        pool_rows = [{"dev_a": a, "dev_b": b, "shared": [k[0] for k in C.shared_principals(po[a], po[b])],
                      "gap_days": round((snap.dev[b]["t0"] - snap.dev[a]["t0"]).total_seconds() / 86400, 3)} for a, b in pool]
        text = json.dumps({"info": info, "pairs": pool_rows}, indent=1, ensure_ascii=False) + "\n"
        pp = HERE / "pool.json"
        if pp.exists() and pp.read_text(encoding="utf-8") != text:
            raise SystemExit("STOP: rebuilt pool differs from committed pool.json")
        pp.write_text(text, encoding="utf-8", newline="\n")
        print(info, flush=True)
        if pool_only:
            return
        append({"event": "start", "t": now(), **info, "model": PR.MODEL, "model_digest": digest,
                "ollama_version": ver, "prompt_version": PR.PROMPT_VERSION, "frozen_hashes": FROZEN,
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
