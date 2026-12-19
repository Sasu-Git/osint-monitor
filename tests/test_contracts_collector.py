"""USAspending DoD contract-award collector (collectors/contracts.py). Offline: the payloads in
tests/fixtures/contracts/ are trimmed real api.usaspending.gov responses (probed 2026-12-19)."""

import json
from datetime import date
from pathlib import Path

import pytest

from osint_monitor.collectors import inventory as inv
from osint_monitor.collectors.contracts import (
    AWARD_PAGE_URL, AWARD_URL, SEARCH_URL, USAspendingDoDCollector, format_amount,
)
from osint_monitor.core.config import USAspendingDoDConfig, load_sources_config

FIXTURES = Path(__file__).parent / "fixtures" / "contracts"
TODAY = date(2026, 12, 17)                  # initial 120-day window starts 2026-08-19

FMS_P8A = "CONT_AWD_N0001926F1156_9700_N0001926D1007_9700"          # P-8A kits "FOREIGN MILITARY SALES (FMS)", funding A
FMS_BY_FUNDING = "CONT_AWD_FA863826CB005_9700_-NONE-_-NONE-"         # "EGYPT HOS 747-8I INTEGRATION": FMS only in foreign_funding
FMS_BY_TEXT = "CONT_AWD_W91CRB26FA362_9700_FA857620D0001_9700"      # "FOREIGN MILITARY SALES CASE GY-B-XBT"
CANADA_PLACE = "CONT_AWD_N6247026C0008_9700_-NONE-_-NONE-"          # "NEWFOUNDLAND, CANADA", place CAN
JAPAN_NAMED = "CONT_AWD_N4008426F4262_9700_N4008421D0077_9700"      # Okinawa pier, "JAPAN"
NEW_MEXICO = "CONT_AWD_W50S8G26CA003_9700_-NONE-_-NONE-"            # Kirtland AFB, New Mexico: not Mexico
DOMESTIC = "CONT_AWD_N6945026C0017_9700_-NONE-_-NONE-"              # no focus actor, not FMS


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class Resp:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    """Serves search pages by page number and award details by id; records every request."""

    def __init__(self, pages, details):
        self.pages, self.details = pages, details
        self.headers = {}
        self.posts, self.gets = [], []

    def post(self, url, json=None, timeout=None):
        assert url == SEARCH_URL and timeout
        self.posts.append(json)
        page, window = json["page"], json["filters"]["time_period"][0]
        if page > len(self.pages):
            return Resp({"results": [], "page_metadata": {}})
        payload = dict(self.pages[page - 1])          # like the API, only awards dated inside the window
        payload["results"] = [r for r in payload["results"]
                              if window["start_date"] <= r["Base Obligation Date"] <= window["end_date"]]
        return Resp(payload)

    def get(self, url, timeout=None):
        assert timeout
        self.gets.append(url)
        gid = url.rstrip("/").rsplit("/", 1)[1]
        return Resp(self.details[gid]) if gid in self.details else Resp({"detail": "not found"}, 404)


def config(tmp_path, **overrides):
    base = load_sources_config().contracts.usaspending_dod.model_dump()
    base.update(state_path=str(tmp_path / "state.json"), **overrides)
    return USAspendingDoDConfig(**base)


def collector(tmp_path, pages=None, details=None, **overrides):
    session = FakeSession(pages if pages is not None else [load("search_page1.json"), load("search_page2.json")],
                          details if details is not None else load("award_details.json"))
    return USAspendingDoDCollector(config=config(tmp_path, **overrides), session=session, today=TODAY), session


# --- parsing --------------------------------------------------------------------------------------

def test_an_award_becomes_one_item_with_its_structured_fields(tmp_path):
    c, _ = collector(tmp_path)
    items = {i.external_id: i for i in c.collect()}
    it = items[FMS_P8A]
    assert it.title == "DoD award: THE BOEING COMPANY $53.62M (Department of the Navy)"
    assert it.source_type == "contracts" and it.source_name == "USAspending DoD Contracts"
    assert it.url == AWARD_PAGE_URL.format(gid=FMS_P8A)
    assert it.published_at.date() == date(2026, 8, 20)
    for line in ("Award ID: N0001926F1156", "Action date: 2026-08-20", "Place of performance: TUKWILA, WA, UNITED STATES",
                 "Program: P-8A", "Foreign military sale: yes, country not stated",
                 f"USAspending: https://www.usaspending.gov/award/{FMS_P8A}"):
        assert line in it.content
    assert it.content.startswith("FIXED PRICE WITH ECONOMIC PRICE ADJUSTMENT")


def test_amounts_are_human_readable():
    assert [format_amount(a) for a in (7_500_000, 53_618_097.14, 1_608_971_605, None)] == [
        "$7.5M", "$53.62M", "$1.61B", "$?"]


def test_the_search_asks_for_dod_contracts_above_the_threshold_in_ascending_date_order(tmp_path):
    c, s = collector(tmp_path)
    c.collect()
    body = s.posts[0]
    f = body["filters"]
    assert f["agencies"] == [{"type": "awarding", "tier": "toptier", "name": "Department of Defense"}]
    assert f["award_type_codes"] == ["A", "B", "C", "D"] and f["award_amounts"] == [{"lower_bound": 7500000}]
    assert f["time_period"] == [{"start_date": "2026-08-19", "end_date": "2026-12-17", "date_type": "new_awards_only"}]
    assert (body["sort"], body["order"]) == ("Base Obligation Date", "asc")
    assert s.headers["User-Agent"] == "osint-monitor/1.0"


# --- focus filter ---------------------------------------------------------------------------------

def test_focus_filter_keeps_fms_and_focus_actors_and_drops_the_rest(tmp_path):
    c, _ = collector(tmp_path)
    items = {i.external_id: i for i in c.collect()}
    assert set(items) == {FMS_P8A, FMS_BY_FUNDING, FMS_BY_TEXT, CANADA_PLACE, JAPAN_NAMED}
    assert NEW_MEXICO not in items and DOMESTIC not in items
    assert "Focus actors: Canada (named)" in items[CANADA_PLACE].content      # named wins over place
    assert c.matcher.match("8512367097!TURBINE FUEL,AVIATION", "KOR") == [("South Korea", "place of performance")]
    assert "Focus actors: Japan (named)" in items[JAPAN_NAMED].content
    assert "Foreign military sale: yes" in items[FMS_BY_TEXT].content


def test_fms_is_read_from_foreign_funding_even_when_the_text_does_not_say_so(tmp_path):
    c, _ = collector(tmp_path)
    detail = load("award_details.json")[FMS_BY_FUNDING]
    row = next(r for r in load("search_page1.json")["results"] if r["generated_internal_id"] == FMS_BY_FUNDING)
    assert "FMS" not in row["Description"] and "FOREIGN MILITARY" not in row["Description"]
    assert c.assess(c.parse(row, detail))["fms"] is True
    assert c.assess(c.parse(row, None))["fms"] is False          # without the detail call only the text counts


def test_fms_country_comes_from_a_named_focus_actor(tmp_path):
    c, _ = collector(tmp_path)
    row = {"generated_internal_id": "x", "Award ID": "x", "Description": "FMS CASE FOR TAIWAN F-16 SPARES",
           "Place of Performance Country Code": "USA", "Base Obligation Date": "2026-09-01"}
    award = c.assess(c.parse(row, None))
    assert award["fms"] and award["fms_country"] == "Taiwan" and award["focus"] == [("Taiwan", "named")]


@pytest.mark.parametrize("text,expected", [
    ("REPAIR SHOPS, KIRTLAND AIR FORCE BASE, ALBUQUERQUE, NEW MEXICO", []),
    ("NAVAL AIR WEAPONS STATION CHINA LAKE RANGE SUPPORT", []),
    ("MISSILE DEFENSE SUPPORT, NORTH KOREA THREAT", ["North Korea"]),
    ("USFK CAMP HUMPHREYS, REPUBLIC OF KOREA", ["South Korea"]),
    ("UKRAINE SECURITY ASSISTANCE INITIATIVE (USAI) 155MM", ["Ukraine"]),
    ("RUSSIAN-MADE HELICOPTER SUSTAINMENT", ["Russia"]),
    ("BROKERAGE SERVICES", []),
])
def test_focus_terms_respect_word_boundaries_and_exclusions(tmp_path, text, expected):
    c, _ = collector(tmp_path)
    assert [a for a, _ in c.matcher.match(text, "USA")] == expected


def test_the_focus_list_lives_in_config(tmp_path):
    names = [a.name for a in load_sources_config().contracts.usaspending_dod.focus_actors]
    assert names == ["European Union", "Eurozone", "United States", "Japan", "Canada", "Mexico", "Venezuela", "China",
                     "Russia", "North Korea", "South Korea", "Taiwan", "Ukraine"]
    c, _ = collector(tmp_path, focus_actors=[])
    kept = {i.external_id for i in c.collect()}
    assert kept == {FMS_P8A, FMS_BY_FUNDING, FMS_BY_TEXT}          # no actors configured: FMS only


# --- dedup and incremental state ------------------------------------------------------------------

def test_an_award_repeated_across_pages_is_emitted_once_and_fetched_once(tmp_path):
    c, s = collector(tmp_path)
    items = c.collect()
    ids = [i.external_id for i in items]
    assert len(ids) == len(set(ids))
    assert len(s.gets) == len(set(s.gets))


def test_the_next_run_starts_at_the_watermark_less_the_overlap_and_skips_seen_awards(tmp_path):
    c, _ = collector(tmp_path)
    first = c.collect()
    state = json.loads((tmp_path / "state.json").read_text())
    assert state["watermark"] == "2026-09-17"
    c2, s2 = collector(tmp_path)
    assert c2.collect() == [] and s2.gets == []                   # same awards again: no detail call, no item
    assert s2.posts[0]["filters"]["time_period"][0]["start_date"] == "2026-09-03"   # 2026-09-17 - 14 days
    assert first


def test_external_id_is_the_generated_internal_id(tmp_path):
    c, _ = collector(tmp_path)
    for it in c.collect():
        assert it.external_id.startswith("CONT_AWD_") and it.url.endswith(it.external_id)


# --- bounds ---------------------------------------------------------------------------------------

def test_paging_stops_at_the_hard_page_cap(tmp_path):
    endless = load("search_page1.json")                            # hasNext is true on every page
    c, s = collector(tmp_path, pages=[endless] * 50, max_pages=3)
    c.collect()
    assert len(s.posts) == 3 and c.page_cap_hit


def test_detail_cap_holds_the_watermark_before_unevaluated_awards(tmp_path):
    c, s = collector(tmp_path, max_detail_calls=2)
    c.collect()
    assert len(s.gets) == 2
    state = json.loads((tmp_path / "state.json").read_text())
    page1 = load("search_page1.json")["results"]
    assert state["watermark"] == page1[1]["Base Obligation Date"] and len(state["seen"]) == 2


def test_a_failed_search_returns_nothing_and_keeps_the_state(tmp_path):
    class Down(FakeSession):
        def post(self, url, json=None, timeout=None):
            return Resp({}, 503)
    c = USAspendingDoDCollector(config=config(tmp_path), session=Down([], {}), today=TODAY)
    assert c.collect() == []
    assert json.loads((tmp_path / "state.json").read_text())["watermark"] is None


def test_a_failed_detail_call_falls_back_to_text_and_place(tmp_path):
    c, s = collector(tmp_path, details={})
    kept = {i.external_id for i in c.collect()}
    assert kept == {FMS_P8A, FMS_BY_TEXT, CANADA_PLACE, JAPAN_NAMED} and c.fallback_used   # Egypt FMS lost


# --- off by default -------------------------------------------------------------------------------

def test_disabled_by_default_and_not_built(monkeypatch):
    from osint_monitor.core import tiers
    from osint_monitor.processors.pipeline import build_collectors
    cfg = load_sources_config()
    assert cfg.contracts.enabled is False
    assert "USAspendingDoDCollector" not in {type(c).__name__ for c in build_collectors()}
    assert tiers.COLLECTOR_TIERS["USAspendingDoDCollector"] == "cold"
    ep = next(e for e in inv.configured_endpoints() if e.collector == "USAspendingDoDCollector")
    assert inv.gate_status(ep.gate, {}) == (False, "disabled in config/sources.yaml: contracts.enabled is false")


def test_enabled_in_config_it_is_built_in_the_cold_tier(monkeypatch):
    from osint_monitor.processors import pipeline
    cfg = load_sources_config()
    cfg.contracts.enabled = True
    monkeypatch.setattr(pipeline, "load_sources_config", lambda: cfg)
    built = [c for c in pipeline.build_collectors() if type(c).__name__ == "USAspendingDoDCollector"]
    assert len(built) == 1 and built[0].cfg is cfg.contracts.usaspending_dod
    tiers = pipeline.build_collectors_by_tier()
    assert any(type(c).__name__ == "USAspendingDoDCollector" for c in tiers["cold"])


def test_contracts_is_its_own_modality():
    from osint_monitor.analysis.fusion import classify_modality
    assert classify_modality("contracts") == "contracts"


def test_the_award_url_template_matches_the_api():
    assert AWARD_URL.format(gid="X") == "https://api.usaspending.gov/api/v2/awards/X/"
