# Original case-study requirement audit

Checked against the supplied two-page “Pokémon Team Builder — Take-Home Case Study” PDF, Sazid's email clarifications and Shiv's final Task 2 brief. Later explicit decisions take precedence over open-ended wording in the PDF. Local verification was completed December 3, 2026; production verification followed December 4.

**Result: the required application functionality is implemented and verified at [https://45.63.11.163](https://45.63.11.163). Reviewer access to the private repository remains a submission step.**

| PDF requirement | Result | Evidence |
| --- | --- | --- |
| Task 1.1: all Pokémon, responsive grid, name/types/stats/sprite | Pass | Public API: 1,351 unique entries across all pages, all six stats and sprite fields. Browser shows sprites, types and stats; missing sprites have a fallback. Desktop and 390 × 844 production layouts checked without horizontal overflow. |
| Task 1.2: add/remove/reorder up to six; persist across sessions | Pass | Public API exercised ordered updates, adding/removing, rejection of seventh members and duplicate species, and a fresh session. Both existing teams and the same session survived app container recreation. Reorder/reload UI interactions also passed the local browser rehearsal. |
| Task 1.3: multiple teams; create/delete/update in UI | Pass | Public API CRUD and profile scoping passed. UI interaction tests cover creation, naming, deletion, rename state and opponent saving. Production browser saved a generated opponent as a new team and switched teams. |
| Task 1.4: equal-sized optimal counter team, open-ended | Pass under agreed interpretation | Sazid preferred interesting difficulty settings. Public API checks covered all sizes 1–6 × Easy/Medium/Hard, equal size, species uniqueness, repeatability and ordered scores. Production browser generated and saved Hard; all three levels were also exercised in the local UI rehearsal. “Optimal” applies only to the documented heuristic objective; no battle win probability is claimed. |
| Task 2.1: job scans changes in consumed data | Pass | Sync tests cover normalization, baseline suppression, failure preservation, rollback and overlapping runs. The Vultr cron daemon completed a full real-network scan: 1,351 Pokémon and 18 type rows, no failures. Weekly Monday 14:00 UTC execution is installed on that host. |
| Task 2.2: last-week relevant change alerts describing changes | Pass | Tests prove the exact seven-day boundary, old/new values, current-team grouping, profile isolation, stale dismissals and record-only fields. Type-chart changes alert affected attacking and defending types. Production checks proved scoped alerts, persistent independent dismissal and each change's timestamp in the browser. |
| Task 2.3: demonstrate notifications | Pass | On Vultr, CLI rewind set Squirtle Attack to 40; normal real-network sync restored 48 and recorded one event. Repeat sync recorded zero. The public browser displayed the change with its timestamp. Earlier [recorded CLI/API replay and transcript](TASK2.md#live-demonstration) remain available; rewind is a general maintenance command. |
| Task 3: concise one-page README with decisions/assumptions | Pass | README links the public app and summarizes architecture, assumptions, human overrides, production identity and limitations. Implementation details and evidence live in linked documents. |
| Shareable repository containing all code/README | Awaiting release | Code and docs are in GitHub. Shiv intends to make the private repository public later. Reviewer access has not been verified; visibility was not changed. |
| Frontend hosted at a public URL | Pass | [Public app](https://45.63.11.163) served by FastAPI and Caddy on Vultr. Trusted Let's Encrypt IP certificate, HTTP-to-HTTPS redirect, packaged assets, signed-in browser flow and external health check verified. |

## Production checks — December 4, 2026

Deployed source: `fbd500ee184fcc4243074f8cd0166ccff052b9e1`, merged in PR #20. [Deployment instructions and operational evidence](DEPLOYMENT.md).

- CI passed for the deployed commit: [backend/frontend checks](https://github.com/sbiddand/pokemon_teams/actions/runs/47364464941) and [deployment checks](https://github.com/sbiddand/pokemon_teams/actions/runs/47364464158). Deployment CI includes three backup tests, image/config validation, packaged assets, secure cookies and container/snapshot persistence.
- Public API: catalogue pagination/search, team CRUD/validation, profile/session scoping, all 18 size/difficulty combinations, deterministic generation and opponent saving. See [captured production observations](validation-production.json).
- Public browser: username entry, prepared teams, Hard generation and explanations, saving/selecting the opponent, desktop/mobile layout and per-change timestamps. No console errors captured.
- Container recreation: the two teams existing at that point retained identical data, and the same login cookie remained valid. A full host reboot was not performed.
- Actual scheduled sync: host cron started the real job at 15:40:01 UTC and it finished successfully at 15:41:13 UTC. Temporary probe removed; permanent weekly sync and daily backup entries remain.
- Real alert: Squirtle Attack 40 → 48 detected at 15:45:13 UTC. Only affected profiles saw it; a helper profile's dismissal survived a new session and did not dismiss another profile's alert. Repeat sync emitted no changes. The browser showed the change time including seconds and timezone.
- First backup: the online SQLite snapshot passed integrity checking and contained the expected catalogue, type chart, four teams and one event. A one-time off-server copy on Shiv's laptop was explicitly authorized and verified. Daily server backup execution is configured, with seven successful snapshots retained; the first snapshot was run manually.

## Earlier local checks — December 3, 2026

- Backend: `python -m pytest -q`, all 74 tests passing at that time.
- Frontend: `pnpm test`, all 29 tests passing at that time; `pnpm build` passed. Later CI results above cover the deployed code.
- Live API: catalogue pages, teams, profiles and opponents. See [earlier API observations](validation-api.json).
- Browser: Hard/Medium/Easy results, save opponent, team selection/reorder/reload, responsive layout and no captured console errors.
- Actual process restart preserved all eight teams then present. Type-chart initialization added a table without resetting the database.
- Local scheduler and separate real-network alert rehearsal are documented in [TASK2.md](TASK2.md). The production checks above establish behavior on Vultr independently.

## Decisions and release checks still needed

Before submission, make the repository public as planned or verify reviewer invitations. The public URL requirement is now satisfied.

Review [MATCHUPS.md](MATCHUPS.md): provisional weights, balance threshold, mirrors and special/legendary forms remain open-ended product choices. No particular competitive format is enforced.

The deployed app retains the approved shared username-profile policy. Verified ownership, recovery and abuse protection remain production identity work described in README. On the host, certificate renewal is configured but has not yet occurred; continued disk headroom and off-server backup arrangements need ongoing care.
