"""DoD contract awards from USAspending.gov (public API, no key).

One item per award, kept only when it concerns a focus actor (config ``contracts.usaspending_dod.focus_actors``)
or is a foreign military sale (FMS). Findings behind the choices: docs/fusion/dod-contracts-usaspending.md.

DoD contract data reaches USAspending (via FPDS) about 90 days after the action date, so this source is
backfill and history, not a same-day signal. ``published_at`` is the award's base obligation (action) date.

Incremental: awards are searched in ascending date order from a watermark kept in a small JSON state file
(``state_path``), less ``overlap_days`` to catch late-published records. Award ids already evaluated inside
the overlap are remembered there too, so the overlap costs search pages, not award-detail calls.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

from osint_monitor.collectors.base import BaseCollector
from osint_monitor.core.models import RawItemModel

logger = logging.getLogger(__name__)

API_BASE = "https://api.usaspending.gov/api/v2"
SEARCH_URL = f"{API_BASE}/search/spending_by_award/"
AWARD_URL = API_BASE + "/awards/{gid}/"
AWARD_PAGE_URL = "https://www.usaspending.gov/award/{gid}"
USER_AGENT = "osint-monitor/1.0"

SEARCH_FIELDS = [
    "Award ID", "Recipient Name", "Award Amount", "Awarding Agency", "Awarding Sub Agency", "Description",
    "Start Date", "End Date", "Last Modified Date", "Base Obligation Date", "Place of Performance Country Code",
    "Place of Performance State Code", "recipient_location_country_name", "Contract Award Type",
    "generated_internal_id",
]
# the search date field each time_period date_type windows on (also the sort key and the watermark)
DATE_FIELD = {"new_awards_only": "Base Obligation Date", "action_date": "Base Obligation Date",
              "date_signed": "Base Obligation Date", "last_modified_date": "Last Modified Date"}

# FPDS foreign_funding: A = foreign funds FMS, B = foreign funds non-FMS, X = not applicable
FMS_FUNDING_CODE = "A"
FMS_TEXT = re.compile(r"\bFMS\b|\bFOREIGN MILITARY SALES?\b", re.IGNORECASE)


def _phrase(term: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", re.IGNORECASE)


class FocusMatcher:
    """Which focus actors an award concerns: a term in its description, or its place of performance."""

    def __init__(self, actors):
        self.actors = [(a.name, [_phrase(t) for t in a.terms], [_phrase(t) for t in a.not_terms],
                        {c.upper() for c in a.country_codes}) for a in actors]

    def match(self, text: str, pop_country: str | None) -> list[tuple[str, str]]:
        """[(actor, reason)] in config order; reason is 'named' or 'place of performance'."""
        out = []
        pop = (pop_country or "").upper()
        for name, terms, not_terms, codes in self.actors:
            t = text or ""
            for nt in not_terms:
                t = nt.sub(" ", t)
            if any(p.search(t) for p in terms):
                out.append((name, "named"))
            elif pop and pop in codes:
                out.append((name, "place of performance"))
        return out


def format_amount(amount: float | None) -> str:
    if amount is None:
        return "$?"
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(amount) >= div:
            return "$" + f"{amount / div:.2f}".rstrip("0").rstrip(".") + unit
    return f"${amount:,.0f}"


def _date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


class USAspendingDoDCollector(BaseCollector):
    """DoD contract awards (types A/B/C/D, amount >= threshold) naming a focus actor, plus every FMS award."""

    def __init__(self, config=None, session=None, today: date | None = None, **kwargs):
        from osint_monitor.core.config import BASE_DIR, USAspendingDoDConfig
        super().__init__(name="USAspending DoD Contracts", source_type="contracts", url=SEARCH_URL, **kwargs)
        self.cfg = config or USAspendingDoDConfig()
        self.date_field = DATE_FIELD.get(self.cfg.date_type)
        if self.date_field is None:
            raise ValueError(f"unsupported date_type {self.cfg.date_type!r}")
        self.matcher = FocusMatcher(self.cfg.focus_actors)
        self.http = session or requests.Session()
        self.http.headers.update({"User-Agent": USER_AGENT})
        path = Path(self.cfg.state_path)
        self.state_path = path if path.is_absolute() else BASE_DIR / path
        self._today = today
        self.pages_fetched = 0
        self.detail_calls = 0
        self.page_cap_hit = False

    # --- state ---------------------------------------------------------------------------------------

    def load_state(self) -> dict:
        try:
            with open(self.state_path, encoding="utf-8") as f:
                state = json.load(f)
            return {"watermark": state.get("watermark"), "seen": dict(state.get("seen") or {})}
        except FileNotFoundError:
            return {"watermark": None, "seen": {}}
        except (OSError, ValueError) as exc:
            self.record_error(f"state file unreadable, starting from the initial lookback: {exc}")
            return {"watermark": None, "seen": {}}

    def save_state(self, state: dict) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=1, sort_keys=True)
        tmp.replace(self.state_path)

    def window(self, watermark: str | None) -> tuple[date, date]:
        today = self._today or datetime.now(timezone.utc).date()
        wm = _date(watermark)
        start = (wm - timedelta(days=self.cfg.overlap_days)) if wm else today - timedelta(days=self.cfg.initial_lookback_days)
        return start, today

    # --- requests ------------------------------------------------------------------------------------

    def search_body(self, start: date, end: date, page: int) -> dict:
        return {
            "filters": {
                "agencies": [{"type": "awarding", "tier": "toptier", "name": self.cfg.awarding_toptier_agency}],
                "award_type_codes": list(self.cfg.award_type_codes),
                "award_amounts": [{"lower_bound": self.cfg.min_amount}],
                "time_period": [{"start_date": start.isoformat(), "end_date": end.isoformat(),
                                 "date_type": self.cfg.date_type}],
            },
            "fields": SEARCH_FIELDS, "page": page, "limit": self.cfg.page_size,
            "sort": self.date_field, "order": "asc", "subawards": False,
        }

    def fetch_page(self, start: date, end: date, page: int) -> dict:
        resp = self.http.post(SEARCH_URL, json=self.search_body(start, end, page), timeout=self.cfg.timeout_seconds)
        self.last_http_status = resp.status_code
        resp.raise_for_status()
        return resp.json()

    def fetch_detail(self, gid: str) -> dict | None:
        self.detail_calls += 1
        try:
            resp = self.http.get(AWARD_URL.format(gid=gid), timeout=self.cfg.timeout_seconds)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:   # the award is still judged on its text and place of performance
            logger.debug("award detail %s failed: %s", gid, exc)
            self.fallback_used = True
            return None

    # --- parsing -------------------------------------------------------------------------------------

    @staticmethod
    def parse(row: dict, detail: dict | None) -> dict[str, Any]:
        latest = (detail or {}).get("latest_transaction_contract_data") or {}
        pop = (detail or {}).get("place_of_performance") or {}
        description = (detail or {}).get("description") or row.get("Description") or ""
        funding = latest.get("foreign_funding")
        return {
            "gid": row.get("generated_internal_id"),
            "award_id": row.get("Award ID"),
            "recipient": (row.get("Recipient Name") or "unknown recipient").strip(),
            "amount": row.get("Award Amount"),
            "sub_agency": row.get("Awarding Sub Agency") or row.get("Awarding Agency") or "DoD",
            "award_type": row.get("Contract Award Type"),
            "description": description.strip(),
            "base_date": row.get("Base Obligation Date"),
            "start_date": row.get("Start Date"),
            "end_date": row.get("End Date"),
            "last_modified": row.get("Last Modified Date"),
            "pop_country_code": row.get("Place of Performance Country Code") or pop.get("location_country_code"),
            "pop_country": pop.get("country_name"),
            "pop_state": row.get("Place of Performance State Code") or pop.get("state_code"),
            "pop_city": pop.get("city_name"),
            "recipient_country": row.get("recipient_location_country_name"),
            "foreign_funding": funding,
            "foreign_funding_description": latest.get("foreign_funding_description"),
            "program": latest.get("dod_acquisition_program_description"),
            "detail_fetched": detail is not None,
        }

    def assess(self, award: dict) -> dict:
        """Adds fms, fms_country and focus [(actor, reason)] to the award."""
        fms = award["foreign_funding"] == FMS_FUNDING_CODE or bool(FMS_TEXT.search(award["description"]))
        focus = self.matcher.match(award["description"], award["pop_country_code"])
        named = [a for a, why in focus if why == "named"]
        fms_country = None
        if fms:
            if named:
                fms_country = ", ".join(named)
            elif award["pop_country_code"] and award["pop_country_code"].upper() != "USA":
                fms_country = award["pop_country"] or award["pop_country_code"]
        award.update(fms=fms, fms_country=fms_country, focus=focus)
        return award

    @staticmethod
    def keep(award: dict) -> bool:
        return award["fms"] or bool(award["focus"])

    def to_item(self, award: dict) -> RawItemModel:
        title = f"DoD award: {award['recipient']} {format_amount(award['amount'])} ({award['sub_agency']})"
        place = ", ".join(x for x in (award["pop_city"], award["pop_state"],
                                      award["pop_country"] or award["pop_country_code"]) if x)
        lines = [
            award["description"] or "(no description)",
            "",
            f"Award ID: {award['award_id']}",
            f"Recipient: {award['recipient']}" + (f" ({award['recipient_country']})" if award["recipient_country"] else ""),
            f"Amount: {format_amount(award['amount'])}",
            f"Awarding: {award['sub_agency']}",
            f"Award type: {award['award_type'] or 'unknown'}",
            f"Action date: {award['base_date']}",
            f"Period of performance: {award['start_date']} to {award['end_date']}",
            f"Last modified: {award['last_modified']}",
            f"Place of performance: {place or 'unknown'}",
        ]
        if award["program"]:
            lines.append(f"Program: {award['program']}")
        if award["fms"]:
            lines.append(f"Foreign military sale: yes, country {award['fms_country'] or 'not stated'}")
        if award["focus"]:
            lines.append("Focus actors: " + "; ".join(f"{a} ({why})" for a, why in award["focus"]))
        url = AWARD_PAGE_URL.format(gid=award["gid"])
        lines.append(f"USAspending: {url}")
        published = _date(award["base_date"])
        return RawItemModel(
            title=title, content="\n".join(lines), url=url, source_name=self.name, source_type=self.source_type,
            external_id=award["gid"],
            published_at=datetime(published.year, published.month, published.day, tzinfo=timezone.utc) if published else None,
            fetched_at=datetime.now(timezone.utc),
        )

    # --- collection ----------------------------------------------------------------------------------

    def collect(self) -> list[RawItemModel]:
        state = self.load_state()
        start, end = self.window(state["watermark"])
        seen: dict[str, str] = state["seen"]
        items: list[RawItemModel] = []
        processed_through: str | None = None
        stop = False
        page = 1
        while not stop:
            if page > self.cfg.max_pages:
                self.page_cap_hit = True
                logger.info("%s: page cap %d reached; the rest waits for the next run", self.name, self.cfg.max_pages)
                break
            if self.over_budget():
                break
            try:
                data = self.fetch_page(start, end, page)
            except Exception as exc:
                self.record_error(f"search page {page} failed: {exc}")
                break
            self.pages_fetched += 1
            for row in data.get("results") or []:
                gid = row.get("generated_internal_id")
                if not gid:
                    continue
                row_date = str(row.get(self.date_field) or "")[:10] or None
                if gid not in seen:
                    if self.detail_calls >= self.cfg.max_detail_calls or self.over_budget():
                        stop = True        # ascending order: the watermark stays before this award
                        break
                    award = self.assess(self.parse(row, self.fetch_detail(gid)))
                    seen[gid] = row_date or ""
                    if self.keep(award):
                        items.append(self.to_item(award))
                if row_date and (processed_through is None or row_date > processed_through):
                    processed_through = row_date
            if not (data.get("page_metadata") or {}).get("hasNext"):
                break
            page += 1

        if processed_through:
            state["watermark"] = max(filter(None, [state["watermark"], processed_through]))
        floor = self.window(state["watermark"])[0].isoformat()
        state["seen"] = {g: d for g, d in seen.items() if not d or d >= floor}
        try:
            self.save_state(state)
        except OSError as exc:
            self.record_error(f"state file not written: {exc}")
        logger.info("%s: %d items from %d pages, %d award details (window %s..%s)",
                    self.name, len(items), self.pages_fetched, self.detail_calls, start, end)
        return items
