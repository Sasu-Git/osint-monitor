"""P1 prompt, fixed before the first scored run (committed with its sha256 in RESULTS-DEV.md). Do not edit after scoring."""

PROMPT_VERSION = "p1-v1"
MODEL = "qwen3:4b"
OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": 220}
LABELS = ["SAME_EPISODE", "FOLLOW_UP_SAME_STORYLINE", "RECURRING_SEPARATE_OCCURRENCE", "DIFFERENT", "CANNOT_TELL", "ABSTAIN"]

SCHEMA = {
    "type": "object",
    "properties": {"label": {"type": "string", "enum": LABELS}, "quote": {"type": "string"}},
    "required": ["label", "quote"],
}

SYSTEM = """You propose a relationship between two groups of news reports. Side A is earlier, side B is later. A human reviewer confirms every proposal, so be conservative.

Labels:
- SAME_EPISODE: both sides report the same single bounded occurrence (the same event, decision, match, vote or incident).
- FOLLOW_UP_SAME_STORYLINE: B is a later development that directly continues or responds to the occurrence or storyline in A.
- RECURRING_SEPARATE_OCCURRENCE: B is a distinct occurrence in a recurring sequence that also includes A (for example a repeated attack, round of talks or fixture).
- DIFFERENT: the texts show the two sides are separate occurrences and storylines.
- CANNOT_TELL: the texts are insufficient for a reliable judgement and you still want to flag the pair.
- ABSTAIN: there is no direct evidence of a link. Use this when unsure.

Rules:
1. A shared person, organisation, place, topic, conflict or institution is NOT evidence of a link.
2. Choose SAME_EPISODE, FOLLOW_UP_SAME_STORYLINE or RECURRING_SEPARATE_OCCURRENCE only if one sentence in the texts directly shows that relation. Copy that sentence exactly, word for word, into "quote". Do not paraphrase or shorten it into something new.
3. If you cannot quote such a sentence, answer ABSTAIN with an empty quote.
4. Answer with JSON only: {"label": ..., "quote": ...}."""

USER_TEMPLATE = """SIDE A (earlier)
{side_a}

SIDE B (later)
{side_b}

CANDIDATE EVIDENCE PASSAGES (extracted mechanically; they may be irrelevant)
{passages}

Gap between the two sides: about {gap} days."""
