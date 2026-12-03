# Original case-study requirement audit

Checked December 3, 2026 against the supplied two-page “Pokémon Team Builder — Take-Home Case Study” PDF, Sazid's email clarifications, and Shiv's final Task 2 brief. Later explicit decisions take precedence over open-ended wording in the PDF.

**Result: the required application functionality is implemented and verified locally. Submission is not yet complete: a public app URL and reviewer repository access are still outstanding.** Counter-team fixes are in #15/#16, pending human merge; this audit is based on the combined implementation running locally.

| PDF requirement | Result | Evidence |
| --- | --- | --- |
| Task 1.1: all Pokémon, responsive grid, name/types/stats/sprite | Pass locally | Queried every page: 1,351 unique entries, each with all six stats and sprite field. Browser shows sprites, type labels and stats; missing sprites have a fallback. Desktop and 390 × 844 layouts checked. Catalogue search/pagination have interaction tests. |
| Task 1.2: add/remove/reorder up to six; persist across sessions | Pass locally | API exercised adding/removing and ordered updates, rejected seventh members and duplicates, and preserved the roster after a new session. Browser reordered and reloaded. Eight teams retained names, ownership, member IDs and positions across an actual server process restart. |
| Task 1.3: multiple teams; create/delete/update in UI | Pass locally | Team API CRUD, isolation and atomic invalid-update tests pass. Workspace interaction tests cover creation, naming, deletion, rename state and saving a generated opponent. Browser saved a new opponent team and switched between teams. |
| Task 1.4: equal-sized optimal counter team, open-ended | Pass under agreed interpretation | Sazid preferred interesting difficulty settings. Real-data checks covered all sizes 1–6 × Easy/Medium/Hard, equal size, species uniqueness, repeatability and ordered scores. The UI generated all three levels and saved a roster. “Optimal” applies only to the documented heuristic objective; no battle win probability is claimed. |
| Task 2.1: job scans changes in consumed data | Pass locally | Full/targeted sync and 18-type chart tests cover normalization, baseline suppression, failure preservation, transaction rollback and overlapping runs. The actual cron daemon completed a 1,351-Pokémon scan successfully. Full weekly scans now include the chart; real `--types-only` fetched 18 rows successfully. |
| Task 2.2: last-week relevant change alerts describing changes | Pass locally | Tests prove exact seven-day boundary, old/new values, current-team grouping, distinct count, profile isolation, stale dismissals and record-only fields. Type-chart changes alert both affected attacking and defending types. Prior live browser rehearsal verified Ash/Brock/Misty and persistent dismissal. |
| Task 2.3: demonstrate notifications | Pass locally | Real PokéAPI rehearsal: rewind local Pikachu/Squirtle stats, normal sync restores values and records two events, repeat records zero. [Recorded CLI/API replay and transcript](TASK2.md#verification-evidence) preserve evidence; browser checks are separately described. Rewind is a general maintenance command. |
| Task 3: concise one-page README with decisions/assumptions | Pass | README condensed to a roughly one-page design summary; implementation details and evidence live in linked documents. It covers architecture, assumptions, human overrides, production identity and limitations. |
| Shareable repository containing all code/README | Awaiting release | Code and docs are in the GitHub PRs. Shiv intends to make the private repository public later. Reviewer access is not yet verified; no visibility changes were made. |
| Frontend hosted at a public URL | Outstanding | The verified app is currently at `http://127.0.0.1:8001`. This is local and does **not** satisfy public hosting. No host/account or public URL has been selected. |

## Checks actually executed

- Backend: `python -m pytest -q` — **74 passed**.
- Frontend: `pnpm test` — **29 passed**; `pnpm build` — passed.
- Live API: all catalogue pages, team CRUD/validation, profile/session isolation, every size/difficulty, saving opponents, and deterministic repeat requests. See [captured API observations](validation-api.json).
- Live browser: restored generator visible, Hard/Medium/Easy results, save opponent, team selection/reorder/reload, responsive layout, no captured console errors. Mobile content width 375px in a 390px viewport: no horizontal overflow.
- Real service restart: all eight saved teams retained their data. Type-chart initialization added a table without resetting the database.
- Scheduling and alerts: actual cron run and separate real-network/browser rehearsal are documented in [TASK2.md](TASK2.md).

## Decisions and release checks still needed

Review [MATCHUPS.md](MATCHUPS.md): the provisional weights, balance threshold, mirrors and inclusion of special/legendary forms. These are open-ended product choices, not missing implementations. No particular competitive format is enforced.

Merge the type-data PR before the generator PR, then this documentation update; all target main. On the eventual host, use one API instance with durable SQLite storage, build/serve the frontend, initialize the catalogue/type chart, configure HTTPS/cookies, and run the weekly job against the same database. Verify the public URL from a clean browser, restart persistence and one scheduled run there. Local scheduler evidence cannot establish host behavior elsewhere.

Before submission, make the repository public as planned or verify reviewer invitations, add the actual public URL to README, and repeat the public smoke check. Until those steps are complete, describe the result as locally verified rather than a completed hosted submission.
