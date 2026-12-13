"""topic_llm tests: parser, abstention, aggregation, prompt content. Synthetic only; no Ollama, no gold, no acceptance case."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from topic_llm import spec  # noqa: E402
from topic_llm.client import Cache, cache_key, run_prompt  # noqa: E402
from topic_llm.model import TopicLlm  # noqa: E402
from topic_llm.parse import aggregate, item_label, parse_item  # noqa: E402


def j(**kw):
    d = {"action_type": "military_action", "intent": "occurred", "agent": "", "target": "", "speaker": ""}
    d.update(kw)
    return json.dumps(d)


def rec(text):
    return parse_item(text)


def test_parse_valid_and_roles():
    r = rec(j(agent="Russia; Iran", target="Ukraine", speaker="none", intent="threatened"))
    assert r["ok"] and r["action_type"] == "military_action" and r["intent"] == "threatened"
    assert r["agent"] == ["Russia", "Iran"] and r["target"] == ["Ukraine"] and r["speaker"] == []


def test_parse_fenced_and_think_blocks():
    assert rec("<think>x</think>\n```json\n" + j(action_type="sanctions") + "\n```")["action_type"] == "sanctions"
    assert rec("Answer: " + j(action_type="summit") + " thanks")["action_type"] == "summit"


def test_parse_failures_abstain():
    for bad in ("", "not json", "[1,2]", "{broken", j(action_type="made_up"), '{"intent":"occurred"}', j(action_type=None)):
        r = rec(bad)
        assert not r["ok"] and r["action_type"] == "unknown" and r["flags"], bad


def test_label_normalised_and_invalid_intent_defaults():
    r = rec(j(action_type=" Out_Of_Scope ", intent="bogus"))
    assert r["ok"] and r["action_type"] == "out_of_scope" and r["intent"] == "occurred" and "intent_invalid" in r["flags"]


def test_all_label_options_present():
    for x in ("out_of_scope", "other", "unknown"):
        assert x in spec.LABELS and x in spec.SCHEMA["properties"]["action_type"]["enum"]
    assert spec.INTENTS == ["occurred", "announced_planned", "threatened", "called_for", "hypothetical", "denied", "reported_allegation"]
    assert len(spec.LABELS) == 26


def test_prompt_uses_only_title_and_language():
    p = spec.build_prompt("es", "TITULO DE PRUEBA")
    assert "Spanish" in p and "TITULO DE PRUEBA" in p and p.startswith("/no_think")
    assert "- bilateral_meeting: " in p and "- unknown: " in p and "- reported_allegation: " in p
    assert spec.build_prompt("es", "A") != spec.build_prompt("it", "A")


def test_item_t2_mapping_only_for_taxonomy_types():
    assert item_label(rec(j(intent="threatened"))) == "threat"
    assert item_label(rec(j(intent="called_for"))) == "significant_statement"
    assert item_label(rec(j(action_type="out_of_scope", intent="threatened"))) == "out_of_scope"
    assert item_label(rec(j(action_type="other", intent="called_for"))) == "other"


def test_aggregate_majority_unknown_items_do_not_vote():
    rs = [rec(j(action_type="sanctions")), rec(j(action_type="sanctions")), rec(j(action_type="unknown")), rec("junk")]
    a = aggregate("en", rs)
    assert a["label"] == "sanctions" and a["abstain_reason"] is None
    assert abs(a["score"] - 1.0 * 2 / 4) < 1e-9          # share 1.0 x voting 2 of 4 considered


def test_aggregate_conflicting_items_abstains():
    rs = [rec(j(action_type="sanctions")), rec(j(action_type="summit")), rec(j(action_type="negotiation"))]
    a = aggregate("en", rs)
    assert a["label"] == "unknown" and a["abstain_reason"] == "CONFLICTING_ITEMS" and a["candidate"] in ("negotiation", "sanctions", "summit")
    two = aggregate("en", [rec(j(action_type="sanctions")), rec(j(action_type="summit"))])   # 1/2 <= 0.5, two labels
    assert two["abstain_reason"] == "CONFLICTING_ITEMS"


def test_aggregate_low_evidence_and_language():
    assert aggregate("en", [rec("junk"), rec(j(action_type="unknown")), None])["abstain_reason"] == "LOW_EVIDENCE"
    assert aggregate("en", [None])["abstain_reason"] == "LOW_EVIDENCE"
    assert aggregate("fr", [rec(j())])["abstain_reason"] == "LANGUAGE_UNSUPPORTED"


def test_aggregate_other_and_out_of_scope_are_votes_not_abstentions():
    a = aggregate("it", [rec(j(action_type="out_of_scope")), rec(j(action_type="out_of_scope"))])
    assert a["label"] == "out_of_scope" and a["abstain_reason"] is None
    assert aggregate("en", [rec(j(action_type="other"))])["label"] == "other"


def test_aggregate_intent_majority_and_tie_order_and_roles():
    rs = [rec(j(intent="occurred", agent="US")), rec(j(intent="announced_planned", agent="US", target="Iran")),
          rec(j(intent="occurred", agent="Israel"))]
    a = aggregate("en", rs)
    assert a["intent"] == "occurred"
    assert aggregate("en", rs[:2])["intent"] == "announced_planned"     # tie -> non-occurred first
    assert "US" in a["roles"]["agent"] and a["roles"]["target"] == ["Iran"]


def test_cache_and_model_no_call_on_miss(tmp_path):
    p = spec.build_prompt("en", "Headline")
    c = Cache(tmp_path / "c.jsonl")
    try:
        run_prompt(p, c, allow_call=False)
        assert False
    except KeyError:
        pass
    c.put({"key": cache_key(p), "content": j(action_type="summit"), "wall_s": 0.1, "item_id": "1"})
    assert Cache(tmp_path / "c.jsonl").get(cache_key(p))["content"]
    m = TopicLlm(tmp_path / "c.jsonl", allow_call=False)
    case = {"development_id": 1, "lang": "en", "items": [
        {"item_id": "1", "lang": "en", "headline_kind": "report", "title": "Headline"},
        {"item_id": "2", "lang": "en", "headline_kind": "analysis", "title": "Skipped, never prompted"}]}
    assert m.predict(case) == ("summit", 1.0)                           # analysis item excluded from considered
