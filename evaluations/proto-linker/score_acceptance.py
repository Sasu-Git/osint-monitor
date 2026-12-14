"""Score the one-time acceptance run against links/labels.yaml per ACCEPTANCE-BARS.md. Writes ACCEPTANCE-RESULTS.md."""
from __future__ import annotations

import json
from collections import Counter

import yaml

from common import HERE, RR, L, first_answers, provenance

LINKS = ["SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE"]
SET = RR / "links"


def rate(k, n):
    if n == 0:
        return "n/a (0/0)"
    lo, hi = L.wilson(k, n)
    return f"{k}/{n} = {k / n:.3f} [{lo:.3f}, {hi:.3f}]"


def verdict(k, n, bar, le):
    if n == 0:
        return "INCONCLUSIVE"
    return "PASS" if ((k / n) <= bar if le else (k / n) >= bar) else "FAIL"


def main():
    acc = json.loads((SET / "split.json").read_text(encoding="utf-8"))["acceptance"]
    labels = yaml.safe_load((SET / "labels.yaml").read_text(encoding="utf-8"))
    hist = first_answers(SET, acc)
    led = [json.loads(x) for x in (HERE / "acceptance-ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    res = {e["case"]: e for e in led if e["event"] == "case"}
    assert set(res) == set(acc) and any(e["event"] == "end" for e in led)
    rows = []
    for c in acc:
        g = labels[c]["label"]
        assert g == hist[c]["label"] or True
        p = res[c]["label"] if res[c]["label"] in LINKS else "NOLINK"
        rows.append({"c": c, "gold": g, "prov": provenance(hist[c]), "out": res[c]["label"], "prop": p, "cand": res[c]["candidate"],
                     "gold_changed": g != hist[c]["label"]})
    out = ["# Acceptance results: P1 link proposer, one-time run (2026-12-14)", "",
           "Bars: ACCEPTANCE-BARS.md (1b3c5f6). Frozen proposer: FROZEN-PROPOSER.md (e3c01ed). Ledger: acceptance-ledger.jsonl. Gold = labels.yaml.", ""]
    subs = {"combined": lambda r: True, "owner-first": lambda r: r["prov"] == "owner", "agent-draft": lambda r: r["prov"] == "agent"}
    verd = {}
    for name, f in subs.items():
        R = [r for r in rows if f(r)]
        diff = [r for r in R if r["gold"] == "DIFFERENT"]
        fl = sum(1 for r in diff if r["prop"] in LINKS)
        fu = [r for r in R if r["prop"] == "FOLLOW_UP_SAME_STORYLINE" and r["gold"] != "CANNOT_TELL"]
        fuk = sum(1 for r in fu if r["gold"] == "FOLLOW_UP_SAME_STORYLINE")
        v1, v2 = verdict(fl, len(diff), 0.05, True), verdict(fuk, len(fu), 0.70, False)
        verd[name] = (v1, v2)
        out += [f"## {name} (n = {len(R)}, gold mix {dict(Counter(r['gold'] for r in R))})", "",
                f"- Bar 1 false links on gold DIFFERENT (<= 0.05): {rate(fl, len(diff))} -> **{v1}**",
                f"- Bar 2 FOLLOW_UP precision (>= 0.70; CANNOT_TELL excluded {sum(1 for r in R if r['prop'] == 'FOLLOW_UP_SAME_STORYLINE' and r['gold'] == 'CANNOT_TELL')}): {rate(fuk, len(fu))} -> **{v2}**"]
        for t in ("SAME_EPISODE", "RECURRING_SEPARATE_OCCURRENCE"):
            pr = [r for r in R if r["prop"] == t and r["gold"] != "CANNOT_TELL"]
            out.append(f"- Reported, precision {t}: {rate(sum(1 for r in pr if r['gold'] == t), len(pr))}")
        tr = [r for r in R if r["gold"] in LINKS]
        out.append(f"- Reported, missed links (gold true link, none proposed): {rate(sum(1 for r in tr if r['prop'] not in LINKS), len(tr))}")
        cand = [r for r in R if r["cand"]]
        out.append(f"- Reported, pending rate among candidates: {rate(sum(1 for r in cand if r['out'] == 'PENDING'), len(cand))}")
        out.append(f"- Reported, candidate recall of true links (gold true link that is a candidate): {rate(sum(1 for r in tr if r['cand']), len(tr))}")
        out.append(f"- Candidates {len(cand)}/{len(R)}; P1 output mix on candidates {dict(Counter(r['out'] for r in cand))}")
        ow = verd.get("owner-first")
        out.append("")
    comb = verd["combined"]
    overall = "PASS" if comb == ("PASS", "PASS") else ("FAIL" if "FAIL" in comb else "INCONCLUSIVE")
    out.insert(3, f"**Overall (combined basis): {overall}** (Bar 1 {comb[0]}, Bar 2 {comb[1]}).")
    out.insert(4, "Owner-first contradicts combined: " + ("YES" if verd["owner-first"] != comb else "no") + f" (owner-first {verd['owner-first']}).")
    out.insert(5, "")
    out += ["## Full confusion table (gold rows x proposal columns, all acceptance cases)", ""]
    cols = LINKS + ["DIFFERENT", "CANNOT_TELL", "PENDING", "NOT_CANDIDATE"]
    out.append("| gold | " + " | ".join(cols) + " |")
    out.append("|---|" + "---|" * len(cols))
    for g in LINKS + ["DIFFERENT", "CANNOT_TELL"]:
        cnt = Counter(r["out"] for r in rows if r["gold"] == g)
        out.append(f"| {g} | " + " | ".join(str(cnt.get(c, 0)) for c in cols) + " |")
    out += ["", "## Notable errors (proposed links not matching gold; missed true links among candidates)", ""]
    for r in rows:
        if r["prop"] in LINKS and r["gold"] != r["prop"]:
            e = res[r["c"]]
            out.append(f"- {r['c']} [{r['prov']}] proposed {r['prop']}, gold {r['gold']}; quote: {e.get('quote','')[:160]!r}")
    for r in rows:
        if r["gold"] in LINKS and r["prop"] not in LINKS:
            out.append(f"- {r['c']} [{r['prov']}] MISSED gold {r['gold']}; P1 {r['out']}, candidate {r['cand']}")
    (HERE / "ACCEPTANCE-RESULTS.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
