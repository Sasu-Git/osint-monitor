"""Score P0/P1 and the candidate rules on links DEVELOPMENT cases only. No pass bars exist (O6): no verdicts."""
from __future__ import annotations

import json
from collections import Counter

import candidates as C
from common import HERE, LINK_LABELS, RR, L, load_links_dev

OUT = HERE / "outputs"
SUBSETS = {"owner-first": lambda p: p == "owner", "agent-draft": lambda p: p == "agent", "combined": lambda p: True}


def pct(k, n):
    if n == 0:
        return "n/a (0/0)"
    lo, hi = L.wilson(k, n)
    return f"{k}/{n} = {k / n:.2f} [{lo:.2f}, {hi:.2f}]"


def metrics(rows, label_key):
    """rows: [(gold, proposal_label)]; proposal in LINK_LABELS | PENDING | DIFFERENT | CANNOT_TELL | NOT_RUN."""
    out = {}
    n = len(rows)
    out["n"] = n
    out["gold_mix"] = dict(Counter(g for g, _ in rows))
    for t in LINK_LABELS:
        prop = [g for g, p in rows if p == t]
        ex = sum(1 for g in prop if g == "CANNOT_TELL")
        sc = [g for g in prop if g != "CANNOT_TELL"]
        out[f"prec_{t}"] = (sum(1 for g in sc if g == t), len(sc), ex)
    anyprop = [g for g, p in rows if p in LINK_LABELS]
    sc = [g for g in anyprop if g != "CANNOT_TELL"]
    out["prec_any_link"] = (sum(1 for g in sc if g in LINK_LABELS), len(sc), len(anyprop) - len(sc))
    diff = [p for g, p in rows if g == "DIFFERENT"]
    out["false_on_DIFFERENT"] = (sum(1 for p in diff if p in LINK_LABELS), len(diff))
    out["pending"] = (sum(1 for _, p in rows if p == "PENDING"), n)
    out["nonlink_outputs"] = dict(Counter(p for _, p in rows if p in ("DIFFERENT", "CANNOT_TELL")))
    out["not_run"] = sum(1 for _, p in rows if p == "NOT_RUN")
    true = [(g, p) for g, p in rows if g in LINK_LABELS]
    out["missed"] = (sum(1 for _, p in true if p not in LINK_LABELS), len(true))
    return out


def fmt(m):
    L_ = []
    L_.append(f"| cases | {m['n']} (gold mix {m['gold_mix']}) |")
    for t in LINK_LABELS:
        k, n, ex = m[f"prec_{t}"]
        L_.append(f"| precision {t} | {pct(k, n)} ; proposed {k + 0 if False else n + ex}, gold CANNOT_TELL excluded {ex} |")
    k, n, ex = m["prec_any_link"]
    L_.append(f"| precision, any true link (supplementary) | {pct(k, n)} ; excluded CANNOT_TELL {ex} |")
    L_.append(f"| false links on gold DIFFERENT | {pct(*m['false_on_DIFFERENT'])} |")
    L_.append(f"| pending rate (PENDING output) | {pct(*m['pending'])} ; other non-link outputs {m['nonlink_outputs']} ; not run {m['not_run']} |")
    L_.append(f"| missed links (gold true link, no link proposed) | {pct(*m['missed'])} |")
    return "\n".join(["| metric | value |", "|---|---|"] + L_)


def main():
    dev = load_links_dev()
    p0 = json.loads((OUT / "links-p0.json").read_text(encoding="utf-8"))
    p1 = {}
    if (OUT / "links-p1.jsonl").exists():
        for line in (OUT / "links-p1.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            p1[r["case"]] = r
    pools = json.loads((RR / "links" / "manifest.json").read_text(encoding="utf-8"))["pools"]
    P = {"S1": pools["S1_STRICT"], "S2": pools["S2_NEAR"], "S3": pools["S3_RANDOM_7d"]}
    N3_30 = pools["S3_no_shared_principal_30d"]
    md = ["## Links DEV: candidate recall (links/SPEC.md section 7)", ""]
    sc = {"S1_STRICT": "S1", "S2_NEAR": "S2", "S3_RANDOM": "S3"}
    for sub, f in SUBSETS.items():
        cases = [(sc[d["key"]["stratum"]], d["gold"] in LINK_LABELS) for d in dev.values() if f(d["prov"]) and d["gold"] != "CANNOT_TELL"]
        ct = sum(1 for d in dev.values() if f(d["prov"]) and d["gold"] == "CANNOT_TELL")
        n = {s: sum(1 for c in cases if c[0] == s) for s in P}
        t = {s: sum(1 for c in cases if c[0] == s and c[1]) for s in P}
        md.append(f"**{sub}**: labelled non-CANNOT_TELL n = {n}, true links t = {t}, CANNOT_TELL excluded {ct}; "
                  f"rates p = " + ", ".join(f"{s} {t[s]}/{n[s]}" for s in P))
        md.append("")
        md.append("| rule | recall (pool-weighted) | 95% stratified bootstrap | sensitivity, N3 = 30-day pool 1,658,280 |")
        md.append("|---|---|---|---|")
        for rule, name in (("strict", "strict (>= 2 shared non-hub PERSON/ORG)"), ("loose", "loose (>= 1)")):
            pt = C.recall_point(P, n, t, rule)
            bt = C.recall_bootstrap(P, cases, rule)
            s30 = C.recall_point(P, n, t, rule, N3_30)
            b30 = C.recall_bootstrap(P, cases, rule, N3_30)
            f2 = lambda x: "n/a" if x is None else f"{x:.3f}"
            ci = lambda b: "n/a" if b is None else f"[{b[0]:.3f}, {b[1]:.3f}] ({b[2]} valid resamples)"
            md.append(f"| {name} | {f2(pt)} | {ci(bt)} | {f2(s30)} {ci(b30)} |")
        md.append("")
    md += ["Pools: " + json.dumps(P) + ". Dev rates per stratum feed the whole-snapshot pool weights, as SPEC section 7 defines.", ""]
    # proposers
    for gate in ("strict", "loose"):
        for pname, getp in (("P0", lambda c: p0[c]["label"]), ("P1", lambda c: p1[c]["label"] if c in p1 else "NOT_RUN")):
            if pname == "P1" and not p1:
                continue
            for sub, f in SUBSETS.items():
                ids = [c for c, d in dev.items() if f(d["prov"]) and p0[c][gate]]
                rows = [(dev[c]["gold"], getp(c)) for c in ids]
                md += [f"## {pname}, {gate} candidate gate, {sub}", "", fmt(metrics(rows, pname)), ""]
    (OUT / "score-links.md").write_text("\n".join(md), encoding="utf-8")
    if p1:
        st = Counter(r.get("status") for r in p1.values())
        print("p1 status", dict(st))
    print("\n".join(md)[:6000])


if __name__ == "__main__":
    main()
