# Bonus: Battle Simulation

One **Battle Simulation** button plays a complete battle between the selected team and the generated counter team. It lists each knockout in order, then “Your team won!” or “Your team lost.” The [README](../README.md#5-bonus-battle-simulation) explains why it exists, with a worked example.

## Rules

These are simple first-pass rules, not official Pokémon battle mechanics:

- Each side fields its first Pokémon, in the order displayed. When it is knocked out, the next teammate enters at full HP. The survivor keeps its remaining HP. The battle stops when one roster is exhausted; remaining teammates on the winning side do not need to enter.
- Base HP is starting health. Speed determines who attacks first in every matchup; attacks alternate until a knockout. A fainted Pokémon cannot counterattack. Equal Speed favors the player's Pokémon. This deterministic tie rule gives the player an advantage in exact mirrors.
- Only physical Attack and Defense are used. Damage per attack is `max(1, floor(20 × max(Attack, 1) / max(Defense, 1) × multiplier))`. Starting HP is at least 1, so CLI-edited zero stats remain well-defined.
- The multiplier is the existing best own-type attack against the target's types. The generated opponent uses **Deals**; the selected team's Pokémon uses **Takes**, because the table is written from the opponent's perspective. Dual-type effects and resistances carry through.
- If that multiplier is zero, the attacker uses a custom typeless **basic strike**: `max(1, floor(10 × max(Attack, 1) / max(Defense, 1)))`. This weaker fallback ensures that even two immune Pokémon finish a battle. The log identifies which side actually used it. This is not the official Struggle move.
- No movesets, special attacks, levels, abilities, items, status effects, critical hits, randomness, switching or player actions. Running again resets both rosters to full HP and gives the same outcome for the same input snapshot.

The knockout log records both Pokémon and their side (important for mirror matchups), attacks in that exchange and the survivor's remaining HP. The final result names the winning side and its remaining Pokémon count. Results appear immediately; there is no animation or playback timer.

## Scope and implementation

`frontend/src/battle.js` is a pure function over the selected team's stats and the generated opponent response. It works on separate health values and never mutates the input rosters. Since damage and attack order stay constant during an exchange, it computes attacks-to-knockout directly, equivalent to alternating hits until the first knockout. Each exchange eliminates one Pokémon, so two teams of six require at most 11 exchanges; unusually large HP does not cause a long per-hit loop.

`BattleSimulation.jsx` renders the button, ordered log, final result and expandable rules. It mounts only after an opponent has been generated. Changing difficulty, regenerating, changing the selected team or editing its roster clears the old battle alongside the old opponent result. The button is disabled while a team save/load is in progress. Missing stats or matchup data produce an error instead of an invented winner.

There is no new endpoint, external fetch, database table or stored battle history. Existing team saving and opponent selection remain unchanged. The current browser snapshot supplies battle inputs; reload and generate again to use newly synced data.

Edge remains the original 60/30/10 average-pair heuristic. This bonus does not calibrate difficulty or establish win probabilities. A simulated result may differ from the Edge assessment because ordered knockouts and HP carryover use a different model. The existing “How this matchup was chosen” explanation still describes generation.

## Verify

1. Select a saved team with 1–6 members and generate an opponent.
2. Click **Battle Simulation**. Follow the numbered knockouts: each defeated Pokémon leaves, the winner continues with reduced HP, and the next teammate enters in roster order.
3. Confirm the final win/loss and remaining count. Run again: the log should match exactly, and saved roster stats must stay unchanged.
4. Change difficulty, regenerate, or select/edit another team. The old log must disappear.
5. Expand **Simple battle rules** to inspect the damage formula, speed tie and immunity fallback.

Automated coverage includes hand-calculated full-roster exchanges and HP carryover, an opponent sweep, no post-KO counterattack, 4×/resisted type directions, mirror ties, mutual immunity, zero stats, six-member rosters, large HP, immutable inputs, repeatability, incomplete-data errors and result invalidation in the opponent panel. Run `pnpm test` and `pnpm build` from `frontend/`.
