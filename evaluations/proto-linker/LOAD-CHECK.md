# Load check: loose candidate rule (b) + P1 filter (2026-12-14)

Read-only. Snapshot gold-snap.db sha256 7463859a...964c3c verified, backup-API copy. Script `load_check.py` (commit 204380a, written before any run);
inputs unchanged: candidates.py, evidence.py, proposers.py, prompt.py (p1-v1). Outputs: `outputs/load-check-counts.json`, `outputs/load-check-p1.json`,
`outputs/load-check-p1.jsonl` (per-pair label, quote, shown items), `outputs/load-check-p1.log`. No acceptance read: replay-v1 pairs excluded by matching
cases.json item text against stratum-blind representative() output; key.json and labels never opened. No verdict: no approved or PROPOSED threshold exists.

## 1. Candidates a day (loose: >= 1 shared non-hub PERSON/ORG principal, A.t0 < B.t0 <= 30 d, counted on B.t0 date)
Snapshot 2026-09-23..2026-11-23, 2180 Developments, 32 eligible days (2026-10-23..2026-11-23, >= 30 d look-back), 1222 pairs, 0 zero days.
Median 25.5, mean 26.9, p90 46, max 80 (2026-11-16).

## 2. P1 on all candidates of 3 days (seed 20261214, sampled among eligible days with >= 1 candidate: 2026-10-28, 2026-11-11, 2026-11-13)
Excluded replay-v1 pairs: 2 per day (6 total). Parse failures: 0 (all 98 replies parsed).
| day | candidates | run | SAME | FOLLOW | RECUR | DIFFERENT | PENDING (all no_quote) | proposals | over cap 20 |
|---|---|---|---|---|---|---|---|---|---|
| 10-28 | 39 | 37 | 0 | 0 | 0 | 35 | 2 | 0 | 0 |
| 11-11 | 42 | 40 | 1 | 2 | 0 | 36 | 1 | 3 | 0 |
| 11-13 | 23 | 21 | 0 | 0 | 0 | 20 | 1 | 0 | 0 |
| all | 104 | 98 | 1 | 2 | 0 | 91 | 4 | 3 | 0 |
Proposal rate 3/98 (3.1%); mean 1 a day against cap 20; no day overflows. PENDING = link label without a verbatim quote of >= 15 chars (parse rule), 0 abstain, 0 CANNOT_TELL.
Extrapolation of proposals is thin (3 events): at p90 (46 a day) about 1.4; at max (80) about 2.4. The cap is not binding at this P1 rate.

## 3. Compute
Total 2518 s for 98 calls (all 3 days, one server, one at a time; includes snapshot reads and evidence extraction): 25.7 s per pair.
| day | wall s | call median s | call p90 s |
|---|---|---|---|
| 10-28 | 839 | 22.8 | 34.2 |
| 11-11 | 1276 | 28.5 | 43.1 |
| 11-13 | 403 | 17.1 | 25.6 |
| all | 2518 | 25.2 | 37.2 |
llama-server peak working set 4,437 MB (tasklist, 2 s sampling). Laptop CPU, other jobs possibly running (day 11-11 slower).
Batch hours a day at 25.7 s per pair: median 25.5 pairs = 0.18 h (655 s); p90 46 = 0.33 h; max 80 = 0.57 h. Model time for this run: 42 min (< 90 min budget; all 3 days done).

## 4. Proposals (only 3 exist; the brief asked for 10). Quotes verbatim from `load-check-p1.jsonl`. Precision not scored.
1. 2026-11-11, devs 512 -> 1713, shared benjamin netanyahu, 28 d, FOLLOW_UP. Quote (A-side lead, Spanish): "El primer ministro israelí, Benjamin Netanyahu, ha afirmado este miércoles que está en contra de un ataque contra Irán por parte de Estados Unidos o Israel de cara a las elecciones legislativas que se celebrarán el 27 de octubre, ..." (quote is from earlier side A; B is about Netanyahu election campaign and Iran).
2. 2026-11-11, devs 1240 -> 1637, shared vladimir putin, 9 d, FOLLOW_UP. Quote: "Ukrainian president meets German chancellor in Berlin, who says Russia is yet to engage seriously in peace efforts." (A: Zelensky ready to meet Putin; B: Kushner to see Putin in Moscow, Zelensky in Dublin; quote does not obviously tie A to B).
3. 2026-11-11, devs 1649 -> 1653, shared scott colom, 0 d, SAME_EPISODE. Quote: "Colom's victory makes him the first black person from Mississippi to be elected to the US Senate in more than 140 years." (both sides report the Mississippi Senate win; plausible).
Full evidence in the jsonl (a_items, b_items).
