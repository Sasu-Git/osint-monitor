"""One-time score of frozen P1 on replay-v2 (SPEC section 8). Gate: bar 2 only. Bar 1 and the rest are reported."""
import json, math, sys, collections, yaml
from pathlib import Path
H = Path(__file__).parent
key = json.load(open(H / "key.json", encoding="utf-8"))
key = {k["case_id"]: k for k in (key["cases"] if "cases" in key else key.values())} if isinstance(key, dict) and "LV001" not in key else key
final = yaml.safe_load(open(H / "labels.yaml", encoding="utf-8"))
first = {}
for l in open(H / "label-history.jsonl", encoding="utf-8"):
    r = json.loads(l); first.setdefault(r["case"], r)
LINKS = {"SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE"}

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)

def score(gold, name):
    out = {"basis": name}
    fu = [c for c, k in key.items() if k["p1_label"] == "FOLLOW_UP_SAME_STORYLINE" and gold[c]["label"] != "CANNOT_TELL"]
    ok = sum(gold[c]["label"] == "FOLLOW_UP_SAME_STORYLINE" for c in fu)
    out["bar2"] = {"k": ok, "n": len(fu), "precision": round(ok / len(fu), 3), "ci": wilson(ok, len(fu)), "pass": ok / len(fu) >= 0.70,
                   "gold_of_proposed_FU": dict(collections.Counter(gold[c]["label"] for c in key if key[c]["p1_label"] == "FOLLOW_UP_SAME_STORYLINE"))}
    for lab in ("SAME_EPISODE", "RECURRING_SEPARATE_OCCURRENCE"):
        p = [c for c, k in key.items() if k["p1_label"] == lab and gold[c]["label"] != "CANNOT_TELL"]
        out[f"precision_{lab}"] = {"k": sum(gold[c]["label"] == lab for c in p), "n": len(p)}
    p = [c for c, k in key.items() if k["p1_label"] in LINKS and gold[c]["label"] != "CANNOT_TELL"]
    out["any_link_precision"] = {"k": sum(gold[c]["label"] in LINKS for c in p), "n": len(p)}
    diff = [c for c in key if gold[c]["label"] == "DIFFERENT"]
    fl = [c for c in diff if key[c]["p1_label"] in LINKS]
    out["bar1_sample"] = {"k": len(fl), "n": len(diff), "rate": round(len(fl) / len(diff), 3), "ci": wilson(len(fl), len(diff)),
                          "note": "sample over-represents P1 links (S1 = all proposals); see pool-weighted"}
    # pool-weighted: S1 is the whole proposal pool (57/57); S2 sampled 57 of 165 P1-DIFFERENT; PENDING 8 not sampled
    s2 = [c for c in key if key[c]["stratum"] == "S2"]
    s1 = [c for c in key if key[c]["stratum"] == "S1"]
    d_s1 = sum(gold[c]["label"] == "DIFFERENT" for c in s1); fl_s1 = sum(gold[c]["label"] == "DIFFERENT" for c in s1)
    d_s2 = sum(gold[c]["label"] == "DIFFERENT" for c in s2) * 165 / len(s2)
    out["bar1_pool_weighted"] = {"false_links": fl_s1, "est_DIFFERENT_pairs": round(d_s1 + d_s2, 1), "rate": round(fl_s1 / (d_s1 + d_s2), 3)}
    miss = [c for c in s2 if gold[c]["label"] in LINKS]
    out["S2_missed_links"] = {"k": len(miss), "n": len(s2), "by_label": dict(collections.Counter(gold[c]["label"] for c in miss)), "cases": miss}
    s3 = [c for c in key if key[c]["stratum"] == "S3"]
    out["S3_controls"] = dict(collections.Counter(gold[c]["label"] for c in s3))
    out["false_FU"] = [(c, gold[c]["label"]) for c in key if key[c]["p1_label"] == "FOLLOW_UP_SAME_STORYLINE" and gold[c]["label"] not in ("FOLLOW_UP_SAME_STORYLINE", "CANNOT_TELL")]
    return out

res = [score(final, "final (A1)"), score({c: {"label": first[c]["label"]} for c in key}, "first answer")]
json.dump(res, open(H / "score-v2.json", "w", encoding="utf-8"), indent=1)
print(json.dumps(res, indent=1))
