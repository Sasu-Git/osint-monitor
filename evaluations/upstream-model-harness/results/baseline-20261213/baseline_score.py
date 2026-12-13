"""Pre-model baseline scoring against the frozen topic and location gold (read-only). No model, no band, no threshold.

Run from evaluations/upstream-model-harness with the main venv, HF_HUB_OFFLINE=1,
PYTHONPATH=<this dir>;<worktree root>:
    python results/baseline-20261213/baseline_score.py --gold-root <gold>/evaluations/upstream-gold-20261123 \
        --snapshot <gold-snap.db> --repo <main checkout> --out results/baseline-20261213

Baselines (BASELINE-pre-model-20261123.md, SPEC location s6.4):
  topic    stored events.event_type of each Development in the gold snapshot; NULL/''/unknown = abstain.
  location deployed map d06af11: audit.py (b794902, sha pinned) on a backup copy of the snapshot, run with
           PYTHONPATH = git-archive of d06af11; country = point_country when `shown`, else NONE (iter3 B0 convention).
The baseline has no confidence score and no band boundary exists (owner decision), so every emitted baseline label gets
band "low" and only the `all_typed` view (every emitted prediction; diagnostic) is reported. high_only / high_medium
views and the topic verdict are not computed.
"""
import argparse, collections, hashlib, json, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path

from upstream_harness.checker import require_complete
from upstream_harness.common import sha256_file, sha256_bytes
from upstream_harness.gold import GoldTrack
from upstream_harness import metrics

AUDIT_SHA = "359fab29aec07e6154fecba6e8567314effbbda5b36bbb75a54178f23f69919b"
MAP_COMMIT = "d06af11"
AUDIT_COMMIT = "b794902"
UNTYPED = {None, "", "unknown"}


class AllLow:
    def band(self, score):
        return "low"


def case_lang(db, ids):
    from osint_monitor.processors.language import item_language
    out = {}
    for i in ids:
        langs = collections.Counter()
        for src, title in db.execute(
                "select s.name, r.title from event_items ei join raw_items r on r.id=ei.item_id "
                "left join sources s on s.id=r.source_id where ei.event_id=?", (i,)):
            langs[item_language(src, title or "")] += 1
        out[i] = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return out


def evaluate(track, preds, langs, prim, sec, ids):
    key = "event_country" if track == "location" else "action_type"
    feats = {"cases": {str(i): {"lang": langs[i]} for i in ids}}
    recs = metrics.build_records({i: preds[i] for i in ids}, AllLow(), prim, sec, feats, track)
    out = {}
    for basis in ("primary", "secondary"):
        ev = metrics.evaluate_basis(recs, basis, track)
        out[basis] = {"all_typed": ev["all_typed"]}
    out["_records"] = recs
    return out


def top_errors(recs, basis, track, k=10):
    c = collections.Counter()
    for r in recs:
        g = r["gold"][basis]
        pred = r["label"] if not metrics.is_abstain(track, r["label"]) else "ABSTAIN" if hasattr(metrics, "is_abstain") else None
        c[(g, pred)] += 1
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold-root", required=True, type=Path)
    ap.add_argument("--snapshot", required=True, type=Path)
    ap.add_argument("--repo", required=True, type=Path, help="git repo holding d06af11 and b794902 (read-only use)")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    from upstream_harness.model import is_abstain
    metrics.is_abstain = is_abstain

    require_complete(a.gold_root, ("topic", "location"), "all")
    tracks = {t: GoldTrack(a.gold_root, t) for t in ("topic", "location")}
    man = json.loads(tracks["topic"].manifest_path.read_text(encoding="utf-8"))
    want = man["snapshot_sha256"]
    assert json.loads(tracks["location"].manifest_path.read_text(encoding="utf-8"))["snapshot_sha256"] == want
    got = sha256_file(a.snapshot)
    if got != want:
        sys.exit(f"STOP: snapshot sha256 mismatch {got} != {want}")
    inputs = {"snapshot_sha256": got}
    for t, tr in tracks.items():
        fr = json.loads(tr.freeze_path.read_text(encoding="utf-8"))
        assert fr["labels_sha256"] == sha256_file(tr.labels_path) and fr["history_sha256"] == sha256_file(tr.history_path)
        inputs[t] = {"labels_sha256": fr["labels_sha256"], "history_sha256": fr["history_sha256"],
                     "cases_sha256": sha256_file(tr.cases_path), "split_sha256": sha256_file(tr.split_path)}
    tmp = Path(tempfile.mkdtemp(prefix="baseline-"))
    try:
        src = sqlite3.connect(f"file:{a.snapshot.as_posix()}?mode=ro", uri=True)
        copy = tmp / "copy.db"
        dst = sqlite3.connect(copy); src.backup(dst); src.close()
        db = dst

        # ---- map code + audit script (read-only extraction)
        code = tmp / "d06af11"; code.mkdir()
        import zipfile
        zp = tmp / "d06af11.zip"
        subprocess.run(["git", "-C", str(a.repo), "archive", "--format=zip", "-o", str(zp), MAP_COMMIT], check=True)
        zipfile.ZipFile(zp).extractall(code)
        audit = tmp / "audit.py"
        audit.write_bytes(subprocess.run(["git", "-C", str(a.repo), "show", f"{AUDIT_COMMIT}:evaluations/geolocation/2026-11-02/audit.py"],
                                         capture_output=True, check=True).stdout)
        if sha256_file(audit) != AUDIT_SHA:
            sys.exit("STOP: audit.py sha256 mismatch")
        env = dict(os.environ, PYTHONPATH=str(code), HF_HUB_OFFLINE="1", PYTHONIOENCODING="utf-8")
        audit_out = tmp / "audit-all.json"
        r = subprocess.run([sys.executable, str(audit), "--db", str(copy), "--sources", str(code / "config" / "sources.yaml"),
                            "--out", str(audit_out)], env=env, capture_output=True, text=True, cwd=str(tmp))
        if r.returncode:
            sys.exit("audit failed: " + r.stderr[-2000:])
        audit_rows = {x["development_id"]: x for x in json.loads(audit_out.read_text(encoding="utf-8"))}
        inputs["audit_all_json_sha256"] = sha256_file(audit_out)
        inputs["audit_py_sha256"] = AUDIT_SHA
        inputs["map_code_commit"] = MAP_COMMIT

        result = {"inputs": inputs, "note": __doc__.strip().splitlines()[0], "tracks": {}}
        details = {}
        for t, tr in tracks.items():
            ids_all = tr.split_ids("all")
            langs = case_lang(db, ids_all)
            prim, sec = tr.load_primary(), tr.load_final()
            preds, stored = {}, {}
            for i in ids_all:
                if t == "topic":
                    et = db.execute("select event_type from events where id=?", (i,)).fetchone()[0]
                    stored[i] = et
                    preds[i] = (None if et in UNTYPED else et, 0.0)
                else:
                    x = audit_rows[i]
                    c = (x.get("point_country") or "NONE") if x["shown"] else "NONE"
                    stored[i] = {"country": c, "shown": x["shown"], "point_country": x.get("point_country"),
                                 "stored_place": x.get("stored_place"), "reason": x.get("frontend_reason")}
                    preds[i] = (c, 0.0)
            tres = {}
            for split in ("development", "acceptance", "all"):
                ids = tr.split_ids(split)
                ev = evaluate(t, preds, langs, prim, sec, ids)
                recs = ev.pop("_records")
                for basis in ("primary", "secondary"):
                    errs = collections.Counter()
                    for r_ in recs:
                        g = r_["gold"][basis]
                        p = "ABSTAIN" if is_abstain(t, r_["label"]) else r_["label"]
                        if g != p:
                            errs[f"{g} -> {p}"] += 1
                    ev[basis]["error_pairs_top"] = errs.most_common(12)
                    ev[basis]["n_errors"] = sum(errs.values())
                tres[split] = ev
                if split == "all":
                    details[t] = [{"case": r_["case"], "lang": r_["lang"], "pred": r_["label"],
                                   "gold_primary": r_["gold"]["primary"], "gold_secondary": r_["gold"]["secondary"],
                                   "stored": stored[r_["case"]]} for r_ in recs]
            tres["_gold_agreement_primary_vs_secondary"] = sum(prim[i][("event_country" if t == "location" else "action_type")] ==
                                                               sec[i][("event_country" if t == "location" else "action_type")] for i in ids_all)
            result["tracks"][t] = tres
        # stored types outside the gold taxonomy vocabulary
        vocab = set(tracks["topic"].vocabulary()["action_types"])
        result["tracks"]["topic"]["_stored_types_outside_taxonomy"] = sorted(
            {d["pred"] for d in details["topic"] if d["pred"] and d["pred"] not in vocab})
        db.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    a.out.mkdir(parents=True, exist_ok=True)
    b = (json.dumps(result, sort_keys=True, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    (a.out / "baseline-results.json").write_bytes(b)
    d = (json.dumps(details, sort_keys=True, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    (a.out / "baseline-case-outputs.json").write_bytes(d)
    print("results sha256", sha256_bytes(b)); print("case outputs sha256", sha256_bytes(d))


if __name__ == "__main__":
    main()
