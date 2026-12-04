# Development

Requires Python 3.12+ and Node 22.12+. The frontend lockfile uses pnpm 11.25.0 (`npm install -g pnpm@11.25.0` if needed).

## Local setup

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m app.sync    # copy PokéAPI into the database (a minute or two)
python -m uvicorn --factory app.main:create_app --reload --host 127.0.0.1 --port 8000
```

In a second terminal:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open http://127.0.0.1:5173. Vite proxies `/api` to the backend, so use this origin consistently for the session cookie. API documentation is at http://127.0.0.1:8000/docs.

After `pnpm build`, restart the API: it then serves the compiled app and the API together at http://127.0.0.1:8000.

## Checks

```sh
cd backend && .venv/bin/python -m pytest
cd frontend && pnpm exec prettier --check src && pnpm test && pnpm build
```

CI runs the same checks on every pull request. Tests never call the live PokéAPI.

## Catalogue sync

`python -m app.sync` is the only code that calls PokéAPI; request handlers read SQLite, so browsing and opponent generation keep working when PokéAPI is down. `GET /api/health` reports the number of stored Pokémon, and `0` means the sync has not run. Run it once before first use, then weekly.

Modes, failure handling, the type chart and change detection are described in [TASK2.md](TASK2.md).

## Catalogue maintenance

`rewind` sets explicit stat values in the local catalogue, for example to reproduce a data issue or to recheck values through the next sync:

```sh
# From backend/, with the API's DATABASE_URL and virtual environment:
python -m app.rewind pikachu:speed=80 squirtle:attack=40
python -m app.sync --pokemon pikachu squirtle
```

Each argument is `POKEMON:STAT=VALUE` with a non-negative integer value; stats are `hp`, `attack`, `defense`, `special-attack`, `special-defense` and `speed`. The whole batch is rejected, with nothing saved, if any edit names a missing Pokémon or unknown stat, repeats an edit, or changes nothing.

Rewind makes no network requests and records no change events; the next sync compares real PokéAPI values with the edited copy. It does not restore snapshots, undo events or create a permanent override.

## Configuration and data

- `DATABASE_URL` defaults to `sqlite:///./data/pokemon.db`, relative to `backend/`. In production, use an absolute path on a durable disk, such as `sqlite:////data/pokemon.db`. The API, sync and rewind all read it.
- `COOKIE_SECURE=1` is required behind HTTPS; leave it unset for local HTTP. Sessions last seven days, are revoked on sign-out, and are stored as token hashes. Expired sessions are removed when a trainer enters.

The schema is created with SQLModel `create_all`, which adds new tables but never changes existing ones. A local database created before `Profile.alerts_seen_through` existed must be reset: stop the API, delete the database file (`data/pokemon.db` by default, or the path in `DATABASE_URL`), run `python -m app.sync`, and recreate demo profiles and teams. Add migrations before changing the schema of a deployed database.

Profiles are a deliberate demo mechanism, not authentication: entering an existing username opens that profile. The production identity plan is in the README.

## Deploying

For the prepared Docker Compose setup, IP-address HTTPS, persistent volumes, scheduling and recovery, follow [DEPLOYMENT.md](DEPLOYMENT.md).

1. Run one API instance with a durable disk for SQLite. A serverless or ephemeral filesystem does not persist data.
2. Build the frontend so the API serves it from the same origin.
3. Set `DATABASE_URL` to an absolute path on that disk, and `COOKIE_SECURE=1` behind HTTPS.
4. Run `python -m app.sync` once, then install the [weekly cron job](TASK2.md#weekly-schedule) against the same database and confirm one scheduled run.
5. From a clean browser, smoke-test the public URL; restart the service and confirm teams persist.
6. Make the repository public or invite reviewers, and add the public URL to the README.
