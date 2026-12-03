# Pokémon Team Builder

**Status:** profile entry, catalogue and saved teams implemented. Matchups and change alerts are next. [Run and test](docs/DEVELOPMENT.md) · [Engineering plan](docs/ENGINEERING_PLAN.md).

Browse all Pokémon with names, types, stats, and sprites; create, edit, delete, and reorder saved teams of up to six; generate equally sized opponents; and surface relevant data changes.

## Stack and tradeoffs

- **Python + FastAPI:** testable scoring/scanning modules behind a validated API; backend-enforced team constraints and persistence.
- **React (JavaScript) + Vite:** interactive roster selection and animation in a client-rendered app. Server rendering is unnecessary for this prototype. [React guidance](https://react.dev/learn/build-a-react-app-from-scratch).
- **Catalogue sync:** a CLI job (`python -m app.sync`) copies the PokéAPI fields the app uses into SQLite. Requests never call PokéAPI, so browsing, team validation and future matchup scoring read one local table, and the Task 2 scanner extends the same job.
- **SQLite via SQLModel:** minimal-setup relational storage for profiles, teams, ordered members, snapshots, and changes. Deploy one backend instance with durable disk storage and backups. SQLite serializes writes; consider PostgreSQL for multiple instances or sustained concurrent writes. [FastAPI database guide](https://fastapi.tiangolo.com/tutorial/sql-databases/), [SQLite tradeoffs](https://www.sqlite.org/whentouse.html).

## Experience: choose your fighters

Inspired by Super Smash Bros., Tekken, and Street Fighter: character selection, expressive feedback, a six-slot team dock, and a dramatic “VS” reveal. Team building should feel like preparing for a match. Preserve readable stats, mobile/keyboard access, and reduced-motion support. Cheesy arcade music is final polish: opt-in, with mute/volume controls. A playable battle simulator is outside the proposed initial scope.

## Clarifications that shaped the design

| Question raised with Holocene | Response from Sazid Khan | Decision |
| --- | --- | --- |
| Password authentication or username-only entry? | Username is sufficient; explain production transition. | Persist teams/alerts under username-selected demo profiles. |
| Strongest counter or interesting difficulty-based matchups? | Both acceptable; settings preferred. | Easy, Medium, and Hard, from the player's perspective. |

**Human override:** AI proposed allowing duplicate Pokémon; Shiv overrode that default to require one per species, including alternate forms. Shiv also approved the username policy, heuristic difficulty labels and no playable battle simulator; scoring details remain provisional.

## Username prototype to production

Username-only entry does not prove ownership: anyone entering that name can access the profile. Store relationships against immutable internal user IDs; usernames are labels.

For production, use a managed identity provider, map verified identities to internal IDs, establish secure expiring sessions, and check team/alert ownership on every request. Include recovery, login throttling, and authorization tests. Reset demo profiles or verify ownership separately before migration; matching usernames cannot authorize account linking. [OWASP authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) and [authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html).

## Matchup design: proposed model

Easy favors the player; Medium targets balance; Hard favors the opponent. Propose scoring type advantage, defensive coverage, and base stats, selecting equal-sized opponents within difficulty bands, and explaining strengths/weaknesses. Labels represent heuristic difficulty, not measured win probabilities or guaranteed optimal teams. Weights, search strategy, duplicate rules, and calibration examples remain open.

## Change alerts and evidence

Propose a scheduled backend job comparing normalized snapshots of every upstream field used, including scoring's type relations. First scan establishes a baseline; subsequent differences record before/after values and detection times. Alert profiles with affected saved Pokémon for seven days after detection; this timestamp does not claim when upstream editing occurred.

Demonstrate fixture changes through the real scanner/alert pipeline without duplicate events on repeat scans. Validate team limits, order persistence, profile isolation, difficulty behavior, and the seven-day boundary. Cadence and hosting remain open.

**Before submission:** complete remaining slices and verify the public deployment. **AI assistance:** [contribution record](docs/AI_USAGE.md); human review is pending.
