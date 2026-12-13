"""Blind labelling page for the surfacing-lane set (O8). frozen 2026-12-13, see SPEC.md.

    python label_server.py [--port 8797]   then open http://127.0.0.1:8797/
    python label_server.py --validate      every case labelled, fields well-formed
    python label_server.py --freeze        validate, then write labels-freeze.json (edits refused afterwards)

Reads cases.json only (reports, dates, report count and independent-origin count; no rank, type, class, summary or other
system output; key.json is never opened). Bound to 127.0.0.1. Writes labels.yaml and label-history.jsonl (append-only).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import labelkit as K  # noqa: E402

LANES = ["MAIN_UPDATE", "NOTABLE", "AWAITING_CORROBORATION"]
CHANGES = ["yes", "no", "unclear"]
TRIGGERS = ["T1", "T2", "T3", "T4", "T5", "T7"]
NONE = "NONE"
TRIGGER_TEXT = {
    "T1": "named institution decision: Federal Reserve, ECB, World Bank or IMF",
    "T2": "change of government or leader: head of state or government resigns or is appointed, or an election result is announced",
    "T3": "major harm: reported deaths of 25 or more (maximum stated toll in any report, never summed)",
    "T4": "interstate military escalation: strike, deployment or attack where agent and target are both states or state armed forces",
    "T5": "major budget or economic policy: a national budget passed or rejected, or a tariff, sanctions or rate decision by a T1 institution or a government",
    "T7": "credible dispute: incompatible claims about the same proposition, the opposing claim from a different party",
}

HELP = """<b>Question.</b> Read the reports of this stored Development and judge what the analyst should see.
Judge only what the reports say.<ul>
<li><b>MAIN_UPDATE</b>: a corroborated development that changes the factual picture, an actor's options or constraints, the
assessment of trajectory, or what to watch next.</li>
<li><b>NOTABLE</b>: a corroborated development worth seeing that does not change the broader assessment.</li>
<li><b>AWAITING_CORROBORATION</b>: potentially important claims below the source threshold (two independent lineages by
default). Shown as unconfirmed, never as established fact.</li></ul>
<b>changes_assessment</b>: yes / no / unclear: does this development change the broader assessment?<br>
<b>high_consequence</b>: tick every trigger that applies to a claim in these reports, or NONE. Triggers: """ + "; ".join(
    f"<b>{k}</b> {v}" for k, v in TRIGGER_TEXT.items()) + """.<br>
The origin count is a stored system count of independent origins; treat it as a hint, not as the answer."""


class App(K.App):
    ID_PREFIX = "LN"
    TITLE = "Surfacing lane labels"
    HELP = HELP

    def entry_problems(self, cid: str, e: dict) -> list[str]:
        out = []
        if e.get("lane") not in LANES:
            out.append(f"{cid}: lane {e.get('lane')!r} not in {LANES}")
        if e.get("changes_assessment") not in CHANGES:
            out.append(f"{cid}: changes_assessment {e.get('changes_assessment')!r} not in {CHANGES}")
        hc = e.get("high_consequence")
        if not isinstance(hc, list) or not hc:
            out.append(f"{cid}: high_consequence needs at least one tick (a trigger, or NONE)")
        else:
            bad = [t for t in hc if t not in TRIGGERS + [NONE]]
            if bad:
                out.append(f"{cid}: high_consequence has unknown values {bad}")
            if NONE in hc and len(hc) > 1:
                out.append(f"{cid}: NONE cannot be combined with a trigger")
        return out

    def entry_from_form(self, cid: str, form: dict) -> dict:
        hc = [t for t in TRIGGERS + [NONE] if t in form.get("high_consequence", [])]
        return {"lane": form.get("lane", [""])[0].strip(), "changes_assessment": form.get("changes_assessment", [""])[0].strip(),
                "high_consequence": hc, "note": form.get("note", [""])[0].strip() or None}

    def row_summary(self, cid: str) -> str:
        c = self.cases[cid]
        return f"{c['reports'][0]['title']} ({c['n_reports']} reports)"

    def case_html(self, cid: str, cur: dict, d: str, nxt: str | None) -> str:
        c = self.cases[cid]
        items = "".join(
            f"<div class='box'><div class='muted'>{K.esc(it['source'])} · {K.esc(it['published_at'])} UTC</div>"
            f"<b>{K.esc(it['title'])}</b><div>{K.esc(it['text'])}</div></div>" for it in c["reports"])
        shown = len(c["reports"])
        more = (f"<p class='muted'>Showing the earliest and latest {shown} of {c['n_reports']} reports.</p>"
                if c["n_reports"] > shown else "")
        head = (f"<div class='box'>Reports: <b>{c['n_reports']}</b> · independent origins (stored count): "
                f"<b>{c['independent_origins']}</b> · first report {K.esc(c['first_report'])} UTC · last report "
                f"{K.esc(c['last_report'])} UTC</div>")

        def sel(name, opts, val):
            o = "<option value=''>-- choose --</option>" + "".join(
                f"<option value='{x}'{' selected' if x == val else ''}>{x}</option>" for x in opts)
            return f"<select name='{name}'{d}>{o}</select>"
        cur_hc = cur.get("high_consequence") or []
        ticks = "".join(
            f"<label class='chk'><input type='checkbox' name='high_consequence' value='{t}'"
            f"{' checked' if t in cur_hc else ''}{d}> {t}</label>" for t in TRIGGERS + [NONE])
        form = (f"<form method='post' action='/case/{K.esc(cid)}'><div class='box'>"
                f"<p><label>Lane {sel('lane', LANES, cur.get('lane'))}</label></p>"
                f"<p><label>Changes the assessment? {sel('changes_assessment', CHANGES, cur.get('changes_assessment'))}</label></p>"
                f"<p>High-consequence triggers that apply (tick all, or NONE):<br>{ticks}</p>"
                f"<p><label>note (optional)<textarea name='note' rows='2'{d}>{K.esc(cur.get('note'))}</textarea></label></p>"
                f"<input type='hidden' name='next' value='{K.esc(nxt or '')}'><button{d}>Save</button></div></form>")
        return head + items + more + form


if __name__ == "__main__":
    K.main(App, 8797, HERE)
