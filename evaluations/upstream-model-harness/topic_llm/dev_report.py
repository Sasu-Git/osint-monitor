"""Development-split report for the T4(b) LLM screen. Development only (SplitGuard('calibration')); reads the item-output
cache (no LLM call), the calibration record written by `run calibrate --rule`, and run-meta.json.
Usage (cwd = evaluations/upstream-model-harness):
  python -m topic_llm.dev_report --gold-root G --features F --calibration C --out-dir results/llm-screen-20261213"""
import argparse, collections, json, math, re
from pathlib import Path
from upstream_harness.common import sha256_file
from upstream_harness.features import load_features
from upstream_harness.gold import GoldTrack
from upstream_harness.metrics import build_records, evaluate_basis
from upstream_harness.model import Bands
from upstream_harness.splits import SplitGuard
from . import spec
from .aliases import normalise_actor
from .model import TopicLlm
from .parse import _roles, item_votes


def wilson(k: int, n: int, z: float = 1.959964):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def plain(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def make_match(norm):
    def match(a, b):
        a, b = norm(a), norm(b)
        return bool(a and b and (a == b or a in b or b in a))
    return match


def prf(pred, gold, match, norm):
    gold = [g for g in gold if norm(g) not in ("", "unknown")]
    return (sum(any(match(p, g) for g in gold) for p in pred), len(pred),
            sum(any(match(p, g) for p in pred) for g in gold), len(gold))


def f1(p, r):
    return None if p is None or r is None else (2 * p * r / (p + r) if p + r else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold-root", type=Path, required=True)
    ap.add_argument("--features", type=Path, required=True)
    ap.add_argument("--calibration", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    a = ap.parse_args()
    sg = SplitGuard(GoldTrack(a.gold_root, "topic"), "calibration")
    feats = load_features(a.features)
    cal = json.loads(a.calibration.read_text(encoding="utf-8"))
    bands = Bands(**cal["bands"])
    model = TopicLlm(a.out_dir / "item-outputs.jsonl", allow_call=False)
    assert cal["model_id"] == model.model_id and cal["features_hash"] == feats["content_hash"]
    ana = {i: model.analyse(feats["cases"][str(i)]) for i in sg.case_ids}
    prim, sec = sg.labels("primary"), sg.labels("secondary")
    recs = build_records({i: (ana[i]["label"], ana[i]["score"]) for i in ana}, bands, prim, sec, feats, "topic")
    rep = {"n_development": len(recs), "bands": cal["bands"], "model_id": model.model_id,
           "calibration_sha256": sha256_file(a.calibration), "features_hash": feats["content_hash"], "per_basis": {}}
    for basis, lab in (("primary", prim), ("secondary", sec)):
        ev = evaluate_basis(recs, basis, "topic")
        out = {}
        for view in ("high_medium", "all_typed"):
            v = ev[view]
            out[view] = {k: v[k] for k in ("n", "emitted", "correct", "coverage", "precision", "recall")}
            out[view]["precision_wilson"] = wilson(v["correct"], v["emitted"])
            out[view]["coverage_wilson"] = wilson(v["emitted"], v["n"])
            out[view]["by_language"] = {}
            for lg in ("en", "es", "it"):
                rs = [r for r in recs if r["lang"] == lg]
                vv = evaluate_basis(rs, basis, "topic")[view]
                out[view]["by_language"][lg] = {"n": vv["n"], "emitted": vv["emitted"], "correct": vv["correct"],
                                                "precision": vv["precision"], "coverage": vv["coverage"],
                                                "precision_wilson": wilson(vv["correct"], vv["emitted"])}
        # per class for other / out_of_scope / unknown (unknown = abstention incl. CONFLICTING_ITEMS / LOW_EVIDENCE)
        pc = {}
        for c in ("other", "out_of_scope"):
            pred = [i for i in ana if ana[i]["label"] == c]
            tp = [i for i in pred if lab[i]["action_type"] == c]
            sup = [i for i in ana if lab[i]["action_type"] == c]
            pc[c] = {"predicted": len(pred), "tp": len(tp), "support": len(sup),
                     "precision": len(tp) / len(pred) if pred else None, "recall": len(tp) / len(sup) if sup else None,
                     "precision_wilson": wilson(len(tp), len(pred)), "recall_wilson": wilson(len(tp), len(sup))}
        pred = [i for i in ana if ana[i]["label"] == "unknown"]
        tp = [i for i in pred if lab[i]["action_type"] == "unknown"]
        sup = [i for i in ana if lab[i]["action_type"] == "unknown"]
        pc["unknown_abstain"] = {"predicted": len(pred), "tp": len(tp), "support": len(sup),
                                 "precision": len(tp) / len(pred) if pred else None, "recall": len(tp) / len(sup) if sup else None,
                                 "reasons": dict(collections.Counter(ana[i]["abstain_reason"] for i in pred))}
        out["per_class"] = pc
        # intent: dev-level majority over voting items; a development with no voting item counts as a miss
        gold_i = {i: lab[i].get("intent") for i in ana if lab[i].get("intent") is not None}
        pred_i = {i: ana[i]["intent"] for i in gold_i}
        classes = sorted(set(gold_i.values()))
        per = {}
        for c in classes:
            sup = [i for i in gold_i if gold_i[i] == c]
            tp = [i for i in sup if pred_i[i] == c]
            pp = [i for i in gold_i if pred_i[i] == c]
            p_, r_ = (len(tp) / len(pp) if pp else None), len(tp) / len(sup)
            per[c] = {"support": len(sup), "tp": len(tp), "predicted": len(pp), "precision": p_, "recall": r_,
                      "f1": (f1(p_, r_) if p_ is not None else 0.0)}
        out["intent"] = {"n": len(gold_i), "accuracy": sum(pred_i[i] == gold_i[i] for i in gold_i) / len(gold_i),
                         "macro_f1_over_gold_classes": sum(v["f1"] for v in per.values()) / len(per), "per_class": per,
                         "confusion": {f"{g}->{p}": c for (g, p), c in sorted(collections.Counter(
                             (gold_i[i], pred_i[i]) for i in gold_i).items(), key=lambda x: str(x))},
                         "gold_intent_classes_absent_in_dev": [c for c in spec.INTENTS if c not in classes]}
        # roles: items of all voting items (t4a comparability); with and without alias normaliser
        roles = {}
        for tag, norm in (("no_alias", plain), ("alias", normalise_actor)):
            match = make_match(norm)
            roles[tag] = {}
            for role in ("agent", "target", "speaker"):
                tp_p = n_p = tp_g = n_g = 0
                for i in ana:
                    voting = [r for r in ana[i]["items"] if r is not None and item_votes(r)]
                    x = prf(_roles(voting)[role], lab[i].get(role) or [], match, norm)
                    tp_p += x[0]; n_p += x[1]; tp_g += x[2]; n_g += x[3]
                p_ = tp_p / n_p if n_p else None
                r_ = tp_g / n_g if n_g else None
                roles[tag][role] = {"precision": p_, "recall": r_, "f1": f1(p_, r_), "pred_n": n_p, "gold_n": n_g}
        out["roles"] = roles
        out["confusion_all_typed"] = ev["all_typed"]["confusion"]
        rep["per_basis"][basis] = out
    rep["abstain_reasons"] = dict(collections.Counter(ana[i]["abstain_reason"] or "typed" for i in ana))
    rep["item_flags"] = dict(collections.Counter(f for i in ana for r in ana[i]["items"] if r for f in r.get("flags", [])))
    em = sorted(((ana[i]["score"], i) for i in ana if ana[i]["label"] != "unknown"), reverse=True)
    rep["score_ranked_precision_descriptive"] = [
        {"top_k": k, **{b: sum(ana[i]["label"] == lab[i]["action_type"] for _, i in em[:k]) / len(em[:k])
                        for b, lab in (("primary", prim), ("secondary", sec))}} for k in (3, 5, 8, 10, 15, 20, 30, len(em)) if k <= len(em)]
    meta = a.out_dir / "run-meta.json"
    rep["run_meta"] = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else None
    rep["cases"] = [{"case": i, "lang": ana[i]["lang"], "label": ana[i]["label"], "abstain_reason": ana[i]["abstain_reason"],
                     "score": round(ana[i]["score"], 5), "gold_primary": prim[i]["action_type"], "gold_secondary": sec[i]["action_type"],
                     "intent_pred": ana[i]["intent"], "intent_gold": prim[i].get("intent")} for i in sorted(ana)]
    outp = a.out_dir / "dev-report.json"
    outp.write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"out": str(outp), "sha256": sha256_file(outp)}))


if __name__ == "__main__":
    main()
