"""RSS/Atom feed collector."""

import logging
import re
from datetime import datetime

import feedparser
import requests as _requests

from osint_monitor.collectors.base import BaseCollector
from osint_monitor.core.models import RawItemModel

logger = logging.getLogger(__name__)

_RSS_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; OSINT-Monitor/2.0; +research)",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


# The fallback must never block a tier: feedparser.parse(url) fetches with urllib and no timeout, and one
# stalled server (SIPRI, 2026-11-23) hung the warm tier for 15 days. Fetch with requests instead: a
# (connect, read) timeout plus a wall-clock cap on the whole body, then parse the bytes.
FALLBACK_CONNECT_TIMEOUT = 10
FALLBACK_READ_TIMEOUT = 20
FALLBACK_TOTAL_SECONDS = 45
_FALLBACK_MAX_BYTES = 10 * 1024 * 1024


def _abort_socket(resp) -> None:
    """Shut the response's socket down so a blocked read in another thread returns. (resp.close() would wait
    for the reader's buffer lock.)"""
    import socket
    raw = getattr(resp, "raw", None)
    conn = getattr(raw, "_connection", None) or getattr(raw, "connection", None)
    sock = getattr(conn, "sock", None)
    if sock is None:                                     # fall back to the file object's socket
        fp = getattr(getattr(raw, "_fp", None), "fp", None)
        sock = getattr(getattr(fp, "raw", None), "_sock", None)
    if sock is not None:
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def _fallback_parse(url: str):
    """feedparser's own User-Agent and redirect handling, but bounded in time. Returns a feedparser result
    whose ``status`` is the HTTP status (absent when nothing usable was received in time).

    The fetch runs in a daemon thread joined with a hard wall-clock limit; on timeout the response is closed,
    which aborts the socket so the thread ends too (a read timeout alone does not bound a server that drips
    bytes, and urllib3 reads an unsized body to EOF)."""
    import threading
    holder: dict = {}

    def fetch():
        try:
            resp = _requests.get(url, headers={"User-Agent": feedparser.USER_AGENT, "Accept": _RSS_HEADERS["Accept"]},
                                 stream=True, allow_redirects=True,
                                 timeout=(FALLBACK_CONNECT_TIMEOUT, FALLBACK_READ_TIMEOUT))
            holder["resp"] = resp
            body = resp.raw.read(_FALLBACK_MAX_BYTES, decode_content=True)
            holder["result"] = (resp.status_code, body)
        except Exception as e:                       # incl. the abort below
            holder["error"] = e

    t = threading.Thread(target=fetch, name="rss-fallback", daemon=True)
    t.start()
    t.join(FALLBACK_TOTAL_SECONDS)
    if t.is_alive():
        _abort_socket(holder.get("resp"))
        logger.info("RSS fallback for %s exceeded %ss; abandoned", url, FALLBACK_TOTAL_SECONDS)
        return feedparser.FeedParserDict(entries=[], bozo=1, bozo_exception=TimeoutError(url))
    if "result" not in holder:
        e = holder.get("error")
        logger.info("RSS fallback for %s failed: %s", url, type(e).__name__)
        return feedparser.FeedParserDict(entries=[], bozo=1, bozo_exception=e)
    status, body = holder["result"]
    feed = feedparser.parse(body)
    feed["status"] = status
    return feed


class RSSCollector(BaseCollector):
    """Collects items from RSS/Atom feeds."""

    def __init__(self, name: str, url: str, **kwargs):
        super().__init__(name=name, source_type="rss", url=url, **kwargs)

    def collect(self) -> list[RawItemModel]:
        items = []
        try:
            try:
                resp = _requests.get(self.url, timeout=10, headers=_RSS_HEADERS)
                self.last_http_status = getattr(resp, "status_code", None)
                resp.raise_for_status()
                feed = feedparser.parse(resp.text)
            except _requests.RequestException as e:
                # Fallback to feedparser's own fetcher (different UA, handles redirects)
                self.fallback_used = True
                logger.info("RSS feed %s: primary fetch failed (%s), trying feedparser fallback", self.name,
                            type(e).__name__)
                feed = _fallback_parse(self.url)
                status = feed.get("status")
                if status is not None:
                    self.last_http_status = status
                if not feed.entries and (status is None or status >= 400):
                    # a refused or missing feed is an error, not "0 items"
                    raise RuntimeError(f"{e}" + (f" (fallback HTTP {status})" if status else ""))
            items = self.entries_to_items(feed.entries[:self.max_items], self.name)
            print(f"  [ok] {self.name}: {len(items)} items")
        except Exception as e:
            print(f"  [err] {self.name}: {e}")
            logger.warning("RSS feed %s failed: %s", self.name, e)
        return items

    @classmethod
    def entries_to_items(cls, entries, source_name: str, fetched_at: datetime | None = None) -> list[RawItemModel]:
        """Parsed feed entries -> items, exactly as collected live (also used to replay archived feeds)."""
        items = []
        for entry in entries:
            description = cls._clean_html(getattr(entry, "description", "") or "")
            content = cls._get_full_content(entry) or description
            items.append(RawItemModel(
                title=entry.get("title", "No title"),
                content=content[:5000],
                url=entry.get("link", ""),
                published_at=cls._parse_date(entry),
                source_name=source_name,
                external_id=entry.get("id") or entry.get("link", ""),
                fetched_at=fetched_at or datetime.utcnow(),
            ))
        return items

    @staticmethod
    def _parse_date(entry) -> datetime | None:
        for attr in ("published_parsed", "updated_parsed"):
            parsed = getattr(entry, attr, None)
            if parsed:
                try:
                    return datetime(*parsed[:6])
                except Exception:
                    pass
        return None

    @staticmethod
    def _clean_html(text: str) -> str:
        return re.sub(r"<[^>]+>", "", text).strip()

    @staticmethod
    def _get_full_content(entry) -> str | None:
        content_list = getattr(entry, "content", None)
        if content_list and isinstance(content_list, list):
            raw = content_list[0].get("value", "")
            return re.sub(r"<[^>]+>", "", raw).strip()
        return None


class NitterCollector(RSSCollector):
    """Collects Twitter/X via Nitter RSS proxy.

    Tries each Nitter instance in order as a fallback chain.
    Only logs a single result line to avoid duplicate output per account.
    """

    def __init__(self, username: str, instances: list[str] | None = None, **kwargs):
        self.username = username.lstrip("@")
        self.instances = instances or ["https://nitter.net"]
        super().__init__(
            name=f"@{self.username}",
            url=f"{self.instances[0]}/{self.username}/rss",
            **kwargs,
        )
        self.source_type = "twitter_nitter"
        self.health_key = f"NitterCollector:{self.username}"     # self.url changes with the fallback instance

    def collect(self) -> list[RawItemModel]:
        last_error = None
        for n, instance in enumerate(self.instances):
            self.url = f"{instance}/{self.username}/rss"
            self.fallback_used = n > 0
            try:
                resp = _requests.get(self.url, timeout=10, headers=_RSS_HEADERS)
                self.last_http_status = getattr(resp, "status_code", None)
                resp.raise_for_status()
                feed = feedparser.parse(resp.text)
                items = []
                for entry in feed.entries[:self.max_items]:
                    pub_date = self._parse_date(entry)
                    description = self._clean_html(
                        getattr(entry, "description", "") or ""
                    )
                    content = self._get_full_content(entry) or description

                    items.append(RawItemModel(
                        title=entry.get("title", "No title"),
                        content=content[:5000],
                        url=entry.get("link", ""),
                        published_at=pub_date,
                        source_name=self.name,
                        external_id=entry.get("id") or entry.get("link", ""),
                        fetched_at=datetime.utcnow(),
                    ))
                if items:
                    print(f"  [ok] {self.name}: {len(items)} items (via {instance})")
                    return items
            except Exception as e:
                last_error = e
                continue

        # All instances exhausted — log once
        if last_error:
            print(f"  [err] {self.name}: all Nitter instances failed (last: {last_error})")
            logger.warning("Nitter %s: all instances failed (last: %s)", self.name, last_error)
        else:
            print(f"  [--] {self.name}: 0 items (tried {len(self.instances)} instances)")
        return []
