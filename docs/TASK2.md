# Task 2: change detection and alerts

## How the sync detects changes

`python -m app.sync` is the only code that calls PokéAPI.

| Command | Fetches |
| --- | --- |
| `python -m app.sync` | The full index, every Pokémon and the 18-type chart (the weekly job) |
| `python -m app.sync --pokemon NAME ...` | Only the named Pokémon; skips the index and the chart |
| `python -m app.sync --types-only` | Only the type chart |

The stored `Pokemon` and `TypeChart` rows are the baseline. A run fetches everything first, then takes the SQLite write lock (`BEGIN IMMEDIATE`), compares, and saves the new rows and their `ChangeEvent`s in one transaction. Overlapping runs therefore compare one after another and record a change once.

- Compared Pokémon fields: name, types, the six stats, species ID and sprite URL. Image bytes are not compared.
- A new row sets a baseline and records nothing.
- A failed or malformed fetch keeps the stored row. The chart is published only when all 18 types succeed; otherwise the last complete chart stays. Pokémon missing from the index are never deleted.
- Any failure is listed and makes the command exit non-zero.

## Type chart

Each of the 18 standard types becomes one `TypeChart` row of outgoing multipliers: PokéAPI's `damage_relations` supply 0×, 0.5× and 2×, and unlisted defenders are 1×. Dual types multiply.

A changed multiplier creates a `type_chart.ATTACK.DEFENSE` event for every stored Pokémon with either type, since both its offense and its defense can move. The banner shows it as, for example, "Fire → Water effectiveness 0.5× → 2×". On a database created before the chart existed, `python -m app.sync --types-only` adds and fills the table without touching teams or profiles.

## Alerts

Stats, types, name and type-effectiveness changes alert. Species ID and sprite URL changes are recorded only.

`GET /api/alerts` returns changes that are:

- on a Pokémon in one of the profile's **current** teams,
- newer than the profile's dismissal watermark (`alerts_seen_through`, an event ID), and
- found between `now − 7 days` and `now`, inclusive.

They are grouped by team, then by Pokémon. A Pokémon on two teams appears under both, and the headline counts distinct Pokémon. Each change carries its own detection time, so two identical changes from separate syncs stay separate rows. `latest_event_id` and `detected_at` describe the newest change included.

`PUT /api/alerts/dismiss` with `{ "through": ID }` raises the watermark to the larger of its current value and `ID`. The browser sends the ID it displayed, so changes found after the page loaded stay visible; IDs that don't exist yet are rejected.

What this design means for users:

- There is no alert history. A change disappears once dismissed or after seven days.
- Dismissing hides every change up to that ID, including ones that only become relevant if the user later adds that Pokémon.
- Adding a recently changed Pokémon to a team reveals its change while it is inside the window and above the watermark.
- "Found in our PokéAPI check on …" is when our sync noticed the change. With a weekly sync, that can be up to a week after PokéAPI changed.

## Live demonstration

Explain: "I will make our saved copy out of date. The normal job will fetch real PokéAPI data and find the difference." In `backend/`, with the API's `DATABASE_URL` and virtual environment:

```sh
python -m app.sync --pokemon pikachu squirtle geodude   # current real values
python -m app.rewind pikachu:speed=80 squirtle:attack=40 # edit only our copy; records no event
python -m app.sync --pokemon pikachu squirtle geodude   # normal fetch, compare and save
```

Demo profiles: Ash has Pikachu, Squirtle and Geodude on Team A and Squirtle, Bulbasaur, Charmander and Charizard on Team B; Brock has Pikachu; Misty has Staryu.

1. Reload as Ash: one banner for two Pokémon across Team A and Team B. Expand a team.
2. Dismiss and reload: the banner stays gone.
3. Brock still sees Pikachu's change; Misty sees nothing.
4. Run the sync again: zero new events.

The December 3 rehearsal restored Pikachu Speed 80 → 90 and Squirtle Attack 40 → 48, recording two events. These are observations of real data at that time, not fixed expectations.

Evidence: a [59-second terminal replay](task2-cli-demo.mp4) and its [transcript](task2-cli-demo-transcript.txt) of real CLI and API output, captured at 20:18 UTC on December 3. They show the command's earlier name, `app.demo rewind`; use `app.rewind` now. Browser checks of the Ash/Brock/Misty flow, including the expanded banner at 390 × 844 with no overflow or console errors, were run separately.

## Weekly schedule

Run one cron job on the same host and disk as the API. [`deploy/cron.example`](../deploy/cron.example) runs [`scripts/sync-weekly.sh`](../scripts/sync-weekly.sh) every Monday at 09:00 host time. The wrapper defaults to this checkout's `backend/.venv/bin/python` and `backend/data/pokemon.db`; set `POKEMON_PYTHON` and `DATABASE_URL` if the API uses others. It runs the full sync and logs UTC start, finish and exit status.

To install: copy the example, replace the absolute paths, create the log directory, add the line with `crontab -e`, run the wrapper once by hand, then confirm a cron-launched run in the log.

Local evidence: on December 3, cron ran the wrapper at 20:12 UTC and finished at 20:14:38 UTC with 1,351 Pokémon fetched, no changes or failures, and exit 0. (macOS needed cron to be granted Full Disk Access first.) A scheduled run on the production host is still a deployment check.
