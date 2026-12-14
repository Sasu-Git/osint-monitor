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
