# One-time P1 score on replay-v2 (2026-12-18)

This is the single run of `score_v2.py` against the frozen labels (`f704f70`, amendment A1). Frozen P1: `e3c01ed`.
Bar 2 is the only gate (SPEC section 8).

## Gate

**Bar 2: FOLLOW_UP precision ≥ 0.70. FAIL.**

| Basis | Correct / proposed | Precision | Wilson 95% CI |
|---|---|---|---|
| Final labels (A1) | 18/27 | 0.667 | 0.478–0.814 |
| First answer | 18/27 | 0.667 | 0.478–0.814 |

Gold label of the 27 proposed FOLLOW_UPs:

| Gold label | Cases |
|---|---|
| FOLLOW_UP | 18 |
| SAME_EPISODE | 4 (LV006, LV050, LV069, LV100) |
| DIFFERENT | 4 (LV019, LV092, LV115, LV123) |
| RECURRING | 1 (LV124) |

## Reported, not gated

- **Any-link precision:** 50 of 54 proposed links (all types) are true links, 0.93. The 4 errors are all FOLLOW_UPs
  that are really DIFFERENT. This measure was **not pre-registered**.
- **SAME_EPISODE precision:** 15/26. The 11 errors split as FOLLOW_UP 11, DIFFERENT 0.
- **RECURRING precision:** 0/1.
- **Bar 1 (false links on DIFFERENT pairs):**
  - Sample: 4/70 = 0.057 (CI 0.022–0.138).
  - Pool-weighted: about 0.026. S1 is the whole proposal pool, so S2 is weighted to 165.
- **Missed links in S2:** 4/57 (LV013, LV034, LV063, LV081): RECURRING 2 and FOLLOW_UP 2.
- **S3 controls:** 15/15 DIFFERENT.
- **A1 effect:** none on Bar 2. On Bar 1, n is 70 against 68 with first answers; missed links are 4 against 5.
