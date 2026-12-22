# Cross-Development link set v3 (binary P1 test): SPEC

**Status: NOT FROZEN. Size check failed (section 10): |S1| = 38 < 40. No freeze, no case files, no label page.** Built 2026-12-22 on the brief of the main session, after the owner ruling of 2026-12-22 in
`docs/upstream/DECISIONS.md` ("Owner ruling, 2026-12-22: binary P1 test (replay-v3) pass marks, set before any run"; branch
`design/upstream-representation`, commit 9166b18). Nothing is labelled or scored. This round is build + one frozen P1 run + freeze + label page only.
The set is a one-time test of the frozen P1 proposer (FROZEN-PROPOSER.md, e3c01ed) read as a binary linker.

## 0. Pass marks (copied verbatim from the ruling, fixed before this build; unchanged here)
- **Bar A, "linked" precision:** share of P1 "linked" proposals (any of SAME_EPISODE / FOLLOW_UP / RECURRING) that the
  owner labels as any link, CANNOT_TELL excluded, point estimate, **>= 0.90**. Wilson 95% CI reported.
  Caveat on record: replay-v2's post-hoc any-link 50/54 = 0.93 was seen before this bar was set.
- **Bar 1 carries over:** false links on owner-DIFFERENT pairs <= 0.05.
- **Minimum size:** >= 40 P1 "linked" proposals in the pool before freezing; if short, no freeze and no test.
- Frozen P1 (`e3c01ed`) unchanged; its type output is ignored (binary reading). Developments used in replay-v1,
  replay-v2, the acceptance test and the load check are excluded. Labels blind, owner only. One run, one score.

## 1. Case, display, labels
As replay-v2 `links/SPEC.md` section 1 (replay-v1 SPEC sections 2 and 6): pair of distinct stored Developments A (earlier by earliest member time) and B,
gap > 0 and <= 30 days, 3 representative reports a side (centroid-nearest, lead preferred, time order), lead <= 600 characters. Same five labels
(SAME_EPISODE, FOLLOW_UP_SAME_STORYLINE, RECURRING_SEPARATE_OCCURRENCE, DIFFERENT, CANNOT_TELL). Label server and display format are the replay-v2 ones
(`label_server.py`, `labelkit.py`; changes: id prefix `LW`, port 8797). The page reads `cases.json` only. Evidence passage required for every
label except DIFFERENT. Labels by the owner only, never agent-drafted; the first answer per case in `label-history.jsonl` is the blind primary basis.
Offline route (as in v2): `cases_for_labelling.json` (case content + empty label, confidence, passage, note fields) and `import_labels.py`.

## 2. Snapshot, pool
Snapshot: VM `deploy-20261222/backup-final-20261222-115107.db` copy `data/eval/rescope-replay-v3/snap.db`, sha256
`876092087631b8923c759d836868e936202eed1608f5292e9fc03af690f33a85` (verified before every read; read-only attribute; backup-API copy to a temp dir, query_only).
Development ids of the gold snapshot (2,180) are all present in this snapshot (same ids; 41 of them have gained members). 2,970 Developments in total.
Pool: pairs sharing >= 1 non-hub PERSON/ORG principal (loose rule (b), frozen `hubs.json` sha256 `58c34bb5...e05b7e`; the hub set recomputed on this snapshot
equals the frozen list) with A.t0 < B.t0 <= 30 days, AND B.t0 later than the maximum Development `first_reported_at` of the gold snapshot
(`2026-11-23 09:31:09.037456`; gold sha256 `7463859a...964c3c`, verified). A may be older.
Counts: loose rule, all pairs 1,630; with fresh B side (pairs before exclusion) **410**; excluded 182; **pool 228**.
Exclusions: every pair touching a Development listed in the sources below (ids from `exclusion-src/`, git-show extracts at the named commits).
| Source | Commit | Developments |
|---|---|---|
| replay-v1 links set (all 133 cases) | 650d5bc `links/key.json` | 174 |
| replay-v1 history set | 650d5bc `history/key.json` | 30 |
| proto-linker load-check output | ce33f46 `outputs/load-check-p1.jsonl` | 80 |
| replay-v2 pool (230 pairs) | 0b1d6db `links/pool.json` | 215 |
| replay-v2 cases (129) | 0b1d6db `links/key.json` | 179 |
| proto-linker acceptance set (acceptance ledger cases, replay-v1 ids) | ce33f46 `acceptance-ledger.jsonl` | 83 |
Union 472 Developments (overlaps between sources).

## 3. P1 run (frozen, once, whole pool)
Frozen P1 is the vendored copy in `frozen-src/` (extracted from ce33f46 / 650d5bc; all six P1 files, `replaylib.py` and `hubs.json` match the
FROZEN-PROPOSER.md hashes, verified in `p1_run.py` before the run). Model `qwen3:4b` digest prefix 359d7dd4bcda, ollama 0.24.0, own server on 127.0.0.1:11435.
Runner `p1_run.py` (committed with `pool.json` before the run), append-only ledger `p1-ledger.jsonl`, refuses a second run, aborts on any call error, no resume.
P1 sees exactly the shown items (representative 3 a side) plus mechanical evidence passages. The binary reading maps the output: linked = SAME_EPISODE,
FOLLOW_UP_SAME_STORYLINE, RECURRING_SEPARATE_OCCURRENCE; not linked = DIFFERENT; PENDING = no proposal (not linked, not sampled).

## 4. Strata (label-free; never shown)
| Stratum | Rule |
|---|---|
| S1 | all P1-linked proposals (any of the three link outputs) |
| S2 | seeded random sample of P1-DIFFERENT pool pairs, size = |S1| |
| S3 | 15 seeded random non-candidate pairs (gap <= 30 d, no shared non-hub PERSON/ORG principal, not a loose-rule pair, no excluded Development), cap 4 cases per Development over S1+S2+S3 for S2/S3 draws |
Seed `20261222` (random.Random of f"20261222-v3-s2", "-v3-s3", "-v3-order"). P1 PENDING pairs are in no sampled stratum; count reported.

## 5. Blindness
P1 label, status, quote, stratum, Development ids and shared principals are in `key.json` only. `cases.json` has case ids `LW001..` in seeded shuffled order and the
displayed items, identical across strata. `cases_for_labelling.json` is derived from `cases.json` only.

## 6. Size check
Required |S1| >= 40 before freezing (`size-check.json`). If short: nothing frozen, no case files written.

## 7. Split
One acceptance-only split (as v2): every case is acceptance, development empty. One-time test: no tuning on this set.

## 8. Planned measures (defined, not run; `score_v3.py`, tested on synthetic labels only)
- Bar A (gate): |S1| cases with owner label != CANNOT_TELL; k = owner label in {SAME_EPISODE, FOLLOW_UP, RECURRING}; precision k/n >= 0.90, Wilson 95% CI.
- Bar 1 (gate, carried over): owner-DIFFERENT pairs that P1 proposed as linked, over owner-DIFFERENT pairs. Reported with two estimators as in `score_v2.py`:
  sample (all labelled cases) and pool-weighted (S1 whole, S2 weighted to the P1-DIFFERENT pool). The ruling does not name the estimator: **OWNER REVIEW NEEDED**;
  the scorer prints both figures against 0.05 and no combined Bar 1 verdict.
- Basis: first answer (blind primary) and final labels both reported; a different Bar A verdict between bases is flagged.
- Reported, not gated: S2 missed links, S3 controls, per-type precision (type ignored for gating), P1 PENDING count. No threshold is invented.

## 9. Deviations from the v2 design (all recorded; those requested by the brief marked B)
1. (B) New branch/worktree, folder, id prefix `LW`, port 8797, seed 20261222.
2. (B) Fresh-side pool rule (B.t0 after gold maximum `first_reported_at`); exclusion sources extended (replay-v2 pool + cases, acceptance ledger).
3. (B) S1 = all P1-linked proposals (binary), size check |S1| >= 40 instead of FOLLOW_UP >= 25. S2 = sample of P1-DIFFERENT, as v2.
4. Frozen P1 files are committed as a vendored copy under `frozen-src/` (the proto-linker and replay-v1 worktrees no longer exist); hashes verified as in v2.
5. `p1_run.py` gained `--pool-only` (builds `pool.json` and stops, so the pool is committed before the run) and refuses to proceed if a rebuilt pool differs from the committed one.
6. v2's assertion that the recomputed hub list equals the frozen list became a recorded comparison (identical: no differences) because the snapshot differs.
7. S3 is not restricted to a fresh B side (v2 rule: any non-candidate pair with gap <= 30 d among non-excluded Developments); S3 is a control for P1 DIFFERENT behaviour only.
8. The basis for Bar A is the first answer per case (brief item 7), with final labels reported beside it; v2 gated on final labels after owner amendment A1. A rule amendment by the owner, if any, is appended dated, as in v2.

## 10. Result of the P1 run and size check (2026-12-22)
One run over the 228-pair pool, no crash, no error, no resume. Ledger `p1-ledger.jsonl` (start 13:06 UTC, end 14:40 UTC; P1 wall-clock 5,636.3 s = 93.9 min).
P1 output: DIFFERENT 184, SAME_EPISODE 17, FOLLOW_UP_SAME_STORYLINE 20, RECURRING 1, PENDING 6 (1 no_quote, 5 quote_not_verbatim).
P1-linked (any link output) = 38. Required >= 40. **Size check failed: nothing frozen.** Per the ruling: no freeze and no test. `size-check.json` holds the numbers.
`build_sample.py` stopped before drawing S2/S3; `cases.json`, `key.json`, `split.json`, `manifest.json`, `cases_for_labelling.json` do not exist.
