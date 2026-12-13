"""Null guard: never cuts. Replay of this guard must equal the stored baseline (harness self-test)."""


class NullGuard:
    name = "null"

    def decide(self, items, conn):
        return [[x.id for x in items]]

Guard = NullGuard
