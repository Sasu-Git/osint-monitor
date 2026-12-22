"""Sanctions feed collector: OFAC SDN, EU, UN consolidated lists."""

from __future__ import annotations

import logging
from datetime import datetime

import requests
from lxml import etree

from osint_monitor.collectors.base import BaseCollector
from osint_monitor.core.models import RawItemModel

logger = logging.getLogger(__name__)

# Public, free, no API key required
SANCTIONS_FEEDS = {
    "OFAC SDN": {
        "url": "https://www.treasury.gov/ofac/downloads/sdn.xml",
        "parser": "_parse_ofac",
    },
    "UN Consolidated": {
        "url": "https://scsanctions.un.org/resources/xml/en/consolidated.xml",
        "parser": "_parse_un",
    },
}


class SanctionsCollector(BaseCollector):
    """Collects from sanctions XML feeds (OFAC, EU, UN)."""

    def __init__(self, feed_name: str = "OFAC SDN", **kwargs):
        feed = SANCTIONS_FEEDS.get(feed_name, SANCTIONS_FEEDS["OFAC SDN"])
        self._parser_name = feed["parser"]
        super().__init__(
            name=feed_name,
            source_type="sanctions",
            url=feed["url"],
            **kwargs,
        )

    def collect(self) -> list[RawItemModel]:
        try:
            resp = requests.get(self.url, timeout=60)
            self.last_http_status = getattr(resp, "status_code", None)
            resp.raise_for_status()
            parser = getattr(self, self._parser_name)
            items = parser(resp.content)
            print(f"  [ok] {self.name}: {len(items)} entries")
            return items
        except Exception as e:
            # WARNING, not print: captured into the run status, so the run is recorded as failed
            logger.warning("Sanctions feed %s failed: %s", self.name, e)
            return []

    def _parse_ofac(self, content: bytes) -> list[RawItemModel]:
        """Parse OFAC SDN XML."""
        items = []
        try:
            root = etree.fromstring(content)
            # sdn.xml has a default namespace, so unqualified paths matched nothing; "{*}" matches
            # the element in any (or no) namespace. Elements are tested with "is not None": an
            # element without children is falsy, so "a or b" skipped present elements.
            for entry in root.iterfind(".//{*}sdnEntry"):
                uid_el = entry.find("{*}uid")
                first_el = entry.find("{*}firstName")
                last_el = entry.find("{*}lastName")
                type_el = entry.find("{*}sdnType")
                program_el = entry.find(".//{*}program")

                uid = uid_el.text if uid_el is not None else ""
                first = first_el.text if first_el is not None else ""
                last = last_el.text if last_el is not None else ""
                sdn_type = type_el.text if type_el is not None else ""
                program = program_el.text if program_el is not None else ""

                name = f"{first} {last}".strip() or uid
                if not name:
                    continue

                items.append(RawItemModel(
                    title=f"OFAC SDN: {name}",
                    content=f"Type: {sdn_type}. Program: {program}. UID: {uid}",
                    url=f"https://sanctionssearch.ofac.treas.gov/Details.aspx?id={uid}",
                    source_name=self.name,
                    external_id=f"ofac_{uid}",
                    fetched_at=datetime.utcnow(),
                ))
        except Exception as e:
            logger.error(f"OFAC parse error: {e}")

        # sdn.xml has no per-entry dates and is not in listing order; UIDs are assigned in increasing order,
        # so the highest UIDs are the most recent designations. Newest first, then cap.
    # Checked 2026-12-22 on the 12/18 file: entries sorted by UID; programs created recently have the highest
    # minimum UIDs (ICC-EO14203 52965, PAIPA 56990); top UIDs = latest Iran/Cuba actions. Not caught: a new
    # program added to an existing entry (keeps its old UID).
        items.sort(key=lambda i: _int_or_zero(i.external_id.removeprefix("ofac_")), reverse=True)
        return items[:self.max_items]

    def _parse_un(self, content: bytes) -> list[RawItemModel]:
        """Parse UN consolidated sanctions XML.

        The file is in list order (oldest designations first; the 2026-11-24 listing LYe.007 sat at position
        ~912 of 1,008), so capping in file order returned the same old entries every run and dedup dropped all
        of them. Entries are sorted by their latest date (``LAST_DAY_UPDATED`` values, else ``LISTED_ON``),
        newest first, before the cap. An amended entry gets a new external_id (its update date), so the
        amendment surfaces as a new item; a never-amended entry keeps ``un_{DATAID}``.
        """
        dated: list[tuple[str, RawItemModel]] = []
        try:
            root = etree.fromstring(content)
            for kind, tag in (("individual", "INDIVIDUAL"), ("entity", "ENTITY")):
                for el in root.iter(tag):
                    dataid = el.findtext("DATAID", "") or ""
                    if kind == "individual":
                        name = " ".join(filter(None, [el.findtext(t, "") for t in
                                                      ("FIRST_NAME", "SECOND_NAME", "THIRD_NAME")]))
                    else:
                        name = el.findtext("FIRST_NAME", "") or ""
                    if not name:
                        continue
                    listed_on = (el.findtext("LISTED_ON", "") or "").strip()
                    updated = max((v.text.strip() for v in el.iterfind("LAST_DAY_UPDATED/VALUE")
                                   if v.text and v.text.strip()), default="")
                    ref = (el.findtext("REFERENCE_NUMBER", "") or "").strip()
                    comments = el.findtext("COMMENTS1", "") or ""
                    text = f"Listed: {listed_on}." + (f" Updated: {updated}." if updated else "") \
                        + (f" Reference: {ref}." if ref else "") + f" {comments[:500]}"
                    dated.append((max(updated, listed_on), RawItemModel(
                        title=f"UN Sanctions: {name}",
                        content=text,
                        url="https://www.un.org/securitycouncil/sanctions/information",
                        source_name=self.name,
                        external_id=f"un_{dataid}" + (f"_{updated}" if updated else ""),
                        fetched_at=datetime.utcnow(),
                    )))
        except Exception as e:
            logger.error(f"UN parse error: {e}")

        dated.sort(key=lambda d: d[0], reverse=True)       # ISO dates sort as strings; undated last
        return [item for _, item in dated[:self.max_items]]


def _int_or_zero(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
