# AI contribution record

Keep this record factual as work progresses. A generated implementation is not evidence of human review.

Arrow controls: Codex replaced Earlier/Later with accessible ↑/↓ icons at Shiv’s request and ran all 14 frontend tests. Shiv merged this independent UI change in #8.

| Stage | Assistance | Human input / review status |
| --- | --- | --- |
| Design | Codex read the supplied brief, researched documentation, and drafted the README. | Shiv selected the stack direction and fighting-game UX; supplied Sazid's username and difficulty clarifications. |
| Planning | Codex drafted incremental PR boundaries, acceptance checks and proposed defaults. | Engineering plan awaits Shiv's PR review. |
| Foundation | Codex implemented the React/FastAPI/SQLite scaffold, profile sessions, tests and CI configuration, and ran local checks. | Shiv authorized independent implementation; code and assumptions await PR review. |
| Species uniqueness | AI initially proposed allowing duplicate Pokémon because the brief did not prohibit them. | Shiv challenged the gameplay assumption and **overrode the AI's default**: one Pokémon per species per team, including alternate forms. Different evolutions remain distinct; opposing teams may share species. |
| Confirmed scope | Codex proposed case-insensitive 3–24-character usernames, heuristic difficulty labels and no playable battle simulator. | Shiv approved the username policy, heuristic labels and no-simulator scope. Scoring details and weights still need review. |
| Task 1 catalogue and teams | Codex implemented caching, roster browsing, team CRUD/reordering, species validation and tests. | Shiv explicitly overrode the initial AI duplicate policy; code review remains pending. |
| Review and simplification | Claude reviewed the codebase, replaced request-time PokéAPI fetching with a sync job and `Pokemon` table, removed revision checks, added a `useApi` hook, fixed the rename and naming bugs and added tests. | Shiv requested the review and approved the simplifications; PR review pending. |

Task 2 change detection: Codex implemented the global field-level change log, full/targeted sync, transactional comparisons and tests from Shiv's final brief. Shiv selected the single sync job and CLI rewind demo; human code review remains pending.

Record implementation and testing assistance in the relevant PR and update this file when that slice is ready. Do not claim independent authorship or completed human review unless it occurred.

Task 2 alerts API: Codex implemented current-team grouping, the seven-day window and a per-profile event watermark with integration tests. Shiv explicitly confirmed stats/types/name as alert-worthy; species ID and sprite URL remain recorded only. The one-banner/watermark design comes from Shiv's final brief; human code review remains pending.

Task 2 banner: Codex implemented the summary, expandable teams, local-time detection wording, dismissal and retries, plus frontend interaction tests. The visual design extends the existing app; the behavior follows Shiv's final brief. Human review remains pending.

Task 2 CLI/demo/schedule: Codex implemented and tested multi-Pokémon rewind, added a cron wrapper/example, rehearsed real PokéAPI sync and browser alerts, and prepared documentation/evidence. Shiv selected CLI-only demonstration, one per-profile watermark and weekly scheduling on the API's machine; he confirmed the alert field policy and personally granted macOS cron access after the first probe was denied. Human code review remains pending. The terminal replay is labeled separately from live browser checks.

Task 2 integration: Codex found that #10/#11 had been merged into already-merged parent branches, leaving main without alerts. #13 brings the original implementations onto main and preserves #8. Both the integration and final demo PR target main; Codex has not merged them. Separate validation of #12 reproduced its startup import failure and identified stale pre-simplification counter-team dependencies; no #12 code was changed.

Rewind scope correction: AI initially put rewind in `app.demo` and framed it as a demo helper. Shiv overrode that framing during #14 review: rewind is a useful general maintenance feature. Codex moved it to `app.rewind`, renamed its tests, added a real module-invocation check, and documented its maintenance contract separately from the example demonstration. The existing recorded transcript/video remain historical evidence, with the old command name explicitly identified.

Counter-team restoration, type data: after Shiv reported the missing generator, Codex adapted type storage to the simplified backend rather than reopening the incompatible #12. The existing sync now owns the 18-type chart and propagates changes through the agreed alert pipeline. The additive table preserves teams; the maintenance command remains general. Formula and candidate-pool decisions are documented in the following generator PR for Shiv's review.

Counter-team restoration, UI/API: Codex reused the earlier pure scoring logic and UI, replaced removed catalogue/team interfaces with SQLite queries, registered the route, and replaced revision-based invalidation with the actual saved team snapshot. It added integration checks, tested all sizes/difficulties against real data, and verified saving and mobile rendering in the browser. Considering the entire local catalogue is an AI implementation choice; weights, mirrors and eligibility of special forms remain explicit decisions for Shiv in MATCHUPS.md.

Original-brief audit: at Shiv's request, Codex checked every requirement in the supplied PDF against tests and the running app, condensed README, and recorded evidence/remaining release steps in VALIDATION.md. The audit explicitly leaves public hosting and reviewer access incomplete. Shiv said repository publication can happen later; no access/visibility change or public deployment was performed.

Individual alert timestamps: Shiv noticed two identical 40 → 48 rows from separate rewind/sync runs and chose to show each change's timestamp. Codex added per-event detection times to the API and local date/time labels beside the values, preserving both observations and the existing dismissal watermark. This implements Shiv's choice instead of the AI's suggestion to collapse identical rows.
