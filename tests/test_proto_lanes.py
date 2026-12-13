"""Tests for evaluations/proto-lanes (surfacing-lane prototype, development half only)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluations" / "proto-lanes"))

import common  # noqa: E402
import l1  # noqa: E402
import lanes  # noqa: E402
import lineage  # noqa: E402
import triggers  # noqa: E402
from osint_monitor.core.models import EvidenceItem  # noqa: E402
from datetime import datetime, timedelta  # noqa: E402


def ev(i, source, title, text="", hours=0):
    return EvidenceItem(item_id=i, source_name=source, title=title, text=text,
                        published_at=datetime(2026, 10, 1) + timedelta(hours=hours))


# ---- lineage collapse
def test_speaker_canonicalisation():
    assert lineage.canonical_speaker("President Trump") == "trump"
    assert lineage.canonical_speaker("Donald Trump") == "trump"
    assert lineage.canonical_speaker("White House") == "white house"
    assert lineage.canonical_speaker("Officials") is None
    assert lineage.canonical_speaker("Iran") is None


def test_speakers_found_in_title_and_lead():
    s = dict(lineage.item_speakers("Lavrov said talks would resume", "The Pentagon announced a deployment"))
    assert set(s) == {"lavrov", "pentagon"}


def test_collapse_merges_origins_with_same_speaker():
    items = [ev(1, "Outlet A", "Putin said the offer stands", hours=0),
             ev(2, "Outlet B", "Putin said the offer stands, Moscow press", hours=1),
             ev(3, "Outlet C", "Floods hit the coast", hours=2)]
    raw = lineage.count_lineages(items, collapse=False)
    col = lineage.count_lineages(items, collapse=True)
    assert raw["n_lineages"] == 3 and col["n_lineages"] == 2
    assert col["merges"][0]["speaker"] == "putin"
    assert col["item_lineage"][1] == col["item_lineage"][2] != col["item_lineage"][3]


def test_no_collapse_without_shared_speaker():
    items = [ev(1, "A", "Putin said the offer stands"), ev(2, "B", "Xi said trade will grow")]
    assert lineage.count_lineages(items)["n_lineages"] == 2


def test_new_lineage_window():
    items = [ev(1, "A", "Quake hits town", hours=0), ev(2, "B", "Quake hits the town again", hours=60),
             ev(3, "C", "Rescue continues after quake", hours=70)]
    lin = lineage.count_lineages(items)
    assert lineage.new_lineage_in_window(items, lin["item_lineage"], 24.0) == 2


# ---- triggers
def test_t1_t2_t5():
    assert triggers.detect_t1("Fed holds rates steady after meeting")
    assert not triggers.detect_t1("Fed up with delays, residents march")
    assert triggers.detect_t2("Prime minister resigns after coalition collapse")
    assert triggers.detect_t2("Putin appointed new defence chief")
    assert not triggers.detect_t2("Iowa Wins Big Under President Trump")
    assert triggers.detect_t5("Parliament passes budget after long debate")
    assert triggers.detect_t5("US announces new tariffs on steel")
    assert not triggers.detect_t5("Budget airline adds routes")


def test_t3_max_not_sum_and_threshold():
    items = [{"item_id": 1, "source": "A", "title": "Strike kills 20 people, officials said", "text": ""},
             {"item_id": 2, "source": "B", "title": "Death toll rises to 24 after strike", "text": ""}]
    r = triggers.detect_triggers(items)
    assert "T3" not in r["fired"] and r["max_toll"] == 24      # 20 + 24 would be 44 if summed
    items.append({"item_id": 3, "source": "C", "title": "Death toll rises to 31, health ministry says", "text": ""})
    r = triggers.detect_triggers(items)
    assert r["fired"]["T3"][0]["toll"] == 31 and "health ministry" in r["fired"]["T3"][0]["attribution"].lower()


def test_t3_ignores_years_and_ages():
    assert triggers.detect_t3("In 2019 killed in the war") == []
    assert triggers.detect_t3("a 40-year-old man died") == []


def test_t4_needs_two_states_and_action():
    assert triggers.detect_t4("Iran strikes US base in Iraq")
    assert not triggers.detect_t4("Iran hosts trade talks")
    assert not triggers.detect_t4("Settlers attack West Bank village")


def test_t7_denial_from_other_party_and_lineage():
    items = [{"item_id": 1, "source": "A", "title": "Kyiv said forces destroyed the depot", "text": ""},
             {"item_id": 2, "source": "B", "title": "Moscow denied the depot was hit", "text": ""}]
    r = triggers.detect_triggers(items, item_origin={1: "LA", 2: "LB"})
    assert "T7" in r["fired"] and r["fired"]["T7"][0]["denier"] == "moscow"
    assert "T7" not in triggers.detect_triggers(items, item_origin={1: "LA", 2: "LA"})["fired"]


def test_t6_is_flag_only_and_never_raises_threshold():
    r = triggers.detect_triggers([{"item_id": 1, "source": "A", "title": "x", "text": ""}], stored_event_type="military_action")
    assert r["T6_flag"] is True and r["fired"] == {}
    assert lanes.threshold(r["fired"]) == 2
    assert lanes.threshold({"T7": []}) == 3 and lanes.threshold({"T3": []}) == 3


def test_heads_exist_in_actors_yaml():
    assert set(triggers.HEAD_NAMES) <= triggers.heads_from_actors_yaml()


# ---- mechanical AWAITING step and L0
def test_awaiting_step():
    assert lanes.awaiting(1, {}) and not lanes.awaiting(2, {})
    assert lanes.awaiting(2, {"T4": []}) and not lanes.awaiting(3, {"T4": []})


def test_l0_rule():
    assert lanes.l0_lane({"T3": []}, 0, 9) == "MAIN_UPDATE"
    assert lanes.l0_lane({"T7": []}, 0, 9) == "NOTABLE"          # T7 raises the threshold but is not an L0 MAIN trigger
    assert lanes.l0_lane({}, 3, 2) == "MAIN_UPDATE" and lanes.l0_lane({}, 1, 2) == "NOTABLE"


# ---- parser
def test_parser_ok_and_quote_check():
    ev_txt = "Iran rules out US talks until demands are met"
    r = l1.parse_response('{"lane":"MAIN_UPDATE","changes_assessment":"yes","reason":"\\"rules out US talks\\" closes a channel"}', ev_txt)
    assert r["ok"] and r["lane"] == "MAIN_UPDATE" and r["quote_ok"] is True
    r = l1.parse_response('{"lane":"NOTABLE","changes_assessment":"no","reason":"\\"made up phrase\\" here"}', ev_txt)
    assert r["quote_ok"] is False


def test_parser_tolerates_fences_and_rejects_bad():
    r = l1.parse_response('```json\n{"lane":"notable","changes_assessment":"maybe","reason":"x"}\n```')
    assert r["ok"] and r["lane"] == "NOTABLE" and r["changes_assessment"] is None
    assert l1.parse_response("not json")["error"] == "no_json"
    assert l1.parse_response('{"lane":"AWAITING_CORROBORATION"}')["error"] == "bad_lane"
    assert l1.parse_response("")["ok"] is False


# ---- dev-only filter
def test_dev_only_loaders_never_return_acceptance():
    split = json.loads((common.LANES / "split.json").read_text(encoding="utf-8"))
    acc, dev = set(split["acceptance"]), set(split["development"])
    assert len(dev) == 25 and not (acc & dev)
    for loader in (common.load_dev_labels, common.load_dev_cases, common.load_dev_key):
        got = set(loader())
        assert got == dev and not (got & acc)


def test_label_loader_skips_acceptance_lines_before_parsing(tmp_path):
    (tmp_path / "split.json").write_text(json.dumps({"development": ["LN001"], "acceptance": ["LN002"]}), encoding="utf-8")
    good = {"case": "LN001", "lane": "NOTABLE", "changes_assessment": "no", "high_consequence": ["NONE"]}
    (tmp_path / "label-history.jsonl").write_text(
        json.dumps({"case": "LN002", "lane": "MAIN_UPDATE"}) + "\n{broken acceptance line \"case\": \"LN002\"\n" +
        json.dumps(good) + "\n" + json.dumps({**good, "lane": "MAIN_UPDATE"}) + "\n", encoding="utf-8")
    out = common.load_dev_labels(tmp_path)
    assert list(out) == ["LN001"] and out["LN001"]["lane"] == "NOTABLE"      # first answer kept; broken acceptance line never parsed
