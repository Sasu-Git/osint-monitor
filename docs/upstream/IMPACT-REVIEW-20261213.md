# Schema and data impact review of re-scope v2 (read-only, 2026-12-13)

**Status: descriptive review. It lists what the decided design (O1-O9, `RESCOPE-20261213-v2.md` section 7) would touch. No schema change, migration, code change or threshold is proposed or approved here.** Entity lists in sections 2-6 are the minimum the decisions imply, not a design.

Worktree `osint-monitor-rescope`, branch `design/upstream-representation`, base HEAD `482603a`.

## 0. Method and inputs

- Snapshot: `data/eval/upstream-gold-20261123/gold-snap.db`, sha256 verified before use: `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c` (match).
- Copied with the SQLite backup API into a scratch directory; only the copy was opened, read-only (`mode=ro`). The copy's own hash differs from the source (backup rewrites pages); that is expected and not a mismatch.
- Snapshot window: items fetched 2026-09-25 to 2026-11-23 (about 57 days); `schema_meta.schema_version` = 6 (head m006). 58,834 items, 2,180 events (Developments), 63,353 claims, 21,565 `event_items` rows, 11,963 pipeline runs (runs recorded from 2026-10-05, 47 days). The snapshot is the VM database; it holds no ACLED items (0 rows from source `ACLED`).
- Terms: "Development" = a row in `events`. "Proxy" = a count from a simple documented rule, not a measurement of the design's real rule.
- Python: main-checkout venv, `HF_HUB_OFFLINE=1`, `PYTHONPATH` = this worktree. Scripts live in the scratch directory `...\scratchpad\impact\` (not committed, per the brief's one-file rule). Their sha256 prefixes (first 16 hex): `q1.py dd7b43da293d3e9f`, `q3.py 087cc17cb4795d1d`, `q4.py f7b1bf5e14ff1709`, `q5.py aad2039b4eca33d3`, `q6.py 6cd3824fdf2523be`, `q7.py 0f4bc90cce4bda09`, `q8.py dce7810d8669f182`, `lh.py 4e5e641517ffabc4`. Every query or rule is stated in the text, so each number can be re-derived.
- Not opened: `evaluations/relations/holdout/`, `evaluations/identity/holdout-xlang/`, any acceptance-split note. The long-horizon files read were `split.json`, `key.json`, `labels.yaml`, `label-history.jsonl` from `eval/long-horizon-identity` (`e1392f2`), filtered to development-split cases; no acceptance label was used for any number.

## 1. Occurrence records (O3 b)

### 1.1 Facts: what would reference an Occurrence

| Layer | Today | Would reference or be referenced by an Occurrence |
|---|---|---|
| Source items | `raw_items` (`core/database.py:48`) | Occurrence to items, many-to-many (the item may sit in a legacy Development and an Occurrence) |
| Legacy grouping | `events` (`database.py:160`), `event_items` (`database.py:233`, UNIQUE(event_id, item_id) since m003) | optional parent pointer Occurrence to `events.id`; `event_items` stays untouched |
| Claims | `claims` (`database.py:274`), `event_id` nullable | claims attach to items; an Occurrence-level claim view would be derived from its items |
| Entities | `event_entities` (`database.py:254`), `item_entities` (`database.py:115`) | Occurrence-level actors/places would be derived from items, or stored afresh (open) |
| Hierarchy above | `situations` (`database.py:139`), `events.situation_id` | "Storyline" has no table today; Situation is the only level above Development. 400 of 2,180 Developments (18.3%) carry a `situation_id`; 35 situations |
| Pipeline | clustering `processors/clustering.py:461` creates `Event` rows; `development_identity.py` grows them | a new stage would have to create Occurrences; today no stage splits a Development |

Observation: the code already uses the word "occurrence" for something else. `development_segmentation.py:119` defines `occurrence_evidence` / `OccurrenceMatchConfig` ("Owner rule P7": evidence that two headlines describe one occurrence). A new `Occurrence` record collides with that name.

### 1.2 Facts: read paths that stay legacy (O3: "existing read paths remain")

- `osint_monitor/api/development_views.py` (135 lines): `today()` at `:97` (filters `source_count >= MIN_INDEPENDENT_SOURCES` at `:113`, `MIN_INDEPENDENT_SOURCES = 2` at `:29`; `awaiting_corroboration` is only a count at `:114`), `development_page()` at `:127`, `_card()` at `:86`.
- `osint_monitor/api/situation_views.py` (260 lines): `development_view()` at `:197` (joins `EventItem` to `RawItem` at `:206`; builds provenance at `:211`), `list_situations()` at `:153`, `situation_detail()` at `:246`.
- HTML routes `osint_monitor/api/pages.py`: `today_page` `:93`, `development_detail_page` `:106`, `situations_page` `:120`, `situation_detail_page` `:130`.
- JSON routes: `api/routes/events.py:37` (`list_events`) and `:82` (`get_event`, reads `EventItem` at `:91`); `api/routes/situations.py:13`, `:22`.
- The 5 templates in `web/templates/`: `today.html` (includes `_today_results.html` at `:42`), `_today_results.html`, `development_detail.html` (reads `page.card.development` at `:9`), `situations.html`, `situation_detail.html`. All extend `shell.html` and import `_ui.html`.
- Other readers of `Event`/`EventItem` (33 modules outside `benchmark/`), among them `analysis/briefing.py`, `analysis/ach.py`, `analysis/graph.py`, `analysis/fusion.py`, `analysis/stix_export.py`, `alerting/engine.py`, `api/routes/search.py`, `api/websocket.py`, `cli.py`, `processors/summaries.py`, `processors/corroboration.py`, `processors/situations/store.py`.

Observation: every legacy path keys on `events.id`. Any "latest meaningful change" read path over Occurrences would be a new path next to these, not a replacement.

### 1.3 Facts: Development size and span on the snapshot copy

Query: `event_items` joined to `raw_items`; span = max minus min of `coalesce(published_at, fetched_at)` over distinct member items.

- Developments: 2,180; none has fewer than 2 items. Distinct item count: 2 items 906; 3-5 682; 6-10 288; 11-25 186; 26-100 93; more than 100 25. Median 3, p90 14, p99 137, max 2,344.
- Span: median 22.7 h, p90 78.3 h, p99 256.2 h, max 1,026.7 h.
- **Span more than 72 h: 254 of 2,180 (11.7%). Span more than 7 d: 49 (2.2%).** More than 14 d: 15.
- By size (more than 72 h): 2 items 0 of 906; 3-5: 14 of 682; 6-10: 50 of 288; 11-25: 90 of 186; 26+: 100 of 118. Among Developments with at least 10 items: 202 of 342 (59.1%) exceed 72 h; 48 of 342 (14.0%) exceed 7 d.
- Same result using `fetched_at` only: more than 72 h 246, more than 7 d 48.
- 71 items sit in more than one Development (the legacy rows named in O3); no `(event_id, item_id)` duplicates remain.
- Proxy limits: the window is 57 days, so a span above 7 d is bounded by it; a long gap in the middle of a span is not seen; `published_at` of 90 items lies more than 1 day after `fetched_at`.
- Observation: span is a weak proxy for multi-occurrence. A Development can hold several occurrences within hours, and a 5-day continuous story is one occurrence. The 11.7% is a floor on a time-based reading only.

### 1.4 Facts: share of long-horizon Developments with at least one not-same pair (development split only)

Method: `lh.py` reads `key.json`, `split.json`, `labels.yaml`, `label-history.jsonl` via `git show eval/long-horizon-identity:...`; drops CANNOT_TELL as the scorer does; a Development counts if any of its scored pairs has a label outside the same set. Strict: same = SAME_EPISODE. Sensitivity: same = SAME_EPISODE plus FOLLOW_UP_SAME_STORYLINE. Primary basis is the first blind answer; the final answers are the same on this half.

| Set | Cases scored | Developments | Strict not-same | Sensitivity not-same |
|---|---|---|---|---|
| All 157 cases (reproduces the known figure), first answer | 152 | 102 | 70 (68.6%) | 32 (31.4%) |
| All, final labels | 152 | 102 | 69 (67.6%) | 31 (30.4%) |
| **Development split, first answer and final** | **74** | **51** | **33 (64.7%)** | **17 (33.3%)** |

Development-split label counts: SAME_EPISODE 21, FOLLOW_UP_SAME_STORYLINE 30, DIFFERENT 20, RECURRING_SEPARATE_OCCURRENCE 3. No CANNOT_TELL in this half.

Observations: the sample is stratified, not a population draw. 20 of the 74 development cases come from `E_CHAIN_FAILURE`, a stratum built to find multi-day chains, so 64.7% cannot be read as the share of all Developments. Compare with 11.7% of Developments spanning more than 72 h in 1.3: the two are different populations and different definitions.

## 2. Relationship edges and pending (O4, O8, O9)

### 2.1 Minimal entities the decisions imply (not a design)

| Entity | Minimum content implied | Source decision |
|---|---|---|
| Edge | two endpoints (Occurrence or Development), edge type (`SAME_EPISODE`, `FOLLOW_UP_SAME_STORYLINE`, `RECURRING_SEPARATE_OCCURRENCE`), state (confirmed or reversed), current-version pointer | O4, O9 |
| Candidate | endpoint pair, which mechanical cue proposed it (cue phrase, entity anchor, scheduled-event frame, cited source), attached passages with item ids, generator version, created time. No edge exists while a candidate is pending. | O4, section 2.2 of v2 |
| Verdict | candidate or edge id, label (five evaluation labels, plus reversal), who, when, passage ids relied on, append-only, first answer kept | O8 |
| Version row | one per version of an edge, claim or assessment, with `supersedes` pointing to the prior row | O9 |

Observation: "pending" is the absence of an edge plus an open candidate; it is not a sixth label, which keeps the five-label set closed.

### 2.2 Proxy: candidate pairs per day

Rule: candidate = pair of Developments that share an entity anchor and whose `first_reported_at` differ by 30 days or less. Anchor variants use `event_entities` rows. Count per day is attributed to the day of the newer Development; averaged over the 30 snapshot days that have a full 30-day lookback (Oct 25 to Nov 23). All numbers are proxies.

| Anchor | Pairs in window | Candidates per day (full-lookback days) |
|---|---|---|
| V1: at least one shared principal entity (`is_principal = 1`) | 37,475 | **851** |
| V1 excluding hub entities in more than 50 Developments | 8,415 | 206 |
| V2: at least 2 shared principal entities | 5,601 | **120** |
| V3: shared principal PERSON, ORG or NORP | 8,889 | 180 |
| V3 excluding hubs | 2,762 | 65 |
| V4: any non-location entity (hub cut at 200 Developments) | 106,017 | 2,671 |

Facts and limits:
- 1,605 of 2,180 Developments have at least one principal; 2,180 have some entity row.
- Entity ids are not canonicalised across spellings ("America" 267 Developments, "Russia" 146, "Trump" 123 and "Donald Trump" 71 are separate ids), so the proxy undercounts shared anchors and the hubs are fragmented.
- V1 pairs where both Developments share a `situation_id`: 1,869 of 37,475; one side unassigned: 32,206.
- The proxy uses entity co-occurrence only. Section 2.2 of v2 says a shared actor is not linking evidence, so these are the pool from which cue-phrase and passage evidence would have to select; none of these pairs is a link.
- Observation for O8: with the owner confirming every proposal, 65 to 851 candidates per day is the range the owner's review capacity would face before any mechanical filtering. The proxy cannot say how many survive passage attachment.

## 3. Lineage (O1)

Facts:
- `claims` (`database.py:274`): `item_id`, nullable `event_id`, subject/verb/object, `claim_text`, `claim_type`, `source_name`, `confidence`, `stance_vs_consensus`, `created_at`. There is no origin, lineage or independence-basis column.
- Claims are created in `processors/stance.py:364`. Event-level origins are computed at read time by `ProvenanceResolver.resolve` (`processors/provenance/resolve.py:110`) from `EvidenceItem`s built in `provenance/context.py:58`, and never stored. Event-level confidence stores only the result (`events.source_count`, `confidence_class`, set at `pipeline.py:596-600`).
- Claim-level corroboration groups by outlet name (`processors/corroboration.py:418-452`), the gap that O1 names.
- Volume, snapshot: 63,353 claims over 57 days, **1,111 per day** (min 151, max 2,373, last 7 days 1,310). 37,808 of 58,834 items (64.3%) have at least one claim; 1.68 claims per claimed item. Claim types: assertion 61,593, accusation 899, threat 351, confirmation 278, denial 232.
- Only 22,734 of 63,353 claims (35.9%) have an `event_id`.
- `stance_vs_consensus` is NULL on all 63,353 rows.

What would attach: a per-claim lineage record (claim id, supporting item id, origin, independence basis in {`wire_copy`, `press_release`, `official_record`, `own_reporting`}, headline-copy flag) and a per-claim and per-event count of lineages. The independence basis has no existing home: `provenance.yaml` has source roles (`wire`, `primary_official`, `independent_reporting`, `specialist_reporting`, `osint`, `analysis`, `social`) and origins, which overlap with but do not equal the four O1 values. `GDELT` is `role: unknown` (`provenance.yaml`, sources block), the aggregator whose headline copies O1 targets; GDELT is the largest source in long-span Developments (4,763 of the items in more than 72 h Developments).

Restated from `DECISIONS.md` (not re-measured): 9 of 937 CONFIRMED events (1.0%) become PROBABLE; 40 of 533 outlet-confirmed claim groups (7.5%) fail on lineages; proxy precision 11 of 14.

## 4. Event time (O2)

### 4.1 Facts: fields that would be added

Today: `events.first_reported_at` is the row creation time (`database.py:167`, set to `datetime.utcnow()` at `clustering.py:461`); `events.earliest_published_at` is the minimum `published_at` of member items (`clustering.py:509`, backfilled in `migrations.py:104`); `raw_items.published_at` and `fetched_at` exist; there is no event-time field. `RankingInput.occurred_at` is set from `event.first_reported_at` (`processors/development.py:138`), i.e. processing time, and the ranker uses it for ordering and age (`ranking/policy.py:103`, `:127-128`, `:222-224`).

Fields the decision implies, per item or Occurrence: event time start and end (an interval), basis (`stated` or `inferred`), the supporting passage with its character span, and the extractor version; report time (stays `published_at` or an "updated" time) and ingestion time (`fetched_at`) kept separately. The `occurred_at` name on `RankingInput` and models (`core/models.py:458`, `:489`, `:514`; `processors/situations/grouper.py:173`) would have to be re-pointed or renamed.

### 4.2 Facts: every `published_at or fetched_at` fallback site (16 expression sites, 11 files)

| # | File:line | Use |
|---|---|---|
| 1-3 | `analysis/coordination.py:228`, `:260`, `:461` | timestamp for coordination windows |
| 4-5 | `analysis/fusion.py:183`, `:480` | fusion time buckets |
| 6-7 | `analysis/indicators.py:421`, `:568` | temporal weight of an item |
| 8 | `api/situation_views.py:218` | shown as the evidence item's published time |
| 9 | `processors/classification/context.py:33` | ordering items for the classifier |
| 10 | `processors/clustering.py:171` | item time for clustering |
| 11 | `processors/cluster_eval.py:85` | evaluation item time |
| 12 | `processors/development_identity.py:88` | growth decisions |
| 13-14 | `processors/development_segmentation.py:240`, `:279` | segmentation time gaps |
| 15 | `processors/diagnostics.py:35` | diagnostics |
| 16 | `processors/provenance/context.py:58` | evidence item time |

Related sites that are not `or` expressions but have the same effect (the brief's "about 20" is met by adding these four groups): `first_reported_at = utcnow()` at `clustering.py:461` (processing time stands in for event time); `occurred_at=event.first_reported_at` at `development.py:138`; `collectors/rss.py:68` (`fetched_at or utcnow()`); and **26 collector sites in 8 files that stamp `published_at = datetime.utcnow()/now()`** (`adsb.py`, `adsb_tracks.py`, `ais.py`, `finance_bridge.py`, `financial.py`, `infrastructure.py`, `sigint.py`, `spectrum.py`). For those sensor and bridge items "published" equals ingestion.

### 4.3 Fact: the ACLED conflation

`collectors/structured.py:183-197` parses ACLED's `event_date` (the date of the event) and writes it to `RawItemModel.published_at`. For ACLED the report-time field therefore holds event time, while for every other source it holds report time. The snapshot holds 0 ACLED items, so the effect on the data cannot be measured here.

### 4.4 Proxy: explicit event date in the first 400 characters (50-item en/es/it sample)

Method: pool = items in at least one Development, source type `rss`, title present, content at least 50 characters: 14,006 items. Language by the code's own `item_language` (`language.py:305`): en 8,152, es 3,873, it 1,981 (items outside these three are not in the pool). `random.seed(20261213)`; 17 en, 17 es, 16 it. Text = title plus first 400 characters of content. Item ids: 14195, 17572, 14328, 50064, 26150, 50307, 23810, 29309, 42337, 23452, 49821, 50125, 29407, 48894, 4548, 703, 17102, 14803, 20164, 45172, 31447, 8401, 5163, 2623, 5278, 52687, 7769, 41724, 37844, 54846, 52494, 44038, 14807, 21777, 54443, 27319, 4399, 16621, 42078, 32214, 6358, 9300, 2598, 29004, 46861, 30144, 44676, 38559, 23832, 6645.

Rules (case-insensitive): ABSOLUTE = ISO date `20dd-dd-dd`; `d/d/yyyy` or `d.d.yy` forms; month name (en, es, it, full or abbreviated) followed by a day; day followed by `(de|of)? month`. RELATIVE = weekday names or today/yesterday/tonight/last night/this morning words in en, es, it (`hoy`, `ayer`, `anoche`, `ieri`, `oggi`, `stanotte` and similar). RELATIVE alone is not an explicit date; it only anchors to the report date.

| Language | n | Absolute date | Absolute or relative cue |
|---|---|---|---|
| en | 17 | 0 (0%) | 7 (41%) |
| es | 17 | 3 (18%) | 12 (71%) |
| it | 16 | 1 (6%) | 4 (25%) |
| **all** | **50** | **4 (8%)** | **23 (46%)** |

Title only: 1 of 50 has an absolute date. Limits: n = 50 gives a wide interval (4 of 50 spans roughly 3% to 19%); the regex does not check whether the date is the event date, the publication date, or a quoted past date (not hand-checked); the median RSS content is about 809 characters, so most items give the extractor a snippet, not a full article; no date-pointing phrases like "last week" or "on the 5th" were counted. Observation: if the O2 "stated time first" rule is applied to these fields, most items would fall to the flagged inferred interval, anchored on a weekday or on the report date.

## 5. Triggers T1-T7 (O7)

### 5.1 Facts: what each trigger would attach to

| Trigger | Existing config or code to read from | Gap |
|---|---|---|
| T1 named institution decision | `config/institutions.yaml`: Federal Reserve (`:65`), European Central Bank (`:39`), International Monetary Fund (`:50`), World Bank (`:51`) all exist as entities with aliases in en/es/it. `provenance.yaml` marks ECB Press, Federal Reserve Press, Federal Reserve Speeches as `primary_official`. | "Decision" has no field; routine releases and speeches come from the same feeds |
| T2 change of government or leader | `config/actors.yaml` `represents` (person or body to state) and `demonyms`; `development_types.yaml` has `election`, `appointment`, `resignation` | No leader-by-office registry; `represents` maps names to states only, so "head of state or government" cannot be tested |
| T3 deaths >= 25 | none in any of the four files. ACLED's `Fatalities:` string is inside item content (`structured.py:178-181`) | needs number extraction and a rule for counting toll across items |
| T4 interstate military escalation | `development_types.yaml` (`military_action`, `deployment`); `event_entities.actor_role` in {actor, target}; state list from `actors.yaml` (`represents` and `demonyms` values) | state membership of GPE/NORP entities is implicit |
| T5 budget or economic policy | `development_types.yaml` (`economic_action`, `policy_change`, `sanctions`); T1 list | no "national budget" notion |
| T6 type hint, raise only | `development_types.yaml` keys; stored `events.event_type` | the stored type has precision 0.182 at coverage 0.423 (`DECISIONS.md`, 2026-12-13); 1,014 of 2,180 Developments (46.5%) are `unknown` |
| T7 credible dispute | `provenance.yaml` (origins, roles); `ProvenanceFlag.DENIED` and `DISPUTED` in `provenance/confidence.py`; verb-based flag in `corroboration.py:322-341` | O7 says the verb-based flag is not T7; needs proposition matching |
| Log of fired triggers | none; all triggers are per claim per O7 | new record (section 2.1 style) |

### 5.2 Proxy: Developments where each trigger would fire (snapshot, 2,180 Developments)

Texts: title of every member item plus the Development summary (headline rules); T3 also applied to content (first 600 characters per item). Regexes:
- T1: institution name (`Federal Reserve|FOMC|Fed|ECB|European Central Bank|World Bank|IMF|International Monetary Fund`, case-sensitive short forms) AND a decision cue word (`rate(s)|interest|cut|raise|hike|hold|decid*|decision|announce*|approve*|loan|lend*|bailout|forecast|policy`) in one headline.
- T2: action word (`resign*|steps down|ousted|sworn in|appoint*|elected|wins|won|election result*|dissolves|coup`) AND office word (`prime minister|president|chancellor|premier|leader|government|cabinet|election|presidency|parliament`) in one headline.
- T3: number followed by `killed|dead|died|deaths` (up to 2 words between) or `killing|kills|killed|death toll ... N|deaths of|at least N`; number at least 25; years 1990-2035 ignored; ACLED `Fatalities: N` included. Two variants: T3 headline only, T3 headline plus content.
- T4: Development type in {military_action, deployment} AND at least 2 distinct state-listed entities (GPE or NORP) among event entities with `actor_role` actor or target.
- T5: budget with pass/approve/reject/vote/adopt within 40 characters, or tariff/sanction with impose/announce/raise/new within 40 characters.
- T6: stored `event_type` in the O7 hint set.

| Trigger | Developments firing | Note |
|---|---|---|
| T1 | 7 | 28 if the decision cue is dropped; 6 Developments contain an item from the ECB or Fed feeds |
| T2 | 41 | |
| T3, headline only | 42 | |
| T3, headline plus content | 73 | 135 Developments carry any death-count match; 114 have 10 or more, 45 have 100 or more |
| T4 | 23 | |
| T5 | 23 | |
| T6 | 541 (24.8%) | |
| T7 | not computed | no rule exists; for context, `has_contradictions` = 1 on 19 Developments and `confidence_class = disputed` on 6, neither is T7 |

Union T1-T4 with T3 headline only: 107; T1-T5 with T3 headline plus content: 152; T1-T6: 595.

Reading hits by hand (the reviewer read the summaries of all T3, T4, T2 and T1 hits; this is an unblinded reviewer read, not a precision measurement): the proxies over-fire. T3 hits include "Kenya pastor accused of ordering parents to starve children faces verdict", "Ukraine repatriates 252 bodies", "Six Ukrainian energy sites hit", "Kenya discharges last Ebola patient"; a small minority of the 42 show a stated toll of 25 or more in the summary. T4 hits include West Bank settler attacks, where the agent is not a state. T2 hits include "Iowa Wins Big Under President Trump" and Michigan primary news. A few T1 hits are genuine (Fed rate hold, IMF tranche for Ukraine); some are not decisions (a think-tank report, a US inflation story). Treat 7, 42, 41, 23 as upper-bound counts of regex matches. A usable T3 or T2 needs a validated rule, which is what the O7 hand-check of 20 triggered and 20 untriggered claims is for.

### 5.3 Proxy: main-lane starvation

Today `source_count` is independent origins (set at `pipeline.py:596`). The Today lane requires at least 2 (`development_views.py:113`). On the snapshot:
- `confidence_class = probable`: 1,227, all with exactly 2 origins (2,180 Developments in all: confirmed 937, probable 1,227, disputed 6, possible 10).
- Developments with at least 2 origins: 2,168 (the Today lane pool at an unbounded window).
- CONFIRMED with exactly 2 origins (the "primary official plus one reliable origin" path in `confidence.py`): 29.

If a fired trigger raised the threshold to 3 and those Developments went to "awaiting corroboration":

| Trigger set | PROBABLE-2 moved | Share of 1,227 | CONFIRMED-2 moved (of 29) |
|---|---|---|---|
| T1, T2, T3 headline only, T4 | 27 | **2.2%** | not computed |
| T1-T5, T3 including content (widest hard-trigger set) | 46 | 3.7% | 2 (6.9%) |
| T6 type hint alone | 259 | **21.1%** | 6 |
| T1-T6 | 280 | 22.8% | 8 (27.6%) |
| T6 adds beyond T1-T5 | 234 | 19.1% | |

Observation: the hard triggers T1-T5 move at most about 4% of PROBABLE Developments in this window; T6 alone moves about 21%, because the type hint fires on 24.8% of Developments with a classifier whose stored-type precision is 0.182. How T6 behaves is the main lever on main-lane starvation. Under O7 the T6 raise is allowed; its volume on real data is a question for the owner (section 7).

Events with 3 or more origins that would fire a trigger are unchanged (for instance 51 of the 73 widest T3 hits already have 3 or more origins). Triggers matter only for 2-origin Developments.

## 6. Version storage (O9)

Facts on current write behavior:
- Claims: no update path was found other than `event_id` back-fill (`clustering.py:515-521`); `stance_vs_consensus` is NULL on every row, so claim state is effectively write-once today.
- Assessment fields on `events` (`source_count`, `admiralty_rating`, `corroboration_level`, `has_contradictions`, `confidence_class`: `pipeline.py:596-600`; `rank_score`, `rank_reasons`, `ranked_at`; `summary_*`; classification fields) are overwritten. In `pipeline.py:586-606` corroboration scores all events on every run (`session.query(Event).all()`).
- Runs: 11,963 pipeline runs over 47 recorded days; corroboration and ranking stages ran 4,212 times (hot 849, warm 3,156, cold 207) = **about 89.6 passes per day**; 4,212 of 11,963 runs had new items.
- Links: `event_items` membership additions (rows with `added_at`): 20,787 over 47 days = **442 per day**, of which 15,949 (339 per day) went to Developments that already existed.
- `alerts.superseded_by_id` (`database.py:311`, the cited pattern): non-null on **0 of 16,507** alert rows in the snapshot. The pattern exists in schema but is unexercised in this data.

Rows-per-day estimates (proxies, upper or lower bound stated):

| Version table | Estimate | Basis |
|---|---|---|
| Claim versions, initial row | about 1,100 per day | one row per new claim (1,111 per day measured) |
| Claim versions, corrections | not estimable | no correction or supersession event exists in the data; any figure would be invented |
| Assessment versions, change-driven | about 380 per day (upper bound) | 38 new Developments per day plus 339 per day membership additions to existing ones; each addition can change origin count, confidence class or rank |
| Assessment versions, every-pass | about 36,000 per day for rank alone; about 195,000 per day if all 2,180 Developments are re-scored each pass | 408 Developments updated in the last 7 days (rank window `development.py:36`) times 89.6 passes; 2,180 times 89.6. This is the cost if every overwrite became a version row; it argues for change-only writes |
| Link versions, initial | up to the candidates reviewed per day | 65 to 851 candidates per day (section 2.2); a verdict row per review |
| Link versions, reversals | not estimable | none exist |

Cumulative scale for orientation: at about 1,100 claim rows per day the table grows about 400,000 rows per year. The snapshot database is 903 MB, of which `trend_snapshots` (4.45 M rows) is the largest table; version rows at the above rates are small beside it.

## 7. Risks, contradictions found, and open questions (not decided here)

### Risks and contradictions (facts or observations)

1. **Name collision**: "Occurrence" already names the P7 rule in `development_segmentation.py:119`.
2. **Processing time as event time**: `first_reported_at = utcnow()` (`clustering.py:461`) feeds `occurred_at` for ranking (`development.py:138`). The spec's O2 says this must not be read as event time; today it is.
3. **ACLED**: `published_at` holds event time for ACLED only (`structured.py:183-197`); 0 ACLED items are in the snapshot, so a fix cannot be checked here.
4. **Fallback spread**: 16 `published_at or fetched_at` expressions plus 26 collector sites stamping `published_at` with now; separating report time from ingestion time touches clustering, segmentation, identity, provenance, fusion, indicators and the UI.
5. **Stated dates are scarce in snippets**: 4 of 50 items (8%) carry an absolute date in the first 400 characters (proxy). Most event times would be flagged inferred intervals.
6. **Trigger proxies over-fire**: T1 to T5 regexes include clearly irrelevant hits; counts are upper bounds. T6 fires on 24.8% of Developments against a type precision of 0.182.
7. **No trigger log, no office registry, no independence-basis field, no claim-level lineage** exist; the claim-level corroboration still counts outlets (`corroboration.py:418-452`).
8. **O3 and the 69% statistic**: the development-split share with at least one not-same pair is 64.7% strict, 33.3% sensitivity, in a stratified sample; the 2,180 Developments differ in population. 254 Developments (11.7%) span more than 72 h.
9. **Review load under O8**: candidates per day range 65 to 851 depending on the anchor; the owner confirms every link.
10. **Candidate pool quality**: entity ids are not canonicalised ("America", "Trump", "Donald Trump" separate), so entity-anchor candidate counts are unstable under canonicalisation.
11. **Claim coverage**: only 35.9% of claims carry `event_id`; `stance_vs_consensus` is unused. A per-claim trigger and lineage design starts from claims not attached to any Development.
12. **Unexercised supersession pattern**: `alerts.superseded_by_id` is null on all 16,507 rows; O9 cites it as the model, so it has no operating precedent in the data.
13. **Today lane definition**: `MIN_INDEPENDENT_SOURCES = 2` is hard-coded (`development_views.py:29`) and "awaiting corroboration" is only a count (`:114`), not a list; the lane described in v2 section 2.3 does not exist as a read path.
14. **Every-pass rewrites**: corroboration re-scores every Development on every run (89.6 passes per day), so versioning without a change test would write on the order of 10^5 rows per day.
15. **Snapshot limits**: 57-day window (bounds "more than 7 days" and 30-day candidate windows; the first 27 days lack full lookback), VM data, 0 ACLED, 0 briefings.

### Open questions for the owner

1. Name for the new record, given the existing P7 "occurrence" rule.
2. Does an Occurrence get its own entity and place roles, or derive them from items?
3. Is the Storyline a stored level (edge cluster, table) or only a view over confirmed edges?
4. Which anchor defines a candidate pair for review (principal entity, two shared principals, hub-filtered)? The proxy spread is 65 to 851 per day.
5. Review capacity per day for the owner; does a candidate need a pre-filter before it reaches the owner?
6. Is T6 allowed to raise the threshold on the stored type given 24.8% fire rate and 0.182 type precision, or must it be gated on a precision or confidence band first?
7. How is T3 counted: per item, per Development, or by a stated cumulative toll; and which source counts a toll (outlet, official, ACLED)?
8. What is the "actor registry" for T2: a new office-holder list, or the existing `represents` map?
9. Are confirmed 2-origin "primary official plus one reliable" Developments (29 in the snapshot) subject to the 3-lineage trigger rule?
10. Versioning: write a version row only on a change of value, or on every pass? Which fields count as an "assessment"?
11. Should ACLED `event_date` move to a separate event-time field before any other O2 work, since it is the one existing event-time value?
12. Should the 71 items shared by 2 or more legacy Developments be given Occurrence parents once, or left to the first Occurrence that references them?
13. Hosting for the judge step remains open (v2 section 7, later rulings).
