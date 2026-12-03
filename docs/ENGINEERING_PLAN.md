# Engineering plan

Deliver the Holocene case study in independently demonstrable PRs. The MVP is complete only when Tasks 1, 2, and 3 work at the public URL. A scaffold is the first checkpoint, not the completed MVP.

## Review and delivery rules

- One user-visible behavior or infrastructure concern per PR; target 200–500 authored lines where practical. Split larger changes before adding unrelated features. Lockfiles are reviewed separately from source.
- Each PR states the problem, resulting behavior, acceptance evidence, limitations, and **Decisions for Shiv**. Suggested defaults remain reversible until reviewed.
- Branch from the preceding slice only when necessary; identify the dependency and target main so merging into an already-merged parent cannot strand changes. Review/merge in order; later diffs shrink as their parents land. Do not auto-merge.
- Maintain the one-page README as the current design summary. Keep operational detail here and in DEVELOPMENT.md; update the AI contribution record honestly.
- Every slice has a usable local demo, meaningful automated checks, and no dependence on live PokéAPI in tests. Never present a fixture result as a real upstream change.

## PR sequence and acceptance gates

| Slice | Requirement | Small deliverable | Acceptance / demonstration |
| --- | --- | --- | --- |
| 01. Plan and decisions | Task 3 | Design README, this plan, review template, AI-use record. | Every requirement maps to a slice; accepted Holocene clarifications are recorded. |
| 02. Runnable foundation | Task 1 foundation | FastAPI + SQLModel/SQLite, React JS/Vite, username profiles, persistent sessions, health endpoint, setup instructions, CI. | Enter a username; reload and restart the API; return to the same profile; switch profiles. Invalid input fails clearly. Both test suites and production build pass. |
| 03. Pokémon catalogue | Task 1.1 | Catalogue sync job into a local `Pokemon` table, paginated responsive grid, search, sprite fallback, loading/error/retry states. Schema via `create_all` until the first deployed schema change. | Browse the complete resource list, including later pages; see names, types and all six base stats. No fixed 151-Pokémon cap. Upstream failure preserves previously cached data. |
| 04. Saved team builder | Task 1.2–1.3 | Multiple named teams; add/remove/reorder up to six members; transactional writes; keyboard-accessible reorder and mobile layout. | Create two teams, change order, reload, switch profiles, return, delete one. Backend rejects a seventh member, invalid Pokémon, and another profile's team ID. |
| 05. Difficulty opponents | Task 1.4, clarified | Pure scoring module, same-size Easy/Medium/Hard opponents, explanations, VS presentation. | Fixed calibration teams yield reproducible results and increasing difficulty; sizes 1–6 work; empty teams produce useful guidance. Clearly distinguish scores from win probabilities. |
| 06. Change detection | Task 2.1 | Extend existing sync with a global field-level log, BEGIN IMMEDIATE comparison/save transaction, full/targeted modes and failure counts. | Baseline records nothing; one changed stat records one event; repeats and overlapping runs do not duplicate it; failed fetch/save preserves good data. |
| 07. Alerts and catalogue maintenance | Task 2.2–2.4 | One grouped seven-day banner, per-profile event watermark, a general multi-Pokémon rewind command and weekly cron wrapper. | Rewind the saved copy, run real sync, show Ash's grouped alert, dismiss/reload, show Brock unaffected by dismissal and Misty with no alert, rerun with zero new events. |
| 08. Deployment and submission | Deliverables, Task 3 | Public frontend/API, durable DB, configured scheduler, smoke checks, final concise README and rehearsal script. | Fresh checkout runs; public URL works in a clean browser; teams survive a service restart; scheduled scans have evidence; repository access is verified for reviewers. |

**Current increment:** Task 2 is merged. #15/#16 restore type storage and counter-team generation on the simplified backend; the combined implementation is verified locally. The original PDF audit is in [VALIDATION.md](VALIDATION.md). Public deployment and reviewer repository access remain slice 08.

## Architecture and boundaries

React calls a same-origin `/api` interface. During development Vite proxies to FastAPI; deployment should preserve the same-origin contract. Python owns validation, profile scoping, scoring and scan logic. SQLModel persists data in SQLite on a durable disk. A separate scheduled invocation runs the scanner; request-triggered background tasks are not a reliable scheduler.

Keep modules small: API handlers read the database; the sync job is the only PokéAPI client and owns upstream normalization; matchup functions accept data and return scores without database or network access. Add boundaries when the corresponding slice needs them, rather than generating empty layers upfront.

Planned data model:

- `Profile`: immutable ID and normalized, unique username. `DemoSession`: opaque session reference, profile ID and expiry.
- `Pokemon`: upstream ID, name, type slots, six base stats and sprite reference. `TypeChart`: outgoing effectiveness multipliers used by scoring. The rows themselves are the comparison baseline.
- `Team`: ID, profile ID and name. `TeamMember`: team ID, explicit position and Pokémon ID. Replace membership atomically; preserve order across reads.
- `ChangeEvent`: autoincrement ID, Pokémon ID, field, JSON old/new values and indexed UTC detection time. `Profile.alerts_seen_through`: the sole dismissal state. No snapshot, alert, dismissal or ScanRun table is added. The CLI prints run counts and cron captures start/end/exit status. Relevance uses current team membership; type-relation changes propagate to affected attacking/defending Pokémon.

Use migrations before changing the schema of a deployed database. SQLite works for this low-write, single-instance MVP; use PostgreSQL when hosting requires multiple writers/instances. Confirm a persistent volume before choosing a host, then test restart durability and backup/restore. A serverless ephemeral filesystem does not satisfy persistence.

## Decisions to resolve on the relevant PR

| PR | Proposed default | Review question |
| --- | --- | --- |
| 02 | Case-insensitive usernames, 3–24 ASCII letters/numbers/underscores; seven-day server-issued sessions. Username entry deliberately allows returning to the same demo profile without ownership proof. | Username policy approved by Shiv; session duration remains a proposed implementation default. |
| 03 | Use all entries from the Pokémon endpoint, including named alternate forms; paginate the display. Normalize only fields actually used. | Should alternate forms be grouped in the UI? |
| 04 | Allow empty draft teams; require 1–6 members for opponent generation. Enforce one Pokémon per species, including alternate forms. | Shiv overrode the AI's original duplicate-permitted default after questioning realistic player expectations. Species uniqueness is now settled. |
| 05 | Type offense, defensive coverage and normalized base stats; deterministic tie-breaking; labels represent heuristic difficulty. | Approve the formula, weights, generation constraints and concrete Easy/Medium/Hard examples before treating them as final. |
| 06 | Weekly full sync on the API's own host/database, plus targeted manual runs. “Last week” means `now - 7 days <= detected_at <= now` in UTC. | Settled by Shiv's final Task 2 brief; weekly timing is independent of alert visibility. |
| 07 | One banner grouped by current teams, whole-banner watermark dismissal, general CLI rewind of local values followed by real sync. | Settled by Shiv. Stats/types/name trigger the banner; species ID and sprite URL changes are recorded only. Shiv clarified that rewind is a maintenance feature; the demo is one use case. |
| 08 | One backend instance, persistent SQLite volume, same-origin frontend/API; public demo profiles contain no private data. | Approve hosting/provider costs and the final public demo configuration. |

Holocene already approved username-only entry with a production transition plan and preferred difficulty-based interesting matchups. Shiv approved the username policy, heuristic labels instead of calibrated win probabilities, and no playable battle simulator. These are settled direction, not new approval requests. Scoring details remain provisional.

## Matchup evaluation before implementation

Write down the score, its units and its limitations. Check attack/defense direction, dual-type multiplication, immunity, normalization and tie-breaking with hand-worked examples. Define difficulty relative to the player's team. Verify ordered difficulty using the same candidate pool and score; if a band has no suitable candidate, return the closest attainable result with an explanation. Avoid silently claiming an exact difficulty guarantee.

Keep generation bounded in time. Record the selected seed/model version for reproducibility. Review at least a single-type team, a mixed team and a team with a shared weakness. Present one weakness the opponent retains, so explanations demonstrate tradeoffs rather than a black-box score.

## Scanner correctness and demo design

Canonicalize only consumed fields: sort unordered collections, preserve meaningful slots and discard irrelevant upstream fields. Cover sprite references and type relationships as well as Pokémon stats. If image bytes are not tracked, document that limitation. First observation is a baseline, not a historical change.

For each successfully fetched resource, write its new snapshot and change events in one transaction. A timeout, malformed payload or missing response must not look like a deletion. Serialize overlapping scan runs. Store detection time explicitly; PokéAPI does not provide a trustworthy per-field change timestamp in the consumed data.

Shiv replaced the fixture-based live-demo proposal with a CLI-only rewind of stored values followed by real PokéAPI sync. He subsequently clarified that rewind belongs to general catalogue maintenance. `app.rewind` records no event; the real sync job detects the difference. The live demonstration uses this same maintenance command. Fake upstream fixtures remain in automated tests, including per-field overrides and fixed-clock expiry checks. The UI truthfully labels when our check found a change. Record no user-facing alert history.

## Validation and deployment gates

- **API/data:** validation, profile scoping, atomic team replacement, six-member limit, ordering, file-backed persistence, upstream failure and session expiry/revocation.
- **Scoring:** hand-checked type cases, deterministic results, size constraints, selected difficulty examples and bounded runtime.
- **Scanner:** first-run baseline, relevant/irrelevant changes, shared type changes, duplicates, partial failures and exact seven-day boundary.
- **Browser:** username entry, team CRUD/reorder, reload persistence, difficulty selection, alert demo, keyboard controls and narrow viewport. Use real backend integration in the final end-to-end flow.
- **Release:** clean setup, migration, tests and frontend build; production smoke and restart check; private-repo reviewer access; no secrets or local databases committed.

CI runs backend tests, frontend interaction tests and the production build on PRs. Add the final browser flow when the team builder exists. Report executed checks separately from planned checks.

## Deadline and scope control

Friday, December 4 is the submission target; exact cutoff and debrief duration remain unconfirmed. Aim to finish core behavior Thursday and reserve Friday for deployment, defects and rehearsal. These are checkpoints, not an effort estimate.

If time tightens, cut music, elaborate animations, advanced search and extra scoring modes first. Preserve every required behavior, reliable persistence, the alert demonstration and the README. Ship simple reorder controls before drag-and-drop. Deploy the foundation early once hosting is selected rather than discovering storage issues at submission.

Demo story: enter a profile → build/reorder teams → reload → explain available matchup behavior → rewind stored stats in the CLI → run real sync → expand the grouped banner → dismiss/reload → compare Brock and Misty → rerun → explain detection-time limits and production identity. Task 2 details and actual evidence are in TASK2.md.
