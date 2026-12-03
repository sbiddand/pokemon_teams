# Pokémon Team Builder

**Status:** profiles, catalogue, saved teams and Task 2 change alerts implemented locally. Counter-team integration and public deployment remain outside this slice. [Run and test](docs/DEVELOPMENT.md) · [Task 2 design/demo](docs/TASK2.md) · [Engineering plan](docs/ENGINEERING_PLAN.md).

## Stack and experience

Python/FastAPI owns validation and persistence; React JavaScript/Vite provides a fighting-game-inspired roster and six-slot team builder. SQLite/SQLModel keeps setup small. The CLI sync is the only PokéAPI client; browser requests read the local database. Use one backend with durable storage and backups; consider PostgreSQL when multiple instances or sustained concurrent writes require it.

The UX takes inspiration from Super Smash Bros., Tekken and Street Fighter. Keyboard-accessible reorder controls and readable mobile layouts take priority over music and animation. No playable battle simulator is in the MVP.

## Decisions and production identity

Sazid approved username-only entry with a production transition plan and preferred interesting Easy/Medium/Hard matchups. Shiv approved case-insensitive 3–24-character usernames and heuristic difficulty labels, not calibrated win probabilities. Scoring details remain provisional.

**Human override:** AI initially allowed duplicate Pokémon. Shiv overrode that default: one Pokémon per species per team, including alternate forms. Different evolutions remain distinct.

Username entry selects a shared demo profile; it does not prove ownership. Relationships use immutable profile IDs. For production, map verified managed-provider identities to those IDs, use secure expiring sessions, recovery and throttling, and enforce ownership on every request. Reset demo profiles or separately verify ownership before linking identities; matching usernames are insufficient. [OWASP authentication guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html).

## Change detection and alerts

The existing sync compares every consumed Pokémon field and records old/new values with UTC detection time, atomically with the updated row. First observations establish a baseline without alerts; failures preserve previous data. Stats, types and names trigger one summary banner grouped by current teams. Species ID and sprite URL changes are recorded without a banner; image bytes are not compared.

No alert history, by choice. Alerts disappear seven days after detection or after whole-banner dismissal. A per-profile event-ID watermark keeps dismissals persistent and leaves events newer than the displayed banner unseen. It also hides older events that become relevant after the user adds a Pokémon. Adding a recently changed Pokémon otherwise reveals its change within the window.

The weekly full sync and seven-day visibility window are separate settings: detection can be up to a week after an upstream edit. The UI says **“Found in our PokéAPI check on…”** rather than claiming when PokéAPI changed. [Cron setup and verification](docs/TASK2.md#weekly-schedule) use the API's own database and host.

## Catalogue maintenance

`rewind` is a general maintenance command for setting explicit local stat values and rechecking them through sync. It uses the configured `DATABASE_URL`, validates the complete batch, and commits all edits together. It makes no network requests and records no change events itself. The next manual or weekly sync replaces differing values with those from PokéAPI and records the differences.

```sh
# From backend/, with the virtual environment active:
python -m app.rewind pikachu:speed=80 squirtle:attack=40
python -m app.sync --pokemon pikachu squirtle
```

Rewind accepts values you supply; it does not restore a historical snapshot or permanently override PokéAPI. [Maintenance command reference](docs/DEVELOPMENT.md#catalogue-maintenance).

## Verify Task 2

Create Ash's team with Pikachu and Squirtle, Brock's with Pikachu, and Misty's with neither. From `backend/`, with the API's `DATABASE_URL` and virtual environment:

```sh
python -m app.sync --pokemon pikachu squirtle geodude
python -m app.rewind pikachu:speed=80 squirtle:attack=40
python -m app.sync --pokemon pikachu squirtle geodude
```

Expand Ash's banner, dismiss and reload; it stays gone. Brock still sees his alert; Misty sees none. Repeat sync: zero new events. Values come from the real response; choose different rewind values if these become no-ops. This demonstration uses the general rewind command and replaces the earlier fixture-based live demo. There is no demo button or endpoint. Tests retain fake upstream fixtures for repeatable assertions.

[Watch the 59-second CLI/API replay](docs/task2-cli-demo.mp4) or [read the captured transcript](docs/task2-cli-demo-transcript.txt). These capture real PokéAPI and local API results; the video is a paced replay, not browser footage. The earlier capture shows `app.demo rewind`; the current command is `app.rewind`, as shown above. Browser verification is documented separately in [Task 2 evidence](docs/TASK2.md#verification-evidence).

**Validation:** 56 backend tests, 21 frontend tests, production build and live desktop/mobile rehearsal. [AI contribution record](docs/AI_USAGE.md) distinguishes assistance from human decisions; code review remains pending. Existing local databases need the documented reset because `create_all` does not add the new profile column.
