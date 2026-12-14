# Frozen proposer for the one-time acceptance run (2026-12-14)

Frozen after ACCEPTANCE-BARS.md (commit 1b3c5f6) and before any acceptance run or score. No acceptance output exists at this commit.
System: loose candidate rule (>= 1 shared non-hub PERSON/ORG principal, <= 30 d, frozen hubs) then P1. Prompt version p1-v1 (prompt text first committed in eba10bc).
Model: qwen3:4b, ollama digest/ID 359d7dd4bcda (ollama 0.24.0 server; options temperature 0, seed 0, num_ctx 8192, num_predict 220, think off).
Run via run_acceptance.py (new runner reusing run_links.pair_context and proposers.p1_propose; it reads cases.json, key.json ids only, split.json; never labels).

| File | sha256 (CRLF folded to LF) |
|---|---|
| `prompt.py` | `17559e1017fc3e882bdd1007e940adfdedf6b238c724013539641e4afd129eea` |
| `proposers.py` | `847652df00a25523701fa661c28d1aa82c319bf6820f844c65920a82f2cb5bfe` |
| `candidates.py` | `4ba2d53f52155007fa989afe0d29971fd41849481670b9d6016c24f9bb9b5870` |
| `evidence.py` | `bb30388a32adbfd57718d4ff331d76868c3241548e84be8096dd18b08fae45e2` |
| `run_links.py` | `80f83ced5d2b58326544915c3046cfe8f9c64265516e80d512fe1eab9e554688` |
| `run_acceptance.py` | `0f851392ca9d696208783b84e2b3efd9b64c20ef76baf253f97f4242a2cd10ba` |
| `common.py` | `7c170dc203edaa67e4285189aa5de9a5bc9f831fb222ed30eaf50bf2b707ce53` |
| `data.py` | `97fcd66fdec228041e058463fc230a25af935edec9b0beb54756d7c3e0b616e6` |
| `../rescope-replay-v1/replaylib.py` | `05da2b434a6662523512ddbb722090dc12728c97f3ea4b8b78d9e36263f5bc6b` |
| `../rescope-replay-v1/links/hubs.json` | `58c34bb5fe68883f51b2bfba7e9d0fc7b7ea96a97a141cc1377886e11ef05b7e` |
| `../rescope-replay-v1/links/cases.json` | `64d87c71b48f2043438d96a69c8f998a316da30705555f4a8f60889a5b370fe3` |
| `../rescope-replay-v1/links/split.json` | `519825d9d5e67b029f1ef41ce24fb5e704cc9e916170453ff5902ba50a61db82` |
| `../rescope-replay-v1/links/key.json` | `f925fc6762096b90f0c34b87eb7d9be976d49f33b6f0dd0cd08c02045edc8206` |

Snapshot sha256 7463859a4f3537eb29447a755f252dbebc80cc01a1d855739c57b10489964c3c (verified by replaylib.open_snapshot at run start).
