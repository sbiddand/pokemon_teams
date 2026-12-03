# Matchup model v1 — provisional for review

Shiv approved heuristic Easy/Medium/Hard labels and excluded a playable battle simulator. The exact formula below was proposed and implemented by AI; it still needs Shiv's review. It estimates a matchup edge, never a win probability.

## Candidate pool

Fetch the current 18 standard type resources from PokéAPI. For each type, sort eligible Pokémon resource IDs and take four evenly spaced positions (including the first and last). Add the player's roster and deduplicate IDs. This yields at most 78 candidates, cached in SQLite. The same input/data snapshot produces the same pool at every difficulty.

This bounded sample controls first-use latency and avoids downloading every detailed Pokémon record to generate one opponent. It is not a globally optimal search over all Pokémon. Sampling by ID is a simple baseline and can overrepresent unusual forms; comparing sampling strategies is a deliberate follow-up decision.

## Score

For candidate A and player Pokémon B:

1. `attack(A,B)` = best type-effectiveness multiplier among A's own types against B's types. Multiply effects across both defending types. This assumes access to a representative attack of an own type; actual moves are not chosen.
2. `signal(m)` = `log2(m)`; immunity maps to `-3` so it stays finite and is penalized more than quarter effectiveness.
3. `type_edge` = `(signal(attack(A,B)) - signal(attack(B,A))) / 5`.
4. `stat_edge` = `(BST(A) - BST(B)) / max(BST(A), BST(B))`, where BST sums all six base stats.
5. `speed_edge` = `(speed(A) - speed(B)) / max(speed(A), speed(B))`.
6. `pair_score` = `0.60 * type_edge + 0.30 * stat_edge + 0.10 * speed_edge`.

Average pair scores across every player Pokémon to rank each candidate. This treats all opposing slots equally and intentionally does not simulate turn order. Team edge is the mean of the selected candidate scores; positive favors the generated opponent. Speed appears in BST and receives an additional explicit weight.

## Difficulty and constraints

- **Easy:** sort ascending by score, take the first N distinct species.
- **Medium:** sort by absolute score (closest to zero), take N distinct species. This favors individually balanced answers rather than canceling one extreme mismatch with another.
- **Hard:** sort descending by score, take the first N distinct species.

N equals the player's team size (1–6). Break ties by Pokémon ID. Alternate forms share a species ID and cannot occupy two slots. Mirror species across opposing teams are allowed. Easy and Hard are the minimum/maximum sum under this sampled, independent scoring model and species constraint; Medium minimizes the sum of absolute individual scores. None implies optimal actual battle performance.

For the same pool, mean Easy edge <= Medium edge <= Hard edge. If all available candidates favor one side, the UI reports the actual assessment rather than inventing a balanced match. “Balanced by this model” means absolute team edge <= 0.08; that threshold and the weights are proposed defaults, not calibrated facts.

## Review and tests

Review immunity, dual typing, the 60/30/10 weights, candidate sampling, the 0.08 balance threshold, and examples from live data. Automated tests cover hand-checked multipliers, antisymmetry, repeatability, equal sizes 1–6, species uniqueness, ordered difficulty, profile ownership and saving a generated opponent.

Not modeled: move sets, abilities, items, levels, EVs/IVs, weather, switching, status, battle rules, and team synergy beyond averaged pairwise coverage. These limitations belong in the demo explanation.

## Observed examples for Shiv's review

Computed on December 2, 2026 from the local cache populated by live PokéAPI responses; these are observations of this model, not measured battle outcomes. Upstream changes or a new sampler may change the results. Positive scores favor the opponent.

| Player team | Candidates | Easy edge | Medium edge | Hard edge |
| --- | ---: | ---: | ---: | ---: |
| Charmander | 65 | -0.3814 | 0.0000 | +0.5281 |
| Squirtle, Charizard, Bulbasaur | 65 | -0.2491 | +0.0008 | +0.2759 |
| Squirtle, Wartortle, Blastoise | 67 | -0.3198 | -0.0027 | +0.3888 |

For the mixed team, Easy selects Sandshrew/Caterpie/Clefairy, Medium selects Pumpkaboo Average/Emboar/Tinkatuff, and Hard selects Zekrom/Latios Mega/Ampharos Mega. This illustrates the model's preference for stronger forms in Hard; it does not enforce a particular game's competitive legality or ban legendary Pokémon.

For a single Charmander, Medium returns Charmander: a mirror is exactly balanced under this symmetric score. Whether to discourage mirrors, restrict special forms, or choose a more diverse candidate pool is a product decision for review. Those choices would change the available pool and should be applied consistently across difficulties. Different evolutions such as Squirtle/Wartortle/Blastoise remain valid together because their species IDs differ.
