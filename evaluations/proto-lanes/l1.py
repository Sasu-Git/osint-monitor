"""L1 proposer: qwen3:4b through the local Ollama HTTP API (stdlib urllib only; no downloads, no new deps, no API keys).
Temperature 0, thinking off, JSON output. The model PROPOSES MAIN_UPDATE or NOTABLE; the owner confirms (O8 = B).
PROMPT_VERSION and the prompt text are FIXED before the first scored run (see git history); a change needs a new version
and a new commit, and the earlier run stays on record."""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import time
import urllib.request

import os
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = "qwen3:4b"
PROMPT_VERSION = "l1-v1"
OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": 300}
LEAD_CHARS = 300

SYSTEM = """You help an intelligence analyst decide how to surface one news development that is already corroborated.
You get the headlines and leads of the reports that make up the development.

Choose exactly one lane.
MAIN_UPDATE: the development changes the factual picture, an actor's options or constraints, the assessment of where the
situation is heading, or what to watch next. A decision, escalation, breakthrough, collapse, new capability or new constraint
is MAIN_UPDATE.
NOTABLE: worth seeing, but it does not change the broader assessment. Routine statements, continuing coverage of a known
situation, incremental detail, human-interest items, commentary and scheduled or expected events are NOTABLE.

Also answer changes_assessment: "yes" if an analyst's overall assessment should change, "no" if it should not, "unclear" if
the reports do not allow a judgment.

Use only the text given. In "reason", quote one short phrase (in double quotes) copied exactly from a headline or lead that
supports your choice, then say in a few words why.

Answer with one JSON object and nothing else:
{"lane": "MAIN_UPDATE" or "NOTABLE", "changes_assessment": "yes" or "no" or "unclear", "reason": "..."}"""


def build_user(case: dict) -> str:
    lines = [f"Development with {case['n_reports']} reports, first {case['first_report']}, last {case['last_report']}.", ""]
    for i, r in enumerate(case["reports"], 1):
        lead = (r.get("text") or "")[:LEAD_CHARS]
        lines.append(f"{i}. [{r['source']}, {r['published_at']}] {r['title']}" + (f"\n   Lead: {lead}" if lead else ""))
    return "\n".join(lines)


def evidence_text(case: dict) -> str:
    return "\n".join(f"{r['title']}\n{(r.get('text') or '')[:LEAD_CHARS]}" for r in case["reports"])


_NORM = lambda s: re.sub(r"\s+", " ", re.sub(r"[“”„«»]", '"', re.sub(r"[‘’]", "'", s))).casefold().strip()


def parse_response(raw: str, evidence: str = "") -> dict:
    """Parse the model output. Never raises: returns {"ok": False, "error": ...} on malformed output."""
    s = (raw or "").strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    obj = None
    try:
        obj = json.loads(s)
    except (ValueError, TypeError):
        m = re.search(r"\{.*\}", s, re.S)
        if m:
            try:
                obj = json.loads(m.group(0))
            except ValueError:
                obj = None
    if not isinstance(obj, dict):
        return {"ok": False, "error": "no_json"}
    lane = str(obj.get("lane", "")).strip().upper().replace(" ", "_")
    lane = {"MAIN": "MAIN_UPDATE", "MAIN_UPDATE": "MAIN_UPDATE", "NOTABLE": "NOTABLE", "NOTABLE_EVENT": "NOTABLE"}.get(lane)
    if lane is None:
        return {"ok": False, "error": "bad_lane", "obj": obj}
    ca = str(obj.get("changes_assessment", "")).strip().lower()
    if ca not in ("yes", "no", "unclear"):
        ca = None
    reason = str(obj.get("reason", "")).strip()
    quotes = [q.strip() for q in re.findall(r'"([^"]{4,})"|“([^”]{4,})”', reason) for q in q if q.strip()]
    quote_ok = None
    if quotes:
        ev = _NORM(evidence)
        quote_ok = all(_NORM(q.rstrip(".…")) in ev for q in quotes)
    return {"ok": True, "lane": lane, "changes_assessment": ca, "reason": reason, "quote_ok": quote_ok,
            "has_quote": bool(quotes)}


def runner_rss_mb() -> dict:
    """Working set (MB) of every process whose image name contains 'llama' (the llama-server / runner) or 'ollama'."""
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    res = {}
    for row in csv.reader(io.StringIO(out)):
        if len(row) >= 5 and ("llama" in row[0].lower() or "ollama" in row[0].lower()):
            kb = int(re.sub(r"[^\d]", "", row[4]) or 0)
            res[f"{row[0]}:{row[1]}"] = round(kb / 1024, 1)
    return res


def ps_models() -> list[dict]:
    try:
        with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=10) as r:
            return json.load(r).get("models", [])
    except OSError:
        return []


def call(case: dict, timeout: float = 600.0) -> dict:
    body = {"model": MODEL, "stream": False, "think": False, "format": "json", "keep_alive": "15m", "options": OPTIONS,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": build_user(case)}]}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            resp = json.load(r)
    except OSError as e:
        return {"ok": False, "error": f"http:{e}", "wall_s": round(time.perf_counter() - t0, 2)}
    wall = time.perf_counter() - t0
    raw = resp.get("message", {}).get("content", "")
    out = parse_response(raw, evidence_text(case))
    out.update({"raw": raw, "wall_s": round(wall, 2), "ollama_total_s": round(resp.get("total_duration", 0) / 1e9, 2),
                "load_s": round(resp.get("load_duration", 0) / 1e9, 2), "prompt_tokens": resp.get("prompt_eval_count"),
                "gen_tokens": resp.get("eval_count"), "rss_mb": runner_rss_mb()})
    return out
