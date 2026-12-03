# AI contribution record

Keep this record factual as work progresses. A generated implementation is not evidence of human review.

| Stage | Assistance | Human input / review status |
| --- | --- | --- |
| Design | Codex read the supplied brief, researched documentation, and drafted the README. | Shiv selected the stack direction and fighting-game UX; supplied Sazid's username and difficulty clarifications. |
| Planning | Codex drafted incremental PR boundaries, acceptance checks and proposed defaults. | Engineering plan awaits Shiv's PR review. |
| Foundation | Codex implemented the React/FastAPI/SQLite scaffold, profile sessions, tests and CI configuration, and ran local checks. | Shiv authorized independent implementation; code and assumptions await PR review. |
| Species uniqueness | AI initially proposed allowing duplicate Pokémon because the brief did not prohibit them. | Shiv challenged the gameplay assumption and **overrode the AI's default**: one Pokémon per species per team, including alternate forms. Different evolutions remain distinct; opposing teams may share species. |
| Confirmed scope | Codex proposed case-insensitive 3–24-character usernames, heuristic difficulty labels and no playable battle simulator. | Shiv approved the username policy, heuristic labels and no-simulator scope. Scoring details and weights still need review. |
| Task 1 catalogue and teams | Codex implemented caching, roster browsing, team CRUD/reordering, species validation and tests. | Shiv explicitly overrode the initial AI duplicate policy; code review remains pending. |
| Task 1 opponents and validation | Codex implemented the bounded candidate sampler, 60/30/10 scoring, difficulty selection, explanations and save flow; ran automated tests, production build and live browser checks. | Exact weights, sampling, balance threshold and example matchups are AI-proposed defaults awaiting Shiv's PR review. Approval of heuristic labels does not imply approval of this formula. |

Record implementation and testing assistance in the relevant PR and update this file when that slice is ready. Do not claim independent authorship or completed human review unless it occurred.
