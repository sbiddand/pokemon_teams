# Development

Requires Python 3.12+ and Node 22.12+; the checked-in frontend lockfile uses pnpm 11.25.0 (`npm install -g pnpm@11.25.0` if needed).

## Local setup

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m app.sync    # copy the PokéAPI catalogue into the database (a minute or two)
python -m uvicorn --factory app.main:create_app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open http://127.0.0.1:5173. Vite proxies `/api` to the backend; use this origin consistently so the browser's session cookie is sent. Enter a trainer name and reload to verify persistence. API documentation: http://127.0.0.1:8000/docs.

## Checks

```sh
cd backend
.venv/bin/python -m pytest
```

```sh
cd frontend
pnpm test
pnpm build
```

After a frontend build, restart FastAPI to serve the compiled app and API together at http://127.0.0.1:8000. This is a locally usable production build, not a public deployment.

## Catalogue sync

`python -m app.sync` is the only code that calls PokéAPI. It reads the full Pokémon index, fetches every detail with bounded concurrency and upserts the `pokemon` table. Request handlers only read the database, so browsing keeps working when PokéAPI is down.

Full sync also refreshes the 18 standard type-effectiveness rows. For an existing catalogue, run `python -m app.sync --types-only` once to add/populate the new `TypeChart` table without resetting teams or profiles. Targeted `--pokemon` runs skip the chart. [Type storage and change propagation](TYPE_DATA.md).

- If the index cannot be read, nothing is written.
- A Pokémon whose detail request fails keeps its previous row; the command lists failed IDs and exits non-zero.
- `GET /api/health` reports the number of synced Pokémon; `0` means the sync has not run.

Run it once before first use and then weekly. The job compares consumed fields and records changes before saving, using `BEGIN IMMEDIATE` to serialize comparison/write transactions. Fetches happen before the transaction. `python -m app.sync --pokemon pikachu squirtle` skips the index and uses the same comparison/save path for just those names. Each run reports fetched/changed Pokémon, event count, failed IDs or names and old/new values. See [Task 2](TASK2.md) for the CLI demo and cron setup.

## Catalogue maintenance

Use `rewind` to set explicit stat values in the local catalogue, for example to reproduce a data issue or recheck selected values through sync. It is a general maintenance command; the alert demonstration is one use of it.

```sh
# From backend/, using the API's DATABASE_URL and virtual environment:
python -m app.rewind pikachu:speed=80 squirtle:attack=40
python -m app.sync --pokemon pikachu squirtle
```

Each argument is `POKEMON:STAT=VALUE`; the value must be a nonnegative integer. Valid stats are `hp`, `attack`, `defense`, `special-attack`, `special-defense` and `speed`. Multiple Pokémon and multiple stats on one Pokémon are supported. Missing Pokémon, unknown stats, duplicate edits, invalid values or no-ops reject the whole batch without partial writes.

Rewind updates only the configured database and reports the old and new values. It requires a previously synced catalogue, makes no network requests, and inserts no change events. The next manual or scheduled sync reads real PokéAPI values and records any differences from this updated baseline. Existing change events and profile dismissal markers are preserved. Rewind sets the supplied values; it does not restore a snapshot, undo historical events, or create a permanent override.

## Configuration and data

Task 2 adds `Profile.alerts_seen_through`. `create_all` cannot add this column to an existing table. There is no deployed database yet: delete the local disposable database, rerun `python -m app.sync`, and recreate demo profiles/teams. Stop the API first. This loses the local profiles, teams and sessions, so export anything you need before resetting. Do not use this procedure for a future deployed database; use a migration instead.

```sh
# From backend/, for the default local database only, after stopping the API:
rm data/pokemon.db
python -m app.sync
```

If `DATABASE_URL` is set, reset the database at that configured path instead of assuming the default. The implementation can also be evaluated against a new database path while preserving the old one.

- `DATABASE_URL`: defaults to `sqlite:///./data/pokemon.db`, relative to the backend working directory. For deployment use an absolute durable path such as `sqlite:////data/pokemon.db`. The app and the sync job read the same variable.
- `COOKIE_SECURE=1`: required when hosting over HTTPS; leave unset for local HTTP. Sessions expire after seven days and are revoked on sign-out; expired sessions are removed when a trainer enters. Tokens are stored hashed in SQLite.
- The schema is created with SQLModel `create_all`, which does not alter existing tables. Before the first public deployment this is acceptable: after a schema change, delete the local `data/pokemon.db` and run the sync again. Introduce migrations before any schema change to a deployed database.

Profiles are a deliberate demo identity mechanism, not authentication. Entering an existing username opens that same profile. No password or personal data is collected. Production identity and migration constraints are documented in the README.
