"""Mechanical evidence-passage extraction (O4 = C). Small closed cue lexicons only (en/es/it); no topic keyword lists.

A passage is a sentence of stored item text (title, lead, content) that carries a cue AND an anchor: the sentence names a shared
principal of the pair (so the passage is tied to this pair, not to a generic phrase). A shared actor alone never makes a
passage. Three cue families:
  response    response/continuity cues in a later-side (B) sentence that also names an anchor      -> FOLLOW_UP
  occasion    the same named occasion (summit, election, trial, match, ...) in both sides within 2 days -> SAME_EPISODE
  cited       a later-side item's text cites the URL of an earlier-side item                          -> FOLLOW_UP
"""
from __future__ import annotations

import re
from datetime import datetime

RESPONSE_CUES = {
    "en": [r"in response to", r"respond(?:s|ed|ing)?", r"retaliat\w*", r"appeal(?:s|ed|ing)?", r"next step",
           r"follows", r"after the", r"confirm\w*\b[^.]{0,80}?\bannounc\w*"],
    "es": [r"en respuesta a", r"respond(?:e|ió|en|ido)", r"represalia\w*", r"apel(?:a|ó|ación|ar|ará)\w*",
           r"(?:siguiente|próximo) paso", r"sigue a", r"tras (?:el|la|los|las)\b", r"confirm\w*\b[^.]{0,80}?\banunci\w*"],
    "it": [r"in risposta a", r"rispon(?:de|dono|dere)|rispose", r"ritorsion\w*|rappresagli\w*", r"appell\w*|ricorso",
           r"(?:prossimo|successivo) passo|passo successivo", r"segue\b", r"dopo (?:il|la|lo|l'|i|le|gli)\b",
           r"conferm\w*\b[^.]{0,80}?\bannunci\w*"],
}
_RESP_RE = re.compile(r"(?<!\w)(?:" + "|".join(p for v in RESPONSE_CUES.values() for p in v) + r")(?!\w)", re.I)

OCCASION_NOUNS = ["summit", "election", "elections", "trial", "match", "final", "cup", "championship", "conference",
                  "cumbre", "elecciones", "juicio", "partido", "copa", "campeonato", "conferencia",
                  "vertice", "elezioni", "processo", "partita", "finale", "coppa", "campionato", "conferenza"]
_NOUN = "|".join(sorted(OCCASION_NOUNS, key=len, reverse=True))
_CAP = r"(?:[A-Z][\w'’-]*|G\d+)"
_OCC_RE = re.compile(rf"\b({_CAP}(?:\s+(?:of|de|del|la|di|the)?\s*{_CAP})*\s+(?:{_NOUN}))\b|\b((?:{_NOUN})\s+(?:of|in|de|en|di|a)\s+{_CAP}(?:\s+{_CAP})?)\b")
OCCASION_MAX_GAP_D = 2.0

_URL_RE = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý\"'“¿¡])|\n+")
MAX_SENT = 300
MAX_PASSAGES = 3


def sentences(text: str) -> list[str]:
    out = []
    for s in _SENT_SPLIT.split(text or ""):
        s = re.sub(r"\s+", " ", s).strip()
        if s:
            out.append(s[:MAX_SENT])
    return out


def anchor_names(principal_keys) -> list[str]:
    """Names to look for in a sentence: the full key, and for a multi-token PERSON key its surname (>= 4 chars)."""
    out = []
    for key, typ in principal_keys:
        out.append(key)
        toks = key.split()
        if typ == "PERSON" and len(toks) >= 2 and len(toks[-1]) >= 4:
            out.append(toks[-1])
    return sorted(set(out), key=lambda s: (-len(s), s))


def anchors_in(sentence: str, names) -> list[str]:
    low = sentence.casefold()
    return [n for n in names if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", low)]


def response_passages(b_items, names) -> list[dict]:
    """Cue sentences in later-side items that also name an anchor. Ranked: most anchors, then item order."""
    found = []
    for it in b_items:
        for field in ("title", "content"):
            for s in sentences(it.get(field) or ""):
                m = _RESP_RE.search(s)
                if not m:
                    continue
                an = anchors_in(s, names)
                if an:
                    found.append({"kind": "response", "side": "B", "item_id": it["id"], "sentence": s,
                                  "cue": m.group(0).casefold(), "anchors": an})
    seen, out = set(), []
    for p in sorted(found, key=lambda p: (-len(p["anchors"]), p["item_id"])):
        if p["sentence"] not in seen:
            seen.add(p["sentence"])
            out.append(p)
    return out[:MAX_PASSAGES]


def _occasions(items) -> dict[str, tuple[int, str]]:
    res: dict[str, tuple[int, str]] = {}
    for it in items:
        for field in ("title", "content"):
            for s in sentences(it.get(field) or ""):
                for m in _OCC_RE.finditer(s):
                    ph = re.sub(r"\s+", " ", (m.group(1) or m.group(2))).casefold()
                    if len(ph.split()) >= 2 and ph not in res:
                        res[ph] = (it["id"], s)
    return res


def occasion_passages(a_items, b_items, gap_days: float) -> list[dict]:
    """The same named occasion in both sides, and the two sides begin within OCCASION_MAX_GAP_D days."""
    if gap_days > OCCASION_MAX_GAP_D:
        return []
    oa, ob = _occasions(a_items), _occasions(b_items)
    out = []
    for ph in sorted(set(oa) & set(ob)):
        out.append({"kind": "occasion", "side": "A+B", "item_id": ob[ph][0], "sentence": ob[ph][1], "cue": ph,
                    "a_item_id": oa[ph][0], "a_sentence": oa[ph][1], "anchors": []})
    return out[:MAX_PASSAGES]


def _norm_url(u: str) -> str:
    u = re.sub(r"^https?://(?:www\.)?", "", (u or "").strip().casefold())
    return re.sub(r"[?#].*$", "", u).rstrip("/")


def cited_passages(a_items, b_items) -> list[dict]:
    """A later-side item whose text links to the URL of an earlier-side item."""
    a_urls = {_norm_url(it.get("url")): it["id"] for it in a_items if it.get("url") and len(_norm_url(it["url"])) > 12}
    out = []
    for it in b_items:
        for u in _URL_RE.findall((it.get("content") or "") + " " + (it.get("title") or "")):
            nu = _norm_url(u)
            if nu in a_urls and a_urls[nu] != it["id"]:
                out.append({"kind": "cited", "side": "B", "item_id": it["id"], "sentence": u, "cue": "cited-source",
                            "a_item_id": a_urls[nu], "anchors": []})
    return out[:MAX_PASSAGES]


def extract_evidence(a_items, b_items, principal_keys, gap_days: float) -> list[dict]:
    """All passages for a pair, strongest family first: occasion, response, cited."""
    names = anchor_names(principal_keys)
    return occasion_passages(a_items, b_items, gap_days) + response_passages(b_items, names) + cited_passages(a_items, b_items)


def p0_label(passages: list[dict]) -> str:
    """Rules-only proposal. Only a cue passage can propose a link; otherwise PENDING."""
    kinds = {p["kind"] for p in passages}
    if "occasion" in kinds:
        return "SAME_EPISODE"
    if kinds & {"response", "cited"}:
        return "FOLLOW_UP_SAME_STORYLINE"
    return "PENDING"
