# Pre-model baseline scored on the frozen upstream gold (2026-12-13)

Read-only. Baseline only: no model fitted, calibrated or acceptance-scored; no band boundary or threshold chosen.
Script `baseline_score.py`; numbers `baseline-results.json` (sha256 `1734e300cbb56a61326edead6f26e5378457c40ad02124acfac73234b7e5af2c`);
per-case outputs `baseline-case-outputs.json` (`28a04f3a9d59de8b2a37c95a6ec1e682992862f4b64936af8136acee6faf8bdd`).

## Inputs (all verified before use)

| Input | sha256 |
|---|---|
| gold HEAD | `7208e12` (eval/upstream-gold-20261123) |
| topic labels.yaml / label-history.jsonl | `dfe44baa...845b` / `3a782225...c080` (= labels-freeze.json) |
| location labels.yaml / label-history.jsonl | `09789515...c4c` / `ac138133...b3c3` (= labels-freeze.json) |
| gold-snap.db (data/eval/upstream-gold-20261123/) | `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c` (= manifest); read-only, backup-API copy in a temp dir |
| audit.py (b794902) | `359fab29...919b` (= frozen FREEZE.md pin) |
| map code | `d06af11`, git-archive extraction, used as PYTHONPATH for audit.py |
| audit-all.json produced | `1eb69a8e48d68b811b120abad02d4fa1e32517cf0c46a1d2cefc8ac4edbe0e24` |

Gold-completion checker: PASS both tracks (topic 52 dev / 78 acc; location 53 dev / 80 acc; labels frozen).
Primary = first answer per case (label-history), secondary = final labels.yaml.

## Baseline definitions

- Topic: stored `events.event_type` in the gold snapshot; NULL / empty / `unknown` = abstain; `other` is typed (owner convention).
- Location: deployed map (`d06af11`): `point_country` when the map shows the point, else `NONE` (iteration-3 B0 convention). `NONE` is
  an ordinary emitted class (metrics.py), so location coverage is 1.0 by construction. The map cannot emit MULTI, SEA_OR_REGION or DISPUTED.
- The baseline has no confidence score. No band boundary exists (owner decision), so all emitted labels carry band `low` and only the
  `all_typed` view (every emitted prediction, diagnostic) is reported. `high_only` / `high_medium` views: NOT computed.
- Verdict: none. The topic bar (precision >= 0.90) applies to `high_medium`, which needs bands. Location: no approved or PROPOSED threshold.
- Not scored (baseline has no such output): intent accuracy, role F1, location role accuracy.
- Samples are stratified (unknown oversampled; es/it exhausted; strikes oversampled), so rates are not population rates.
  95% bootstrap CIs (metrics.py, seed 20261127) in the json.

## Topic (all_typed; baseline = stored event_type)

| Split | Basis | n | Emitted | Correct | Coverage | Precision (95% CI) | Recall (base n) |
|---|---|---|---|---|---|---|---|
| development | primary | 52 | 22 | 4 | 0.423 | 0.182 (0.043-0.368) | 0.083 (48) |
| development | secondary | 52 | 22 | 4 | 0.423 | 0.182 (0.042-0.350) | 0.083 (48) |
| acceptance | primary | 78 | 33 | 6 | 0.423 | 0.182 (0.065-0.317) | 0.083 (72) |
| acceptance | secondary | 78 | 33 | 6 | 0.423 | 0.182 (0.061-0.333) | 0.083 (72) |
| all | primary | 130 | 55 | 10 | 0.423 | 0.182 (0.085-0.286) | 0.083 (120) |
| all | secondary | 130 | 55 | 10 | 0.423 | 0.182 (0.085-0.286) | 0.083 (120) |

By language (all, either basis): en 70 cases / 35 emitted / precision 0.114; es 33 / 13 / 0.308; it 27 / 7 / 0.286.
Gold `unknown` (10 cases): baseline abstained on 4, emitted a type on 6. Stored types outside the gold taxonomy: none.
Primary and secondary labels differ on 1 of 130 cases. Verdict: none (no band).

Top error patterns (all, primary; 120 errors = 75 abstentions on typed/out-of-scope gold + 45 wrong emitted types):
- gold `out_of_scope` -> abstain 22 (28 gold out_of_scope cases; baseline has no out_of_scope class; a further 4 typed as policy_change/security_incident/significant_statement).
- gold `security_incident` -> abstain 10; -> `military_action` 3; -> `significant_statement` 2.
- gold `other` -> abstain 9; -> `election` 2; -> `significant_statement` 1.
- gold `policy_change` -> abstain 7; -> `election` 2.
- gold `significant_statement` -> abstain 6; gold `commentary` -> abstain 6, -> `significant_statement` 2; gold `warning` -> `significant_statement` 2.
- gold `negotiation` -> abstain 3; gold `diplomatic_visit` -> abstain 2.
- gold `unknown` -> emitted type 6 (election 1 and others): stored type where the owner sees no determinable type.
- Over-used stored types: `significant_statement` (11 emitted), `military_action` and `security_incident` (9 each), `election` (6; mostly wrong).
- Abstention (stored untyped) is 57.7% of cases (75/130) and misses most of the typed and out_of_scope gold.
- Wrong-emitted 45 of 55: stored type is mostly neighbour-class confusion (security_incident vs military_action, commentary/warning vs significant_statement).

## Location (all_typed; baseline = deployed map d06af11)

| Split | Basis | n | Correct (exact) | Coverage | Precision = recall (95% CI) | NONE precision / recall |
|---|---|---|---|---|---|---|
| development | primary | 53 | 27 | 1.0 | 0.509 (0.377-0.642) | 0.143 / 0.200 |
| development | secondary | 53 | 27 | 1.0 | 0.509 (0.377-0.642) | 0.143 / 0.200 |
| acceptance | primary | 80 | 37 | 1.0 | 0.463 (0.362-0.575) | 0.133 / 0.167 |
| acceptance | secondary | 80 | 37 | 1.0 | 0.463 (0.350-0.562) | 0.133 / 0.182 |
| all | primary | 133 | 64 | 1.0 | 0.481 (0.398-0.564) | 0.138 / 0.182 |
| all | secondary | 133 | 64 | 1.0 | 0.481 (0.391-0.571) | 0.138 / 0.190 |

Containment-aware equals exact (no containment table chosen). MULTI recall 0.0 (0/5; map cannot emit it). By language (all): en 80 / 0.487;
es 31 / 0.581; it 22 / 0.318. Primary and secondary labels differ on 1 of 133. Verdict: none (no approved or PROPOSED threshold).

Top error patterns (all, primary; 69 errors of 133):
- Map silent (NONE) where gold has a country: 22 (USA 6, CHN 3, GTM 1, others); reasons: no stored coordinates, or no mentioned place confirms the stored point.
- Map shows a country where gold is NONE: 18 (USA 4, IRN 2, MNE, YEM, IRQ 1 each, others). NONE gold 22; map NONE-correct only 4 of 29 NONE outputs.
- Map shows a country where gold is MULTI / SEA_OR_REGION / DISPUTED: 8 of 11 such gold cases (map cannot emit these classes); the other 3 are silent.
- Wrong country where gold is a different country: 18 (e.g. PRK -> USA, PHL -> USA: US point for events about other countries; USA over-assigned).
- Language: it weakest (0.318), es best (0.581).

## Owner decisions needed before any model is calibrated or scored

1. Confidence band boundaries (high_min / medium_min) or an approved selection rule over the development split (topic and location). Without it
   no high_only / high_medium metric and no topic verdict exist; the baseline has no score to compare against.
2. Topic precision bar: SPEC s8 marks "OPEN: owner to confirm the bar before scoring"; FREEZE.md records >= 0.90 for high_medium. Confirm it
   is final, and whether it applies per basis or to both (harness: per basis, INCONCLUSIVE if bases differ).
3. A location acceptance threshold or metric to beat (currently none approved or PROPOSED); the SPEC says the model must beat the map on both bases
   but not by how much, nor whether `NONE` / MULTI classes carry separate gates.
4. Location baseline abstention convention: map silent counted as emitted `NONE` (iter3 B0, used here) vs abstain. Changes coverage and
   precision definitions; confirm before model comparison.
5. Containment table for the containment-aware location metric (L6 table or none); currently none supplied.
6. Model identity per track (model id, factory) and confirmation that acceptance is scored once per (track, model id); the T4 classifier and
   place-role model are not yet implemented or specified at class level.
7. Scoring of stored `other` and `unknown` gold (counted as typed vs untyped) and treatment of 5 DISPUTED/SEA gold cases in location headline precision.
8. Whether intent / role / speaker metrics (SPEC s8) and the role-subset (50 cases) accuracy are gated, and with what thresholds.
