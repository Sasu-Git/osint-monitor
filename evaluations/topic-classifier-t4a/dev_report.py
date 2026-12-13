"""Development-split report for topic_t4a. Restricted to the development split through SplitGuard('calibration');
acceptance ids/labels are never requested. Usage (cwd = evaluations/upstream-model-harness):
  python ../topic-classifier-t4a/dev_report.py --gold-root G --features F --calibration C --out OUT.json"""
import argparse, collections, json, re
from pathlib import Path
from upstream_harness.common import sha256_file
from upstream_harness.features import load_features
from upstream_harness.gold import GoldTrack
from upstream_harness.metrics import build_records, evaluate_basis
from upstream_harness.model import Bands
from upstream_harness.splits import SplitGuard
from topic_t4a.model import factory


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def match(a, b):
    a, b = norm(a), norm(b)
    return bool(a and b and (a == b or a in b or b in a))


def prf(pred, gold):
    pred, gold = [p for p in pred], [g for g in gold if norm(g) not in ("", "unknown")]
    tp_p = sum(any(match(p, g) for g in gold) for p in pred)
    tp_g = sum(any(match(p, g) for p in pred) for g in gold)
    return tp_p, len(pred), tp_g, len(gold)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold-root", type=Path, required=True)
    ap.add_argument("--features", type=Path, required=True)
    ap.add_argument("--calibration", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    gold = GoldTrack(a.gold_root, "topic")
    sg = SplitGuard(gold, "calibration")
    feats = load_features(a.features)
    cal = json.loads(a.calibration.read_text(encoding="utf-8"))
    bands = Bands(**cal["bands"])
    model = factory()
    assert cal["model_id"] == model.model_id and cal["features_hash"] == feats["content_hash"]
    ana = {i: model.analyse(feats["cases"][str(i)]) for i in sg.case_ids}
    preds = {i: (ana[i]["label"], ana[i]["score"]) for i in ana}
    prim, sec = sg.labels("primary"), sg.labels("secondary")
    recs = build_records(preds, bands, prim, sec, feats, "topic")
    rep = {"n_development": len(recs), "bands": cal["bands"], "calibration_sha256": sha256_file(a.calibration),
           "model_id": model.model_id, "features_hash": feats["content_hash"],
           "per_basis": {b: evaluate_basis(recs, b, "topic") for b in ("primary", "secondary")}}
    # all-typed per language/basis are inside evaluate_basis (by_language). Extra diagnostics below.
    rep["abstain"] = {"by_reason": dict(collections.Counter(a_["abstain_reason"] or "typed" for a_ in ana.values())),
                      "by_language": {}}
    for lang in ("en", "es", "it"):
        c = [a_ for a_ in ana.values() if a_["lang"] == lang]
        rep["abstain"]["by_language"][lang] = {"n": len(c), "unknown_rate": sum(a_["label"] == "unknown" for a_ in c) / len(c),
                                               "reasons": dict(collections.Counter(a_["abstain_reason"] or "typed" for a_ in c))}
    # intent: model intent = majority over used items; scored where gold intent is not null
    def intent_acc(basis_labels):
        ok = n = 0
        per = collections.Counter(); tot = collections.Counter()
        for i, a_ in ana.items():
            g = basis_labels[i].get("intent")
            used = [r["intent"] for r in a_["items"] if r["used"]]
            if g is None or not used:
                continue
            pred = collections.Counter(used).most_common(1)[0][0]
            n += 1; ok += pred == g; tot[g] += 1; per[(g, pred)] += 1
        return {"n": n, "correct": ok, "accuracy": ok / n if n else None,
                "gold_dist": dict(tot), "confusion": {f"{g}->{p}": c for (g, p), c in per.items()}}
    rep["intent"] = {"primary": intent_acc(prim), "secondary": intent_acc(sec)}
    # roles (diagnostic): item roles aggregated over all used items of the development
    from topic_t4a.model import _aggregate_roles
    roles = {}
    for basis, lab in (("primary", prim), ("secondary", sec)):
        roles[basis] = {}
        for role in ("agent", "target", "speaker"):
            tp_p = n_p = tp_g = n_g = 0
            for i, a_ in ana.items():
                used = [r for r in a_["items"] if r["used"]]
                pred = _aggregate_roles(used)[role]
                x = prf(pred, lab[i].get(role) or [])
                tp_p += x[0]; n_p += x[1]; tp_g += x[2]; n_g += x[3]
            p = tp_p / n_p if n_p else None; r_ = tp_g / n_g if n_g else None
            f1 = 2 * p * r_ / (p + r_) if p and r_ else 0.0 if (p is not None and r_ is not None) else None
            roles[basis][role] = {"precision": p, "recall": r_, "f1": f1, "pred_n": n_p, "gold_n": n_g}
    rep["roles_diagnostic"] = roles
    # descriptive score-ranked precision curve over emitted dev cases (NOT a threshold or a gate)
    em = sorted(((ana[i]["score"], i) for i in ana if ana[i]["label"] != "unknown"), reverse=True)
    curve = []
    for k in (3, 5, 8, 10, 15, 20, 30, len(em)):
        top = [i for _, i in em[:k]]
        curve.append({"top_k": k, **{b: sum(ana[i]["label"] == lab[i]["action_type"] for i in top) / len(top)
                                      for b, lab in (("primary", prim), ("secondary", sec))}})
    rep["score_ranked_precision_descriptive"] = curve
    rep["cases"] = [{"case": i, "lang": ana[i]["lang"], "label": ana[i]["label"], "abstain_reason": ana[i]["abstain_reason"],
                     "score": round(ana[i]["score"], 5), "gold_primary": prim[i]["action_type"],
                     "gold_secondary": sec[i]["action_type"], "intent": ana[i]["intent"]} for i in sorted(ana)]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"out": str(a.out), "sha256": sha256_file(a.out)}))


if __name__ == "__main__":
    main()
