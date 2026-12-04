# Pokémon Team Arena

A fighting-game-inspired team builder with saved rosters, explainable opponents and data-change alerts. **[Try the live app](https://45.63.11.163)** — enter a username to start, or use `case_study_check` for prepared teams. Hosted functionality was verified December 4, 2026; reviewer repository access remains a submission step. [Requirement audit](docs/VALIDATION.md) · [Setup and tests](docs/DEVELOPMENT.md) · [Vultr deployment](docs/DEPLOYMENT.md).

## Architecture

React JavaScript/Vite serves the responsive UI; Python/FastAPI owns validation, scoring and profile scoping. SQLite/SQLModel keeps a single-instance MVP simple. Teams, ordered members, sessions, Pokémon and type effectiveness persist on disk. The CLI sync is the only PokéAPI client; browser requests read SQLite, so upstream outages do not stop browsing or generation. Production needs durable storage/backups; multiple writers may justify PostgreSQL.

## Product decisions

Sazid approved username-only entry with a production plan and preferred interesting Easy/Medium/Hard matchups. Shiv chose the game-focused UX and approved heuristic difficulty labels, without calibrated win probabilities or a battle simulator.

**Human override:** AI initially allowed duplicate Pokémon. Shiv required one per species per team, including alternate forms. Different evolutions remain distinct. Teams support 0–6 members; generating an opponent requires 1–6 and returns the same size.

The opponent model considers all locally stored candidates, combining type pressure (60%), base-stat total (30%) and speed (10%). Easy favors the player; Medium seeks scores near zero; Hard favors the opponent. These weights, mirrors and special/legendary forms remain review decisions. Moves, abilities, items and battle turns are excluded. [Formula, examples and limitations](docs/MATCHUPS.md).

## Identity and production

Case-insensitive usernames select shared demo profiles; they do not prove ownership. Production should map verified managed-provider identities to immutable profile IDs, use secure expiring sessions, recovery and throttling, and enforce ownership on every request. Reset demo profiles or verify ownership separately before linking identities; matching usernames are insufficient. Existing databases need the documented schema procedure; deployed changes need migrations.

## Changes and verification

Weekly full sync compares consumed Pokémon fields and the type chart, saving updates/events atomically. First observations create no alerts; failures preserve good data. Stats, types, names and relevant type-effectiveness changes produce one banner grouped by current teams. Species/sprite-URL changes are recorded only; image bytes are not compared.

Alerts last seven days from detection or until dismissed. One profile event-ID watermark preserves dismissal and leaves newer events visible. It also hides older changes that become relevant after team edits. “Found in our PokéAPI check on…” describes observation time; weekly detection can lag upstream changes by a week. No alert history.

`python -m app.rewind pikachu:speed=80` is general catalogue maintenance, followed by `python -m app.sync --pokemon pikachu` to reconcile with real data. [Live demonstration and recording](docs/TASK2.md) · [Weekly schedule](docs/TASK2.md#weekly-schedule).

**Validation:** CI runs the backend and frontend test suites, a formatting check and the production build. Real-data API checks, desktop/mobile browser checks and persistence across a service restart are recorded in the [requirement audit](docs/VALIDATION.md). [AI assistance and human decisions](docs/AI_USAGE.md) are recorded explicitly.
