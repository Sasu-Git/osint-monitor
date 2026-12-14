# Proto-linker, DEVELOPMENT halves only (step 4 part A)

No pass bars exist (O6): every metric is reported without a verdict. Acceptance halves were not read or scored. Nothing frozen was changed.
Provenance: owner-first = first history answer without an `agent-draft` note; agent-draft = SPEC-FREEZE A1/A2. Agent-draft scores measure
agreement with that annotator as accepted by the owner. Gold = first answer per case in label-history.jsonl.

## Inputs and fixed artifacts
- Snapshot gold-snap.db sha256 7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c (verified, backup-API copy).
- Candidate rule: >= 2 shared non-hub PERSON/ORG principals (frozen links/hubs.json, 4 hubs); loose variant >= 1.
- P1 prompt committed in eba10bc before the first scored run: prompt.py sha256 17559e1017fc3e882bdd1007e940adfdedf6b238c724013539641e4afd129eea;
  evidence.py (P0 cue lexicons) bb30388a32adbfd57718d4ff331d76868c3241548e84be8096dd18b08fae45e2. qwen3:4b via Ollama, temperature 0, think off,
  JSON schema (label enum incl. ABSTAIN, quote). A link label needs a quote that is a verbatim excerpt of the shown text, else the pair is PENDING.
- Dev cases: links 74 (strict candidates 39 = S1, loose 61 = S1+S2, S3 13 never candidates); history 15 (agent-draft only; HX001 is acceptance).
- Run history: the first links P1 run died at 12/61 (session restart), the resume died at 33/61 (Ollama server stopped by another agent), then finished
  61/61 with the same prompt (`run_links.py --p1 --resume`, OLLAMA_URL override only). No case was re-run or edited. Logs in outputs/.
- History P1: 59 of 75 candidate calls completed within the 1200 s budget; 16 skipped (not run): cases HX024, HX026, HX029, HX030 (all 4 incomplete).

## Reading notes
- Candidate recall: S3 has 0 true links among 13 dev cases, so p3 = 0 and the 30-day sensitivity row is identical; loose recall is therefore 1.000 by
  construction (every true link in dev lies in S1 or S2). Strict recall is low because S2 (985 pairs, 7/21 true) outweighs S1 (137 pairs, 6/37 true)
  in the pool weighting. Dev rates are from few cases (CIs are wide); recall is an upper bound (7-day S3 pool).
- P1 almost never abstains: it outputs DIFFERENT for 48 of 61 pairs, so its "pending rate" is 2/61 while "no edge" is 50/61. P0 can only link or stay pending.
  DIFFERENT/CANNOT_TELL outputs create no edge and are counted as non-link outputs, not as pending.
- Missed links = gold true links for which no link label was proposed. Precision excludes gold CANNOT_TELL (counted beside each rate).

# Links DEV

## Links DEV: candidate recall (links/SPEC.md section 7)

**owner-first**: labelled non-CANNOT_TELL n = {'S1': 6, 'S2': 9, 'S3': 7}, true links t = {'S1': 1, 'S2': 4, 'S3': 0}, CANNOT_TELL excluded 3; rates p = S1 1/6, S2 4/9, S3 0/7

| rule | recall (pool-weighted) | 95% stratified bootstrap | sensitivity, N3 = 30-day pool 1,658,280 |
|---|---|---|---|
| strict (>= 2 shared non-hub PERSON/ORG) | 0.050 | [0.000, 0.173] (1998 valid resamples) | 0.050 [0.000, 0.173] (1998 valid resamples) |
| loose (>= 1) | 1.000 | [1.000, 1.000] (1998 valid resamples) | 1.000 [1.000, 1.000] (1998 valid resamples) |

**agent-draft**: labelled non-CANNOT_TELL n = {'S1': 31, 'S2': 12, 'S3': 6}, true links t = {'S1': 5, 'S2': 3, 'S3': 0}, CANNOT_TELL excluded 0; rates p = S1 5/31, S2 3/12, S3 0/6

| rule | recall (pool-weighted) | 95% stratified bootstrap | sensitivity, N3 = 30-day pool 1,658,280 |
|---|---|---|---|
| strict (>= 2 shared non-hub PERSON/ORG) | 0.082 | [0.021, 1.000] (2000 valid resamples) | 0.082 [0.021, 1.000] (2000 valid resamples) |
| loose (>= 1) | 1.000 | [1.000, 1.000] (2000 valid resamples) | 1.000 [1.000, 1.000] (2000 valid resamples) |

**combined**: labelled non-CANNOT_TELL n = {'S1': 37, 'S2': 21, 'S3': 13}, true links t = {'S1': 6, 'S2': 7, 'S3': 0}, CANNOT_TELL excluded 3; rates p = S1 6/37, S2 7/21, S3 0/13

| rule | recall (pool-weighted) | 95% stratified bootstrap | sensitivity, N3 = 30-day pool 1,658,280 |
|---|---|---|---|
| strict (>= 2 shared non-hub PERSON/ORG) | 0.063 | [0.019, 0.165] (2000 valid resamples) | 0.063 [0.019, 0.165] (2000 valid resamples) |
| loose (>= 1) | 1.000 | [1.000, 1.000] (2000 valid resamples) | 1.000 [1.000, 1.000] (2000 valid resamples) |

Pools: {"S1": 137, "S2": 985, "S3": 507738}. Dev rates per stratum feed the whole-snapshot pool weights, as SPEC section 7 defines.

## P0, strict candidate gate, owner-first

| metric | value |
|---|---|
| cases | 8 (gold mix {'DIFFERENT': 5, 'SAME_EPISODE': 1, 'CANNOT_TELL': 2}) |
| precision SAME_EPISODE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 0/1 = 0.00 [0.00, 0.79] ; proposed 1, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 0/1 = 0.00 [0.00, 0.79] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 1/5 = 0.20 [0.04, 0.62] |
| pending rate (PENDING output) | 7/8 = 0.88 [0.53, 0.98] ; other non-link outputs {} ; not run 0 |
| missed links (gold true link, no link proposed) | 1/1 = 1.00 [0.21, 1.00] |

## P0, strict candidate gate, agent-draft

| metric | value |
|---|---|
| cases | 31 (gold mix {'DIFFERENT': 26, 'FOLLOW_UP_SAME_STORYLINE': 5}) |
| precision SAME_EPISODE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 1/5 = 0.20 [0.04, 0.62] ; proposed 5, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 1/5 = 0.20 [0.04, 0.62] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 4/26 = 0.15 [0.06, 0.34] |
| pending rate (PENDING output) | 26/31 = 0.84 [0.67, 0.93] ; other non-link outputs {} ; not run 0 |
| missed links (gold true link, no link proposed) | 4/5 = 0.80 [0.38, 0.96] |

## P0, strict candidate gate, combined

| metric | value |
|---|---|
| cases | 39 (gold mix {'DIFFERENT': 31, 'SAME_EPISODE': 1, 'CANNOT_TELL': 2, 'FOLLOW_UP_SAME_STORYLINE': 5}) |
| precision SAME_EPISODE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 1/6 = 0.17 [0.03, 0.56] ; proposed 6, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 1/6 = 0.17 [0.03, 0.56] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 5/31 = 0.16 [0.07, 0.33] |
| pending rate (PENDING output) | 33/39 = 0.85 [0.70, 0.93] ; other non-link outputs {} ; not run 0 |
| missed links (gold true link, no link proposed) | 5/6 = 0.83 [0.44, 0.97] |

## P1, strict candidate gate, owner-first

| metric | value |
|---|---|
| cases | 8 (gold mix {'DIFFERENT': 5, 'SAME_EPISODE': 1, 'CANNOT_TELL': 2}) |
| precision SAME_EPISODE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | n/a (0/0) ; proposed 1, gold CANNOT_TELL excluded 1 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | n/a (0/0) ; excluded CANNOT_TELL 1 |
| false links on gold DIFFERENT | 0/5 = 0.00 [0.00, 0.43] |
| pending rate (PENDING output) | 1/8 = 0.12 [0.02, 0.47] ; other non-link outputs {'DIFFERENT': 6} ; not run 0 |
| missed links (gold true link, no link proposed) | 1/1 = 1.00 [0.21, 1.00] |

## P1, strict candidate gate, agent-draft

| metric | value |
|---|---|
| cases | 31 (gold mix {'DIFFERENT': 26, 'FOLLOW_UP_SAME_STORYLINE': 5}) |
| precision SAME_EPISODE | 0/1 = 0.00 [0.00, 0.79] ; proposed 1, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 2/3 = 0.67 [0.21, 0.94] ; proposed 3, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 3/4 = 0.75 [0.30, 0.95] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 1/26 = 0.04 [0.01, 0.19] |
| pending rate (PENDING output) | 0/31 = 0.00 [0.00, 0.11] ; other non-link outputs {'DIFFERENT': 27} ; not run 0 |
| missed links (gold true link, no link proposed) | 2/5 = 0.40 [0.12, 0.77] |

## P1, strict candidate gate, combined

| metric | value |
|---|---|
| cases | 39 (gold mix {'DIFFERENT': 31, 'SAME_EPISODE': 1, 'CANNOT_TELL': 2, 'FOLLOW_UP_SAME_STORYLINE': 5}) |
| precision SAME_EPISODE | 0/1 = 0.00 [0.00, 0.79] ; proposed 1, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 2/3 = 0.67 [0.21, 0.94] ; proposed 4, gold CANNOT_TELL excluded 1 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 3/4 = 0.75 [0.30, 0.95] ; excluded CANNOT_TELL 1 |
| false links on gold DIFFERENT | 1/31 = 0.03 [0.01, 0.16] |
| pending rate (PENDING output) | 1/39 = 0.03 [0.00, 0.13] ; other non-link outputs {'DIFFERENT': 33} ; not run 0 |
| missed links (gold true link, no link proposed) | 3/6 = 0.50 [0.19, 0.81] |

## P0, loose candidate gate, owner-first

| metric | value |
|---|---|
| cases | 18 (gold mix {'DIFFERENT': 10, 'SAME_EPISODE': 2, 'RECURRING_SEPARATE_OCCURRENCE': 1, 'CANNOT_TELL': 3, 'FOLLOW_UP_SAME_STORYLINE': 2}) |
| precision SAME_EPISODE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 0/3 = 0.00 [0.00, 0.56] ; proposed 3, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 0/3 = 0.00 [0.00, 0.56] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 3/10 = 0.30 [0.11, 0.60] |
| pending rate (PENDING output) | 15/18 = 0.83 [0.61, 0.94] ; other non-link outputs {} ; not run 0 |
| missed links (gold true link, no link proposed) | 5/5 = 1.00 [0.57, 1.00] |

## P0, loose candidate gate, agent-draft

| metric | value |
|---|---|
| cases | 43 (gold mix {'FOLLOW_UP_SAME_STORYLINE': 8, 'DIFFERENT': 35}) |
| precision SAME_EPISODE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 2/6 = 0.33 [0.10, 0.70] ; proposed 6, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 2/6 = 0.33 [0.10, 0.70] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 4/35 = 0.11 [0.05, 0.26] |
| pending rate (PENDING output) | 37/43 = 0.86 [0.73, 0.93] ; other non-link outputs {} ; not run 0 |
| missed links (gold true link, no link proposed) | 6/8 = 0.75 [0.41, 0.93] |

## P0, loose candidate gate, combined

| metric | value |
|---|---|
| cases | 61 (gold mix {'DIFFERENT': 45, 'SAME_EPISODE': 2, 'RECURRING_SEPARATE_OCCURRENCE': 1, 'FOLLOW_UP_SAME_STORYLINE': 10, 'CANNOT_TELL': 3}) |
| precision SAME_EPISODE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 2/9 = 0.22 [0.06, 0.55] ; proposed 9, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 2/9 = 0.22 [0.06, 0.55] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 7/45 = 0.16 [0.08, 0.29] |
| pending rate (PENDING output) | 52/61 = 0.85 [0.74, 0.92] ; other non-link outputs {} ; not run 0 |
| missed links (gold true link, no link proposed) | 11/13 = 0.85 [0.58, 0.96] |

## P1, loose candidate gate, owner-first

| metric | value |
|---|---|
| cases | 18 (gold mix {'DIFFERENT': 10, 'SAME_EPISODE': 2, 'RECURRING_SEPARATE_OCCURRENCE': 1, 'CANNOT_TELL': 3, 'FOLLOW_UP_SAME_STORYLINE': 2}) |
| precision SAME_EPISODE | 1/1 = 1.00 [0.21, 1.00] ; proposed 1, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 2/2 = 1.00 [0.34, 1.00] ; proposed 3, gold CANNOT_TELL excluded 1 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 3/3 = 1.00 [0.44, 1.00] ; excluded CANNOT_TELL 1 |
| false links on gold DIFFERENT | 0/10 = 0.00 [0.00, 0.28] |
| pending rate (PENDING output) | 2/18 = 0.11 [0.03, 0.33] ; other non-link outputs {'DIFFERENT': 12} ; not run 0 |
| missed links (gold true link, no link proposed) | 2/5 = 0.40 [0.12, 0.77] |

## P1, loose candidate gate, agent-draft

| metric | value |
|---|---|
| cases | 43 (gold mix {'FOLLOW_UP_SAME_STORYLINE': 8, 'DIFFERENT': 35}) |
| precision SAME_EPISODE | 0/1 = 0.00 [0.00, 0.79] ; proposed 1, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 5/6 = 0.83 [0.44, 0.97] ; proposed 6, gold CANNOT_TELL excluded 0 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 6/7 = 0.86 [0.49, 0.97] ; excluded CANNOT_TELL 0 |
| false links on gold DIFFERENT | 1/35 = 0.03 [0.01, 0.15] |
| pending rate (PENDING output) | 0/43 = 0.00 [0.00, 0.08] ; other non-link outputs {'DIFFERENT': 36} ; not run 0 |
| missed links (gold true link, no link proposed) | 2/8 = 0.25 [0.07, 0.59] |

## P1, loose candidate gate, combined

| metric | value |
|---|---|
| cases | 61 (gold mix {'DIFFERENT': 45, 'SAME_EPISODE': 2, 'RECURRING_SEPARATE_OCCURRENCE': 1, 'FOLLOW_UP_SAME_STORYLINE': 10, 'CANNOT_TELL': 3}) |
| precision SAME_EPISODE | 1/2 = 0.50 [0.09, 0.91] ; proposed 2, gold CANNOT_TELL excluded 0 |
| precision FOLLOW_UP_SAME_STORYLINE | 7/8 = 0.88 [0.53, 0.98] ; proposed 9, gold CANNOT_TELL excluded 1 |
| precision RECURRING_SEPARATE_OCCURRENCE | n/a (0/0) ; proposed 0, gold CANNOT_TELL excluded 0 |
| precision, any true link (supplementary) | 9/10 = 0.90 [0.60, 0.98] ; excluded CANNOT_TELL 1 |
| false links on gold DIFFERENT | 1/45 = 0.02 [0.00, 0.12] |
| pending rate (PENDING output) | 2/61 = 0.03 [0.01, 0.11] ; other non-link outputs {'DIFFERENT': 48} ; not run 0 |
| missed links (gold true link, no link proposed) | 4/13 = 0.31 [0.13, 0.58] |


# History DEV (O5)

Retrieval ranks only the 5 shown candidates per case. Principal and embedding candidates were selected by those same methods when the set was built,
so these precisions are in-sample for those retrievers, and the random candidate is the base rate. links-first = items with a P0 (or P1) link proposal
first, then embedding order (flagged supplement). P1 rows use the 11 cases whose 5 calls all ran.

### owner-first (history DEV, n cases = 0)

No development case of this provenance (HX001, the only owner-first case, is in the acceptance split).

### agent-draft (history DEV, n cases = 15)

| method | relevance | P@1 | P@2 | P@3 |
|---|---|---|---|---|
| principal-overlap | strict (explains) | 0.00 (0/15; Wilson [0.00, 0.20]) | 0.00 (0/30; Wilson [0.00, 0.11]) | 0.04 (2/45; Wilson [0.01, 0.15]) |
| embedding | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| links-first (P0) | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| base rate, any candidate | strict (explains) | 5/75 = 0.07 | | |
| principal-overlap | lenient (explains or partial) | 0.40 (6/15; Wilson [0.20, 0.64]) | 0.33 (10/30; Wilson [0.19, 0.51]) | 0.42 (19/45; Wilson [0.29, 0.57]) |
| embedding | lenient (explains or partial) | 0.73 (11/15; Wilson [0.48, 0.89]) | 0.63 (19/30; Wilson [0.46, 0.78]) | 0.58 (26/45; Wilson [0.43, 0.71]) |
| links-first (P0) | lenient (explains or partial) | 0.67 (10/15; Wilson [0.42, 0.85]) | 0.67 (20/30; Wilson [0.49, 0.81]) | 0.56 (25/45; Wilson [0.41, 0.69]) |
| base rate, any candidate | lenient (explains or partial) | 29/75 = 0.39 | | |

Per-source yield (candidates shown): embedding: n 30, explains 5, explains+partial 19; principal: n 30, explains 0, explains+partial 10; random: n 15, explains 0, explains+partial 0

### combined (history DEV, n cases = 15)

| method | relevance | P@1 | P@2 | P@3 |
|---|---|---|---|---|
| principal-overlap | strict (explains) | 0.00 (0/15; Wilson [0.00, 0.20]) | 0.00 (0/30; Wilson [0.00, 0.11]) | 0.04 (2/45; Wilson [0.01, 0.15]) |
| embedding | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| links-first (P0) | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| base rate, any candidate | strict (explains) | 5/75 = 0.07 | | |
| principal-overlap | lenient (explains or partial) | 0.40 (6/15; Wilson [0.20, 0.64]) | 0.33 (10/30; Wilson [0.19, 0.51]) | 0.42 (19/45; Wilson [0.29, 0.57]) |
| embedding | lenient (explains or partial) | 0.73 (11/15; Wilson [0.48, 0.89]) | 0.63 (19/30; Wilson [0.46, 0.78]) | 0.58 (26/45; Wilson [0.43, 0.71]) |
| links-first (P0) | lenient (explains or partial) | 0.67 (10/15; Wilson [0.42, 0.85]) | 0.67 (20/30; Wilson [0.49, 0.81]) | 0.56 (25/45; Wilson [0.41, 0.69]) |
| base rate, any candidate | lenient (explains or partial) | 29/75 = 0.39 | | |

Per-source yield (candidates shown): embedding: n 30, explains 5, explains+partial 19; principal: n 30, explains 0, explains+partial 10; random: n 15, explains 0, explains+partial 0

### agent-draft, cases with complete P1 only (history DEV, n cases = 11)

| method | relevance | P@1 | P@2 | P@3 |
|---|---|---|---|---|
| principal-overlap | strict (explains) | 0.00 (0/11; Wilson [0.00, 0.26]) | 0.00 (0/22; Wilson [0.00, 0.15]) | 0.06 (2/33; Wilson [0.02, 0.20]) |
| embedding | strict (explains) | 0.18 (2/11; Wilson [0.05, 0.48]) | 0.18 (4/22; Wilson [0.07, 0.39]) | 0.12 (4/33; Wilson [0.05, 0.27]) |
| links-first (P0) | strict (explains) | 0.18 (2/11; Wilson [0.05, 0.48]) | 0.18 (4/22; Wilson [0.07, 0.39]) | 0.12 (4/33; Wilson [0.05, 0.27]) |
| links-first (P1) | strict (explains) | 0.18 (2/11; Wilson [0.05, 0.48]) | 0.18 (4/22; Wilson [0.07, 0.39]) | 0.12 (4/33; Wilson [0.05, 0.27]) |
| base rate, any candidate | strict (explains) | 4/55 = 0.07 | | |
| principal-overlap | lenient (explains or partial) | 0.45 (5/11; Wilson [0.21, 0.72]) | 0.41 (9/22; Wilson [0.23, 0.61]) | 0.48 (16/33; Wilson [0.33, 0.65]) |
| embedding | lenient (explains or partial) | 0.73 (8/11; Wilson [0.43, 0.90]) | 0.73 (16/22; Wilson [0.52, 0.87]) | 0.67 (22/33; Wilson [0.50, 0.80]) |
| links-first (P0) | lenient (explains or partial) | 0.64 (7/11; Wilson [0.35, 0.85]) | 0.73 (16/22; Wilson [0.52, 0.87]) | 0.64 (21/33; Wilson [0.47, 0.78]) |
| links-first (P1) | lenient (explains or partial) | 0.73 (8/11; Wilson [0.43, 0.90]) | 0.68 (15/22; Wilson [0.47, 0.84]) | 0.67 (22/33; Wilson [0.50, 0.80]) |
| base rate, any candidate | lenient (explains or partial) | 25/55 = 0.45 | | |

Per-source yield (candidates shown): embedding: n 22, explains 4, explains+partial 16; principal: n 22, explains 0, explains+partial 9; random: n 11, explains 0, explains+partial 0

P0 proposed a link for 5 of 75 candidate items; P1 calls completed 59, link labels 11.

# Latency and RAM
- Links P1 (61 calls): wall per call median 29 s, mean 40 s, max 121 s (first 33 calls overlapped with other jobs on the laptop; the last 28 calls took 607 s, about 22 s each).
- History P1 (59 calls): median 17.6 s, max 51 s per call; 1207 s total including the budget cut.
- Peak working set of llama-server.exe (tasklist, 2 s sampling): 3,823 MB during the links resume run, 4,111 MB during the history run. The first 33 links calls
  ran before the crashes without a sampler record (meta files lost with the processes), so the links peak covers the resumed 28 calls only.
- Ollama note: server on 11434 was a 0.24.0 instance without qwen3:4b after the restart; runs used the 0.40.22 server on 11435.

# Top failure modes
1. P0 cues are weak: 7 of 9 P0 link proposals were wrong (appello = "call" in Italian x2, "after the" x2, "tras las" x2, "in response to" x1 on gold DIFFERENT); P0 misses 11 of 13 true links.
2. P1 is mostly DIFFERENT (48/61): 4 of 13 true links missed (LK024 RECURRING, LK103, LK104 FOLLOW_UP called DIFFERENT; LK028 PENDING after a non-verbatim quote). 2 quotes failed the verbatim check.
3. P1 link errors: LK120 SAME_EPISODE vs gold FOLLOW_UP, LK128 FOLLOW_UP vs gold DIFFERENT, LK068 FOLLOW_UP vs gold CANNOT_TELL (excluded from precision).
4. Candidate rule: strict recall low and driven by S2 weight; S1 dev has only 6 true links in 37.
5. History: principal-overlap retrieval never returned an `explains` item at rank 1; embedding was best; P1 and P0 links added nothing over embedding on the available cases.
