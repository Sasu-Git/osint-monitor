# Surfacing-lane prototype, development half (RESULTS-DEV)

Scope: 25 development cases of `evaluations/rescope-replay-v1/lanes` (owner labels, first blind answer). No acceptance case or label
was loaded (`common.py` filters by `split.json`; test `test_dev_only_loaders_never_return_acceptance`). Snapshot
`gold-snap.db` sha256 `7463859a...964c3c` verified, backup-API copy. No pass bars exist: **no verdicts**. Rates on 25 cases are wide.

Code, prompt `l1-v1` and tests were committed (67b0638) before any run. Detectors and prompt were not changed after the first scored run.
The only post-freeze edit: `l1.py` reads the Ollama URL from env `OLLAMA_URL` (endpoint only; prompt unchanged).
Reproduce: `run_features.py`, `run_l1.py`, `score.py` (PYTHONPATH=worktree, HF_HUB_OFFLINE=1). Outputs: `features-dev.json`, `l1-dev.json`, `scores-dev.json`.

## Method notes
- Lineages: product `assess_confidence` origins (supporting, non-commentary) + O1 speaker-collapse proxy (`lineage.py`). Threshold 3 when T1-T5 or T7 fired, else 2; T6 flag only.
- Triggers: English closed-list regex proxies over all member items (`triggers.py`); fired passages are in `features-dev.json`.
- L0: MAIN if T1-T5 fired or >= N lineages first seen within 24 h of the Development's last report; else NOTABLE. N = 1 chosen on these same 25 dev cases (optimistic, sweep below).
- L1: qwen3:4b, temp 0, seed 0, think off, JSON, sees the same earliest-5/latest-3 headlines+leads (<=300 chars) the owner saw. Pipeline lane = AWAITING step first, then proposer.
- Environment: port 11434 was a WSL relay without qwen3:4b after the restart. I started the Windows `ollama serve` on 127.0.0.1:11435 (v0.40.22, existing local model, no download) and stopped it after the run.

## AWAITING step alone (mechanical: lineages < threshold; threshold 3 when T1-T5/T7 fired, else 2)

- accuracy 21/25 = 0.84 [0.65, 0.94]
- owner AWAITING recall 7/9 = 0.78 [0.45, 0.94]; precision of AWAITING 7/9 = 0.78 [0.45, 0.94]
- 2x2 (rows owner, cols step): AWAITING/aw 7, AWAITING/not 2, other/aw 2, other/not 14

Variants (descriptive): threshold fixed 2 (no trigger raise): 21/25 = 0.84 [0.65, 0.94]; no O1 collapse, trigger raise: 21/25 = 0.84 [0.65, 0.94]; stored source_count, trigger raise: 21/25 = 0.84 [0.65, 0.94]; stored source_count, fixed 2: 21/25 = 0.84 [0.65, 0.94]

Owner AWAITING cases and the step input:

| case | owner | lineages | no-collapse | stored source_count | fired | threshold | step |
|---|---|---|---|---|---|---|---|
| LN001 | AWAIT | 2 | 2 | 2 | T4 | 3 | AWAIT |
| LN003 | MAIN | 2 | 2 | 2 | T4 | 3 | AWAIT |
| LN005 | MAIN | 4 | 4 | 4 | T7 | 3 | pass |
| LN007 | AWAIT | 1 | 1 | 1 | - | 2 | AWAIT |
| LN009 | MAIN | 4 | 4 | 4 | - | 2 | pass |
| LN013 | MAIN | 4 | 4 | 4 | - | 2 | pass |
| LN019 | MAIN | 2 | 2 | 2 | - | 2 | pass |
| LN021 | NOTABLE | 3 | 3 | 3 | T3 | 3 | pass |
| LN023 | MAIN | 3 | 3 | 3 | - | 2 | pass |
| LN024 | MAIN | 3 | 3 | 3 | - | 2 | pass |
| LN027 | NOTABLE | 2 | 2 | 2 | T4 | 3 | AWAIT |
| LN029 | NOTABLE | 7 | 7 | 7 | - | 2 | pass |
| LN032 | AWAIT | 2 | 2 | 2 | - | 2 | pass |
| LN033 | MAIN | 2 | 2 | 2 | - | 2 | pass |
| LN036 | NOTABLE | 2 | 2 | 2 | - | 2 | pass |
| LN037 | MAIN | 3 | 3 | 3 | - | 2 | pass |
| LN039 | AWAIT | 2 | 2 | 2 | T3 | 3 | AWAIT |
| LN040 | NOTABLE | 2 | 2 | 2 | - | 2 | pass |
| LN041 | MAIN | 4 | 4 | 4 | - | 2 | pass |
| LN042 | AWAIT | 1 | 1 | 1 | - | 2 | AWAIT |
| LN043 | MAIN | 2 | 2 | 2 | - | 2 | pass |
| LN044 | AWAIT | 8 | 8 | 8 | T5 | 3 | pass |
| LN045 | AWAIT | 1 | 1 | 1 | - | 2 | AWAIT |
| LN047 | AWAIT | 1 | 1 | 1 | - | 2 | AWAIT |
| LN050 | AWAIT | 1 | 1 | 1 | - | 2 | AWAIT |

## L0 N selection (development only; 14 cases that pass the step and are owner MAIN/NOTABLE)

| N | correct MAIN/NOTABLE |
|---|---|
| 1 | 10/14 |
| 2 | 9/14 |
| 3 | 7/14 |
| 4 | 4/14 |
| 5 | 3/14 |
| 6 | 3/14 |
| 7 | 3/14 |
| 8 | 3/14 |

Chosen N = 1 (highest dev accuracy, ties to smallest N). Chosen on the same 25 cases it is scored on: optimistic.

## Pipeline lane confusion, L0 (rules) (25 cases scored)

| owner \ proposed | MAIN | NOTABLE | AWAIT | n |
|---|---|---|---|---|
| MAIN | 9 | 1 | 1 | 11 |
| NOTABLE | 3 | 1 | 1 | 5 |
| AWAIT | 1 | 1 | 7 | 9 |

| lane | recall (owner-L -> L) | precision (proposed L -> owner L) |
|---|---|---|
| MAIN | 9/11 = 0.82 [0.52, 0.95] | 9/13 = 0.69 [0.42, 0.87] |
| NOTABLE | 1/5 = 0.20 [0.04, 0.62] | 1/3 = 0.33 [0.06, 0.79] |
| AWAIT | 7/9 = 0.78 [0.45, 0.94] | 7/9 = 0.78 [0.45, 0.94] |

Owner MAIN sent to AWAITING (missed material changes): 1/11 = 0.09 [0.02, 0.38]

| stored class | n | lane correct |
|---|---|---|
| confirmed | 10 | 7 |
| probable | 10 | 5 |
| possible | 5 | 5 |

| size tier | n | lane correct |
|---|---|---|
| S_2_3 | 8 | 7 |
| M_4_10 | 11 | 8 |
| L_11_plus | 6 | 2 |

## Pipeline lane confusion, L1 (qwen3:4b) (25 cases scored)

| owner \ proposed | MAIN | NOTABLE | AWAIT | n |
|---|---|---|---|---|
| MAIN | 10 | 0 | 1 | 11 |
| NOTABLE | 3 | 1 | 1 | 5 |
| AWAIT | 2 | 0 | 7 | 9 |

| lane | recall (owner-L -> L) | precision (proposed L -> owner L) |
|---|---|---|
| MAIN | 10/11 = 0.91 [0.62, 0.98] | 10/15 = 0.67 [0.42, 0.85] |
| NOTABLE | 1/5 = 0.20 [0.04, 0.62] | 1/1 = 1.00 [0.21, 1.00] |
| AWAIT | 7/9 = 0.78 [0.45, 0.94] | 7/9 = 0.78 [0.45, 0.94] |

Owner MAIN sent to AWAITING (missed material changes): 1/11 = 0.09 [0.02, 0.38]

| stored class | n | lane correct |
|---|---|---|
| confirmed | 10 | 7 |
| probable | 10 | 6 |
| possible | 5 | 5 |

| size tier | n | lane correct |
|---|---|---|
| S_2_3 | 8 | 7 |
| M_4_10 | 11 | 9 |
| L_11_plus | 6 | 2 |

## MAIN vs NOTABLE, proposer alone (owner MAIN/NOTABLE cases, any step result)

- L0: 11/16 = 0.69 [0.44, 0.86]; proposed MAIN 14 of 16; owner MAIN 11
- L1: 12/16 = 0.75 [0.51, 0.90]; proposed MAIN 15 of 16; owner MAIN 11

## Trigger agreement vs owner high_consequence (T6 not offered to the owner)

| trigger | owner has | detected | hit | miss | extra | recall | precision |
|---|---|---|---|---|---|---|---|
| T1 | 0 | 0 | 0 | 0 | 0 | n/a | n/a |
| T2 | 0 | 0 | 0 | 0 | 0 | n/a | n/a |
| T3 | 2 | 2 | 2 | 0 | 0 | 2/2 = 1.00 [0.34, 1.00] | 2/2 = 1.00 [0.34, 1.00] |
| T4 | 3 | 3 | 1 | 2 | 2 | 1/3 = 0.33 [0.06, 0.79] | 1/3 = 0.33 [0.06, 0.79] |
| T5 | 1 | 1 | 0 | 1 | 1 | 0/1 = 0.00 [0.00, 0.79] | 0/1 = 0.00 [0.00, 0.79] |
| T7 | 2 | 1 | 1 | 1 | 0 | 1/2 = 0.50 [0.09, 0.91] | 1/1 = 1.00 [0.21, 1.00] |

Owner NONE: 18 cases; detector fired nothing on 15 of them. T6 flag set on 9/25 cases (logged only).

## changes_assessment agreement

- L0 (derived: MAIN->yes, NOTABLE->no): yes/no agreement 10/21 = 0.48 [0.28, 0.68]; owner `unclear` 4 cases, proposer said {'None': 2, 'yes': 2}
- L1 (own output): yes/no agreement 16/21 = 0.76 [0.55, 0.89]; owner `unclear` 4 cases, proposer said {'yes': 4}
- owner distribution: {'unclear': 4, 'yes': 15, 'no': 6}

## L1 output quality, latency, memory

- calls 25, parsed 25, failures Counter()
- reason contains a quote: 0/25; quotes found verbatim in shown text: 0/0
- wall latency s: median 35.6, p90 57.0, max 102.9, total 1054; first call (includes model load) 55.6, load_duration 17.43
- prompt tokens median 613; generated tokens median 46
- process working set MB (peak over calls, tasklist): {'ollama app.exe:24104': 18.3, 'ollama.exe:33096': 38.5, 'llama-server.exe:5404': 4447.0, 'ollama.exe:26960': 14.3, 'ollama.exe:30936': 16.2, 'ollama.exe:34448': 14.4, 'ollama.exe:16692': 14.4, 'ollama.exe:19184': 14.4, 'ollama.exe:34196': 16.6}
- /api/ps after run: [{'name': 'qwen3:4b', 'size': 3888675552, 'size_vram': 0}]
- run elapsed 1312.7 s; stopped early: False

L1 per case:

| case | owner | L1 lane | L1 changes | quote ok | reason |
|---|---|---|---|---|---|
| LN001 | AWAIT | MAIN_UPDATE | yes | None | Iran issues serious warning to US military forces in Middle East |
| LN003 | MAIN | MAIN_UPDATE | yes | None | Iran claims Strait of Hormuz control, warns US warships against entering Persian Gulf amid fresh strike threat |
| LN005 | MAIN | MAIN_UPDATE | yes | None | North Korea fires 'around a dozen' ballistic missiles amid rising tensions with South Korea |
| LN007 | AWAIT | MAIN_UPDATE | yes | None | Trump's AI rebrand causes 'unprecedented' demand for Slovenian website names |
| LN009 | MAIN | MAIN_UPDATE | yes | None | The United Nations chief called on countries on Monday to impose binding rules on the use of 'merciless' lethal autonomous weapons systems,  |
| LN013 | MAIN | MAIN_UPDATE | yes | None | Polonia, quindicenne uccide una persona e ne ferisce altre due in una scuola elementare |
| LN019 | MAIN | MAIN_UPDATE | yes | None | The EU has committed to supporting Ukraine's goal of closing accession talks by the end of 2028, but says reforms must accelerate to meet th |
| LN021 | NOTABLE | MAIN_UPDATE | yes | None | Ethiopian gov’t-aligned group claims close to full control of Tigray region |
| LN023 | MAIN | MAIN_UPDATE | yes | None | IAEA says it cannot verify whether an underground Iranian enrichment plant contains nuclear material. |
| LN024 | MAIN | MAIN_UPDATE | yes | None | Vance ha scritto al segretario del Consiglio supremo per la sicurezza nazionale dell'Iran, Mohsen Rezaei, nel tentativo di far ripartire i n |
| LN027 | NOTABLE | MAIN_UPDATE | yes | None | China has upgraded its VT-4 series main battle tank with cutting-edge technologies aimed at the international market, newly surfaced photos  |
| LN029 | NOTABLE | MAIN_UPDATE | yes | None | Polish PM Donald Tusk calls for restraint, urging unity after deadly Krakow attack linked to far-right ideology. |
| LN032 | AWAIT | MAIN_UPDATE | yes | None | The US cut Cuba off from the worlds oil. Now it runs on American fuel. |
| LN033 | MAIN | MAIN_UPDATE | yes | None | Civilians in Sudan’s El Obeid live in constant fear of drone attacks by the Rapid Support Forces (RSF) and of a wave of arbitrary arrests by |
| LN036 | NOTABLE | MAIN_UPDATE | yes | None | A newly released photograph in a US intelligence report has offered a rare glimpse of what is widely believed to be China’s secret Shenlong  |
| LN037 | MAIN | MAIN_UPDATE | yes | None | Los hutíes de Yemen aseguran haber atacado con misiles el aeropuerto de Riad e instalaciones petroleras saudíes |
| LN039 | AWAIT | MAIN_UPDATE | yes | None | Smoke from wildfires killed 3,500 people in Indonesia in September: Report |
| LN040 | NOTABLE | NOTABLE | no | None | Real Madrid's Vinícius Jr sends surprise message to boy who lost his legs in Sudan's war |
| LN041 | MAIN | MAIN_UPDATE | yes | None | Drone strikes hit homes, UN premises in Sudans capital |
| LN042 | AWAIT | MAIN_UPDATE | yes | None | US FCC head says controversial Trump ads do not raise concerns |
| LN043 | MAIN | MAIN_UPDATE | yes | None | Houthi missile fired towards Riyadh damages skyscraper |
| LN044 | AWAIT | MAIN_UPDATE | yes | None | La dirigente opositora venezolana María Corina Machado ha planteado la fecha del 24 de julio de 2027 como fecha para la celebracion de elecc |
| LN045 | AWAIT | MAIN_UPDATE | yes | None | Vance accusa Microsoft di frode sui visti, stop ai programmi sulle green card |
| LN047 | AWAIT | MAIN_UPDATE | yes | None | Putin signs decree adding 15,500 troops to Russian army |
| LN050 | AWAIT | MAIN_UPDATE | yes | None | Vladimir Uglev, uno dei creatori del Novichok, è morto all'età di 81 anni. |

## Findings and failure modes
- **L1 is degenerate**: MAIN on 24/25 cases (NOTABLE only LN040), changes_assessment yes on 24/25. Its MAIN recall (10/11) comes from saying MAIN to nearly everything; MAIN precision 10/15, NOTABLE recall 1/5.
- L1 reason ignored the "quote in double quotes" instruction: 0/25 reasons contain quotation marks; they restate one headline, so the quote check is untestable (0/0). Parsing: 25/25 valid JSON.
- L0 also over-proposes MAIN (13 of 25 pipeline lanes) because N = 1 fires on almost any Development with a recent new lineage; NOTABLE recall 1/5. Higher N lowers accuracy (sweep).
- AWAITING step: 4 errors. LN044 (owner AWAIT, 8 lineages, T5 fired) and LN032 (owner AWAIT, 2 lineages, no trigger) pass; LN003 and LN027 (T4 fired, 2 lineages) are sent to AWAITING but owner says MAIN/NOTABLE. The trigger raise changes no case versus a fixed 2 (variants identical in accuracy), so the dev half cannot distinguish them. Collapse changed no lineage count on dev. Owner AWAITING seems to reflect source quality/single outlet-type judgments beyond counts (LN044, LN032).
- Triggers: T3 2/2 hit, 0 extra; T7 1/2 hit, 0 extra; T4 1/3 hit with 2 extra (over-fires on war-context headlines); T5 0/1 with 1 extra; T1 and T2 have no owner cases (no verdict possible). Fired 15 of 18 owner-NONE cases clean. T6 flag set on 9/25.
- changes_assessment: L1 16/21 yes/no agreement, but it says "yes" to all 4 owner-`unclear`; L0 derived 10/21.
- Latency (qwen3:4b, CPU: size_vram 0, other agents may have shared the CPU): median 35.6 s, p90 57.0 s, max 102.9 s per case; 1,054 s of calls, 1,313 s elapsed for 25 cases. llama-server working set peak 4,447 MB (model size 3.89 GB per /api/ps).
