"""Harness model (factory) for the T4(b) qwen3:4b screen. Reads item outputs from the cache; calls Ollama on a miss."""
from __future__ import annotations

import os
from pathlib import Path

from . import spec
from .client import Cache, run_prompt
from .parse import aggregate, parse_item

DEFAULT_CACHE = Path(__file__).resolve().parents[1] / "results" / "llm-screen-20261213" / "item-outputs.jsonl"


class TopicLlm:
    track = "topic"
    model_id = "topic-llm-qwen3-4b-screen-v1"

    def __init__(self, cache_path: Path | None = None, allow_call: bool = True):
        self.cache = Cache(cache_path if cache_path is not None else Path(os.environ.get("TOPIC_LLM_CACHE", DEFAULT_CACHE)))
        self.allow_call = allow_call

    def item_record(self, item: dict, case_id=None) -> dict | None:
        if item["headline_kind"] != "report" or item["lang"] not in spec.SUPPORTED:
            return None
        out = run_prompt(spec.build_prompt(item["lang"], item["title"]), self.cache, self.allow_call,
                         {"development_id": case_id, "item_id": item["item_id"], "lang": item["lang"]})
        rec = parse_item(out["content"])
        rec["item_id"], rec["wall_s"] = item["item_id"], out["wall_s"]
        return rec

    def analyse(self, case: dict) -> dict:
        recs = [self.item_record(it, case["development_id"]) for it in case["items"]]
        a = aggregate(case["lang"], recs)
        a.update(development_id=case["development_id"], lang=case["lang"], items=recs)
        return a

    def predict(self, case: dict):
        a = self.analyse(case)
        return a["label"], a["score"]


def factory() -> TopicLlm:
    return TopicLlm()
