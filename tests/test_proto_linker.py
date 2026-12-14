"""Tests for evaluations/proto-linker: candidate rule, cue extractor, output parser, development-only loading."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evaluations" / "proto-linker"))
import candidates as C  # noqa: E402
import common as CM  # noqa: E402
import evidence as EV  # noqa: E402
import proposers as P  # noqa: E402

HUBS = frozenset({("trump", "PERSON"), ("european union", "ORG")})


def K(*names, typ="PERSON"):
    return {(n, typ) for n in names}


# ---------------------------------------------------------------- candidate rule

def test_nonhub_filters_hubs_and_types():
    pr = {("trump", "PERSON"), ("macron", "PERSON"), ("paris", "GPE"), ("nato", "ORG"), ("european union", "ORG")}
    assert C.nonhub_po(pr, HUBS) == frozenset({("macron", "PERSON"), ("nato", "ORG")})


def test_strict_needs_two_shared_non_hub():
    a = C.nonhub_po(K("macron", "scholz", "trump"), HUBS)
    b = C.nonhub_po(K("macron", "scholz", "trump"), HUBS)
    assert C.is_candidate(a, b, "strict")
    one = C.nonhub_po(K("macron", "trump", "putin"), HUBS)
    assert not C.is_candidate(a, one, "strict")          # only macron shared; trump is a hub
    assert C.is_candidate(a, one, "loose")
    hub_only = C.nonhub_po(K("trump"), HUBS)
    assert not C.is_candidate(hub_only, hub_only, "loose")


def test_recall_point_and_bootstrap():
    pools = {"S1": 100, "S2": 1000, "S3": 100000}
    n, t = {"S1": 10, "S2": 10, "S3": 10}, {"S1": 5, "S2": 1, "S3": 0}
    # numerators: S1 100*.5 = 50, S2 1000*.1 = 100, S3 0
    assert abs(C.recall_point(pools, n, t, "strict") - 50 / 150) < 1e-9
    assert C.recall_point(pools, n, t, "loose") == 1.0
    assert C.recall_point(pools, n, {"S1": 0, "S2": 0, "S3": 0}, "strict") is None
    cases = [("S1", True)] * 5 + [("S1", False)] * 5 + [("S2", True)] + [("S2", False)] * 9 + [("S3", False)] * 10
    lo, hi, k = C.recall_bootstrap(pools, cases, "loose", reps=200)
    assert lo == hi == 1.0 and k == 200                           # S3 never true: loose recall is always 1
    lo, hi, _ = C.recall_bootstrap(pools, cases, "strict", reps=200)
    assert 0 <= lo < hi <= 1


# ---------------------------------------------------------------- cue extractor

def item(i, title="", content="", url=None):
    return {"id": i, "title": title, "content": content, "url": url}


def test_response_cue_needs_anchor():
    names = EV.anchor_names([("emmanuel macron", "PERSON")])
    b = [item(1, "x", "Paris reacted. Macron announced a package in response to weeks of protest. Other text.")]
    ps = EV.response_passages(b, names)
    assert len(ps) == 1 and ps[0]["cue"] == "in response to" and "macron" in ps[0]["anchors"]
    b2 = [item(2, "x", "A package was announced in response to weeks of protest.")]     # cue without anchor: no passage
    assert EV.response_passages(b2, names) == []
    b3 = [item(3, "x", "Macron met the press on Tuesday.")]                              # anchor without cue: no passage
    assert EV.response_passages(b3, names) == []


def test_cue_lexicons_es_it():
    names = ["rubio"]
    es = [item(1, "", "Rubio responde a las criticas del gobierno.")]
    it = [item(2, "", "Rubio ha confermato quanto annunciato ieri.")]
    assert EV.response_passages(es, names)[0]["cue"].startswith("responde")
    assert "conferm" in EV.response_passages(it, names)[0]["cue"]


def test_occasion_needs_both_sides_and_date_proximity():
    a = [item(1, "Leaders arrive at the G20 summit")]
    b = [item(2, "G20 summit ends with joint statement")]
    assert EV.occasion_passages(a, b, 1.0)[0]["cue"] == "g20 summit"
    assert EV.occasion_passages(a, b, 5.0) == []
    assert EV.occasion_passages(a, [item(3, "Budget talks collapse")], 1.0) == []


def test_cited_source_and_p0_label():
    a = [item(1, "A", "", url="https://www.example.com/news/2026/10/story-one?utm=1")]
    b = [item(2, "B", "See https://example.com/news/2026/10/story-one for details")]
    ps = EV.cited_passages(a, b)
    assert ps and ps[0]["a_item_id"] == 1
    assert EV.p0_label(ps) == "FOLLOW_UP_SAME_STORYLINE"
    assert EV.p0_label([]) == "PENDING"
    assert EV.p0_label([{"kind": "occasion"}, {"kind": "response"}]) == "SAME_EPISODE"


def test_p0_never_links_without_passage():
    r = P.p0_propose([item(1, "Macron visits Rome")], [item(2, "Macron visits Berlin")], [("macron", "PERSON")], 2.0)
    assert r["label"] == "PENDING" and r["passages"] == []


# ---------------------------------------------------------------- output parser

CTX = "[1] Wire. Headline: Rubio replies. Lead: Rubio said on Monday that talks resume after the strike."


def test_parser_accepts_verbatim_quote():
    raw = json.dumps({"label": "FOLLOW_UP_SAME_STORYLINE", "quote": "talks resume  AFTER the strike"})
    r = P.parse_output(raw, CTX)
    assert r["label"] == "FOLLOW_UP_SAME_STORYLINE" and r["status"] == "ok"


def test_parser_pending_cases():
    q = P.parse_output(json.dumps({"label": "SAME_EPISODE", "quote": "something the model invented entirely"}), CTX)
    assert q["label"] == "PENDING" and q["status"] == "quote_not_verbatim"
    assert P.parse_output(json.dumps({"label": "SAME_EPISODE", "quote": ""}), CTX)["status"] == "no_quote"
    assert P.parse_output(json.dumps({"label": "ABSTAIN", "quote": ""}), CTX) == {"label": "PENDING", "quote": "", "status": "abstain"}
    assert P.parse_output("not json", CTX)["status"] == "unparseable"
    assert P.parse_output(json.dumps({"label": "MAYBE", "quote": ""}), CTX)["status"] == "bad_label"
    assert P.parse_output(json.dumps({"label": "DIFFERENT", "quote": ""}), CTX)["label"] == "DIFFERENT"


# ---------------------------------------------------------------- development-only loading

def _mk(tmp_path, sets, hist_lines, kind):
    d = tmp_path / kind
    d.mkdir()
    (d / "split.json").write_text(json.dumps({"development": ["LK001"], "acceptance": ["LK002"]}))
    (d / "cases.json").write_text(json.dumps({"cases": [{"case_id": "LK001"}, {"case_id": "LK002"}]}))
    (d / "key.json").write_text(json.dumps({"cases": [{"case_id": "LK001"}, {"case_id": "LK002"}]}))
    (d / "label-history.jsonl").write_text("\n".join(hist_lines) + "\n")
    return d


def test_acceptance_labels_never_parsed(tmp_path):
    # the acceptance line is deliberately not valid JSON: any parse of it would raise
    lines = ['{"at": "t", "case": "LK001", "label": "DIFFERENT", "note": "agent-draft (high)"}',
             '{"at": "t", "case": "LK002", "label": "SAME_EPISODE", BROKEN',
             '{"at": "t", "case": "LK001", "label": "SAME_EPISODE"}']
    d = _mk(tmp_path, None, lines, "links")
    out = CM.load_links_dev(d)
    assert list(out) == ["LK001"]
    assert out["LK001"]["gold"] == "DIFFERENT" and out["LK001"]["prov"] == "agent"       # first answer wins
    assert "LK002" not in CM.first_answers(d, ["LK001"])


def test_dev_ids_only_reads_development(tmp_path):
    d = _mk(tmp_path, None, [], "h")
    assert CM.dev_ids(d) == ["LK001"]
