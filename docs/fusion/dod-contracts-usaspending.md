# DoD contract awards from USAspending.gov

Collector: `osint_monitor/collectors/contracts.py` (`USAspendingDoDCollector`), config `contracts:` in
`config/sources.yaml` (off by default), source type and fusion modality `contracts`, cold tier.
Probed 2026-12-19 against the public API (no key), read-only.

## What the collector does

- Search: `POST /api/v2/search/spending_by_award/`, filters awarding toptier agency Department of Defense,
  `award_type_codes` A/B/C/D, `award_amounts` lower bound 7.5M, `time_period` with `date_type: new_awards_only`,
  sorted ascending by `Base Obligation Date`, 100 per page, hard cap 10 pages, 30 s timeout.
- Detail: `GET /api/v2/awards/<generated_internal_id>/` per award not yet evaluated (cap 300 per run), for
  `latest_transaction_contract_data.foreign_funding` and place-of-performance names.
- Keep: FMS, or a focus actor named in the description, or place of performance in a focus country.
- One item per award, `external_id` = `generated_internal_id`, `published_at` = base obligation (action) date.
- State file `data/state/usaspending_dod.json`: watermark (latest action date fully evaluated) and the ids
  evaluated inside the overlap. Next window = watermark − 14 days … today. First run: today − 120 days.

## Findings

### Lag

Weekly counts, DoD, A–D, ≥ $7.5M, by `date_type` (probed 2026-12-19):

| week from | new_awards_only | action_date (any transaction) | last_modified_date |
|-----------|----------------:|------------------------------:|-------------------:|
| 2026-08-17 | 78 | 1,030 | 923 |
| 2026-09-07 | 112 | 1,448 | 1,233 |
| 2026-09-14 | 155 | 2,574 | 2,177 |
| 2026-09-21 | 0 | 1 | 238 |
| 2026-10-05 … 2026-12-14 | 0–2 | 0–3 | 85–3,122 |

- Data stops at action date 2026-09-19: **91 days** before the probe. The few later awards (4 up to
  2026-11-05) are USACE (W912DQ…) records not under the DoD delay.
- `Last Modified Date` is the FPDS modification time, not the USAspending publication time: for newly
  published awards it sits near the action date (also ~90 days old). Recent `last_modified_date` counts are
  edits to older records (a 3,122 spike in the week of 2026-11-02 is a reload). A last-modified watermark
  therefore does not find newly published awards any faster than an action-date one, and pulls modifications
  of old awards. The collector uses `new_awards_only` (base obligation date) as its watermark;
  `last_modified_date` is accepted in config.
- No field in either endpoint gives the publication date, so the lag can only be read from the frontier.
- `action_date` matches every award with any transaction in the window: its `Award Amount` is the lifetime
  total, so modifications of decade-old awards (e.g. a 2002 Lockheed award at $9.0B) dominate.

### FMS and country fields

| field | where | use |
|-------|-------|-----|
| `foreign_funding` (`A` = foreign funds FMS, `B` = foreign funds non-FMS, `X` = n/a), `foreign_funding_description` | award detail, `latest_transaction_contract_data` | FMS flag |
| `Description` | search and detail | FMS text ("FMS", "FOREIGN MILITARY SALES"), actor names |
| `Place of Performance Country Code` (ISO alpha-3) | search | focus country |
| `place_of_performance.country_name/city_name` | detail | item text |
| `recipient_location_country_name` | search | item text only |
| `dod_acquisition_program_description` | detail | item text (e.g. P-8A) |

- No FMS or foreign-funding filter exists in the search endpoint, so FMS needs one detail call per award.
- No field names the FMS customer. The description sometimes does ("POLAND F-16", "EGYPT HOS 747-8I",
  "FMS GERMANY CH-47", "MOROCCO F-16"), sometimes only as an FMS case designator ("CASE GY-B-XBT") or not at
  all ("FOR AN ALLIED NATION", "AFLCMC/WI"). The collector names the country only when it is a focus actor
  or the (non-US) place of performance; otherwise "not stated".

### Volume, 30-day window 2026-08-21 … 2026-09-19 (complete data)

| | awards | per calendar day | per action day (25) |
|-|------:|-----------------:|--------------------:|
| DoD new awards A–D ≥ $7.5M | 501 | 16.7 | 20.0 |
| `foreign_funding` A (FMS) / B | 18 / 3 | | |
| FMS by funding or text | 19 | 0.6 | |
| kept (FMS or focus actor) | 36 | 1.2 | 1.4 |

- FMS found only through `foreign_funding`: 12 of 19. Text only: 1.
- Focus matches among the 36: EU place of performance 10 (Germany, Spain, Greece, Sweden: base construction,
  fuel), Canada 4, South Korea 3 (fuel), Japan 2. No award named China, Russia, North Korea, Taiwan, Ukraine,
  Venezuela or Mexico in this window. Kirtland AFB "NEW MEXICO" is excluded by `not_terms`.
- Award types: delivery order 368, definitive contract 116, BPA call 10, purchase order 7.
- Load at steady state: about 3 search pages per hourly run (the 14-day overlap holds ~230 awards) and ~20 award-detail calls a day in total (seen ids are skipped).
  First run (120 days, ~2,000 awards) is spread over several runs by the page and detail caps.

## Open choices for the owner

- Amount threshold (7.5M: ~17 awards a day; the daily DoD announcement threshold is also 7.5M).
- Contract modifications: excluded (new awards only). Large mods carry much of the FMS and Ukraine money;
  including them means `spending_by_transaction` and ~1,000+ actions a week.
- Backfill depth: 120 days on the first run; deeper history = a one-off run with a larger `initial_lookback_days`.
- EU actor: place of performance in a member state keeps US base construction and fuel in Europe (10 of 36);
  member-state names are not terms, so "POLAND F-16" is kept only as FMS.
- FMS customer naming beyond focus actors (full country list, or FMS case designator codes).
