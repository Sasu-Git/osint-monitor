"""Candidate G2: silent-gap cut. Items in time order; a new segment starts after a gap of >= gap_h hours between consecutive items
(a burst of coverage is one occurrence; silence ends it). Segments below MIN_SEGMENT are detached. Signals: publication time only."""

MIN_SEGMENT = 3


class Guard:
    name = "g2_gap"

    def __init__(self, gap_h=24.0, min_segment=MIN_SEGMENT):
        self.gap_h, self.min_segment = float(gap_h), int(min_segment)

    def decide(self, items, conn):
        segs = []
        for k, x in enumerate(items):
            if k and (x.t - items[k - 1].t).total_seconds() / 3600.0 < self.gap_h:
                segs[-1].append(x.id)
            else:
                segs.append([x.id])
        keep = [g for g in segs if len(g) >= self.min_segment]
        det = [i for g in segs if len(g) < self.min_segment for i in g]
        return type("Seg", (), {"groups": keep, "detached": det})()
