# Cross-Development link set v2 (positive-rich, P1-stratified): SPEC

**Status: FROZEN 2026-12-14** (brief of the main session, after the owner ruling of 2026-12-14 in `docs/upstream/DECISIONS.md`, commit 465317f:
P1 stays review-only and a new positive-rich frozen set is built). Nothing is labelled or scored. This round is build + freeze + label pages only.
The whole set is a one-time acceptance test of the frozen P1 proposer against bar 2 (FOLLOW_UP proposal precision >= 0.70, `ACCEPTANCE-BARS.md` of
eval/proto-linker, 1b3c5f6). P1 is NOT scored against labels here.

## 1. Case, display, labels
As replay-v1 `links/SPEC.md` sections 2 and 6: pair of distinct stored Developments A (earlier by earliest member time) and B, gap > 0 and <= 30 days,
3 representative reports a side (centroid-nearest, lead preferred, time order), lead <= 600 characters. Same five labels plus pending (SAME_EPISODE,
FOLLOW_UP_SAME_STORYLINE, RECURRING_SEPARATE_OCCURRENCE, DIFFERENT, CANNOT_TELL). Label server and display format are the replay-v1 ones
(`label_server.py`, `labelkit.py`, copied; changes: id prefix `LV`, port 8799). The page reads `cases.json` only. Evidence passage required for every
label except DIFFERENT. Labels may not be agent-drafted for this set unless the owner says so; the first answer per case in `label-history.jsonl` is the blind primary basis.

## 2. Snapshot, pool
Snapshot `data/eval/upstream-gold-20261123/gold-snap.db` sha256 `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c` (verified; backup-API copy; query_only).
Pool: all pairs sharing >= 1 non-hub PERSON/ORG principal (loose rule (b), frozen `hubs.json` sha256 `58c34bb5...e05b7e`) with A.t0 < B.t0 <= 30 days: 1,222 pairs
(2,180 Developments; equals the load-check count). Exclusion: every pair touching a Development that appears in (a) the replay-v1 links set (all 133 cases, 174 Developments),
(b) the replay-v1 history set (30 Developments, ids only), (c) the proto-linker load-check output (80 Developments); union 237 Developments. **992 pairs excluded, pool = 230.**
The proto-linker dev/acceptance outputs on links cover replay-v1 cases only (already in (a)). The long-horizon exclusion of replay-v1 is NOT applied (not requested; those sets are separate).

## 3. P1 run (frozen, once, whole pool)
Frozen P1 imported unchanged from `osint-monitor-protolink/evaluations/proto-linker` (eval/proto-linker, ce33f46; FROZEN-PROPOSER.md e3c01ed). Verified before run: sha256 of
prompt.py, proposers.py, candidates.py, evidence.py, common.py, data.py (all equal to FROZEN-PROPOSER.md), hubs.json, model `qwen3:4b` digest prefix 359d7dd4bcda. P1 saw exactly the shown items (representative 3 a side) plus mechanical evidence passages.
Runner `p1_run.py` (committed c92f886 before the run), append-only ledger `p1-ledger.jsonl`, refuses a second run, aborts on any call error, no resume. Own Windows Ollama server on 127.0.0.1:11435.
One run, no crash. Output over the 230 pairs: DIFFERENT 165, SAME_EPISODE 29, FOLLOW_UP_SAME_STORYLINE 27, RECURRING 1, PENDING 8 (2 no_quote, 6 quote_not_verbatim).

## 4. Strata (label-free; never shown)
| Stratum | Rule | Size |
|---|---|---|
| S1 | all P1 link proposals (FOLLOW_UP 27, SAME_EPISODE 29, RECURRING 1) | 57 |
| S2 | seeded random sample of P1 DIFFERENT candidates (pool 165), size = |S1| | 57 |
| S3 | seeded random non-candidate pairs (gap <= 30 d, no shared non-hub PERSON/ORG principal, no excluded Development, not a pool pair), cap 4 cases per Development over S1+S2+S3 for S2/S3 draws | 15 |
Total 129 cases. Seed `20261214` (random.Random of f"20261214-v2-s2", "-v2-s3", "-v2-order"). P1 PENDING pairs (8) are in no sampled stratum.

## 5. Blindness
P1 label, status, quote, stratum, Development ids and shared principals are in `key.json` only. `cases.json` has case ids `LV001..LV129` in seeded shuffled order and the displayed items, identical across strata.

## 6. Size check
Required S1 FOLLOW_UP >= 25 before freezing. Result 27: passed (`size-check.json`).

## 7. Split
One acceptance-only split: all 129 cases are acceptance, development empty (`split.json`). One-time test: no tuning on this set.

## 8. Planned measures (defined, not run)
Bar 2 as in ACCEPTANCE-BARS.md: FOLLOW_UP proposal precision = share of S1 P1-FOLLOW_UP cases (27) whose owner label is FOLLOW_UP_SAME_STORYLINE, CANNOT_TELL excluded, Wilson 95% CI. Reported, not gated: SAME_EPISODE and RECURRING precision, S2 true-link share (missed links), S3 controls. No new threshold is invented; bar 2 (0.70) is the approved one.

## 9. Deviations from the recommended design
1. S1 includes the single RECURRING proposal (design named FOLLOW_UP and SAME_EPISODE); reported by label.
2. S2 pool = P1 DIFFERENT only; 8 PENDING pairs are not sampled.
3. The history set's Developments (30) and the load-check Developments (80) are excluded in addition to the replay-v1 links Developments (design named replay-v1 links and proto-linker dev/acceptance outputs; load-check is a proto-linker output).
