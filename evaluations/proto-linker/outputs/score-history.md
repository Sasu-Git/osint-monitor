### owner-first (history DEV, n cases = 0)

No development case of this provenance (HX001, the only owner-first case, is in the acceptance split).

### agent-draft (history DEV, n cases = 15)

| method | relevance | P@1 | P@2 | P@3 |
|---|---|---|---|---|
| principal-overlap | strict (explains) | 0.00 (0/15; Wilson [0.00, 0.20]) | 0.00 (0/30; Wilson [0.00, 0.11]) | 0.04 (2/45; Wilson [0.01, 0.15]) |
| embedding | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| links-first (P0) | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| base rate, any candidate | strict (explains) | 5/75 = 0.07 | | |
| principal-overlap | lenient (explains or partial) | 0.40 (6/15; Wilson [0.20, 0.64]) | 0.33 (10/30; Wilson [0.19, 0.51]) | 0.42 (19/45; Wilson [0.29, 0.57]) |
| embedding | lenient (explains or partial) | 0.73 (11/15; Wilson [0.48, 0.89]) | 0.63 (19/30; Wilson [0.46, 0.78]) | 0.58 (26/45; Wilson [0.43, 0.71]) |
| links-first (P0) | lenient (explains or partial) | 0.67 (10/15; Wilson [0.42, 0.85]) | 0.67 (20/30; Wilson [0.49, 0.81]) | 0.56 (25/45; Wilson [0.41, 0.69]) |
| base rate, any candidate | lenient (explains or partial) | 29/75 = 0.39 | | |

Per-source yield (candidates shown): embedding: n 30, explains 5, explains+partial 19; principal: n 30, explains 0, explains+partial 10; random: n 15, explains 0, explains+partial 0

### combined (history DEV, n cases = 15)

| method | relevance | P@1 | P@2 | P@3 |
|---|---|---|---|---|
| principal-overlap | strict (explains) | 0.00 (0/15; Wilson [0.00, 0.20]) | 0.00 (0/30; Wilson [0.00, 0.11]) | 0.04 (2/45; Wilson [0.01, 0.15]) |
| embedding | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| links-first (P0) | strict (explains) | 0.20 (3/15; Wilson [0.07, 0.45]) | 0.17 (5/30; Wilson [0.07, 0.34]) | 0.11 (5/45; Wilson [0.05, 0.23]) |
| base rate, any candidate | strict (explains) | 5/75 = 0.07 | | |
| principal-overlap | lenient (explains or partial) | 0.40 (6/15; Wilson [0.20, 0.64]) | 0.33 (10/30; Wilson [0.19, 0.51]) | 0.42 (19/45; Wilson [0.29, 0.57]) |
| embedding | lenient (explains or partial) | 0.73 (11/15; Wilson [0.48, 0.89]) | 0.63 (19/30; Wilson [0.46, 0.78]) | 0.58 (26/45; Wilson [0.43, 0.71]) |
| links-first (P0) | lenient (explains or partial) | 0.67 (10/15; Wilson [0.42, 0.85]) | 0.67 (20/30; Wilson [0.49, 0.81]) | 0.56 (25/45; Wilson [0.41, 0.69]) |
| base rate, any candidate | lenient (explains or partial) | 29/75 = 0.39 | | |

Per-source yield (candidates shown): embedding: n 30, explains 5, explains+partial 19; principal: n 30, explains 0, explains+partial 10; random: n 15, explains 0, explains+partial 0

### agent-draft, cases with complete P1 only (history DEV, n cases = 11)

| method | relevance | P@1 | P@2 | P@3 |
|---|---|---|---|---|
| principal-overlap | strict (explains) | 0.00 (0/11; Wilson [0.00, 0.26]) | 0.00 (0/22; Wilson [0.00, 0.15]) | 0.06 (2/33; Wilson [0.02, 0.20]) |
| embedding | strict (explains) | 0.18 (2/11; Wilson [0.05, 0.48]) | 0.18 (4/22; Wilson [0.07, 0.39]) | 0.12 (4/33; Wilson [0.05, 0.27]) |
| links-first (P0) | strict (explains) | 0.18 (2/11; Wilson [0.05, 0.48]) | 0.18 (4/22; Wilson [0.07, 0.39]) | 0.12 (4/33; Wilson [0.05, 0.27]) |
| links-first (P1) | strict (explains) | 0.18 (2/11; Wilson [0.05, 0.48]) | 0.18 (4/22; Wilson [0.07, 0.39]) | 0.12 (4/33; Wilson [0.05, 0.27]) |
| base rate, any candidate | strict (explains) | 4/55 = 0.07 | | |
| principal-overlap | lenient (explains or partial) | 0.45 (5/11; Wilson [0.21, 0.72]) | 0.41 (9/22; Wilson [0.23, 0.61]) | 0.48 (16/33; Wilson [0.33, 0.65]) |
| embedding | lenient (explains or partial) | 0.73 (8/11; Wilson [0.43, 0.90]) | 0.73 (16/22; Wilson [0.52, 0.87]) | 0.67 (22/33; Wilson [0.50, 0.80]) |
| links-first (P0) | lenient (explains or partial) | 0.64 (7/11; Wilson [0.35, 0.85]) | 0.73 (16/22; Wilson [0.52, 0.87]) | 0.64 (21/33; Wilson [0.47, 0.78]) |
| links-first (P1) | lenient (explains or partial) | 0.73 (8/11; Wilson [0.43, 0.90]) | 0.68 (15/22; Wilson [0.47, 0.84]) | 0.67 (22/33; Wilson [0.50, 0.80]) |
| base rate, any candidate | lenient (explains or partial) | 25/55 = 0.45 | | |

Per-source yield (candidates shown): embedding: n 22, explains 4, explains+partial 16; principal: n 22, explains 0, explains+partial 9; random: n 11, explains 0, explains+partial 0

P0 proposed a link for 5 of 75 candidate items; P1 calls completed 59, link labels 11.