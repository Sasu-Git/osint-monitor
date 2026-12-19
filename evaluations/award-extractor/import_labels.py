"""Import an offline-filled cases_for_labelling.json into labels.yaml and label-history.jsonl.
    python -I import_labels.py cases_for_labelling.json [--dry-run]
Refuses when labels are frozen. Cases already in labels.yaml are overwritten (history keeps the first entry as the blind answer).
Fill per case: is_event (YES/NO/CANNOT_TELL); if YES also type, buyer, buyer_country, vendor, value, programme, multiple (true/false).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from label_server import App  # noqa: E402

LABEL_FIELDS = ["is_event", "type", "buyer", "buyer_country", "vendor", "value", "programme", "multiple", "note"]


def main(argv):
    path = next((a for a in argv if not a.startswith("--")), None)
    if not path:
        sys.exit(__doc__)
    app = App(HERE)
    if app.frozen:
        sys.exit("labels frozen; import refused")
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = rows["cases"] if isinstance(rows, dict) else rows
    data, errors, imported = app.load(), [], {}
    for r in rows:
        cid = r.get("case_id")
        if cid not in app.cases:
            errors.append(f"{cid}: unknown case"); continue
        if not (r.get("is_event") or "").strip():
            continue  # left empty: not labelled yet
        e = {"is_event": r["is_event"].strip().upper()}
        if e["is_event"] == "YES":
            e["type"] = (r.get("type") or "").strip()
            for k in ("buyer", "buyer_country", "vendor", "value", "programme"):
                e[k] = (r.get(k) or "").strip()
            e["multiple"] = bool(r.get("multiple"))
        e["note"] = (r.get("note") or "").strip() or None
        errors += app.entry_problems(cid, e)
        imported[cid] = e
    if errors:
        sys.exit("not imported:\n" + "\n".join(errors))
    if "--dry-run" in argv:
        print(f"OK dry run: {len(imported)} labelled rows")
        return
    for cid, e in imported.items():
        data[cid] = e
        app.log_save(cid, e)
    app.save(data)
    print(f"imported {len(imported)}; {len(data)}/{len(app.ids)} labelled in labels.yaml")


if __name__ == "__main__":
    main(sys.argv[1:])
