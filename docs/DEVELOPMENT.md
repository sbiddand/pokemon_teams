# Development

Requires Python 3.12+ and Node 22.12+; the checked-in frontend lockfile uses pnpm 11.25.0 (`npm install -g pnpm@11.25.0` if needed).

## Local setup

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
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

## Configuration and data

- `DATABASE_URL`: defaults to `sqlite:///./data/pokemon.db`, relative to the backend working directory. For deployment use an absolute durable path such as `sqlite:////data/pokemon.db`.
- `COOKIE_SECURE=1`: required when hosting over HTTPS; leave unset for local HTTP. Sessions expire after seven days and are revoked on sign-out. Tokens are stored hashed in SQLite.
- Current schema is created with SQLModel `create_all` for a new database. This does not migrate existing columns. Introduce explicit migrations before any incompatible schema change; never delete the deployed DB to upgrade it.

Profiles are a deliberate demo identity mechanism, not authentication. Entering an existing username opens that same profile. No password or personal data is collected. Production identity and migration constraints are documented in the README.
