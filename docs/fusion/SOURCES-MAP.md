# Sources and paths map (spec for an interactive page)

Status: draft for the fusion redesign, 2026-12-19. Owner decisions behind it: `docs/upstream/DECISIONS.md`,
"Fusion redesign" (D1 corroborate stories, D2 Development + later re-reading, D3 evidence with view-only score,
D4 four new source types, aviation = closures and advisories only, D7 annotate only).

This file is the single description the HTML page is built from. Every node and edge on the page comes from the
tables below; nothing on the page is invented beyond them.

## 1. What the page must show

One left-to-right picture of how a piece of open information becomes evidence on a story:

```
SOURCE  ->  COLLECTOR  ->  TIER  ->  PIPELINE STAGE  ->  PRODUCT  ->  FUSION EVIDENCE  ->  VIEW
```

- A reader should answer in under a minute: which sources are live, which are off, which are proposed, which
  focus actor and domain each one serves, and where its records end up.
- Clicking any node opens a short description (2-4 lines) taken from the `description` column.

## 2. Focus (filters on the page)

- **Domains:** `policy` (policy texts and their implementation), `defense-contracts`, `military-conflict`,
  `aviation-advisory`, `general-news`, `other-structured`.
- **Actors:** EU, EZ (Eurozone), US, JP, CA, MX, VE, CN, RU, KP, KR, TW, UA. `GLOBAL` for sources without one actor.
- **Status:** `live` (running on the VM), `off` (code kept, switched off in config), `needs-key` (code exists,
  runs only with an API key not on the VM), `proposed` (no collector yet).

## 3. Nodes: sources

### 3.1 Live (VM; updated 2026-12-22: Federal Register confirmed live; State Department, ACLED, FIRMS moved out)

| id | name | domain | actors | collector | tier | description |
|---|---|---|---|---|---|---|
| rss-defense-gov | Defense.gov | policy, defense-contracts | US | RSSCollector | warm | US DoD news releases; includes daily contract announcements. |
| rss-whitehouse | White House | policy | US | RSSCollector | warm | Presidential actions, statements, fact sheets. |
| rss-ecb | ECB Press | policy | EZ | RSSCollector | warm | Monetary-policy decisions and press releases. |
| rss-fed-press | Federal Reserve Press | policy | US | RSSCollector | warm | Fed policy releases. |
| rss-fed-speeches | Federal Reserve Speeches | policy | US | RSSCollector | warm | Speeches; early signals of policy shifts. |
| rss-bis | BIS Press | policy | GLOBAL | RSSCollector | warm | Central-bank coordination and research releases. |
| rss-ec | European Commission Press | policy | EU | RSSCollector | warm | Commission decisions, proposals, sanctions packages. |
| rss-council | Council of the EU Press | policy | EU | RSSCollector | warm | Council conclusions and adopted acts. |
| rss-ep | European Parliament Press | policy | EU | RSSCollector | warm | Parliament votes and positions. |
| rss-un-news | UN News | general-news | GLOBAL | RSSCollector | warm | UN reporting on crises. |
| rss-un-press | UN Press | policy | GLOBAL | RSSCollector | warm | Security Council and GA meeting coverage. |
| rss-wires | ANSA (it, en), Europa Press | general-news | GLOBAL | RSSCollector | warm | Wire services (3 feeds). |
| rss-news | BBC World, BBC Mundo, Rai News, DW, France 24 (en, es), Al Jazeera, SCMP, Il Sole 24 Ore, El País, Clarín, Kyiv Independent | general-news | GLOBAL, CN, UA | RSSCollector | warm | Broadcast and newspaper international desks (12 feeds). |
| rss-analysis | War on the Rocks, Crisis Group, SIPRI, Bruegel | policy, military-conflict | GLOBAL | RSSCollector | warm | Analysis and think-tank output (4 feeds). |
| rss-defense-press | Defense News, Breaking Defense | defense-contracts, military-conflict | US, GLOBAL | RSSCollector | warm | Defense trade press; procurement and programmes. |
| gdelt | GDELT | general-news | GLOBAL | GDELTCollector | warm | Global news index; largest volume feeding Developments. |
| usgs | USGS Seismic | other-structured | GLOBAL | USGSSeismicCollector | cold | Earthquakes; separates natural events from explosions. |
| sanctions | OFAC SDN + UN Consolidated | policy | GLOBAL | SanctionsCollector | cold | Sanctions designations; implementation of policy. OFAC produces (~0.3/day); UN list silent until fix/silent-collectors (always re-read the same oldest 50 entries). |
| iaea | IAEA | policy | GLOBAL | IAEACollector | cold | Nuclear safeguards and Zaporizhzhia updates. Silent until fix/silent-collectors (keyword filter matched nothing). |
| nvd | NVD | other-structured | GLOBAL | NVDCollector | cold | Vulnerability records. Outside focus domains. |
| unhcr | UNHCR | other-structured | GLOBAL | UNHCRCollector | cold | Displacement by country of origin; annual data. Silent until fix/silent-collectors (queried one global total). |
| sec | SEC Defense filings | defense-contracts | US | SECDefenseMonitor | cold | Defense-company filings (8-K etc.). |
| documents | Federal Register | policy | US | DocumentCollector | cold | US executive orders, rules and notices; about 11 items a day on the VM (verified 2026-12-22). The US implementation record. |

### 3.2 Off (code kept; switched off 2026-12-18 because 0 items reached Developments or never worked on the VM)

| id | name | domain | actors | collector | tier | why off |
|---|---|---|---|---|---|---|
| adsb | ADS-B military tracks | military-conflict | GLOBAL | ADSBTrackCollector, ADSBCollector | hot | 0 of 948 items in Developments; aviation scope now = advisories only. |
| infra | DNS, BGP, RIPE Atlas, submarine cables | other-structured | GLOBAL | DNSHealthMonitor, BGPMonitor, RIPEAtlasMonitor, SubmarineCableMonitor | hot (DNS, RIPE), warm (BGP, cables) | 0 in Developments. |
| markets | Currency, commodities, defense stocks | other-structured | GLOBAL | CurrencyCollector, CommodityMonitor, DefenseStockMonitor | hot | 0 in Developments. |
| seismic-expl | Seismic explosion detector | military-conflict | GLOBAL | SeismicExplosionDetector | hot | 0 in Developments. |
| travel | Travel advisories | aviation-advisory | GLOBAL | TravelAdvisoryCollector | warm | 0 in Developments; may return under aviation advisories. |
| ooni | OONI censorship | other-structured | GLOBAL | OONICollector | warm | 0 in Developments. |
| flights | Flight routes | aviation-advisory | GLOBAL | FlightRouteMonitor | warm | Never succeeded (3,049 consecutive failures). |
| social | Nitter, X For You | general-news | GLOBAL | NitterCollector, XForYouCollector | warm | Nitter dead; X needs a browser session. |
| misc | Congress, Wikipedia edits, Finance bridge | policy | US, GLOBAL | CongressCollector, WikipediaEditMonitor, FinanceBridgeCollector | cold | Never succeeded on the VM. |
| feeds-off | Reuters World, EFE, Lawfare, CSIS, State Department | general-news, policy | GLOBAL, US | RSSCollector | warm | Feed dead, blocked (403) or stale (CSIS newest 2016). State Department: 403 'Technical Difficulties' to VM and laptop since 2026-12-19. |

### 3.3 Needs key (code exists; not built on the VM)

| id | name | domain | actors | collector | tier | key |
|---|---|---|---|---|---|---|
| acled | ACLED | military-conflict | GLOBAL | ACLEDCollector | cold | ACLED_EMAIL + ACLED_PASSWORD |
| firms | NASA FIRMS | military-conflict | GLOBAL | NASAFIRMSCollector | cold | NASA_FIRMS_KEY |
| sam | SAM.gov contract awards | defense-contracts | US | SAMContractMonitor | cold | SAM_GOV_API_KEY |
| notam | FAA NOTAMs | aviation-advisory | US, GLOBAL | NOTAMCollector | cold | FAA_NOTAM_KEY |
| comtrade | UN COMTRADE | other-structured | GLOBAL | COMTRADECollector | cold | COMTRADE_API_KEY |
| spacetrack | Satellite tracking | other-structured | GLOBAL | SatelliteTracker | cold | SPACETRACK_USER |

Any key on the VM needs owner approval and coordination with the Data & AI Team. ACLED and FIRMS returned nothing without credentials and were recorded as healthy; since deploy-vm-20261222 they are built only when configured. Credential hosting options: `CREDENTIALS-NOTES.md`.

### 3.4 Proposed (D4; availability and terms to verify before any build)

| id | name | domain | actors | description |
|---|---|---|---|---|
| p-eurlex | EU Official Journal (EUR-Lex) | policy | EU | Adopted acts incl. sanctions regulations; the EU implementation record. |
| p-cb | Central banks: BoJ, Bank of Canada, Banxico, PBoC, CBR | policy | JP, CA, MX, CN, RU | Rate and policy decisions outside ECB/Fed. |
| p-mfa | Foreign ministries: MOFA Japan, Global Affairs Canada, SRE Mexico, PRC MFA, Russian MFA, Taiwan MOFA, ROK MOFA | policy | JP, CA, MX, CN, RU, TW, KR | Official statements; the "said" side of say-vs-do. |
| p-kremlin | Kremlin and Venezuelan government releases | policy | RU, VE | Head-of-state decrees and statements. |
| p-dod-contracts | DoD contract awards via USAspending (structured) | defense-contracts | US | Official award records, no key; about 90 days late for DoD, so history and trends. Same-day awards come from Defense News and Breaking Defense (war.gov pages block automated readers). |
| p-eu-defence | EU EDF / EDA / NATO NSPA notices | defense-contracts | EU | European defence funding and procurement awards. |
| p-mod-reports | Official MoD daily reports: Ukraine General Staff, Japan Joint Staff (intercepts, ship transits), Taiwan MND (PLA activity), ROK JCS | military-conflict | UA, JP, TW, KR, KP, CN, RU | Daily, attributable counts; high value for JP/TW/KR/UA. |
| p-easa-czib | EASA conflict-zone bulletins + FAA advisories | aviation-advisory | GLOBAL | Airspace risk notices; low volume, place and date attached. |
| p-notam-closures | Airspace closure NOTAMs (focus regions only) | aviation-advisory | GLOBAL | Closures that precede or follow military action. |

## 4. Nodes: path stages

| id | stage | description |
|---|---|---|
| tier-hot | Hot tier (2.5 min) | Disabled since 2026-12-18: every hot collector is switched off, no job scheduled. |
| tier-warm | Warm tier (10 min) | RSS and GDELT. |
| tier-cold | Cold tier (60 min) | Structured and slow sources. |
| st-dedup | Dedup | Drops repeats by content hash and near-duplicate text. |
| st-nlp | NLP: entities, claims | Who, what, where; structured claims. |
| st-cluster | Clustering + segmentation | Groups items into stories; cuts links that cannot be one Development. |
| st-records | Structured records grouping | Groups structured rows (ACLED, FIRMS, sanctions) by identity. |
| st-geo | Geocoding | Place names to coordinates; in-memory cache, cold after each restart. |
| st-corrob | Corroboration | Independent-source agreement; stored on each Event. |
| pr-dev | Development | One story over time. The unit the analyst reads. |
| pr-sit | Situation | A theatre or conflict grouping Developments. |
| pr-rel | Development links (proposed) | Typed links: implements, reaction_to, follow_up, contradicts. Lets a past policy statement be re-read when a later event happens (D2). |
| fu-evidence | Fusion evidence (redesigned) | Non-news records attached to a Development by place, time and actor; shown as an evidence list (D3). |
| fu-score | View-time score | Temporary, computed on page load, never stored; drill-down shows the evidence behind it (D3). |
| v-dev | Development view | Story, sources, evidence, links. |
| v-sit | Situation view | Developments in a theatre, links between them. |

## 5. Edges

| from | to | note |
|---|---|---|
| every `rss-*`, `gdelt` | tier-warm | |
| `acled`, `firms`, `usgs`, `sanctions`, `iaea`, `nvd`, `unhcr`, `sec`, `documents` | tier-cold | |
| tier-warm | st-dedup -> st-nlp -> st-cluster -> st-geo -> st-corrob -> pr-dev | Narrative path. |
| tier-cold | st-dedup -> st-records -> fu-evidence | Structured path; today it almost never reaches a Development. |
| pr-dev | pr-sit | Grouping. |
| pr-dev | pr-rel | Proposed: typed links between Developments. |
| pr-rel | pr-sit | A new link can move a past Development into or across a Situation. |
| fu-evidence | pr-dev | Proposed attachment by place + time + actor (rule = D5, open). |
| fu-evidence | fu-score | View only. |
| pr-dev, fu-score | v-dev | |
| pr-sit, pr-rel | v-sit | |
| proposed `p-*` | tier-cold | Daily or hourly; exact tier set per source after volume check. |
| off and needs-key sources | their tier (hot tier drawn as an empty, disabled lane), dashed | Drawn dashed and greyed; no edge beyond the tier. |

## 6. HTML build notes

- Single self-contained page, no external requests. Data embedded as JSON generated from sections 3-5.
- Layout: lanes left to right (Source, Collector/Tier, Pipeline, Product, Fusion, View). Sources stacked by domain.
- Encoding: status by style (live solid, off grey dashed, needs-key outlined amber, proposed outlined blue);
  domain by colour band on the source node. Status must be readable without colour (label or icon).
- Interactions: filter chips for domain, actor and status; hover highlights the full path of a node; click opens a
  side panel with the description and, for sources, collector, tier, actors and status.
- Counter strip at top: live / off / needs-key / proposed source counts, recomputed from the filters.
- No scores, no volumes until the VM counts are in; a later version can add 30-day item counts per source.
