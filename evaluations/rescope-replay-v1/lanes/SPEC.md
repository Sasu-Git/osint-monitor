# Surfacing lane set (O8): SPEC

**Status: FROZEN 2026-12-13** (owner pre-approved the recommended defaults, section 8). Nothing is labelled or scored. Changes only
by a dated amendment in `SPEC-FREEZE.md`. Governing text: `docs/upstream/RESCOPE-20261213-v2.md` sections 2.3, 3, 7 (O7, O8).

## 1. Purpose

O8 requires about 50 Developments judged by the owner before any model proposes lanes. This set holds those cases and defines how
a future proposer is compared with the owner. No proposer, classifier or threshold is built here.

## 2. Case

One stored Development. The page shows its reports (earliest 5 and latest 3 when it has more than 8) with outlet, publication
time, headline and lead (<= 600 chars), the total report count, first and last report time, and the stored independent-origin count
(`events.source_count`, labelled as a stored system count). It never shows rank, type, class, region, summary, why-it-matters or any
other system output. Snapshot and verification as in `links/SPEC.md` section 2. Seed `20261215`.

## 3. Sampling

Frame: Developments of the snapshot minus the 104 long-horizon Developments (2,076 eligible), stored `confidence_class` in
confirmed / probable / possible. `disputed` (6) is out of frame. Quotas: confirmed 20, probable 20, possible 10 (pools 850, 1,211, 10:
every possible Development is drawn). Within a class, cells = size tier (2-3, 4-10, 11+ reports) x stored region (russia, middle_east,
china, iran, africa, north_korea, unassigned = 63% of Developments); round-robin over cells in seeded order. Class, tier and
region are sampling aids in `key.json`, never shown.

Drawn: 50 (confirmed 20, probable 20, possible 10). Size: 2-3 reports 22, 4-10 18, 11+ 10. Regions: africa 6, china 9, iran 7,
middle_east 5, north_korea 4, russia 7, unassigned 12.

## 4. Split

Development 25 / acceptance 25 (`split.json`); cases sharing a Situation stay together; balanced by class (10/10, 10/10, 5/5).
**No acceptance scoring exists.** Acceptance is scored once, after any proposer is frozen.

## 5. Labels

- `lane`: MAIN_UPDATE | NOTABLE | AWAITING_CORROBORATION (v2 section 2.3).
- `changes_assessment`: yes | no | unclear.
- `high_consequence`: multi-select of T1, T2, T3, T4, T5, T7, or NONE (NONE cannot be combined). T6 is a logged flag only (owner
  amendment) and is not offered. Trigger texts are on the page (T3 = reported deaths >= 25, maximum stated toll, never summed).
- `note`: free text, optional.

Every save is appended to `label-history.jsonl`; the first answer is the blind primary basis. Port 8797, 127.0.0.1 only.

## 6. Measures (defined, not run)

A future proposer emits, per case, a lane, a changes_assessment value and a trigger set. Against the owner labels:
- **Per-lane agreement**: for each owner lane L, share of owner-L cases the proposer assigns to L (recall of the lane), and for
  each proposed lane, share whose owner lane matches (precision of the lane); counts beside rates; Wilson 95% intervals.
- **Confusion counts**: the 3x3 owner-lane by proposed-lane table, overall and by corroboration class and size tier.
- **changes_assessment agreement** (yes/no; `unclear` reported separately) and **trigger agreement** per trigger (hit, miss,
  extra), reported per trigger with counts.
- Also: share of owner MAIN_UPDATE cases the proposer sends to AWAITING_CORROBORATION (missed material changes).
- **No pass bars.** No approved or PROPOSED threshold exists; metrics carry no verdict. Rates on 25-case halves are wide; do not
  read an aggregate accuracy figure.

## 7. Overlap

The 104 long-horizon Developments are excluded. Sealed holdouts are not touched.

## 8. Open items, resolved

All "Owner-approved default 2026-12-13".

1. `disputed` Developments (6) out of frame. Reason: no lane meaning in v2; too few to stratify.
2. possible stratum is all 10 available Developments. Reason: the pool is exactly 10.
3. Region uses the stored value with "unassigned" as a stratum. Reason: no other label-free region exists.
4. Stored origin count is shown, labelled as a system count. Reason: the brief requires it; it is not rank or type.
5. T6 not offered; NONE required when no trigger applies. Reason: owner amendment; avoids blank-versus-none ambiguity.
6. Large Developments show earliest 5 and latest 3 reports. Reason: bounded page, keeps first and latest change visible.
