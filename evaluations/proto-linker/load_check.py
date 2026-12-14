"""Load check for the owner's loose candidate rule (b), 2026-12-14. READ-ONLY. Reuses candidates.py, evidence.py,
proposers.py, prompt.py unchanged. No acceptance-half reads: replay-v1 pairs are excluded by matching cases.json item text
(both splits) against stratum-blind representative() output; key.json / labels are never opened.
Usage: load_check.py --count | --p1   (run one at a time; OLLAMA_URL set for --p1)
"""
from __future__ import annotations

import argparse, json, random, statistics, time
from collections import defaultdict
from datetime import timedelta

import candidates as C
import proposers as P
from common import HERE, RR, SEED, SNAPSHOT, L
from data import member_items
from sampler import Sampler

OUT = HERE / "outputs"
MAX_GAP_D, MIN_LOOKBACK_D, N_DAYS, CAP = 30, 30, 3, 20
BUDGET_S = 90 * 60


def build(snap, hubs):
    po = {e: C.nonhub_po(snap.principals.get(e, ()), hubs) for e in snap.dev}
    inv = defaultdict(list)
    for e, s in po.items():
        for k in s:
            inv[k].append(e)
    pairs = {}  # (a,b) -> day of b
    for b in snap.dev:
        tb = snap.dev[b]["t0"]
        cand = set()
        for k in po[b]:
            for a in inv[k]:
                ta = snap.dev[a]["t0"]
                if a != b and ta < tb and (tb - ta) <= timedelta(days=MAX_GAP_D):
                    cand.add(a)
        for a in cand:
            pairs[(a, b)] = tb.date()
    return po, pairs


def pct(v, q):
    v = sorted(v)
    return v[int(round(q * (len(v) - 1)))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--p1", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    hubs = C.load_hubs()
    with L.open_snapshot(SNAPSHOT) as conn:
        snap = L.Snapshot(conn, load_vectors=a.p1)
        assert set(snap.hubs) == set(hubs), "hub list differs from frozen hubs.json"
        po, pairs = build(snap, hubs)
        d0 = min(v["t0"] for v in snap.dev.values()).date()
        d1 = max(v["t0"] for v in snap.dev.values()).date()
        first_ok = d0 + timedelta(days=MIN_LOOKBACK_D)
        days = [first_ok + timedelta(days=i) for i in range((d1 - first_ok).days + 1)]
        per = defaultdict(int)
        for (_, b), d in pairs.items():
            per[d] += 1
        cnt = [per.get(d, 0) for d in days]
        res = {"snapshot_sha256": L.SNAPSHOT_SHA256, "n_developments": len(snap.dev), "span": [str(d0), str(d1)],
               "first_eligible_day": str(first_ok), "n_eligible_days": len(days), "n_pairs_total": len(pairs),
               "median": statistics.median(cnt), "mean": round(statistics.mean(cnt), 1), "p90": pct(cnt, .9),
               "max": max(cnt), "max_day": str(days[cnt.index(max(cnt))]), "zero_days": sum(1 for c in cnt if c == 0),
               "per_day": {str(d): c for d, c in zip(days, cnt)}}
        if a.count:
            (OUT / "load-check-counts.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
            print({k: v for k, v in res.items() if k != "per_day"})
            return
        # ---- P1 on 3 seeded days
        rng = random.Random(SEED)
        pool = [d for d in days if per.get(d, 0) >= 1]
        sel = sorted(rng.sample(pool, N_DAYS))
        print("selected", sel, [per[d] for d in sel], flush=True)
        cases = json.loads((RR / "links" / "cases.json").read_text(encoding="utf-8"))["cases"]
        sig = lambda it: json.dumps(it, sort_keys=True, ensure_ascii=False)
        replay = {(sig(c["a"]["items"]), sig(c["b"]["items"])) for c in cases}
        rep = lambda dev: sig([{k: v for k, v in it.items() if k != "_id"} for it in snap.representative(dev, 3)])
        samp = Sampler(); samp.start()
        t_start = time.perf_counter()
        summary, rows = {}, []
        lf = open(OUT / "load-check-p1.jsonl", "w", encoding="utf-8", newline="\n")
        for d in sel:
            dpairs = sorted(p for p, dd in pairs.items() if dd == d)
            keep, excl = [], 0
            for (x, y) in dpairs:
                if (rep(x), rep(y)) in replay:
                    excl += 1
                else:
                    keep.append((x, y))
            t_day = time.perf_counter()
            labs = defaultdict(int); st = defaultdict(int); walls = []
            for (x, y) in keep:
                if time.perf_counter() - t_start > BUDGET_S:
                    labs["NOT_RUN"] += 1
                    continue
                shared = C.shared_principals(po[x], po[y])
                gap = (snap.dev[y]["t0"] - snap.dev[x]["t0"]).total_seconds() / 86400
                ai, bi = member_items(conn, snap, x), member_items(conn, snap, y)
                ps = P.EV.extract_evidence(ai, bi, shared, gap)
                ash = [{k: v for k, v in it.items() if k != "_id"} for it in snap.representative(x, 3)]
                bsh = [{k: v for k, v in it.items() if k != "_id"} for it in snap.representative(y, 3)]
                try:
                    r = P.p1_propose(ash, bsh, ps, gap)
                except Exception as e:
                    r = {"label": "PENDING", "quote": "", "status": f"call_error:{type(e).__name__}", "passages": ps,
                         "timing": {"wall_s": 0}}
                labs[r["label"]] += 1; st[r["status"]] += 1
                if r["timing"]["wall_s"]:
                    walls.append(r["timing"]["wall_s"])
                lf.write(json.dumps({"day": str(d), "dev_a": x, "dev_b": y, "shared": [k[0] for k in shared], "gap_days": round(gap, 2),
                                     "a_items": ash, "b_items": bsh, "label": r["label"], "status": r["status"], "quote": r["quote"],
                                     "wall_s": round(r["timing"]["wall_s"], 2)}, ensure_ascii=False) + "\n")
                lf.flush()
            prop = sum(labs[k] for k in C_LINK)
            summary[str(d)] = {"candidates": len(dpairs), "excluded_replay_v1": excl, "run": len(keep), "labels": dict(labs),
                               "status": dict(st), "proposals": prop, "overflow_vs_cap20": max(0, prop - CAP),
                               "wall_total_s": round(time.perf_counter() - t_day, 1),
                               "call_median_s": round(statistics.median(walls), 2) if walls else None,
                               "call_p90_s": round(pct(walls, .9), 2) if walls else None, "n_calls": len(walls)}
            print(d, summary[str(d)], flush=True)
        lf.close()
        res.update({"selected_days": [str(d) for d in sel], "days": summary, "cap": CAP, "seed": SEED,
                    "wall_total_s": round(time.perf_counter() - t_start, 1), "sampler": samp.finish(), "prompt_version": P.PR.PROMPT_VERSION})
        del res["per_day"]
        (OUT / "load-check-p1.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(res["sampler"])


C_LINK = ["SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE"]
if __name__ == "__main__":
    main()
