"""Candidate G1: running-centroid cosine. Items in time order; an item joins the existing segment whose running centroid it is most
similar to if that stored-embedding cosine >= tau, else it starts a new segment. Segments below MIN_SEGMENT items are detached
(left unclustered; production Development minimum size is 3). Items without an embedding follow the previous item's segment.
Signals: stored raw_items.embedding only."""
import numpy as np

MIN_SEGMENT = 3


class Guard:
    name = "g1_centroid"

    def __init__(self, tau=0.55, min_segment=MIN_SEGMENT):
        self.tau, self.min_segment = float(tau), int(min_segment)

    def decide(self, items, conn):
        segs, sums, last = [], [], None
        for x in items:
            if x.vec is None:
                if last is None:
                    segs.append([x.id]); sums.append(None); last = 0
                else:
                    segs[last].append(x.id)
                continue
            v = x.vec / (np.linalg.norm(x.vec) or 1.0)
            best, bs = None, -1.0
            for k, s in enumerate(sums):
                if s is None:
                    continue
                c = float(v @ s) / (np.linalg.norm(s) or 1.0)
                if c > bs:
                    best, bs = k, c
            if best is not None and bs >= self.tau:
                segs[best].append(x.id); sums[best] = sums[best] + v; last = best
            else:
                segs.append([x.id]); sums.append(v.copy()); last = len(segs) - 1
        keep = [g for g in segs if len(g) >= self.min_segment]
        det = [i for g in segs if len(g) < self.min_segment for i in g]
        return type("Seg", (), {"groups": keep, "detached": det})()
