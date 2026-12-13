# Topic classifier T4 option (a): development-split calibration and report (2026-12-13)

Development split only (52 cases: en 28, es 13, it 11). `run score` NOT run; no acceptance case or label requested (all
access through `SplitGuard("calibration")`; acceptance ids raise). Model `topic-t4a-zeroshot-title-v1`, code commit `39218d0`.

## Result in one line

**Development high+medium precision does NOT reach 0.90, on either basis.** Rule R1 found no feasible boundary, so the bands
are set above every score and high+medium coverage is 0.000 (nothing consumable). All-typed precision is 0.122 (5/41), coverage 0.788.
The pre-model baseline was 0.182 / 0.423. Zero-shot MiniLM over taxonomy descriptions is not a usable topic classifier on this gold.

## Method (as approved, T4 a)
- Type: `paraphrase-multilingual-MiniLM-L12-v2` @ e8f8c211 (offline). One prototype per taxonomy type plus `out_of_scope`, embedded from
  a one-line name + description (`topic_t4a/taxonomy.py`, authored from `config/development_types.yaml` and SPEC section 6; no gold text,
  no keyword list). `other` and `unknown` have no prototype (never emitted). Item = argmax cosine of the stored title embedding
  (features file, `title`); item weight = margin top1 - top2.
- Intent: spaCy parse of the title (features file) plus closed lexicons (`topic_t4a/lexicons.py`), main clause only; precedence
  denied > reported_allegation > threatened > called_for > hypothetical > announced_planned > occurred. T2: threatened -> `threat`,
  called_for -> `significant_statement` applied to the item type.
- Roles: dependency heads (nsubj/obj/passive agent/`on|against` object; speaker = subject of a reporting verb). Diagnostic only.
- T5 aggregation: weighted vote over `report` items of en/es/it only; winner needs weight share > 0.5 else `CONFLICTING_ITEMS`;
  no report item -> `LOW_EVIDENCE`; Development language not en/es/it -> `LANGUAGE_UNSUPPORTED`. Score = share x mean winner margin.
- Language: features step (`item_language`: source's configured language, then detector).
- Design iterations on development data: 2 (embedding field `title` vs `title_lead`, chosen before bands: `title`, all-typed
  precision 0.122 vs 0.111). No prototype or lexicon was edited after seeing errors.

## Calibration (owner rule 2026-12-13), rule R1, committed before the run (`topic_t4a/rule.py`)
Over development records only: medium_min = smallest score c such that emitted records with score >= c have precision >= 0.90 on BOTH
bases (highest coverage); high_min = smallest c >= medium_min whose set is 100% correct on both bases, else medium_min; if no c is feasible,
both boundaries lie above all scores. Result: no feasible c (best top-k precision: top 5 = 0.20; top 41 = 0.122).
Boundaries: high_min = medium_min = 1.4131937619205575 (= 2 x max score + 1; above every score). Bands: high n=0, medium n=0, low n=41.
Primary and secondary labels agree on all 52 development cases, so the two bases give identical numbers.

## Dev metrics (primary = secondary)

| View | n | Emitted | Correct | Coverage | Precision (95% bootstrap CI) | Recall (base 48) |
|---|---|---|---|---|---|---|
| high+medium | 52 | 0 | 0 | 0.000 | n/a (nothing emitted) | 0.000 |
| all-typed (diagnostic) | 52 | 41 | 5 | 0.788 | 0.122 (0.026-0.231) | 0.104 |

By language (identical on both bases):

| Lang | n | high+medium coverage / precision | all-typed emitted | all-typed coverage | all-typed precision | unknown (abstain) rate |
|---|---|---|---|---|---|---|
| en | 28 | 0.000 / n/a | 26 | 0.929 | 0.115 (3/26) | 0.071 (CONFLICTING_ITEMS 2) |
| es | 13 | 0.000 / n/a | 7 | 0.538 | 0.000 (0/7) | 0.462 (CONFLICTING_ITEMS 6) |
| it | 11 | 0.000 / n/a | 8 | 0.727 | 0.250 (2/8) | 0.273 (CONFLICTING_ITEMS 3) |

Abstention reasons (all): typed 41, CONFLICTING_ITEMS 11, LANGUAGE_UNSUPPORTED 0, LOW_EVIDENCE 0. Gold `unknown` (4): model emitted a type on all 4.
Gold `out_of_scope` 8: 1 emitted, 0 correct. Gold `other` 7 and `policy_change` 6: 0 correct (the model never emits `other`; `policy_change` 0 predicted).

## Intent (44 cases with gold intent; 8 out_of_scope have none)
Accuracy 33/44 = 0.750, but it equals the share of gold `occurred` (34/44). Of the 10 non-`occurred` gold cases the model detected 0
(announced_planned 6, hypothetical 3, reported_allegation 1 all -> occurred) and produced 1 false `announced_planned`. Titles are often
verbless or the cue sits outside the main clause. No intent bar exists: no verdict.

## Role diagnostics (no role gate; surface match = case-insensitive containment)
| Role | Precision | Recall | F1 | predicted / gold |
|---|---|---|---|---|
| agent | 0.169 | 0.359 | 0.229 | 89 / 39 |
| target | 0.242 | 0.275 | 0.257 | 62 / 40 |
| speaker | 0.143 | 0.105 | 0.121 | 14 / 19 |
Gold uses canonical names ("USA", "Rubio, US State Department"); the matcher has no alias table, so these understate surface quality.

## Top errors (primary, all-typed; 36 wrong of 41 emitted)
- security_incident -> military_action 3; significant_statement -> military_action 2.
- policy_change -> arms_transfer 2; policy_change -> economic_action 2.
- commentary -> ceasefire 2; negotiation -> multilateral_meeting 2.
- out_of_scope -> security_incident 2; gold unknown -> security_incident 2; other -> commentary 2.
- Over-emitted: security_incident 7 (2 right), military_action 5 (0), arms_transfer 4 (0), ceasefire 3 (0), multilateral_meeting 3 (0).
- Gold `other` + `out_of_scope` + `unknown` = 19/52: zero-shot has no way to reject them; 11 cases abstained via CONFLICTING_ITEMS (en 2, es 6, it 3).

## Artifacts and hashes
- features (gitignored; manifest committed): `features/topic-features.json` sha256 `c5a3d650351c198c27bd1bff6fc2a59aa3c7cb24c22b4c0d702b26cd04658019`, content hash `c25efee6...a89c` (identical to committed manifest; snapshot sha256 `7463859a...964c3c` verified; backup-API copy).
- calibration: `calibrations/topic/topic-t4a-zeroshot-title-v1.json` sha256 `e71a4f8ec7c9ffc06fa63c99ebad803d119579c1e0147d0b9dae965de233da1b`
- `dev-report.json` sha256 `69fc2514bb5832c8daab177e50f8ebdb7d9681450e825996a035a1e09f87c8dd` (script `../../../topic-classifier-t4a/dev_report.py`; exploratory title vs title_lead scan `devscan.py`).
- Dev-only guard: `SplitGuard.labels()` filters to development ids; the harness loads the full label file into memory first and filters on access
  (acceptance labels are never exposed). Existing tests plus new `test_calibration_with_t4a_sees_development_cases_only` assert only development ids reach the model.

## Verdict and decisions needed
No topic verdict is claimed (acceptance not run). On development, bar 0.90 high+medium: NOT met (coverage 0). Per T4, option (a) misses the bar,
so the approved fallback (b: small local LLM for intent/type, RAM permitting) is the next step; needs owner decision, as does whether to try
(a) variants first (multi-phrase or example-sentence prototypes, a larger multilingual encoder; each needs a new dependency or model download -- not done).
