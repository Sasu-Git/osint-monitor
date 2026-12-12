"""postdeploy_check --runtime must catch a dead tier even when total run counts look normal (2026-11-23)."""
import importlib.util
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

spec = importlib.util.spec_from_file_location("postdeploy_check",
                                              Path(__file__).resolve().parents[1] / "scripts" / "postdeploy_check.py")
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)


def _db(rows):
    c = sqlite3.connect(":memory:")
    c.execute("create table pipeline_runs (tier text, started_at text, items_new int)")
    c.executemany("insert into pipeline_runs values (?,?,?)", rows)
    return c


def test_dead_warm_tier_fails_while_hot_passes():
    since = datetime(2026, 11, 23, 0, 0)
    now = since + timedelta(days=2)
    rows = [("hot", str(since + timedelta(seconds=150 * i)), 1) for i in range(int(2 * 86400 / 150))]
    rows += [("warm", str(since + timedelta(minutes=10 * i)), 20) for i in range(6)]          # dies after 1 h
    rows += [("cold", str(since + timedelta(hours=i)), 5) for i in range(48)]
    res = {name.split()[0]: (ok, detail) for name, ok, detail in pc.tier_cadence(_db(rows), since, now)}
    assert res["hot"][0] and res["cold"][0]
    assert not res["warm"][0] and "longest silence" in res["warm"][1]


def test_silence_since_last_run_counts():
    since = datetime(2026, 11, 23, 0, 0)
    rows = [("warm", str(since + timedelta(minutes=10 * i)), 1) for i in range(3)]
    res = {n.split()[0]: ok for n, ok, _ in pc.tier_cadence(_db(rows), since, since + timedelta(hours=3))}
    assert res["warm"] is False
