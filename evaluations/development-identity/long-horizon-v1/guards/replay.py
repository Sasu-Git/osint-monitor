"""Replay harness for Development-identity guards (long-horizon v1). Evaluation only: no labels, no thresholds, no scoring.

A guard is any object with ``decide(items, conn) -> segmentation``:

  items  the members of ONE stored Development, in time order (published_at, else fetched_at; ties by item id), as ``Item``.
  conn   read-only sqlite3 connection to the verified snapshot copy (raw_items, entities, item_entities, ...).
  return a list of segments (each a list of item ids), or an object with ``.groups`` or ``.segments`` (and optionally
         ``.detached``), e.g. ``development_segmentation.Segmentation``. Items in no segment are detached: they are
         left unclustered (reported, not scored); for a case decision they count as separated (SPEC s6: "items missing
         in the replay count as separated").

Replay decision per case (SPEC s6): "kept together" iff the majority of the case's B items sit in the same replayed
Development as the majority of its A items. A replayed Development is (stored event id, segment index); events that are not
sampled keep their stored identity. Majority = strictly more than half of the side's items, ties broken by the smallest
Development key; this is the same formula the stored baseline used (results/score_long_horizon.py).

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> replay.py --snapshot <gold-snap.db> [--guard null | path.py] --out replay.json

The null guard (never cuts) must reproduce the stored baseline decisions exactly: ``self_test`` is the harness self-test, not a label
score. Snapshot sha256 is verified first (stop on mismatch); a backup-API copy in a temporary directory is opened read-only.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

GUARDS = Path(__file__).resolve().parent
LH = GUARDS.parent
SNAP_SHA = "7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c"
DEFAULT_SNAP = r"C:\Users\EugenioVardiero\osint-monitor\data\eval\upstream-gold-20261123\gold-snap.db"
BASELINE_KEPT, BASELINE_SEPARATED = 156, ["LH117"]
KEPT, SEPARATED = "kept together", "separated"


def sha_raw(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha_lf(p) -> str:
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


# ------------------------------------------------------------------ frozen inputs (labels are never read here)

def verify_frozen_inputs() -> dict:
    """sha256 (LF) of the frozen files listed in SPEC-FREEZE.md that replay reads or relies on. Raises on mismatch."""
    text = (LH / "SPEC-FREEZE.md").read_text(encoding="utf-8")
    got = {}
    for m in re.finditer(r"\| `([\w.\-]+)` \| `([0-9a-f]{64})`", text):
        f, h = m.groups()
        got[f] = (h, sha_lf(LH / f))
    bad = {f: v for f, v in got.items() if v[0] != v[1]}
    if bad or not got:
        raise SystemExit(f"FROZEN FILE HASH MISMATCH: {bad or 'no hashes parsed'}")
    return {f: v[1] for f, v in got.items()}


def load_key() -> dict[str, dict]:
    return {c["case_id"]: c for c in json.loads((LH / "key.json").read_text(encoding="utf-8"))["cases"]}


def load_split() -> dict[str, str]:
    return json.loads((LH / "split.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ snapshot

class Snapshot:
    """sha-verified, backup-API copy of the snapshot in a temporary directory, opened read-only."""

    def __init__(self, path=DEFAULT_SNAP, expected_sha=SNAP_SHA):
        got = sha_raw(path)
        if got != expected_sha:
            raise SystemExit(f"SNAPSHOT SHA MISMATCH: {got} != {expected_sha}")
        self.sha256 = got
        self.tmp = Path(tempfile.mkdtemp(prefix="lhid-replay-"))
        self.db_path = self.tmp / "copy.db"
        src = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
        dst = sqlite3.connect(self.db_path)
        src.backup(dst)
        dst.close()
        src.close()
        self.conn = sqlite3.connect(f"file:{self.db_path.as_posix()}?mode=ro", uri=True)

    def close(self):
        try:
            self.conn.close()
        finally:
            shutil.rmtree(self.tmp, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


@dataclass
class Item:
    id: int
    t: datetime
    source_id: int | None
    source: str
    title: str
    content: str | None
    url: str | None
    vec: np.ndarray | None = field(repr=False, default=None)


def load_members(conn, event_ids) -> dict[int, list[Item]]:
    """event id -> members in time order. Items without a publication or fetch time are skipped (as in build_sample)."""
    out: dict[int, list[Item]] = {}
    q = ("select r.id, coalesce(r.published_at, r.fetched_at), r.source_id, s.name, r.title, r.content, r.url, r.embedding "
         "from event_items ei join raw_items r on r.id = ei.item_id left join sources s on s.id = r.source_id "
         "where ei.event_id = ?")
    for e in sorted(set(event_ids)):
        items = []
        for i, t, sid, sname, title, content, url, emb in conn.execute(q, (e,)):
            if t is None:
                continue
            v = np.frombuffer(emb, dtype=np.float32) if emb else None
            items.append(Item(i, datetime.fromisoformat(str(t)), sid, sname or str(sid), title or "", content, url, v))
        items.sort(key=lambda x: (x.t, x.id))
        out[e] = items
    return out


def item_to_events(conn) -> dict[int, set[int]]:
    m: dict[int, set[int]] = defaultdict(set)
    for e, i in conn.execute("select event_id, item_id from event_items"):
        m[i].add(e)
    return m


# ------------------------------------------------------------------ decisions

def _majority(items, item2dev):
    c = Counter(d for i in items for d in item2dev.get(i, ()))
    if not c:
        return None
    top = max(c.values())
    return sorted(d for d, n in c.items() if n == top)[0] if top * 2 > len(items) else None


def decide_cases(key, item2dev) -> dict[str, bool]:
    out = {}
    for cid, k in key.items():
        ma, mb = _majority(k["a_items"], item2dev), _majority(k["b_items"], item2dev)
        out[cid] = ma is not None and ma == mb
    return out


def stored_decisions(conn, key) -> dict[str, bool]:
    """The stored (production) baseline, recomputed from event_items exactly as results/score_long_horizon.py does."""
    return decide_cases(key, item_to_events(conn))


def normalise_segmentation(seg) -> tuple[list[list[int]], list[int]]:
    if isinstance(seg, (list, tuple)):
        groups, detached = seg, []
    else:
        groups = getattr(seg, "groups", None)
        if groups is None:
            groups = seg.segments
        detached = list(getattr(seg, "detached", []) or [])
    return [list(g) for g in groups], detached


def replay(guard, key, conn, case_ids=None) -> dict:
    """Replay every Development sampled for ``case_ids`` (default: all) chronologically and return decisions."""
    case_ids = sorted(case_ids if case_ids is not None else key)
    sub = {c: key[c] for c in case_ids}
    devs = sorted({k["development_id"] for k in sub.values()})
    members = load_members(conn, devs)
    stored = item_to_events(conn)
    item2dev: dict[int, set] = {i: {(e, 0) for e in evs} for i, evs in stored.items()}   # unsampled events keep identity
    rep_log = {}
    for d in devs:
        items = members[d]
        ids = [x.id for x in items]
        groups, detached = normalise_segmentation(guard.decide(items, conn))
        seen = [i for g in groups for i in g]
        if len(seen) != len(set(seen)) or not set(seen) <= set(ids) or not set(detached) <= set(ids):
            raise ValueError(f"guard returned invalid segmentation for Development {d}")
        left = set(ids) - set(seen)                     # not placed in any segment: detached (unclustered)
        for i in ids:
            item2dev[i].discard((d, 0))
        for k, g in enumerate(groups):
            for i in g:
                item2dev[i].add((d, k))
        rep_log[d] = {"items": len(ids), "segments": len(groups), "segment_sizes": sorted((len(g) for g in groups), reverse=True),
                      "detached": len(left)}
    kept = decide_cases(sub, item2dev)
    return {"kept": kept, "decisions": {c: KEPT if v else SEPARATED for c, v in kept.items()},
            "developments": rep_log,
            "detached_items_total": sum(v["detached"] for v in rep_log.values()),
            "detached_note": "reported, not scored (SPEC s6); counted as separated when they are the majority side of a case"}


def self_test(conn, key=None) -> dict:
    """Null guard (never cuts) replayed on all 157 cases must equal the stored baseline decisions exactly,
    and be 156 kept / LH117 separated. A harness check, not a label score."""
    from null_guard import NullGuard
    key = key or load_key()
    stored = stored_decisions(conn, key)
    rep = replay(NullGuard(), key, conn)
    diff = sorted(c for c in key if stored[c] != rep["kept"][c])
    sep = sorted(c for c, v in stored.items() if not v)
    res = {"cases": len(key), "stored_kept": sum(stored.values()), "null_replay_kept": sum(rep["kept"].values()),
           "stored_separated": sep, "null_replay_separated": sorted(c for c, v in rep["kept"].items() if not v),
           "differences": diff,
           "pass": not diff and sum(stored.values()) == BASELINE_KEPT and sep == BASELINE_SEPARATED and len(key) == 157}
    return res


def load_guard(spec: str, params: dict | None = None):
    if spec == "null":
        from null_guard import NullGuard
        return NullGuard()
    p = Path(spec)
    s = importlib.util.spec_from_file_location(f"guard_{p.stem}", p)
    m = importlib.util.module_from_spec(s)
    sys.path.insert(0, str(GUARDS))
    s.loader.exec_module(m)
    if params is not None:
        return m.Guard(**params)
    if hasattr(m, "GUARD"):
        return m.GUARD
    return m.Guard()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=DEFAULT_SNAP)
    ap.add_argument("--guard", default="null")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    hashes = verify_frozen_inputs()
    with Snapshot(a.snapshot) as snap:
        if a.self_test or a.guard == "null":
            st = self_test(snap.conn)
            print(json.dumps(st, indent=1))
            if not st["pass"]:
                sys.exit("SELF-TEST FAILED")
        if a.self_test:
            return
        guard = load_guard(a.guard)
        rep = replay(guard, load_key(), snap.conn)
        rep.update({"guard": getattr(guard, "name", type(guard).__name__), "snapshot_sha256": snap.sha256, "frozen_input_sha256": hashes})
        if a.out:
            Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
        print("kept", sum(rep["kept"].values()), "of", len(rep["kept"]), "detached", rep["detached_items_total"])


if __name__ == "__main__":
    main()
