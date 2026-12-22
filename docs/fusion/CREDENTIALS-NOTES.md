# Credentials: where each one should live (notes, 2026-12-22)

> ⚠️ API keys and account credentials are sensitive. Before any is shared, stored or deployed, coordinate with the
> Data & AI Team. Nothing here has been done. These are notes only.

## Owner constraint

No key is deployed or stored under the current account. If needed, the owner creates a **personal free account**,
secures it, and stores and deploys credentials from there.

**Consequence:** the production VM (`osint-daemon`, project `osint-monitor-514209`) belongs to the current account.
Putting a key in its environment file or its project's Secret Manager would store it under the current account.
So a credentialed source cannot simply be switched on on this VM.

## Hosting patterns (choose one per credential)

| | Pattern | How | Pros | Cons |
|---|---|---|---|---|
| H1 | **Separate fetcher in the personal account** | A small scheduled job (Cloud Run job / Cloud Function, or a free-tier VM) in the personal project holds the secret in *its own* Secret Manager. It fetches the source and writes plain records (JSONL) to a bucket. The production VM reads that bucket with a read-only grant, or the records are pulled over IAP. | No secret ever on the production VM or under the current account. Revocable by removing one grant. | A second deployment to run and monitor. Cross-account access must be granted deliberately. |
| H2 | **Laptop-side fetch, manual or scheduled** | The secret lives in the laptop's OS credential store (Windows Credential Manager), never in files. A local script fetches and uploads JSONL to the VM through the existing IAP path. | No cloud setup. | Runs only while the laptop is awake (the C1/C2 lesson). It is still the owner's work machine, so check that it fits company policy. |
| H3 | Env file on the production VM | `/etc/osint/daemon.env`, root:osint 0640 | Simplest | **Excluded** by the owner constraint (stored under the current account). |

Common rules for H1 and H2:
- Secrets never go into git, config YAML, logs or the status file.
- One secret per source, least scope.
- Rotate on any suspicion.
- Record each credential's owner and its renewal date.

## Per credential

| Source | Credential type | Cost / terms to check | Preferred | Why |
|---|---|---|---|---|
| **NASA FIRMS** | `MAP_KEY` (one string; free, email sign-up) | Free; rate-limited per key | **H1** | Read-only key with no account power behind it. Low risk, so it is the easiest first source to set up. It unblocks thermal corroboration (D6). |
| **ACLED** | Account email + password, swapped for an OAuth token | **Terms check first.** The free myACLED access is for non-commercial use, while company use may need a licence. A personal account used for company work may breach the terms. | **H1, only after the terms check.** Store the password in Secret Manager and keep the token in memory. | It is a full account login, not a scoped key, so it needs the strongest isolation. It also unblocks place-based conflict corroboration (D5). |
| **SAM.gov** | API key tied to a login.gov account | Free; the key expires (re-issue about every 90 days) | H1 | Its expiry needs a renewal reminder. Low value for DoD: the data arrives about 90 days late, like USAspending, which needs no key. **Consider skipping.** |
| **FAA NOTAM** | API client id/secret (FAA API portal) | Free; approval process | H1 | Covers part of the aviation scope (closures). EASA conflict-zone bulletins need no key: build those first. |
| **UN COMTRADE** | Subscription key | Free tier limited | Skip for now | Trade flows are outside the focus domains. |
| **Space-Track** | Account user + password | Free; strict terms of use (no redistribution) | Skip for now | Outside the focus domains. Full-account credentials. |

## Recommended order

1. **No-key work first:**
   - fix/silent-collectors
   - Federal Register (already live)
   - USAspending
   - award extractor
   - EASA conflict-zone bulletins
2. **FIRMS through H1:** lowest risk, simplest key.
3. **ACLED:** only after a terms-of-use check for company use, and then through H1.

> ⚠️ Reminder: coordinate with the Data & AI Team before sharing, storing or deploying any key or account credential.
