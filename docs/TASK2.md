# Task 2: change detection, alerts and catalogue maintenance

Implemented from Shiv's final brief on top of main after PR #7. The independent arrow-control PR changes Earlier/Later to accessible ↑/↓ icons. Change detection is in #9, the alerts API in #10, the banner in #11, and maintenance CLI/schedule/evidence in #14. #10/#11 were merged into parent feature branches after those parents had already merged; #13 brought them onto main while preserving #8. #14 also targets main.

## Decisions and data flow

- The existing sync remains the only PokéAPI client. No startup timer, background queue, demo endpoint or demo button.
- `Pokemon` is the baseline; `ChangeEvent` is the global field-level log. No snapshot, notification or dismissal table.
- Every consumed Pokémon field is recorded: `name`, `types`, six `stats.*` fields, `species_id`, and `sprite` URL. Shiv confirmed stats/types/name trigger alerts. Type-effectiveness changes now join the same pipeline for affected attacking/defending Pokémon, as required when counter-team data was introduced; see [type data](TYPE_DATA.md). Image bytes at unchanged URLs are not compared.
- One banner per profile, grouped by current teams. A Pokémon shared by two teams appears in each; the headline counts distinct Pokémon.
- `Profile.alerts_seen_through` is the sole dismissal state. There is no user-facing alert history or history endpoint.
- Shiv clarified in #14 review that rewind is a general maintenance feature. It lives in `app.rewind` with its own tests and [command reference](DEVELOPMENT.md#catalogue-maintenance). The demonstration below is one use of that command.

`python -m app.sync` reads the full index. `--pokemon NAME [NAME ...]` skips the index and uses the same normalization/comparison/save path for named resources. New rows establish a baseline without events. Missing index entries do not delete local Pokémon. Failed fetches preserve their rows and record no change; any failed target makes the CLI exit nonzero.

All fetches happen outside the transaction. `BEGIN IMMEDIATE` obtains the SQLite write lock before reading existing rows, so overlapping runs that fetched the same change compare in turn and record it once. Row updates and events commit together. This cannot infer upstream chronology if concurrent requests receive genuinely different values. Detection time is local observation time, not an upstream edit timestamp. Type order is normalized by upstream slots; JSON key ordering is immaterial.

## API and visibility

`GET /api/alerts` requires a session and selects alert-worthy events on current teams, newer than the profile watermark, from `now - 7 days` through `now` inclusive. It returns `latest_event_id`, `pokemon_count`, `detected_at` and grouped `teams`. The timestamp belongs to the newest included event ID. Empty results have `teams: []`, count/ID zero and a null timestamp.

Each individual change also includes its own UTC `detected_at`. The UI displays “Found [date, time, timezone]” beside each old → new value, using the browser's local time and including seconds. Repeated identical transitions remain separate observations with their actual timestamps; they are not collapsed. The banner's existing timestamp still identifies the newest included event. No schema migration or change to dismissal behavior is required.

`PUT /api/alerts/dismiss`, body `{ "through": ID }`, requires a session and raises the watermark to the greater of its current value and the submitted ID. The browser sends the ID it displayed, so later events survive; repeated requests are harmless. Impossible future IDs are rejected.

Dismissal hides all events through that ID, including events that become relevant after a later team edit. Adding a recently changed Pokémon otherwise reveals its events within the window. Team edits reload the summary. The UI supports load/dismiss retries and formats detection time in the viewer's local timezone with “Found in our PokéAPI check on…”.

## Local schema and demo setup

`Profile.alerts_seen_through` is a new column; `create_all` cannot add it to an existing table. No deployed DB exists yet. Follow [the local reset instructions](DEVELOPMENT.md#configuration-and-data), or use a new database path in both API and CLI to preserve the old one. Recreate demo profiles/teams after resetting. Future deployed changes need migrations.

For the rehearsal, Ash has Pikachu/Squirtle/Geodude on Team A and Squirtle/Bulbasaur/Charmander/Charizard on Team B; Brock has Pikachu; Misty has Staryu. Separate browser profiles preserve independent sessions; switching trainer also works for sequential presentation.

## Two-minute live demonstration

Explain: “I will make our saved copy out of date. The normal job will fetch real PokéAPI data and find the difference.” In the backend environment, with the API's `DATABASE_URL` and virtual environment:

```sh
# Establish current real values.
python -m app.sync --pokemon pikachu squirtle geodude
# Edit only our saved copy. No network requests and no events.
python -m app.rewind pikachu:speed=80 squirtle:attack=40
# Run the normal fetch, compare and save path.
python -m app.sync --pokemon pikachu squirtle geodude
```

The maintenance command validates the entire batch before saving. It rejects missing Pokémon, unknown stats, invalid values, duplicate edits and no-ops. Multiple Pokémon and multiple stats on one Pokémon are supported. The final step can also use the full sync; targeted sync keeps the presentation short. The output reports actual fetched values and event counts, with no hardcoded expected upstream values.

Reload Ash: one banner, two distinct Pokémon, expandable Team A/Team B details. Dismiss and reload: gone. Brock still sees Pikachu; Misty sees no banner. Repeat sync: zero new events. The December 3 rehearsal restored Pikachu Speed **80 → 90** and Squirtle Attack **40 → 48**, producing two events. These are observations, not permanent assumptions. A subsequent rewind/sync creates new event IDs that previous dismissals do not suppress.

## Verification evidence

Run the backend/frontend checks in DEVELOPMENT.md. Current evidence: **56 backend tests, 21 frontend tests and a successful production build**.

Tests cover baseline suppression, one-field fixture overrides, unchanged reruns, concurrent sync, failed fetch/save preservation, every consumed field, full/targeted parity, ten changed Pokémon with six relevant across two teams, per-profile dismissal, current membership, the exact seven-day boundary, stale dismissal, record-only fields, atomic multi-edit rewind, and CLI output/exit status. Frontend tests cover headline, expansion, local detection time, dismissal/remount, newer events after dismissal, empty state and retries. Test upstream data is explicitly synthetic.

The separate live rehearsal used real PokéAPI responses and the running app. Browser checks verified Ash/Brock/Misty behavior and the expanded banner at 390 × 844 without horizontal overflow; no console errors were captured. The [59-second backup terminal replay](task2-cli-demo.mp4) shows real CLI/API output captured at 20:18 UTC on December 3; [the transcript](task2-cli-demo-transcript.txt) preserves the commands and observations. CLI stdout is verbatim and API responses are formatted summaries checked by assertions. It is a paced replay, not browser footage. The video was decoded end to end and representative frames were visually inspected.

The capture predates the maintenance-command rename and preserves the original `app.demo rewind` invocation. Use `python -m app.rewind ...` for current runs; the recorded output has not been rewritten as if it came from a later version.

## Weekly schedule

Run one cron job on the same host and persistent disk as the Python API. The example is **Monday 09:00 in the host's local timezone**; on Shiv's current machine that is America/New_York. The weekly check and seven-day visibility window are independent. Detection can lag an upstream change by up to a week; changes reverted between checks may not be observed.

`scripts/sync-weekly.sh` finds this checkout's backend and defaults to `backend/.venv/bin/python` plus `backend/data/pokemon.db`. It runs the full sync and logs UTC start/end times and exit status. Set `DATABASE_URL` and `POKEMON_PYTHON` explicitly if the API uses different settings.

Copy [deploy/cron.example](../deploy/cron.example), replace absolute paths, create the log directory, and add it with `crontab -e` while preserving other jobs. Test the wrapper manually, then verify a cron-launched invocation in the log. A temporary once-only probe can exercise the same command before the weekly slot; remove the probe afterward. The comparison transaction covers coinciding manual/scheduled runs.

The first local cron probe was denied access to Documents; Shiv explicitly granted cron Full Disk Access in macOS settings. No fallback timer was introduced. A scheduled run on the eventual hosted box remains a deployment check, even after local verification.

**Local scheduled-run evidence:** cron launched the same full-sync wrapper on December 3 at 20:12:00 UTC (3:12 PM New York). It completed at 20:14:38 UTC with 1,351 Pokémon fetched, zero changes/events/failures and exit 0. The temporary probe was removed; the Monday 09:00 local weekly entry remains active and uses the same SQLite file as the local API.
