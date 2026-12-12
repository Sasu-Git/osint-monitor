"""Regression for the 2026-11-23 warm-tier hang: an RSS fallback with no timeout (SIPRI) blocked the warm tier for
15 days. The fallback is now time-bounded, and a tier's collection phase abandons a collector past its deadline."""

import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from osint_monitor.collectors import rss
from osint_monitor.processors import pipeline

FEED = (b'<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>'
        b"<item><title>A</title><link>https://example.org/a</link><description>x</description></item>"
        b"</channel></rss>")


class _Handler(BaseHTTPRequestHandler):
    mode = "ok"

    def do_GET(self):
        self.send_response(200 if self.mode != "forbidden" else 403)
        self.send_header("Content-Type", "application/rss+xml")
        self.end_headers()
        if self.mode == "ok":
            self.wfile.write(FEED)
        elif self.mode == "drip":                 # never finishes: one byte per 0.3 s
            try:
                for _ in range(10_000):
                    self.wfile.write(b" ")
                    self.wfile.flush()
                    time.sleep(0.3)
            except OSError:
                pass

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()


def _url(srv):
    return f"http://127.0.0.1:{srv.server_address[1]}/feed"


def test_fallback_parses_a_normal_feed(server):
    _Handler.mode = "ok"
    feed = rss._fallback_parse(_url(server))
    assert feed["status"] == 200 and len(feed.entries) == 1


def test_fallback_reports_http_status(server):
    _Handler.mode = "forbidden"
    feed = rss._fallback_parse(_url(server))
    assert feed["status"] == 403 and not feed.entries


def test_fallback_is_bounded_on_a_dripping_server(server, monkeypatch):
    _Handler.mode = "drip"
    monkeypatch.setattr(rss, "FALLBACK_TOTAL_SECONDS", 2)
    t = time.monotonic()
    feed = rss._fallback_parse(_url(server))
    assert time.monotonic() - t < 6
    assert not feed.entries and feed.get("status") is None


def test_collector_uses_bounded_fallback(monkeypatch):
    """Primary fetch fails -> the collector's fallback goes through _fallback_parse, never feedparser.parse(url)."""
    import requests
    calls = []
    monkeypatch.setattr(rss._requests, "get", lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError("x")))
    monkeypatch.setattr(rss, "_fallback_parse", lambda url: calls.append(url) or rss.feedparser.FeedParserDict(entries=[], status=503))
    c = rss.RSSCollector(name="T", url="http://feed.invalid/rss")
    assert c.collect() == [] and calls == ["http://feed.invalid/rss"]


class _Hang:
    name = "Hanger"
    source_type = "rss"
    url = "http://hang.invalid"

    def __init__(self):
        self.release = threading.Event()

    def collect(self):
        self.release.wait(30)
        return []


class _Fine:
    name = "Fine"
    source_type = "rss"
    url = "http://fine.invalid"

    def collect(self):
        from osint_monitor.core.models import RawItemModel
        return [RawItemModel(title="t", content="c", url="https://example.org/t", source_name="Fine")]


def test_tier_collection_abandons_a_hung_collector(monkeypatch):
    hang = _Hang()
    monkeypatch.setattr(pipeline, "build_collectors_by_tier", lambda: {"warm": [hang, _Fine()]})
    monkeypatch.setattr(pipeline, "collection_deadline_seconds", lambda tier: 1.5)
    recorded = []
    monkeypatch.setattr(pipeline, "_record_abandoned", lambda s, tier, d: recorded.extend(c.name for c in s))
    t = time.monotonic()
    items = pipeline.run_collection_for_tier(None, "warm")
    elapsed = time.monotonic() - t
    hang.release.set()
    assert elapsed < 5
    assert [i.title for i in items] == ["t"]
    assert recorded == ["Hanger"]


def test_deadline_defaults_to_tier_interval():
    cfg = pipeline.load_sources_config().tiers
    for tier in ("hot", "warm", "cold"):
        expected = (cfg.collection_deadline_seconds or {}).get(tier) or getattr(cfg, f"{tier}_interval_seconds")
        assert pipeline.collection_deadline_seconds(tier) == float(expected)
