"""Best-effort agent / target / speaker from the headline dependency parse (SPEC section 2). Diagnostics only."""
from __future__ import annotations

from . import lexicons as L
from .intent import DEP, HEAD, LEMMA, POS, TEXT, root_index

ACTOR_LABELS = {"GPE", "ORG", "NORP", "PERSON", "PER", "LOC", "MISC", "FAC"}
SUBJ = {"nsubj"}
PASS_SUBJ = {"nsubj:pass", "nsubjpass"}
OBJ = {"dobj", "obj"}
TARGET_PREP = {"on", "against", "contra", "sobre", "su", "a", "al", "ai"}


def _subtree(toks, i) -> set[int]:
    out, stack = {i}, [i]
    while stack:
        n = stack.pop()
        for j, t in enumerate(toks):
            if t[HEAD] == n and j not in out and j != n:
                out.add(j)
                stack.append(j)
    return out


def _actors_in(parse, idx: set[int]) -> list[str]:
    toks = parse["tokens"]
    names = []
    for text, label, s, e in parse["ents"]:
        if label in ACTOR_LABELS and any(k in idx for k in range(s, e)):
            names.append(" ".join(t[TEXT] for t in toks[s:e]))
    if not names:   # no entity: a proper-noun head of the phrase
        props = [toks[k][TEXT] for k in sorted(idx) if toks[k][POS] == "PROPN"]
        if props:
            names.append(" ".join(props))
    return names


def extract_roles(parse: dict | None, lang: str) -> dict:
    out = {"agent": [], "target": [], "speaker": []}
    if not parse or lang not in L.REPORTING:
        return out
    toks = parse["tokens"]
    r = root_index(toks)
    if r is None:
        return out
    reporting = toks[r][LEMMA].lower() in L.REPORTING[lang]
    for j, t in enumerate(toks):
        if t[HEAD] != r or j == r:
            continue
        if t[DEP] in SUBJ:
            who = _actors_in(parse, _subtree(toks, j))
            out["speaker" if reporting else "agent"].extend(who)
        elif t[DEP] in PASS_SUBJ:
            out["target"].extend(_actors_in(parse, _subtree(toks, j)))
        elif t[DEP] in OBJ:
            out["target"].extend(_actors_in(parse, _subtree(toks, j)))
        elif t[DEP] in ("agent", "obl:agent"):
            out["agent"].extend(_actors_in(parse, _subtree(toks, j)))
        elif t[DEP] in ("prep", "obl", "nmod") and t[TEXT].lower() in TARGET_PREP:
            out["target"].extend(_actors_in(parse, _subtree(toks, j)))
        elif t[DEP] in ("obl", "nmod") and any(c[HEAD] == j and c[DEP] == "case" and c[TEXT].lower() in TARGET_PREP
                                                for c in toks):
            out["target"].extend(_actors_in(parse, _subtree(toks, j)))
    if not out["agent"] and not reporting:   # possessive of an action noun: "Russia's strike"
        for j, t in enumerate(toks):
            if t[DEP] == "poss" and toks[t[HEAD]][DEP] == "ROOT":
                out["agent"].extend(_actors_in(parse, _subtree(toks, j)))
    for k in out:
        seen, uniq = set(), []
        for n in out[k]:
            if n.lower() not in seen:
                seen.add(n.lower())
                uniq.append(n)
        out[k] = uniq
    return out
