# Re-scope replay v1: frozen cases and measures (frozen 2026-12-13)

Step 3 of the re-scope plan (`docs/upstream/RESCOPE-20261213-v2.md` section 9). Three sets built from one snapshot
(`data/eval/upstream-gold-20261123/gold-snap.db`, sha256 `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c`,
backup-API copy, never committed). Nothing here labels, scores, tunes or builds a linker or lane model. No pass bars exist.
**Acceptance halves are scored once, after any proposer is frozen.** Development halves may be used earlier (O6).

| Set | Dir | Port | Cases | Dev / acceptance | Decision |
|---|---|---|---|---|---|
| Cross-Development links | `links/` | 8796 | 133 (S1 53, S2 50, S3 30) | 74 / 59 | O6 |
| Surfacing lanes | `lanes/` | 8797 | 50 | 25 / 25 | O8 |
| Historical context | `history/` | 8798 | 30 | 15 / 15 | O5 |

Each dir: `SPEC.md`, `SPEC-FREEZE.md`, `build_sample.py`, `cases.json` (blind label input), `key.json` (never read by the label
server), `split.json`, `manifest.json`, `label_server.py`; `links/hubs.json`. Shared code: `replaylib.py`, `labelkit.py`.

## Rebuild (same seed gives identical files)

    HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> <set>/build_sample.py --snapshot <gold-snap.db> --lh-key <long-horizon key.json>

`--lh-key` is `evaluations/development-identity/long-horizon-v1/key.json` from `origin/eval/long-horizon-identity` (ids only).
The sha256 is verified first; a mismatch stops the build.

## Labelling and freeze procedure

    python <set>/label_server.py --port <port>   # 127.0.0.1 only; saves labels.yaml and appends label-history.jsonl
    python <set>/label_server.py --validate      # every case labelled, well-formed, passages copied from the shown reports
    python <set>/label_server.py --freeze        # validate, write labels-freeze.json (hashes of labels and history); edits refused

The first answer per case is the blind primary basis; later edits stay in the history. Labels are written next to `cases.json`
and are not part of the spec freeze (`SPEC-FREEZE.md`: Labels 0 at freeze). Run labelling before any proposer output is seen.
Specs, samples and scoring rules change only by a dated amendment appended to `SPEC-FREEZE.md`.

Tests: `tests/test_rescope_replay.py` (build determinism on a synthetic snapshot, label-server validation, freeze).
