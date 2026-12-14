# Acceptance results: P1 link proposer, one-time run (2026-12-14)

Bars: ACCEPTANCE-BARS.md (1b3c5f6). Frozen proposer: FROZEN-PROPOSER.md (e3c01ed). Ledger: acceptance-ledger.jsonl. Gold = labels.yaml.
**Overall (combined basis): FAIL** (Bar 1 PASS, Bar 2 FAIL).
Owner-first contradicts combined: YES (owner-first ('FAIL', 'FAIL')).


## combined (n = 59, gold mix {'DIFFERENT': 53, 'FOLLOW_UP_SAME_STORYLINE': 3, 'SAME_EPISODE': 3})

- Bar 1 false links on gold DIFFERENT (<= 0.05): 1/53 = 0.019 [0.003, 0.099] -> **PASS**
- Bar 2 FOLLOW_UP precision (>= 0.70; CANNOT_TELL excluded 0): 1/2 = 0.500 [0.095, 0.905] -> **FAIL**
- Reported, precision SAME_EPISODE: 3/3 = 1.000 [0.439, 1.000]
- Reported, precision RECURRING_SEPARATE_OCCURRENCE: n/a (0/0)
- Reported, missed links (gold true link, none proposed): 2/6 = 0.333 [0.097, 0.700]
- Reported, pending rate among candidates: 0/42 = 0.000 [0.000, 0.084]
- Reported, candidate recall of true links (gold true link that is a candidate): 6/6 = 1.000 [0.610, 1.000]
- Candidates 42/59; P1 output mix on candidates {'DIFFERENT': 37, 'SAME_EPISODE': 3, 'FOLLOW_UP_SAME_STORYLINE': 2}

## owner-first (n = 21, gold mix {'DIFFERENT': 18, 'FOLLOW_UP_SAME_STORYLINE': 1, 'SAME_EPISODE': 2})

- Bar 1 false links on gold DIFFERENT (<= 0.05): 1/18 = 0.056 [0.010, 0.258] -> **FAIL**
- Bar 2 FOLLOW_UP precision (>= 0.70; CANNOT_TELL excluded 0): 0/1 = 0.000 [0.000, 0.793] -> **FAIL**
- Reported, precision SAME_EPISODE: 2/2 = 1.000 [0.342, 1.000]
- Reported, precision RECURRING_SEPARATE_OCCURRENCE: n/a (0/0)
- Reported, missed links (gold true link, none proposed): 1/3 = 0.333 [0.061, 0.792]
- Reported, pending rate among candidates: 0/15 = 0.000 [0.000, 0.204]
- Reported, candidate recall of true links (gold true link that is a candidate): 3/3 = 1.000 [0.439, 1.000]
- Candidates 15/21; P1 output mix on candidates {'DIFFERENT': 12, 'SAME_EPISODE': 2, 'FOLLOW_UP_SAME_STORYLINE': 1}

## agent-draft (n = 38, gold mix {'DIFFERENT': 35, 'SAME_EPISODE': 1, 'FOLLOW_UP_SAME_STORYLINE': 2})

- Bar 1 false links on gold DIFFERENT (<= 0.05): 0/35 = 0.000 [0.000, 0.099] -> **PASS**
- Bar 2 FOLLOW_UP precision (>= 0.70; CANNOT_TELL excluded 0): 1/1 = 1.000 [0.207, 1.000] -> **PASS**
- Reported, precision SAME_EPISODE: 1/1 = 1.000 [0.207, 1.000]
- Reported, precision RECURRING_SEPARATE_OCCURRENCE: n/a (0/0)
- Reported, missed links (gold true link, none proposed): 1/3 = 0.333 [0.061, 0.792]
- Reported, pending rate among candidates: 0/27 = 0.000 [0.000, 0.125]
- Reported, candidate recall of true links (gold true link that is a candidate): 3/3 = 1.000 [0.439, 1.000]
- Candidates 27/38; P1 output mix on candidates {'DIFFERENT': 25, 'SAME_EPISODE': 1, 'FOLLOW_UP_SAME_STORYLINE': 1}

## Full confusion table (gold rows x proposal columns, all acceptance cases)

| gold | SAME_EPISODE | FOLLOW_UP_SAME_STORYLINE | RECURRING_SEPARATE_OCCURRENCE | DIFFERENT | CANNOT_TELL | PENDING | NOT_CANDIDATE |
|---|---|---|---|---|---|---|---|
| SAME_EPISODE | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| FOLLOW_UP_SAME_STORYLINE | 0 | 1 | 0 | 2 | 0 | 0 | 0 |
| RECURRING_SEPARATE_OCCURRENCE | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| DIFFERENT | 0 | 1 | 0 | 35 | 0 | 0 | 17 |
| CANNOT_TELL | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Notable errors (proposed links not matching gold; missed true links among candidates)

- LK032 [owner] proposed FOLLOW_UP_SAME_STORYLINE, gold DIFFERENT; quote: 'Sylvia’s firing is one of the highest-profile consequences to date from Hegseth’s sweeping hunt for officials suspected of leaking information to the news media'
- LK004 [owner] MISSED gold FOLLOW_UP_SAME_STORYLINE; P1 DIFFERENT, candidate True
- LK077 [agent] MISSED gold FOLLOW_UP_SAME_STORYLINE; P1 DIFFERENT, candidate True

## Notes
- Run: one pass, 59 acceptance cases, 42 candidates (17 non-candidates, all gold DIFFERENT), 0 errors, 0 resumes, ledger start/end entries intact. Ollama on 127.0.0.1:11435 was started and stopped by this track.
- Denominators are tiny: Bar 2 rests on 2 proposed FOLLOW_UP pairs (1 right); owner-first has 1. Bar 1 owner-first miss is 1/18 = 0.056, just over 0.05. Verdicts are point estimates per ACCEPTANCE-BARS.md; Wilson CIs are wide.
- Acceptance S1 is weak-tier only and gold has 0 RECURRING and 0 CANNOT_TELL cases.
- score_acceptance.py was written after the freeze (scoring only; not part of the frozen proposer).
