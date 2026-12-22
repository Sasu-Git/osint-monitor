# Upstream owner decisions (2026-11-14; owner rulings recorded 2026-11-23)

Every semantic choice in the upstream track is listed here before any code. Each is marked
**`OWNER DECISION REQUIRED`** or **`ALREADY FROZEN`**. Nothing marked "required" is implemented until approved.

Fields per decision: (1) function / rule, (2) current behaviour, (3) alternatives, (4) examples, (5) precision /
recall trade-off, (6) downstream, (7) recommendation, (8) reversible?, (9) needs a new frozen evaluation?

**Already frozen, not reopened here:**
- the v2 topic families and event-type mapping (contract §1.1, `bf57ed7`);
- `generic_parties` v1;
- `create_window_days` 7, single-party separation 24 h, `pending_days` 7;
- the hazard and hedge lexicons v1;
- seeded scope metadata v1 (amendment 1, `bbc9bba`);
- the owner ruling that a strike is located at its impact (2026-11-10, geolocation gold);
- Hong Kong / Macau as their own entities (rule 5a, kept 2026-11-10).

---

## A. Principal actors (as a consequence of roles)

### P1. Support threshold: fixed or size-dependent — **APPROVED 2026-11-23: keep current size-dependent rule, provisional until the role model is evaluated**
1. `principals.required_support(n)`; weights `HEADLINE=1.0`, `LEAD=0.5` (`principals.py`).
2. Already size-dependent: 1.0 for 1–2 items, else `max(1.5, 0.25·n)`.
3. (a) keep; (b) fixed 1.5 (a 12-item Development needs 1.5, not 3); (c) role-based: a principal needs an *agent*
   or *target* role (§B) in at least one headline, with no count threshold; (d) (a) for agents, plus (c) for targets.
4. 458 headline-named actors miss today because they act in only one headline of a 3+-item Development. Examples: a
   Russian strike story with 8 items where "Ukraine" is the agent in one headline.
5. (b) and (c) raise recall on large Developments; (c) can admit incidental agents. Precision then depends on role
   quality, not counts.
6. More principals change Development topic keys (identity) and Situation coverage.
7. **(a) until the role model exists, then decide between (c) and (d) on the role gold.** No new threshold now.
8. Reversible (config and code).
9. Yes: entity gold rev 3 plus the role gold (§B).

### P2. Representative → state aggregation — **APPROVED 2026-11-23: representative and state stay separate; the state is principal only with institutional evidence**
1. `config/actors.yaml` `represents`; support aggregation per holder in `mark_principal_actors`.
2. A representative's mention keys to the state (Trump → United States), but principal flags and support are counted
   per surface holder. Support for "Russia" and "Kremlin" doesn't add up (43 cases). The rejected fix `5bb210e`
   summed them; precision fell on France/Macron, where the gold has France as secondary.
3. (a) keep per-holder counting; (b) sum per state (`5bb210e`, rejected); (c) keep **both** layers:
   - the representative stays a principal in its own right (Macron);
   - the state is principal only when it is also named or acted for **as an institution** (government, army,
     ministry), not merely through its leader;
   (d) count a representative for the state only for specified roles (head of state or government, foreign minister,
   armed forces) and only for the agent role.
4. Russia + Kremlin (D270), Ukraine + Zelensky + Zelenskyy, United States + Rubio; France next to Macron (gold D05).
5. (b) recall +2 / precision −1 on the gold; (c) protects the France convention; (d) is in between.
6. It decides whether Situation keys see "France" or "Macron". It interacts with OD6 (France is generic).
7. **(c), decided inside the topic/role spec (`SPEC.md` §4).** Keep both entities; the state needs institutional
   evidence.
8. Reversible.
9. Yes: role gold plus entity gold rev 3.

### P3. Does Gaza imply Palestine for actor purposes? — **APPROVED 2026-11-23: Gaza is a target/event location, never an actor standing for Palestine**
1. Normalisation, `represents` / aliases; place-vs-actor rejection (`principals.rejection`, `place`).
2. "Gaza" is a place: never an actor, never Palestine (339 misses of states named via a place, Gaza 33 of them).
3. (a) keep (Gaza is a place); (b) "Gaza" as an actor stands for Palestine (like "Kremlin" → Russia); (c) Gaza stands
   for Hamas when Hamas acts; (d) neither: the role model gives Gaza a *target location*, and Palestine is never
   inferred.
4. "Israeli strikes on Gaza", "Gaza ceasefire talks", "Gaza health ministry says".
5. (b) raises recall for `israel-palestine` and conflates territory with polity; (c) is politically loaded and often
   wrong; (d) is precise and keeps recall in the location layer.
6. `gaza-ceasefire` (Israel, Hamas) and `israel-palestine` membership; seeded scope already lists Palestine as a
   place.
7. **(d).** Gaza is a target or event location, not an actor. "Gaza health ministry" is an institution whose
   represented polity is a separate owner question (P3b).
8. Reversible.
9. Yes: location gold plus role gold.

### P4. Do targets count as principals? — **APPROVED 2026-11-23: target is a separate role; principal only where being targeted is structural (coercive or military action)**
1. `principals.TARGET_HEADS` / `TARGET_PREPS` and the entity gold convention.
2. Coercion targets ("sanctions on Russia", "strike on Iran") already count as parties in principal extraction (code
   comment line 62). The gold excludes some targets on purpose ("Russia warns NATO": NATO not principal); 61 such
   misses.
3. (a) targets are principals, as for coercion today; (b) targets are a separate role, never principal; (c) targets
   are principal only for coercive and military actions, not for statements or warnings.
4. "US sanctions on Iran" (Iran principal today), "Russia warns NATO" (NATO not), "Israel strikes Gaza" (place, P3).
5. (a) has the best Situation coverage, with noisier statements; (c) matches the gold's spirit.
6. Situation coverage: a sanctions target is half the actor pair.
7. **(c)**, stated in the role spec: agent and target are separate roles, and "principal" is derived.
8. Reversible.
9. Yes: role gold.

### P5. Support from merged Developments — **APPROVED 2026-11-23: largest compatible component only, once component evidence exists**
1. `aggregate` over all member items.
2. All members vote, including items from a merged-in different occurrence (297 noise misses, D49 Pope + summit).
3. (a) keep; (b) count only the largest compatible component when the Development is mixed (needs M1); (c) count
   only items compatible with the headline item.
4. D49, D542, D439, D447, D810 (126-case review).
5. (b) and (c) raise precision on merged Developments; they lose minority-component actors (correct, since those
   belong elsewhere).
6. Depends on M1. It changes principals only on mixed Developments.
7. **(b), after M1 is decided.**
8. Reversible.
9. Yes, with M1.

---

## B. Topic / event model with roles (`design/event-topic-model`, `SPEC.md`)

### T1. Topic families beyond the frozen v2 set — **APPROVED 2026-11-23: add out_of_scope; keep unknown for unresolved in-scope material; legal_justice deferred to a later amendment**
1. Taxonomy `config/development_types.yaml`; v2 family map (frozen).
2. No legal / justice, disaster, sport, health or markets type; those stories are `unknown`, which is the right call
   today.
3. (a) keep the taxonomy and abstain; (b) add `legal_justice` and `hazard` as event types (v2 would need an
   amendment); (c) add an explicit `out_of_scope` class (sport, markets, culture) distinct from `unknown`.
4. Christa Pike execution (legal), hurricanes (hazard), Olympics (sport, today mis-typed military).
5. (c) raises measured precision (fewer forced types) and separates "can't tell" from "not geopolitical".
6. v2 creation keys: `out_of_scope` never founds; `legal_justice` would need a contract amendment.
7. **(c) now; (b) `legal_justice` as a later contract amendment** if the owner wants legal storylines.
8. Reversible; (b) needs a v2 amendment before the window.
9. Yes: topic gold.

### T2. Intent: which intents yield an event type — **APPROVED 2026-11-23: intent always stored; threatened -> threat; called for -> significant_statement**
1. New `intent` field (spec §3).
2. Not modelled: "wants a truce" typed as ceasefire; "postpones election" as election.
3. (a) type only `occurred`; announced, threatened and called-for get type plus intent but count as non-occurrence;
   (b) all intents get the type, intent informational; (c) `threatened` maps to a separate `threat` type (exists),
   called-for to `significant_statement`.
4. The Pope calls for a truce; "elections postponed"; "Iran threatens to close Hormuz".
5. (a) gives the highest precision for occurrence-dependent uses; (c) keeps coverage.
6. v2 E3 (occurrence) and creation keys; ranking.
7. **(c) for type, plus the intent field always stored.** v2 creation uses occurrence intents only, as the contract
   already demands occurrence-led Developments.
8. Reversible.
9. Yes.

### T3. Abstention and confidence classes — **APPROVED 2026-11-23: downstream uses high and medium only; numeric boundaries calibrated on the frozen gold, not now**
1. Spec §6 (`confidence`, `abstain_reason`).
2. Rules output a type or `unknown`; no confidence.
3. Classes: `high` / `medium` / `low` / `abstain`. Alternatives for what downstream may use: (a) high only; (b) high +
   medium; (c) all except abstain.
4. A mixed-language Development with one typed headline (the 37%-precision failure mode).
5. (a) is precise with low coverage; (b) is the balanced default; (c) repeats the keyword failure.
6. What counts as "family known" in v2.
7. **(b)**, with the class boundaries set on the topic gold, never after seeing acceptance results.
8. Reversible.
9. Yes: boundaries frozen on the gold's development split.

### T4. Multilingual method — **APPROVED 2026-11-23: spaCy role parsing + multilingual embedding classifier first; local LLM only if that fails the bar; no API keys**
1. The model backend.
2. English-only rules; the LLM path needs an API key, which is banned on the VM.
3. (a) dependency-parse role extraction (spaCy en / es / it) plus multilingual embedding zero-shot for type; (b)
   (a) plus a small local LLM (Ollama) for intent, if VM RAM allows; (c) translate es/it → en, then English rules (no
   offline translator installed).
4. —
5. (b) gives the best intent quality, at the cost of RAM and latency; (a) is cheapest.
6. Warm-tier latency (about 5 min today), VM RAM (8 GB, daemon about 3 GB).
7. **(a) first, measured; (b) only if (a) misses the gold bar.** No API keys (Data & AI Team rule).
8. Reversible.
9. Yes.

### T5. Item → Development aggregation — **APPROVED 2026-11-23: confidence-weighted vote over report items only; derived Development text never votes back**
1. Spec §5.
2. Rules use every headline, and leads vote.
3. (a) headline-majority among compatible report items; (b) the headline of the earliest report item; (c) the
   confidence-weighted vote of report items, analysis items excluded.
4. Mixed Spanish/English Developments; roundups.
5. (c) is the most robust; (b) is brittle.
6. Interacts with M1 (mixed).
7. **(c).**
8. Reversible.
9. Yes.

---

## C. Event location and place roles (`design/event-location-model`, `SPEC.md`)

### L1. Several valid locations — **APPROVED 2026-11-23: one Development-level location; MULTI when supported locations span countries**
2. The map picks one point; v2 needs one event country or `NONE`.
3. (a) one event location, plus the others kept as role-tagged places; (b) multiple event locations, all in scope;
   (c) `NONE` when they disagree.
4. A strike on two cities in two countries; talks in Geneva about Ukraine.
5. (a) is precise and auditable.
6. v2 single-party and hazard keys (one country).
7. **(a), with `MULTI` as an explicit abstain reason when occurrence places span countries.**
8. Reversible. 9. Yes.

### L2. Target vs origin for attacks — `ALREADY FROZEN` (owner 2026-11-10: impact or target)
Kept. Origin is stored as `origin_location`. The only open sub-point is an attack with no stated target (launch
reported only); recommended `abstain_reason=NO_TARGET`.

### L3. Country-only events — **APPROVED 2026-11-23: country-only only for explicitly country-wide occurrences, never as a fallback**
3. (a) a country-level event location is valid ("sanctions on Iran" → Iran?); (b) only when the text states a
   country-wide occurrence (the iteration-2 `_COUNTRY_WIDE` lexicon); (c) never: `NONE`.
4. "Iran imposes curfew nationwide" vs "US sanctions Iran" (no occurrence place).
7. **(b) for occurrences. Coercive measures get `NONE` for location; their target is a role, not a place.**
8. Reversible. 9. Yes.

### L4. Disputed territories — **APPROVED 2026-11-23: disputed territories are first-class entities marked disputed**
3. (a) an own entity code (as for Hong Kong); (b) the de-facto administrator; (c) `NONE` with `DISPUTED`.
4. Jerusalem / East Jerusalem, Western Sahara, Falklands, Crimea, Dongsha (left unmapped on 11-11).
7. **(a): own entity with an explicit `disputed: true`, never silently assigned to a state.**
8. Reversible. 9. Yes.

### L5. Seas and regions — **APPROVED 2026-11-23: seas and regions are valid event locations, possibly without a country**
3. (a) a region or sea is a valid event location without a country; (b) map it to the nearest or most-mentioned
   coastal state; (c) `NONE`.
4. Black Sea, Strait of Hormuz, Red Sea attacks, "Middle East".
7. **(a)**: a sea or region location with `country=null`. v2 scopes may list seas (seeded metadata could add
   `black sea` to the war). Never mapped to a state.
8. Reversible. 9. Yes.

### L6. Containment source — **APPROVED 2026-11-23: containment-only place-alias table, never entering actor/entity resolution**
2. Containment comes from `geography.yaml`. Its aliases also feed actor and entity resolution, so the 93 parked
   aliases broke identity.
3. (a) a containment-only alias table, read only by location and scope; (b) keep one table and accept identity
   changes.
7. **(a).**
8. Reversible. 9. Identity gates only.

### L7. Evidence scope: headline / lead vs full text — **APPROVED 2026-11-23: headline and lead primary; body may support or disambiguate but never silently overrides them**
3. (a) headline + lead only; (b) + full text when fetched; (c) full text with dateline stripping.
4. Datelines ("KYIV, Nov 3 –") are reporting locations, not occurrences.
7. **(a) first; (c) as a measured variant.** Full text is uneven across sources.
8. Reversible. 9. Yes.

### L8. Minimum evidence for an event location — **APPROVED 2026-11-23: single-item: one clear headline-level item; multi-item: support from at least two items**
3. (a) one occurrence or target role in one report headline; (b) the same place (or a contained one) in at least two
   items; (c) (a) for single-item Developments, (b) otherwise.
5. (b) is precise, with lower coverage.
7. **(c)**, set on the location gold.
8. Reversible. 9. Yes.

---

## D. Mixed-Development flag

### M1. Definition — `OWNER DECISION REQUIRED` (measured; samples returned 2026-11-23; field name and definition not chosen)
1. A new read-only computation over stored Developments using the existing `development_segmentation.compatible_link`.
2. Not computed after cluster formation; late attachments are never re-checked.
3. Variants:
   - V1: at least 2 compatible components of any size;
   - V2: at least 2 components of at least 2 items each;
   - V3: V1 on report items only;
   - V4: V2 on report items only.
4. Counts on the 11-02 snapshot (all 1,198 Developments; `eval/mixed-flag-diagnostic` `e304a21`, read-only;
   identity hash unchanged before and after):

   | | V1 | V2 | V3 | V4 |
   |---|---|---|---|---|
   | all | 76 (6.3%) | 16 (1.3%) | 59 (4.9%) | 10 (0.8%) |
   | size 6+ | 47 (14.5%) | 15 (4.6%) | 40 (12.3%) | 9 (2.8%) |

   Known merged Developments (check only):
   - D49: flagged by all four variants;
   - D439: flagged by V3 and V4;
   - **D447, D542, D810: flagged by none.** Their items are linked as compatible pairwise even though the stories
     differ.

   Samples with headlines are in that branch's `REPORT.md`.
6. v2 E5 (`PENDING_MIXED`), P5 support, identity diagnostics. The flag never mutates a Development.
7. **The existing pairwise compatibility signal has low recall on known merges (1–2 of 5).** Options:
   - (a) store V4 now as a conservative `segmentation_split` evidence flag (0.8%), explicitly not "mixed";
   - (b) store nothing until the topic/role model gives a per-item action frame, then define "mixed" as report items
     with incompatible frames (different `action_type` + agent sets) inside one Development;
   - (c) both: (a) now as evidence, (b) as the real definition later.

   **Recommendation: (c).** Owner to read the V4 sample in `REPORT.md` before approving (a).
8. Reversible (a stored flag). 9. Identity gates must stay identical; the definition is checked against the known
   merged cases only as evidence.

---

## E. Malformed-Situation repair (dry run done, 2026-11-14; no writes)

### R1. Approve the five retirements found by the existing check — **APPROVED 2026-11-23 for 76 Developments; ON HOLD: the same five now hold 130 (re-approval needed)**
Fresh VM snapshot (sha256 `541029e7…`, code `03841eb`), `scripts/repair_situations.py` dry run:

| Situation | Reason | Developments detached |
|---|---|---|
| `donald-j-trump-united-states` (16) | actors collapse to `united states` | 7: 202, 351, 354, 754, 866, 918, 985 |
| `bukele-el-salvador-nayib-bukele` (24) | actors collapse to `bukele`, `el salvador` | 5: 501, 837, 1023, 1454, 1585 |
| `china-chinas-long-march` (25) | `Chinas Long March` no longer an actor | 18: 678, 845, 1278, 1417, 1456, 1458, 1497, 1565, 1592, 1599, 1602, 1603, 1613, 1646, 1666, 1708, 1710, 1761 |
| `emmanuel-macron-france-macron` (28) | actors collapse to `france`, `macron` | 20: 708, 973, 1199, 1249, 1333, 1334, 1452, 1499, 1512, 1519, 1554, 1561, 1580, 1604, 1615, 1628, 1677, 1685, 1762, 1764 |
| `democrat-united-states` (31) | `Democrat` no longer an actor | 26: 1084, 1174, 1189, 1228, 1268, 1269, 1282, 1283, 1285, 1288, 1296, 1300, 1352, 1357, 1381, 1460, 1462, 1477, 1482, 1520, 1524, 1544, 1571, 1581, 1607, 1725 |

**Mutation per Situation:**
- `status=closed`;
- slug renamed `<slug>--retired-<date>`;
- a note in `short_description`;
- its Developments set `situation_id=NULL`.

That's 76 Developments detached in total.

### R2. Detection gaps — **PARTIAL 2026-11-23: detector switched to the canonicaliser (dry run only); rachel-simon, russell-brand, china-iran returned for review**
- **Name-variant pairs aren't caught:** `elon-musk-musk` (17, active, 6), `christa-pike-pike` (12, 3),
  `javier-milei-milei` (22, 2), `machado-maria-corina-machado` (27, 2). The script validates with the plain
  normaliser, and the set-level variant collapse lives only in the Situation canonicaliser.
  - Alternatives: (a) make the script use `ActorCanonicalizer.keys` (a code change, dry run again); (b) an explicit
    owner list.
- **`rachel-simon` (18)** is never caught: single names stay actors by design. Only an explicit owner list retires it.
- **New since 11-02, for review:**
  - `russell-brand-united-kingdom` (33): a person plus his country, but not a state representative. Valid by current
    rules.
  - `china-iran-united-states` (32): plausible.
- **Recommendation:** (a) for the four name-variant pairs, and an explicit owner line for `rachel-simon`. Both via a
  second dry run.

### R3. Detach only, or detach + regroup — **APPROVED 2026-11-23: detach only, no regroup**
- (a) detach only: the Developments stay without a Situation;
- (b) `--regroup`: the normal grouping stage re-places those updated within the creation window. Most of these are
  older, so they would mostly stay unassigned anyway.

Today's grouper is the v1 rule known to over-admit. **Recommendation: (a) detach only.** Re-placement waits for v2.
Reversible from the verified backup that `--apply` writes first. No new evaluation needed; post-repair integrity
checks apply.

---

## Owner rulings, 2026-11-23 (second round)

- **Gold split:** 40 / 60 development / acceptance, fixed seed 20261126, stratified; frozen at 0 labels
  (`eval/upstream-gold-20261123` `5813379`).
- **Principal convention (institutions):** a state institution supports the state only when it participates in the
  event predicate ("UK court convicts / sentences X" = institutional evidence). A nationality adjective
  ("British comedian") or a mere location descriptor does not. An official institution or minister **speaking in an
  official capacity** is a principal of the **statement** event; attribution ("…, Downing Street says") does not make
  the state a principal of the **underlying** event. To be encoded in the topic/role spec at its next amendment.
- **`russell-brand-united-kingdom`: KEEP** (UK courts acting in conviction / sentencing).
- **`united-kingdom-united-states`: KEEP** (valid actor identity; mixed subject matter is a grouping / replay question).
- **`china-iran-united-states`: KEEP** (ruled earlier; D1270 is a grouping question).
- **Burnham:** `Andy Burnham → United Kingdom` added to `represents` (`fix/actors-burnham` `4ffee11`, not deployed).
  Dry run: `andy-burnham-european-union-united-kingdom` becomes invalid (actors collapse to EU, UK; 3 Developments);
  **write pending owner review**.
- **Name-variant Situations: RETIRED** (allow-list; see the repair record).
- **Component evidence:** versioned JSONL under evaluations (`eval/report-component-partition` `7fb2cbb`); no
  production schema change until something consumes it; the V4 condition is derived at read time, never stored.
- **D398:** the Development-identity track is opened; diagnose chaining and candidate guards only, with no size, age
  or centroid rule implemented without evaluation and another owner call.
- **Multilingual model on the VM:** deferred until labels are complete and the model build needs it.

---

## Owner rulings, 2026-11-23 (third round) and their execution

- **Burnham: deploy first, then retire.** `deploy-vm-20261123` = `4ffee11` live on the VM 13:49:49Z (gates: full
  suite 776 passed; actor-key diff on snapshot `7463859a`: 1 of 44,476 entity names changes, `Andy Burnham` ->
  `united kingdom`; C1 POST-DEPLOY OK). Detector rerun on deployed code flagged only id 35; allow-listed retirement
  applied 14:39Z. **Detached: 1885, 2047, 2067, 2071** (2067 joined after the morning dry run). Detectors clean
  afterwards (repair: none; founder: 0 of 16).
- **Development definition: ADOPTED.** "A Development is one occurrence or tightly bounded event episode. Longer-running
  storylines belong at the Situation layer." **No chaining guard yet**: first a long-horizon Development-identity
  evaluation (`eval/long-horizon-identity`, DRAFT spec + blind sample, not frozen; decisions O1-O11 open).
- **Not yet:** no Situation-membership tuning, no D398/chaining guard, no coverage threshold, no topic/location fit or
  score from partial labels, no change to component-evidence storage, no regrouping of detached Developments, no
  Situation v2 resume.
- **Pre-model baseline:** `docs/upstream/BASELINE-pre-model-20261123.md`.

---

## Owner rulings, 2026-11-23 (fourth round) and their execution

- **Laptop daemon: RETIRED.** Read-only dependency check clean (no exclusive collectors beyond the OpenSky / State Dept
  gaps accepted 2026-11-09; no unique credentials; only the supervisor task; no handoff files; state caches present on
  the VM). Daemon already held since 11-09; scheduled task `OSINT daemon supervisor` disabled; code, config and frozen
  laptop DB kept. Record: `data/archive/laptop-daemon-retired-20261123/RETIREMENT.md` (local).
- **Long-horizon Development identity: FROZEN** with O1-O11 as approved (`eval/long-horizon-identity` `8c3b0e5`,
  amendment 1 `01d8c75` = labelling-page wording only, before any label). Labelling page 127.0.0.1:8795.
- **Location codes:** if `XKX` or another non-ISO operational code is actually used in labelling, add it explicitly to
  the evaluation vocabulary with a documented reason; validation is never loosened to arbitrary three-letter strings.
- **Model reproducibility gate:** per-sentence cosine distance <= 1e-4 laptop vs VM; bitwise equality reported
  separately (`deploy/multilingual-model-package` `8b04b67`). Model **not** installed on the VM.
- **Component evidence:** diagnostic only; the final chronological replay refuses it as a "mixed" signal
  (`eval/chrono-replay-instrumentation` `3476746`).
- Still not: Situation v2 resume, chaining guard, topic/location fit or score before complete labels, new confidence or
  coverage thresholds, regrouping, component-evidence storage change, partial labels for model selection.

---

## Owner rulings, 2026-12-13 and their execution

- **Gold labels: FROZEN.** Topic 130/130 and location 133/133 (`eval/upstream-gold-20261123` `7208e12`); long-horizon
  identity 157/157 (`eval/long-horizon-identity` `c09dd87`). Labelling pages read-only.
- **Baselines scored (descriptive, no verdict).** Long-horizon identity (`abf9be4`, local): stored Developments keep
  156/157 pairs together; over-merge 112/113 strict, 41/42 with follow-ups as same; 69% of Developments contaminated
  strict, 31% sensitivity. Topic stored `event_type` (`7a027c0`, local): coverage 0.423, precision 0.182 [0.085, 0.286].
  Location deployed map: exact country 0.481 [0.40, 0.56]; MULTI recall 0/5.
- **Scoring rules for topic/location models (owner approved the recommendation):**
  1. Confidence bands: fitted by a rule over the **development split only**; never chosen from acceptance results.
  2. Topic precision bar: **>= 0.90 on high+medium**, per basis (FREEZE.md value confirmed; SPEC section 8 "OPEN" closed).
  3. Location: model must **beat the deployed map on the acceptance split by a margin**, with NONE, MULTI and
     SEA_OR_REGION/DISPUTED reported as separate counts. **Margin value: OPEN** (owner to set before first acceptance
     score).
  4. A silent map counts as an emitted `NONE` (baseline convention kept).
  5. Containment-aware metric: **none**; exact match only.
- **Still open, not blocking a model build:** location margin value; model id/factory per track; intent/role/speaker
  gates; `other`/`unknown` and MULTI-class conventions in headline precision; long-horizon guard thresholds (O5) and
  population weighting.
- **O5 Development-guard thresholds: APPROVED (Option A).** Primary basis = blind first answer, strict projection
  (same = SAME_EPISODE). Gate on acceptance split: over-merge <= 0.50 AND over-split <= 2/18. Sensitivity projection and
  final answers reported, not gating. Workflow: harness -> candidate guards designed and scored on development split
  only -> one guard frozen -> acceptance scored once. No production guard without a further owner call (D398 rule).

---

## Owner rulings, 2026-12-13 (second round): re-scope A+B

- **Guard track: negative** (`eval/long-horizon-identity` `e1392f2`). No candidate met the development limits; best
  point G4 tau 0.45 / 96 h, over-merge 27/53, over-split 3/21. Acceptance half never replayed. Nothing frozen.
- **T4(a) topic classifier: failed the development bar** (`eval/topic-classifier-t4a` `7baf805`). Typed precision 0.122
  at coverage 0.788, against the baseline 0.182 / 0.423. No feasible band. Intent 0.75 equals the majority guess.
  Passing tests show the code behaves as tested, not that its labels are accurate.
- **Ruling:**
  - Freeze open-ended L2-L4 tuning and start re-scope A+B, per `docs/upstream/RESCOPE-20261213.md` (DRAFT; R1-R10
    pending).
  - Keep the collection pipeline, the gold sets and a minimal evidence layer.
  - Watchlists for named situations. Time windows retrieve candidates and do not end Developments. An UNASSIGNED path
    for relevant reports that match no watchlist.
  - Classifier output is a provisional hint with source and confidence; `unknown` or abstain otherwise. Never presented
    as an established fact.
  - One bounded laptop screening of a small local LLM on the development split, using the classifier's inputs only. The
    acceptance half stays untouched until approach and criteria are fixed. No model on the VM without approval.
  - Main effort moves to L5: cited briefings and forecasts with explicit assumptions, and predictions scored against
    outcomes under a defined horizon and resolution rule. The local LLM is revisited only if it materially improves
    those outputs and clears agreed holdout criteria.
- **Found:** no archived predictions exist. `reports/` is absent from the repo, and the 11-23 VM snapshot holds 0
  `briefings` rows (the scheduled briefing job has no API key on the VM). Scoring starts from a new ledger.


---

## Rescope direction supersession (2026-12-13)

The watchlists-first rescope direction is superseded by [RESCOPE-20261213-v2.md](RESCOPE-20261213-v2.md). Prior decisions and evaluation records remain intact. This pointer does not alter production behavior or authorize implementation.

---

## Owner rulings, 2026-12-13 (third round): re-scope v2 decisions O1-O9

Current direction: [RESCOPE-20261213-v2.md](RESCOPE-20261213-v2.md), section 7. Design direction only; no code, schema,
migration or deployment is authorized.

| | Ruling | Read-only evidence behind it |
|---|---|---|
| O1 | (b) claim-level lineages, structured independence basis, collapse of official statements, headline-copy check | Events already count origins (`provenance/confidence.py:28-96`). Claims count outlets (`corroboration.py:418-452`). On the snapshot, collapse moves 9/937 CONFIRMED to PROBABLE (1.0%), and 40/533 claim groups fail; proxy precision 11/14 |
| O2 | stated event time plus supporting passage; flagged interval fallback; fix the ACLED conflation | No event-time field. `occurred_at` is filled from `first_reported_at` (`development.py:138`). ACLED writes `event_date` to `published_at` (`structured.py:183-197`) |
| O3 | (b) new Occurrence records referencing items; Developments kept as legacy | Developments are edited in place and never split (`development_identity.py:23`); 69% mix episodes. The 148 duplicate memberships are legacy rows from 09-25 to 10-01 (no `added_at`) |
| O4 | C hybrid: mechanical candidates with evidence passages, a judge confirms, pending otherwise | All current link signals test only "same occurrence" (`development_segmentation.py:119-155`). Phase 3 explicit-only produced 0 runtime positives. The owner's boundary is not lexical (LH088 vs LH151) |
| O5 | links-first history; retrieval as a flagged supplement; reviewed examples | The briefing looks back 24 h only (`briefing.py:46-80`). `find_historical_parallels` has no callers |
| O6 | per-edge-type evaluation; pending reported separately; new cross-Development frozen sample; candidate recall separate from confirmed precision; numeric bars later | Option A is binary, within one Development (`lhid SPEC.md` sections 3-6). Development split: RECURRING n=3 |
| O7 | 2 lineages by default, 3 on triggers T1-T7, each logged. T1 = Fed, ECB, World Bank, IMF. T3 = >= 25 deaths. T6 hint raise-only. T7 credible dispute; the owner may flag it manually | No trigger support exists in code (grep). The verb-based DISPUTED flag counts outlets (`stance.py:42`, `corroboration.py:322-341`) |
| O8 | B: the model proposes, the owner confirms, verdicts append-only, no automatic confirmation until review examples show reliability | Ranking is fully automatic (`ranking/policy.py:80-120`). No runtime override exists. The evaluation tools already keep an append-only first-answer audit |
| O9 | (a) append-only version rows with `supersedes` | Only `alerts.superseded_by_id` exists. Claims, classification, summary and rank are all overwritten. Schema head is m006 |

- **Owner wording:** "approve, add every recommended, 25 threshold". Recorded as: T1-T7 approved; every outstanding
  recommendation (O2, O5, O6, O9 and IMF in T1) adopted; T3 = 25 deaths.
- **Later rulings needed:** numeric linker bars (after the candidate-recall run); more T1 central banks; hosting for
  the judge step.
- **Superseded:** the watchlists-first draft (`RESCOPE-20261213.md`) and `BLOCKER-MAP.md` (2026-11-14) are kept as
  history.

---

## Owner rulings, 2026-12-13 (fourth round): impact-review amendments

Source: `IMPACT-REVIEW-20261213.md` (`52126ad`).

- **Review load: (c).** Candidates require at least 2 shared PERSON/ORG principals, with hubs filtered out; about 65
  pairs a day as a proxy. The owner reviews the top 20 pairs a day by evidence strength. The rest stay pending and are
  never auto-linked. The cap is adjustable.
- **T6: (c).** The type hint becomes a logged flag only; it no longer raises the threshold. It fired on 24.8% of
  Developments at a type precision of 0.182 and would have moved 21.1% of PROBABLE Developments. Threshold triggers are
  now T1-T5 plus T7.
- **Still open (impact review section 7):**
  - a name for the new record ("Occurrence" collides with P7 at `development_segmentation.py:119`);
  - Storyline stored or only a view;
  - how T3 counts a toll;
  - an office-holder registry for T2;
  - whether the 29 two-origin CONFIRMED cases fall under the three-lineage rule;
  - versions written on change only;
  - an ACLED `event_date` field.

---

## Owner ruling, 2026-12-13 (fifth round): defaults for the impact-review open questions

The owner said: "go with recommended defaults". The full table is in RESCOPE-20261213-v2.md, section 7, "Defaults for
the remaining open questions". Summary:
- the new record is named `Episode`;
- Episode roles and places are derived from its items;
- Storyline is a view over confirmed follow-up edges;
- T3 = maximum attributed stated toll per Episode, never summed;
- the T2 registry is the existing `represents` map plus institutions;
- the 29 two-origin CONFIRMED Developments fall under the three-lineage rule when a trigger fires;
- version rows are written only on change of value, and rank is not versioned;
- ACLED `event_date` moves to event time first;
- the 71 legacy shared items get no backfill;
- the judge step is hosted laptop-side, with a 127.0.0.1 review page and no model or keys on the VM.

Still later: numeric linker bars (after the candidate-recall run) and more T1 central banks.

---

## Owner ruling, 2026-12-14: link candidate rule (b)

- The strict candidate rule is replaced. Candidates now need >= 1 shared non-hub PERSON/ORG principal within 30 days.
- qwen3:4b (P1, laptop batch) filters them first, and the owner reviews only the links P1 proposes, capped at 20 a day.
  P1 DIFFERENT outputs stay pending.
- Evidence (development only): strict-rule recall 0.063. On loose candidates, P1 got FOLLOW_UP 7/8 correct with 1/45
  false links; P0 cue rules got 2/9 correct with 7/45 false links. `eval/proto-linker` `5f780a7`.
- The lanes prototype (`eval/proto-lanes` `ab689b8`): the AWAITING step got 21/25; MAIN vs NOTABLE is not separable by
  L0 or L1, so it stays an owner judgment.
- Next: a P1 proposals-per-day load check on a snapshot copy, then freeze P1 before its one-time acceptance test.

---

## Owner ruling, 2026-12-14: P1 acceptance pass marks (set before the one-time test)

- The bars were set before any acceptance read. False-link rate on gold DIFFERENT pairs must be <= 0.05, and FOLLOW_UP
  proposal precision must be >= 0.70 (both point estimates).
- The gate covers all acceptance links cases combined, with CANNOT_TELL excluded. Owner-first and agent-draft cases are
  reported separately.
- SAME_EPISODE and RECURRING precision, missed links, pending rate and candidate recall are reported but not gated.
  A bar with a zero denominator is INCONCLUSIVE.
- Load check (`caa2172`): the median is 25.5 candidates a day and P1 proposes about 1 link a day, so the cap of 20 is
  never reached. Compute is 0.18-0.57 h a day on the laptop.

---

## Result, 2026-12-14: P1 one-time acceptance test, OVERALL FAIL

`eval/proto-linker`: bars `1b3c5f6`, freeze `e3c01ed`, results `ce33f46`. 59 acceptance pairs, 42 candidates, one run,
no resumes.

- **Bar 1, false links on DIFFERENT:** combined 1/53 (0.019) PASS. Owner-first 1/18 (0.056) FAIL. The two bases
  contradict each other, and the difference is a single case, LK032.
- **Bar 2, FOLLOW_UP precision:** 1/2 (0.50) FAIL on every basis. The denominator is only 2.
- **Reported:** SAME_EPISODE 3/3; missed links 2/6; candidate recall 6/6.
- The acceptance half is now used and cannot be reused for P1.

## Owner ruling, 2026-12-14: P1 after the failed acceptance test

- **(a)** P1 stays as a review-only proposer. Every proposal is confirmed by the owner (O8 B), and there is no automatic
  confirmation.
- **(c)** Build a new frozen set with more positive cases, so that a future test of the FOLLOW_UP precision bar has
  enough proposals to judge. The P1 freeze (`e3c01ed`) and the bars (`1b3c5f6`) stay unchanged. Pairs already used in
  replay-v1 are excluded.

## Result, 2026-12-18: P1 one-time score on replay-v2, bar 2 FAIL

`eval/rescope-replay-v2`: labels frozen in `f704f70` (amendment A1, main-story rule).

- **Gate, bar 2 (FOLLOW_UP precision):** 18/27 = 0.667, Wilson 95% CI 0.48–0.81. **FAIL** on both bases.
- **What the 9 wrong FOLLOW_UPs really were:** SAME_EPISODE 4, DIFFERENT 4, RECURRING 1.
- **Reported, not gated:**
  - Any-link precision: 50/54. This measure was not pre-registered.
  - SAME_EPISODE precision: 15/26. All 11 errors are really FOLLOW_UP.
  - Bar 1: 4/70 in the sample, about 0.026 when weighted to the pool.
  - Missed links in S2: 4/57.
  - S3 controls: 15/15 DIFFERENT.
- **Reading:** P1 separates "linked" from "not linked" well. Its errors are mostly in choosing between FOLLOW_UP and
  SAME_EPISODE.
- **Policy:** P1 stays review-only (O8 B), and nothing is confirmed automatically.

## Decision, 2026-12-19: P1 next step, option (a)

Owner chose (a) after the replay-v2 bar 2 FAIL.

- **P1 output changes to binary:** "linked" or "not linked". P1's link type (SAME_EPISODE / FOLLOW_UP / RECURRING) is
  no longer shown as a proposal; the owner assigns the type during review.
- **Still review-only (O8 B).** No automatic confirmation.
- **Not yet claimable:** the 50/54 any-link precision was not pre-registered. Before anyone relies on binary P1, a new
  frozen set on a fresher production copy must pre-register and test "linked" precision once.
- **Rejected for now:** (b) keep typed P1, (c) prompt rework (needs a third frozen set and a fresher pool),
  (d) drop P1.
- **Blocked until that test:** step 4 linker design; automatic confirmation stays off.

## Decision, 2026-12-19: fusion redesign, first owner rulings

The old fusion engine marks a 1-hour global bucket as a pattern when source types co-occur anywhere, with fixed
confidence weights. On the VM, "Conflict Escalation" matches almost every hour. Redesign rulings:

- **D1 purpose:** corroborate stories. Non-news records are attached to a Development as evidence.
- **D2 unit:** evidence attaches to a Development. Developments get typed links (implements, reaction_to,
  contradicts) so an earlier policy statement can be re-read when a later event happens, and a new link can move a
  past Development into or across a Situation. Restarts the paused relations work, narrowed to the focus below.
- **Focus domains:** policy and its implementation, defense contracts, military conflict.
- **Focus actors:** EU, Eurozone, US, Japan, Canada, Mexico, Venezuela, China, Russia, North and South Korea,
  Taiwan, Ukraine.
- **D3 output:** evidence list. A score may be shown only when a page loads, with drill-down; never stored.
- **D4 sources:** add official policy texts, defense contracts, military open data and civil-aviation advisories.
  Map: `docs/fusion/SOURCES-MAP.md`.
- **Aviation scope:** airspace closures and conflict-zone advisories only; no live transponder tracking.
- **D7 alerting:** annotate only; no fusion alerts until validation (D8) passes.
- **Open:** D5 attachment rule, D6 absences as findings, D8 validation. They need read-only VM counts first.
- **Merges:** feat/collector-scope, fix/scope-followups and chore/vm-era-cleanup go to main only after C2 passes.

## Decision, 2026-12-19: DoD contract awards, sources

- **Test fetches:** war.gov contracts RSS answers 200 (links only). The daily contract pages answer 403 (Akamai)
  from the laptop, from the VM and in the owner's saved copies. USAspending API answers 200 from both, without a
  key.
- **Same-day awards:** from Defense News and Breaking Defense, already collected. No scraping of war.gov pages.
- **Structured awards:** USAspending collector on `feat/dod-contracts` (A+B reduced to B). About 90 days late for
  DoD, so it serves history and trends, not same-day corroboration. Off by default.
- **Follow-up candidate:** extract award fields (vendor, value, programme, buyer country) from the Defense News /
  Breaking Defense items, so same-day awards become structured evidence too.

## Decision, 2026-12-19: same-day award extractor

- Rules-based. Award verbs are allowed as an explicit exception to the 11-11 "no keyword lists" charter, which
  stays in force for the topic and event-location models.
- Output computed at view time; no schema change.
- Event types: award, framework or multi-year deal, sale approval, purchase decision.
- Input: title and feed summary of Defense News and Breaking Defense items.
- Validation: frozen blind set on `eval/award-extractor-gold` (all money+award candidates plus 30 seeded
  non-candidates), owner labels. Pass marks pre-registered: event precision ≥ 0.90; value exact ≥ 0.90.
  The extractor is built only after the labels are frozen, and scored once.

## Owner ruling, 2026-12-22: binary P1 test (replay-v3) pass marks, set before any run

- **Snapshot:** VM `deploy-20261222/backup-final-20261222-115107.db` (final pre-switch backup, sha256 prefix `87609208`).
- **Bar A, "linked" precision:** share of P1 "linked" proposals (any of SAME_EPISODE / FOLLOW_UP / RECURRING) that the
  owner labels as any link, CANNOT_TELL excluded, point estimate, **>= 0.90**. Wilson 95% CI reported.
  Caveat on record: replay-v2's post-hoc any-link 50/54 = 0.93 was seen before this bar was set.
- **Bar 1 carries over:** false links on owner-DIFFERENT pairs <= 0.05.
- **Minimum size:** >= 40 P1 "linked" proposals in the pool before freezing; if short, no freeze and no test.
- Frozen P1 (`e3c01ed`) unchanged; its type output is ignored (binary reading). Developments used in replay-v1,
  replay-v2, the acceptance test and the load check are excluded. Labels blind, owner only. One run, one score.

## Result and owner ruling, 2026-12-22: replay-v3 size check failed; later snapshot

- `eval/rescope-replay-v3` (`80eb8e7` pool before run, `d71f626` ledger): pool 228 fresh pairs (410 before
  exclusions), one frozen P1 run, P1-linked 38 < 40. **Not frozen, nothing sampled, labelled or scored.**
- **Ruling:** rebuild on a later production snapshot (~2026-12-29), same rules and exclusions, one new P1 run on the
  new pool. The 40 minimum and Bar A (>= 0.90) stay. Nothing was labelled, so the 12-22 run does not contaminate it.
- **Bar 1 estimator (fixed before labels):** pool-weighted (each stratum weighted back to its pool size) gates; the
  plain sample rate is reported alongside.
