"""Shared helpers for the proto-linker (step 4, part A). Development halves only.

Hard rule: acceptance cases are never loaded. Every loader that touches key.json, label-history.jsonl or cases.json filters by
split.json BEFORE parsing a record (history lines are screened by a regex on the case id, so an acceptance line is never
parsed). labels.yaml is not used at all: the primary basis is the first answer per case in label-history.jsonl (SPEC-FREEZE).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RR = HERE.parent / "rescope-replay-v1"
sys.path.insert(0, str(RR))
import replaylib as L  # noqa: E402

SNAPSHOT = Path(r"C:\Users\EugenioVardiero\osint-monitor\data\eval\upstream-gold-20261123\gold-snap.db")
LINK_LABELS = ["SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE"]
ALL_LABELS = LINK_LABELS + ["DIFFERENT", "CANNOT_TELL"]
SEED = 20261214

_ID = re.compile(r'"case"\s*:\s*"([A-Za-z0-9]+)"')


def dev_ids(set_dir: Path) -> list[str]:
    """Development case ids from split.json (the only key read from it)."""
    return list(json.loads((Path(set_dir) / "split.json").read_text(encoding="utf-8"))["development"])


def first_answers(set_dir: Path, ids) -> dict[str, dict]:
    """First answer per case from label-history.jsonl, for ids only. Lines of other cases are never JSON-parsed."""
    want = set(ids)
    out: dict[str, dict] = {}
    p = Path(set_dir) / "label-history.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        m = _ID.search(line)
        if not m or m.group(1) not in want or m.group(1) in out:
            continue
        out[m.group(1)] = json.loads(line)
    return out


def provenance(entry: dict) -> str:
    """'agent' when the first answer is an agent draft (note starts 'agent-draft'), else 'owner'."""
    return "agent" if str(entry.get("note") or "").startswith("agent-draft") else "owner"


def load_links_dev(set_dir: Path = RR / "links") -> dict:
    """{case_id: {case, key, gold, prov}} for development cases only."""
    ids = set(dev_ids(set_dir))
    cases = {c["case_id"]: c for c in json.loads((set_dir / "cases.json").read_text(encoding="utf-8"))["cases"]
             if c["case_id"] in ids}
    keys = {k["case_id"]: k for k in json.loads((set_dir / "key.json").read_text(encoding="utf-8"))["cases"]
            if k["case_id"] in ids}
    gold = first_answers(set_dir, ids)
    return {i: {"case": cases[i], "key": keys[i], "gold": gold[i]["label"], "prov": provenance(gold[i])}
            for i in sorted(ids)}


def load_history_dev(set_dir: Path = RR / "history") -> dict:
    ids = set(dev_ids(set_dir))
    cases = {c["case_id"]: c for c in json.loads((set_dir / "cases.json").read_text(encoding="utf-8"))["cases"]
             if c["case_id"] in ids}
    keys = {k["case_id"]: k for k in json.loads((set_dir / "key.json").read_text(encoding="utf-8"))["cases"]
            if k["case_id"] in ids}
    gold = first_answers(set_dir, ids)
    return {i: {"case": cases[i], "key": keys[i], "marks": gold[i]["marks"], "prov": provenance(gold[i])}
            for i in sorted(ids)}


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip().casefold()
