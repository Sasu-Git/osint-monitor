"""One-time binary score of frozen P1 on replay-v3 (SPEC section 8). NOT RUN until the owner has labelled and labels are frozen.

    PYTHONPATH=<worktree> <main .venv python> score_v3.py        refuses unless labels-freeze.json exists and matches labels.yaml + history

Binary reading: P1 "linked" = SAME_EPISODE | FOLLOW_UP_SAME_STORYLINE | RECURRING_SEPARATE_OCCURRENCE; "not linked" = DIFFERENT.
Owner "link" = the same three labels. CANNOT_TELL excluded from every precision denominator.
Bar A (gate): linked precision >= 0.90 (point estimate), Wilson 95% CI reported.
Bar 1 (gate, carried over): false links on owner-DIFFERENT pairs <= 0.05. Estimators reported side by side (sample and pool-weighted,
as in score_v2.py); which one gates is not fixed by the ruling: OWNER REVIEW NEEDED, no verdict is printed for Bar 1 beyond each figure's comparison.
Basis: first answer per case (blind primary) and final labels, both reported; if they give different verdicts it is flagged.
"""
import collections
import hashlib
import json
import math
import sys
from pathlib import Path

LINKS = {"SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE"}
BAR_A = 0.90
BAR_1 = 0.05


def wilson(k, n, z=1.959964):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)


def score(key, gold, name, p1_diff_pool):
    """key: {case_id: key row}; gold: {case_id: label}; p1_diff_pool: number of P1-DIFFERENT pairs in the pool (S2 weight)."""
    out = {"basis": name}
    s1 = [c for c, k in key.items() if k["stratum"] == "S1"]
    assert all(key[c]["p1_label"] in LINKS for c in s1)
    den = [c for c in s1 if gold[c] != "CANNOT_TELL"]
    k = sum(gold[c] in LINKS for c in den)
    out["bar_A"] = {"k": k, "n": len(den), "cannot_tell_excluded": len(s1) - len(den),
                    "precision": round(k / len(den), 3) if den else None, "wilson95": wilson(k, len(den)),
                    "verdict": ("INCONCLUSIVE" if not den else ("PASS" if k / len(den) >= BAR_A else "FAIL")), "bar": BAR_A,
                    "owner_label_of_P1_linked": dict(collections.Counter(gold[c] for c in s1)),
                    "by_p1_type": {t: {"k": sum(gold[c] in LINKS for c in den if key[c]["p1_label"] == t),
                                       "n": sum(1 for c in den if key[c]["p1_label"] == t)} for t in sorted(LINKS)},
                    "false_links": [(c, gold[c]) for c in den if gold[c] not in LINKS]}
    diff = [c for c in key if gold[c] == "DIFFERENT"]
    fl = [c for c in diff if key[c]["p1_label"] in LINKS]
    sm = {"false_links": len(fl), "n_owner_DIFFERENT": len(diff), "rate": round(len(fl) / len(diff), 3) if diff else None,
          "wilson95": wilson(len(fl), len(diff)), "bar": BAR_1, "meets_bar": (len(fl) / len(diff) <= BAR_1) if diff else None,
          "note": "sample over-represents P1 links (S1 = all proposals)"}
    s2 = [c for c in key if key[c]["stratum"] == "S2"]
    d1 = sum(gold[c] == "DIFFERENT" for c in s1)
    d2 = (sum(gold[c] == "DIFFERENT" for c in s2) * p1_diff_pool / len(s2)) if s2 else 0.0
    pw = {"false_links": d1, "est_owner_DIFFERENT_pairs_in_pool": round(d1 + d2, 1),
          "rate": round(d1 / (d1 + d2), 3) if d1 + d2 else None, "bar": BAR_1,
          "meets_bar": (d1 / (d1 + d2) <= BAR_1) if d1 + d2 else None,
          "note": "S1 is the whole P1-linked pool; S2 (sample of P1-DIFFERENT) weighted to the pool; PENDING pairs not sampled"}
    out["bar_1"] = {"sample": sm, "pool_weighted": pw, "gating_estimator": "OWNER REVIEW NEEDED"}
    miss = [c for c in s2 if gold[c] in LINKS]
    out["S2_missed_links"] = {"k": len(miss), "n": len(s2), "by_label": dict(collections.Counter(gold[c] for c in miss)), "cases": miss}
    out["S3_controls"] = dict(collections.Counter(gold[c] for c in key if key[c]["stratum"] == "S3"))
    return out


def load(H):
    import yaml
    fr = json.loads((H / "labels-freeze.json").read_text(encoding="utf-8"))
    for f, h in (("labels.yaml", fr["labels_sha256"]), ("label-history.jsonl", fr["history_sha256"])):
        if hashlib.sha256((H / f).read_bytes()).hexdigest() != h:
            sys.exit(f"STOP: {f} differs from labels-freeze.json")
    kd = json.loads((H / "key.json").read_text(encoding="utf-8"))
    key = {k["case_id"]: k for k in kd["cases"]}
    final = {c: v["label"] for c, v in yaml.safe_load((H / "labels.yaml").read_text(encoding="utf-8")).items()}
    first = {}
    for line in (H / "label-history.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        first.setdefault(r["case"], r["label"])
    assert set(key) == set(final) == set(first), "label set does not cover every case"
    return key, final, first, kd["p1_by_label"]["DIFFERENT"]


def main():
    H = Path(__file__).resolve().parent
    if not (H / "labels-freeze.json").exists():
        sys.exit("REFUSED: labels are not frozen (labels-freeze.json missing); score_v3.py is a one-time score of frozen labels")
    key, final, first, pdiff = load(H)
    res = [score(key, first, "first answer (blind primary)", pdiff), score(key, final, "final labels", pdiff)]
    res.append({"basis_agreement": {"bar_A_verdicts": [r["bar_A"]["verdict"] for r in res],
                                    "flag": res[0]["bar_A"]["verdict"] != res[1]["bar_A"]["verdict"]}})
    (H / "score-v3.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
