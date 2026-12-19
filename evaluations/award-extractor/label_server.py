"""Blind labelling page for the award-extractor set.

    python -I label_server.py [--port 8798]   then open http://127.0.0.1:8798/
    python -I label_server.py --validate      every case labelled and well-formed
    python -I label_server.py --freeze        same as freeze.py

Reads cases.json only (key.json is never opened). Bound to 127.0.0.1. Writes labels.yaml and label-history.jsonl.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labelkit as K  # noqa: E402

IS_EVENT = ["YES", "NO", "CANNOT_TELL"]
TYPES = ["award", "framework_deal", "sale_approval", "purchase_decision"]
YES_TEXT = ["buyer", "buyer_country", "vendor", "value", "programme"]

HELP = """<b>Question.</b> Does the item (title + summary) report a concrete event of one of these types?<ul>
<li><b>award</b>: a contract or order awarded.</li><li><b>framework_deal</b>: a framework or multi-year deal.</li>
<li><b>sale_approval</b>: approval of a (foreign military) sale.</li>
<li><b>purchase_decision</b>: a decision or announcement to buy.</li></ul>
<b>YES</b> = concrete event reported. <b>NO</b> = not such an event (analysis, plans, opinion, budget, other news).
<b>CANNOT_TELL</b> = text does not allow a reliable call.<br>
<b>Rules.</b> Label only from the text shown; no outside knowledge of the deal. If several awards are reported, label the
first stated one and tick "multiple". If YES, fill type, buyer, buyer_country, vendor ("not stated" if absent),
value (number + currency as stated, or "not stated"), programme ("not stated" if absent)."""


class App(K.App):
    ID_PREFIX = "AW"
    TITLE = "Award extractor labels"
    HELP = HELP

    def entry_problems(self, cid: str, e: dict) -> list[str]:
        out = []
        if e.get("is_event") not in IS_EVENT:
            out.append(f"{cid}: is_event {e.get('is_event')!r} not in {IS_EVENT}")
        if e.get("is_event") == "YES":
            if e.get("type") not in TYPES:
                out.append(f"{cid}: type {e.get('type')!r} not in {TYPES}")
            for k in YES_TEXT:
                if not (e.get(k) or "").strip():
                    out.append(f"{cid}: {k} required when YES ('not stated' allowed for vendor, value, programme)")
        return out

    def entry_from_form(self, cid: str, form: dict) -> dict:
        def one(k):
            return form.get(k, [""])[0].strip()
        e = {"is_event": one("is_event")}
        if e["is_event"] == "YES":
            e["type"] = one("type")
            for k in YES_TEXT:
                e[k] = one(k)
            e["multiple"] = bool(one("multiple"))
        e["note"] = one("note") or None
        return e

    def row_summary(self, cid: str) -> str:
        return self.cases[cid]["title"]

    def case_html(self, cid: str, cur: dict, d: str, nxt: str | None) -> str:
        c = self.cases[cid]
        item = (f"<div class='box'><div class='muted'>{K.esc(c['source'])} · {K.esc(c['published_at'])} UTC</div>"
                f"<b>{K.esc(c['title'])}</b><div>{K.esc(c['content'])}</div></div>")

        def sel(name, opts, val):
            o = "<option value=''>-- choose --</option>" + "".join(
                f"<option value='{x}'{' selected' if x == val else ''}>{x}</option>" for x in opts)
            return f"<select name='{name}'{d}>{o}</select>"

        def txt(k, label):
            return f"<p><label>{label}<input type='text' name='{k}' style='width:100%' value='{K.esc(cur.get(k))}'{d}></label></p>"
        form = (f"<form method='post' action='/case/{K.esc(cid)}'><div class='box'>"
                f"<p><label>is_event {sel('is_event', IS_EVENT, cur.get('is_event'))}</label></p>"
                f"<p class='muted'>Fill the block below only if YES.</p>"
                f"<p><label>type {sel('type', TYPES, cur.get('type'))}</label></p>"
                + txt("buyer", "buyer") + txt("buyer_country", "buyer_country")
                + txt("vendor", "vendor (or 'not stated')") + txt("value", "value (number + currency as stated, or 'not stated')")
                + txt("programme", "programme (or 'not stated')")
                + f"<p><label class='chk'><input type='checkbox' name='multiple' value='1'{' checked' if cur.get('multiple') else ''}{d}> multiple awards reported</label></p>"
                f"<p><label>note (optional)<textarea name='note' rows='2'{d}>{K.esc(cur.get('note'))}</textarea></label></p>"
                f"<input type='hidden' name='next' value='{K.esc(nxt or '')}'><button{d}>Save</button></div></form>")
        return item + form


if __name__ == "__main__":
    K.main(App, 8798, HERE)
