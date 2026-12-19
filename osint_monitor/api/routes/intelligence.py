"""Intelligence analysis API routes.

Every route uses lazy imports so the server starts even if optional
heavy dependencies (sentence-transformers, spaCy, etc.) are missing.
Errors are surfaced as JSON rather than 500s.
"""

from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from osint_monitor.core.database import get_session

router = APIRouter()


# ---------------------------------------------------------------------------
# STIX export
# ---------------------------------------------------------------------------

@router.get("/stix/events/{event_id}")
def export_event_stix(event_id: int):
    """Export a single event as a STIX 2.1 bundle."""
    from osint_monitor.analysis.stix_export import event_to_stix_bundle
    session = get_session()
    try:
        bundle = event_to_stix_bundle(session, event_id)
        return JSONResponse(content=bundle, media_type="application/stix+json;version=2.1")
    finally:
        session.close()


@router.get("/stix/export")
def export_all_stix(hours_back: int = Query(default=24, ge=1, le=720)):
    """Export all recent events as a STIX 2.1 bundle."""
    from osint_monitor.analysis.stix_export import export_all_events_stix
    session = get_session()
    try:
        bundle = export_all_events_stix(session, hours_back=hours_back)
        return JSONResponse(content=bundle, media_type="application/stix+json;version=2.1")
    finally:
        session.close()


# ---------------------------------------------------------------------------
# Corroboration (Admiralty/NATO)
# ---------------------------------------------------------------------------

@router.get("/corroboration/{event_id}")
def get_corroboration(event_id: int):
    """Get Admiralty/NATO corroboration score for an event."""
    from osint_monitor.processors.corroboration import compute_corroboration_score
    session = get_session()
    try:
        return compute_corroboration_score(session, event_id)
    finally:
        session.close()


@router.get("/corroboration/{event_id}/disagreements")
def get_disagreements(event_id: int):
    """Detect source disagreements within an event."""
    from osint_monitor.processors.corroboration import detect_source_disagreement
    session = get_session()
    try:
        return {"disagreements": detect_source_disagreement(session, event_id)}
    finally:
        session.close()


# ---------------------------------------------------------------------------
# Indicators & Warnings
# ---------------------------------------------------------------------------

@router.get("/indicators")
def get_indicators(
    hours_back: int = Query(default=24, ge=1, le=720),
    use_llm: bool = Query(default=False, description="Use LLM scoring instead of keyword matching"),
):
    """Evaluate all I&W indicator scenarios. Set use_llm=true for LLM-scored evaluation."""
    session = get_session()
    try:
        if use_llm:
            from osint_monitor.analysis.indicators import evaluate_indicators_llm
            return {"scenarios": evaluate_indicators_llm(session, hours_back=hours_back), "scoring_method": "llm"}
        else:
            from osint_monitor.analysis.indicators import evaluate_indicators
            return {"scenarios": evaluate_indicators(session, hours_back=hours_back), "scoring_method": "keyword"}
    finally:
        session.close()



# ---------------------------------------------------------------------------
# Temporal intelligence
# ---------------------------------------------------------------------------

@router.get("/timeline/event/{event_id}")
def get_event_timeline(event_id: int):
    """Get temporal timeline for an event."""
    from osint_monitor.analysis.temporal import build_event_timeline
    session = get_session()
    try:
        return {"timeline": build_event_timeline(session, event_id)}
    finally:
        session.close()


@router.get("/propagation/{event_id}")
def get_propagation(event_id: int):
    """Detect how a story propagated across sources."""
    from osint_monitor.analysis.temporal import detect_narrative_propagation
    session = get_session()
    try:
        return detect_narrative_propagation(session, event_id)
    finally:
        session.close()


# ---------------------------------------------------------------------------
# ADS-B
# ---------------------------------------------------------------------------

@router.get("/adsb/{region}")
def get_adsb(region: str):
    """Get current military ADS-B tracks for a region."""
    from osint_monitor.collectors.adsb import ADSBCollector
    collector = ADSBCollector(region_name=region)
    items = collector.collect()
    return {
        "region": region,
        "aircraft_count": len(items),
        "tracks": [{"title": i.title, "content": i.content, "url": i.url} for i in items],
    }


# ---------------------------------------------------------------------------
# Stance detection
# ---------------------------------------------------------------------------

@router.get("/stance/{event_id}")
def detect_stance(event_id: int):
    """Detect claim-level stance (agree/disagree) across sources in an event."""
    from osint_monitor.processors.stance import detect_source_stance
    session = get_session()
    try:
        return {"stances": detect_source_stance(session, event_id)}
    finally:
        session.close()
