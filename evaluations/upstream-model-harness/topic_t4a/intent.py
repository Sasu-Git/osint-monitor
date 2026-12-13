"""Intent (T2 enum) from a spaCy dependency parse of the headline plus the closed lexicons. No topic keywords."""
from __future__ import annotations

from . import lexicons as L

# parse token = [text, lemma, pos, dep, head_index]
TEXT, LEMMA, POS, DEP, HEAD = range(5)
PRECEDENCE = ["denied", "reported_allegation", "threatened", "called_for", "hypothetical", "announced_planned"]
AMBIGUOUS_CALL = {"call", "press", "ask", "llamar", "appeal"}
CLAUSE_DEPS = {"xcomp", "ccomp", "conj", "aux", "aux:pass", "auxpass", "advcl"}


def root_index(tokens) -> int | None:
    for i, t in enumerate(tokens):
        if t[DEP] == "ROOT":
            return i
    return None


def clause_verbs(tokens) -> list[int]:
    r = root_index(tokens)
    if r is None:
        return []
    return [r] + [i for i, t in enumerate(tokens) if t[HEAD] == r and i != r and t[DEP] in CLAUSE_DEPS]


def detect_intent(parse: dict | None, lang: str) -> str:
    """Returns one of the seven intents; `occurred` when no marker is found or the headline has no parse."""
    if not parse or lang not in L.REPORTING:
        return "occurred"
    toks = parse["tokens"]
    verbs = clause_verbs(toks)
    lemmas = {i: toks[i][LEMMA].lower() for i in verbs}
    found = set()
    for intent, per_lang in L.INTENT_LEMMAS.items():
        for i, lem in lemmas.items():
            if lem in per_lang[lang]:
                if intent == "called_for" and lem in AMBIGUOUS_CALL:
                    kids = [t for t in toks if t[HEAD] == i]
                    if not any(k[DEP] in ("xcomp", "ccomp") or k[TEXT].lower() in ("for", "on", "to") for k in kids):
                        continue
                found.add(intent)
    if any(t[TEXT].lower() in L.HYPOTHETICAL[lang] and t[POS] in ("AUX", "SCONJ", "VERB", "ADV", "PART") for t in toks):
        found.add("hypothetical")
    if any(t[TEXT].lower() in L.FUTURE_AUX[lang] and t[POS] == "AUX" for t in toks):
        found.add("announced_planned")
    for intent in PRECEDENCE:
        if intent in found:
            return intent
    return "occurred"
