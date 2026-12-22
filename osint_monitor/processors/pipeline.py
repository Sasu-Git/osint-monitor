"""Processing pipeline orchestrator: collect -> dedup -> NLP -> score -> store.

Supports tiered execution for near-realtime delta processing:
  - hot  (2.5 min): ADS-B, DNS, currency, commodities, defense stocks, seismic
  - warm (10 min):   RSS, Nitter, travel advisories, OONI, flight routes, GDELT, cables, BGP
  - cold (60 min):   FIRMS, USGS, ACLED, sanctions, NVD, UNHCR, IAEA, Wikipedia, SEC, finance
"""

from __future__ import annotations

import logging
import os
import threading
import time
from datetime import datetime

from sqlalchemy.orm import Session

from osint_monitor.core.config import load_sources_config, get_settings
from osint_monitor.core.database import (
    is_lock_error,
    Event, EventItem, ItemEntity, RawItem, Source, get_session, init_db,
)
from osint_monitor.core.models import RawItemModel
from osint_monitor.core.runs import current_run_id
from osint_monitor.collectors.base import BaseCollector
from osint_monitor.collectors.rss import NitterCollector, RSSCollector
from osint_monitor.processors.dedup import Deduplicator, compute_content_hash
from osint_monitor.processors.embeddings import embed_item, embedding_to_blob
from osint_monitor.processors.entity_resolver import EntityResolver
from osint_monitor.processors.nlp import SpacyModelMissing, extract_entities, extract_event_triples
from osint_monitor.processors.scoring import compute_composite_severity

logger = logging.getLogger(__name__)

# Lock to serialize the processing stage (NLP/embedding/clustering) across tiers.
# Collection is I/O-bound and runs in parallel; processing is CPU-bound and serialized.
_processing_lock = threading.RLock()
# Tiers collect concurrently (network-bound), but only one at a time processes and
# post-processes: SQLite has a single writer, and two tiers' write phases overlapping after a
# resume made one of them fail with "database is locked". Re-entrant: run_tier holds it around
# process_new_items, which takes it too.
DB_WRITE_LOCK = _processing_lock
LOCK_RETRIES = 3                 # per item / per stage, after the busy timeout has already waited
LOCK_BACKOFF_SECONDS = 1.0       # 1 s, 2 s, 4 s

# ---------------------------------------------------------------------------
# Tier assignment — single source of truth
# ---------------------------------------------------------------------------

from osint_monitor.core.tiers import COLLECTOR_TIERS  # noqa: E402  (tier map lives in a light module)


def build_collectors() -> list[BaseCollector]:
    """Build collector instances from config and structured intelligence sources."""
    config = load_sources_config()
    collectors: list[BaseCollector] = []

    # RSS feeds
    for feed in config.rss_feeds:
        if feed.enabled:
            collectors.append(RSSCollector(
                name=feed.name,
                url=feed.url,
                max_items=20,
            ))

    # Twitter/Nitter
    for account in config.twitter_accounts:
        collectors.append(NitterCollector(
            username=account.username,
            instances=config.nitter_instances,
            max_items=10,
        ))

    # Sanctions (OFAC, UN)
    try:
        from osint_monitor.collectors.sanctions import SanctionsCollector
        collectors.append(SanctionsCollector(feed_name="OFAC SDN", max_items=50))
        collectors.append(SanctionsCollector(feed_name="UN Consolidated", max_items=50))
    except Exception as e:
        logger.debug(f"Sanctions collectors skipped: {e}")

    # Structured intelligence sources (all free, no API keys for basics)
    try:
        from osint_monitor.collectors.structured import (
            ACLEDCollector, GDELTCollector, USGSSeismicCollector, NASAFIRMSCollector,
        )
        # ACLED and FIRMS return nothing without credentials, which the status file recorded as a healthy run
        # (VM, 2026-12-22: 0 items in 30 days, state "ok"). Build them only when configured, like NOTAM/SAM.
        if os.environ.get("ACLED_EMAIL") and os.environ.get("ACLED_PASSWORD"):
            collectors.append(ACLEDCollector())
        collectors.append(GDELTCollector())
        collectors.append(USGSSeismicCollector())
        if os.environ.get("NASA_FIRMS_KEY"):
            collectors.append(NASAFIRMSCollector())
    except ImportError:
        logger.debug("Structured collectors not available")

    # Government intelligence sources
    try:
        from osint_monitor.collectors.govint import (
            CongressCollector, TravelAdvisoryCollector, OONICollector,
        )
        collectors.append(CongressCollector())
        collectors.append(TravelAdvisoryCollector())
        collectors.append(OONICollector())
        # NOTAMCollector only if API key available
        if os.environ.get("FAA_NOTAM_KEY"):
            from osint_monitor.collectors.govint import NOTAMCollector
            collectors.append(NOTAMCollector())
    except ImportError:
        logger.debug("Government collectors not available")

    # Signal intelligence sources
    try:
        from osint_monitor.collectors.sigint import (
            IAEACollector, NVDCollector, CurrencyCollector, UNHCRCollector,
        )
        collectors.append(IAEACollector())
        collectors.append(NVDCollector())
        collectors.append(CurrencyCollector())
        collectors.append(UNHCRCollector())
        # COMTRADE only if API key available
        if os.environ.get("COMTRADE_API_KEY"):
            from osint_monitor.collectors.sigint import COMTRADECollector
            collectors.append(COMTRADECollector())
    except ImportError:
        logger.debug("Signal intelligence collectors not available")

    # ADS-B military tracking — ADSB.lol (free, unfiltered, global)
    try:
        from osint_monitor.collectors.adsb_tracks import ADSBTrackCollector
        collectors.append(ADSBTrackCollector())
    except ImportError:
        logger.debug("ADS-B track collector not available")
        # Fallback to OpenSky
        try:
            from osint_monitor.collectors.adsb import ADSBCollector
            for region in ["persian_gulf", "black_sea", "taiwan_strait"]:
                collectors.append(ADSBCollector(region_name=region, military_only=True))
        except ImportError:
            logger.debug("ADS-B collector not available")

    # Document feeds (Federal Register, CRS Reports)
    try:
        from osint_monitor.processors.documents import DocumentCollector
        collectors.append(DocumentCollector())
    except ImportError:
        logger.debug("Document collector not available")

    # Infrastructure intelligence (BGP, DNS, flight routes, seismic explosion detection)
    try:
        from osint_monitor.collectors.infrastructure import (
            BGPMonitor, DNSHealthMonitor, FlightRouteMonitor, SeismicExplosionDetector,
        )
        collectors.append(BGPMonitor())
        collectors.append(DNSHealthMonitor())
        collectors.append(FlightRouteMonitor())
        collectors.append(SeismicExplosionDetector())
    except ImportError:
        logger.debug("Infrastructure collectors not available")

    # Financial intelligence bridge (runs finance_agent, extracts signals)
    try:
        from osint_monitor.collectors.finance_bridge import FinanceBridgeCollector
        collectors.append(FinanceBridgeCollector())
    except ImportError:
        logger.debug("Finance bridge not available")

    # Financial intelligence (commodities, defense stocks, SEC filings)
    try:
        from osint_monitor.collectors.financial import (
            CommodityMonitor, DefenseStockMonitor, SECDefenseMonitor,
        )
        collectors.append(CommodityMonitor())
        collectors.append(DefenseStockMonitor())
        collectors.append(SECDefenseMonitor())
        # SAM.gov only if API key available
        if os.environ.get("SAM_GOV_API_KEY"):
            from osint_monitor.collectors.financial import SAMContractMonitor
            collectors.append(SAMContractMonitor())
    except ImportError:
        logger.debug("Financial collectors not available")

    # Spectrum intelligence (satellite tracking, RIPE Atlas, Wikipedia edits, cable monitoring)
    try:
        from osint_monitor.collectors.spectrum import (
            WikipediaEditMonitor, SubmarineCableMonitor,
        )
        collectors.append(WikipediaEditMonitor())
        collectors.append(SubmarineCableMonitor())
        # Space-Track only if credentials set
        if os.environ.get("SPACETRACK_USER"):
            from osint_monitor.collectors.spectrum import SatelliteTracker
            collectors.append(SatelliteTracker())
        # RIPE Atlas only if API key set
        if os.environ.get("RIPE_ATLAS_KEY"):
            from osint_monitor.collectors.spectrum import RIPEAtlasMonitor
            collectors.append(RIPEAtlasMonitor())
    except ImportError:
        logger.debug("Spectrum collectors not available")

    # Browser-based X/Twitter collector (uses Playwright + Chrome profile)
    try:
        from osint_monitor.collectors.browser import XForYouCollector
        collectors.append(XForYouCollector(scroll_rounds=15, max_items=60))
    except ImportError:
        logger.debug("Browser collector not available (playwright not installed)")

    disabled = set(config.tiers.disabled_collectors)
    if disabled:
        collectors = [c for c in collectors if type(c).__name__ not in disabled]
    budgets = config.tiers.collector_budgets
    for c in collectors:
        if type(c).__name__ in budgets:
            c.time_budget_seconds = budgets[type(c).__name__]
    return collectors


def build_collectors_by_tier() -> dict[str, list[BaseCollector]]:
    """Build collectors grouped by tier (hot/warm/cold)."""
    all_collectors = build_collectors()
    tiers: dict[str, list[BaseCollector]] = {"hot": [], "warm": [], "cold": []}
    for c in all_collectors:
        tier = COLLECTOR_TIERS.get(type(c).__name__, "cold")
        tiers[tier].append(c)
    return tiers


from osint_monitor.core.tiers import active_tiers  # noqa: E402,F401


def ensure_source(session: Session, name: str, source_type: str, url: str, credibility: float = 0.5) -> Source:
    """Get or create a Source record."""
    source = session.query(Source).filter_by(name=name).first()
    if source and source.type == "rss" and source_type != "rss":
        # Fix sources that were incorrectly stored as "rss"
        source.type = source_type
        session.flush()
    if not source:
        config = load_sources_config()
        # Look up credibility from config
        for feed in config.rss_feeds:
            if feed.name == name:
                credibility = feed.credibility_score
                break

        source = Source(
            name=name,
            type=source_type,
            url=url,
            credibility_score=credibility,
        )
        session.add(source)
        session.flush()
    return source


def _run_single_collector(collector: BaseCollector, failures: list[str] | None = None) -> list[RawItemModel]:
    """Run a single collector and stamp source_type. Thread-safe.
    A failing collector is logged (and appended to ``failures``) and yields no items."""
    import time as _time

    from osint_monitor.collectors import status as collector_status
    from osint_monitor.core.watchdog import track_collector
    started = _time.monotonic()
    items: list[RawItemModel] = []
    exception = None
    with collector_status.capture_errors() as errors:
        try:
            with track_collector(collector):
                if hasattr(collector, "start_budget"):
                    collector.start_budget()
                items = collector.collect()
            if getattr(collector, "budget_exceeded", False):
                logger.warning(f"Collector {collector.name} stopped early: {collector.time_budget_seconds:.0f}s "
                               f"budget spent, returning {len(items)} items (partial)")
                errors.append(f"time budget spent after {len(items)} items")
            key = getattr(collector, "health_key", None) or collector.name
            for item in items:
                if item.source_type == "rss" and collector.source_type != "rss":
                    item.source_type = collector.source_type
                item._collector_key = key          # new-after-dedup counts per collector (process_new_items)
        except Exception as e:
            exception = collector_status.redact(f"{type(e).__name__}: {e}")
            logger.error("Collector %s failed: %s", collector.name, exception, exc_info=True)
            if failures is not None:
                failures.append(f"{collector.name}: {exception}")
            items = []
    entry = collector_status.record(
        collector.name, len(items), list(errors), exception, _time.monotonic() - started,
        key=getattr(collector, "health_key", None) or collector.name, collector_type=type(collector).__name__,
        source_type=getattr(collector, "source_type", None), tier=COLLECTOR_TIERS.get(type(collector).__name__, "cold"),
        endpoint=getattr(collector, "url", None), http_status=getattr(collector, "last_http_status", None),
        fallback_used=bool(getattr(collector, "fallback_used", False)),
        new_items=None if items else 0)             # with items: counted after dedup, in process_new_items
    collector_status.log_run(entry)
    return items


def run_collection(session: Session, failures: list[str] | None = None) -> list[RawItemModel]:
    """Run all collectors concurrently and return raw items."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    collectors = build_collectors()
    all_items: list[RawItemModel] = []

    print("\n--- Collecting from sources ---")
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(_run_single_collector, c, failures): c for c in collectors}
        for future in as_completed(futures):
            items = future.result()
            all_items.extend(items)

    print(f"--- Collected {len(all_items)} total items from {len(collectors)} collectors ---\n")
    return all_items


def run_collection_for_tier(session: Session, tier: str) -> list[RawItemModel]:
    """Collect from a specific tier's sources only.

    Args:
        session: Database session.
        tier: One of "hot", "warm", "cold".

    Returns:
        List of collected raw items.
    """
    tiers = build_collectors_by_tier()
    collectors = tiers.get(tier, [])
    if not collectors:
        logger.info(f"No collectors for tier '{tier}'")
        return []

    from concurrent.futures import ThreadPoolExecutor, TimeoutError as _FutureTimeout, as_completed

    all_items: list[RawItemModel] = []
    deadline = collection_deadline_seconds(tier)
    pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix=f"collect-{tier}")
    futures = {pool.submit(_run_single_collector, c): c for c in collectors}
    try:
        for future in as_completed(futures, timeout=deadline):
            all_items.extend(future.result())
    except _FutureTimeout:
        # A collector that ignores its own timeouts must not hold the tier: abandon it (its thread may
        # linger until the call returns), record it as failed, and continue with what was collected.
        stragglers = [futures[f] for f in futures if not f.done()]
        _record_abandoned(stragglers, tier, deadline)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    logger.info(f"[{tier}] Collected {len(all_items)} items from {len(collectors)} sources")
    return all_items


def collection_deadline_seconds(tier: str) -> float:
    """Wall-clock limit for one tier's collection phase: the tier's own interval (a run never holds its
    next tick), unless ``tiers.collection_deadline_seconds`` sets one for the tier."""
    tiers = load_sources_config().tiers
    explicit = (getattr(tiers, "collection_deadline_seconds", None) or {}).get(tier)
    return float(explicit or getattr(tiers, f"{tier}_interval_seconds", 600))


def _record_abandoned(stragglers: list, tier: str, deadline: float) -> None:
    from osint_monitor.collectors import status as collector_status
    for c in stragglers:
        msg = f"abandoned: still running after the {tier} tier collection deadline ({deadline:.0f}s)"
        logger.error("Collector %s %s", c.name, msg)
        entry = collector_status.record(
            c.name, 0, [], msg, deadline, key=getattr(c, "health_key", None) or c.name,
            collector_type=type(c).__name__, source_type=getattr(c, "source_type", None), tier=tier,
            endpoint=getattr(c, "url", None), http_status=None, fallback_used=bool(getattr(c, "fallback_used", False)),
            new_items=0)
        collector_status.log_run(entry)


def process_new_items(session: Session, raw_items: list[RawItemModel]) -> dict:
    """Process raw items through dedup + NLP + entity resolution + claims.

    This is the delta processing stage — it only works on the items passed in.
    Thread-safe: acquires _processing_lock to prevent concurrent NLP runs.

    Returns:
        Stats dict with new_items, duplicates, entities_extracted counts.
    """
    stats = {
        "new_items": 0,
        "duplicates": 0,
        "entities_extracted": 0,
    }

    if not raw_items:
        return stats

    with _processing_lock:
        deduplicator = Deduplicator(session)
        resolver = EntityResolver(session)
        resolver.seed_from_config()

        lock_failures = 0
        # new items after dedup per collector run (collectors.status "silent"); items without a collector key
        # (API ingest, replays) are not counted
        new_by_collector: dict[str, int] = {}
        for raw_item in raw_items:
            key = getattr(raw_item, "_collector_key", None)
            if key:
                new_by_collector.setdefault(key, 0)
            for attempt in range(LOCK_RETRIES + 1):
                savepoint = session.begin_nested()
                try:
                    before = stats["new_items"]
                    _process_single_item(session, raw_item, deduplicator, resolver, stats)
                    savepoint.commit()
                    if key and stats["new_items"] > before:
                        new_by_collector[key] += 1
                    break
                except SpacyModelMissing:
                    savepoint.rollback()
                    session.rollback()
                    raise          # setup problem, not a bad item: stop with the install instruction
                except Exception as e:
                    savepoint.rollback()
                    if is_lock_error(e) and attempt < LOCK_RETRIES:
                        time.sleep(LOCK_BACKOFF_SECONDS * 2 ** attempt)
                        continue       # transient: the same item again, nothing half-written
                    if is_lock_error(e):
                        lock_failures += 1
                    logger.error(f"Failed to process: {raw_item.title[:60]}: {e}")
                    break

        _commit_with_retry(session)
        if new_by_collector:
            from osint_monitor.collectors import status as collector_status
            collector_status.record_new_items(new_by_collector)
        if lock_failures:
            logger.error(f"{lock_failures} items not stored: the database stayed locked after {LOCK_RETRIES} "
                         f"retries. They are collected again while they remain in their feeds.")
        stats["lock_failures"] = lock_failures

    return stats


def _commit_with_retry(session: Session) -> None:
    for attempt in range(LOCK_RETRIES + 1):
        try:
            session.commit()
            return
        except Exception as e:
            if not is_lock_error(e) or attempt == LOCK_RETRIES:
                raise
            time.sleep(LOCK_BACKOFF_SECONDS * 2 ** attempt)


def run_post_processing(session: Session, quiet: bool = False, offline: bool = False) -> dict:
    """Run clustering, enrichment, geocoding, corroboration, situations, I&W, and fusion.

    This runs on all recent data and is designed to be called after any tier
    produces new items. A failing stage is logged, rolled back and recorded in
    ``stats["stages"]``; later stages still run.

    Args:
        session: Database session.
        quiet: If True, suppress print output (for daemon tier jobs).
        offline: If True, skip the stages that call external services
            (full-text fetching, Nominatim geocoding). Used by the smoke test.

    Returns:
        Stats dict; ``stats["stages"]`` maps stage name -> "ok" | "skipped (...)" | "failed: ...".
    """
    stats: dict = {}
    stages: dict[str, str] = {}
    stats["stages"] = stages
    seconds: dict[str, float] = {}               # wall-clock seconds per stage, retries included
    stats["stage_seconds"] = seconds

    def _print(msg: str):
        if not quiet:
            print(msg)

    def _stage(name: str, fn, network: bool = False) -> None:
        started = time.perf_counter()
        try:
            _run_stage(name, fn, network)
        finally:
            seconds[name] = round(time.perf_counter() - started, 1)

    def _run_stage(name: str, fn, network: bool) -> None:
        if network and offline:
            stages[name] = "skipped (offline)"
            return
        for attempt in range(LOCK_RETRIES + 1):
            try:
                fn()
                stages[name] = "ok" if attempt == 0 else f"ok (after {attempt} lock retries)"
                return
            except Exception as e:
                session.rollback()          # stages are idempotent: a retry recomputes from committed state
                if is_lock_error(e) and attempt < LOCK_RETRIES:
                    logger.warning(f"Pipeline stage '{name}': database locked, retry {attempt + 1}/{LOCK_RETRIES}")
                    time.sleep(LOCK_BACKOFF_SECONDS * 2 ** attempt)
                    continue
                stages[name] = f"failed: {type(e).__name__}: {e}"
                logger.error(f"Pipeline stage '{name}' failed: {e}", exc_info=True)
                _print(f"  !! {name} failed: {e}")
                return

    # 1. Clustering
    _print("--- Clustering events ---")

    def _clustering():
        from osint_monitor.processors.clustering import cluster_recent_items, persist_clusters
        clusters = cluster_recent_items(session)
        stats["clusters_found"] = len(clusters)
        stats["structured_clusters"] = sum(1 for c in clusters if c.get("kind") == "structured")
        if clusters:
            decisions: list = []
            created = persist_clusters(session, clusters, decisions)
            stats["events_created"] = created
            held = [r for d in decisions for r in d.held.values()]
            stats["identity"] = {
                "created": created,
                "extended": sum(1 for d in decisions if d.added and not d.created),
                "items_added": sum(len(d.added) for d in decisions),
                "held_single_source": sum(1 for r in held if r.startswith("single-source")),
                "held_unlinked": sum(1 for r in held if not r.startswith("single-source")),
            }
            _print(f"  {len(clusters)} clusters: {created} new Developments, {stats['identity']['extended']} extended; "
                   f"{stats['identity']['held_single_source']} items held as single-source, "
                   f"{stats['identity']['held_unlinked']} not linked to a Development")
        else:
            _print("  No clusters formed")
    _stage("clustering", _clustering)

    # 1b. Principal actors (who takes part vs who is merely mentioned)
    _print("--- Identifying principal actors ---")

    def _principals():
        from osint_monitor.processors.principals import mark_principal_actors
        p = mark_principal_actors(session)
        stats["principals"] = p
        _print(f"  {p['with_principals']} of {p['events']} recent events have principal actors")
    _stage("principals", _principals)

    # 2. Full-text enrichment
    _print("--- Enriching full text ---")

    def _fulltext():
        from osint_monitor.processors.fulltext import enrich_recent_items
        ft_stats = enrich_recent_items(session, hours_back=24, max_items=30)
        stats["enriched"] = ft_stats.get("enriched", 0) if isinstance(ft_stats, dict) else 0
        _print(f"  Enriched {stats['enriched']} items")
    _stage("fulltext", _fulltext, network=True)

    # 2b. Development classification
    _print("--- Classifying developments ---")

    def _classification():
        from osint_monitor.processors.development import classify_events
        c = classify_events(session)
        stats["classification"] = c
        _print(f"  {c['classified']} of {c['candidates']} changed events classified with {c['classifier']}"
               f" ({c['failed']} failed, {c['fallback']} fell back to rules, {c['unknown_type']} type unknown)")
    _stage("classification", _classification)

    # 3. Relation extraction
    _print("--- Extracting relations ---")

    def _relations():
        from osint_monitor.processors.relations import extract_relations, persist_relations
        rel_count = 0
        recent_items = (
            session.query(RawItem)
            .order_by(RawItem.fetched_at.desc())
            .limit(50)
            .all()
        )
        for item in recent_items:
            text = f"{item.title} {item.content or ''}"
            entity_names = [ie.entity.canonical_name for ie in item.item_entities if ie.entity]
            relations = extract_relations(text, entities=entity_names)
            if relations:
                persist_relations(session, item.id, relations)
                rel_count += len(relations)
        session.commit()
        stats["relations"] = rel_count
        _print(f"  Extracted {rel_count} relations")
    _stage("relations", _relations)

    # 4. Geocoding
    _print("--- Geocoding events ---")

    def _geocoding():
        from osint_monitor.processors.geocoding import geocode_all_events
        geocoded = geocode_all_events(session)
        stats["geocoded"] = geocoded
        _print(f"  Geocoded {geocoded} events")
    _stage("geocoding", _geocoding, network=True)

    # 5. Corroboration scoring
    _print("--- Scoring corroboration ---")

    def _corroboration():
        from osint_monitor.processors.corroboration import score_events
        events = session.query(Event).all()
        scores = score_events(session, [ev.id for ev in events])   # config read once, queries batched; same scores
        failed = 0
        for ev in events:
            try:
                sc = scores[ev.id]
                if isinstance(sc, Exception):
                    raise sc
                ev.source_count = sc.get("independent_sources", 0)
                ev.admiralty_rating = sc.get("admiralty_rating")
                ev.corroboration_level = sc.get("corroboration_level", "UNVERIFIED")
                ev.has_contradictions = sc.get("has_contradictions", False)
                ev.confidence_class = sc.get("confidence_class")
            except Exception as e:
                failed += 1
                logger.warning(f"Corroboration failed for event {ev.id}: {e}")
                ev.corroboration_level = "UNVERIFIED"
        session.commit()
        if failed and failed == len(events):
            raise RuntimeError(f"corroboration failed for all {failed} events")
        _print(f"  Corroboration cached on {len(events)} events")
    _stage("corroboration", _corroboration)

    # 4b. Development summaries (grounded in each development's own evidence; no network unless
    # OSINT_SUMMARY_BACKEND=llm)
    def _summaries():
        from osint_monitor.processors.summaries import summarize_events
        stats["summaries"] = summarize_events(session)
    _stage("summaries", _summaries)

    # 5a. Ranking (deterministic editorial policy; the score is a sort key only)
    _print("--- Ranking developments ---")

    def _ranking():
        from osint_monitor.processors.development import rank_events
        r = rank_events(session)
        stats["ranking"] = r
        _print(f"  {r['ranked']} recent events ranked ({r['unclassified_ranked']} unclassified)")
    _stage("ranking", _ranking)

    # 5b. Situation grouping
    _print("--- Grouping developments into situations ---")

    def _situations():
        from osint_monitor.processors.situations import assign_situations, get_grouper
        assignments = assign_situations(session, get_grouper())
        assigned = [a for a in assignments if a.slug]
        stats["situations_assigned"] = len(assigned)
        stats["situations_created"] = len({a.slug for a in assigned if a.created})
        _print(f"  {len(assigned)} of {len(assignments)} new developments assigned, "
               f"{stats['situations_created']} situations created")
    _stage("situations", _situations)

    # 6. Indicators & Warnings
    _print("--- Evaluating I&W indicators ---")

    def _indicators():
        from osint_monitor.analysis.indicators import evaluate_indicators
        iw_results = evaluate_indicators(session, hours_back=24)
        for scenario in iw_results:
            if scenario.get("status") in ("ELEVATED", "WARNING"):
                key = scenario.get("scenario_key", scenario.get("scenario", "?"))
                score = scenario.get("threat_score", scenario.get("score", 0))
                _print(f"  [{scenario['status']}] {key}: {score:.0%}")
        stats["iw_elevated"] = sum(1 for s in iw_results if s.get("status") in ("ELEVATED", "WARNING"))
    _stage("indicators", _indicators)

    # 7. Cross-modal signal fusion
    _print("--- Cross-modal signal fusion ---")

    def _fusion():
        from osint_monitor.analysis.fusion import fuse_signals, detect_signal_gaps
        correlations = fuse_signals(session, hours_back=24)
        gaps = detect_signal_gaps(session, hours_back=24)
        stats["fusion_correlations"] = len(correlations)
        stats["signal_gaps"] = sum(1 for g in gaps if not g.get("operational"))
        stats["collection_outages"] = sum(1 for g in gaps if g.get("operational"))
        for corr in correlations[:5]:
            _print(f"  [{corr['confidence']:.0%}] {corr['pattern']}: {', '.join(corr['modalities_matched'])} ({corr['time_bucket']})")
        for gap in gaps:
            _print(f"  [GAP] {gap['description'][:100]}")
    _stage("fusion", _fusion)

    failed = [name for name, status in stages.items() if status.startswith("failed")]
    if failed:
        logger.error(f"Post-processing finished with failed stages: {', '.join(failed)}")
    return stats


def run_tier(tier: str, db_url: str | None = None, quiet: bool = False) -> dict:
    """Run a single tier: collect -> process deltas -> post-process if new items.

    This is the main entry point for the tiered scheduler.

    Args:
        tier: One of "hot", "warm", "cold".
        db_url: Optional database URL override.
        quiet: If True, suppress print output.

    Returns:
        Stats dict.
    """
    from osint_monitor.core.runs import finish_run, start_run

    init_db(db_url)
    session = get_session(db_url)

    timing: dict[str, float] = {}

    def _record_timing(proc_stats: dict) -> None:
        # stored with the run under the reserved stage key "_seconds": phases (collection, lock_wait, db_write,
        # post_processing) and, when post-processing ran, each of its stages
        proc_stats.setdefault("stages", {})["_seconds"] = {**timing, **proc_stats.pop("stage_seconds", {})}
        logger.info(f"[{tier}] timing: " + ", ".join(f"{k} {v:.0f}s" for k, v in timing.items()))

    try:
        # 1. Collect this tier (concurrently with other tiers: network-bound)
        started = datetime.utcnow()
        t = time.perf_counter()
        raw_items = run_collection_for_tier(session, tier)
        timing["collection"] = round(time.perf_counter() - t, 1)

        # 2-3. Write phase, one tier at a time: process new items, then post-process. The run row is
        # written here, under the lock, so run bookkeeping never races another tier's writes.
        t = time.perf_counter()
        with DB_WRITE_LOCK:
            timing["lock_wait"] = round(time.perf_counter() - t, 1)      # another tier's write phase
            run, token = start_run(session, "tier", tier=tier, started_at=started)
            proc_stats: dict = {}
            try:
                t = time.perf_counter()
                proc_stats = process_new_items(session, raw_items)
                timing["db_write"] = round(time.perf_counter() - t, 1)
                if proc_stats.get("new_items", 0) > 0:
                    t = time.perf_counter()
                    post_stats = run_post_processing(session, quiet=quiet)
                    timing["post_processing"] = round(time.perf_counter() - t, 1)
                    proc_stats.update(post_stats)
                    logger.info(f"[{tier}] {proc_stats['new_items']} new items processed, post-processing complete")
                else:
                    logger.info(f"[{tier}] No new items, skipping post-processing")
            except Exception as e:
                session.rollback()
                _record_timing(proc_stats)
                finish_run(session, run, token, proc_stats, items_collected=len(raw_items), error=e)
                raise
            _record_timing(proc_stats)
            finish_run(session, run, token, proc_stats, items_collected=len(raw_items))

        return proc_stats

    except Exception as e:
        session.rollback()
        logger.error(f"[{tier}] Pipeline error: {e}")
        raise
    finally:
        session.close()


def run_pipeline(db_url: str | None = None) -> dict:
    """Run the full processing pipeline (all tiers, all stages).

    This is the backward-compatible entry point used by `python main.py collect`.
    """
    init_db(db_url)
    session = get_session(db_url)

    stats = {
        "collected": 0,
        "new_items": 0,
        "duplicates": 0,
        "entities_extracted": 0,
        "events_created": 0,
    }

    failures: list[str] = []
    stats["collector_failures"] = failures
    try:
        # 1. Collect all tiers at once (same as before)
        started = datetime.utcnow()
        raw_items = run_collection(session, failures)
        stats["collected"] = len(raw_items)

        if not raw_items:
            print("No items collected.")
            _print_failures(failures)
            return stats

        from osint_monitor.core.runs import finish_run, start_run
        run, token = start_run(session, "oneshot", started_at=started)
        try:
            # 2. Process all items
            proc_stats = process_new_items(session, raw_items)
            stats.update(proc_stats)

            # 3. Post-processing
            post_stats = run_post_processing(session)
            stats.update(post_stats)
        except Exception as e:
            session.rollback()
            finish_run(session, run, token, stats, items_collected=len(raw_items), error=e)
            raise
        finish_run(session, run, token, stats, items_collected=len(raw_items))

        print(f"\n--- Pipeline complete ---")
        print(f"  Collected: {stats['collected']}")
        print(f"  New items: {stats['new_items']}")
        print(f"  Duplicates: {stats['duplicates']}")
        print(f"  Entities: {stats['entities_extracted']}")
        print(f"  Clusters found: {stats.get('clusters_found', 0)} "
              f"({stats.get('structured_clusters', 0)} from sensor/record feeds; "
              f"new events: {stats.get('events_created', 0)})")
        print(f"  Geocoded: {stats.get('geocoded', 0)}")
        print(f"  I&W elevated: {stats.get('iw_elevated', 0)}")
        print(f"  Fusion correlations: {stats.get('fusion_correlations', 0)}")
        print(f"  Signal gaps: {stats.get('signal_gaps', 0)}")
        principals = stats.get("principals") or {}
        classification = stats.get("classification") or {}
        print(f"  Principal actors: {principals.get('with_principals', 0)} of {principals.get('events', 0)} "
              f"recent events")
        print(f"  Classified: {classification.get('classified', 0)} of {classification.get('candidates', 0)} "
              f"changed events ({classification.get('failed', 0)} failed)")
        print(f"  Ranked: {(stats.get('ranking') or {}).get('ranked', 0)}")
        print(f"  Situation assignments: {stats.get('situations_assigned', 0)} "
              f"({stats.get('situations_created', 0)} new situations)")
        print("  Stages:")
        for name, status in stats["stages"].items():
            print(f"    {name:<14} {status}")
        _print_failures(failures)

    except Exception as e:
        session.rollback()
        logger.error(f"Pipeline error: {e}")
        raise
    finally:
        session.close()

    return stats


def _print_failures(failures: list[str]) -> None:
    if failures:
        print(f"  Failed collectors ({len(failures)}):")
        for f in sorted(failures):
            print(f"    {f[:160]}")


def _process_single_item(
    session: Session,
    raw_item: RawItemModel,
    deduplicator: Deduplicator,
    resolver: EntityResolver,
    stats: dict,
):
    """Process a single item through the pipeline."""
    # Dedup
    dedup_result = deduplicator.deduplicate(raw_item)

    if dedup_result["is_duplicate"]:
        stats["duplicates"] += 1
        return

    # Ensure source exists
    source = ensure_source(
        session,
        raw_item.source_name,
        raw_item.source_type,
        raw_item.url,
    )

    # Check if (source_id, external_id) already exists in DB — catches duplicates
    # that pass content-hash/semantic dedup but have the same external_id
    if raw_item.external_id and raw_item.external_id.strip():
        existing = (
            session.query(RawItem.id)
            .filter_by(source_id=source.id, external_id=raw_item.external_id)
            .first()
        )
        if existing:
            stats["duplicates"] += 1
            return

    # Store raw item
    embedding = dedup_result.get("embedding")
    db_item = RawItem(
        source_id=source.id,
        external_id=raw_item.external_id,
        title=raw_item.title,
        content=raw_item.content,
        url=raw_item.url,
        published_at=raw_item.published_at,
        fetched_at=raw_item.fetched_at,
        content_hash=dedup_result["content_hash"],
        embedding=embedding_to_blob(embedding) if embedding is not None else None,
        ingested_run_id=current_run_id(),
    )
    session.add(db_item)
    session.flush()
    stats["new_items"] += 1

    # Language: Italian / Spanish items are parsed by their own NER model (never translated); other
    # scripts are translated to English for NER when a translator is available
    from osint_monitor.processors.language import item_language
    source_name = raw_item.source_name
    lang = item_language(source_name, f"{raw_item.title} {raw_item.content or ''}")
    if lang not in ("en", "it", "es"):
        try:
            from osint_monitor.processors.language import process_multilingual_item
            raw_item = process_multilingual_item(raw_item)
            lang = "en"
        except Exception:
            pass  # continue with original language (no trusted NER model: no entities)

    # NLP: Extract entities
    from osint_monitor.processors.nlp import ner_text
    text = ner_text(raw_item.title, raw_item.content)       # headline and body as separate sentences
    extracted = []
    try:
        extracted = extract_entities(text, lang)
        from osint_monitor.processors.institutions import item_qualifiers
        context = item_qualifiers([(e.text, e.entity_type.value) for e in extracted], source_name)
        seen_entity_roles: set[tuple[int, str]] = set()
        for ext_entity in extracted:
            entity = resolver.resolve(ext_entity, context)
            key = (entity.id, ext_entity.role.value)
            if key in seen_entity_roles:
                continue  # skip duplicate entity+role per item
            seen_entity_roles.add(key)
            session.add(ItemEntity(
                item_id=db_item.id,
                entity_id=entity.id,
                role=ext_entity.role.value,
                confidence=ext_entity.confidence,
                span_text=ext_entity.text,
                resolution_method=resolver.last_method,
                resolution_evidence=(resolver.last_evidence or "")[:500] or None,
            ))
            stats["entities_extracted"] += 1
        session.flush()
    except Exception as e:
        logger.error(f"NLP failed for item '{raw_item.title[:50]}': {e}")
        raise  # let the savepoint handle rollback

    # Claim extraction
    try:
        from osint_monitor.processors.stance import extract_and_classify_claims
        extract_and_classify_claims(session, db_item.id)
    except Exception as e:
        logger.debug(f"Claim extraction failed for item {db_item.id}: {e}")

    # Scoring
    try:
        scores = compute_composite_severity(
            text, extracted,
            raw_item.source_name,
        )
        # Store severity in event linking later
    except Exception as e:
        logger.debug(f"Scoring failed: {e}")

    # Link near-duplicates from different sources to same event
    if dedup_result["duplicate_type"] == "near_different_source":
        existing_item = dedup_result["existing_item"]
        # Find or create event for the existing item
        existing_event_item = (
            session.query(EventItem)
            .filter_by(item_id=existing_item.id)
            .first()
        )
        if existing_event_item:
            session.add(EventItem(
                added_at=datetime.utcnow(),
                added_run_id=current_run_id(),
                event_id=existing_event_item.event_id,
                item_id=db_item.id,
                similarity_score=dedup_result["similarity"],
            ))
