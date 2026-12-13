"""Three-lineage triggers T1-T5 and T7, plus the T6 flag (O7). Closed-list, pattern-based, DOCUMENTED PROXIES.

Each detector scans every member item (title, plus the first 600 characters of content for T3) and returns, per fired
trigger, the items and passages that fired it. T6 is computed and logged only; it never raises the threshold (owner
amendment 2026-12-13). Patterns are English only. They are proxies for the O7 rules, not validated rules: over-firing and
missed phrasing are expected and are what the dev scoring measures.

  T1  Fed / ECB / World Bank / IMF name + a decision cue in one headline.
  T2  change cue (resign, sworn in, appointed, elected, ousted, coup, wins election ...) with an office word or an actors.yaml
      `represents` head of state/government in the same headline.
  T3  maximum stated toll >= 25 deaths over the Development's items, never summed; attribution recorded (explicit phrase, else
      the item's outlet).
  T4  >= 2 distinct states (actors.yaml represents values, demonyms, capitals) plus a military-action cue in one headline.
  T5  budget passed/rejected/approved, tariff/sanction imposed/announced/raised, stimulus or tax bill passed.
  T7  a denial/rejection by a named party P in an item of lineage Ld, while another lineage Lc != Ld exists and P is not a
      speaker of the non-denial items (the opposing claim comes from a different party with its own lineage).
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

from lineage import item_speakers, canonical_speaker, LEAD_RE, NAME_SRC

ROOT = Path(__file__).resolve().parents[2]
TOLL_MIN = 25
TYPE_HINT_SET = {"military_action", "deployment", "arms_transfer", "election", "resignation", "appointment", "policy_change",
                 "economic_action", "sanctions", "ceasefire", "threat"}

# heads of state / government among the actors.yaml `represents` keys (checked against the file by a test)
HEAD_NAMES = ["Donald Trump", "Trump", "Vladimir Putin", "Putin", "Xi Jinping", "Xi", "Volodymyr Zelenskyy", "Zelenskyy",
              "Zelensky", "Ali Khamenei", "Khamenei", "Masoud Pezeshkian", "Pezeshkian", "Benjamin Netanyahu", "Netanyahu",
              "Emmanuel Macron", "Nayib Bukele"]

T1_INST = re.compile(r"\b(?:Federal Reserve|the Fed|Fed|FOMC|ECB|European Central Bank|World Bank|IMF|International Monetary Fund)\b")
T1_CUE = re.compile(r"\b(?:rates?|interest|cuts?|raises?|hikes?|holds?|keeps?|decid\w*|decision|announce\w*|approv\w*|loans?|lend\w*|"
                    r"bailout|tranche|policy)\b", re.I)
T2_CHANGE = re.compile(r"\b(?:resign\w*|steps? down|ousted|sworn in|appointed|appoints|(?:re-?)?elected|dismiss\w*|"
                       r"removed from office|succeeds?|replac\w*|coup|impeach\w*|wins? (?:the )?(?:presidential |general |national )?election|"
                       r"won the (?:presidential |general )?election|election results?)\b", re.I)
T2_OFFICE = re.compile(r"\b(?:prime minister|president|chancellor|premier|head of state|head of government|supreme leader|"
                       r"new leader|country'?s leader|government)\b", re.I)
T3_NUM = r"(?P<n>\d{1,3}(?:,\d{3})+|\d+)"
T3_P1 = re.compile(rf"(?<![\w$.,]){T3_NUM}(?![\d,.]*\s*(?:-?\s*year|%|percent|million|billion))\s+(?:[\w'’\-]+\s+){{0,2}}"
                   r"(?:killed|dead|died|deaths|fatalities|lives)\b", re.I)
T3_P2 = re.compile(rf"\b(?:killing|kills|killed|death toll(?: of| at| to| rises to| climbs to| reaches| hits)?|deaths? of|died:?)\s+"
                   rf"(?:at least |over |more than |about |some |nearly |around )?{T3_NUM}(?![\d,.]*\s*(?:-?\s*year|%|percent|million|billion))", re.I)
T3_ATTR = re.compile(r"(according to [^,.;]{3,50}|\b(?:said|says|reported|confirmed|announced)\b|officials?|ministry|authorities|"
                     r"health (?:ministry|officials)|police|\bUN\b|spokes\w+)", re.I)
MIL_CUE = re.compile(r"\b(?:strikes?|struck|attack\w*|bomb\w*|invade\w*|invasion|missiles?|shell\w*|air ?strikes?|drones?|"
                     r"retaliat\w*|deploy\w*|troops|warships?|naval|clash\w*|intercept\w*|war|fire[sd]? (?:on|at))\b", re.I)
T5_BUDGET = re.compile(r"\b(?:budget|stimulus package|spending bill|tax (?:bill|reform|cut))\b", re.I)
T5_BUDGET_ACT = re.compile(r"\b(?:pass\w*|approv\w*|reject\w*|vote[sd]?|adopt\w*|sign\w*|veto\w*)\b", re.I)
T5_TRADE = re.compile(r"\b(?:tariffs?|sanctions?)\b", re.I)
T5_TRADE_ACT = re.compile(r"\b(?:impos\w*|announc\w*|rais\w*|new|lift\w*|slap\w*|hike\w*|levy\w*)\b", re.I)
T7_DENY = re.compile(rf"{LEAD_RE}(?P<s>{NAME_SRC})\s+(?:denied|denies|rejected|rejects|refuted|refutes|disputed|disputes|dismissed|disavowed)\b")


@lru_cache(maxsize=1)
def _states() -> tuple[re.Pattern, dict[str, str]]:
    cfg = yaml.safe_load((ROOT / "config" / "actors.yaml").read_text(encoding="utf-8"))
    rep = cfg.get("represents", {}) or {}
    dem = cfg.get("demonyms", {}) or {}
    capitals = {k: v for k, v in rep.items() if k in {"Kremlin", "Moscow", "Beijing", "Tehran", "Kyiv", "Kiev", "Tallinn", "Riyadh",
                                                       "Ankara", "Seoul", "Islamabad", "Washington", "White House", "Pentagon"}}
    names: dict[str, str] = {}
    for v in set(rep.values()):
        if v != "European Union":
            names[v.casefold()] = v
    for k, v in dem.items():
        if v != "European Union":
            names[k.casefold()] = v
    for k, v in capitals.items():
        names[k.casefold()] = v
    names.update({"us": "United States", "u.s.": "United States", "usa": "United States", "uk": "United Kingdom",
                  "britain": "United Kingdom", "america": "United States"})
    pat = re.compile(r"(?<![\w])(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")(?![\w])", re.I)
    return pat, names


def heads_from_actors_yaml() -> set[str]:
    cfg = yaml.safe_load((ROOT / "config" / "actors.yaml").read_text(encoding="utf-8"))
    return set((cfg.get("represents") or {}).keys())


@lru_cache(maxsize=1)
def _head_re() -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(re.escape(h) for h in HEAD_NAMES) + r")\b")


def _p(src: str, m: re.Match, pad: int = 50) -> str:
    return src[max(0, m.start() - pad): m.end() + pad].replace("\n", " ").strip()


def _num(s: str) -> int:
    return int(s.replace(",", ""))


def detect_t1(title: str):
    m = T1_INST.search(title)
    if m and T1_CUE.search(title):
        return _p(title, m, 80)


def detect_t2(title: str):
    c = T2_CHANGE.search(title)
    if c and (T2_OFFICE.search(title) or _head_re().search(title)):
        return _p(title, c, 80)


def detect_t3(src: str):
    """[(toll, passage, attribution)] stated in src."""
    out = []
    for pat in (T3_P1, T3_P2):
        for m in pat.finditer(src):
            n = _num(m.group("n"))
            if 1990 <= n <= 2035 and "," not in m.group("n"):
                continue
            sent = src[max(0, m.start() - 80): m.end() + 80]
            a = T3_ATTR.search(sent)
            out.append((n, _p(src, m, 60), a.group(0).strip() if a else None))
    return out


def detect_t4(title: str):
    pat, names = _states()
    found = {names[m.group(1).casefold()] for m in pat.finditer(title)}
    mc = MIL_CUE.search(title)
    if len(found) >= 2 and mc:
        return f"{sorted(found)}: {_p(title, mc, 80)}"


def detect_t5(title: str):
    for noun, act in ((T5_BUDGET, T5_BUDGET_ACT), (T5_TRADE, T5_TRADE_ACT)):
        n = noun.search(title)
        if n:
            for a in act.finditer(title):
                if abs(a.start() - n.start()) <= 45:
                    return _p(title, n, 70)


def detect_triggers(plain_items: list[dict], item_lineage: dict | None = None, stored_event_type: str | None = None,
                    item_origin: dict | None = None) -> dict:
    """plain_items: dicts with item_id, source, title, text. item_lineage: item_id -> lineage id (supporting items);
    item_origin: item_id -> lineage/origin id for ANY item (denials included), used by T7."""
    fired: dict[str, list[dict]] = {t: [] for t in ("T1", "T2", "T3", "T4", "T5", "T7")}
    tolls: list[dict] = []
    denials: list[tuple[dict, str, str]] = []
    non_denial_speakers: set[str] = set()
    for it in plain_items:
        title, text = it["title"], it["text"]
        for key, fn in (("T1", detect_t1), ("T2", detect_t2), ("T4", detect_t4), ("T5", detect_t5)):
            p = fn(title)
            if p:
                fired[key].append({"item_id": it["item_id"], "source": it["source"], "passage": p})
        for src in (title, text[:600]):
            for n, p, a in detect_t3(src):
                tolls.append({"item_id": it["item_id"], "toll": n, "passage": p, "attribution": a or f"outlet: {it['source']}"})
        dm = T7_DENY.search(title) or T7_DENY.search(text[:300])
        if dm:
            c = canonical_speaker(dm.group("s"))
            if c:
                denials.append((it, c, _p(title if T7_DENY.search(title) else text[:300], dm, 60)))
                continue
        for spk, _ in item_speakers(title, text):
            non_denial_speakers.add(spk)
    if tolls:
        top = max(tolls, key=lambda t: t["toll"])           # maximum stated toll, never a sum
        if top["toll"] >= TOLL_MIN:
            fired["T3"].append({"item_id": top["item_id"], "passage": top["passage"], "toll": top["toll"],
                                "attribution": top["attribution"]})
    origin = item_origin or item_lineage or {}
    all_lineages = set(origin.values())
    for it, spk, passage in denials:
        ld = origin.get(it["item_id"], f"item:{it['item_id']}")
        others = {l for l in all_lineages if l != ld}
        if others and spk not in non_denial_speakers:
            fired["T7"].append({"item_id": it["item_id"], "source": it["source"], "passage": passage, "denier": spk})
    fired = {k: v for k, v in fired.items() if v}
    return {"fired": fired, "max_toll": max((t["toll"] for t in tolls), default=None),
            "T6_flag": bool(stored_event_type and stored_event_type in TYPE_HINT_SET), "stored_event_type": stored_event_type}
