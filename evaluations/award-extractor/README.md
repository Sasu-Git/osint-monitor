# Award extractor gold set

88 blind cases (58 candidates + 30 seeded non-candidates). Spec: SPEC.md. Owner labels blind from title + summary only.

## Online labelling
From this directory:

    C:\Users\EugenioVardiero\osint-monitor\.venv\Scripts\python.exe -I label_server.py

Open http://127.0.0.1:8798/ (local only). One case per screen. Saves to `labels.yaml` and appends `label-history.jsonl`; the first entry per case is the blind answer. The server reads `cases.json` only, never `key.json`.

## Offline labelling
Fill `cases_for_labelling.json` (fields is_event, type, buyer, buyer_country, vendor, value, programme, multiple, note; leave empty if not labelled). Then:

    ...\python.exe -I import_labels.py cases_for_labelling.json --dry-run
    ...\python.exe -I import_labels.py cases_for_labelling.json

Check progress with `label_server.py --validate`.

## After labels are complete
`freeze.py` validates all 88 cases, then writes `labels-freeze.json` (sha256 of `labels.yaml` and `label-history.jsonl`). Editing and importing are refused afterwards. Commit labels, history and freeze file. Only then may the extractor be scored, once, per SPEC.md. `key.json` stays unopened until scoring.

Rebuild of the set (not needed): `make_set.py`.
