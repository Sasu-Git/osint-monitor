# Long-horizon Development identity: stored-system scoring

Scored: stored (production) Development membership of snapshot 2026-11-23 (sha verified), against frozen gold. No threshold exists (SPEC O5): **no verdicts**.
Reproduce: `score_long_horizon.py`; data in `results.json`. All frozen-file hashes and labels-freeze hashes verified (10/10 OK).

Stored decision recomputed from snapshot `event_items` per SPEC s6 (majority of B in Development of majority of A): kept together 156/157. Separated: LH117.
CANNOT_TELL excluded (0 development, 5 acceptance; same cases on primary and final). First-vs-final changes: 1 (LH099 DIFFERENT -> SAME_EPISODE); history rows 158.

Rates: over-merge = not-same kept together / not-same; over-split = SAME_EPISODE separated / SAME_EPISODE. Wilson 95%. Case-level; Development-level contamination = Developments with >=1 not-same case kept / scored Developments.

## primary_first_answer, same = SAME_EPISODE

| split | scored | gold same / not-same | over-merge | over-split | balanced err | Dev contamination |
|---|---|---|---|---|---|---|
| development | 74 | 21 / 53 | 53/53 = 1.000 [0.932, 1.000] | 0/21 = 0.000 [0.000, 0.155] | 0.5 | 33/51 = 0.647 [0.510, 0.764] |
| acceptance | 78 | 18 / 60 | 59/60 = 0.983 [0.911, 0.997] | 0/18 = 0.000 [0.000, 0.176] | 0.491 | 37/51 = 0.725 [0.591, 0.829] |
| all | 152 | 39 / 113 | 112/113 = 0.991 [0.952, 0.998] | 0/39 = 0.000 [0.000, 0.090] | 0.495 | 70/102 = 0.686 [0.591, 0.768] |

Confusion (gold x system) kept / separated: development: same 21/0, not-same 53/0; acceptance: same 18/0, not-same 59/1; all: same 39/0, not-same 112/1

## primary_first_answer, sensitivity: same = SAME_EPISODE + FOLLOW_UP

| split | scored | gold same / not-same | over-merge | over-split | balanced err | Dev contamination |
|---|---|---|---|---|---|---|
| development | 74 | 51 / 23 | 23/23 = 1.000 [0.857, 1.000] | 0/51 = 0.000 [0.000, 0.070] | 0.5 | 17/51 = 0.333 [0.220, 0.470] |
| acceptance | 78 | 59 / 19 | 18/19 = 0.947 [0.754, 0.991] | 0/59 = 0.000 [0.000, 0.061] | 0.473 | 15/51 = 0.294 [0.187, 0.430] |
| all | 152 | 110 / 42 | 41/42 = 0.976 [0.877, 0.996] | 0/110 = 0.000 [0.000, 0.034] | 0.488 | 32/102 = 0.314 [0.232, 0.409] |

Confusion (gold x system) kept / separated: development: same 51/0, not-same 23/0; acceptance: same 59/0, not-same 18/1; all: same 110/0, not-same 41/1

## secondary_final, same = SAME_EPISODE

| split | scored | gold same / not-same | over-merge | over-split | balanced err | Dev contamination |
|---|---|---|---|---|---|---|
| development | 74 | 21 / 53 | 53/53 = 1.000 [0.932, 1.000] | 0/21 = 0.000 [0.000, 0.155] | 0.5 | 33/51 = 0.647 [0.510, 0.764] |
| acceptance | 78 | 19 / 59 | 58/59 = 0.983 [0.910, 0.997] | 0/19 = 0.000 [0.000, 0.168] | 0.491 | 36/51 = 0.706 [0.570, 0.813] |
| all | 152 | 40 / 112 | 111/112 = 0.991 [0.951, 0.998] | 0/40 = 0.000 [0.000, 0.088] | 0.495 | 69/102 = 0.676 [0.581, 0.759] |

Confusion (gold x system) kept / separated: development: same 21/0, not-same 53/0; acceptance: same 19/0, not-same 58/1; all: same 40/0, not-same 111/1

## secondary_final, sensitivity: same = SAME_EPISODE + FOLLOW_UP

| split | scored | gold same / not-same | over-merge | over-split | balanced err | Dev contamination |
|---|---|---|---|---|---|---|
| development | 74 | 51 / 23 | 23/23 = 1.000 [0.857, 1.000] | 0/51 = 0.000 [0.000, 0.070] | 0.5 | 17/51 = 0.333 [0.220, 0.470] |
| acceptance | 78 | 60 / 18 | 17/18 = 0.944 [0.742, 0.990] | 0/60 = 0.000 [0.000, 0.060] | 0.472 | 14/51 = 0.275 [0.171, 0.409] |
| all | 152 | 111 / 41 | 40/41 = 0.976 [0.874, 0.996] | 0/111 = 0.000 [0.000, 0.033] | 0.488 | 31/102 = 0.304 [0.223, 0.399] |

Confusion (gold x system) kept / separated: development: same 51/0, not-same 23/0; acceptance: same 60/0, not-same 17/1; all: same 111/0, not-same 40/1

## Primary, strict, all: gold label counts and breakdowns

Gold counts: {'SAME_EPISODE': 39, 'RECURRING_SEPARATE_OCCURRENCE': 4, 'DIFFERENT': 38, 'FOLLOW_UP_SAME_STORYLINE': 71}

Over-merge by gold label: FOLLOW_UP_SAME_STORYLINE 71/71 = 1.000 [0.949, 1.000]; RECURRING_SEPARATE_OCCURRENCE 4/4 = 1.000 [0.510, 1.000]; DIFFERENT 37/38 = 0.974 [0.865, 0.995]

| band / stratum | n cases | over-merge | over-split |
|---|---|---|---|
| G1_6h_48h | 30 | 15/15 = 1.000 [0.796, 1.000] | 0/15 = 0.000 [0.000, 0.204] |
| G2_2d_7d | 97 | 73/74 = 0.986 [0.927, 0.998] | 0/23 = 0.000 [0.000, 0.143] |
| G3_7d_21d | 22 | 21/21 = 1.000 [0.845, 1.000] | 0/1 = 0.000 [0.000, 0.793] |
| G4_21d_plus | 3 | 3/3 = 1.000 [0.438, 1.000] | 0/0 n/a |
| A_SHORT | 30 | 15/15 = 1.000 [0.796, 1.000] | 0/15 = 0.000 [0.000, 0.204] |
| B_CONTINUOUS_MULTIDAY | 29 | 17/17 = 1.000 [0.816, 1.000] | 0/12 = 0.000 [0.000, 0.243] |
| C_RECURRING_GAP | 28 | 21/22 = 0.955 [0.782, 0.992] | 0/6 = 0.000 [0.000, 0.390] |
| D_DRIFT_MULTIDAY | 23 | 20/20 = 1.000 [0.839, 1.000] | 0/3 = 0.000 [0.000, 0.562] |
| E_CHAIN_FAILURE | 42 | 39/39 = 1.000 [0.910, 1.000] | 0/3 = 0.000 [0.000, 0.562] |

Stratum-weighted (descriptive, no interval): over-merge 0.995, over-split 0.0. Pool sizes are whole-pool; weight = pool / (Developments in stratum x cases of Development).

## Baseline note

Stored decisions equal the unguarded baseline: the sample is drawn from stored Developments, so every case is kept together by construction except the separated case(s) above. Over-split 0 is structural, not a quality finding. Over-merge ~1 equals the not-same share of gold.

## Acceptance disagreements, primary basis, strict (59 total, all in results.json; first 30 shown)

case | gold | system | band | dev | A gist -> B gist
LH005 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D122 | Pot banging protests across Spain over housing crisis -> Spanish Prime Minister Pedro Sanchez announces snap election
LH007 | DIFFERENT | KEPT_TOGETHER | G2 | D660 | Pakistan condemns Indian defence ministers remarks threatening militar -> Pakistan risks deeper instability as political feud threatens countert
LH017 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D1793 | Top tax accountant exam scorer in South Korea admits to using AI to ch -> Fears of AI cheating hit South Korea college entrance exam
LH018 | DIFFERENT | KEPT_TOGETHER | G1 | D771 | Joint statement by Presidents von der Leyen and Costa -> Presentation of letters of credence to the President of the European C
LH023 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G3 | D398 | Trump claims Russia and Ukraine agreed to 'energy ceasefire' -> Trump bashes Zelensky, defends waiving Russia sanctions
LH024 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D1871 | UEFA backs France’s Philippe Diallo to challenge Infantino in FIFA ele -> FIFA confirms Diallo, Tashima as Infantino’s challengers at 2027 elect
LH029 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G3 | D1251 | Paraguay seizes major digital bank tied to president, leaving millions -> Paraguays $700M Pension Crisis: New Bank Cards Issued, But Big Questio
LH033 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D1777 | Iraqi troops deploy to Jurf Al-Sakhar amid oil smuggling probe -> Iraqi Forces Enter Jurf al-Sakhar After 12 Years of Kataib Hezbollah C
LH037 | RECURRING_SEPARATE_OCCURRENCE | KEPT_TOGETHER | G1 | D90 | MI5 warns UK academics to cut ties with Chinese group over alleged spy -> Chinese hackers impersonated AI experts to target US policy minds
LH041 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D122 | Pot banging protests across Spain over housing crisis -> Why has Spain's PM called a snap election?
LH042 | DIFFERENT | KEPT_TOGETHER | G2 | D1493 | EU Agenda: Week Ahead - 9-14 November 2026 - EUbusiness.com | EU news, -> Weekend Entertainment Roundup for November 12, 2026
LH043 | DIFFERENT | KEPT_TOGETHER | G2 | D1493 | EU Agenda: Week Ahead - 9-14 November 2026 - EUbusiness.com | EU news, -> Daily News 10 / 11 / 2026
LH045 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D1871 | UEFA backs France’s Philippe Diallo to challenge Infantino in FIFA ele -> Infantino to face France's Diallo and Japan's Tashima in FIFA presiden
LH046 | DIFFERENT | KEPT_TOGETHER | G1 | D468 | Global action to end violence against children is lagging behind risks -> Security Council Hears Calls for Greater Synergy among Parallel Diplom
LH048 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G4 | D398 | Trump claims Russia and Ukraine agreed to 'energy ceasefire' -> En directo: Trump es recibido por Xi Jinping y estrecha la mano a Puti
LH049 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D416 | Trump faces growing backlash over plans to import diesel from Russia -> Ukraine continues to receive US intelligence; Trump defends diesel dea
LH051 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D421 | Keiko Fujimori endurece las normas escolares en Perú: las medidas incl -> Perù, Fujimori coordina con Rodríguez espulsione venezuelani irregolar
LH053 | DIFFERENT | KEPT_TOGETHER | G2 | D725 | EU invests over €390 million in 135 new climate and environment projec -> EU revises Arctic strategy as pressure from Russia, US grows
LH054 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G3 | D786 | Musk ordered slowdown of Starlink service Ukraine military relies on,  -> Putin calls Musk 'genius' as Ukraine recovers from Starshield throttli
LH056 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D1482 | Hegseth Requests $350 Billion for Military, Defends Decisions as Democ -> Trump backs Hegseth as Republican congressman pushes impeachment over 
LH057 | DIFFERENT | KEPT_TOGETHER | G3 | D416 | Trump faces growing backlash over plans to import diesel from Russia -> Rubio: Trump to review Russia sanctions impact
LH058 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D949 | Obama and Trump Hold Rival Midterm Rallies -> USA: Barack Obama slams Donald Trump in final midterm push
LH060 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G3 | D1161 | Iran warns of unfettered retaliation if attacked as mediators try for  -> Iran vows to rain down hell if US escalates war
LH061 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D1411 | Sudan’s suffering is plain for all to see say aid teams, as brutal war -> Sudans Suffering Is Plain For All To See Say Aid Teams, As Brutal War 
LH064 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D225 | South Korea says it received 'insufficient' apology from Ukraine over  -> South Korea recalls envoy to Ukraine amid growing friction
LH065 | DIFFERENT | KEPT_TOGETHER | G2 | D812 | US congressional candidate Brad Lander freed after West Bank detention -> West Bank: Families forcibly displaced in Hebron
LH068 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G1 | D1755 | South Sudan postpones first national elections until February -> South Sudan begins voter registration - Radio Tamazuj
LH069 | DIFFERENT | KEPT_TOGETHER | G2 | D1552 | India offers to mediate on food corridors as Russia-Ukraine talks near -> Ukraine urges US to speed up interceptor deliveries as Russia targets 
LH070 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G1 | D850 | Cinco claves de la crisis cibernética de PHP que encendió alarmas a ni -> Singapore pushes for quick action on PHP security flaws as hackers pro
LH071 | FOLLOW_UP_SAME_STORYLINE | KEPT_TOGETHER | G2 | D1326 | 'Security guarantees must be ironclad' — Zelensky speaks to Trump's en -> PM Modi speaks with Zelenskyy, discusses efforts for Russia-Ukraine pe

## Not scored / owner decisions

- O5: no guard thresholds; no verdicts given.
- No guard replay exists here; only stored decisions are scored.
- Population-weighted numbers: scheme is the scorer's choice (spec gives only 'use pool sizes'); descriptive only.
