# Freeze record: history set (O5)

**Frozen 2026-12-13** on the owner's pre-approval of the recommended defaults for every SPEC open item (recorded in `SPEC.md`
as "Owner-approved default 2026-12-13"). From here the spec, sample, case files, split and measures change only by a dated
amendment appended below. **Labels: 0 at freeze.**

| | |
|---|---|
| Snapshot | `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c` (VM, 2026-11-23 09:43Z) |
| Seed | `20261216` |
| Sample | 30 cases; split 15 development / 15 acceptance |
| Primary scoring basis | first answer per case in `label-history.jsonl` (blind) |
| Pass bars | none; no approved or PROPOSED threshold exists |
| Acceptance scoring | none exists; acceptance half scored once, after any proposer is frozen |

## Frozen files (sha256 of LF content)

Text files are hashed with CRLF folded to LF (`.gitattributes` pins these paths to LF on checkout). `key.json` is a build output
for the future scorer (hash in `manifest.json` `outputs`).

| File | sha256 |
|---|---|
| `SPEC.md` | `06d6b3268950038609690d7d45e9529c775eecbed0bb2f16665e9b9a1083c7eb` |
| `build_sample.py` | `e83c3503056b0338bdfe744735a4a5e48809345ab815741ec587e890456d4cab` |
| `label_server.py` | `44f98d4c44767ed19d7e49b05f527fbcdba3aa9c395e39a09988940682b3c7bd` |
| `cases.json` | `5f783703d945cc61a4237619bbfa40eb3674d70b9c225a97ae489b71fe019b14` |
| `split.json` | `a94b769a9435a2da48c97f700e56fbf139b1112ab5ee85282656d70cc537553b` |
| `manifest.json` | `fff3ff560d822ea75958da2426245c09afad14ec685cd5fc2af9d19671dbb441` |
| `../replaylib.py` | `05da2b434a6662523512ddbb722090dc12728c97f3ea4b8b78d9e36263f5bc6b` |
| `../labelkit.py` | `bea302288385a74252c5592c55b0ec387bea89e96ffbf5118625eeae640d47e0` |

`manifest.json` output hashes and `script_sha256` / `replaylib_sha256` were re-verified against these files at freeze.

## Labelling

`python label_server.py --port 8798` (127.0.0.1 only). After the last case: `--validate`, then `--freeze` (writes
`labels-freeze.json`; edits refused afterwards).

## Amendments

### A1, 2026-12-13: `explains` requires cause or background (owner ruling)

Clarifies the `explains` mark; `SPEC.md`, case files, split and measures are unchanged (hashes above still hold). An earlier
report counts as `explains` only if it supplies cause, background or precedent for why the development happened or what
changed. A report that only announces, previews or restates the same event, without such cause or background, is not
`explains`; mark it `partial` if it gives some relevant background, otherwise `irrelevant`. Made with 1 of 30 cases labelled
(HX001); that label is unaffected by this ruling and the blind first-answer basis is unchanged.
