"""Alias normaliser for role matching, built from config/actors.yaml (+ institutions, geography) through the repo's
ActorNormalizer. Not derived from gold. Both predicted and gold names go through the same function."""
from __future__ import annotations

import re
import unicodedata

_N = None


def _plain(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def normalise_actor(name: str) -> str:
    global _N
    if _N is None:
        from osint_monitor.processors.actors import ActorNormalizer
        _N = ActorNormalizer.load()
    try:
        s = _N.surface(name)
    except Exception:
        s = None
    return _plain(s or name)
