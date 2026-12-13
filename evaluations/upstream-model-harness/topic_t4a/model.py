"""T4 option (a) topic model. Harness interface: ``factory()`` -> object with model_id, track='topic',
``predict(case) -> (label, score)``; ``analyse(case)`` returns the full record (type, intent, roles, abstain reason).

Item: cosine of the item embedding (stored in the features file) to one prototype per taxonomy type (+ out_of_scope);
label = argmax, item weight = margin (top1 - top2 cosine). The T2 mapping (threatened -> threat, called_for ->
significant_statement) is applied to the item label when the headline parse yields that intent.
Development (T5): weighted vote over report items of a supported language only (analysis and rolling excluded);
winner needs a weight share > 0.5, else CONFLICTING_ITEMS. Score = share x mean margin of the winning items; band
boundaries come from calibration, not from here. No gold case, label or stored system output is used.
"""
from __future__ import annotations

import numpy as np

from . import lexicons as L
from .intent import detect_intent
from .roles import extract_roles
from .taxonomy import DESCRIPTIONS, TYPES

SUPPORTED = ("en", "es", "it")
MIN_SHARE = 0.5          # T5: majority of weighted votes ("CONFLICTING_ITEMS abstains when no majority")


def _unit(v) -> np.ndarray:
    a = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(a)
    return a / n if n else a


class TopicT4a:
    track = "topic"

    def __init__(self, embedder=None, field: str = "title", model_id: str | None = None):
        self.field = field
        self.model_id = model_id or f"topic-t4a-zeroshot-{field}-v1"
        if embedder is None:
            from upstream_harness.features import STEmbedder
            embedder = STEmbedder()
        vecs = embedder.encode([DESCRIPTIONS[t] for t in TYPES])
        self.types = list(TYPES)
        self.protos = np.stack([_unit(v) for v in vecs])

    # ---- item level
    def item_scores(self, item: dict) -> tuple[str, float] | None:
        v = (item.get("embedding") or {}).get(self.field)
        if v is None:
            return None
        sims = self.protos @ _unit(v)
        order = np.argsort(-sims)
        return self.types[order[0]], float(sims[order[0]] - sims[order[1]])

    def analyse_item(self, item: dict) -> dict:
        lang = item["lang"]
        rec = {"item_id": item["item_id"], "lang": lang, "kind": item["headline_kind"], "used": False,
               "type": None, "margin": 0.0, "intent": "occurred", "roles": {"agent": [], "target": [], "speaker": []}}
        if item["headline_kind"] != "report" or lang not in SUPPORTED:
            return rec
        s = self.item_scores(item)
        if s is None:
            return rec
        title_parse = (item.get("parse") or {}).get("title")
        rec["intent"] = detect_intent(title_parse, lang)
        rec["roles"] = extract_roles(title_parse, lang)
        rec["type_raw"] = s[0]
        rec["type"] = L.T2_MAP.get(rec["intent"], s[0])
        rec["margin"] = max(s[1], 0.0)
        rec["used"] = True
        return rec

    # ---- development level
    def analyse(self, case: dict) -> dict:
        items = [self.analyse_item(it) for it in case["items"]]
        used = [r for r in items if r["used"]]
        out = {"development_id": case["development_id"], "lang": case["lang"], "items": items, "label": "unknown",
               "score": 0.0, "abstain_reason": None, "intent": None, "roles": {"agent": [], "target": [], "speaker": []}}
        if case["lang"] not in SUPPORTED:
            out["abstain_reason"] = "LANGUAGE_UNSUPPORTED"
            return out
        if not used:
            out["abstain_reason"] = "LOW_EVIDENCE"
            return out
        votes: dict[str, float] = {}
        for r in used:
            votes[r["type"]] = votes.get(r["type"], 0.0) + r["margin"]
        total = sum(votes.values())
        if total <= 0:
            votes = {}
            for r in used:
                votes[r["type"]] = votes.get(r["type"], 0.0) + 1.0
            total = sum(votes.values())
        win = sorted(votes, key=lambda k: (-votes[k], k))[0]
        share = votes[win] / total
        win_items = [r for r in used if r["type"] == win]
        out["intent"] = _majority([r["intent"] for r in win_items])
        out["roles"] = _aggregate_roles(win_items)
        if share <= MIN_SHARE and len(votes) > 1:
            out["abstain_reason"] = "CONFLICTING_ITEMS"
            out["candidate"] = win
            out["score"] = share * float(np.mean([r["margin"] for r in win_items]))
            return out
        out["label"] = win
        out["share"] = share
        out["score"] = share * float(np.mean([r["margin"] for r in win_items]))
        return out

    def predict(self, case: dict) -> tuple[str | None, float]:
        a = self.analyse(case)
        return a["label"], a["score"]


def _majority(xs: list[str]) -> str:
    cnt: dict[str, int] = {}
    for x in xs:
        cnt[x] = cnt.get(x, 0) + 1
    return sorted(cnt, key=lambda k: (-cnt[k], k))[0]


def _aggregate_roles(items: list[dict]) -> dict:
    out = {}
    for role in ("agent", "target", "speaker"):
        cnt: dict[str, int] = {}
        for r in items:
            for n in r["roles"][role]:
                cnt[n] = cnt.get(n, 0) + 1
        if not cnt:
            out[role] = []
            continue
        top = max(cnt.values())
        out[role] = sorted(n for n, c in cnt.items() if c * 2 >= top)
    return out


def factory(field: str = "title") -> TopicT4a:
    return TopicT4a(field=field)


def factory_title_lead() -> TopicT4a:
    return TopicT4a(field="title_lead")
