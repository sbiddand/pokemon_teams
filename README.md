# Pokémon Team Builder

**Status:** Task 1 implemented locally: username profiles, full catalogue, saved teams and difficulty-based opponents. Task 2 change alerts and public deployment remain. [Run and test](docs/DEVELOPMENT.md) · [Demo](docs/DEMO.md) · [Engineering plan](docs/ENGINEERING_PLAN.md).

Browse Pokémon with names, types, six base stats and sprites; create, rename, delete and reorder multiple teams of up to six; generate and save equally sized opponents.

## Stack and tradeoffs

- **Python + FastAPI:** testable scoring/scanning modules behind a validated API; backend-enforced team constraints and persistence.
- **React (JavaScript) + Vite:** interactive roster selection and animation in a client-rendered app. Server rendering is unnecessary for this prototype. [React guidance](https://react.dev/learn/build-a-react-app-from-scratch).
- **Catalogue sync:** a CLI job (`python -m app.sync`) copies the PokéAPI fields the app uses into SQLite. Requests never call PokéAPI, so browsing, team validation and future matchup scoring read one local table, and the Task 2 scanner extends the same job.
- **SQLite via SQLModel:** minimal-setup relational storage for profiles, teams, ordered members, snapshots, and changes. Deploy one backend instance with durable disk storage and backups. SQLite serializes writes; consider PostgreSQL for multiple instances or sustained concurrent writes. [FastAPI database guide](https://fastapi.tiangolo.com/tutorial/sql-databases/), [SQLite tradeoffs](https://www.sqlite.org/whentouse.html).

## Experience: choose your fighters

Inspired by Super Smash Bros., Tekken and Street Fighter: character selection, a six-slot team dock and a “VS” reveal, with readable stats, mobile layout and keyboard reorder controls. Optional music is later polish. Shiv approved excluding a playable battle simulator from the MVP.

## Clarifications that shaped the design

| Question raised with Holocene | Response from Sazid Khan | Decision |
| --- | --- | --- |
| Password authentication or username-only entry? | Username is sufficient; explain production transition. | Persist teams/alerts under username-selected demo profiles. |
| Strongest counter or interesting difficulty-based matchups? | Both acceptable; settings preferred. | Easy, Medium, and Hard, from the player's perspective. |

**Human override:** AI proposed allowing duplicate Pokémon; Shiv overrode that default to require one per species, including alternate forms. Shiv also approved the username policy, heuristic difficulty labels and no playable battle simulator; scoring details remain provisional.

## Username prototype to production

Username-only entry does not prove ownership: anyone entering that name can access the profile. Store relationships against immutable internal user IDs; usernames are labels.

For production, map verified identities from a managed provider to internal IDs; use secure expiring sessions, recovery, throttling and ownership checks on every team/alert request. Reset demo profiles or verify ownership separately before migration; matching usernames cannot authorize account linking. [OWASP authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html).

## Matchup design: implemented, provisional model

Easy selects low opponent scores; Medium selects scores nearest zero; Hard selects high scores. The score combines type pressure (60%), base-stat total (30%) and speed (10%) across player matchups. Search is bounded to at most 78 candidates, enforces species uniqueness and explains each choice. These are **heuristics, not calibrated win probabilities or battle-optimal teams**. Weights, sampling and examples await Shiv's review; [formula and limitations](docs/MATCHUPS.md).

## Change alerts and evidence

Task 2 will compare normalized snapshots of every consumed upstream field, including type relations. First scan establishes a baseline; later differences record before/after values and detection times. Show relevant changes for seven days after detection, without claiming an upstream edit time. Current caching does not yet refresh or detect changes.

Demonstrate labeled fixture changes through the real scanner/alert pipeline, proving repeat scans do not duplicate events. Cadence and hosting remain open.

**Evidence:** 35 backend tests, 10 frontend tests, production build and live browser checks. **AI assistance:** [contribution record](docs/AI_USAGE.md); code review is pending. Complete Task 2 and verify deployment before submission.
