# Topic classifier T4(b) screen: qwen3:4b zero-shot on the development split (2026-12-13)

Screening result on the DEVELOPMENT split only (52 cases: en 28, es 13, it 11). NOT acceptance. `run score` not run; no acceptance
case or label requested (all access through `SplitGuard("calibration")`). No VM, no `data/osint.db`, no cloud LLM, no new package.

## Verdict

**screening: dev high+medium precision n/a (nothing emitted) at coverage 0.000; does not clear 0.90 on dev.** Rule R1 found no feasible
boundary (bands set above every score, 3.0 = 2 x max + 1). All-typed (diagnostic): precision 0.520 (13/25, Wilson 0.335-0.700) at coverage 0.481.
Primary and secondary labels agree on all 52 dev cases, so both bases give identical numbers. No acceptance claim.

## Fixed design (committed before the first run: `61ebfb5`, `7d67862`, `0456270`; code `topic_llm/`)
- Model: Ollama `qwen3:4b`, digest `359d7dd4bcda` (full `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`; `ollama list` line in `ollama-list-qwen3-4b.txt`), Ollama 0.40.21, CPU only (`size_vram` 0).
  Local HTTP `/api/chat` via urllib, `think:false` plus `/no_think`, temperature 0, seed 20261213, JSON-schema constrained output.
- Input per report item (en/es/it, `headline_kind == report`): language name + title only. Taxonomy labels and one-line descriptions from `topic_t4a/taxonomy.py`
  (plus my one-liners for `other` and `unknown`); intent values per SPEC section 3. No gold text, no examples.
- Output per item: `action_type` (22 taxonomy types + `out_of_scope`, `other`, `unknown`), `intent` (7), `agent`/`target`/`speaker` strings. Unparseable, out-of-set or `unknown` item = abstains (no vote).
- Aggregation (T5 as t4a): count vote over voting items (weight 1), winner share must be > 0.5 else `CONFLICTING_ITEMS`; none voting = `LOW_EVIDENCE`; T2 mapping threatened->threat, called_for->significant_statement.
  `other` and `out_of_scope` are votes. Intent = majority (ties: non-occurred first). Roles = union over winning items; report script scores roles over all voting items (as t4a).
- Confidence: agreement-based, k=1: score = winner share x (voting items / report items considered). k=3 self-consistency rejected before running: temperature 0 + fixed seed makes repeats identical. Bands: rule R1 via `run calibrate --rule topic_t4a.rule:max_coverage_rule`, development only.
- Pre-run changes (no result had been seen): prompt labels shown as exact enum tokens; headline moved to the prompt end so Ollama reuses the shared-prefix cache (speed only).

## Dev metrics (primary = secondary), Wilson 95% CIs

| View | n | Emitted | Correct | Coverage (Wilson) | Precision (Wilson) | Recall (base 48) |
|---|---|---|---|---|---|---|
| high+medium | 52 | 0 | 0 | 0.000 (0.000-0.069) | n/a | 0.000 |
| all-typed (diagnostic) | 52 | 25 | 13 | 0.481 (0.351-0.613) | 0.520 (0.335-0.700) | 0.271 |

Abstentions: `CONFLICTING_ITEMS` 27 (the plurality candidate was correct in only 4 of them), `LOW_EVIDENCE` 0, parse failures 0 (no item flags). Descriptive score-ranked precision: top 3 = 0.33, top 10 = 0.60, top 25 = 0.52 (no score level separates right from wrong; many ties at score 1.0).
Item-level agreement of the item label with the dev Development gold label: 81/276 (0.29), descriptive.

## Per class (dev, same on both bases)
| Class | Predicted | Correct | Gold support | Precision (Wilson) | Recall (Wilson) |
|---|---|---|---|---|---|
| out_of_scope | 4 | 3 | 8 | 0.750 (0.301-0.954) | 0.375 (0.137-0.694) |
| other | 1 | 1 | 7 | 1.000 (0.207-1.000) | 0.143 (0.026-0.513) |
| unknown (= any abstention) | 27 | 3 | 4 | 0.111 | 0.750 |

The model rarely emits `other` or `out_of_scope` itself; `unknown` precision is low because 27 of 52 Developments abstain on item conflict, 24 of them with a typed or out-of-scope gold label. Top confusions among 25 emitted: commentary->significant_statement 1, warning->significant_statement 1, out_of_scope->policy_change 1, unknown->security_incident 1, negotiation->multilateral_meeting 1, security_incident->negotiation 1. Correct: security_incident 3, policy_change 3, out_of_scope 3, sanctions 1, military_action 1, other 1.

## Intent (44 dev cases with gold intent; dev-level majority over voting items; a case with no voting item counts as a miss)
Accuracy 32/44 = 0.727 (Wilson 0.582-0.837); the gold `occurred` share is 34/44 = 0.773. Macro-F1 over the 4 gold intent classes present in dev = 0.258.

| Gold intent | Support | Recall | Precision |
|---|---|---|---|
| announced_planned | 6 | 1/6 = 0.167 | 1/5 = 0.200 |
| hypothetical | 3 | 0/3 = 0.000 | n/a (0 predicted) |
| reported_allegation | 1 | 0/1 = 0.000 | n/a |
| occurred | 34 | 31/34 = 0.912 | 31/39 = 0.795 |
| threatened, called_for, denied | 0 in dev gold | undefined | no dev gold case |

## Language (all-typed; high+medium is empty in every language)
| Lang | n | Emitted | Correct | Coverage | Precision (Wilson) | Abstained |
|---|---|---|---|---|---|---|
| en | 28 | 13 | 8 | 0.464 | 0.615 (0.355-0.823) | 15 |
| es | 13 | 6 | 3 | 0.462 | 0.500 (0.188-0.812) | 7 |
| it | 11 | 6 | 2 | 0.545 | 0.333 (0.097-0.700) | 5 |

(Spanish and Italian cells are 11-13 cases: too small to rank the languages.)

## Roles (diagnostic, no gate; case-insensitive containment match; predicted = union over all voting items)
| Role | No alias P / R / F1 | With alias P / R / F1 | pred / gold |
|---|---|---|---|
| agent | 0.114 / 0.385 / 0.176 | 0.148 / 0.487 / 0.227 | 149 / 39 |
| target | 0.118 / 0.250 / 0.160 | 0.118 / 0.250 / 0.160 | 85 / 40 |
| speaker | 0.045 / 0.053 / 0.049 | 0.091 / 0.105 / 0.098 | 22 / 19 |

Alias normaliser (`topic_llm/aliases.py`): the repo `ActorNormalizer.load().surface()` (config/actors.yaml aliases and demonyms, institutions, geography place aliases in es/it), applied to predicted and gold names alike; not derived from gold.
Many predicted names (149 agents for 39 gold) are union over all items of a Development, so precision is depressed by design.

## Latency and RAM (indication of VM fit; laptop, CPU only, one request at a time)
- 278 report items, 271 unique prompts called, 0 failures. Per-call wall: mean 7.8 s, median 7.5 s, p95 11.7 s, max 15.4 s (about 710 prompt tokens, about 45 output tokens); total 2112 s (35 min) of model time, longer wall because of idle gaps.
- Peak RAM: the runner process `llama-server` peaked at 3761 MB working set (PeakWorkingSet64, whole run), `ollama` 46 MB. The script's own RAM sampler summed only `ollama*` names and missed `llama-server` (`run-meta.json` peak 76.6 MB is wrong; ignore it). Model file 2.5 GB.
- At about 8 s per item on this laptop CPU, a 4 GB-class VM would need roughly the same or more per item; a 130-case acceptance split is about 600 items, about 80 min. Fit is feasible only for batch use, not for the 2.5-minute tiers.

## Side by side (development, all-typed unless stated; no model has a usable band)
| | Pre-model baseline (stored event_type) | T4(a) MiniLM zero-shot | T4(b) qwen3:4b |
|---|---|---|---|
| high+medium coverage / precision | not computed (no bands) | 0.000 / n/a | 0.000 / n/a |
| all-typed coverage | 0.423 (22/52) | 0.788 (41/52) | 0.481 (25/52) |
| all-typed precision (Wilson) | 0.182 (0.073-0.385) | 0.122 (0.053-0.255) | 0.520 (0.335-0.700) |
| all-typed recall (base 48) | 0.083 | 0.104 | 0.271 |
| Spanish emitted correct | baseline by language not split by dev | 0/7 | 3/6 |
| Intent accuracy | not scored | 0.750 (= `occurred` share) | 0.727 |
| Non-occurred intents detected (of 10) | not scored | 0 | 1 (announced_planned) |
| Role F1 agent / target / speaker (no alias) | not scored | 0.229 / 0.257 / 0.121 | 0.176 / 0.160 / 0.049 |

Role F1 with alias for the LLM: 0.227 / 0.160 / 0.098 (t4a had no alias table). Baseline all-typed numbers from `results/baseline-20261213/RESULTS.md` (dev rows); T4(a) from `results/t4a-dev-20261213/RESULTS-DEV.md`.

## Reading
The LLM improves all-typed precision over both earlier methods (0.52 vs 0.12 and 0.18; the 95% intervals overlap the baseline and sit far below 0.90) but the item-level vote disagrees on over half of the Developments (27/52 conflict), and no confidence score separates right from wrong, so R1 again finds no consumable band. Intent and role quality stay near the earlier floor. Dev set is 52 cases; every cell above is small.

## Artifacts and hashes
- features `features/topic-features.json` (gitignored) sha256 `c5a3d650351c198c27bd1bff6fc2a59aa3c7cb24c22b4c0d702b26cd04658019` (= t4a RESULTS-DEV; content hash `c25efee6...a89c` verified by the loader against the manifest).
- gold root `C:\Users\EugenioVardiero\osint-monitor-gold\evaluations\upstream-gold-20261123` (dev split via SplitGuard only).
- `item-outputs.jsonl` sha256 `60fe0610313d109df57a0ef6b1e607e6c4bfe815001b547b03b2a056fd26e29c` (raw model outputs, 271 prompts); `run-meta.json` `dc40ebfe...3917`;
  calibration `calibrations/topic/topic-llm-qwen3-4b-screen-v1.json` `e0fd9333c47de5ed5f88adba3259c83056951015ff628bdb32c68e22eb5f9a87`; `dev-report.json` `f7d266016187d49f351821d91d70425e780a3e690b44932989b51516f24eb3ca`.
- Reproduce: `python -m topic_llm.run_items ...` then `python -m upstream_harness.run calibrate --track topic --model topic_llm.model:factory --rule topic_t4a.rule:max_coverage_rule ...` then `python -m topic_llm.dev_report ...` (cwd `evaluations/upstream-model-harness`).
- Tests: `tests/test_topic_llm.py` 13 (parser, abstention, aggregation, prompt, cache); full suite 61 passed.
