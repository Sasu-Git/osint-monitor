"""Collector execution health, persisted so any process (``main.py status``, the API) can see it.

This is operational state about *our collection*, never a statement about the world: a failed or stale
collector is not a geopolitical finding (``analysis.fusion.detect_signal_gaps`` and the alert engine consult it,
so an outage is not reported as a modality "going dark" or a source "resuming").

While a collector runs, WARNING and ERROR records that collector code logs from that thread (under the
``osint_monitor.collectors`` logger namespace, including ``BaseCollector.record_error``) are captured as its
errors. Each run is recorded in ``data/logs/collector_status.json`` under the collector's **stable key**
(``BaseCollector.health_key``: endpoint URL, account or code-defined name; never the editable display name):

- run state ``ok``: no exception, nothing logged at WARNING or above;
- run state ``partial``: warnings or errors logged, but items returned (some endpoints or entries failed);
- run state ``failed``: an exception, or errors and no items (an empty result is then an outage, not "nothing new").

Derived health (``health_of``, evaluated at read time): ``healthy`` / ``partial`` / ``failed`` / ``stale`` (no
success within the freshness window) / ``silent`` (runs succeed, but no new item after dedup for longer than the
source type's window, ``health.silent_after_days``) / ``disabled`` (configured off) / ``not_run`` (configured,
never recorded).

New items per run (after dedup) are recorded by the pipeline once the run's items are stored (``record_new_items``;
a run that returned no items is recorded as 0 new at once). Fields, all optional so schema-2 readers that predate
them keep working: ``new_items`` (last run), ``consecutive_empty`` (runs in a row with 0 new items),
``last_nonempty_at`` (last run with at least one new item), ``first_seen`` (first run recorded with this field set;
the silence clock starts here for an entry that never had a new item).

State transitions (ok -> failed, failed -> ok, ...) are appended to ``data/logs/collector_events.jsonl`` so
collector-level outage periods can be reconstructed later (``core.gaps``) without a per-run log.
"""

from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import threading
from datetime import datetime
from pathlib import Path

STATUS_FILE = Path(__file__).resolve().parents[2] / "data" / "logs" / "collector_status.json"
EVENTS_FILE = Path(__file__).resolve().parents[2] / "data" / "logs" / "collector_events.jsonl"
COLLECTOR_LOGGER = "osint_monitor.collectors"
MAX_ERRORS = 5
SCHEMA = 2
HEALTH_STATES = ("healthy", "partial", "failed", "stale", "silent", "disabled", "not_run")
STALE_FACTOR = 3                   # no success for > 3 tier intervals (and > STALE_MIN_SECONDS): stale
STALE_MIN_SECONDS = 1800
# no new item (after dedup) for longer than this many days, by source type: silent (config: health.silent_after_days)
SILENT_AFTER_DAYS = {"rss": 3, "sanctions": 14, "sigint_nuclear": 30, "government": 30, "structured_api": 3,
                     "sigint_displacement": 400, "default": 7}

logger = logging.getLogger(__name__)
_lock = threading.Lock()

# credentials in URLs and headers: never stored or logged
_SECRET_QUERY = re.compile(r"(?i)([?&](?:api[_-]?key|key|token|access[_-]?token|apikey|secret|password|pass|auth|"
                           r"signature|sig|client[_-]?secret)=)[^&\s'\"]+")
_SECRET_HEADER = re.compile(r"(?i)\b(authorization|x-api-key|api-key|cookie)(\s*[:=]\s*)"
                            r"(?:bearer\s+|basic\s+)?[^\s,;'\"]+")
_URL_CREDS = re.compile(r"(?i)(https?://)[^/\s:@]+:[^/\s@]+@")
_SECRET_PAIR = re.compile(r"(?i)\b(password|passwd|pwd|secret|client_secret|api[_-]?key|access[_-]?token|token)"
                          r"(\s*[=:]\s*)(?!\[REDACTED\])[^\s&,;'\"]+")


def redact(text: str | None) -> str | None:
    """Remove credentials (query tokens, auth headers, key=value secrets, user:pass@ in URLs) from an error or
    log message."""
    if text is None:
        return None
    text = _SECRET_QUERY.sub(r"\1[REDACTED]", text)
    text = _SECRET_HEADER.sub(r"\1\2[REDACTED]", text)
    text = _SECRET_PAIR.sub(r"\1\2[REDACTED]", text)
    return _URL_CREDS.sub(r"\1[REDACTED]@", text)


class StatusFileError(ValueError):
    """The status file exists but cannot be parsed (reported explicitly, never silently treated as empty)."""


class _ThreadCapture(logging.Handler):
    def __init__(self, thread_id: int):
        super().__init__(level=logging.WARNING)
        self.thread_id = thread_id
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        if record.thread == self.thread_id:
            try:
                self.messages.append(redact(record.getMessage())[:300])
            except Exception:
                pass


class capture_errors:
    """Context manager: the WARNING+ messages collector code logs in the current thread."""

    def __enter__(self) -> list[str]:
        self.handler = _ThreadCapture(threading.get_ident())
        logging.getLogger(COLLECTOR_LOGGER).addHandler(self.handler)
        return self.handler.messages

    def __exit__(self, *exc) -> None:
        logging.getLogger(COLLECTOR_LOGGER).removeHandler(self.handler)


def state_of(items: int, errors: list[str], exception: str | None) -> str:
    if exception or (errors and items == 0):
        return "failed"
    return "partial" if errors else "ok"


# --- persistence -----------------------------------------------------------------------------------------------------

def read(path: Path | None = None) -> dict:
    """Entries by stable key. Missing file: {}. Unparseable or wrong-shaped file: StatusFileError."""
    path = path or STATUS_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as e:
        raise StatusFileError(f"{path.name} unreadable: {e}") from e
    try:
        raw = json.loads(text)
    except ValueError as e:
        raise StatusFileError(f"{path.name} is not valid JSON: {e}") from e
    if not isinstance(raw, dict):
        raise StatusFileError(f"{path.name} has an unexpected shape ({type(raw).__name__})")
    if raw.get("schema") == SCHEMA:
        entries = raw.get("collectors")
        if not isinstance(entries, dict) or not all(isinstance(e, dict) for e in entries.values()):
            raise StatusFileError(f"{path.name}: 'collectors' is not a mapping of entries")
        return entries
    if "schema" in raw:
        raise StatusFileError(f"{path.name}: unknown schema {raw.get('schema')!r}")
    # schema 1 (keyed by display name, before stable keys): read as legacy entries
    return {f"legacy:{name}": {**e, "name": name, "key": f"legacy:{name}", "legacy": True}
            for name, e in raw.items() if isinstance(e, dict)}


def load(path: Path | None = None) -> dict:
    """Entries by stable key; {} when the file is missing or malformed (malformed is logged; callers that must
    tell the two apart use ``read``)."""
    try:
        return read(path)
    except StatusFileError as e:
        logger.warning("Collector status unavailable: %s", e)
        return {}


def by_name(data: dict, name: str) -> dict | None:
    """The entry whose display name is ``name`` (display names are labels, not keys)."""
    return next((e for e in data.values() if e.get("name") == name), None)


def atomic_write_json(path: Path, obj) -> None:
    """Write via a unique temp file in the same directory, then rename: concurrent writers (the daemon and a
    one-shot ``collect``) can lose an update but never interleave into a corrupt file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def parse_time(value) -> datetime | None:
    """An ISO timestamp from a status entry, or None when missing or unparseable (never raises)."""
    try:
        return datetime.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


def _write(path: Path, entries: dict) -> None:
    atomic_write_json(path, {"schema": SCHEMA, "collectors": entries})


def _append_event(event: dict, path: Path | None = None) -> None:
    path = path or EVENTS_FILE
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, sort_keys=True) + "\n")
    except OSError:
        pass


def record(name: str, items: int, errors: list[str], exception: str | None, duration_s: float,
           now: datetime | None = None, path: Path | None = None, *, key: str | None = None,
           collector_type: str | None = None, source_type: str | None = None, tier: str | None = None,
           endpoint: str | None = None, http_status: int | None = None, fallback_used: bool = False,
           events_path: Path | None = None, new_items: int | None = None) -> dict:
    """Record one run of a collector; returns its updated entry. ``key`` is the stable identity (defaults to
    the name for callers without a better one); ``name`` is only the current display label. ``new_items``: items
    new after dedup, when already known (0 for a run that returned nothing); otherwise ``record_new_items``
    adds it after processing."""
    path = path or STATUS_FILE
    key = key or name
    now_s = (now or datetime.utcnow()).isoformat(timespec="seconds")
    state = state_of(items, errors, exception)
    errors = [redact(e) for e in errors]
    exception = redact(exception)
    with _lock:
        try:
            data = read(path)
        except StatusFileError as e:
            # keep the evidence, start a clean file, and say so
            corrupt = path.with_name(f"{path.stem}.corrupt-{datetime.utcnow():%Y%m%d-%H%M%S}{path.suffix}")
            try:
                os.replace(path, corrupt)
                logger.error("Collector status file was malformed (%s); moved to %s and restarted", e, corrupt.name)
            except OSError as move_error:
                logger.error("Collector status file was malformed (%s) and could not be set aside (%s); "
                             "it is overwritten", e, move_error)
            data = {}
        entry = data.get(key)
        if entry is None:                                      # adopt a legacy (name-keyed) entry once
            legacy = data.pop(f"legacy:{name}", None)
            entry = {k: v for k, v in (legacy or {}).items() if k not in ("legacy", "key")}
        previous = entry.get("state")
        entry.setdefault("first_seen", now_s)
        if new_items is not None:
            _apply_new_items(entry, new_items, now_s)
        entry.update({"key": key, "name": name, "last_run": now_s, "last_attempt": now_s, "state": state,
                      "items": items, "duration_s": round(duration_s, 1), "http_status": http_status,
                      "fallback_used": bool(fallback_used),
                      "failure_scope": {"failed": "whole_collector",
                                        "partial": "some_endpoints_or_entries"}.get(state)})
        for field, value in (("collector_type", collector_type), ("source_type", source_type), ("tier", tier),
                             ("endpoint", redact(endpoint))):
            if value:
                entry[field] = value
        if state == "failed":
            entry["last_failure"] = now_s
            entry["last_error"] = exception or errors[0]
            entry["last_error_class"] = exception.split(":", 1)[0] if exception else "LoggedError"
            entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
        else:
            entry["last_success"] = now_s
            entry["consecutive_failures"] = 0
        entry["errors"] = ([exception] if exception else []) + errors[:MAX_ERRORS]
        data[key] = entry
        try:
            _write(path, data)
        except OSError as e:
            logger.error("Collector status not written (%s): %s", path, e)
    if previous != state:
        _append_event({"at": now_s, "key": key, "name": name, "from": previous, "to": state,
                       "error": entry.get("last_error") if state == "failed" else None}, events_path)
    return {**entry, "previous_state": previous}


def _apply_new_items(entry: dict, new: int, now_s: str) -> None:
    entry["new_items"] = int(new)
    if new > 0:
        entry["last_nonempty_at"] = now_s
        entry["consecutive_empty"] = 0
    else:
        entry["consecutive_empty"] = int(entry.get("consecutive_empty") or 0) + 1


def record_new_items(counts: dict[str, int], now: datetime | None = None, path: Path | None = None) -> None:
    """After a run's items were deduplicated and stored: new items per collector key (0 for a collector whose
    items were all duplicates). Keys without a recorded entry are ignored. One write for all collectors."""
    if not counts:
        return
    path = path or STATUS_FILE
    now_s = (now or datetime.utcnow()).isoformat(timespec="seconds")
    with _lock:
        try:
            data = read(path)
        except StatusFileError as e:
            logger.warning("New-item counts not recorded: %s", e)
            return
        changed = False
        for key, n in counts.items():
            entry = data.get(key)
            if entry is None:
                continue
            entry.setdefault("first_seen", now_s)
            _apply_new_items(entry, n, now_s)
            changed = True
        if changed:
            try:
                _write(path, data)
            except OSError as e:
                logger.error("Collector status not written (%s): %s", path, e)


# --- derived health --------------------------------------------------------------------------------------------------

def default_intervals() -> dict[str, int]:
    try:
        from osint_monitor.core.config import load_sources_config
        t = load_sources_config().tiers
        return {"hot": t.hot_interval_seconds, "warm": t.warm_interval_seconds, "cold": t.cold_interval_seconds}
    except Exception:
        return {"hot": 150, "warm": 600, "cold": 3600}


def freshness_window(tier: str | None, intervals: dict[str, int] | None = None) -> int:
    interval = (intervals or default_intervals()).get(tier or "cold", 3600)
    return max(STALE_FACTOR * interval, STALE_MIN_SECONDS)


def default_silent_windows() -> dict[str, float]:
    """Days without a new item before a collector is silent, by source type (``default`` for the rest)."""
    try:
        from osint_monitor.core.config import load_sources_config
        return {**SILENT_AFTER_DAYS, **load_sources_config().health.silent_after_days}
    except Exception:
        return dict(SILENT_AFTER_DAYS)


def silent_window_days(source_type: str | None, windows: dict[str, float] | None = None) -> float:
    w = windows or default_silent_windows()
    return float(w.get(source_type or "", w.get("default", SILENT_AFTER_DAYS["default"])))


def silent_since(entry: dict) -> datetime | None:
    """Start of the current run of empty (no new item) runs: the last non-empty run, else the first recorded run.
    None when the entry predates new-item recording (never silent then)."""
    return parse_time(entry.get("last_nonempty_at")) or parse_time(entry.get("first_seen"))


def is_silent(entry: dict, now: datetime, windows: dict[str, float] | None = None) -> bool:
    if "new_items" not in entry and "last_nonempty_at" not in entry:
        return False                                        # no new-item record yet
    since = silent_since(entry)
    if since is None:
        return False
    return (now - since).total_seconds() > silent_window_days(entry.get("source_type"), windows) * 86400


def health_of(entry: dict | None, now: datetime | None = None, *, disabled: bool = False,
              intervals: dict[str, int] | None = None, silent_windows: dict[str, float] | None = None) -> str:
    """healthy / partial / failed / stale / silent / disabled / not_run for one collector entry at ``now``.
    Precedence: disabled, not_run, failed, stale, silent, partial, healthy."""
    if disabled:
        return "disabled"
    if not entry or not entry.get("last_run"):
        return "not_run"
    if entry.get("state") == "failed":
        return "failed"
    now = now or datetime.utcnow()
    last_ok = parse_time(entry.get("last_success"))           # unparseable counts as no success
    if not last_ok or (now - last_ok).total_seconds() > freshness_window(entry.get("tier"), intervals):
        return "stale"
    if is_silent(entry, now, silent_windows):
        return "silent"
    return "partial" if entry.get("state") == "partial" else "healthy"


def disabled_collector_types() -> set[str]:
    """Collector classes turned off by tiers.disabled_collectors."""
    try:
        from osint_monitor.core.config import load_sources_config
        return set(load_sources_config().tiers.disabled_collectors)
    except Exception:
        return set()


def configured_collectors() -> list[dict]:
    """Config-defined collectors (RSS feeds, Nitter accounts), enabled or not, with their stable keys. Code-defined
    collectors appear once they have run. No network, no database."""
    try:
        from osint_monitor.core.config import load_sources_config
        cfg = load_sources_config()
    except Exception:
        return []
    off = set(cfg.tiers.disabled_collectors)
    out = [{"key": f"RSSCollector:{feed.url}", "name": feed.name, "collector_type": "RSSCollector", "tier": "warm",
            "source_type": "rss", "disabled": not feed.enabled or "RSSCollector" in off} for feed in cfg.rss_feeds]
    for acct in cfg.twitter_accounts:
        u = acct.username.lstrip("@")
        out.append({"key": f"NitterCollector:{u}", "name": f"@{u}", "collector_type": "NitterCollector",
                    "tier": "warm", "source_type": "twitter_nitter", "disabled": "NitterCollector" in off})
    return out


def health_report(data: dict | None = None, now: datetime | None = None,
                  configured: list[dict] | None = None) -> dict:
    """Every known collector (recorded or configured) with its derived health, plus counts per state."""
    data = load() if data is None else data
    configured = configured_collectors() if configured is None else configured
    now = now or datetime.utcnow()
    intervals = default_intervals()
    windows = default_silent_windows()
    off = disabled_collector_types()
    legacy = {k: v for k, v in data.items() if v.get("legacy")}
    rows, used = {}, set()
    for c in configured:
        e = data.get(c["key"])
        if e is None and (le := by_name(legacy, c["name"])):
            e = le
        if e is not None:
            used.add(e.get("key"))
        rows[c["key"]] = {**(e or {}), **{k: v for k, v in c.items() if k != "name"},
                          "name": c["name"], "health": health_of(e, now, disabled=c["disabled"], intervals=intervals,
                                                     silent_windows=windows)}
    for k, e in data.items():
        if k not in rows and k not in used:
            rows[k] = {**e, "health": health_of(e, now, intervals=intervals, silent_windows=windows,
                                                disabled=e.get("collector_type") in off)}
    counts = {s: sum(1 for r in rows.values() if r["health"] == s) for s in HEALTH_STATES}
    return {"rows": rows, "counts": counts, "at": now.isoformat(timespec="seconds")}


def format_status(data: dict | None = None, now: datetime | None = None, configured: list[dict] | None = None,
                  path: Path | None = None) -> list[str]:
    """A summary line, then one line per collector that is not healthy (failed, stale, silent, partial, not
    run)."""
    if data is None:
        try:
            data = read(path)
        except StatusFileError as e:
            return [f"collector status file MALFORMED: {e} (set aside and restarted on the next collector run)"]
    report = health_report(data, now, configured)
    if not report["rows"]:
        return ["no collector runs recorded"]
    c = report["counts"]
    lines = [f"{len(report['rows'])} collectors: " + ", ".join(f"{c[s]} {s}" for s in HEALTH_STATES if c[s])]
    order = {"failed": 0, "stale": 1, "silent": 2, "partial": 3}
    bad = sorted((r for r in report["rows"].values() if r["health"] in order),
                 key=lambda r: (order[r["health"]], r.get("name") or ""))
    never = sorted(r.get("name") or "?" for r in report["rows"].values() if r["health"] == "not_run")
    if never:
        lines.append(f"NOT_RUN  {len(never)} configured collectors never recorded: {', '.join(never[:6])}"
                     + (", ..." if len(never) > 6 else ""))
    for r in bad:
        detail = (f"last attempt {r.get('last_attempt') or r.get('last_run') or 'never'}, "
                  f"last success {r.get('last_success') or 'never'}, {r.get('items', 0)} items")
        if r.get("consecutive_failures"):
            detail += f", {r['consecutive_failures']} consecutive failures"
        if r.get("fallback_used"):
            detail += ", fallback used"
        if r["health"] == "silent":
            detail += (f", no new item since {r.get('last_nonempty_at') or 'first seen ' + str(r.get('first_seen'))}"
                       f" ({r.get('consecutive_empty', 0)} empty runs)")
        err = (r.get("errors") or [None])[0]
        lines.append(f"{r['health'].upper():8s} {r.get('name')} [{r.get('collector_type') or '?'}]: {detail}"
                     + (f" -- {err}" if err and r["health"] in ("failed", "partial") else ""))
    return lines


def log_run(entry: dict) -> None:
    """Log one recorded run at a level that matches it: failure or partial = warning, recovery = info, a steady
    ok run = debug (no per-run noise at INFO)."""
    previous = entry.get("previous_state")
    if entry["state"] == "failed":
        logger.warning("Collector %s FAILED (%s consecutive): %s", entry["name"], entry.get("consecutive_failures"),
                       entry.get("last_error"))
    elif entry["state"] == "partial":
        logger.warning("Collector %s partial: %d items, %d errors (%s)", entry["name"], entry.get("items", 0),
                       len(entry.get("errors") or []), (entry.get("errors") or [""])[0])
    elif previous in ("failed", "partial"):
        logger.info("Collector %s recovered: %d items", entry["name"], entry.get("items", 0))
    else:
        logger.debug("Collector %s ok: %d items in %.1fs", entry["name"], entry.get("items", 0),
                     entry.get("duration_s", 0))


def outage_since(entry: dict | None, since: datetime) -> bool:
    """True when this collector's data since ``since`` may be missing for operational reasons: it failed after
    ``since``, has no recorded success since then, or has no record at all."""
    if not entry:
        return True
    last_fail, last_ok = parse_time(entry.get("last_failure")), parse_time(entry.get("last_success"))
    if last_fail and last_fail >= since:
        return True
    return not last_ok or last_ok < since
