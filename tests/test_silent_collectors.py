"""Collectors that ran "ok" but never produced a new item (UN Consolidated, IAEA, UNHCR), and the "silent"
health state that makes such a collector visible. Offline: recorded, trimmed fixtures in tests/fixtures/collectors.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import feedparser
import pytest

FIX = Path(__file__).parent / "fixtures" / "collectors"


class _Resp:
    def __init__(self, status=200, payload=None, content=b""):
        self.status_code, self._payload, self.content = status, payload, content

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"{self.status_code} Server Error")

    def json(self):
        return self._payload


# --- UN Consolidated ---------------------------------------------------------------------------------------------

def test_un_newest_first_before_the_cap():
    from osint_monitor.collectors.sanctions import SanctionsCollector
    c = SanctionsCollector(feed_name="UN Consolidated", max_items=2)
    items = c._parse_un((FIX / "un_consolidated_trimmed.xml").read_bytes())
    # file order starts with 2016-era individuals; LYe.007 (listed 2026-11-24) is the last entity in the file
    assert [i.external_id for i in items] == ["un_111796_2026-12-10", "un_6909750"]
    assert "Reference: LYe.007" in items[1].content and "Listed: 2026-11-24" in items[1].content
    all_items = SanctionsCollector(feed_name="UN Consolidated", max_items=50)._parse_un(
        (FIX / "un_consolidated_trimmed.xml").read_bytes())
    assert len(all_items) == 7 and all_items[-1].external_id == "un_6908024"      # never updated, 2007: last


def test_sanctions_http_error_is_a_failed_run(monkeypatch, tmp_path):
    from osint_monitor.collectors import sanctions, status
    from osint_monitor.processors import pipeline
    monkeypatch.setattr(status, "STATUS_FILE", tmp_path / "s.json")
    monkeypatch.setattr(status, "EVENTS_FILE", tmp_path / "e.jsonl")
    monkeypatch.setattr(sanctions.requests, "get", lambda *a, **k: _Resp(503))
    c = sanctions.SanctionsCollector(feed_name="UN Consolidated")
    assert pipeline._run_single_collector(c) == []
    e = status.read(tmp_path / "s.json")[c.health_key]
    assert e["state"] == "failed" and e["http_status"] == 503 and "503" in e["last_error"]


# --- IAEA --------------------------------------------------------------------------------------------------------

def _iaea_feed(status=200, body=None):
    feed = feedparser.parse(body if body is not None else (FIX / "iaea_topnews.xml").read_bytes())
    feed["status"] = status
    return feed


def test_iaea_keeps_the_ukraine_znpp_and_security_items(monkeypatch):
    from osint_monitor.collectors import rss, sigint
    monkeypatch.setattr(rss, "_fallback_parse", lambda url: _iaea_feed())
    items = sigint.IAEACollector().collect()
    titles = [i.title for i in items]
    assert len(items) == 3
    assert sum("Situation in Ukraine" in t for t in titles) == 2 and any("Nuclear Security" in t for t in titles)
    assert all("Ukraine (UKR)" in i.content for i in items if "Ukraine" in i.title)


@pytest.mark.parametrize("feed", [
    feedparser.FeedParserDict(entries=[], bozo=1, bozo_exception=TimeoutError("x")),     # nothing received
    "http_500",
    "bozo_empty",
])
def test_iaea_http_error_or_empty_malformed_feed_is_a_failed_run(monkeypatch, tmp_path, feed):
    from osint_monitor.collectors import rss, sigint, status
    from osint_monitor.processors import pipeline
    if feed == "http_500":
        feed = _iaea_feed(500)
    elif feed == "bozo_empty":
        feed = _iaea_feed(200, b"<html>not a feed")
        assert feed.bozo and not feed.entries
    monkeypatch.setattr(rss, "_fallback_parse", lambda url: feed)
    monkeypatch.setattr(status, "STATUS_FILE", tmp_path / "s.json")
    monkeypatch.setattr(status, "EVENTS_FILE", tmp_path / "e.jsonl")
    c = sigint.IAEACollector()
    assert pipeline._run_single_collector(c) == []
    assert status.read(tmp_path / "s.json")[c.health_key]["state"] == "failed"


# --- UNHCR -------------------------------------------------------------------------------------------------------

def test_unhcr_per_origin_rows_not_the_global_aggregate(monkeypatch):
    from osint_monitor.collectors import sigint
    payload = json.loads((FIX / "unhcr_demographics_2025.json").read_text(encoding="utf-8"))
    assert payload["items"][0]["coo_iso"] == "-"
    calls = []

    def get(url, params=None, timeout=None):
        calls.append(params)
        return _Resp(200, payload if params["yearFrom"] == 2025 else {"items": []})

    monkeypatch.setattr(sigint.requests, "get", get)
    monkeypatch.setattr(sigint, "datetime", type("D", (datetime,), {"utcnow": staticmethod(lambda: datetime(2026, 12, 22))}))
    items = sigint.UNHCRCollector().collect()
    assert calls[0]["coo_all"] == "true"
    assert len(items) == 20 and len({i.external_id for i in items}) == 20
    assert not any("-" == i.external_id.split("-")[1] for i in items)
    assert {"UNK", "XXA"} <= {r["coo_iso"] for r in payload["items"]}       # present in the source ...
    assert not any(i.external_id.split("-")[1] in ("UNK", "XXA") for i in items)  # ... never kept as an origin
    assert items[0].external_id.startswith("unhcr-SYR-2025-")
    totals = [int(i.content.split("\n")[0].split(": ")[1].replace(",", "")) for i in items]
    assert totals == sorted(totals, reverse=True) and min(totals) >= 100_000
    assert len(sigint.UNHCRCollector(top_n=5).collect()) == 5


def test_unhcr_fetch_errors_log_at_warning(monkeypatch, caplog):
    from osint_monitor.collectors import sigint
    monkeypatch.setattr(sigint.requests, "get", lambda *a, **k: _Resp(502))
    with caplog.at_level(logging.WARNING, logger="osint_monitor.collectors"):
        assert sigint.UNHCRCollector().collect() == []
    assert sum(r.levelno == logging.WARNING for r in caplog.records) == 3


# --- new items after dedup, "silent" health ----------------------------------------------------------------------

def _fake(titles, source_type="rss"):
    """A collector returning items with the given titles."""
    from osint_monitor.collectors.base import BaseCollector
    from osint_monitor.core.models import RawItemModel

    class Fake(BaseCollector):
        def collect(self):
            return [RawItemModel(title=t, source_name="Fake", source_type="rss") for t in titles]
    return Fake(name="Fake", source_type=source_type, url=f"https://fake.invalid/{len(titles)}")


def test_new_items_after_dedup_are_recorded_per_collector(session, monkeypatch):
    from osint_monitor.collectors import status
    from osint_monitor.processors import pipeline
    seen: set[str] = set()

    def dedup_by_title(session, raw_item, dedup, resolver, stats):
        if raw_item.title in seen:
            stats["duplicates"] += 1
            return
        seen.add(raw_item.title)
        stats["new_items"] += 1

    monkeypatch.setattr(pipeline, "_process_single_item", dedup_by_title)
    c = _fake(["a", "b"])
    items = pipeline._run_single_collector(c)
    assert "new_items" not in status.read()[c.health_key]              # pending until dedup
    pipeline.process_new_items(session, items)
    e = status.read()[c.health_key]
    assert e["new_items"] == 2 and e["consecutive_empty"] == 0 and e["last_nonempty_at"] and e["first_seen"]
    pipeline.process_new_items(session, pipeline._run_single_collector(c))      # same items again: all dup
    e2 = status.read()[c.health_key]
    assert e2["new_items"] == 0 and e2["consecutive_empty"] == 1 and e2["last_nonempty_at"] == e["last_nonempty_at"]
    empty = _fake([])
    pipeline._run_single_collector(empty)                              # no items: 0 new, recorded at once
    assert status.read()[empty.health_key]["new_items"] == 0


NOW = datetime(2026, 12, 22, 12, 0)


def _entry(source_type="rss", nonempty_days=None, first_seen_days=None, **kw):
    e = {"key": "k", "name": "n", "state": "ok", "tier": "warm", "source_type": source_type,
         "last_run": NOW.isoformat(), "last_success": NOW.isoformat(), "new_items": 0, "consecutive_empty": 5}
    if nonempty_days is not None:
        e["last_nonempty_at"] = (NOW - timedelta(days=nonempty_days)).isoformat()
    if first_seen_days is not None:
        e["first_seen"] = (NOW - timedelta(days=first_seen_days)).isoformat()
    return {**e, **kw}


W = {"rss": 3, "sanctions": 14, "sigint_nuclear": 30, "structured_api": 3, "sigint_displacement": 400, "default": 7}


@pytest.mark.parametrize("entry,expected", [
    (_entry("rss", nonempty_days=4), "silent"),
    (_entry("rss", nonempty_days=2), "healthy"),
    (_entry("sanctions", nonempty_days=4), "healthy"),
    (_entry("sanctions", nonempty_days=15), "silent"),
    (_entry("sigint_displacement", nonempty_days=200), "healthy"),
    (_entry("financial", nonempty_days=8), "silent"),                     # default 7 days
    (_entry("rss", first_seen_days=4), "silent"),                         # never a new item: from first seen
    (_entry("rss", first_seen_days=1), "healthy"),
    (_entry("rss", nonempty_days=4, state="partial"), "silent"),
    (_entry("rss", nonempty_days=4, state="failed"), "failed"),           # failed wins
    ({k: v for k, v in _entry("rss", first_seen_days=30).items()
      if k not in ("new_items", "consecutive_empty")}, "healthy"),        # recorded before new-item counting
])
def test_silent_after_the_source_type_window(entry, expected):
    from osint_monitor.collectors import status
    assert status.health_of(entry, NOW, intervals={"warm": 600}, silent_windows=W) == expected
    assert status.health_of(entry, NOW, disabled=True, silent_windows=W) == "disabled"


def test_silent_is_listed_but_not_coverage(monkeypatch):
    from osint_monitor.analysis import fusion
    from osint_monitor.collectors import status
    assert "silent" in status.HEALTH_STATES
    assert fusion.modality_coverage({"a": {"source_type": "rss", "health": "silent"}}) == {"narrative": False}
    assert fusion.modality_coverage({"a": {"source_type": "rss", "health": "silent"},
                                     "b": {"source_type": "rss", "health": "healthy"}}) == {"narrative": True}
    monkeypatch.setattr(status, "default_silent_windows", lambda: W)
    data = {"k": _entry("rss", nonempty_days=4)}
    lines = status.format_status(data, now=NOW, configured=[])
    assert "1 silent" in lines[0] and lines[1].startswith("SILENT") and "5 empty runs" in lines[1]


def test_status_file_stays_schema_2_and_reads_old_entries(tmp_path):
    from osint_monitor.collectors import status
    path = tmp_path / "s.json"
    old = {"schema": 2, "collectors": {"k": {k: v for k, v in _entry().items()
                                            if k not in ("new_items", "consecutive_empty")}}}
    path.write_text(json.dumps(old), encoding="utf-8")
    assert status.health_of(status.read(path)["k"], NOW, intervals={"warm": 600}) == "healthy"
    status.record("n", 3, [], None, 1.0, now=NOW, path=path, key="k")      # an old entry gains the fields
    status.record_new_items({"k": 0, "unknown": 4}, now=NOW, path=path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["schema"] == 2 and set(raw["collectors"]) == {"k"}
    e = raw["collectors"]["k"]
    assert e["new_items"] == 0 and e["consecutive_empty"] == 1 and e["first_seen"] == NOW.isoformat()


def test_postdeploy_counts_silent_collectors_as_a_warning(monkeypatch):
    import sys
    sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
    import postdeploy_check as pc
    from osint_monitor.collectors import status
    monkeypatch.setattr(status, "default_silent_windows", lambda: W)
    monkeypatch.setattr(pc, "_turned_off", lambda k, e: False)
    entries = {"a": _entry("rss", nonempty_days=4, name="Quiet"), "b": _entry("rss", nonempty_days=1, name="Fine")}
    assert pc.silent_collectors(entries, now=NOW) == ["Quiet"]
