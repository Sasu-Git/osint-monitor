"""Candidate G4: age cap + cosine. An item joins the most similar segment (running centroid, stored embedding) only if its cosine
>= tau AND it was published within max_age_h hours of that segment's first item; else it starts a new segment. This bounds a
segment to a bounded episode however well the chain keeps linking. Segments below MIN_SEGMENT are detached. Items without an
embedding follow the previous item's segment. Signals: stored embedding and publication time."""
import numpy as np

MIN_SEGMENT = 3


class Guard:
    name = "g4_age_cap"

    def __init__(self, tau=0.45, max_age_h=96.0, min_segment=MIN_SEGMENT):
        self.tau, self.max_age_h, self.min_segment = float(tau), float(max_age_h), int(min_segment)

    def decide(self, items, conn):
        segs, sums, t0, last = [], [], [], None
        for x in items:
            if x.vec is None and last is not None:
                segs[last].append(x.id); continue
            v = None if x.vec is None else x.vec / (np.linalg.norm(x.vec) or 1.0)
            best, bs = None, -1.0
            if v is not None:
                for k, s in enumerate(sums):
                    if s is None or (x.t - t0[k]).total_seconds() / 3600.0 > self.max_age_h:
                        continue
                    c = float(v @ s) / (np.linalg.norm(s) or 1.0)
                    if c >= self.tau and c > bs:
                        best, bs = k, c
            if best is not None:
                segs[best].append(x.id); sums[best] = sums[best] + v; last = best
            else:
                segs.append([x.id]); sums.append(v); t0.append(x.t); last = len(segs) - 1
        keep = [g for g in segs if len(g) >= self.min_segment]
        det = [i for g in segs if len(g) < self.min_segment for i in g]
        return type("Seg", (), {"groups": keep, "detached": det})()
