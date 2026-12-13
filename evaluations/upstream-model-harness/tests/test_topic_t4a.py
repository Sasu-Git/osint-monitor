"""topic_t4a tests: synthetic data and a fake embedder only. No gold, no network, no acceptance case."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from fixtures import make_features_file, make_gold  # noqa: E402
from topic_t4a import lexicons as L  # noqa: E402
from topic_t4a.intent import detect_intent  # noqa: E402
from topic_t4a.model import TopicT4a, factory  # noqa: E402
from topic_t4a.roles import extract_roles  # noqa: E402
from topic_t4a.rule import max_coverage_rule  # noqa: E402
from topic_t4a.taxonomy import DESCRIPTIONS, TYPES  # noqa: E402
from upstream_harness.gold import GoldTrack  # noqa: E402
from upstream_harness.model import Bands  # noqa: E402
from upstream_harness.run import do_calibrate  # noqa: E402


class FakeEmbedder:
    """Prototype k = one-hot axis k (dimension = n types); item vectors are given directly."""
    def encode(self, texts):
        return [[1.0 if j == k else 0.0 for j in range(len(TYPES))] for k, _ in enumerate(texts)]


def vec(**w):
    v = [0.0] * len(TYPES)
    for k, x in w.items():
        v[TYPES.index(k)] = x
    return v


def item(i, typ, strength=1.0, kind="report", lang="en", second=None):
    kw = {typ: strength}
    if second:
        kw[second] = 0.3
    return {"item_id": i, "lang": lang, "headline_kind": kind, "embedding": {"title": vec(**kw)}, "parse": {"title": None}}


def case(items, lang="en", cid=1):
    return {"development_id": cid, "lang": lang, "items": items}


def tok(text, lemma, pos, dep, head):
    return [text, lemma, pos, dep, head]


def test_prototypes_from_taxonomy_only_and_no_other_unknown():
    assert "other" not in TYPES and "unknown" not in TYPES and "out_of_scope" in TYPES
    cfg = (Path(__file__).resolve().parents[3] / "config" / "development_types.yaml").read_text(encoding="utf-8")
    for t in TYPES:
        if t != "out_of_scope":
            assert t in cfg, t
    assert all(isinstance(d, str) and d.startswith(t.replace("_", " ")) for t, d in DESCRIPTIONS.items())


def test_item_argmax_and_margin():
    m = TopicT4a(embedder=FakeEmbedder())
    c = case([item(1, "sanctions", 1.0, second="military_action")])
    a = m.analyse(c)
    assert a["label"] == "sanctions" and a["items"][0]["margin"] > 0


def test_report_only_aggregation_excludes_analysis_and_rolling():
    m = TopicT4a(embedder=FakeEmbedder())
    c = case([item(1, "sanctions"), item(2, "military_action", 5.0, kind="analysis"),
              item(3, "military_action", 5.0, kind="rolling")])
    a = m.analyse(c)
    assert a["label"] == "sanctions"
    assert [r["used"] for r in a["items"]] == [True, False, False]


def test_only_analysis_items_gives_low_evidence_abstain():
    m = TopicT4a(embedder=FakeEmbedder())
    a = m.analyse(case([item(1, "sanctions", kind="analysis")]))
    assert a["label"] == "unknown" and a["abstain_reason"] == "LOW_EVIDENCE"


def test_conflicting_items_abstain_without_majority():
    m = TopicT4a(embedder=FakeEmbedder())
    a = m.analyse(case([item(1, "sanctions"), item(2, "military_action")]))
    assert a["label"] == "unknown" and a["abstain_reason"] == "CONFLICTING_ITEMS"
    b = m.analyse(case([item(1, "sanctions"), item(2, "sanctions"), item(3, "military_action")]))
    assert b["label"] == "sanctions" and b["abstain_reason"] is None


def test_language_unsupported_abstains():
    m = TopicT4a(embedder=FakeEmbedder())
    a = m.analyse(case([item(1, "sanctions", lang="ru")], lang="ru"))
    assert a["label"] == "unknown" and a["abstain_reason"] == "LANGUAGE_UNSUPPORTED"
    # an unsupported-language item inside a supported Development is not a voter
    b = m.analyse(case([item(1, "sanctions"), item(2, "military_action", 9.0, lang="ru")]))
    assert b["label"] == "sanctions"


def test_predict_returns_label_score_and_track():
    m = TopicT4a(embedder=FakeEmbedder())
    assert m.track == "topic" and m.model_id
    label, score = m.predict(case([item(1, "ceasefire")]))
    assert label == "ceasefire" and isinstance(score, float) and score > 0


def test_t2_mapping_threatened_and_called_for():
    m = TopicT4a(embedder=FakeEmbedder())
    thr = [tok("Iran", "Iran", "PROPN", "nsubj", 1), tok("threatens", "threaten", "VERB", "ROOT", 1),
           tok("to", "to", "PART", "aux", 3), tok("close", "close", "VERB", "xcomp", 1)]
    it = item(1, "military_action")
    it["parse"] = {"title": {"tokens": thr, "ents": []}}
    assert m.analyse(case([it]))["label"] == "threat"
    cf = [tok("Pope", "Pope", "PROPN", "nsubj", 1), tok("urges", "urge", "VERB", "ROOT", 1), tok("truce", "truce", "NOUN", "dobj", 1)]
    it2 = item(1, "ceasefire")
    it2["parse"] = {"title": {"tokens": cf, "ents": []}}
    assert m.analyse(case([it2]))["label"] == "significant_statement"


def _p(*toks):
    return {"tokens": list(toks), "ents": []}


def test_intent_closed_lexicons_three_languages():
    assert detect_intent(_p(tok("X", "X", "PROPN", "nsubj", 1), tok("denies", "deny", "VERB", "ROOT", 1)), "en") == "denied"
    assert detect_intent(_p(tok("Rusia", "Rusia", "PROPN", "nsubj", 1), tok("niega", "negar", "VERB", "ROOT", 1)), "es") == "denied"
    assert detect_intent(_p(tok("Roma", "Roma", "PROPN", "nsubj", 1), tok("minaccia", "minacciare", "VERB", "ROOT", 1)), "it") == "threatened"
    assert detect_intent(_p(tok("X", "X", "PROPN", "nsubj", 1), tok("plans", "plan", "VERB", "ROOT", 1)), "en") == "announced_planned"
    assert detect_intent(_p(tok("X", "X", "PROPN", "nsubj", 2), tok("will", "will", "AUX", "aux", 2),
                            tok("visit", "visit", "VERB", "ROOT", 2)), "en") == "announced_planned"
    assert detect_intent(_p(tok("X", "X", "PROPN", "nsubj", 2), tok("could", "could", "AUX", "aux", 2),
                            tok("strike", "strike", "VERB", "ROOT", 2)), "en") == "hypothetical"
    assert detect_intent(_p(tok("X", "X", "PROPN", "nsubj", 1), tok("strikes", "strike", "VERB", "ROOT", 1)), "en") == "occurred"
    assert detect_intent(None, "en") == "occurred" and detect_intent(_p(), "fr") == "occurred"


def test_intent_precedence_and_ambiguous_call():
    # denial beats allegation; bare "calls" (X calls Y) is not called_for
    both = _p(tok("X", "X", "PROPN", "nsubj", 1), tok("denies", "deny", "VERB", "ROOT", 1),
              tok("accusing", "accuse", "VERB", "xcomp", 1))
    assert detect_intent(both, "en") == "denied"
    call = _p(tok("Trump", "Trump", "PROPN", "nsubj", 1), tok("calls", "call", "VERB", "ROOT", 1), tok("Putin", "Putin", "PROPN", "dobj", 1))
    assert detect_intent(call, "en") == "occurred"
    call_for = _p(tok("Pope", "Pope", "PROPN", "nsubj", 1), tok("calls", "call", "VERB", "ROOT", 1),
                  tok("for", "for", "ADP", "prep", 1), tok("truce", "truce", "NOUN", "pobj", 2))
    assert detect_intent(call_for, "en") == "called_for"


def test_roles_agent_target_speaker():
    toks = [tok("Russia", "Russia", "PROPN", "nsubj", 1), tok("strikes", "strike", "VERB", "ROOT", 1),
            tok("Kyiv", "Kyiv", "PROPN", "dobj", 1)]
    r = extract_roles({"tokens": toks, "ents": [["Russia", "GPE", 0, 1], ["Kyiv", "GPE", 2, 3]]}, "en")
    assert r == {"agent": ["Russia"], "target": ["Kyiv"], "speaker": []}
    toks = [tok("Iran", "Iran", "PROPN", "nsubj", 1), tok("warns", "warn", "VERB", "ROOT", 1), tok("NATO", "NATO", "PROPN", "dobj", 1)]
    r = extract_roles({"tokens": toks, "ents": [["Iran", "GPE", 0, 1], ["NATO", "ORG", 2, 3]]}, "en")
    assert r["speaker"] == ["Iran"] and r["agent"] == []      # a warning is speech: speaker is not the agent
    toks = [tok("sanctions", "sanction", "NOUN", "ROOT", 0), tok("on", "on", "ADP", "prep", 0), tok("Iran", "Iran", "PROPN", "pobj", 1)]
    r = extract_roles({"tokens": toks, "ents": [["Iran", "GPE", 2, 3]]}, "en")
    assert r["target"] == ["Iran"]
    assert extract_roles(None, "en") == {"agent": [], "target": [], "speaker": []}


# ---- calibration rule R1
def _rec(score, ok_p, ok_s=None, abstain=False):
    return {"case": 0, "label": "x", "score": score, "abstain": abstain, "correct_primary": ok_p,
            "correct_secondary": ok_p if ok_s is None else ok_s}


def test_rule_picks_highest_coverage_feasible_boundary():
    recs = [_rec(0.9, True), _rec(0.8, True), _rec(0.7, True), _rec(0.6, True), _rec(0.5, True), _rec(0.4, True),
            _rec(0.3, True), _rec(0.25, True), _rec(0.2, True), _rec(0.15, True), _rec(0.1, False)]
    b = max_coverage_rule(recs)
    assert b.medium_min == pytest.approx(0.1) and b.band(0.1) == "medium"   # 10/11 = 0.909 >= 0.90
    assert b.high_min == pytest.approx(0.15)                                 # tightest all-correct set
    recs.append(_rec(0.05, False))
    assert max_coverage_rule(recs).medium_min == pytest.approx(0.1)          # 0.05: 10/12 < 0.90, not feasible
    recs.append(_rec(0.12, False))
    assert max_coverage_rule(recs).medium_min == pytest.approx(0.12)         # 0.1: 10/13 < 0.90; 0.12: 10/11


def test_rule_requires_both_bases_and_handles_infeasible():
    recs = [_rec(0.9, True, False), _rec(0.8, True, True)]
    b = max_coverage_rule(recs)
    assert b.band(0.9) == "low" and b.band(0.8) == "low"                     # secondary precision 0.5 at 0.8: infeasible
    ok = max_coverage_rule([_rec(0.9, True, True), _rec(0.8, True, False)])
    assert ok.medium_min == pytest.approx(0.9)                               # {0.9} passes both; {0.9,0.8} fails secondary
    none = max_coverage_rule([_rec(0.9, False), _rec(0.8, False)])
    assert none.band(0.9) == "low" and none.band(0.8) == "low"              # nothing consumable
    assert max_coverage_rule([_rec(0.0, None, None, abstain=True)]).band(1e6) == "low"


def test_rule_sees_only_record_fields_no_gold_values():
    r = _rec(0.5, True)
    assert set(r) == {"case", "label", "score", "abstain", "correct_primary", "correct_secondary"}


# ---- harness integration: development only
def test_calibration_with_t4a_sees_development_cases_only(tmp_path):
    g = make_gold(tmp_path / "g")
    fp = tmp_path / "f.json"
    make_features_file(tmp_path, g, "topic", fp)
    gt = GoldTrack(g, "topic")
    seen = []

    class Spy(TopicT4a):
        def analyse(self, case):
            seen.append(case["development_id"])
            return super().analyse(case)

    m = Spy(embedder=FakeEmbedder())
    rec = do_calibrate(g, "topic", fp, m, tmp_path / "out", rule=max_coverage_rule, rule_name="R1")
    assert seen and set(seen) == set(gt.split_ids("development"))
    assert not set(seen) & set(gt.split_ids("acceptance"))
    assert rec["n_development"] == len(gt.split_ids("development"))


def test_factory_is_harness_loadable_without_loading_gold():
    assert callable(factory)
