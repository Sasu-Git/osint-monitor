"""Stage 1 (no labels read): lineage counts and trigger detections for the 25 development Developments.
Usage: HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <venv python> run_features.py
Writes features-dev.json (inputs: snapshot sha256 verified, backup-API copy)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import common
import lineage
import triggers
import replaylib

HERE = Path(__file__).resolve().parent


def build() -> dict:
    key = common.load_dev_key()
    out = {"snapshot_sha256": replaylib.SNAPSHOT_SHA256, "cases": {}}
    with replaylib.open_snapshot(common.SNAPSHOT) as conn:
        for cid, k in sorted(key.items()):
            d = common.load_development(conn, k["development_id"])
            lin = lineage.count_lineages(d["items"], collapse=True)
            lin_raw = lineage.count_lineages(d["items"], collapse=False)
            # origin of ANY item (denials included), mapped through the collapse, for T7
            item_origin = {}
            lineage_by_origin = {}
            for iid, l in lin["item_lineage"].items():
                lineage_by_origin[lin["provenance"][iid].origin] = l
            for it in d["items"]:
                o = lin["provenance"][it.item_id].origin
                item_origin[it.item_id] = lineage_by_origin.get(o, o)
            trig = triggers.detect_triggers(d["plain"], lin["item_lineage"], d["stored_event_type"], item_origin)
            out["cases"][cid] = {
                "development_id": k["development_id"], "stored_class": k["class"], "size_tier": k["size_tier"],
                "n_items": len(d["items"]), "stored_source_count": d["stored_source_count"],
                "n_origins": lin["n_origins"], "n_lineages": lin["n_lineages"], "n_lineages_no_collapse": lin_raw["n_lineages"],
                "provenance_independent_origins": lin["stored_independent_origins"], "confidence_class_recomputed": lin["confidence_class"],
                "merges": lin["merges"], "new_lineages_24h": lineage.new_lineage_in_window(d["items"], lin["item_lineage"], 24.0),
                "new_lineages_12h": lineage.new_lineage_in_window(d["items"], lin["item_lineage"], 12.0),
                "new_lineages_48h": lineage.new_lineage_in_window(d["items"], lin["item_lineage"], 48.0),
                "fired": trig["fired"], "max_toll": trig["max_toll"], "T6_flag": trig["T6_flag"],
                "stored_event_type": d["stored_event_type"],
            }
            print(cid, k["development_id"], len(d["items"]), "lineages", lin["n_lineages"], "fired", sorted(trig["fired"]), flush=True)
    return out


if __name__ == "__main__":
    res = build()
    p = HERE / "features-dev.json"
    p.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print("wrote", p, hashlib.sha256(p.read_bytes()).hexdigest())
