"""Parser and item/Development aggregation for the T4(b) LLM screen (design in spec.py)."""
from __future__ import annotations

import json
import re

from topic_t4a import lexicons as L
from . import spec

NONE_WORDS = {"", "none", "null", "n/a", "na", "unknown", "-", "no one", "nobody"}


def _extract_json(text: str) -> dict | None:
    if not isinstance(text, str):
        return None
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    t = re.sub(r"^```(?:json)?|```$", "", t.strip(), flags=re.M).strip()
    for cand in (t, *re.findall(r"\{.*\}", t, flags=re.S)):
        try:
            v = json.loads(cand)
        except (ValueError, TypeError):
            continue
        if isinstance(v, dict):
            return v
    return None


def _names(v) -> list[str]:
    if isinstance(v, list):
        parts = [str(x) for x in v]
    elif isinstance(v, str):
        parts = v.split(";")
    else:
        return []
    out, seen = [], set()
    for p in parts:
        p = p.strip()
        if p.lower() in NONE_WORDS or p.lower() in seen:
            continue
        seen.add(p.lower())
        out.append(p)
    return out


def parse_item(text: str) -> dict:
    """-> {ok, action_type, intent, agent[], target[], speaker[], flags[]}. action_type `unknown` when not ok."""
    rec = {"ok": False, "action_type": "unknown", "intent": "occurred", "agent": [], "target": [], "speaker": [], "flags": []}
    d = _extract_json(text)
    if d is None:
        rec["flags"].append("unparseable")
        return rec
    at = d.get("action_type")
    at = at.strip().lower() if isinstance(at, str) else None
    if at not in spec.LABELS:
        rec["flags"].append("label_outside_set")
        return rec
    rec["ok"] = True
    rec["action_type"] = at
    it = d.get("intent")
    it = it.strip().lower() if isinstance(it, str) else None
    if it in spec.INTENTS:
        rec["intent"] = it
    else:
        rec["flags"].append("intent_invalid")
    for k in ("agent", "target", "speaker"):
        rec[k] = _names(d.get(k))
    return rec


def item_votes(rec: dict) -> bool:
    """An item casts a vote when parsed and its label is not `unknown`."""
    return bool(rec["ok"]) and rec["action_type"] != "unknown"


def item_label(rec: dict) -> str:
    lab = rec["action_type"]
    if lab in spec.TAXONOMY_TYPES:
        lab = L.T2_MAP.get(rec["intent"], lab)
    return lab


def _majority_intent(xs: list[str]) -> str:
    cnt: dict[str, int] = {}
    for x in xs:
        cnt[x] = cnt.get(x, 0) + 1
    top = max(cnt.values())
    return [i for i in spec.INTENT_TIE_ORDER if cnt.get(i) == top][0]


def _roles(items: list[dict]) -> dict:
    out = {}
    for role in ("agent", "target", "speaker"):
        cnt: dict[str, int] = {}
        for r in items:
            for n in r[role]:
                cnt[n] = cnt.get(n, 0) + 1
        top = max(cnt.values()) if cnt else 0
        out[role] = sorted(n for n, c in cnt.items() if c * 2 >= top) if cnt else []
    return out


def aggregate(lang: str, recs: list[dict | None]) -> dict:
    """recs = item records (parse_item output) of the report items of supported language, in order (None = not considered).
    Returns label, score, abstain_reason, intent, roles."""
    out = {"label": "unknown", "score": 0.0, "abstain_reason": None, "intent": None,
           "roles": {"agent": [], "target": [], "speaker": []}}
    if lang not in spec.SUPPORTED:
        out["abstain_reason"] = "LANGUAGE_UNSUPPORTED"
        return out
    considered = [r for r in recs if r is not None]
    voting = [r for r in considered if item_votes(r)]
    if not voting:
        out["abstain_reason"] = "LOW_EVIDENCE"
        return out
    votes: dict[str, int] = {}
    for r in voting:
        votes[item_label(r)] = votes.get(item_label(r), 0) + 1
    win = sorted(votes, key=lambda k: (-votes[k], k))[0]
    share = votes[win] / len(voting)
    score = share * len(voting) / len(considered)
    out["intent"] = _majority_intent([r["intent"] for r in voting])
    out["roles"] = _roles([r for r in voting if item_label(r) == win])
    out["score"] = score
    out["share"] = share
    if share <= spec.MIN_SHARE and len(votes) > 1:
        out["abstain_reason"] = "CONFLICTING_ITEMS"
        out["candidate"] = win
        return out
    out["label"] = win
    return out
