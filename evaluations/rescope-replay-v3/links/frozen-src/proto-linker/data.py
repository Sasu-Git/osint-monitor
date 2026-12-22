"""Snapshot-backed item text for the proto-linker (read-only backup copy, sha256 verified by replaylib.open_snapshot)."""
from __future__ import annotations

from common import L


def member_items(conn, snap, dev_id: int) -> list[dict]:
    """All member reports of a Development with url, time order. Text is raw stored title/content (cleaning is per use)."""
    mem = snap.members[dev_id]
    ids = [m["id"] for m in mem]
    urls = {}
    for i in range(0, len(ids), 500):
        chunk = ids[i:i + 500]
        q = f"select id, url from raw_items where id in ({','.join('?' * len(chunk))})"
        urls.update(dict(conn.execute(q, chunk).fetchall()))
    return [{"id": m["id"], "t": m["t"], "title": L.clean_text(m["title"], 400),
             "content": L.clean_text(m["content"], 4000), "url": urls.get(m["id"])} for m in mem]


def raw_item(conn, item_id: int) -> dict:
    i, title, content, url, t = conn.execute(
        "select id, title, content, url, coalesce(published_at, fetched_at) from raw_items where id = ?", (item_id,)).fetchone()
    from datetime import datetime
    return {"id": i, "t": datetime.fromisoformat(str(t)), "title": L.clean_text(title, 400),
            "content": L.clean_text(content, 4000), "url": url}
