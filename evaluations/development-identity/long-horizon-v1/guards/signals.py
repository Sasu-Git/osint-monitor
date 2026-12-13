"""Per-pair descriptive signals for all 157 long-horizon cases, computed from storage. NO labels are read or joined; no metric
against labels; nothing here is a threshold or a verdict.

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> signals.py --snapshot <gold-snap.db> [--out-dir .]

Case = side A (earlier founders) vs side B (later segment) of one stored Development (key.json: a_items, b_items). Features:
  time        gap_h (frozen), min/median gap between sides, side spans, item counts, Development size (frozen features)
  embedding   cosine of side centroids, max/min pairwise cosine (raw_items.embedding as stored)
  entities    Jaccard and counts of shared entities (all types; actor types; specific anchors), from item_entities
  places      Jaccard of GPE/LOC/FAC sets (as segment_items), gazetteer-containment compatibility of the sides
  sources     Jaccard of outlet sets, shared outlets
  headline    token Jaccard of pooled headlines (side vs side) and max pairwise
  segmentation  production pair test (development_segmentation) over all A x B pairs: share linked by the clusterer rule,
                share compatible_link, guard that cuts the rest (analysis_headline / headline_similarity / disjoint_locations);
                share of B items with a compatible link to any A item / to any earlier Development member.
The headline-similarity guard needs headline-only embeddings, which are not stored: they are recomputed with the production
embedding model (embed_texts, offline). If a feature cannot be computed for a case it is null and counted in the coverage.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as R  # noqa: E402

STOP = set("the a an of in on to for and or at by with from as is are was were be been has have had it its that this after over "
           "into amid about says say said new more than not but his her their they who what why how will can could".split())
ACTOR_TYPES = ("PERSON", "ORG", "GPE", "NORP")
LOCATION_TYPES = ("GPE", "LOC", "FAC")
ANCHOR_TYPES = ("PERSON", "ORG", "FAC", "PRODUCT", "EVENT", "WEAPON_SYSTEM", "FACILITY")


def toks(s):
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) >= 3 and w not in STOP}


def jac(a, b):
    return round(len(a & b) / len(a | b), 4) if (a or b) else None


def cos(a, b):
    d = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(a @ b) / d if d else None


def hrs(t0, t1):
    return (t1 - t0).total_seconds() / 3600.0


def entity_sets(conn, ids):
    out = defaultdict(lambda: defaultdict(set))
    ids = sorted(ids)
    for k in range(0, len(ids), 500):
        ch = ids[k:k + 500]
        q = ("select ie.item_id, e.id, e.entity_type from item_entities ie join entities e on e.id = ie.entity_id "
             f"where ie.item_id in ({','.join('?' * len(ch))})")
        for i, eid, et in conn.execute(q, ch):
            out[i][et].add(eid)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=R.DEFAULT_SNAP)
    ap.add_argument("--out-dir", default=str(R.GUARDS))
    a = ap.parse_args()
    hashes = R.verify_frozen_inputs()
    key = R.load_key()
    split = R.load_split()
    with R.Snapshot(a.snapshot) as snap:
        conn = snap.conn
        devs = sorted({k["development_id"] for k in key.values()})
        members = R.load_members(conn, devs)
        info = {i.id: i for ms in members.values() for i in ms}
        need_ids = sorted(info)
        print("developments", len(devs), "items", len(need_ids), flush=True)
        ents = entity_sets(conn, need_ids)

        from sqlalchemy import create_engine, event
        from sqlalchemy.orm import sessionmaker
        from osint_monitor.core.config import load_event_grouping_config
        from osint_monitor.processors.development_segmentation import (_cosine, compatible_link, incompatibility,
                                                                       places_compatible, segment_items)
        from osint_monitor.processors.clustering import _ClusterMember, _linked
        engine = create_engine(f"sqlite:///{snap.db_path.as_posix()}")

        @event.listens_for(engine, "connect")
        def _q(c, _):
            c.execute("PRAGMA query_only=ON")
        session = sessionmaker(bind=engine)()
        cfg = load_event_grouping_config().development_segmentation
        seg = {}
        for k in range(0, len(need_ids), 2000):
            seg.update(segment_items(session, need_ids[k:k + 2000], cfg))
        print("segment items", len(seg), flush=True)

        def link(x, y):
            sx, sy = seg[x], seg[y]
            return _linked(_ClusterMember(sx.id, sx.source, sx.title, sx.published_at, sx.vector),
                           _ClusterMember(sy.id, sy.source, sy.title, sy.published_at, sy.vector))

        rows = {}
        for cid in sorted(key):
            k = key[cid]
            A, B = k["a_items"], k["b_items"]
            ia, ib = [info[i] for i in A if i in info], [info[i] for i in B if i in info]
            r = {"case_id": cid, "split": split[cid], "development_id": k["development_id"], "stratum": k["stratum"], "band": k["band"],
                 "gap_h": k["gap_h"], "n_a": len(A), "n_b": len(B), "dev_size": k["development_features"]["size"],
                 "dev_span_h": k["development_features"]["span_h"]}
            ta, tb = [x.t for x in ia], [x.t for x in ib]
            if ta and tb:
                r["min_gap_h"] = round(hrs(max(ta), min(tb)), 2)
                r["median_gap_h"] = round(statistics.median(hrs(x, y) for x in ta for y in tb), 2)
                r["a_span_h"] = round(hrs(min(ta), max(ta)), 2)
                r["b_span_h"] = round(hrs(min(tb), max(tb)), 2)
            va = [x.vec for x in ia if x.vec is not None]
            vb = [x.vec for x in ib if x.vec is not None]
            if va and vb:
                cs = [cos(x, y) for x in va for y in vb]
                r["cos_centroid"] = round(cos(np.mean(va, 0), np.mean(vb, 0)), 4)
                r["cos_max"], r["cos_min"] = round(max(cs), 4), round(min(cs), 4)
            ea = {t: set().union(*[ents[i.id].get(t, set()) for i in ia]) if ia else set() for t in set(ACTOR_TYPES + LOCATION_TYPES + ANCHOR_TYPES)}
            eb = {t: set().union(*[ents[i.id].get(t, set()) for i in ib]) if ib else set() for t in ea}
            allA, allB = set().union(*ea.values()), set().union(*eb.values())
            if allA and allB:
                r["entity_jaccard"], r["entity_shared"] = jac(allA, allB), len(allA & allB)
                actA = set().union(*[ea[t] for t in ACTOR_TYPES]); actB = set().union(*[eb[t] for t in ACTOR_TYPES])
                ancA = set().union(*[ea[t] for t in ANCHOR_TYPES]); ancB = set().union(*[eb[t] for t in ANCHOR_TYPES])
                r["actor_jaccard"], r["actor_shared"] = jac(actA, actB), len(actA & actB)
                r["anchor_jaccard"], r["anchor_shared"] = jac(ancA, ancB), len(ancA & ancB)
            r["a_has_entities"], r["b_has_entities"] = bool(allA), bool(allB)
            pa = set().union(*[seg[i.id].locations for i in ia if i.id in seg]) if ia else set()
            pb = set().union(*[seg[i.id].locations for i in ib if i.id in seg]) if ib else set()
            r["a_has_places"], r["b_has_places"] = bool(pa), bool(pb)
            if pa and pb:
                r["place_jaccard"], r["place_shared"] = jac(pa, pb), len(pa & pb)
                r["places_compatible"] = bool(places_compatible(pa, pb, cfg))
            sa, sb = {i.source_id for i in ia}, {i.source_id for i in ib}
            if sa and sb:
                r["source_jaccard"], r["source_shared"] = jac(sa, sb), len(sa & sb)
            if ia and ib:
                ha, hb = [toks(i.title) for i in ia], [toks(i.title) for i in ib]
                r["headline_jaccard"] = jac(set().union(*ha), set().union(*hb))
                r["headline_jaccard_max"] = max(j for j in (jac(x, y) for x in ha for y in hb) if j is not None) \
                    if any(jac(x, y) is not None for x in ha for y in hb) else None
            # segmentation compatibility (production pair test)
            pairs = [(x, y) for x in A for y in B if x in seg and y in seg]
            if pairs:
                lk = [link(x, y) for x, y in pairs]
                guard = [incompatibility(seg[x], seg[y], cfg) if l else None for (x, y), l in zip(pairs, lk)]
                r["pairs"] = len(pairs)
                r["pairs_linked_share"] = round(sum(lk) / len(pairs), 3)
                r["pairs_compatible_share"] = round(sum(1 for l, g in zip(lk, guard) if l and g is None) / len(pairs), 3)
                for g in ("analysis_headline", "headline_similarity", "disjoint_locations"):
                    r[f"pairs_cut_{g}"] = sum(1 for x in guard if x == g)
                members_t = [i for i in members[k["development_id"]] if i.id in seg]
                fl = [any(compatible_link(seg[x], seg[y], cfg) for x in A if x in seg) for y in B if y in seg]
                r["b_linked_to_a_share"] = round(sum(fl) / len(fl), 3)
                el = []
                for y in B:
                    if y not in seg:
                        continue
                    ty = info[y].t
                    el.append(any(m.id != y and (m.t, m.id) < (ty, y) and compatible_link(seg[m.id], seg[y], cfg) for m in members_t))
                r["b_linked_to_earlier_member_share"] = round(sum(el) / len(el), 3)
            rows[cid] = r
            if len(rows) % 20 == 0:
                print("cases", len(rows), flush=True)
        snap_sha = snap.sha256

    feats = sorted({f for r in rows.values() for f in r} - {"case_id", "split", "development_id", "stratum", "band"})
    summary = {"snapshot_sha256": snap_sha, "frozen_input_sha256": hashes, "n_cases": len(rows),
               "labels_read": False, "features": {}}
    for f in feats:
        vals = [r[f] for r in rows.values() if r.get(f) is not None]
        d = {"coverage": len(vals), "of": len(rows)}
        nums = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if nums and len(nums) == len(vals):
            q = np.percentile(nums, [0, 10, 25, 50, 75, 90, 100])
            d.update({k: round(float(x), 4) for k, x in zip(("min", "p10", "p25", "median", "p75", "p90", "max"), q)})
            d["mean"] = round(float(np.mean(nums)), 4)
            d["by_band_median"] = {b: round(float(np.median([r[f] for r in rows.values() if r["band"] == b and r.get(f) is not None])), 4)
                                   for b in sorted({r["band"] for r in rows.values()})
                                   if any(r["band"] == b and r.get(f) is not None for r in rows.values())}
        else:
            d["value_counts"] = dict(Counter(vals))
        summary["features"][f] = d
    out = Path(a.out_dir)
    (out / "signals.json").write_text(json.dumps(list(rows.values()), indent=1), encoding="utf-8")
    (out / "signals_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for f, d in summary["features"].items():
        print(f"{f}: {d['coverage']}/{d['of']}", d.get("median", d.get("value_counts", "")))


if __name__ == "__main__":
    main()
