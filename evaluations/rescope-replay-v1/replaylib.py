"""Shared build helpers for the re-scope replay sets (links, lanes, history). FROZEN 2026-12-13, see README.md.

Read-only on the snapshot: the sha256 of the source file is verified first (stop on mismatch), the file is copied with the
sqlite backup API into a temporary directory and the copy is opened query_only. Nothing here labels, scores or runs any model.

Definitions fixed here (referenced by the three SPEC.md files):
  item time        published_at, else fetched_at. Development time t0 = earliest member item time, t_last = latest.
  entity key       normalised canonical name (casefold, no leading "the ", no single-letter middle initials, "u.s." -> "us");
                   a single-token PERSON name merges into the unique multi-token PERSON name that ends with it
                   ("Trump" -> "Donald Trump"). This repairs spelling splits only; it is not entity resolution.
  principal        event_entities.is_principal = 1.
  hub              PERSON/ORG entity key that is principal in >= HUB_DF Developments of the snapshot (document frequency).
  LH exclusion     every Developments used in the long-horizon sample (key.json of eval/long-horizon-identity).
"""

from __future__ import annotations

import hashlib
import html
import json
import random
import re
import shutil
import sqlite3
import sys
import tempfile
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import numpy as np

SNAPSHOT_SHA256 = "7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c"
HUB_DF = 30              # PERSON/ORG entity key principal in >= this many Developments is a hub (owner-approved default; links/SPEC.md)
TEXT_CHARS = 600
PRINCIPAL_TYPES = ("PERSON", "ORG")
LABEL_SET = ["SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE", "DIFFERENT", "CANNOT_TELL"]


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha256_text_file(p) -> str:
    """sha256 of a text file with CRLF folded to LF (matches .gitattributes LF checkout)."""
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_GDELT_BOILER = re.compile(r"^domain:.*?\|\s*language:.*?\|\s*source country:\s*[A-Za-z ]*$", re.I)


def clean_text(s: str | None, n: int = TEXT_CHARS) -> str:
    """Strip tags, unescape, collapse whitespace, truncate. A GDELT metadata stub ("Domain: x | Language: Y | Source
    country:") carries no lead and is shown as an empty lead."""
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return "" if _GDELT_BOILER.match(s) else s[:n]


def norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").casefold()).strip()


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n else v


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval, used by the (future) scorers; defined here so every set cites one formula."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, c - h), min(1.0, c + h))


@contextmanager
def open_snapshot(path, expected: str = SNAPSHOT_SHA256):
    """Verify sha256, backup-API copy to a temp dir, yield a query_only connection to the copy."""
    got = sha256_file(path)
    if got != expected:
        raise SystemExit(f"STOP: snapshot sha256 mismatch\n  expected {expected}\n  got      {got}")
    tmp = Path(tempfile.mkdtemp(prefix="replay-snap-"))
    try:
        src = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
        dst_path = tmp / "copy.db"
        dst = sqlite3.connect(dst_path)
        src.backup(dst)
        dst.close()
        src.close()
        conn = sqlite3.connect(dst_path)
        conn.execute("pragma query_only=1")
        try:
            yield conn
        finally:
            conn.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ entity keys


def _norm_name(name: str) -> str:
    s = (name or "").casefold().strip()
    s = re.sub(r"^the\s+", "", s)
    s = s.replace("u.s.", "us").replace("u.k.", "uk")
    toks = [t for t in re.split(r"\s+", s) if t and not re.fullmatch(r"[a-z]\.?", t)]
    return " ".join(toks)


def build_entity_keys(conn) -> dict[int, tuple[str, str]]:
    """entity id -> (key, type). Single-token PERSON names merge into the unique multi-token PERSON name ending with them."""
    rows = conn.execute("select id, canonical_name, entity_type from entities").fetchall()
    full = defaultdict(set)
    for _, name, typ in rows:
        k = _norm_name(name)
        if typ == "PERSON" and " " in k:
            full[k.split()[-1]].add(k)
    out = {}
    for eid, name, typ in rows:
        k = _norm_name(name)
        if typ == "PERSON" and " " not in k and len(full.get(k, ())) == 1:
            k = next(iter(full[k]))
        out[eid] = (k, typ)
    return out


# ------------------------------------------------------------------ snapshot data


class Snapshot:
    """Developments, members, principals. All label-free; built once per run."""

    def __init__(self, conn, exclude_dev_ids: set[int] | frozenset[int] = frozenset(), hub_df: int = HUB_DF,
                 load_vectors: bool = True):
        self.conn = conn
        self.keys = build_entity_keys(conn)
        self.dev: dict[int, dict] = {}
        for (eid, sit, cls, sc, region) in conn.execute(
                "select id, situation_id, confidence_class, source_count, region from events"):
            self.dev[eid] = {"id": eid, "situation_id": sit, "class": cls, "source_count": sc, "region": region}
        self.members: dict[int, list[dict]] = defaultdict(list)
        q = ("select ei.event_id, r.id, coalesce(r.published_at, r.fetched_at), s.name, r.title, r.content, r.embedding "
             "from event_items ei join raw_items r on r.id = ei.item_id left join sources s on s.id = r.source_id")
        for e, i, t, sname, title, content, emb in conn.execute(q):
            if t is None or e not in self.dev:
                continue
            self.members[e].append({"id": i, "t": datetime.fromisoformat(str(t)), "source": sname or "?",
                                    "title": title or "", "content": content,
                                    "vec": unit(np.frombuffer(emb, dtype=np.float32)) if (emb and load_vectors) else None})
        for v in self.members.values():
            v.sort(key=lambda m: (m["t"], m["id"]))
        for e in list(self.dev):
            m = self.members.get(e)
            if not m:
                del self.dev[e]
                continue
            self.dev[e]["t0"], self.dev[e]["t_last"], self.dev[e]["n"] = m[0]["t"], m[-1]["t"], len(m)
        # principals, per Development: set of (key, type); df over Developments
        self.principals: dict[int, set[tuple[str, str]]] = defaultdict(set)
        for e, eid in conn.execute("select event_id, entity_id from event_entities where is_principal = 1"):
            if e in self.dev and eid in self.keys:
                self.principals[e].add(self.keys[eid])
        df: dict[tuple[str, str], int] = defaultdict(int)
        for e, s in self.principals.items():
            for k in s:
                df[k] += 1
        self.df = df
        self.n_dev_total = len(self.dev)
        self.hubs = sorted(k for k, n in df.items() if k[1] in PRINCIPAL_TYPES and n >= hub_df)
        hubset = set(self.hubs)
        self.hub_df = hub_df
        # non-hub PERSON/ORG principals per Development; and all principals incl. any type (for S3 "no shared principal")
        self.po: dict[int, frozenset] = {e: frozenset(k for k in s if k[1] in PRINCIPAL_TYPES and k not in hubset)
                                         for e, s in self.principals.items()}
        self.all_principals: dict[int, frozenset] = {e: frozenset(s) for e, s in self.principals.items()}
        self.exclude = set(exclude_dev_ids)
        self.eligible = sorted(e for e in self.dev if e not in self.exclude)

    def idf(self, key) -> float:
        return float(np.log(self.n_dev_total / max(1, self.df.get(key, 1))))

    def centroid(self, dev_id: int):
        vs = [m["vec"] for m in self.members[dev_id] if m["vec"] is not None]
        return unit(np.mean(vs, axis=0)) if vs else None

    def fmt_time(self, t: datetime) -> str:
        return t.strftime("%Y-%m-%d %H:%M")

    def show_item(self, m: dict) -> dict:
        return {"source": m["source"], "published_at": self.fmt_time(m["t"]), "title": clean_text(m["title"], 300),
                "text": clean_text(m["content"])}

    def representative(self, dev_id: int, k: int = 3) -> list[dict]:
        """k reports nearest to the Development's embedding centroid (distinct normalised titles), in time order.
        Stratum-blind: the same rule for every case. Falls back to earliest members when no embeddings."""
        mem = self.members[dev_id]
        c = self.centroid(dev_id)
        order = sorted(mem, key=lambda m: (not clean_text(m["content"]),   # reports with a lead first
                                           -(float(m["vec"] @ c)) if (c is not None and m["vec"] is not None) else 9.0,
                                           m["t"], m["id"]))
        chosen, seen = [], set()
        for m in order:
            nt = norm_title(m["title"])
            if len(nt) < 12 or nt in seen:
                continue
            seen.add(nt)
            chosen.append(m)
            if len(chosen) == k:
                break
        chosen.sort(key=lambda m: (m["t"], m["id"]))
        return [dict(self.show_item(m), _id=m["id"]) for m in chosen]


# ------------------------------------------------------------------ split


def split_groups(cases: list[dict], group_of, stratum_of, seed: str, acceptance_fraction: float = 0.5) -> dict:
    """Deterministic development/acceptance split by group (connected cases stay together), balanced per stratum.

    Groups are processed largest first (ties by seeded shuffle); each goes to the side that is furthest below its target
    share of the group's strata. Returns {"development": [...], "acceptance": [...], "groups": {case: group}}.
    """
    rng = random.Random(f"{seed}-split")
    groups: dict[str, list[dict]] = defaultdict(list)
    for c in cases:
        groups[group_of(c)].append(c)
    names = sorted(groups)
    rng.shuffle(names)
    names.sort(key=lambda g: -len(groups[g]))
    strata = sorted({stratum_of(c) for c in cases})
    tot = {s: sum(1 for c in cases if stratum_of(c) == s) for s in strata}
    cnt = {"development": defaultdict(int), "acceptance": defaultdict(int)}
    share = {"development": 1 - acceptance_fraction, "acceptance": acceptance_fraction}
    out = {"development": [], "acceptance": []}
    for g in names:
        gs: dict[str, int] = defaultdict(int)
        for c in groups[g]:
            gs[stratum_of(c)] += 1

        def deficit(side):   # fill level of the side: overall, plus the mean over the group's strata (lower is better)
            overall = (sum(cnt[side].values()) + sum(gs.values())) / max(1.0, share[side] * len(cases))
            strat = sum((cnt[side][s] + gs[s]) / max(1.0, share[side] * tot[s]) for s in gs) / len(gs)
            return overall + strat
        d, a = deficit("development"), deficit("acceptance")
        side = "development" if (d < a or (d == a and rng.random() < 0.5)) else "acceptance"
        for c in groups[g]:
            cnt[side][stratum_of(c)] += 1
            out[side].append(c["case_id"])
    out["development"].sort()
    out["acceptance"].sort()
    return out


class UnionFind:
    def __init__(self):
        self.p: dict = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def dumps(obj) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=False) + "\n"


def write_text(path: Path, s: str) -> None:
    Path(path).write_text(s, encoding="utf-8", newline="\n")


def load_exclusion(path) -> set[int]:
    """Developments of the long-horizon sample (its key.json: cases[].development_id). Only ids are read."""
    k = json.loads(Path(path).read_text(encoding="utf-8"))
    return {int(c["development_id"]) for c in k["cases"]}


def common_args(ap) -> None:
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--sha256", default=SNAPSHOT_SHA256)
    ap.add_argument("--lh-key", required=True, help="long-horizon key.json; only Development ids are read")
    ap.add_argument("--out", default=None, help="output dir (default: next to the script)")
    ap.add_argument("--seed", type=int, default=None)


def base_manifest(script: Path, seed: int, snap: Snapshot, params: dict, expected: str) -> dict:
    lib = Path(__file__)
    return {"status": "FROZEN 2026-12-13", "snapshot": "gold-snap.db", "snapshot_sha256": expected, "seed": seed,
            "script": script.name, "script_sha256": sha256_text_file(script),
            "replaylib_sha256": sha256_text_file(lib), "parameters": params,
            "hub_df_threshold": snap.hub_df, "hub_count": len(snap.hubs),
            "n_developments_in_snapshot": snap.n_dev_total,
            "n_developments_excluded_long_horizon": len(snap.exclude & set(snap.dev)),
            "n_developments_eligible": len(snap.eligible)}


def die(msg: str):
    print(msg, file=sys.stderr)
    raise SystemExit(1)
