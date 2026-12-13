"""Lineage count per Development (O1), built on the product's provenance code (read-only import).

Base count: osint_monitor.processors.provenance.assess_confidence -> origins with stance SUPPORTS and non-commentary evidence
(the same set the product counts as `independent_origins`). Nothing in the product is modified.

O1 official-statement collapse (DOCUMENTED PROXY, not a validated rule): an item whose title or first 300 characters match
"<speaker> said/announced/..." names a speaker. Speakers are canonicalised (titles and "the" dropped, a multi-word person
name reduces to its last word, generic speakers such as "officials" or "police" are ignored). When the same canonical speaker
appears in items of different origins, those origins are merged into one lineage (union-find). Known failure: one speaker
making two different statements inside one Development is merged wrongly; different outlets quoting one speaker about the
same statement are merged rightly. The count is reported with and without the collapse.
"""
from __future__ import annotations

import re
from collections import defaultdict

from osint_monitor.core.models import EvidenceType, ItemStance
from osint_monitor.processors.provenance import assess_confidence
from osint_monitor.processors.provenance.resolve import ProvenanceResolver

VERBS = r"(?:said|says|announced|announces|stated|states|declared|declares|confirmed|confirms|warned|warns|told|insisted|added)"
_NAME = r"(?:[A-Z][\w.'’\-]*(?:\s+(?:of|the|de|al|bin|bint|van|von)\s+[A-Z][\w.'’\-]*|\s+[A-Z][\w.'’\-]*){0,3})"
LEAD_RE = r"(?:^|[\s,:;\"“”'‘’(—–-])"
NAME_SRC = _NAME
SPEAKER_RE = re.compile(rf"{LEAD_RE}(?P<s>{_NAME})\s+{VERBS}\b")
TITLE_WORDS = {"fm", "pm", "president", "prime", "minister", "foreign", "defence", "defense", "chancellor", "king", "queen",
               "crown", "prince", "sheikh", "general", "gen", "gen.", "lt", "col", "dr", "mr", "mrs", "ms", "prof", "senator",
               "sen", "governor", "mayor", "the", "us", "u.s.", "russian", "iranian", "chinese", "israeli", "ukrainian",
               "american", "french", "german", "british", "turkish", "saudi"}
# last-word reduction applies to personal names only; bodies keep their full canonical name
BODY_WORDS = {"house", "ministry", "department", "command", "council", "government", "forces", "army", "navy", "force",
              "commission", "bank", "union", "nations", "office", "agency", "committee", "court", "police", "service",
              "parliament", "congress", "senate", "administration", "authority", "guard", "corps", "staff", "bureau"}
GENERIC = {"officials", "official", "sources", "source", "police", "authorities", "spokesman", "spokesperson", "spokeswoman",
           "he", "she", "it", "they", "who", "we", "media", "witnesses", "residents", "people", "reports", "report", "analysts",
           "experts", "military", "army", "government", "ministry", "company", "residents", "survivors", "locals", "a", "an",
           "one", "another", "both", "also", "and", "but", "then", "after", "when", "while", "as", "if", "that", "which",
           "iran", "russia", "china", "israel", "ukraine"}   # bare country names: the state as speaker is too coarse to merge on
LEAD_CHARS = 300


def canonical_speaker(raw: str) -> str | None:
    toks = [t.strip(".,'’\"“”") for t in raw.split()]
    toks = [t for t in toks if t]
    while toks and toks[0].casefold() in TITLE_WORDS:
        toks = toks[1:]
    if not toks:
        return None
    low = [t.casefold() for t in toks]
    if len(toks) == 1 and low[0] in GENERIC:
        return None
    if low[-1] in BODY_WORDS or len(toks) == 1:
        name = " ".join(low)
    else:
        name = low[-1]
    return None if name in GENERIC else name


def item_speakers(title: str, text: str) -> list[tuple[str, str]]:
    """[(canonical speaker, passage)] found in the title and the lead."""
    out = []
    for src in (title or "", (text or "")[:LEAD_CHARS]):
        for m in SPEAKER_RE.finditer(src):
            c = canonical_speaker(m.group("s"))
            if c:
                a = max(0, m.start("s") - 20)
                out.append((c, src[a:m.end()+40].strip()))
    return out


class _UF:
    def __init__(self):
        self.p: dict[str, str] = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def count_lineages(items, resolver: ProvenanceResolver | None = None, collapse: bool = True) -> dict:
    """items: list[EvidenceItem] of one Development. Returns counts, the per-item lineage id and the merges applied."""
    resolver = resolver or ProvenanceResolver()
    ca = assess_confidence(items, resolver)
    prov = {p.item_id: p for p in ca.items}
    # supporting, non-commentary origins (same filter as confidence.assess_confidence)
    sup = {o.origin for o in ca.origins
           if o.stance == ItemStance.SUPPORTS and any(t != EvidenceType.COMMENTARY for t in o.evidence_types)}
    uf = _UF()
    for o in sup:
        uf.find(o)
    merges: list[dict] = []
    if collapse:
        by_speaker: dict[str, dict[str, str]] = defaultdict(dict)   # speaker -> origin -> passage
        for it in items:
            p = prov[it.item_id]
            if p.origin not in sup or p.evidence_type == EvidenceType.COMMENTARY:
                continue
            for spk, passage in item_speakers(it.title, it.text):
                by_speaker[spk].setdefault(p.origin, passage)
        for spk, origs in by_speaker.items():
            if len(origs) > 1:
                names = sorted(origs)
                for o in names[1:]:
                    uf.union(names[0], o)
                merges.append({"speaker": spk, "origins": names, "passages": [origs[o] for o in names]})
    lineage_of = {o: uf.find(o) for o in sup}
    n_collapsed = len(set(lineage_of.values()))
    item_lineage = {}
    for it in items:
        p = prov[it.item_id]
        if p.origin in lineage_of and p.evidence_type != EvidenceType.COMMENTARY and p.stance == ItemStance.SUPPORTS:
            item_lineage[it.item_id] = lineage_of[p.origin]
    return {"n_origins": len(sup), "n_lineages": n_collapsed, "stored_independent_origins": ca.independent_origins,
            "confidence_class": ca.confidence_class.value, "merges": merges, "item_lineage": item_lineage,
            "provenance": prov, "supporting_origins": sorted(sup)}


def new_lineage_in_window(items, item_lineage: dict, hours: float = 24.0) -> int:
    """Lineages whose first (substantive) report falls within `hours` before the Development's last report."""
    times = {it.item_id: it.published_at for it in items if it.published_at}
    if not times:
        return 0
    t_last = max(times.values())
    first: dict[str, object] = {}
    for iid, lin in item_lineage.items():
        t = times.get(iid)
        if t is not None and (lin not in first or t < first[lin]):
            first[lin] = t
    from datetime import timedelta
    return sum(1 for t in first.values() if t >= t_last - timedelta(hours=hours))
