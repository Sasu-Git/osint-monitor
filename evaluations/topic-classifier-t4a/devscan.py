"""Dev-only exploratory scan (no bands): raw precision/coverage per embedding field. Uses SplitGuard('calibration')."""
import collections, json, sys
from pathlib import Path
from upstream_harness.features import load_features
from upstream_harness.gold import GoldTrack
from upstream_harness.splits import SplitGuard
from topic_t4a.model import TopicT4a
GR = Path("C:/Users/EugenioVardiero/osint-monitor-gold/evaluations/upstream-gold-20261123")
g = GoldTrack(GR, "topic"); sg = SplitGuard(g, "calibration")
f = load_features("features/topic-features.json")
prim = sg.labels("primary")
for field in ("title", "title_lead"):
    m = TopicT4a(field=field)
    n = em = ok = 0
    errs = collections.Counter()
    for i in sg.case_ids:
        a = m.analyse(f["cases"][str(i)])
        n += 1
        if a["label"] != "unknown":
            em += 1
            if a["label"] == prim[i]["action_type"]: ok += 1
            else: errs[(prim[i]["action_type"], a["label"])] += 1
    print(field, "n", n, "emitted", em, "correct", ok, "prec", ok / max(em, 1))
    print(errs.most_common(12))
