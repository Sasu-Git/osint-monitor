# Historical-context set (O5): SPEC

**Status: FROZEN 2026-12-13** (owner pre-approved the recommended defaults, section 8). Nothing is labelled or scored. Changes only
by a dated amendment in `SPEC-FREEZE.md`. Governing text: `docs/upstream/RESCOPE-20261213-v2.md` sections 2.3, 5, 7 (O5).

## 1. Purpose

O5 makes entity, time and embedding retrieval a flagged supplement that must be validated on reviewed examples citing the exact
historical passage. This set gives the owner 30 cases to mark and defines precision@k for a future retriever. No retriever is built.

## 2. Case

One recent stored Development R (earliest 2 and latest 2 reports shown, with the report count and first/last time) plus 5 candidate
earlier reports (raw items) published strictly before R's earliest report, within the prior 90 days, not members of R, with a
headline of >= 20 characters and a normalised title differing from every R headline and from the other candidates:
- 2 by shared principals: items mentioning R's non-hub PERSON/ORG principals (hubs and entity keys as in `links/SPEC.md` section 3);
  rank: most shared principals, then most recent;
- 2 by embedding: highest cosine of the item embedding to R's centroid, not already chosen;
- 1 random: seeded draw from the remaining prior pool.
Candidate order is shuffled; the retrieval source is only in `key.json` (with scores and an `also_retrieved_by` note). Seed `20261216`.
Snapshot as in `links/SPEC.md` section 2.

## 3. Sampling

R: not a long-horizon Development, >= 3 reports, embedded, >= 1 non-hub PERSON/ORG principal, earliest report >= 30 days after the
snapshot's first item (so history exists), prior pool >= 50 items, and all five slots fillable. Size tiers 3-5 (202), 6-10 (95),
11+ (87) reports, 10 cases each = **30 cases**. The snapshot starts 2026-09-23 and R opens from 2026-10-23, so the real look-back
is 30 to about 57 days, not 90.

## 4. Split

Development 15 / acceptance 15 (5/5 per tier); cases sharing a Development, a Situation or a candidate item stay together.
**No acceptance scoring exists.** Acceptance is scored once, after any retriever is frozen.

## 5. Labels

Per candidate: `explains` | `partial` | `irrelevant`. For explains and partial, a required explaining passage: one excerpt per line,
each a verbatim (case- and whitespace-insensitive) excerpt of that candidate's headline or lead. Case-level note optional. Every save
is appended to `label-history.jsonl`; first answer is the blind primary basis. Port 8798, 127.0.0.1 only.

## 6. Measures (defined, not run)

A future retriever returns a ranked list per case. Relevant = owner mark `explains` (strict) and `explains` or `partial` (lenient),
both reported.
- **precision@k** for k = 1, 3, 5 over the case's 5 shown candidates: relevant items in the retriever's top k / k, macro-averaged over
  cases, with Wilson 95% intervals on the pooled counts and the case-level counts beside them.
- **Per-source yield**: share of principal, embedding and random candidates marked relevant (the random row is the base rate).
- Candidates the retriever did not return are scored as not retrieved; only the 5 shown candidates carry owner marks, so recall
  of the full history is not measurable.
- **No pass bars.** No approved or PROPOSED threshold exists; metrics carry no verdict.

## 7. Overlap

The 104 long-horizon Developments are not used as R. Sealed holdouts are not touched.

## 8. Open items, resolved

All "Owner-approved default 2026-12-13".

1. O5 says "about 30, drawn from development-split FOLLOW_UP pairs": instead a seeded stratified draw of 30 Developments. Reason: reading
   long-horizon labels is out of scope for this build and those Developments are excluded.
2. 90-day look-back is clipped by the snapshot (real 30-57 days). Reason: the snapshot is the only frozen input.
3. Principal ties broken by recency. Reason: deterministic and favours nearby history.
4. GDELT metadata stubs shown as empty leads. Reason: they carry no text; headline stays.
5. Candidates are items, not Developments. Reason: items are the evidence layer.
