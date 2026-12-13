"""Shared loaders for the surfacing-lane prototype. DEVELOPMENT HALF ONLY.

Acceptance cases are never loaded: labels are read from label-history.jsonl line by line and a line is parsed only when its
case id is in split.json "development"; key.json / cases.json entries are filtered to development ids right after loading
(inputs only, no labels). The snapshot is hash-verified and opened as a backup-API copy (replaylib.open_snapshot).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANES = HERE.parent / "rescope-replay-v1" / "lanes"
sys.path.insert(0, str(HERE.parent / "rescope-replay-v1"))

SNAPSHOT = Path(r"C:\Users\EugenioVardiero\osint-monitor\data\eval\upstream-gold-20261123\gold-snap.db")
LANE_SET = ["MAIN_UPDATE", "NOTABLE", "AWAITING_CORROBORATION"]
TRIGGERS = ["T1", "T2", "T3", "T4", "T5", "T7"]
_CASE_RE = re.compile(r'"case"\s*:\s*"(LN\d+)"')


def dev_ids(lanes_dir: Path = LANES) -> list[str]:
    return list(json.loads((lanes_dir / "split.json").read_text(encoding="utf-8"))["development"])


def load_dev_labels(lanes_dir: Path = LANES) -> dict[str, dict]:
    """First (blind, primary) answer per development case. Lines of other cases are skipped before JSON parsing."""
    dev = set(dev_ids(lanes_dir))
    out: dict[str, dict] = {}
    for line in (lanes_dir / "label-history.jsonl").read_text(encoding="utf-8").splitlines():
        m = _CASE_RE.search(line)
        if not m or m.group(1) not in dev:
            continue
        rec = json.loads(line)
        out.setdefault(rec["case"], rec)
    return out


def load_dev_cases(lanes_dir: Path = LANES) -> dict[str, dict]:
    """cases.json entries (what the owner saw) for development cases only."""
    dev = set(dev_ids(lanes_dir))
    return {c["case_id"]: c for c in json.loads((lanes_dir / "cases.json").read_text(encoding="utf-8"))["cases"]
            if c["case_id"] in dev}


def load_dev_key(lanes_dir: Path = LANES) -> dict[str, dict]:
    """key.json entries (case -> development id, stored class) for development cases only."""
    dev = set(dev_ids(lanes_dir))
    return {c["case_id"]: c for c in json.loads((lanes_dir / "key.json").read_text(encoding="utf-8"))["cases"]
            if c["case_id"] in dev}


def load_development(conn, dev_id: int) -> dict:
    """Items of one Development as provenance EvidenceItems plus the plain rows the trigger code needs."""
    from osint_monitor.core.models import EvidenceItem, ItemStance
    from osint_monitor.processors.provenance.context import _feed_categories, TEXT_CHARS

    cats = _feed_categories()
    rows = conn.execute(
        "select r.id, r.title, r.content, r.url, r.published_at, r.fetched_at, s.name, s.type, s.category "
        "from event_items ei join raw_items r on r.id = ei.item_id left join sources s on s.id = r.source_id "
        "where ei.event_id = ? order by r.id", (dev_id,)).fetchall()
    ids = [r[0] for r in rows]
    types: dict[int, set] = {}
    for i in range(0, len(ids), 500):
        part = ids[i:i + 500]
        for item_id, ct in conn.execute(
                f"select item_id, claim_type from claims where item_id in ({','.join('?' * len(part))})", part):
            types.setdefault(item_id, set()).add(ct)
    from datetime import datetime
    def ts(v):
        if not v:
            return None
        try:
            return datetime.fromisoformat(str(v).replace("Z", ""))
        except ValueError:
            return None
    items, plain = [], []
    for rid, title, content, url, pub, fetched, sname, stype, scat in rows:
        name = sname or ""
        t = ts(pub) or ts(fetched)
        items.append(EvidenceItem(
            item_id=rid, source_name=name, source_category=scat or cats.get(name), collector_type=stype,
            title=title or "", text=(content or "")[:TEXT_CHARS], url=url or "", published_at=t,
            stance=ItemStance.DENIES if types.get(rid) == {"denial"} else ItemStance.SUPPORTS))
        plain.append({"item_id": rid, "source": name, "title": title or "", "text": (content or "")[:TEXT_CHARS], "time": t})
    ev = conn.execute("select event_type, source_count, confidence_class from events where id = ?", (dev_id,)).fetchone()
    return {"dev_id": dev_id, "items": items, "plain": plain,
            "stored_event_type": ev[0], "stored_source_count": ev[1], "stored_class": ev[2]}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, c - h), min(1.0, c + h))
