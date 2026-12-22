"""tiers.disabled_collectors: off collectors are never built, an emptied tier gets no job, and status/post-deploy
checks report it as disabled instead of silent (owner ruling 2026-12-14, re-scope v2 option b+d)."""
import importlib.util
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from osint_monitor.core.config import load_sources_config
from osint_monitor.core.tiers import COLLECTOR_TIERS, active_tiers

HOT = {c for c, t in COLLECTOR_TIERS.items() if t == "hot"}
WARM_OFF = {"TravelAdvisoryCollector", "OONICollector", "FlightRouteMonitor", "SubmarineCableMonitor", "BGPMonitor",
            "NitterCollector"}


def test_config_turns_off_hot_tier_and_warm_non_news():
    off = set(load_sources_config().tiers.disabled_collectors)
    assert HOT <= off
    assert WARM_OFF <= off
    assert not {"RSSCollector", "GDELTCollector"} & off


def test_never_working_collectors_off():
    off = set(load_sources_config().tiers.disabled_collectors)
    assert {"XForYouCollector", "FinanceBridgeCollector", "CongressCollector", "WikipediaEditMonitor"} <= off
    lawfare = [f for f in load_sources_config().rss_feeds if f.name == "Lawfare"]
    assert lawfare and not lawfare[0].enabled


def test_active_tiers():
    assert active_tiers(set()) == {"hot", "warm", "cold"}
    assert active_tiers(HOT) == {"warm", "cold"}
    assert active_tiers(set(COLLECTOR_TIERS)) == {"cold"}   # unmapped collectors default to cold
    assert active_tiers() == {"warm", "cold"}


def test_scheduler_skips_emptied_tier(monkeypatch):
    from osint_monitor.core import scheduler
    monkeypatch.setattr(scheduler, "_active_scheduler", scheduler._active_scheduler)   # restored after the test
    monkeypatch.setattr(scheduler, "_intervals", dict(scheduler._intervals))
    sched = scheduler.create_scheduler()
    ids = {j.id for j in sched.get_jobs()}
    assert "tier_hot" not in ids and {"tier_warm", "tier_cold"} <= ids


def test_postdeploy_reports_disabled_tier_as_pass():
    spec = importlib.util.spec_from_file_location(
        "postdeploy_check", Path(__file__).resolve().parents[1] / "scripts" / "postdeploy_check.py")
    pc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pc)
    c = sqlite3.connect(":memory:")
    c.execute("create table pipeline_runs (tier text, started_at text, items_new int)")
    since = datetime(2026, 12, 14)
    res = {n.split()[0]: (n, ok) for n, ok, _ in pc.tier_cadence(c, since, since + timedelta(hours=3))}
    assert res["hot"][1] and "disabled" in res["hot"][0]
    assert res["warm"][1] is False      # still checked: no warm runs in 3 h fails


def test_status_marks_disabled_collectors():
    from osint_monitor.collectors.status import configured_collectors, health_report
    cfg = {c["collector_type"]: c["disabled"] for c in configured_collectors()}
    assert cfg.get("NitterCollector") is True
    now = datetime(2026, 12, 14, 12)
    old = (now - timedelta(days=3)).isoformat()
    data = {"DNSHealthMonitor:x": {"key": "DNSHealthMonitor:x", "name": "DNS", "collector_type": "DNSHealthMonitor",
                                   "tier": "hot", "last_success": old, "last_attempt": old, "state": "ok"}}
    rows = health_report(data, now, configured=[])["rows"]
    assert rows["DNSHealthMonitor:x"]["health"] == "disabled"


def test_postdeploy_ignores_stale_failures_of_disabled_collectors():
    spec = importlib.util.spec_from_file_location(
        "postdeploy_check", Path(__file__).resolve().parents[1] / "scripts" / "postdeploy_check.py")
    pc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pc)
    assert pc._turned_off("NitterCollector:someone", {"collector_type": "NitterCollector"})
    assert pc._turned_off("BGPMonitor", {"collector_type": "BGPMonitor"})
    assert not pc._turned_off("GDELTCollector", {"collector_type": "GDELTCollector"})


def test_acled_and_firms_need_credentials(monkeypatch):
    from osint_monitor.processors.pipeline import build_collectors
    for k in ("ACLED_EMAIL", "ACLED_PASSWORD", "NASA_FIRMS_KEY"):
        monkeypatch.delenv(k, raising=False)
    built = {type(c).__name__ for c in build_collectors()}
    assert "ACLEDCollector" not in built and "NASAFIRMSCollector" not in built
