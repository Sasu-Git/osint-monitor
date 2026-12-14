"""Stage 3: score on the DEVELOPMENT half only (25 cases). No pass bars exist; nothing here gives a verdict.
Reads features-dev.json, l1-dev.json and the development owner labels (first answer per case). Writes scores-dev.json and
scores-dev.md (tables embedded in RESULTS-DEV.md)."""
from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path

import common
import lanes
from common import LANE_SET, TRIGGERS, wilson

HERE = Path(__file__).resolve().parent
SHORT = {"MAIN_UPDATE": "MAIN", "NOTABLE": "NOTABLE", "AWAITING_CORROBORATION": "AWAIT"}


def fmt(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.2f} [{lo:.2f}, {hi:.2f}]" if n else "0/0"


def confusion(owner, pred, cases):
    t = {o: Counter() for o in LANE_SET}
    for c in cases:
        t[owner[c]][pred[c]] += 1
    return t


def conf_md(t):
    rows = ["| owner \\ proposed | MAIN | NOTABLE | AWAIT | n |", "|---|---|---|---|---|"]
    for o in LANE_SET:
        rows.append(f"| {SHORT[o]} | {t[o]['MAIN_UPDATE']} | {t[o]['NOTABLE']} | {t[o]['AWAITING_CORROBORATION']} | {sum(t[o].values())} |")
    return "\n".join(rows)


def lane_pr_md(t):
    rows = ["| lane | recall (owner-L -> L) | precision (proposed L -> owner L) |", "|---|---|---|"]
    for l in LANE_SET:
        k = t[l][l]
        n_owner = sum(t[l].values())
        n_pred = sum(t[o][l] for o in LANE_SET)
        rows.append(f"| {SHORT[l]} | {fmt(k, n_owner)} | {fmt(k, n_pred)} |")
    return "\n".join(rows)


def main():
    feats = json.loads((HERE / "features-dev.json").read_text(encoding="utf-8"))["cases"]
    l1 = json.loads((HERE / "l1-dev.json").read_text(encoding="utf-8"))
    labels = common.load_dev_labels()
    cases = sorted(feats)
    assert set(cases) == set(common.dev_ids()) == set(labels), "dev-only violation"
    owner = {c: labels[c]["lane"] for c in cases}
    out, md = {"n": len(cases)}, []

    # ---- mechanical AWAITING step
    aw = {c: lanes.awaiting(feats[c]["n_lineages"], feats[c]["fired"]) for c in cases}
    tp = sum(aw[c] and owner[c] == "AWAITING_CORROBORATION" for c in cases)
    fp = sum(aw[c] and owner[c] != "AWAITING_CORROBORATION" for c in cases)
    fn = sum(not aw[c] and owner[c] == "AWAITING_CORROBORATION" for c in cases)
    tn = sum(not aw[c] and owner[c] != "AWAITING_CORROBORATION" for c in cases)
    acc = tp + tn
    md.append("## AWAITING step alone (mechanical: lineages < threshold; threshold 3 when T1-T5/T7 fired, else 2)\n")
    md.append(f"- accuracy {fmt(acc, len(cases))}\n- owner AWAITING recall {fmt(tp, tp + fn)}; precision of AWAITING {fmt(tp, tp + fp)}\n"
              f"- 2x2 (rows owner, cols step): AWAITING/aw {tp}, AWAITING/not {fn}, other/aw {fp}, other/not {tn}")
    out["awaiting"] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "accuracy": acc / len(cases)}
    # ablations (descriptive, not tuning): fixed threshold 2 / no collapse / stored count
    abl = {}
    for name, fn_ in {
        "threshold fixed 2 (no trigger raise)": lambda c: feats[c]["n_lineages"] < 2,
        "no O1 collapse, trigger raise": lambda c: feats[c]["n_lineages_no_collapse"] < lanes.threshold(feats[c]["fired"]),
        "stored source_count, trigger raise": lambda c: feats[c]["stored_source_count"] < lanes.threshold(feats[c]["fired"]),
        "stored source_count, fixed 2": lambda c: feats[c]["stored_source_count"] < 2,
    }.items():
        a = sum(fn_(c) == (owner[c] == "AWAITING_CORROBORATION") for c in cases)
        abl[name] = a
    out["awaiting_ablations"] = abl
    md.append("\nVariants (descriptive): " + "; ".join(f"{k}: {fmt(v, len(cases))}" for k, v in abl.items()))
    md.append("\nOwner AWAITING cases and the step input:\n\n| case | owner | lineages | no-collapse | stored source_count | fired | threshold | step |\n|---|---|---|---|---|---|---|---|")
    for c in cases:
        f = feats[c]
        md.append(f"| {c} | {SHORT[owner[c]]} | {f['n_lineages']} | {f['n_lineages_no_collapse']} | {f['stored_source_count']} | "
                  f"{','.join(sorted(f['fired'])) or '-'} | {lanes.threshold(f['fired'])} | {'AWAIT' if aw[c] else 'pass'} |")

    # ---- L0: choose N on dev only
    passed = [c for c in cases if not aw[c] and owner[c] in ("MAIN_UPDATE", "NOTABLE")]
    sweep = {}
    for n in range(1, 9):
        sweep[n] = sum(lanes.l0_lane(feats[c]["fired"], feats[c]["new_lineages_24h"], n) == owner[c] for c in passed)
    best = max(sweep.values())
    n_star = min(n for n, v in sweep.items() if v == best)       # ties -> smallest N
    out["l0_sweep"] = {"cases": len(passed), "correct_by_N": sweep, "N": n_star}
    md.append(f"\n## L0 N selection (development only; {len(passed)} cases that pass the step and are owner MAIN/NOTABLE)\n")
    md.append("| N | correct MAIN/NOTABLE |\n|---|---|\n" + "\n".join(f"| {n} | {v}/{len(passed)} |" for n, v in sweep.items()))
    md.append(f"\nChosen N = {n_star} (highest dev accuracy, ties to smallest N). Chosen on the same 25 cases it is scored on: optimistic.")

    # ---- proposals
    l0 = {c: ("AWAITING_CORROBORATION" if aw[c] else lanes.l0_lane(feats[c]["fired"], feats[c]["new_lineages_24h"], n_star)) for c in cases}
    l1r = l1["cases"]
    l1_ok = {c for c in cases if l1r.get(c, {}).get("ok")}
    l1p = {c: ("AWAITING_CORROBORATION" if aw[c] else l1r[c]["lane"]) for c in cases if c in l1_ok or aw[c]}
    for name, pred in (("L0 (rules)", l0), ("L1 (qwen3:4b)", l1p)):
        cs = [c for c in cases if c in pred]
        t = confusion(owner, pred, cs)
        out[name] = {o: dict(t[o]) for o in LANE_SET}
        md.append(f"\n## Pipeline lane confusion, {name} ({len(cs)} cases scored)\n\n" + conf_md(t) + "\n\n" + lane_pr_md(t))
        miss = sum(pred[c] == "AWAITING_CORROBORATION" for c in cs if owner[c] == "MAIN_UPDATE")
        md.append(f"\nOwner MAIN sent to AWAITING (missed material changes): {fmt(miss, sum(owner[c] == 'MAIN_UPDATE' for c in cs))}")
        # by stored class
        rows = ["\n| stored class | n | lane correct |", "|---|---|---|"]
        for cl in ("confirmed", "probable", "possible"):
            cc = [c for c in cs if feats[c]["stored_class"] == cl]
            rows.append(f"| {cl} | {len(cc)} | {sum(pred[c] == owner[c] for c in cc)} |")
        md.append("\n".join(rows))
        rows = ["\n| size tier | n | lane correct |", "|---|---|---|"]
        for tier in ("S_2_3", "M_4_10", "L_11_plus"):
            cc = [c for c in cs if feats[c]["size_tier"] == tier]
            rows.append(f"| {tier} | {len(cc)} | {sum(pred[c] == owner[c] for c in cc)} |")
        md.append("\n".join(rows))
        # MAIN/NOTABLE only, independent of the step
    md.append("\n## MAIN vs NOTABLE, proposer alone (owner MAIN/NOTABLE cases, any step result)\n")
    mn = [c for c in cases if owner[c] in ("MAIN_UPDATE", "NOTABLE")]
    for name, f in (("L0", lambda c: lanes.l0_lane(feats[c]["fired"], feats[c]["new_lineages_24h"], n_star)),
                    ("L1", lambda c: l1r[c]["lane"] if l1r.get(c, {}).get("ok") else None)):
        ok = sum(f(c) == owner[c] for c in mn)
        md.append(f"- {name}: {fmt(ok, len(mn))}; proposed MAIN {sum(f(c) == 'MAIN_UPDATE' for c in mn)} of {len(mn)}; owner MAIN {sum(owner[c] == 'MAIN_UPDATE' for c in mn)}")

    # ---- trigger agreement
    md.append("\n## Trigger agreement vs owner high_consequence (T6 not offered to the owner)\n\n"
              "| trigger | owner has | detected | hit | miss | extra | recall | precision |\n|---|---|---|---|---|---|---|---|")
    trig = {}
    for t in TRIGGERS:
        own = {c for c in cases if t in labels[c]["high_consequence"]}
        det = {c for c in cases if t in feats[c]["fired"]}
        hit, miss, extra = len(own & det), len(own - det), len(det - own)
        trig[t] = {"owner": len(own), "detected": len(det), "hit": hit, "miss": miss, "extra": extra}
        md.append(f"| {t} | {len(own)} | {len(det)} | {hit} | {miss} | {extra} | {fmt(hit, len(own)) if own else 'n/a'} | {fmt(hit, len(det)) if det else 'n/a'} |")
    none_own = {c for c in cases if labels[c]["high_consequence"] == ["NONE"]}
    none_clean = {c for c in none_own if not feats[c]["fired"]}
    md.append(f"\nOwner NONE: {len(none_own)} cases; detector fired nothing on {len(none_clean)} of them. T6 flag set on {sum(feats[c]['T6_flag'] for c in cases)}/{len(cases)} cases (logged only).")
    out["triggers"] = trig

    # ---- changes_assessment
    md.append("\n## changes_assessment agreement\n")
    ca_rows = {}
    for name, f in (("L0 (derived: MAIN->yes, NOTABLE->no)", lambda c: {"MAIN_UPDATE": "yes", "NOTABLE": "no"}.get(l0[c])),
                    ("L1 (own output)", lambda c: l1r.get(c, {}).get("changes_assessment"))):
        yn = [c for c in cases if labels[c]["changes_assessment"] in ("yes", "no")]
        ok = sum(f(c) == labels[c]["changes_assessment"] for c in yn)
        unc = [c for c in cases if labels[c]["changes_assessment"] == "unclear"]
        md.append(f"- {name}: yes/no agreement {fmt(ok, len(yn))}; owner `unclear` {len(unc)} cases, proposer said {dict(Counter(str(f(c)) for c in unc))}")
        ca_rows[name] = ok
    out["changes_assessment"] = ca_rows
    own_ca = Counter(labels[c]["changes_assessment"] for c in cases)
    md.append(f"- owner distribution: {dict(own_ca)}")

    # ---- L1 diagnostics + latency
    md.append("\n## L1 output quality, latency, memory\n")
    calls = [l1r[c] for c in cases if c in l1r]
    ok = [r for r in calls if r.get("ok")]
    md.append(f"- calls {len(calls)}, parsed {len(ok)}, failures {Counter(r.get('error') for r in calls if not r.get('ok'))}")
    qs = [r["quote_ok"] for r in ok if r["quote_ok"] is not None]
    md.append(f"- reason contains a quote: {sum(r['has_quote'] for r in ok)}/{len(ok)}; quotes found verbatim in shown text: {sum(qs)}/{len(qs)}")
    w = sorted(r["wall_s"] for r in calls)
    if w:
        md.append(f"- wall latency s: median {statistics.median(w):.1f}, p90 {w[int(0.9 * (len(w) - 1))]:.1f}, max {w[-1]:.1f}, total {sum(w):.0f}; "
                  f"first call (includes model load) {calls[0]['wall_s']:.1f}, load_duration {calls[0].get('load_s')}")
        md.append(f"- prompt tokens median {statistics.median(r['prompt_tokens'] for r in calls if r.get('prompt_tokens')):.0f}; generated tokens median {statistics.median(r['gen_tokens'] for r in calls if r.get('gen_tokens')):.0f}")
    peak = {}
    for r in calls:
        for k, v in (r.get("rss_mb") or {}).items():
            peak[k] = max(peak.get(k, 0), v)
    md.append(f"- process working set MB (peak over calls, tasklist): {peak}")
    md.append(f"- /api/ps after run: {[{k: m.get(k) for k in ('name', 'size', 'size_vram')} for m in l1.get('models_ps', [])]}")
    md.append(f"- run elapsed {l1.get('elapsed_s')} s; stopped early: {l1.get('stopped_early')}")
    md.append("\nL1 per case:\n\n| case | owner | L1 lane | L1 changes | quote ok | reason |\n|---|---|---|---|---|---|")
    for c in cases:
        r = l1r.get(c, {})
        md.append(f"| {c} | {SHORT[owner[c]]} | {r.get('lane')} | {r.get('changes_assessment')} | {r.get('quote_ok')} | {(r.get('reason') or r.get('error') or '')[:140].replace('|', '/')} |")
    (HERE / "scores-dev.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (HERE / "scores-dev.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
