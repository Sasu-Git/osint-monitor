"""Peak working-set sampler for the llama-server process (tasklist, no psutil). Matches image names containing 'llama-server';
also records every ollama image as a secondary series so the report can say what was (not) found."""
from __future__ import annotations

import csv
import io
import subprocess
import threading
import time


def _mem_kb(s: str) -> int:
    return int("".join(ch for ch in s if ch.isdigit()) or 0)


def snapshot() -> dict[str, int]:
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout
    res: dict[str, int] = {}
    for row in csv.reader(io.StringIO(out)):
        if len(row) < 5:
            continue
        name = row[0].lower()
        if "llama-server" in name or "ollama" in name:
            res[f"{name}:{row[1]}"] = res.get(f"{name}:{row[1]}", 0) + _mem_kb(row[4])
    return res


class Sampler(threading.Thread):
    def __init__(self, every_s: float = 2.0):
        super().__init__(daemon=True)
        self.every, self.stop_evt = every_s, threading.Event()
        self.peak: dict[str, int] = {}
        self.n = 0

    def run(self):
        while not self.stop_evt.is_set():
            for k, v in snapshot().items():
                self.peak[k] = max(self.peak.get(k, 0), v)
            self.n += 1
            self.stop_evt.wait(self.every)

    def finish(self) -> dict:
        self.stop_evt.set()
        self.join(timeout=10)
        llama = {k: v for k, v in self.peak.items() if k.startswith("llama-server")}
        return {"samples": self.n, "every_s": self.every,
                "llama_server_peak_mb": round(max(llama.values()) / 1024, 1) if llama else None,
                "all_peaks_mb": {k: round(v / 1024, 1) for k, v in sorted(self.peak.items())}}
