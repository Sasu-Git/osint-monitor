"""Score history retrieval on history DEVELOPMENT cases only (O5): precision@1/2/3 for principal-overlap, embedding,
links-first (P0 and P1 proposals as links, then embedding). Strict relevant = explains; lenient = explains or partial.
Owner-first cases (HX001 only) are acceptance-split, so the development half has none: reported as n = 0."""
from __future__ import annotations

import json
from collections import Counter, defaultdict

from common import HERE, LINK_LABELS, L, load_history_dev

OUT = HERE / "outputs"
KS = (1, 2, 3)


def rankings(sig, p1):
    """method -> {case: [cand ids best first]}."""
    res = defaultdict(dict)
    for cid, c in sig.items():
        cs = c["cands"]
        emb = lambda k: -(cs[k]["emb_cos"] if cs[k]["emb_cos"] is not None else -9)
        res["principal-overlap"][cid] = sorted(cs, key=lambda k: (-cs[k]["n_shared_principals"], -_ts(cs[k]["t"]), k))
        res["embedding"][cid] = sorted(cs, key=lambda k: (emb(k), k))
        res["links-first (P0)"][cid] = sorted(cs, key=lambda k: (cs[k]["p0"]["label"] == "PENDING", emb(k), k))
        if p1 is not None:
            is_link = lambda k: p1.get((cid, k), {}).get("label") in LINK_LABELS
            res["links-first (P1)"][cid] = sorted(cs, key=lambda k: (not is_link(k), emb(k), k))
    return res


def _ts(s):
    from datetime import datetime
    return datetime.fromisoformat(s).timestamp()


def pk(rank, marks, rel, k):
    top = rank[:k]
    return sum(1 for c in top if marks.get(c) in rel)


def main():
    dev = load_history_dev()
    sig = json.loads((OUT / "history-signals.json").read_text(encoding="utf-8"))
    p1 = None
    if (OUT / "history-p1.jsonl").exists():
        p1 = {}
        for line in (OUT / "history-p1.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            p1[(r["case"], r["cand"])] = r
    R = rankings(sig, p1)
    md = []
    nrun = sum(1 for r in (p1 or {}).values() if r["label"] != "NOT_RUN")
    complete = {c for c in sig if p1 is not None and all(p1.get((c, k), {}).get("label", "NOT_RUN") != "NOT_RUN" for k in sig[c]["cands"])}
    for sub, restrict in (("owner-first", False), ("agent-draft", False), ("combined", False), ("agent-draft, cases with complete P1 only", True)):
        ids = [c for c, d in dev.items() if (sub.startswith("combined") or sub.startswith("agent") == (d["prov"] == "agent"))
               and (not restrict or c in complete)]
        md += [f"### {sub} (history DEV, n cases = {len(ids)})", ""]
        if not ids:
            md += ["No development case of this provenance (HX001, the only owner-first case, is in the acceptance split)." if sub == "owner-first" else "No cases.", ""]
            continue
        md += ["| method | relevance | P@1 | P@2 | P@3 |", "|---|---|---|---|---|"]
        for rel_name, rel in (("strict (explains)", {"explains"}), ("lenient (explains or partial)", {"explains", "partial"})):
            for method, rk in R.items():
                if method == "links-first (P1)" and not restrict:
                    continue
                cells = []
                for k in KS:
                    macro = sum(pk(rk[c], dev[c]["marks"], rel, k) / k for c in ids) / len(ids)
                    hit = sum(pk(rk[c], dev[c]["marks"], rel, k) for c in ids)
                    lo, hi = L.wilson(hit, k * len(ids))
                    cells.append(f"{macro:.2f} ({hit}/{k * len(ids)}; Wilson [{lo:.2f}, {hi:.2f}])")
                md.append(f"| {method} | {rel_name} | " + " | ".join(cells) + " |")
            base = sum(1 for c in ids for m in dev[c]["marks"].values() if m in rel)
            md.append(f"| base rate, any candidate | {rel_name} | {base}/{5 * len(ids)} = {base / (5 * len(ids)):.2f} | | |")
        md.append("")
        yield_ = defaultdict(lambda: [0, 0, 0])
        for c in ids:
            for kc in dev[c]["key"]["candidates"]:
                m = dev[c]["marks"][kc["cand_id"]]
                y = yield_[kc["method"]]
                y[0] += 1
                y[1] += m == "explains"
                y[2] += m in ("explains", "partial")
        md += ["Per-source yield (candidates shown): " + "; ".join(
            f"{m}: n {v[0]}, explains {v[1]}, explains+partial {v[2]}" for m, v in sorted(yield_.items())), ""]
    n_link_p0 = sum(1 for c in sig.values() for x in c["cands"].values() if x["p0"]["label"] != "PENDING")
    md.append(f"P0 proposed a link for {n_link_p0} of {sum(len(c['cands']) for c in sig.values())} candidate items; "
              f"P1 calls completed {nrun}" + (f", link labels {sum(1 for r in p1.values() if r['label'] in LINK_LABELS)}" if p1 else "") + ".")
    (OUT / "score-history.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
