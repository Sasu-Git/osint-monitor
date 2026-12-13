"""Build determinism and label-server validation for evaluations/rescope-replay-v1 (synthetic snapshot, no real DB)."""
import importlib.util
import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1] / "evaluations" / "rescope-replay-v1"
sys.path.insert(0, str(ROOT))
import replaylib as L  # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


LB = _load("links_build", "links/build_sample.py")
NB = _load("lanes_build", "lanes/build_sample.py")
HB = _load("history_build", "history/build_sample.py")
LS = _load("links_ls", "links/label_server.py")
NS = _load("lanes_ls", "lanes/label_server.py")
HS = _load("history_ls", "history/label_server.py")


@pytest.fixture(scope="module")
def snap_path(tmp_path_factory):
    p = tmp_path_factory.mktemp("snap") / "syn.db"
    rng = np.random.default_rng(1)
    c = sqlite3.connect(p)
    c.executescript("""
    create table sources(id integer primary key, name text);
    create table raw_items(id integer primary key, source_id int, title text, content text, published_at text, fetched_at text, embedding blob);
    create table events(id integer primary key, situation_id int, confidence_class text, source_count int, region text);
    create table event_items(id integer primary key, event_id int, item_id int);
    create table entities(id integer primary key, canonical_name text, entity_type text);
    create table event_entities(id integer primary key, event_id int, entity_id int, is_principal int);
    create table item_entities(id integer primary key, item_id int, entity_id int);""")
    c.execute("insert into sources values (1,'Wire'),(2,'Daily')")
    for e in range(1, 31):
        c.execute("insert into entities values (?,?,?)", (e, f"Person {e}", "PERSON"))
    t0 = datetime(2026, 9, 25)
    item = 0
    for d in range(1, 181):
        start = t0 + timedelta(hours=9 * d)
        cls = ["confirmed", "probable", "possible"][d % 3]
        c.execute("insert into events values (?,?,?,?,?)", (d, d % 7 or None, cls, 1 if cls == "possible" else 2 + d % 3,
                                                          ["russia", None][d % 2]))
        for e in rng.choice(30, size=3, replace=False):
            c.execute("insert into event_entities(event_id,entity_id,is_principal) values (?,?,1)", (d, int(e) + 1))
        for j in range(3 + d % 4):
            item += 1
            t = (start + timedelta(hours=2 * j)).isoformat(sep=" ")
            v = rng.normal(size=8).astype(np.float32).tobytes()
            c.execute("insert into raw_items values (?,?,?,?,?,?,?)",
                      (item, 1 + j % 2, f"Headline number {item} about topic {d}", f"Lead text {item} for story {d} " * 3, t, t, v))
            c.execute("insert into event_items(event_id,item_id) values (?,?)", (d, item))
            for e in rng.choice(30, size=2, replace=False):
                c.execute("insert into item_entities(item_id,entity_id) values (?,?)", (item, int(e) + 1))
    c.commit()
    c.close()
    return p


def _links(snap_path, seed):
    sha = L.sha256_file(snap_path)
    with L.open_snapshot(snap_path, sha) as conn:
        s = L.Snapshot(conn, set(), hub_df=40)
        return LB.build(s, seed)


def test_open_snapshot_rejects_sha_mismatch(snap_path):
    with pytest.raises(SystemExit):
        with L.open_snapshot(snap_path, "0" * 64):
            pass


def test_links_determinism_and_strata(snap_path):
    a, b = _links(snap_path, 7), _links(snap_path, 7)
    assert L.dumps({"c": a["cases"], "k": a["keys"], "s": a["split"]}) == L.dumps({"c": b["cases"], "k": b["keys"], "s": b["split"]})
    c = _links(snap_path, 8)
    assert L.dumps(a["cases"]) != L.dumps(c["cases"])
    assert {k["stratum"] for k in a["keys"]} >= {"S2_NEAR", "S3_RANDOM"}
    for k in a["keys"]:
        n = len(k["shared_principals"])
        assert (k["stratum"] == "S1_STRICT") == (n >= 2) and (k["stratum"] != "S2_NEAR" or n == 1)
        assert 0 < k["gap_days"] <= 30
    ids = set(a["split"]["development"]) | set(a["split"]["acceptance"])
    assert ids == {k["case_id"] for k in a["keys"]} and not set(a["split"]["development"]) & set(a["split"]["acceptance"])
    # cases sharing a Development share a side
    side = {c: s for s, v in a["split"].items() for c in v}
    byd = {}
    for k in a["keys"]:
        for d in (k["dev_a"], k["dev_b"]):
            assert byd.setdefault(d, side[k["case_id"]]) == side[k["case_id"]]
    blob = json.dumps(a["cases"])
    assert "dev_a" not in blob and "stratum" not in blob


def test_lanes_and_history_determinism(snap_path):
    sha = L.sha256_file(snap_path)
    with L.open_snapshot(snap_path, sha) as conn:
        s = L.Snapshot(conn, set(), hub_df=40)
        n1, n2 = NB.build(s, 3), NB.build(s, 3)
        items, inv = HB.load_items(conn, s)
        h1, h2 = HB.build(s, items, inv, 3), HB.build(s, items, inv, 3)
    assert L.dumps(n1["cases"]) == L.dumps(n2["cases"]) and L.dumps(h1["cases"]) == L.dumps(h2["cases"])
    assert len(n1["cases"]) > 0 and len(h1["cases"]) > 0
    for k in h1["keys"]:
        assert sorted(c["method"] for c in k["candidates"]) == ["embedding", "embedding", "principal", "principal", "random"]
    assert "method" not in json.dumps(h1["cases"])


def _app(mod, cases, tmp_path):
    (tmp_path / "cases.json").write_text(json.dumps({"cases": cases}), encoding="utf-8")
    return mod.App(tmp_path)


def test_links_label_validation(tmp_path):
    case = {"case_id": "LK001", "a": {"items": [{"source": "x", "published_at": "t", "title": "Alpha strike hits depot", "text": "Officials said the depot burned."}]},
            "b": {"items": [{"source": "y", "published_at": "t", "title": "Retaliation follows", "text": "Forces responded to the depot strike."}]}}
    app = _app(LS, [case], tmp_path)
    ok = {"label": "FOLLOW_UP_SAME_STORYLINE", "confidence": None, "passage": "responded to the depot strike", "note": None}
    assert app.entry_problems("LK001", ok) == []
    assert app.entry_problems("LK001", {**ok, "passage": "invented words not in reports"})
    assert app.entry_problems("LK001", {**ok, "passage": None})
    assert app.entry_problems("LK001", {"label": "DIFFERENT", "passage": None}) == []
    assert app.entry_problems("LK001", {"label": "CANNOT_TELL", "passage": None})
    assert app.entry_problems("LK001", {"label": "BOGUS"})
    assert app.problems({}) == ["LK001: not labelled"]


def test_lanes_label_validation(tmp_path):
    case = {"case_id": "LN001", "n_reports": 1, "independent_origins": 2, "first_report": "a", "last_report": "b",
            "reports": [{"source": "s", "published_at": "t", "title": "T", "text": "x"}]}
    app = _app(NS, [case], tmp_path)
    ok = {"lane": "NOTABLE", "changes_assessment": "no", "high_consequence": ["NONE"], "note": None}
    assert app.entry_problems("LN001", ok) == []
    assert app.entry_problems("LN001", {**ok, "lane": "TOP"})
    assert app.entry_problems("LN001", {**ok, "high_consequence": []})
    assert app.entry_problems("LN001", {**ok, "high_consequence": ["T6"]})
    assert app.entry_problems("LN001", {**ok, "high_consequence": ["NONE", "T3"]})
    assert app.entry_problems("LN001", {**ok, "high_consequence": ["T3", "T7"]}) == []
    f = app.entry_from_form("LN001", {"lane": ["MAIN_UPDATE"], "changes_assessment": ["yes"], "high_consequence": ["T7", "T1"]})
    assert f["high_consequence"] == ["T1", "T7"]


def test_history_label_validation_and_freeze(tmp_path):
    cands = [{"cand_id": f"c{i}", "source": "s", "published_at": "t", "title": f"Earlier item {i}", "text": f"Background paragraph number {i} here."} for i in range(1, 6)]
    case = {"case_id": "HX001", "n_reports": 1, "first_report": "a", "last_report": "b",
            "development": [{"source": "s", "published_at": "t", "title": "R", "text": "x"}], "candidates": cands}
    app = _app(HS, [case], tmp_path)
    marks = {f"c{i}": "irrelevant" for i in range(1, 6)}
    assert app.entry_problems("HX001", {"marks": marks, "passages": {}}) == []
    bad = {**marks, "c2": "explains"}
    assert app.entry_problems("HX001", {"marks": bad, "passages": {}})
    assert app.entry_problems("HX001", {"marks": bad, "passages": {"c2": "Background paragraph number 3 here."}})  # wrong candidate
    assert app.entry_problems("HX001", {"marks": bad, "passages": {"c2": "Background paragraph number 2 here."}}) == []
    assert app.entry_problems("HX001", {"marks": {"c1": "irrelevant"}, "passages": {}})
    # append-only history and freeze
    e = {"marks": marks, "passages": {}, "note": None}
    app.save({"HX001": e})
    app.log_save("HX001", e)
    app.log_save("HX001", {**e, "note": "edit"})
    assert len(app.history_path.read_text().splitlines()) == 2
    import labelkit as K
    assert K.freeze(app) == 0 and app.frozen and K.freeze(app) == 1
