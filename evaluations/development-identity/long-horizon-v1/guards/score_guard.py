"""Gated guard scorer (long-horizon v1). REFUSES to run unless guards/THRESHOLDS.md exists and records the owner-approved O5 values.

Development split only. The acceptance split is scored only with ``--acceptance --frozen-guard <sha256>``, once: the sha256 must
equal the guard file's sha256 and the one recorded in guards/FROZEN-GUARD.md, and guards/acceptance-ledger.jsonl must be empty.
Labels (labels.yaml, label-history.jsonl) are read only here, after those checks.

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> score_guard.py --guard <guard.py> [--param k=v ...] [--out r.json]
    ... score_guard.py --guard <guard.py> --acceptance --frozen-guard <sha256>

--param (development sweeps only, refused with --acceptance) overrides guard constructor parameters; the file hash then does not
cover them, so a frozen guard must carry its parameters as defaults in the file.
Thresholds are parsed from THRESHOLDS.md: ``over-merge <= X``, ``over-split <= K/N``, ``rate <= Y``. Gate = acceptance split,
primary basis (first answer), strict projection. Development numbers are shown against the bars as information only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as R  # noqa: E402

GUARDS = R.GUARDS
LH = R.LH
SAME = {"strict": {"SAME_EPISODE"}, "sens": {"SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE"}}


def parse_thresholds() -> dict:
    p = GUARDS / "THRESHOLDS.md"
    if not p.exists():
        raise SystemExit("REFUSED: guards/THRESHOLDS.md missing (O5 thresholds not recorded by the owner)")
    t = p.read_text(encoding="utf-8")
    om = re.search(r"over-merge\s*<=\s*([0-9.]+)", t)
    osp = re.search(r"over-split\s*<=\s*(\d+)\s*/\s*(\d+)", t)
    fb = re.search(r"over-split rate\s*<=\s*([0-9.]+)", t)
    if not (re.search(r"approved by owner", t) and om and osp and fb):
        raise SystemExit("REFUSED: THRESHOLDS.md does not record owner-approved O5 values (over-merge, over-split)")
    return {"over_merge_max": float(om.group(1)), "over_split_max_count": int(osp.group(1)), "over_split_of": int(osp.group(2)),
            "over_split_rate_if_other_n": float(fb.group(1)), "sha256": R.sha_lf(p)}


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def rate(k, n):
    return {"k": k, "n": n, "rate": round(k / n, 3) if n else None, "wilson95": wilson(k, n)}


def read_labels(ids):
    import yaml
    want = set(ids)                                  # labels of cases outside the scored split are dropped at load
    final = {k: v["label"] for k, v in yaml.safe_load((LH / "labels.yaml").read_text(encoding="utf-8")).items() if k in want}
    first = {}
    for line in (LH / "label-history.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["case"] in want:
            first.setdefault(r["case"], r["label"])
    lf = json.loads((LH / "labels-freeze.json").read_text())
    for f, k in (("labels.yaml", "labels_sha256"), ("label-history.jsonl", "history_sha256")):
        if lf[k] not in (R.sha_lf(LH / f), R.sha_raw(LH / f)):
            raise SystemExit(f"LABEL HASH MISMATCH: {f}")
    return first, final


def metrics(ids, kept, labels, same, key):
    ids = [i for i in ids if labels[i] != "CANNOT_TELL"]
    ns = [i for i in ids if labels[i] not in same]
    sm = [i for i in ids if labels[i] in same]
    om, osp = rate(sum(kept[i] for i in ns), len(ns)), rate(sum(not kept[i] for i in sm), len(sm))
    be = round((om["rate"] + osp["rate"]) / 2, 3) if om["rate"] is not None and osp["rate"] is not None else None
    devs = {key[i]["development_id"] for i in ids}
    cont = {key[i]["development_id"] for i in ns if kept[i]}
    by = {}
    for b in sorted({key[i]["band"] for i in ids}):
        s = [i for i in ids if key[i]["band"] == b]
        by[b] = {"over_merge": rate(sum(kept[i] for i in s if labels[i] not in same), sum(1 for i in s if labels[i] not in same)),
                 "over_split": rate(sum(not kept[i] for i in s if labels[i] in same), sum(1 for i in s if labels[i] in same))}
    return {"n_scored": len(ids), "n_same": len(sm), "n_not_same": len(ns), "over_merge": om, "over_split": osp, "balanced_error": be,
            "dev_contamination": rate(len(cont), len(devs)), "by_band": by}


def bars_met(m, th):
    om_ok = m["over_merge"]["rate"] is not None and m["over_merge"]["rate"] <= th["over_merge_max"]
    n, k = m["over_split"]["n"], m["over_split"]["k"]
    if n == th["over_split_of"]:
        os_ok = k <= th["over_split_max_count"]
    else:
        os_ok = n > 0 and k / n <= th["over_split_rate_if_other_n"]
    return {"over_merge_ok": om_ok, "over_split_ok": os_ok, "both": om_ok and os_ok}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--guard", required=True)
    ap.add_argument("--param", action="append", default=[])
    ap.add_argument("--snapshot", default=R.DEFAULT_SNAP)
    ap.add_argument("--acceptance", action="store_true")
    ap.add_argument("--frozen-guard")
    ap.add_argument("--out")
    a = ap.parse_args()
    th = parse_thresholds()                                      # refusal comes first, before anything else is read
    guard_path = Path(a.guard)
    gsha = R.sha_lf(guard_path)
    if a.acceptance:
        if a.param:
            raise SystemExit("REFUSED: --param is not allowed with --acceptance")
        if not a.frozen_guard or a.frozen_guard != gsha:
            raise SystemExit("REFUSED: --frozen-guard <sha256> must equal the sha256 of the guard file")
        fg = GUARDS / "FROZEN-GUARD.md"
        if not fg.exists() or gsha not in fg.read_text(encoding="utf-8"):
            raise SystemExit("REFUSED: guard sha256 not recorded in guards/FROZEN-GUARD.md")
        ledger = GUARDS / "acceptance-ledger.jsonl"
        if ledger.exists() and ledger.read_text(encoding="utf-8").strip():
            raise SystemExit("REFUSED: acceptance already scored once (guards/acceptance-ledger.jsonl)")
    params = {}
    for p in a.param:
        k, v = p.split("=", 1)
        params[k] = float(v) if re.fullmatch(r"-?[0-9.]+", v) else v
    key, split = R.load_key(), R.load_split()
    which = "acceptance" if a.acceptance else "development"
    ids = sorted(c for c in key if split[c] == which)
    hashes = R.verify_frozen_inputs()
    with R.Snapshot(a.snapshot) as snap:
        st = R.self_test(snap.conn, key)
        if not st["pass"]:
            raise SystemExit("HARNESS SELF-TEST FAILED")
        guard = R.load_guard(str(guard_path), params or None)
        rep = R.replay(guard, key, snap.conn, ids)
        snap_sha = snap.sha256
    first, final = read_labels(ids)
    res = {"guard": getattr(guard, "name", type(guard).__name__), "guard_file": guard_path.name, "guard_sha256": gsha, "params": params or "file defaults",
           "split": which, "n_cases": len(ids), "snapshot_sha256": snap_sha, "thresholds_sha256": th["sha256"], "thresholds": th,
           "frozen_input_sha256": hashes, "self_test_pass": True, "detached_items": rep["detached_items_total"],
           "developments_replayed": len(rep["developments"]), "developments_cut": sum(1 for v in rep["developments"].values() if v["segments"] > 1),
           "kept_together": sum(rep["kept"].values()), "results": {}}
    for bname, lab in (("primary_first_answer", first), ("secondary_final", final)):
        for sname, same in SAME.items():
            m = metrics(ids, rep["kept"], lab, same, key)
            if bname == "primary_first_answer" and sname == "strict":
                m["bars_" + ("GATE" if a.acceptance else "info_only_development")] = bars_met(m, th)
            res["results"][f"{bname}|{sname}"] = m
    m0 = res["results"]["primary_first_answer|strict"]
    pl = {c: first[c] for c in ids}
    ct = [c for c in ids if pl[c] == "CANNOT_TELL"]
    sc = [c for c in ids if pl[c] != "CANNOT_TELL"]
    res["confusion_primary_strict"] = {"gold_same": {"kept": sum(rep["kept"][c] for c in sc if pl[c] == "SAME_EPISODE"),
                                                     "separated": sum(not rep["kept"][c] for c in sc if pl[c] == "SAME_EPISODE")},
                                       "gold_different_episode": {"kept": sum(rep["kept"][c] for c in sc if pl[c] != "SAME_EPISODE"),
                                                                  "separated": sum(not rep["kept"][c] for c in sc if pl[c] != "SAME_EPISODE")},
                                       "cannot_tell_excluded": len(ct)}
    if not a.acceptance:                              # failure listing: development half only
        cj = {c["case_id"]: c for c in json.loads((LH / "cases.json").read_text(encoding="utf-8"))["cases"]}
        res["failures_development"] = [
            {"case": c, "gold": pl[c], "system": "kept" if rep["kept"][c] else "separated", "band": key[c]["band"], "dev": key[c]["development_id"],
             "a": cj[c]["a"]["items"][0]["title"][:70], "b": cj[c]["b"]["items"][0]["title"][:70]}
            for c in sc if (pl[c] == "SAME_EPISODE") == (not rep["kept"][c])]
    res["gating"] = "acceptance split, primary, strict" if a.acceptance else "none on development (information only)"
    if a.acceptance:
        with open(GUARDS / "acceptance-ledger.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"guard_sha256": gsha, "at": datetime.now(timezone.utc).isoformat(), "snapshot_sha256": snap_sha}) + "\n")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    m = res["results"]["primary_first_answer|strict"]
    s = res["results"]["primary_first_answer|sens"]
    print(res["guard"], which, "params", res["params"], "| over-merge", m["over_merge"]["k"], "/", m["over_merge"]["n"], m["over_merge"]["rate"],
          "| over-split", m["over_split"]["k"], "/", m["over_split"]["n"], m["over_split"]["rate"],
          "| sens om", s["over_merge"]["k"], "/", s["over_merge"]["n"], s["over_merge"]["rate"], "os", s["over_split"]["k"], "/", s["over_split"]["n"],
          "| detached", res["detached_items"], "| devs cut", res["developments_cut"], "/", res["developments_replayed"])


if __name__ == "__main__":
    main()
