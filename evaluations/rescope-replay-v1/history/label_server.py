"""Blind labelling page for the historical-context set (O5). frozen 2026-12-13, see SPEC.md.

    python label_server.py [--port 8798]   then open http://127.0.0.1:8798/
    python label_server.py --validate      every case labelled, marks well-formed, passages copied from the candidates
    python label_server.py --freeze        validate, then write labels-freeze.json (edits refused afterwards)

Reads cases.json only (the recent Development's reports and 5 shuffled candidate earlier reports; the retrieval source of a
candidate is not in cases.json; key.json is never opened). Bound to 127.0.0.1. Writes labels.yaml and label-history.jsonl.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import labelkit as K  # noqa: E402

MARKS = ["explains", "partial", "irrelevant"]

HELP = """<b>Question.</b> The top box is a recent development. Below are 5 earlier reports. For each one, does it explain
<i>why this development happened or what changed</i>?<ul>
<li><b>explains</b>: the earlier report directly supplies background, cause or precedent that explains the change.</li>
<li><b>partial</b>: it gives some relevant background, but not enough on its own.</li>
<li><b>irrelevant</b>: it does not explain the change (including shared names or topic only).</li></ul>
For <b>explains</b> and <b>partial</b>, copy the exact words from that earlier report that explain it (one excerpt per line).
The page refuses text that is not in that candidate's headline or lead. Judge only what the reports say."""


class App(K.App):
    ID_PREFIX = "HX"
    TITLE = "Historical-context labels"
    HELP = HELP

    def cand_texts(self, cid: str, cand_id: str) -> list[str]:
        for c in self.cases[cid]["candidates"]:
            if c["cand_id"] == cand_id:
                return [c["title"], c["text"], f"{c['title']} {c['text']}"]
        return []

    def entry_problems(self, cid: str, e: dict) -> list[str]:
        out = []
        marks, passages = e.get("marks") or {}, e.get("passages") or {}
        want = [c["cand_id"] for c in self.cases[cid]["candidates"]]
        for k in want:
            m = marks.get(k)
            if m not in MARKS:
                out.append(f"{cid}/{k}: mark {m!r} not in {MARKS}")
            elif m != "irrelevant":
                out += K.passage_problems(f"{cid}/{k}", passages.get(k), self.cand_texts(cid, k), "explaining passage")
        out += [f"{cid}: unknown candidate {k}" for k in marks if k not in want]
        return out

    def entry_from_form(self, cid: str, form: dict) -> dict:
        marks, passages = {}, {}
        for c in self.cases[cid]["candidates"]:
            k = c["cand_id"]
            marks[k] = form.get(f"mark_{k}", [""])[0].strip()
            p = form.get(f"passage_{k}", [""])[0].replace("\r\n", "\n").strip()
            if p:
                passages[k] = p
        return {"marks": marks, "passages": passages, "note": form.get("note", [""])[0].strip() or None}

    def row_summary(self, cid: str) -> str:
        c = self.cases[cid]
        return f"{c['development'][0]['title']} ({c['n_reports']} reports)"

    def case_html(self, cid: str, cur: dict, d: str, nxt: str | None) -> str:
        c = self.cases[cid]
        dev = "".join(
            f"<div class='box'><div class='muted'>{K.esc(it['source'])} · {K.esc(it['published_at'])} UTC</div>"
            f"<b>{K.esc(it['title'])}</b><div>{K.esc(it['text'])}</div></div>" for it in c["development"])
        more = (f"<p class='muted'>Showing {len(c['development'])} of {c['n_reports']} reports, "
                f"{K.esc(c['first_report'])} to {K.esc(c['last_report'])} UTC.</p>") if c["n_reports"] > len(c["development"]) else ""
        marks, passages = cur.get("marks") or {}, cur.get("passages") or {}
        cands = ""
        for x in c["candidates"]:
            k = x["cand_id"]
            opts = "<option value=''>-- choose --</option>" + "".join(
                f"<option value='{o}'{' selected' if o == marks.get(k) else ''}>{o}</option>" for o in MARKS)
            cands += (f"<div class='box'><div class='muted'>Earlier report {K.esc(k[1:])} · {K.esc(x['source'])} · "
                      f"{K.esc(x['published_at'])} UTC</div><b>{K.esc(x['title'])}</b><div>{K.esc(x['text'])}</div>"
                      f"<p><label>Does it explain the change? <select name='mark_{k}'{d}>{opts}</select></label></p>"
                      f"<p><label>Explaining passage, copied from this report (required unless irrelevant)"
                      f"<textarea name='passage_{k}' rows='2'{d}>{K.esc(passages.get(k))}</textarea></label></p></div>")
        form = (f"<form method='post' action='/case/{K.esc(cid)}'>{cands}<div class='box'>"
                f"<p><label>note (optional)<textarea name='note' rows='2'{d}>{K.esc(cur.get('note'))}</textarea></label></p>"
                f"<input type='hidden' name='next' value='{K.esc(nxt or '')}'><button{d}>Save</button></div></form>")
        return f"<div class='side'><h2>Recent development</h2>{dev}{more}</div><h2>Candidate earlier reports</h2>{form}"


if __name__ == "__main__":
    K.main(App, 8798, HERE)
