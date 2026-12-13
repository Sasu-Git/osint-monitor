# Freeze record: lanes set (O8)

**Frozen 2026-12-13** on the owner's pre-approval of the recommended defaults for every SPEC open item (recorded in `SPEC.md`
as "Owner-approved default 2026-12-13"). From here the spec, sample, case files, split and measures change only by a dated
amendment appended below. **Labels: 0 at freeze.**

| | |
|---|---|
| Snapshot | `7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c` (VM, 2026-11-23 09:43Z) |
| Seed | `20261215` |
| Sample | 50 cases; split 25 development / 25 acceptance |
| Primary scoring basis | first answer per case in `label-history.jsonl` (blind) |
| Pass bars | none; no approved or PROPOSED threshold exists |
| Acceptance scoring | none exists; acceptance half scored once, after any proposer is frozen |

## Frozen files (sha256 of LF content)

Text files are hashed with CRLF folded to LF (`.gitattributes` pins these paths to LF on checkout). `key.json` is a build output
for the future scorer (hash in `manifest.json` `outputs`).

| File | sha256 |
|---|---|
| `SPEC.md` | `751581339766657f189ab106fba4b8e51a0c4c396274c8fe7d6ddae30b184ec4` |
| `build_sample.py` | `7486d2fe0c300af29e4562510087a186e23250655c0b5ed72efa6cc08fba8be3` |
| `label_server.py` | `29180d3536220c98a55235880e5f89018dd7a4f53b955387e1d159b6b4eec5fc` |
| `cases.json` | `bc0335fedbc6feea8443eb295c55ce86eacba0c1dcff0ff9c8c46b46cbfa54c3` |
| `split.json` | `147f49dc2ae0d82f9cbfcfef909e5390908b736e1bd3fb56652a53208bef684f` |
| `manifest.json` | `3bdcc78d7bcdf42bb67e30ed3cccf5dccb97907fe8147a7a8ba9cb1f51b75775` |
| `../replaylib.py` | `05da2b434a6662523512ddbb722090dc12728c97f3ea4b8b78d9e36263f5bc6b` |
| `../labelkit.py` | `bea302288385a74252c5592c55b0ec387bea89e96ffbf5118625eeae640d47e0` |

`manifest.json` output hashes and `script_sha256` / `replaylib_sha256` were re-verified against these files at freeze.

## Labelling

`python label_server.py --port 8797` (127.0.0.1 only). After the last case: `--validate`, then `--freeze` (writes
`labels-freeze.json`; edits refused afterwards).

## Amendments

None.
