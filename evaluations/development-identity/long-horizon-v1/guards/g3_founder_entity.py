"""Candidate G3: founder cosine + shared actor. Each segment is anchored on its first FOUNDERS items (fixed, not drifting). An item
joins the best segment where (a) cosine of its stored embedding to the founder centroid >= tau AND (b) it shares at least one actor
entity (PERSON, ORG, GPE, NORP; item_entities) with the founders; else it starts a new segment. Segments below MIN_SEGMENT are
detached. Items without an embedding follow the previous item's segment. Signals: stored embedding and item_entities."""
import numpy as np

MIN_SEGMENT = 3
FOUNDERS = 3


class Guard:
    name = "g3_founder_entity"

    def __init__(self, tau=0.5, min_segment=MIN_SEGMENT, founders=FOUNDERS):
        self.tau, self.min_segment, self.founders = float(tau), int(min_segment), int(founders)

    def decide(self, items, conn):
        ids = [x.id for x in items]
        ents = {i: set() for i in ids}
        for k in range(0, len(ids), 500):
            ch = ids[k:k + 500]
            q = ("select ie.item_id, e.id from item_entities ie join entities e on e.id = ie.entity_id where e.entity_type in "
                 f"('PERSON','ORG','GPE','NORP') and ie.item_id in ({','.join('?' * len(ch))})")
            for i, e in conn.execute(q, ch):
                ents[i].add(e)
        segs, fvec, fent, last = [], [], [], None
        for x in items:
            v = None if x.vec is None else x.vec / (np.linalg.norm(x.vec) or 1.0)
            if v is None and last is not None:
                segs[last].append(x.id); continue
            best, bs = None, -1.0
            if v is not None:
                for k in range(len(segs)):
                    if fvec[k] is None:
                        continue
                    c = float(v @ fvec[k]) / (np.linalg.norm(fvec[k]) or 1.0)
                    if c >= self.tau and ents[x.id] & fent[k] and c > bs:
                        best, bs = k, c
            if best is not None:
                segs[best].append(x.id)
                if len(segs[best]) <= self.founders:
                    fvec[best] = fvec[best] + v; fent[best] = fent[best] | ents[x.id]
                last = best
            else:
                segs.append([x.id]); fvec.append(v); fent.append(set(ents[x.id])); last = len(segs) - 1
        keep = [g for g in segs if len(g) >= self.min_segment]
        det = [i for g in segs if len(g) < self.min_segment for i in g]
        return type("Seg", (), {"groups": keep, "detached": det})()
