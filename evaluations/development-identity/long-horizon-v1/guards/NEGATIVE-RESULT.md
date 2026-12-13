# Long-horizon Development identity: guard candidates, negative result (development half)

Date 2026-12-13. Basis: O5 thresholds in `THRESHOLDS.md`; primary blind first answer, strict projection (same = SAME_EPISODE), CANNOT_TELL excluded
(0 on the development half). Replay on the sha-verified snapshot copy (`7463859a...964c3c`); null-guard self-test reproduces the stored baseline
(156 kept / LH117 separated, 0 differences).

## Result

**No candidate met the development-half limits** (over-merge <= 0.50 and over-split rate <= 0.111, i.e. <= 2 of 21 gold-same cases) at any parameter value tried.
Wherever over-split was <= 2/21, over-merge was >= 0.509. The closest point, G4 tau 0.45 / 96 h, has over-merge 27/53 = 0.509 and over-split 3/21 = 0.143.
**No candidate is proposed and nothing is frozen**: there is no PROPOSED-GUARD.md and no FROZEN-GUARD.md. (G4's file defaults were set to that closest point for convenience; this is not a proposal.)

## Acceptance half

The acceptance half was **never replayed and never scored**. Every scorer run filtered to the development split (74 cases, 51 Developments) before replay; labels are
filtered to the scored split at load (`read_labels(ids)`), and `tests/test_guard_harness.py::test_labels_filtered_to_scored_split_at_load` asserts that no acceptance case id is in the labels
the scorer receives. `acceptance-ledger.jsonl` does not exist. `signals.json` was computed without labels over all 157 cases (descriptive only; no label joined).

## Candidates (stored fields only; segments below 3 items are detached, as production's Development minimum size)

- G1 centroid: items in time order join the segment whose running centroid they are most similar to (stored embedding cosine >= tau), else start a new segment. Parameter tau. Signal: raw_items.embedding.
- G2 gap: a new segment starts after a silence of >= gap_h hours between consecutive items. Signal: publication time (published_at, else fetched_at). Parameter gap_h.
- G3 founder + actor: segments anchored on their first 3 items; an item joins if cosine to the founder centroid >= tau and it shares an actor entity (PERSON/ORG/GPE/NORP, item_entities). Parameter tau.
- G4 age cap: like G1, but an item may join a segment only within max_age_h hours of the segment's first item. Parameters tau, max_age_h.

Signal coverage (all 157 cases, signals_summary.json): time and stored embedding 157/157; entities 156/157; places on both sides 131/157. Not split by half.

## Sweep (development half; every run is in `dev-sweep.log`; parameters were chosen on this half only)

| guard | params | over-merge k/53 (rate) | over-split k/21 (rate) | sens over-merge k/23 | sens over-split k/51 | detached items | Developments cut /51 |
|---|---|---|---|---|---|---|---|
| g1_centroid | tau=0.45 | 42/53 (0.792) | 1/21 (0.048) | 16/23 | 5/51 | 27 | 7 |
| g1_centroid | tau=0.50 | 38/53 (0.717) | 3/21 (0.143) | 14/23 | 9/51 | 56 | 10 |
| g1_centroid | tau=0.55 | 31/53 (0.585) | 7/21 (0.333) | 11/23 | 17/51 | 133 | 13 |
| g1_centroid | tau=0.60 | 21/53 (0.396) | 8/21 (0.381) | 6/23 | 23/51 | 296 | 14 |
| g1_centroid | tau=0.65 | 10/53 (0.189) | 10/21 (0.476) | 4/23 | 34/51 | 547 | 20 |
| g1_centroid | tau=0.75 | 4/53 (0.075) | 19/21 (0.905) | 1/23 | 46/51 | 1431 | 17 |
| g2_gap | gap_h=12 | 3/53 (0.057) | 16/21 (0.762) | 1/23 | 44/51 | 113 | 26 |
| g2_gap | gap_h=18 | 11/53 (0.208) | 8/21 (0.381) | 4/23 | 31/51 | 59 | 17 |
| g2_gap | gap_h=24 | 27/53 (0.509) | 5/21 (0.238) | 12/23 | 20/51 | 29 | 7 |
| g2_gap | gap_h=30 | 41/53 (0.774) | 3/21 (0.143) | 17/23 | 9/51 | 14 | 3 |
| g2_gap | gap_h=36 | 41/53 (0.774) | 2/21 (0.095) | 17/23 | 8/51 | 11 | 2 |
| g2_gap | gap_h=48 | 53/53 (1.0) | 0/21 (0.0) | 23/23 | 0/51 | 0 | 0 |
| g3_founder_entity | tau=0.45 | 32/53 (0.604) | 7/21 (0.333) | 13/23 | 18/51 | 176 | 18 |
| g3_founder_entity | tau=0.50 | 26/53 (0.491) | 7/21 (0.333) | 11/23 | 22/51 | 215 | 19 |
| g3_founder_entity | tau=0.55 | 19/53 (0.358) | 7/21 (0.333) | 9/23 | 27/51 | 309 | 18 |
| g3_founder_entity | tau=0.60 | 9/53 (0.17) | 9/21 (0.429) | 5/23 | 35/51 | 443 | 20 |
| g3_founder_entity | tau=0.65 | 6/53 (0.113) | 11/21 (0.524) | 4/23 | 39/51 | 703 | 21 |
| g4_age_cap | tau=0.35 max_age_h=96 | 32/53 (0.604) | 1/21 (0.048) | 14/23 | 13/51 | 11 | 13 |
| g4_age_cap | tau=0.40 max_age_h=120 | 32/53 (0.604) | 2/21 (0.095) | 13/23 | 13/51 | 26 | 9 |
| g4_age_cap | tau=0.40 max_age_h=72 | 23/53 (0.434) | 5/21 (0.238) | 12/23 | 24/51 | 38 | 19 |
| g4_age_cap | tau=0.40 max_age_h=96 | 28/53 (0.528) | 3/21 (0.143) | 12/23 | 17/51 | 25 | 14 |
| g4_age_cap | tau=0.45 max_age_h=120 | 31/53 (0.585) | 2/21 (0.095) | 13/23 | 14/51 | 51 | 10 |
| g4_age_cap | tau=0.45 max_age_h=48 | 9/53 (0.17) | 10/21 (0.476) | 4/23 | 35/51 | 82 | 23 |
| g4_age_cap | tau=0.45 max_age_h=72 | 22/53 (0.415) | 5/21 (0.238) | 12/23 | 25/51 | 71 | 19 |
| g4_age_cap | tau=0.50 max_age_h=120 | 27/53 (0.509) | 4/21 (0.19) | 11/23 | 18/51 | 84 | 12 |
| g4_age_cap | tau=0.50 max_age_h=72 | 18/53 (0.34) | 6/21 (0.286) | 10/23 | 28/51 | 110 | 19 |
| g4_age_cap | tau=0.50 max_age_h=96 | 23/53 (0.434) | 4/21 (0.19) | 10/23 | 21/51 | 72 | 16 |
| g4_age_cap | tau=0.55 max_age_h=48 | 4/53 (0.075) | 12/21 (0.571) | 1/23 | 39/51 | 271 | 21 |
| null_guard | - | 53/53 (1.0) | 0/21 (0.0) | 23/23 | 0/51 | 0 | 0 |

Null guard (never cuts): over-merge 53/53, over-split 0/21, sens over-merge 23/23.

## Confusion at the four representative points (primary blind, strict)

| point | gold same kept / separated | gold different-episode kept / separated | detached items |
|---|---|---|---|
| G1 tau 0.55 | 14 / 7 | 31 / 22 | 133 |
| G2 gap 24 h | 16 / 5 | 27 / 26 | 29 |
| G3 tau 0.50 | 14 / 7 | 26 / 27 | 215 |
| G4 tau 0.45, 96 h | 18 / 3 | 27 / 26 | 41 |

## Failure modes (development half)

- Kept by all four representative points (10 cases: LH021, LH052, LH067, LH079, LH090, LH094, LH116, LH120, LH128, LH133): over-merge is robust to every tested rule.
- Follow-up / reaction on the same actors and place (FOLLOW_UP labels dominate the kept lists): the later report names the same people and country, is close in embedding space and often within a day. E.g. Netanyahu endorsements, Houthi/Saudi exchanges, Anthropic IPO vs share fall, Denmark spy expulsion vs gangster story, Malaysia/Myanmar repatriation vs leader visit.
- Same country or broad topic only (DIFFERENT labels): Hong Kong sentencing pairs, Brazil politics, Israeli coalition analysis, West Bank arrests. Topic-level cosine and shared place/actors carry no occurrence information, so cosine, age and shared-actor rules all keep them.
- Analysis / explainer or live-blog items against report items (LH090, LH143, LH027 style): stored embedding is close; only headline form separates them, which is not one of the signals used.
- Over-split: SAME_EPISODE pairs in other languages or with different vocabulary (LH020/LH022 papal trip, LH088 Los Angeles mayor election, LH050, LH087, LH101): cosine falls below tau, so centroid and founder rules cut them. G2 also cuts multi-day same-episode coverage with a silent gap >= 24 h (LH014, LH016, LH025, LH077, LH126).
- G1 tau 0.55 and G3 tau 0.50 detach 133 and 215 items; detaching is how these rules cut. Re-homing is outside this evaluation.

## Per-case lists


### G1 tau 0.55

Over-merge (gold different-episode kept together, 31):

- LH006 (FOLLOW_UP_SAME_STORYLINE, G2, D514): Despite long history with Netanyahu, Trump he | Trump endorses Netanyahu in Israeli legislati
- LH010 (RECURRING_SEPARATE_OCCURRENCE, G2, D1336): Houthis claim direct hit on Riyadh airport, w | Yemeni forces, Houthis exchange attacks, clai
- LH013 (FOLLOW_UP_SAME_STORYLINE, G2, D1184): Herzog: 'Mercoledì i dati ufficiali del voto, | Israel sigue sin una mayoría clara y Herzog i
- LH015 (FOLLOW_UP_SAME_STORYLINE, G2, D1387): Lawyer dismisses rumours of Malaysia’s Najib  | Malaysia’s king warns against challenging Naj
- LH019 (FOLLOW_UP_SAME_STORYLINE, G2, D2002): Claude-maker Anthropic poised for $1.4tn stoc | Anthropic shares fall a day after blockbuster
- LH021 (FOLLOW_UP_SAME_STORYLINE, G2, D2084): Denmark expels Russian diplomat over plot to  | Denmark Says Russian Spies Hired Gangsters To
- LH028 (FOLLOW_UP_SAME_STORYLINE, G3, D1387): Lawyer dismisses rumours of Malaysia’s Najib  | Malaysia’s Najib is back home, but home comfo
- LH036 (FOLLOW_UP_SAME_STORYLINE, G3, D441): El Papa será ingresado el martes para la exti | Una misión del Vaticano llegará a Perú y se r
- LH052 (DIFFERENT, G2, D515): Colombia, governo De la Espriella chiede di e | Colombia vive su primer paro nacional contra 
- LH062 (FOLLOW_UP_SAME_STORYLINE, G2, D692): The kingmakers who could determine Israel’s e | Arab News | Netanyahu pushes small right-wing
- LH063 (FOLLOW_UP_SAME_STORYLINE, G3, D1336): Houthis claim direct hit on Riyadh airport, w | Houthi threat and Iran war reshape Saudi Arab
- LH067 (DIFFERENT, G2, D1763): Israeli army arrests 10 Palestinians in raids | Arab News | Palestinian families self-demolis
- LH073 (FOLLOW_UP_SAME_STORYLINE, G3, D557): Sky turns orange as wildfires rage across Ind | Indonesia haze: why Jakarta won’t declare wil
- LH079 (DIFFERENT, G2, D703): ‘Hybrid warfare’: Taiwan drives away 16 Chine | PLA navy followed US vessel on patrol in Sout
- LH080 (DIFFERENT, G3, D449): Brasile, Flávio Bolsonaro annuncia visita al  | Lula entrega su secreto bancario y el de su f
- LH086 (DIFFERENT, G2, D449): Brasile, Flávio Bolsonaro annuncia visita al  | Debate en Brasil: una batalla campal en la qu
- LH090 (DIFFERENT, G1, D99): Russian drone crashes into Kyiv playground wi | Why Japan is looking to Ukraine’s front lines
- LH094 (FOLLOW_UP_SAME_STORYLINE, G2, D136): Malaysia repatriates 1,500 Myanmar nationals  | Myanmar leader lands in Malaysia for migrant 
- LH095 (FOLLOW_UP_SAME_STORYLINE, G2, D155): El Gobierno de Yemen anuncia una ofensiva par | Los hutíes de Yemen amenazan a las compañías 
- LH098 (FOLLOW_UP_SAME_STORYLINE, G1, D1301): Danish students join European wave of youth s | Europe's crisis of discontent: Student and co
- LH114 (FOLLOW_UP_SAME_STORYLINE, G1, D1765): Italy fines Meta $880m over photo privacy | Meta plans appeal after Italian privacy autho
- LH116 (DIFFERENT, G2, D983): EU support for Ukraine: Council mobilises €4. | Kremlin says European countries not included 
- LH119 (FOLLOW_UP_SAME_STORYLINE, G2, D397): ‘These attacks must cease immediately’: Guter | Saudis Accuse Iran Of Encouraging Houthi Atta
- LH120 (FOLLOW_UP_SAME_STORYLINE, G1, D1670): End to tyranny: DR Congo president Tshisekedi | Congolese president signs contested referendu
- LH122 (DIFFERENT, G2, D731): Un sacerdote murió aplastado por una cruz que | Detenida en Ecuador la excandidata presidenci
- LH127 (FOLLOW_UP_SAME_STORYLINE, G2, D983): EU support for Ukraine: Council mobilises €4. | Next aid package for Ukraine nearly ready say
- LH128 (FOLLOW_UP_SAME_STORYLINE, G2, D542): Inside Katie Zacharia's very brief White Hous | Trump press secretary Katie Zacharia never pa
- LH133 (RECURRING_SEPARATE_OCCURRENCE, G2, D1763): Israeli army arrests 10 Palestinians in raids | IDF demolishes terrorists home over West Bank
- LH138 (DIFFERENT, G2, D692): The kingmakers who could determine Israel’s e | Far from fringe: How Israel’s mainstream part
- LH153 (FOLLOW_UP_SAME_STORYLINE, G3, D1336): Houthis claim direct hit on Riyadh airport, w | Evacuate immediately: Houthis threaten to tar
- LH154 (FOLLOW_UP_SAME_STORYLINE, G2, D1184): Herzog: 'Mercoledì i dati ufficiali del voto, | Los partidos judíos de oposición en Israel ci

Over-split (gold SAME_EPISODE separated, 7):

- LH020 (SAME_EPISODE, G2, D441): El Papa será ingresado el martes para la exti | Los riesgos del viaje del papa León XIV: los 
- LH047 (SAME_EPISODE, G2, D27): Hundreds of thousands expected in Paris for P | Pope meets victims of sex abuse, urges ‘wise 
- LH050 (SAME_EPISODE, G2, D1190): Nine killed as business jet crashes into Sout | Florida Learjet Crash Victims Identified as I
- LH087 (SAME_EPISODE, G2, D1027): Spagna, le prime immagini dello scontro tra t | Cómo el desastre ferroviario en España ensomb
- LH088 (SAME_EPISODE, G1, D1363): Los Angeles elegge una socialista come sindac | India-born leftist Nithya Raman beats incumbe
- LH101 (SAME_EPISODE, G2, D1073): Canada and EU drop associate membership plan  | Joint Statement: The European Union and Canad
- LH137 (SAME_EPISODE, G1, D480): Saudi man charged with planting 'sophisticate | Saudi national charged with planting a listen

### G2 gap 24 h

Over-merge (gold different-episode kept together, 27):

- LH004 (DIFFERENT, G2, D419): Rusia crea red neuronal militar para operar d | Ukraine live: Romania probes possible drone a
- LH010 (RECURRING_SEPARATE_OCCURRENCE, G2, D1336): Houthis claim direct hit on Riyadh airport, w | Yemeni forces, Houthis exchange attacks, clai
- LH019 (FOLLOW_UP_SAME_STORYLINE, G2, D2002): Claude-maker Anthropic poised for $1.4tn stoc | Anthropic shares fall a day after blockbuster
- LH021 (FOLLOW_UP_SAME_STORYLINE, G2, D2084): Denmark expels Russian diplomat over plot to  | Denmark Says Russian Spies Hired Gangsters To
- LH027 (FOLLOW_UP_SAME_STORYLINE, G2, D639): Francia vuelve a permitir el uso de granadas  | 🔴 En directo: Macron se dirige a los francese
- LH036 (FOLLOW_UP_SAME_STORYLINE, G3, D441): El Papa será ingresado el martes para la exti | Una misión del Vaticano llegará a Perú y se r
- LH044 (FOLLOW_UP_SAME_STORYLINE, G2, D710): Trump administration recognises significance  | Rubio lands in India for trade diplomacy
- LH052 (DIFFERENT, G2, D515): Colombia, governo De la Espriella chiede di e | Colombia vive su primer paro nacional contra 
- LH059 (FOLLOW_UP_SAME_STORYLINE, G3, D639): Francia vuelve a permitir el uso de granadas  | Rebelión de estudiantes en Francia: el gobier
- LH063 (FOLLOW_UP_SAME_STORYLINE, G3, D1336): Houthis claim direct hit on Riyadh airport, w | Houthi threat and Iran war reshape Saudi Arab
- LH067 (DIFFERENT, G2, D1763): Israeli army arrests 10 Palestinians in raids | Arab News | Palestinian families self-demolis
- LH079 (DIFFERENT, G2, D703): ‘Hybrid warfare’: Taiwan drives away 16 Chine | PLA navy followed US vessel on patrol in Sout
- LH090 (DIFFERENT, G1, D99): Russian drone crashes into Kyiv playground wi | Why Japan is looking to Ukraine’s front lines
- LH094 (FOLLOW_UP_SAME_STORYLINE, G2, D136): Malaysia repatriates 1,500 Myanmar nationals  | Myanmar leader lands in Malaysia for migrant 
- LH095 (FOLLOW_UP_SAME_STORYLINE, G2, D155): El Gobierno de Yemen anuncia una ofensiva par | Los hutíes de Yemen amenazan a las compañías 
- LH104 (FOLLOW_UP_SAME_STORYLINE, G2, D162): La protesta degli studenti a Parigi: in fiamm | Protestas estudiantiles: cinco claves de una 
- LH116 (DIFFERENT, G2, D983): EU support for Ukraine: Council mobilises €4. | Kremlin says European countries not included 
- LH120 (FOLLOW_UP_SAME_STORYLINE, G1, D1670): End to tyranny: DR Congo president Tshisekedi | Congolese president signs contested referendu
- LH124 (DIFFERENT, G2, D419): Rusia crea red neuronal militar para operar d | Seven missing off Romania after latest Black 
- LH127 (FOLLOW_UP_SAME_STORYLINE, G2, D983): EU support for Ukraine: Council mobilises €4. | Next aid package for Ukraine nearly ready say
- LH128 (FOLLOW_UP_SAME_STORYLINE, G2, D542): Inside Katie Zacharia's very brief White Hous | Trump press secretary Katie Zacharia never pa
- LH132 (DIFFERENT, G1, D1856): Funding cuts raise risks of trafficking and e | Kidnap, child marriage and poverty: Why milli
- LH133 (RECURRING_SEPARATE_OCCURRENCE, G2, D1763): Israeli army arrests 10 Palestinians in raids | IDF demolishes terrorists home over West Bank
- LH136 (DIFFERENT, G2, D639): Francia vuelve a permitir el uso de granadas  | Italy announces new security measures after M
- LH143 (DIFFERENT, G2, D974): Drone warfare is evolving faster than armies  | A more flexible way to defend maneuver forces
- LH153 (FOLLOW_UP_SAME_STORYLINE, G3, D1336): Houthis claim direct hit on Riyadh airport, w | Evacuate immediately: Houthis threaten to tar
- LH154 (FOLLOW_UP_SAME_STORYLINE, G2, D1184): Herzog: 'Mercoledì i dati ufficiali del voto, | Los partidos judíos de oposición en Israel ci

Over-split (gold SAME_EPISODE separated, 5):

- LH014 (SAME_EPISODE, G2, D916): Trump administration sues to block Senate rac | Trump ‘not trying to meddle’ in Alaska electi
- LH016 (SAME_EPISODE, G1, D56): Malaysia begins controversial repatriation of | Why is Malaysia sending back Rohingya refugee
- LH025 (SAME_EPISODE, G2, D731): Un sacerdote murió aplastado por una cruz que | Sacerdote ecuadoriano muore dopo essere stato
- LH077 (SAME_EPISODE, G1, D2009): South Korea’s top law exam scorer found in ca | South Korea catches 111 students with new mea
- LH126 (SAME_EPISODE, G2, D1941): Turkish authorities raid another opposition t | Turkish authorities carry out a raid on anoth

### G3 tau 0.50

Over-merge (gold different-episode kept together, 26):

- LH006 (FOLLOW_UP_SAME_STORYLINE, G2, D514): Despite long history with Netanyahu, Trump he | Trump endorses Netanyahu in Israeli legislati
- LH008 (FOLLOW_UP_SAME_STORYLINE, G2, D1945): Gadi Eisenkot And The Future Of Israel | Netanyahu tacha de "desgracia eterna" la elec
- LH015 (FOLLOW_UP_SAME_STORYLINE, G2, D1387): Lawyer dismisses rumours of Malaysia’s Najib  | Malaysia’s king warns against challenging Naj
- LH021 (FOLLOW_UP_SAME_STORYLINE, G2, D2084): Denmark expels Russian diplomat over plot to  | Denmark Says Russian Spies Hired Gangsters To
- LH026 (DIFFERENT, G2, D1842): Music legends induction into Hall of Fame axe | Russell Brand investigated over ‘appalling’ m
- LH028 (FOLLOW_UP_SAME_STORYLINE, G3, D1387): Lawyer dismisses rumours of Malaysia’s Najib  | Malaysia’s Najib is back home, but home comfo
- LH052 (DIFFERENT, G2, D515): Colombia, governo De la Espriella chiede di e | Colombia vive su primer paro nacional contra 
- LH062 (FOLLOW_UP_SAME_STORYLINE, G2, D692): The kingmakers who could determine Israel’s e | Arab News | Netanyahu pushes small right-wing
- LH063 (FOLLOW_UP_SAME_STORYLINE, G3, D1336): Houthis claim direct hit on Riyadh airport, w | Houthi threat and Iran war reshape Saudi Arab
- LH067 (DIFFERENT, G2, D1763): Israeli army arrests 10 Palestinians in raids | Arab News | Palestinian families self-demolis
- LH073 (FOLLOW_UP_SAME_STORYLINE, G3, D557): Sky turns orange as wildfires rage across Ind | Indonesia haze: why Jakarta won’t declare wil
- LH079 (DIFFERENT, G2, D703): ‘Hybrid warfare’: Taiwan drives away 16 Chine | PLA navy followed US vessel on patrol in Sout
- LH080 (DIFFERENT, G3, D449): Brasile, Flávio Bolsonaro annuncia visita al  | Lula entrega su secreto bancario y el de su f
- LH086 (DIFFERENT, G2, D449): Brasile, Flávio Bolsonaro annuncia visita al  | Debate en Brasil: una batalla campal en la qu
- LH090 (DIFFERENT, G1, D99): Russian drone crashes into Kyiv playground wi | Why Japan is looking to Ukraine’s front lines
- LH094 (FOLLOW_UP_SAME_STORYLINE, G2, D136): Malaysia repatriates 1,500 Myanmar nationals  | Myanmar leader lands in Malaysia for migrant 
- LH098 (FOLLOW_UP_SAME_STORYLINE, G1, D1301): Danish students join European wave of youth s | Europe's crisis of discontent: Student and co
- LH114 (FOLLOW_UP_SAME_STORYLINE, G1, D1765): Italy fines Meta $880m over photo privacy | Meta plans appeal after Italian privacy autho
- LH116 (DIFFERENT, G2, D983): EU support for Ukraine: Council mobilises €4. | Kremlin says European countries not included 
- LH119 (FOLLOW_UP_SAME_STORYLINE, G2, D397): ‘These attacks must cease immediately’: Guter | Saudis Accuse Iran Of Encouraging Houthi Atta
- LH120 (FOLLOW_UP_SAME_STORYLINE, G1, D1670): End to tyranny: DR Congo president Tshisekedi | Congolese president signs contested referendu
- LH122 (DIFFERENT, G2, D731): Un sacerdote murió aplastado por una cruz que | Detenida en Ecuador la excandidata presidenci
- LH128 (FOLLOW_UP_SAME_STORYLINE, G2, D542): Inside Katie Zacharia's very brief White Hous | Trump press secretary Katie Zacharia never pa
- LH133 (RECURRING_SEPARATE_OCCURRENCE, G2, D1763): Israeli army arrests 10 Palestinians in raids | IDF demolishes terrorists home over West Bank
- LH138 (DIFFERENT, G2, D692): The kingmakers who could determine Israel’s e | Far from fringe: How Israel’s mainstream part
- LH153 (FOLLOW_UP_SAME_STORYLINE, G3, D1336): Houthis claim direct hit on Riyadh airport, w | Evacuate immediately: Houthis threaten to tar

Over-split (gold SAME_EPISODE separated, 7):

- LH020 (SAME_EPISODE, G2, D441): El Papa será ingresado el martes para la exti | Los riesgos del viaje del papa León XIV: los 
- LH022 (SAME_EPISODE, G3, D441): El Papa será ingresado el martes para la exti | Buenas señales de León XIV: retomó las audien
- LH047 (SAME_EPISODE, G2, D27): Hundreds of thousands expected in Paris for P | Pope meets victims of sex abuse, urges ‘wise 
- LH050 (SAME_EPISODE, G2, D1190): Nine killed as business jet crashes into Sout | Florida Learjet Crash Victims Identified as I
- LH087 (SAME_EPISODE, G2, D1027): Spagna, le prime immagini dello scontro tra t | Cómo el desastre ferroviario en España ensomb
- LH088 (SAME_EPISODE, G1, D1363): Los Angeles elegge una socialista come sindac | India-born leftist Nithya Raman beats incumbe
- LH101 (SAME_EPISODE, G2, D1073): Canada and EU drop associate membership plan  | Joint Statement: The European Union and Canad

### G4 tau 0.45, 96 h

Over-merge (gold different-episode kept together, 27):

- LH015 (FOLLOW_UP_SAME_STORYLINE, G2, D1387): Lawyer dismisses rumours of Malaysia’s Najib  | Malaysia’s king warns against challenging Naj
- LH019 (FOLLOW_UP_SAME_STORYLINE, G2, D2002): Claude-maker Anthropic poised for $1.4tn stoc | Anthropic shares fall a day after blockbuster
- LH021 (FOLLOW_UP_SAME_STORYLINE, G2, D2084): Denmark expels Russian diplomat over plot to  | Denmark Says Russian Spies Hired Gangsters To
- LH026 (DIFFERENT, G2, D1842): Music legends induction into Hall of Fame axe | Russell Brand investigated over ‘appalling’ m
- LH027 (FOLLOW_UP_SAME_STORYLINE, G2, D639): Francia vuelve a permitir el uso de granadas  | 🔴 En directo: Macron se dirige a los francese
- LH034 (DIFFERENT, G2, D1322): 2½ years’ jail for Hong Kong district council | Hong Kong activist Joshua Wong sentenced to 1
- LH044 (FOLLOW_UP_SAME_STORYLINE, G2, D710): Trump administration recognises significance  | Rubio lands in India for trade diplomacy
- LH052 (DIFFERENT, G2, D515): Colombia, governo De la Espriella chiede di e | Colombia vive su primer paro nacional contra 
- LH062 (FOLLOW_UP_SAME_STORYLINE, G2, D692): The kingmakers who could determine Israel’s e | Arab News | Netanyahu pushes small right-wing
- LH067 (DIFFERENT, G2, D1763): Israeli army arrests 10 Palestinians in raids | Arab News | Palestinian families self-demolis
- LH075 (FOLLOW_UP_SAME_STORYLINE, G2, D397): ‘These attacks must cease immediately’: Guter | Iran war live: Saudi coalition hits Houthi si
- LH079 (DIFFERENT, G2, D703): ‘Hybrid warfare’: Taiwan drives away 16 Chine | PLA navy followed US vessel on patrol in Sout
- LH090 (DIFFERENT, G1, D99): Russian drone crashes into Kyiv playground wi | Why Japan is looking to Ukraine’s front lines
- LH094 (FOLLOW_UP_SAME_STORYLINE, G2, D136): Malaysia repatriates 1,500 Myanmar nationals  | Myanmar leader lands in Malaysia for migrant 
- LH095 (FOLLOW_UP_SAME_STORYLINE, G2, D155): El Gobierno de Yemen anuncia una ofensiva par | Los hutíes de Yemen amenazan a las compañías 
- LH098 (FOLLOW_UP_SAME_STORYLINE, G1, D1301): Danish students join European wave of youth s | Europe's crisis of discontent: Student and co
- LH114 (FOLLOW_UP_SAME_STORYLINE, G1, D1765): Italy fines Meta $880m over photo privacy | Meta plans appeal after Italian privacy autho
- LH116 (DIFFERENT, G2, D983): EU support for Ukraine: Council mobilises €4. | Kremlin says European countries not included 
- LH120 (FOLLOW_UP_SAME_STORYLINE, G1, D1670): End to tyranny: DR Congo president Tshisekedi | Congolese president signs contested referendu
- LH127 (FOLLOW_UP_SAME_STORYLINE, G2, D983): EU support for Ukraine: Council mobilises €4. | Next aid package for Ukraine nearly ready say
- LH128 (FOLLOW_UP_SAME_STORYLINE, G2, D542): Inside Katie Zacharia's very brief White Hous | Trump press secretary Katie Zacharia never pa
- LH132 (DIFFERENT, G1, D1856): Funding cuts raise risks of trafficking and e | Kidnap, child marriage and poverty: Why milli
- LH133 (RECURRING_SEPARATE_OCCURRENCE, G2, D1763): Israeli army arrests 10 Palestinians in raids | IDF demolishes terrorists home over West Bank
- LH138 (DIFFERENT, G2, D692): The kingmakers who could determine Israel’s e | Far from fringe: How Israel’s mainstream part
- LH140 (DIFFERENT, G2, D1322): 2½ years’ jail for Hong Kong district council | Hong Kong activist Joshua Wong gets 10 more y
- LH143 (DIFFERENT, G2, D974): Drone warfare is evolving faster than armies  | A more flexible way to defend maneuver forces
- LH154 (FOLLOW_UP_SAME_STORYLINE, G2, D1184): Herzog: 'Mercoledì i dati ufficiali del voto, | Los partidos judíos de oposición en Israel ci

Over-split (gold SAME_EPISODE separated, 3):

- LH020 (SAME_EPISODE, G2, D441): El Papa será ingresado el martes para la exti | Los riesgos del viaje del papa León XIV: los 
- LH022 (SAME_EPISODE, G3, D441): El Papa será ingresado el martes para la exti | Buenas señales de León XIV: retomó las audien
- LH088 (SAME_EPISODE, G1, D1363): Los Angeles elegge una socialista come sindac | India-born leftist Nithya Raman beats incumbe


## Fragile stored fields

- Stored embedding (`raw_items.embedding`): drives G1, G3, G4. Its cosine floor already shaped how the Development chain formed; multilingual and wording differences push true same-episode pairs below any useful tau (see over-split lists).
- `item_entities` (G3): depends on NER recall and entity resolution (1 of 157 cases has no entities on one side); actor overlap is a topic signal (same leader or country) more than an occurrence signal.
- `published_at` / `fetched_at` fallback (G2, G4): fetch time stands in where publication time is missing; scrape bursts then look like events.
- Places: both sides have places in only 131/157 cases; no candidate uses them.
- Headline-only embeddings are not stored (needed to replay the production headline guard); they must be recomputed with the production model.

## Reproduce

`HF_HUB_OFFLINE=1 PYTHONPATH=<worktree> <main .venv python> guards/score_guard.py --guard guards/gN_*.py --param ... --out ...`; tests: `tests/test_guard_harness.py`.
