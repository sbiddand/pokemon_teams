# Counter-team model v2 — decisions for review

Sazid preferred interesting difficulty-based matchups. Shiv approved heuristic Easy/Medium/Hard labels and no battle simulator. The formula and weights below were proposed by AI and remain open for Shiv's review. Scores are never calibrated win probabilities.

## Inputs and candidate pool

The route reads the selected owned team, the entire locally synced catalogue, and `TypeChart` from SQLite. No request-time network service or `Catalog` object is required. All 1,351 stored Pokémon were eligible during the December 3 check. The v1 sample of at most 78 candidates is unnecessary now that all data is local. The same data and candidate pool are used at every difficulty; ID breaks ties deterministically.

The outgoing multiplier comes from the [PokéAPI type resource](https://pokeapi.co/docs/v2#types), as explained in [TASK2.md](TASK2.md#type-chart). Multiply across defending types: Water→Rock/Ground is 4×; Electric→Water/Ground is 0×. Attack direction matches the [reference chart](https://pokemondb.net/type) supplied in the brief. Incomplete chart data returns a useful 503 message; initialize it with `python -m app.sync --types-only`.

## Score and selection

For candidate A against player Pokémon B:

1. Choose the best effectiveness among A's own types against B, and vice versa. This assumes a representative own-type move; actual moves are not selected.
2. Convert the multiplier with `log2(m)`, mapping immunity to −3.
3. Type edge is the outgoing signal minus the incoming signal, divided by 5.
4. Stat edge is the difference in base-stat totals divided by the larger total; speed edge uses the same normalization. A denominator floor of 1 keeps maintenance-set zero stats finite.
5. Pair score is **60% type edge + 30% stat edge + 10% speed edge**. Average across all player Pokémon to rank candidates; average the chosen candidates for the team score. Positive favors the opponent.

Easy takes the lowest scores, Hard the highest, and Medium the closest individual scores to zero. Select N distinct species, where N is the player's team size (1–6). Alternate forms share a species ID. Opposing teams may share species, including mirrors. Easy ≤ Medium ≤ Hard for this independent scoring objective; a balanced matchup may be unattainable. “Balanced by this model” means absolute team score ≤ 0.08. Neither the threshold nor the weights is calibrated.

## Explain every matchup

Shiv requested full-team explanations after the original one-best/one-watch descriptions repeatedly named the same targets. Generation already compares every candidate with every selected Pokémon; this change exposes those comparisons without changing the formula, rankings, difficulty settings or chosen roster.

Each generated Pokémon now has one comparison for every selected team member, in saved-team order. The summary groups targets by the existing pair score: **Good against** for positive, **Weak against** for negative and **Even** for zero after rounding to four decimals. These are model edges, not predictions of a battle result; type effectiveness alone does not determine the group because stats and speed also contribute. Empty groups are omitted. Every target appears exactly once in the summary.

An expandable table shows every pair's outgoing multiplier (Deals), incoming multiplier (Takes) and score (Edge). Both directions use the same best own-type attack assumption as generation. This preserves immunities, resistances and dual-type effects, and makes two-way vulnerabilities visible even when the overall model favors one Pokémon. A team of six produces 36 pair explanations. This describes all pairs; it does not add a requirement that each player Pokémon has a dedicated favorable counter or introduce team-synergy optimization.

The API adds `matchups` to each explanation while retaining the previous best/watch fields for older clients. AI selected the grouping and expandable-table presentation in response to Shiv's requested coverage; the scoring model remains v2.

### Show the Edge calculation

Shiv requested transparent math on hover. Each Edge score now opens an explanation on hover, keyboard focus or tap; Escape, moving away without focus, blur or tapping outside dismisses it. The popup identifies the generated opponent and selected Pokémon, then shows the actual type signals, stat totals, speeds, weights, divisors and weighted contributions. Immunity is explicitly mapped to −3 instead of showing `log₂(0)`. The summed contributions explain the displayed score; positive still favors the generated opponent.

The API returns `calculation` for each pair from the same arithmetic used by `pair_score`, so the UI does not maintain its own scoring formula. The whole-team Edge explains the mean across all N×N pairings using `score_calculation`. Calculation inputs and contributions retain precision; the popup labels its displayed values as rounded. These fields are additive, and the UI can still display scores from an older API response. Selection, weights, ordering, model version and the mathematical formula are unchanged.

## Observed example and limitations

For Bulbasaur/Charmander/Squirtle, on December 3:

| Difficulty | Generated team | Edge |
| --- | --- | ---: |
| Easy | Sunkern, Cleffa, Snom | −0.2768 |
| Medium | Torkoal, Clefable, Crabrawler | +0.0005 |
| Hard | Palkia Origin, Eternatus Eternamax, Walking Wake | +0.4033 |

Each measured pair of repeated local API requests took approximately 58–59 ms; this is one local observation, not a performance guarantee. Generation is deterministic for a given snapshot. The UI clears a result when its source team changes, ignores late responses, and can save the returned roster as a normal team.

**Review decisions:** the full catalogue includes legendary and special forms, so Hard can select forms unavailable under a particular game's rules. There is currently no legality, generation or legendary filter. Adding one should constrain all difficulty pools consistently. Other assumptions to review are the 60/30/10 weights, mirror teams, and the 0.08 balance label.

No movesets, abilities, items, levels, EVs/IVs, weather, switching, battle turns or team synergy are modeled. Team ordering is persisted but this average-pair scoring model does not simulate lead order. This is an explainable opponent recommendation, not a claim of optimal play under real battle rules.
