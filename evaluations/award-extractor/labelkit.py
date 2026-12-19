"""Shared blind label-server kit for the re-scope replay sets. copied for the award-extractor set, see README.md.

Pattern reused from the long-horizon identity label server: reads cases.json only (never key.json), binds 127.0.0.1,
writes labels.yaml and an append-only label-history.jsonl next to cases.json (first answer per case is the blind primary
basis), --validate, --freeze (writes labels-freeze.json with sha256 of labels and history; edits refused afterwards).
Each set supplies an `App` subclass; this module supplies storage, HTTP handling, validation and freezing.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import yaml

CSS = """body{font:15px/1.45 system-ui,sans-serif;max-width:980px;margin:0 auto;padding:16px;color:#1d1d1f;background:#fff}
a{color:#0b57d0}h1{font-size:20px}h2{font-size:16px;margin:14px 0 4px}.muted{color:#666}.box{border:1px solid #ddd;
border-radius:6px;padding:10px 14px;margin:10px 0}table{border-collapse:collapse;width:100%}td,th{padding:4px 6px;
border-bottom:1px solid #eee;text-align:left;vertical-align:top}textarea,select{width:100%;box-sizing:border-box}
.done{color:#137333}.todo{color:#b3261e}button{padding:6px 14px;margin-top:8px}.draft{background:#fff8e1}
.side{border-left:4px solid #bbb;padding-left:10px}label.chk{display:inline-block;margin-right:14px}"""


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def page(title: str, body: str) -> bytes:
    return (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body>{body}</body></html>").encode("utf-8")


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().casefold()


def passage_problems(cid: str, passage: str | None, texts: list[str], what: str = "passage") -> list[str]:
    """Every non-empty line of `passage` must be a verbatim (whitespace- and case-insensitive) excerpt of one shown text."""
    lines = [ln for ln in (passage or "").splitlines() if ln.strip()]
    if not lines:
        return [f"{cid}: {what} required"]
    hay = [norm_ws(t) for t in texts]
    out = []
    for ln in lines:
        n = norm_ws(ln)
        if len(n) < 8:
            out.append(f"{cid}: {what} line too short to be an excerpt: {ln.strip()[:40]!r}")
        elif not any(n in h for h in hay):
            out.append(f"{cid}: {what} line is not copied from the shown reports: {ln.strip()[:60]!r}")
    return out


class App:
    """Storage, validation and freeze. Subclasses set ID_PREFIX and implement the four hooks marked below."""
    ID_PREFIX = "XX"
    TITLE = "labels"

    def __init__(self, directory: Path):
        self.dir = Path(directory)
        self.labels_path = self.dir / "labels.yaml"
        self.history_path = self.dir / "label-history.jsonl"
        self.freeze_path = self.dir / "labels-freeze.json"
        self.cases = {c["case_id"]: c for c in json.loads((self.dir / "cases.json").read_text(encoding="utf-8"))["cases"]}
        self.ids = sorted(self.cases)

    # ---- hooks
    def entry_problems(self, cid: str, entry: dict) -> list[str]:
        raise NotImplementedError

    def entry_from_form(self, cid: str, form: dict) -> dict:
        raise NotImplementedError

    def row_summary(self, cid: str) -> str:
        raise NotImplementedError

    def case_html(self, cid: str, cur: dict, disabled: str, nxt: str | None) -> str:
        raise NotImplementedError

    HELP = ""

    # ---- storage
    @property
    def frozen(self) -> bool:
        return self.freeze_path.exists()

    def load(self) -> dict:
        if not self.labels_path.exists():
            return {}
        return yaml.safe_load(self.labels_path.read_text(encoding="utf-8")) or {}

    def save(self, data: dict) -> None:
        tmp = self.labels_path.with_suffix(".yaml.tmp")
        tmp.write_text(yaml.safe_dump({k: data[k] for k in sorted(data)}, sort_keys=False, allow_unicode=True, width=120)
                       if data else "{}\n", encoding="utf-8", newline="\n")
        os.replace(tmp, self.labels_path)

    def log_save(self, cid: str, entry: dict) -> None:
        rec = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "case": cid, **entry}
        with open(self.history_path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def problems(self, data: dict) -> list[str]:
        out = [f"{i}: not labelled" for i in self.ids if i not in data]
        out += [f"{i}: not in the sample" for i in data if i not in self.cases]
        for i, v in data.items():
            if i in self.cases:
                out += self.entry_problems(i, v)
        return out

    # ---- pages
    def index(self) -> bytes:
        data = self.load()
        rows = "".join(
            f"<tr><td><a href='/case/{i}'>{i}</a></td><td>{esc(self.row_summary(i))}</td>"
            f"<td class='{'done' if i in data else 'todo'}'>{'done' if i in data else 'todo'}</td></tr>" for i in self.ids)
        frozen = "<p class='done'>Labels frozen; editing is closed.</p>" if self.frozen else ""
        return page(self.TITLE, f"<h1>{esc(self.TITLE)}</h1>{frozen}"
                    f"<p class='muted'>{sum(i in data for i in self.ids)} / {len(self.ids)} labelled. Spec frozen 2026-12-19.</p>"
                    f"<div class='box draft'>{self.HELP}</div>"
                    f"<table><tr><th>Case</th><th>First headline</th><th>State</th></tr>{rows}</table>")

    def case_page(self, cid: str) -> bytes:
        data = self.load()
        nxt = next((j for j in self.ids if j > cid and j not in data), next((j for j in self.ids if j not in data), None))
        d = " disabled" if self.frozen else ""
        return page(cid, f"<p><a href='/'>All cases</a></p><h1>{esc(cid)}</h1>"
                    f"<details class='box draft'><summary>Definitions</summary>{self.HELP}</details>"
                    f"{self.case_html(cid, data.get(cid, {}), d, nxt)}")


def make_handler(app: App):
    id_re = re.compile(rf"/case/({app.ID_PREFIX}\d+)")

    class Handler(BaseHTTPRequestHandler):
        def _send(self, body: bytes, status: int = 200, location: str | None = None):
            self.send_response(status)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                return self._send(app.index())
            m = id_re.fullmatch(path)
            if m and m.group(1) in app.cases:
                return self._send(app.case_page(m.group(1)))
            self._send(page("Not found", "<p>Not found</p>"), 404)

        def do_POST(self):
            m = id_re.fullmatch(urlparse(self.path).path)
            if not m or m.group(1) not in app.cases or app.frozen:
                return self._send(page("Refused", "<p>Refused (unknown case, or labels frozen).</p>"), 403)
            cid = m.group(1)
            form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
            entry = app.entry_from_form(cid, form)
            bad = app.entry_problems(cid, entry)
            if bad:
                items = "".join(f"<li>{esc(b)}</li>" for b in bad)
                return self._send(page("Invalid", f"<p>Not saved:</p><ul>{items}</ul><p><a href='/case/{esc(cid)}'>Back</a></p>"), 400)
            data = app.load()
            data[cid] = entry
            app.save(data)
            app.log_save(cid, entry)
            nxt = form.get("next", [""])[0].strip()
            self._send(b"", 303, f"/case/{nxt}" if id_re.fullmatch(f"/case/{nxt}") else "/")

        def log_message(self, *args):
            pass
    return Handler


def freeze(app: App) -> int:
    bad = app.problems(app.load())
    print("\n".join(bad) if bad else f"OK: {len(app.ids)} cases labelled")
    if bad:
        return 1
    if app.frozen:
        print("already frozen:", app.freeze_path.name)
        return 1
    rec = {"frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "labels_sha256": hashlib.sha256(app.labels_path.read_bytes()).hexdigest(),
           "history_sha256": hashlib.sha256(app.history_path.read_bytes()).hexdigest() if app.history_path.exists() else None,
           "cases": len(app.ids)}
    app.freeze_path.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("frozen:", app.freeze_path.name)
    return 0


def main(app_cls, default_port: int, here: Path) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=default_port)
    ap.add_argument("--dir", default=str(here))
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args()
    app = app_cls(Path(a.dir))
    if a.freeze:
        sys.exit(freeze(app))
    if a.validate:
        bad = app.problems(app.load())
        print("\n".join(bad) if bad else f"OK: {len(app.ids)} cases labelled")
        sys.exit(1 if bad else 0)
    print(f"http://127.0.0.1:{a.port}/")
    ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(app)).serve_forever()
