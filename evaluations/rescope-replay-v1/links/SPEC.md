# Cross-Development link set (O6): SPEC

**Status: FROZEN 2026-12-13** (owner pre-approved the recommended defaults of every open item, section 9). Nothing is labelled,
scored or run through any linker. Sample, case files, split and measures change only by a dated amendment in `SPEC-FREEZE.md`.
Governing text: `docs/upstream/RESCOPE-20261213-v2.md` sections 2.2, 5, 7 (O4, O6, O8 and the review-load amendment).

## 1. Purpose

The long-horizon set judges pairs inside one stored Development. It cannot measure links across Developments, RECURRING, or
missed links. This set measures (a) how many true cross-Development links the strict candidate rule finds (candidate recall) and
(b) confirmed-link precision per edge type and false links on DIFFERENT pairs for any future linker. It is a measuring
instrument. No linker, rule or model is built or tuned here.

## 2. Case

A pair of distinct stored Developments (rows in `events` of the snapshot), A earlier than B by earliest member report time
(published_at, else fetched_at), gap > 0 and <= 30 days. Each side shows up to 3 report headlines plus leads (<= 600 characters)
with outlet and publication time. The 3 reports are the ones nearest the Development's embedding centroid, preferring reports with
a non-empty lead, in time order: the same rule for every stratum, so display does not reveal the stratum. A GDELT metadata stub
("Domain: ... | Language: ... | Source country:") is shown as an empty lead.

Snapshot: `data/eval/upstream-gold-20261123/gold-snap.db`, sha256 `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c`
(verified before use; backup-API copy in a temp dir, opened query_only). Seed `20261214`.

## 3. Hub list and shared principals

- Entity key: normalised canonical name (casefold, no leading "the", no single-letter initials, "u.s." to "us"); a single-token
  PERSON name merges into the unique multi-token PERSON name ending with it ("Trump" to "Donald Trump"). This repairs spelling
  splits only; it is not entity resolution.
- Principal: `event_entities.is_principal = 1`. Shared principals count PERSON and ORG keys only.
- Entity document frequency: number of Developments (all 2,180 in the snapshot) in which the key is principal.
- **Hub: a PERSON/ORG key with document frequency >= 30. Hub list size: 4** (`trump` 123, `donald trump` 80, `european union` 42,
  `united nations` 32; full list `hubs.json`). Hubs are not counted as shared principals.
- Sensitivity (pool of S1 pairs within 30 days, after the long-horizon exclusion): threshold 15 gives 9 hubs and 42 pairs; 30 gives
  4 hubs and 137 pairs; 50 gives 2 hubs and 141 pairs; no hub filter gives 1,980 pairs. The strict rule "2 shared PERSON/ORG
  principals, hubs filtered" therefore yields at most 137 distinct pairs on this snapshot, not the ~65 a day the impact review
  quoted (that figure was for 1 shared PERSON/ORG/NORP principal).

## 4. Strata (label-free sampling aids, never shown)

| Stratum | Rule | Pool (pairs) | Planned | Drawn |
|---|---|---|---|---|
| S1_STRICT | >= 2 shared non-hub PERSON/ORG principals, gap <= 30 d | 137 | 80 | 53 |
| S2_NEAR | exactly 1 shared non-hub PERSON/ORG principal, gap <= 30 d | 985 | 50 | 50 |
| S3_RANDOM | gap <= 7 d, no shared principal of any type (hub or not, any entity type) | 507,738 | 30 | 30 |

S1 sub-tiers by evidence strength = sum of idf (ln(N/df)) of the shared principals; tertiles of the pool (46/46/45 pairs):
strong, mid, weak. Drawn: strong 19, mid 8, weak 26. Shortfall: the S1 pool is concentrated on few Developments, and a Development
appears in at most 4 cases of the set (MAX_PER_DEV), so S1 reaches 53 of 80. Reported, not padded. Any Development of the
long-horizon sample (104, from its `key.json`, ids only) is excluded from every pool.

Pool context (30-day pairs): all pairs 1,692,664; S3-type (no shared principal) 1,658,280; uncovered by any stratum (share only
a hub or a non-PERSON/ORG principal) 33,262.

## 5. Split

Development 74 / acceptance 59 (`split.json`). Cases that share a Development stay on one side; balance is by S1 tier, S2, S3.
Drawn by split (development / acceptance): S1 strong 19/0, mid 8/0, weak 12/14, S2 22/28, S3 13/17. The strong and mid S1 pairs
form one connected group and fall entirely in the development half; acceptance S1 is weak-tier only.
**No acceptance scoring exists.** Acceptance halves are scored once, after any proposer is frozen. Candidate recall is first run on
the development half (O6).

## 6. Labels

SAME_EPISODE, FOLLOW_UP_SAME_STORYLINE, RECURRING_SEPARATE_OCCURRENCE, DIFFERENT, CANNOT_TELL, with the v2 section 2.2 meanings.
"Pending" is not a label: it is a candidate left without a confirmed edge. Required for every label except DIFFERENT (including
CANNOT_TELL): a free-text evidence passage, one excerpt per line, each a verbatim (case- and whitespace-insensitive) excerpt of a
shown headline or lead; the page refuses anything else. Optional: confidence, note. A true link is one of the first three labels.

## 6a. Blindness

The page reads `cases.json` only: no Development id, item id, stratum, tier, shared principals, gap or system output. Opaque case
ids (`LK001...`), seeded shuffled order. Every save is appended to `label-history.jsonl`; the first answer per case is the blind
primary basis. `--validate`, `--freeze` as in README.md. Port 8796, 127.0.0.1 only.

## 7. Measures (defined, not run)

Let N_s = pool size of stratum s (S1 137, S2 985, S3 507,738), n_s = labelled non-CANNOT_TELL cases, t_s = true links among them,
p_s = t_s / n_s.

- **Candidate recall** = N_1 p_1 / (N_1 p_1 + N_2 p_2 + N_3 p_3), S1 tiers pooled. Point estimate by pool-size weighting; 95% interval
  by stratified bootstrap over cases (seed `20261214`, 2,000 resamples, percentile). Because the S3 pool is the 7-day pool, recall
  is an upper bound; a sensitivity row replaces N_3 by 1,658,280 x (S3 rate), the 30-day no-shared-principal pool. Reported on
  the development half first.
- **Confirmed-link precision per edge type**, for a future linker's confirmed edges of type T: share whose owner label is exactly T,
  separately for SAME_EPISODE, FOLLOW_UP_SAME_STORYLINE, RECURRING_SEPARATE_OCCURRENCE. CANNOT_TELL excluded and counted.
- **False links on DIFFERENT** = confirmed edges on owner-DIFFERENT pairs / owner-DIFFERENT pairs the linker was shown.
- **Pending rate** = candidate pairs left without a confirmed edge / candidate pairs, reported separately; never scored as a wrong split.
- Wilson 95% intervals on every rate (`replaylib.wilson`); counts beside every rate; strata are stratified samples, so pooled raw
  rates are not population rates; population statements use the pool weights above.
- Also reported: CANNOT_TELL share per stratum, and label mix per S1 tier.
- **No pass bars.** No approved or PROPOSED threshold exists; every metric is reported without a verdict. Numeric bars are a later
  owner ruling after the development-half candidate-recall run (O6).

## 8. Overlap

Excluded: the 104 Developments of the long-horizon sample. Not touched: sealed holdouts. Counts in `manifest.json`.

## 9. Open items, resolved

All resolved as "Owner-approved default 2026-12-13".

1. Hub threshold: document frequency >= 30 (4 hubs). Reason: 15 leaves only 42 S1 pairs, 50 differs little from 30.
2. S1 shortfall (53 of 80): accept, no padding. Reason: the pool is the limit and padding would repeat Developments.
3. Per-Development cap of 4 cases: keep. Reason: bounds dependence while keeping S1 usable.
4. CANNOT_TELL requires an evidence passage: yes. Reason: follows the brief literally and records why it is uncertain.
5. S3 recall denominator uses the 7-day pool with a 30-day sensitivity row. Reason: recall stays an upper bound and says so.
6. Split groups = shared Development only (a Situation union chains S1 into one group). Reason: keeps both halves non-empty.
7. S1 strong/mid fall entirely in the development half: accept. Reason: O6 runs recall on the development half first.
8. Recall interval method: stratified bootstrap. Reason: recall is a ratio of products, Wilson does not apply.
9. Time basis: earliest member report time. Reason: closest stored proxy for event time (O2 not implemented).
