"""FIXED DESIGN of the T4(b) local-LLM screening (committed before the first run; nothing here changes after results).

Model        : Ollama `qwen3:4b` (digest recorded at run time from `ollama list`), local HTTP API only, thinking off
               (`think: false` plus `/no_think` in the prompt), temperature 0, seed 20261213, num_predict 160, num_ctx 2048.
Input        : per report item: language code and title. Nothing else (no lead, no gold, no examples).
Label set    : taxonomy types of topic_t4a/taxonomy.py + out_of_scope + other + unknown (explicit options).
Intent       : the 7 values of SPEC section 3.
Item abstain : unparseable output, action_type outside the label set, or action_type == unknown -> the item casts no vote.
               An invalid intent value -> `occurred` (flagged). Role strings: empty/none -> no role.
Aggregation  : T5 as in t4a. Only items with headline_kind == report and language en/es/it. Each voting item has weight 1
               (no stored model confidence at k=1). Winner = label with the largest vote count (ties: alphabetical);
               winner share must be > 0.5 else CONFLICTING_ITEMS (only when more than one label has votes);
               no voting item -> LOW_EVIDENCE; Development language not en/es/it -> LANGUAGE_UNSUPPORTED.
               `other` and `out_of_scope` are votes and can be the emitted label; `unknown` is the abstention.
               T2: item intent threatened -> threat, called_for -> significant_statement, applied to typed taxonomy labels only.
Intent (dev) : majority of voting items' intents; ties resolved by INTENT_TIE_ORDER (non-occurred first).
Roles (dev)  : union over voting items whose label equals the winner (a role string counts when >= half the top count).
Confidence   : agreement-based, no self-consistency (temperature 0 makes k>1 identical, so k = 1 greedy pass):
               score = winner share x (voting items / report items considered). Bands: rule R1 (topic_t4a/rule.py) through
               `run calibrate --rule`, development only.
"""
from topic_t4a.taxonomy import DESCRIPTIONS

MODEL = "qwen3:4b"
SEED = 20261213
OPTIONS = {"temperature": 0, "seed": SEED, "num_predict": 160, "num_ctx": 2048}
SUPPORTED = ("en", "es", "it")
MIN_SHARE = 0.5

TAXONOMY_TYPES = [t for t in DESCRIPTIONS if t != "out_of_scope"]
EXTRA = {
    "other": "other: a geopolitical or security development that fits none of the types above",
    "unknown": "unknown: the headline is too vague or incomplete to tell what happened",
}
LABELS = TAXONOMY_TYPES + ["out_of_scope", "other", "unknown"]
INTENTS = ["occurred", "announced_planned", "threatened", "called_for", "hypothetical", "denied", "reported_allegation"]
INTENT_DESCRIPTIONS = {
    "occurred": "the action happened or is happening (default)",
    "announced_planned": "the action is announced, planned, scheduled or will happen",
    "threatened": "someone threatens or vows to do the action",
    "called_for": "someone urges, demands or calls for the action",
    "hypothetical": "the action is conditional or hypothetical (could, might, if)",
    "denied": "someone denies that the action happened",
    "reported_allegation": "someone is accused of or alleged to have done the action",
}
INTENT_TIE_ORDER = ["denied", "reported_allegation", "threatened", "called_for", "hypothetical", "announced_planned", "occurred"]
LANG_NAMES = {"en": "English", "es": "Spanish", "it": "Italian"}

SCHEMA = {
    "type": "object",
    "properties": {
        "action_type": {"type": "string", "enum": LABELS},
        "intent": {"type": "string", "enum": INTENTS},
        "agent": {"type": "string"},
        "target": {"type": "string"},
        "speaker": {"type": "string"},
    },
    "required": ["action_type", "intent", "agent", "target", "speaker"],
}


def _line(label: str, desc: str) -> str:
    """`label: description` with the exact enum token as label; description = text after the first colon of taxonomy.py."""
    return f"- {label}: {desc.split(': ', 1)[1]}"


def _taxonomy_block() -> str:
    lines = [_line(t, DESCRIPTIONS[t]) for t in TAXONOMY_TYPES + ["out_of_scope"]]
    lines += [_line(k, v) for k, v in EXTRA.items()]
    return "\n".join(lines)


PROMPT_TEMPLATE = (
    "/no_think\n"
    "You classify one news headline for a geopolitical monitoring system.\n\n"
    "1. action_type: choose exactly one label (the label is the word before the colon):\n"
    "{taxonomy}\n\n"
    "2. intent: choose exactly one:\n"
    "{intents}\n\n"
    "3. agent: who performs the action; target: whom the action is directed at; speaker: who is quoted or says it. "
    "Copy names as written in the headline, separate several names with ';', leave an empty string when absent. "
    "A place name is not an agent.\n\n"
    "Answer with one JSON object with keys action_type, intent, agent, target, speaker and nothing else.\n\n"
    "Language of the headline: {lang_name}.\n"
    "Headline: {title}\n"
)


def build_prompt(lang: str, title: str) -> str:
    return PROMPT_TEMPLATE.format(
        lang_name=LANG_NAMES.get(lang, lang), title=title.strip(), taxonomy=_taxonomy_block(),
        intents="\n".join(f"- {k}: {v}" for k, v in INTENT_DESCRIPTIONS.items()))
