"""Blind labelling page for the cross-Development link set (O6). replay-v3, derived from replay-v2, see SPEC.md.

    python label_server.py [--port 8797]   then open http://127.0.0.1:8797/
    python label_server.py --validate      every case labelled, labels well-formed, evidence passages copied from the reports
    python label_server.py --freeze        validate, then write labels-freeze.json (edits refused afterwards)

Reads cases.json only (no Development id, item id, stratum, shared-principal list, gap or system output; key.json is never
opened). Bound to 127.0.0.1. Writes labels.yaml and label-history.jsonl (append-only) next to cases.json.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import labelkit as K  # noqa: E402

LABELS = ["SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE", "DIFFERENT", "CANNOT_TELL"]
CONFIDENCE = ["high", "medium", "low"]

HELP = """<b>Question.</b> Side A is an earlier stored group of reports, side B a later one. Do B's reports continue,
respond to or repeat what A's reports describe? Judge only what the reports say; do not use outside knowledge of what
happened later. A shared actor, place, topic, conflict or institution is not by itself a link.<ul>
<li><b>SAME_EPISODE</b>: additional reporting on the same bounded occurrence.</li>
<li><b>FOLLOW_UP_SAME_STORYLINE</b>: a later occurrence that directly continues or responds to the same storyline.</li>
<li><b>RECURRING_SEPARATE_OCCURRENCE</b>: a distinct occurrence in a supported recurring sequence, not caused by the earlier one.</li>
<li><b>DIFFERENT</b>: the reports support treating them as separate. Lack of linking evidence alone is not enough: if you only
cannot find a link, consider CANNOT_TELL.</li>
<li><b>CANNOT_TELL</b>: the reports do not allow a reliable pair-level judgment.</li></ul>
<b>Evidence passage.</b> For any label except DIFFERENT, copy the exact words from the reports that support your choice (one
excerpt per line, from either side). The page refuses text that is not in the shown reports."""


class App(K.App):
    ID_PREFIX = "LW"
    TITLE = "Cross-Development link labels (replay-v3)"
    HELP = HELP

    def texts(self, cid: str) -> list[str]:
        c = self.cases[cid]
        out = []
        for s in ("a", "b"):
            for it in c[s]["items"]:
                out += [it["title"], it["text"], f"{it['title']} {it['text']}"]
        return out

    def entry_problems(self, cid: str, e: dict) -> list[str]:
        out = []
        if e.get("label") not in LABELS:
            out.append(f"{cid}: label {e.get('label')!r} not in the label set")
        if e.get("confidence") not in CONFIDENCE + [None]:
            out.append(f"{cid}: confidence {e.get('confidence')!r} not high/medium/low")
        if e.get("label") in LABELS and e.get("label") != "DIFFERENT":
            out += K.passage_problems(cid, e.get("passage"), self.texts(cid), "evidence passage")
        return out

    def entry_from_form(self, cid: str, form: dict) -> dict:
        def one(k):
            return form.get(k, [""])[0].strip()
        return {"label": one("label"), "confidence": one("confidence") or None,
                "passage": form.get("passage", [""])[0].replace("\r\n", "\n").strip() or None, "note": one("note") or None}

    def row_summary(self, cid: str) -> str:
        c = self.cases[cid]
        return f"{c['a']['items'][0]['title']}  ->  {c['b']['items'][0]['title']}"

    def case_html(self, cid: str, cur: dict, d: str, nxt: str | None) -> str:
        c = self.cases[cid]

        def side(name, s):
            items = "".join(
                f"<div class='box'><div class='muted'>{K.esc(it['source'])} · {K.esc(it['published_at'])} UTC</div>"
                f"<b>{K.esc(it['title'])}</b><div>{K.esc(it['text'])}</div></div>" for it in s["items"])
            return f"<div class='side'><h2>{name}</h2>{items}</div>"
        opts = "<option value=''>-- choose --</option>" + "".join(
            f"<option value='{o}'{' selected' if o == cur.get('label') else ''}>{o}</option>" for o in LABELS)
        conf = "<option value=''>-- optional --</option>" + "".join(
            f"<option value='{o}'{' selected' if o == cur.get('confidence') else ''}>{o}</option>" for o in CONFIDENCE)
        form = (f"<form method='post' action='/case/{K.esc(cid)}'><div class='box'>"
                f"<p><label>Relation of B (later) to A (earlier)<select name='label'{d}>{opts}</select></label></p>"
                f"<p><label>Evidence passage, copied from the reports (required unless DIFFERENT; one excerpt per line)"
                f"<textarea name='passage' rows='3'{d}>{K.esc(cur.get('passage'))}</textarea></label></p>"
                f"<p><label>confidence <select name='confidence'{d}>{conf}</select></label></p>"
                f"<p><label>note (optional)<textarea name='note' rows='2'{d}>{K.esc(cur.get('note'))}</textarea></label></p>"
                f"<input type='hidden' name='next' value='{K.esc(nxt or '')}'><button{d}>Save</button></div></form>")
        return side("A: earlier reports", c["a"]) + side("B: later reports", c["b"]) + form


if __name__ == "__main__":
    K.main(App, 8797, HERE)
