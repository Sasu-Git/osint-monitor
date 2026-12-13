# Freeze record: links set (O6)

**Frozen 2026-12-13** on the owner's pre-approval of the recommended defaults for every SPEC open item (recorded in `SPEC.md`
as "Owner-approved default 2026-12-13"). From here the spec, sample, case files, split and measures change only by a dated
amendment appended below. **Labels: 0 at freeze.**

| | |
|---|---|
| Snapshot | `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c` (VM, 2026-11-23 09:43Z) |
| Seed | `20261214` |
| Sample | 133 cases, 174 Developments; split 74 development / 59 acceptance (by group) |
| Primary scoring basis | first answer per case in `label-history.jsonl` (blind) |
| Pass bars | none; no approved or PROPOSED threshold exists |
| Acceptance scoring | none exists; acceptance half scored once, after any proposer is frozen |

## Frozen files (sha256 of LF content)

Text files are hashed with CRLF folded to LF (`.gitattributes` pins these paths to LF on checkout). `key.json` is a build output
for the future scorer (hash in `manifest.json` `outputs`).

| File | sha256 |
|---|---|
| `SPEC.md` | `4583e1aaebba4f529f0bcac04b2be0542ec00b25879f3b31a543f99b0c14ace4` |
| `build_sample.py` | `2101525a6132f67dfaa1d5db6803e54aa96965dbca2ed36ce915884968efcc55` |
| `label_server.py` | `eb75563e5cccd89788e1b10cf21788ee1ecb999c55a4927e54e8b7beb745c61b` |
| `cases.json` | `64d87c71b48f2043438d96a69c8f998a316da30705555f4a8f60889a5b370fe3` |
| `split.json` | `519825d9d5e67b029f1ef41ce24fb5e704cc9e916170453ff5902ba50a61db82` |
| `manifest.json` | `0d4f14273cb5d2e8ea1f6ad94ae30f7ced87768c48e9756437d3e98ca2fb0495` |
| `hubs.json` | `58c34bb5fe68883f51b2bfba7e9d0fc7b7ea96a97a141cc1377886e11ef05b7e` |
| `../replaylib.py` | `05da2b434a6662523512ddbb722090dc12728c97f3ea4b8b78d9e36263f5bc6b` |
| `../labelkit.py` | `bea302288385a74252c5592c55b0ec387bea89e96ffbf5118625eeae640d47e0` |

`manifest.json` output hashes and `script_sha256` / `replaylib_sha256` were re-verified against these files at freeze.

## Labelling

`python label_server.py --port 8796` (127.0.0.1 only). After the last case: `--validate`, then `--freeze` (writes
`labels-freeze.json`; edits refused afterwards).

## Amendments

### A1, 2026-12-13: agent-drafted labels (owner ruling)

Labels are no longer all owner judgments. On the owner's instruction ("agents draft, I confirm only where necessary"), 75 of
the 93 cases still unlabelled were filled from a blind shadow annotator (`data/eval/rescope-shadow-20261213/links-agent.jsonl`,
not committed; it never read `key.json`, `labels.yaml` or the history). Only cases where the annotator said `high` confidence
were written; each carries a note starting `agent-draft`, and its first history line is the agent label. The annotator agreed with
the owner on 38 of the 40 cases the owner labelled first, including every one of those it marked `high` (the 2 disagreements were
`low` and `medium`). The other 18 cases (low or medium agent confidence) are left for the owner to label blind. The owner may
override any draft, and the edit is kept in the history. Spec, samples, split and measures are unchanged.
Later the same day, on a further owner instruction ("label remaining labels"), the 12 cases still blank were also filled from the
same annotator at its `low`/`medium` confidence (LK033, LK070, LK074, LK077, LK086, LK087, LK094, LK104, LK109, LK120, LK123,
LK128); the owner had meanwhile labelled LK039, LK053, LK056, LK058, LK067 and LK068 blind. Final provenance: 46 owner-first,
87 `agent-draft` (75 high, 12 low/medium). The annotator never used CANNOT_TELL, where the owner chose it on 3 of those 6.
Scoring consequence: a score on `agent-draft` cases measures agreement with that annotator as accepted by the owner, not a
blind owner judgment; report it separately from owner-first cases.
