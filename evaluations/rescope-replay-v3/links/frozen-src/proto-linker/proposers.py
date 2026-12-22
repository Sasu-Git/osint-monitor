"""P0 (rules only) and P1 (qwen3:4b via Ollama) proposers. They only PROPOSE; nothing is confirmed. Outputs: one of the
five labels or PENDING, plus the evidence passage(s). stdlib only (urllib)."""
from __future__ import annotations

import json
import time
import urllib.request

import evidence as EV
import prompt as PR
from common import norm_ws

import os
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")


# ---------------------------------------------------------------- P0

def p0_propose(a_items, b_items, principal_keys, gap_days) -> dict:
    ps = EV.extract_evidence(a_items, b_items, principal_keys, gap_days)
    return {"label": EV.p0_label(ps), "passages": ps}


# ---------------------------------------------------------------- P1

def fmt_side(items: list[dict]) -> str:
    """items: [{source, published_at, title, text}] as shown in cases.json."""
    lines = []
    for i, it in enumerate(items, 1):
        lead = f" Lead: {it['text']}" if it.get("text") else ""
        lines.append(f"[{i}] {it['source']}, {it['published_at']}. Headline: {it['title']}.{lead}")
    return "\n".join(lines)


def fmt_passages(passages: list[dict]) -> str:
    if not passages:
        return "(none)"
    out = []
    for i, p in enumerate(passages, 1):
        if p["kind"] == "occasion":
            out.append(f"({i}) same named occasion '{p['cue']}'. A: \"{p['a_sentence']}\" B: \"{p['sentence']}\"")
        else:
            out.append(f"({i}) {p['kind']} cue '{p['cue']}' in side B: \"{p['sentence']}\"")
    return "\n".join(out)


def build_messages(a_shown, b_shown, passages, gap_days) -> tuple[list[dict], str]:
    user = PR.USER_TEMPLATE.format(side_a=fmt_side(a_shown), side_b=fmt_side(b_shown), passages=fmt_passages(passages),
                                   gap=f"{gap_days:.1f}")
    return [{"role": "system", "content": PR.SYSTEM}, {"role": "user", "content": user}], user


def parse_output(raw: str, context: str) -> dict:
    """Validate a model reply. Returns {label, quote, status}. Any link label needs a quote that is a verbatim
    (case- and whitespace-insensitive) excerpt of the context; otherwise the pair stays PENDING. ABSTAIN maps to PENDING.
    DIFFERENT / CANNOT_TELL need no quote and create no edge."""
    try:
        d = json.loads(raw)
        label, quote = d["label"], str(d.get("quote") or "")
    except Exception:
        return {"label": "PENDING", "quote": "", "status": "unparseable"}
    if label not in PR.LABELS:
        return {"label": "PENDING", "quote": "", "status": "bad_label"}
    if label == "ABSTAIN":
        return {"label": "PENDING", "quote": "", "status": "abstain"}
    if label in ("DIFFERENT", "CANNOT_TELL"):
        return {"label": label, "quote": quote, "status": "ok"}
    if len(norm_ws(quote)) < 15:
        return {"label": "PENDING", "quote": quote, "status": "no_quote"}
    if norm_ws(quote) not in norm_ws(context):
        return {"label": "PENDING", "quote": quote, "status": "quote_not_verbatim"}
    return {"label": label, "quote": quote, "status": "ok"}


def call_ollama(messages: list[dict], timeout: float = 300.0) -> dict:
    body = {"model": PR.MODEL, "messages": messages, "stream": False, "think": False, "format": PR.SCHEMA,
            "options": PR.OPTIONS, "keep_alive": "30m"}
    req = urllib.request.Request(OLLAMA_URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        resp = json.loads(r.read().decode())
    return {"raw": resp["message"]["content"], "wall_s": time.perf_counter() - t0,
            "load_s": resp.get("load_duration", 0) / 1e9, "prompt_tokens": resp.get("prompt_eval_count"),
            "out_tokens": resp.get("eval_count"), "eval_s": resp.get("eval_duration", 0) / 1e9}


def p1_propose(a_shown, b_shown, passages, gap_days) -> dict:
    msgs, user = build_messages(a_shown, b_shown, passages, gap_days)
    context = user                                   # the quote must come from what the model was shown
    r = call_ollama(msgs)
    out = parse_output(r["raw"], context)
    return {**out, "raw": r["raw"], "passages": passages, "timing": {k: r[k] for k in ("wall_s", "load_s", "prompt_tokens", "out_tokens", "eval_s")}}
