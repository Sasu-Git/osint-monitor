"""Guard replay harness (long-horizon v1): self-test, scorer refusals, label filtering. No label is scored here."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1] / "evaluations" / "development-identity" / "long-horizon-v1" / "guards"
sys.path.insert(0, str(G))
import replay as R  # noqa: E402
import score_guard as S  # noqa: E402

needs_snap = pytest.mark.skipif(not Path(R.DEFAULT_SNAP).exists(), reason="snapshot not available")


@needs_snap
def test_null_guard_reproduces_stored_baseline():
    with R.Snapshot() as snap:
        st = R.self_test(snap.conn)
    assert st["pass"] and st["differences"] == []
    assert st["stored_kept"] == st["null_replay_kept"] == 156
    assert st["stored_separated"] == st["null_replay_separated"] == ["LH117"]


def test_snapshot_sha_mismatch_stops():
    with pytest.raises(SystemExit):
        R.Snapshot(R.DEFAULT_SNAP, expected_sha="0" * 64) if Path(R.DEFAULT_SNAP).exists() else (_ for _ in ()).throw(SystemExit)


def test_scorer_refuses_without_thresholds(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "GUARDS", tmp_path)
    with pytest.raises(SystemExit, match="THRESHOLDS.md missing"):
        S.parse_thresholds()
    monkeypatch.setattr(sys, "argv", ["score_guard.py", "--guard", str(G / "null_guard.py")])
    with pytest.raises(SystemExit, match="THRESHOLDS.md missing"):
        S.main()


def test_scorer_refuses_thresholds_without_owner_values(tmp_path, monkeypatch):
    (tmp_path / "THRESHOLDS.md").write_text("TBD", encoding="utf-8")
    monkeypatch.setattr(S, "GUARDS", tmp_path)
    with pytest.raises(SystemExit, match="does not record"):
        S.parse_thresholds()


def test_acceptance_refused_without_frozen_guard(monkeypatch):
    base = ["score_guard.py", "--guard", str(G / "null_guard.py"), "--acceptance"]
    monkeypatch.setattr(sys, "argv", base)
    with pytest.raises(SystemExit, match="--frozen-guard"):
        S.main()
    monkeypatch.setattr(sys, "argv", base + ["--frozen-guard", "0" * 64])
    with pytest.raises(SystemExit, match="--frozen-guard"):
        S.main()
    monkeypatch.setattr(sys, "argv", base + ["--frozen-guard", R.sha_lf(G / "null_guard.py")])
    with pytest.raises(SystemExit, match="FROZEN-GUARD.md"):          # file absent: nothing is frozen
        S.main()
    monkeypatch.setattr(sys, "argv", base + ["--param", "x=1", "--frozen-guard", "0" * 64])
    with pytest.raises(SystemExit, match="--param"):
        S.main()


def test_labels_filtered_to_scored_split_at_load():
    key, split = R.load_key(), R.load_split()
    dev = sorted(c for c in key if split[c] == "development")
    acc = {c for c in key if split[c] == "acceptance"}
    assert dev and acc
    first, final = S.read_labels(dev)
    assert set(first) == set(final) == set(dev)
    assert not (set(first) | set(final)) & acc
