"""Populate the item-output cache for the DEVELOPMENT split only (SplitGuard('calibration')); records latency and peak RAM
(sum of working sets of ollama* processes, sampled every 3 s). Usage (cwd = evaluations/upstream-model-harness):
  python -m topic_llm.run_items --gold-root G --features F --out-dir results/llm-screen-20261213"""
import argparse, json, subprocess, threading, time
from pathlib import Path
from upstream_harness.features import load_features
from upstream_harness.gold import GoldTrack
from upstream_harness.splits import SplitGuard
from .model import TopicLlm


def ram_mb() -> float:
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-Process ollama* -ErrorAction SilentlyContinue | Measure-Object WorkingSet64 -Sum).Sum"],
                         capture_output=True, text=True).stdout.strip()
    return float(out) / 2**20 if out else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold-root", type=Path, required=True)
    ap.add_argument("--features", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    a = ap.parse_args()
    sg = SplitGuard(GoldTrack(a.gold_root, "topic"), "calibration")
    feats = load_features(a.features)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    model = TopicLlm(a.out_dir / "item-outputs.jsonl")
    peak, stop = [0.0], threading.Event()

    def sample():
        while not stop.is_set():
            peak[0] = max(peak[0], ram_mb())
            stop.wait(3)
    th = threading.Thread(target=sample, daemon=True)
    th.start()
    t0, n = time.perf_counter(), 0
    for i in sg.case_ids:
        sg.check_id(i)
        for it in feats["cases"][str(i)]["items"]:
            if model.item_record(it, i) is not None:
                n += 1
    stop.set()
    th.join()
    walls = sorted(r["wall_s"] for r in model.cache.d.values())
    meta = {"items": n, "total_wall_s": time.perf_counter() - t0, "peak_ollama_ram_mb": peak[0],
            "latency_s": {"mean": sum(walls) / len(walls), "median": walls[len(walls) // 2], "p95": walls[int(0.95 * (len(walls) - 1))],
                          "max": walls[-1]}, "cached_calls": len(walls)}
    (a.out_dir / "run-meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
