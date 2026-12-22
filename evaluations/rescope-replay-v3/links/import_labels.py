"""Import an offline-filled cases_for_labelling.json into labels.yaml and label-history.jsonl (replay-v3).

    python -I import_labels.py cases_for_labelling.json [--dry-run]

Refuses when labels are frozen. Validates every row with the label page's rules (label set, confidence, evidence passage copied from the
shown reports, required unless DIFFERENT) and checks the shown content of every row equals cases.json. Rows with an empty label are skipped.
Nothing is imported if any row has a problem. The history keeps the first entry per case as the blind answer. Labels are the owner's only.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from label_server import App  # noqa: E402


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
            errors.append(f"{cid}: unknown case")
            continue
        if not (r.get("label") or "").strip():
            continue
        if r.get("a") != app.cases[cid]["a"] or r.get("b") != app.cases[cid]["b"]:
            errors.append(f"{cid}: shown content differs from cases.json")
            continue
        e = {"label": r["label"].strip().upper(), "confidence": (r.get("confidence") or "").strip().lower() or None,
             "passage": (r.get("passage") or "").replace("\r\n", "\n").strip() or None, "note": (r.get("note") or "").strip() or None}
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
