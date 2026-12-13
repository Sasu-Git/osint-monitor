"""Score stored (production) Development-growth decisions against frozen long-horizon identity gold.
Read-only. No thresholds, no verdicts (SPEC O5). Run: HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> python score_long_horizon.py"""
import hashlib, json, math, re, shutil, sqlite3, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path
import yaml

D = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
SNAP = Path(sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\EugenioVardiero\osint-monitor\data\eval\upstream-gold-20261123\gold-snap.db")
SNAP_SHA = "7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c"

def sha_lf(p):
    b = Path(p).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()

def sha_raw(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

# ---- 1. hash checks
checks, ok = [], True
freeze_md = (D / "SPEC-FREEZE.md").read_text(encoding="utf-8")
for m in re.finditer(r"\| `([\w.\-]+)` \| `([0-9a-f]{64})`", freeze_md):
    f, h = m.groups(); got = sha_lf(D / f)
    checks.append((f, h, got, got == h)); ok &= got == h
lf = json.loads((D / "labels-freeze.json").read_text())
for f, key in (("labels.yaml", "labels_sha256"), ("label-history.jsonl", "history_sha256")):
    got_lf, got_raw = sha_lf(D / f), sha_raw(D / f)
    good = lf[key] in (got_lf, got_raw)
    checks.append((f, lf[key], got_lf if lf[key] == got_lf else got_raw, good)); ok &= good
man = json.loads((D / "manifest.json").read_text())
if not ok:
    print(json.dumps(checks, indent=1)); sys.exit("HASH MISMATCH: stop")

# ---- inputs
key = {c["case_id"]: c for c in json.loads((D / "key.json").read_text(encoding="utf-8"))["cases"]}
cases = {c["case_id"]: c for c in json.loads((D / "cases.json").read_text(encoding="utf-8"))["cases"]}
split = json.loads((D / "split.json").read_text())
final = {k: v["label"] for k, v in yaml.safe_load((D / "labels.yaml").read_text(encoding="utf-8")).items()}
first, nhist = {}, Counter()
for line in (D / "label-history.jsonl").read_text(encoding="utf-8").splitlines():
    r = json.loads(line); nhist[r["case"]] += 1; first.setdefault(r["case"], r["label"])
assert set(key) == set(final) == set(first) == set(split) and len(key) == 157

# ---- stored decision from snapshot (sha verified, backup-API copy)
assert sha_raw(SNAP) == SNAP_SHA, "snapshot sha mismatch"
tmp = tempfile.mkdtemp()
src = sqlite3.connect(f"file:{SNAP.as_posix()}?mode=ro", uri=True); dst = sqlite3.connect(Path(tmp) / "c.db"); src.backup(dst); src.close()
item2ev = defaultdict(set)
for e, i in dst.execute("select event_id, item_id from event_items"): item2ev[i].add(e)
dst.close(); shutil.rmtree(tmp, ignore_errors=True)

def maj(items):
    c = Counter(e for i in items for e in item2ev.get(i, ()))
    if not c: return None
    top = max(c.values())
    return sorted(e for e, n in c.items() if n == top)[0] if c.most_common(1)[0][1] * 2 > len(items) else None

kept = {}
for cid, k in key.items():
    ma, mb = maj(k["a_items"]), maj(k["b_items"])
    kept[cid] = ma is not None and ma == mb   # SPEC s6: majority of B in same Development as majority of A

SAME = {"strict": {"SAME_EPISODE"}, "sens": {"SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE"}}

def wilson(k, n, z=1.96):
    if n == 0: return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]

def rate(k, n):
    return {"k": k, "n": n, "rate": round(k / n, 3) if n else None, "wilson95": wilson(k, n)}

def metrics(ids, labels, same):
    ids = [i for i in ids if labels[i] != "CANNOT_TELL"]
    ns = [i for i in ids if labels[i] not in same]; sm = [i for i in ids if labels[i] in same]
    om = rate(sum(kept[i] for i in ns), len(ns)); osp = rate(sum(not kept[i] for i in sm), len(sm))
    be = round((om["rate"] + osp["rate"]) / 2, 3) if om["rate"] is not None and osp["rate"] is not None else None
    dev_ns = {key[i]["development_id"] for i in ns}; dev_c = {key[i]["development_id"] for i in ns if kept[i]}
    devs = {key[i]["development_id"] for i in ids}
    cm = {"gold_same": {"kept": sum(kept[i] for i in sm), "separated": sum(not kept[i] for i in sm)},
          "gold_not_same": {"kept": sum(kept[i] for i in ns), "separated": sum(not kept[i] for i in ns)}}
    byl = {l: rate(sum(kept[i] for i in ids if labels[i] == l), sum(1 for i in ids if labels[i] == l))
           for l in ("FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE", "DIFFERENT") if l not in same}
    def by(attr):
        o = {}
        for v in sorted({key[i][attr] for i in ids}):
            s = [i for i in ids if key[i][attr] == v]
            o[v] = {"over_merge": rate(sum(kept[i] for i in s if labels[i] not in same), sum(1 for i in s if labels[i] not in same)),
                    "over_split": rate(sum(not kept[i] for i in s if labels[i] in same), sum(1 for i in s if labels[i] in same)),
                    "n_cases": len(s)}
        return o
    return {"n_cases_scored": len(ids), "n_developments": len(devs), "gold_counts": dict(Counter(labels[i] for i in ids)),
            "over_merge": om, "over_split": osp, "balanced_error": be,
            "dev_level_contamination": rate(len(dev_c), len({key[i]['development_id'] for i in ids})),
            "dev_with_not_same": len(dev_ns), "confusion": cm, "over_merge_by_gold_label": byl,
            "by_band": by("band"), "by_stratum": by("stratum")}

def popw(ids, labels, same):
    """stratum-weighted population estimate (all split only): weight = pool / (devs in stratum * cases of dev)."""
    ids = [i for i in ids if labels[i] != "CANNOT_TELL"]
    devs = defaultdict(set); cpd = Counter()
    for i in ids: devs[key[i]["stratum"]].add(key[i]["development_id"]); cpd[key[i]["development_id"]] += 1
    w = {i: key[i]["stratum_pool_size"] / len(devs[key[i]["stratum"]]) / cpd[key[i]["development_id"]] for i in ids}
    ns = [i for i in ids if labels[i] not in same]; sm = [i for i in ids if labels[i] in same]
    return {"over_merge_w": round(sum(w[i] * kept[i] for i in ns) / sum(w[i] for i in ns), 3),
            "over_split_w": round(sum(w[i] * (not kept[i]) for i in sm) / sum(w[i] for i in sm), 3) if sm else None,
            "note": "descriptive; pool sizes are whole-pool, strata drawn without replacement, no interval"}

splits = {"development": [c for c in key if split[c] == "development"], "acceptance": [c for c in key if split[c] == "acceptance"], "all": list(key)}
res = {"hash_checks": [{"file": f, "expected": h, "got": g, "ok": o} for f, h, g, o in checks], "snapshot_sha256_ok": True,
       "stored_decision_kept_together": {"kept": sum(kept.values()), "of": len(kept)},
       "first_vs_final_changes": {"cases_changed": sum(first[c] != final[c] for c in key),
                                  "changed": {c: [first[c], final[c]] for c in key if first[c] != final[c]},
                                  "history_rows": sum(nhist.values())},
       "cannot_tell": {b: {s: sum(lab[c] == "CANNOT_TELL" for c in ids) for s, ids in splits.items()} for b, lab in (("primary", first), ("final", final))},
       "verdicts": "none (no approved or PROPOSED threshold, SPEC O5)", "results": {}}
for bname, lab in (("primary_first_answer", first), ("secondary_final", final)):
    for sname, same in SAME.items():
        for sp, ids in splits.items():
            r = metrics(ids, lab, same)
            if sp == "all": r["population_weighted"] = popw(ids, lab, same)
            res["results"][f"{bname}|{sname}|{sp}"] = r
# disagreements (primary, strict, acceptance)
dis = []
for c in splits["acceptance"]:
    if first[c] != "CANNOT_TELL" and first[c] not in SAME["strict"] and kept[c]:
        dis.append({"case": c, "gold": first[c], "system": "KEPT_TOGETHER", "band": key[c]["band"], "dev": key[c]["development_id"],
                    "a": cases[c]["a"]["items"][0]["title"][:70], "b": cases[c]["b"]["items"][0]["title"][:70]})
    elif first[c] in SAME["strict"] and not kept[c]:
        dis.append({"case": c, "gold": first[c], "system": "SEPARATED", "band": key[c]["band"], "dev": key[c]["development_id"],
                    "a": cases[c]["a"]["items"][0]["title"][:70], "b": cases[c]["b"]["items"][0]["title"][:70]})
res["acceptance_disagreements_primary_strict"] = dis
(OUT / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
print("ok", len(dis))

# ---- RESULTS.md
def f(x): return f"{x['k']}/{x['n']} = {x['rate']:.3f} [{max(0, x['wilson95'][0]):.3f}, {x['wilson95'][1]:.3f}]" if x["n"] else "0/0 n/a"
L = ["# Long-horizon Development identity: stored-system scoring", "",
     "Scored: stored (production) Development membership of snapshot 2026-11-23 (sha verified), against frozen gold. No threshold exists (SPEC O5): **no verdicts**.",
     "Reproduce: `score_long_horizon.py`; data in `results.json`. All frozen-file hashes and labels-freeze hashes verified (10/10 OK).", "",
     f"Stored decision recomputed from snapshot `event_items` per SPEC s6 (majority of B in Development of majority of A): kept together {sum(kept.values())}/157. "
     f"Separated: {', '.join(c for c in key if not kept[c])}.",
     f"CANNOT_TELL excluded (0 development, 5 acceptance; same cases on primary and final). First-vs-final changes: {res['first_vs_final_changes']['cases_changed']} (LH099 DIFFERENT -> SAME_EPISODE); history rows 158.", "",
     "Rates: over-merge = not-same kept together / not-same; over-split = SAME_EPISODE separated / SAME_EPISODE. Wilson 95%. Case-level; Development-level contamination = Developments with >=1 not-same case kept / scored Developments.", ""]
for bname in ("primary_first_answer", "secondary_final"):
    for sname in ("strict", "sens"):
        L += [f"## {bname}, {'same = SAME_EPISODE' if sname == 'strict' else 'sensitivity: same = SAME_EPISODE + FOLLOW_UP'}", "",
              "| split | scored | gold same / not-same | over-merge | over-split | balanced err | Dev contamination |", "|---|---|---|---|---|---|---|"]
        for sp in ("development", "acceptance", "all"):
            v = res["results"][f"{bname}|{sname}|{sp}"]; c = v["confusion"]
            L.append(f"| {sp} | {v['n_cases_scored']} | {sum(c['gold_same'].values())} / {sum(c['gold_not_same'].values())} | {f(v['over_merge'])} | {f(v['over_split'])} | {v['balanced_error']} | {f(v['dev_level_contamination'])} |")
        L += ["", "Confusion (gold x system) kept / separated: " + "; ".join(f"{sp}: same {v['confusion']['gold_same']['kept']}/{v['confusion']['gold_same']['separated']}, not-same {v['confusion']['gold_not_same']['kept']}/{v['confusion']['gold_not_same']['separated']}" for sp in ("development", "acceptance", "all") for v in [res["results"][f"{bname}|{sname}|{sp}"]]), ""]
v = res["results"]["primary_first_answer|strict|all"]
L += ["## Primary, strict, all: gold label counts and breakdowns", "", f"Gold counts: {v['gold_counts']}", "", "Over-merge by gold label: " + "; ".join(f"{k} {f(x)}" for k, x in v["over_merge_by_gold_label"].items()), "",
      "| band / stratum | n cases | over-merge | over-split |", "|---|---|---|---|"]
for grp in ("by_band", "by_stratum"):
    for k, x in v[grp].items(): L.append(f"| {k} | {x['n_cases']} | {f(x['over_merge'])} | {f(x['over_split'])} |")
pw = v["population_weighted"]
L += ["", f"Stratum-weighted (descriptive, no interval): over-merge {pw['over_merge_w']}, over-split {pw['over_split_w']}. Pool sizes are whole-pool; weight = pool / (Developments in stratum x cases of Development).", "",
      "## Baseline note", "",
      "Stored decisions equal the unguarded baseline: the sample is drawn from stored Developments, so every case is kept together by construction except the separated case(s) above. "
      "Over-split 0 is structural, not a quality finding. Over-merge ~1 equals the not-same share of gold.", "",
      f"## Acceptance disagreements, primary basis, strict ({len(dis)} total, all in results.json; first 30 shown)", "",
      "case | gold | system | band | dev | A gist -> B gist"]
for d in dis[:30]: L.append(f"{d['case']} | {d['gold']} | {d['system']} | {d['band'][:2]} | D{d['dev']} | {d['a']} -> {d['b']}")
L += ["", "## Not scored / owner decisions", "", "- O5: no guard thresholds; no verdicts given.", "- No guard replay exists here; only stored decisions are scored.", "- Population-weighted numbers: scheme is the scorer's choice (spec gives only 'use pool sizes'); descriptive only."]
(OUT / "RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
