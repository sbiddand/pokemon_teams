# AI contribution record

Keep this record factual. AI-written code is not evidence of human review, and merging a PR is not recorded here as a completed code review.

| Area | AI contribution | Human decisions and review |
| --- | --- | --- |
| Design and planning | Codex read the brief, researched documentation, and drafted the README, an engineering plan and proposed defaults. | Shiv chose the stack and the fighting-game UX and relayed Sazid's clarifications: username-only entry with a production plan, and difficulty-based matchups. |
| Scope | Codex proposed case-insensitive 3–24-character usernames, heuristic difficulty labels and no battle simulator. | Shiv approved all three. |
| Species uniqueness | AI first allowed duplicate Pokémon because the brief did not prohibit them. | Shiv **overrode** this: one Pokémon per species per team, alternate forms included. Different evolutions stay distinct; opposing teams may share species. |
| Foundation, catalogue and teams | Codex built the React/FastAPI/SQLite scaffold, sessions, catalogue, team CRUD and reordering, tests and CI. | Authorized by Shiv. |
| Simplification (#7) | Claude replaced request-time PokéAPI fetching with a sync job and `Pokemon` table, removed revision checks, added the `useApi` hook, fixed the rename and naming bugs and added tests. | Requested and approved by Shiv. |
| Arrow controls (#8) | Codex replaced Earlier/Later with accessible ↑/↓ buttons. | Requested by Shiv. |
| Task 2 (#9–#14) | Codex built the change log, full and targeted sync, alerts API, banner, rewind command, cron wrapper and tests; rehearsed a real sync and the browser flow; and recorded the terminal replay. #13 restored #10/#11, which had been merged into already-merged parent branches. | Shiv wrote the final brief: one sync job, one grouped banner, watermark dismissal, CLI-only demo, weekly cron. He confirmed stats, types and name as alert fields, granted macOS cron access after the first probe was denied, and redefined rewind as general maintenance, so it moved from `app.demo` to `app.rewind`. |
| Counter teams (#15, #16) | Codex synced the type chart into SQLite with change alerts, then restored the generator on the simplified backend using the whole local catalogue, instead of reopening #12, which failed at startup. | Weights, mirror teams and special forms remain Shiv's review decisions ([MATCHUPS.md](MATCHUPS.md)). |
| Requirement audit (#17) | Codex checked every PDF requirement against tests and the running app and condensed the README. | Requested by Shiv; public hosting and reviewer access left open. |
| Alert timestamps (#18) | Codex added each change's own detection time to the API and banner. | Shiv chose to show both identical changes with timestamps, instead of the AI's suggestion to collapse them. |
| Review cleanup | Claude reviewed main after #18, simplified the sync, type-chart and opponent-panel code, made the scoring weights a single source, added a formatting check to CI, and consolidated the docs. | Requested by Shiv; review pending. |
| Vultr deployment (#20) | Codex built the container packaging, IP HTTPS configuration, persistent volumes, maintenance jobs, seven-snapshot backup retention and CI checks, then deployed the app. Public API/browser checks, container recreation, a real cron sync and backup integrity were verified December 4, 2026; see [deployment evidence](DEPLOYMENT.md#observed-production-verification--december-4-2026). | Shiv chose his existing Vultr server, confirmed there is no domain, authorized deployment and storage cleanup, and deferred further work on the other project's backups. Container packaging and seven-snapshot retention are AI-selected defaults; PR #20 was merged, which alone is not evidence of human code review. |

Record assistance in each PR and update this file when that work is ready. Do not claim independent authorship or completed human review unless it happened.
