"""Ollama local HTTP client (stdlib urllib) with an append-only JSONL cache keyed by (model, options, prompt hash)."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from pathlib import Path

from . import spec

URL = "http://127.0.0.1:11434"


def cache_key(prompt: str) -> str:
    return hashlib.sha256(json.dumps([spec.MODEL, spec.OPTIONS, spec.SCHEMA, prompt], sort_keys=True).encode()).hexdigest()


def chat(prompt: str, timeout: float = 300.0) -> dict:
    body = {"model": spec.MODEL, "stream": False, "think": False, "format": spec.SCHEMA, "options": spec.OPTIONS,
            "keep_alive": "30m", "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request(URL + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    return {"content": (d.get("message") or {}).get("content", ""), "wall_s": time.perf_counter() - t0,
            "total_duration_s": d.get("total_duration", 0) / 1e9, "eval_count": d.get("eval_count"),
            "prompt_eval_count": d.get("prompt_eval_count")}


class Cache:
    def __init__(self, path: Path | None):
        self.path, self.d = path, {}
        if path and Path(path).exists():
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    self.d[r["key"]] = r

    def get(self, key):
        return self.d.get(key)

    def put(self, rec):
        self.d[rec["key"]] = rec
        if self.path:
            with open(self.path, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_prompt(prompt: str, cache: Cache, allow_call: bool = True, extra: dict | None = None) -> dict:
    k = cache_key(prompt)
    hit = cache.get(k)
    if hit:
        return hit
    if not allow_call:
        raise KeyError("cache miss and calls disabled")
    r = chat(prompt)
    rec = {"key": k, **(extra or {}), **r}
    cache.put(rec)
    return rec
