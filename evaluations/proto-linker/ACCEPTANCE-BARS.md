# Acceptance bars: P1 link proposer on rescope-replay-v1 links set

Owner-approved 2026-12-14. Recorded and committed BEFORE any acceptance read, run or score. Not editable after this commit.

## System under test
Loose candidate rule (>= 1 shared non-hub PERSON/ORG principal, within 30 days, frozen hub list `links/hubs.json`), then P1 (qwen3:4b, prompt at eba10bc).
Non-candidates, P1 DIFFERENT and P1 PENDING all mean "no link proposed". Cases: the acceptance half in `links/split.json` (59). Gold: `links/labels.yaml`.

## Bars (point estimates)
- Bar 1: false-link rate on gold DIFFERENT pairs <= 0.05. Any proposed link (SAME_EPISODE, FOLLOW_UP_SAME_STORYLINE, RECURRING_SEPARATE_OCCURRENCE) on a gold DIFFERENT pair counts. Non-candidates are not links.
- Bar 2: FOLLOW_UP_SAME_STORYLINE proposal precision >= 0.70 (proposed FOLLOW_UP pairs whose gold is FOLLOW_UP_SAME_STORYLINE / proposed FOLLOW_UP pairs, gold CANNOT_TELL excluded).

## Reported, not gated
SAME_EPISODE precision, RECURRING precision, missed links, pending rate, candidate recall, Wilson 95% CIs.

## Basis
Gate on all acceptance cases combined, CANNOT_TELL excluded. Owner-first and agent-draft (SPEC-FREEZE A1) cases reported separately beside the combined figures.
Flag if the owner-first subset contradicts the combined verdict. Verdict per bar: PASS, FAIL, or INCONCLUSIVE when the denominator is 0.
Overall PASS only if both bars PASS.

## Procedure order
bars (this file) -> freeze (FROZEN-PROPOSER.md) -> one P1 run on acceptance (append-only ledger, refuses a second run) -> score once.
