"""Write cases_for_labelling.json (offline labelling) from cases.json only: shown content + empty label fields. Never opens key.json.

    <main .venv python> make_offline.py
"""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
cases = json.loads((H / "cases.json").read_text(encoding="utf-8"))["cases"]
out = {"instructions": ("Fill label (SAME_EPISODE | FOLLOW_UP_SAME_STORYLINE | RECURRING_SEPARATE_OCCURRENCE | DIFFERENT | CANNOT_TELL), "
                        "confidence (high|medium|low, optional), passage (exact words copied from the shown reports, one excerpt per line; "
                        "required unless DIFFERENT), note (optional). Question: do B's (later) reports continue, respond to or repeat what A's "
                        "(earlier) reports describe? Judge only what the reports say. A shared actor, place, topic, conflict or institution is "
                        "not by itself a link. Leave label empty to skip a case. Import with import_labels.py."),
       "cases": [{**c, "label": "", "confidence": "", "passage": "", "note": ""} for c in cases]}
(H / "cases_for_labelling.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(len(cases), "cases written")
