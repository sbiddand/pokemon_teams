# Challenger model reference

The [README](../README.md#3-how-the-challenger-team-is-picked) explains the idea with a worked example. This page lists the exact rules and API fields. The code is in [`backend/app/matchups.py`](../backend/app/matchups.py).

## Rules

- **Inputs.** The route reads the signed-in profile's team, every stored Pokémon and the `TypeChart` table from SQLite. It makes no network calls. Every stored Pokémon whose types are in the chart is a candidate (all 1,351 on the live server).
- **Type edge.** Each side uses its best own-type attack. Multipliers come from `TypeChart` (PokéAPI's [type resource](https://pokeapi.co/docs/v2#types)) and multiply across a defender's two types. Each multiplier becomes `log2(m)`, with immunity mapped to −3. Type edge = (outgoing − incoming) ÷ 5.
- **Stat and speed edges.** Difference in base-stat total, or in speed, divided by the larger value. The divisor never goes below 1, so zero stats stay finite.
- **Pair score.** `WEIGHTS` gives 60% type, 30% stat total and 10% speed. A positive score favors the opponent, and swapping the two Pokémon gives the exact negative.
- **Ranking.** Each candidate's mean pair score across the player's team. Easy sorts lowest first, Hard highest first, and Medium by distance from zero. Ties go to the lower Pokémon ID, so results repeat for the same data.
- **Selection.** N distinct species, where N is the team size (1–6). Alternate forms share a species ID. The opponent may share species with the player.
- **Team score.** The mean pair score over all N × N pairs. The label is "Balanced by this model" when its absolute value is at most 0.08; otherwise it says which side is favored. The 0.08 line and the weights are not calibrated.
- **Errors.** An empty team or an unsupported type returns 422. A missing or incomplete type chart returns 503 until `python -m app.sync --types-only` fills it.

## Response fields

`POST /api/teams/{id}/opponents` with `{"difficulty": "easy" | "medium" | "hard"}` returns:

- `pokemon`, `score`, `assessment`, `method`, `model_version`, `candidate_count` and `limitation`.
- `explanations`: one per chosen Pokémon. Each has `matchups`, one for every team member in saved order, with `score`, `attack_multiplier` (Deals), `incoming_multiplier` (Takes) and `calculation`. `calculation` holds each term's weight, inputs, divisor and weighted value, from the same function as the score. The older `best_against` and `watch_out_for` fields remain for compatibility.
- `score_calculation`: `pair_count` and `total_pair_score`, which explain the team score.

The UI groups each pick's matchups into Good against, Weak against and Even (by the sign of the rounded score), and shows any calculation on hover, keyboard focus or tap.

## Observed example

Team Bulbasaur, Charmander and Squirtle, against the full catalogue on December 3, 2026:

| Difficulty | Generated team | Edge |
| --- | --- | ---: |
| Easy | Sunkern, Cleffa, Snom | −0.2768 |
| Medium | Torkoal, Clefable, Crabrawler | +0.0005 |
| Hard | Palkia Origin, Eternatus Eternamax, Walking Wake | +0.4033 |

## Not modeled

Moves, abilities, items, levels, EVs and IVs, weather, switching, turns and team synergy. Team order is saved but not scored. There is no legality, generation or legendary filter, so Hard can pick forms that a given game's rules would not allow.

The optional [Battle Simulation](BATTLES.md) uses the displayed rosters and pair type multipliers in a separate, simplified HP battle. It does not change this generator or its Edge formula. Its result can differ from the Edge assessment because roster order, remaining HP and individual knockouts matter in that simulation.
