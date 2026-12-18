# Freeze record: links set v2

**Frozen 2026-12-14.** From here spec, sample, case files, split and measures change only by a dated amendment appended below. **Labels: 0 at freeze.**

| | |
|---|---|
| Snapshot | `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c` |
| Seed | `20261214` |
| Pool | 230 pairs (1,222 loose-rule pairs, 992 excluded) |
| P1 output | DIFFERENT 165, SAME_EPISODE 29, FOLLOW_UP 27, RECURRING 1, PENDING 8 |
| Sample | 129 cases: S1 57, S2 57, S3 15; acceptance-only split |
| Size check | S1 FOLLOW_UP 27 >= 25, passed |
| Scoring | none; P1 not scored against labels; bar 2 (>= 0.70) from eval/proto-linker ACCEPTANCE-BARS.md |

## Frozen files (sha256 of LF content)

| File | sha256 |
|---|---|
| `SPEC.md` | `107326e59c01057bced2f3254e9028ea30da681a7d68b0a1c8359b81f9b6a28d` |
| `p1_run.py` | `5dbe70d34111a93898944b1430fa9279d079e939ea610001f61fb82fffb3c17d` |
| `build_sample.py` | `d187c332775384143bd2c640edfebb2bcb19dc04eafab29b8f9793758dc28618` |
| `label_server.py` | `27074a5f599be214299203df5aa58d32ed587b9abf233c4f865c62cdb61be56d` |
| `labelkit.py` | `bea302288385a74252c5592c55b0ec387bea89e96ffbf5118625eeae640d47e0` |
| `pool.json` | `2d8e0ce06c0033d77f15f2d873103ed2f29ff6e5b5bf9d4df6ec33b44218df44` |
| `p1-ledger.jsonl` | `e5a5631380b022a1fbfc803a200b9e6dc8f40b080b787b677a30d88c5fe9214e` |
| `size-check.json` | `68d09c67da788f8ef708b443d4b11d22c8c00c9673c9f5f63d896c3979592514` |
| `cases.json` | `a96d03e9d2c199094961da038310d5f4d16bd96a548a85e95bef9d295a97f6f3` |
| `key.json` | `cfe3f6bb9c821216c63f2ba0e6175273223dcd33f81ff2a5f6ba418f2325209f` |
| `split.json` | `a3af8b2d704d1f4e4f3914a9644e40d5d62d8885fc9f190a24cb626790f93c5c` |
| `manifest.json` | `58b0abf8f139de09388a5692bb68535baffff697872243c3a26fcb187f6e8048` |

`manifest.json` also lists script and output hashes.

## Amendments

**A1, 2026-12-18 (owner ruling "apply, import, freeze")**

1. **Import.** The owner labelled offline in `cases_labelled.json` instead of on the label page. The file is copied
   unchanged to `owner-labels-import.json`, sha256 `58a70021348191b66ac010b2492949f04f2c4077a83751dcd5c463ba1c8adf9f`.
   - All 129 cases are present, and the shown content of every case matches `cases.json` exactly.
   - `key.json` was not opened before the import, either by the owner or by the agent.
   - `label-history.jsonl` records the owner's original answers first (the blind first answer), then the rule changes.
2. **Main-story rule.** Each side is judged by its main story, meaning at least 2 of the 3 shown reports describe it. If a
   side has no main story, the case is CANNOT_TELL. This affects 3 cases:
   - LV035: CANNOT_TELL to DIFFERENT, confidence medium.
   - LV042: CANNOT_TELL to DIFFERENT, confidence low. The same article appears in both Developments, which is a data fault.
   - LV021: RECURRING to CANNOT_TELL, confidence low.
   - LV032, LV068, LV075 and LV089 stay CANNOT_TELL.
3. **Final label counts:** DIFFERENT 70, FOLLOW_UP 32, SAME_EPISODE 19, CANNOT_TELL 5, RECURRING 3.

   Scoring basis is the final labels. The first-answer basis is reported next to it.
