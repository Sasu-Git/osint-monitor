"""Stage 2 (no labels read): run L1 (qwen3:4b) on the 25 development cases, sequentially, bounded wall time.
Usage: HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <venv python> run_l1.py [--budget-s 1800]"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import common
import l1

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-s", type=float, default=1800.0)
    a = ap.parse_args()
    cases = common.load_dev_cases()
    t_start = time.time()
    res = {"model": l1.MODEL, "prompt_version": l1.PROMPT_VERSION, "options": l1.OPTIONS,
           "system_sha256": hashlib.sha256(l1.SYSTEM.encode()).hexdigest(), "cases": {}, "stopped_early": False}
    for cid in sorted(cases):
        if time.time() - t_start > a.budget_s:
            res["stopped_early"] = True
            print("budget reached, stopping before", cid)
            break
        r = l1.call(cases[cid])
        res["cases"][cid] = r
        print(cid, r.get("lane"), r.get("changes_assessment"), r.get("wall_s"), r.get("error", ""), flush=True)
    res["models_ps"] = l1.ps_models()
    res["elapsed_s"] = round(time.time() - t_start, 1)
    p = HERE / "l1-dev.json"
    p.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", p, hashlib.sha256(p.read_bytes()).hexdigest())
