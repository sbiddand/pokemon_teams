import { useState } from "react";
import { displayName } from "./PokemonCard.jsx";
import { simulateBattle } from "./battle.js";

export default function BattleSimulation({ team, opponent, disabled }) {
  const [battle, setBattle] = useState(null);
  const [error, setError] = useState("");

  function runBattle() {
    setError("");
    try {
      setBattle(
        simulateBattle(team.pokemon, opponent.pokemon, opponent.explanations),
      );
    } catch (error) {
      setBattle(null);
      setError(error.message);
    }
  }

  return (
    <section className="battle-simulation" aria-label="Battle simulation">
      <button
        type="button"
        className="button primary battle-button"
        disabled={disabled}
        onClick={runBattle}
      >
        Battle Simulation
      </button>
      <p className="muted battle-caption">
        A quick battle in roster order. Survivors keep their HP.
      </p>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {battle && (
        <div className="battle-report">
          <h3>Battle log</h3>
          <ol className="battle-log" aria-label="Knockouts in order">
            {battle.knockouts.map((round, index) => (
              <li key={index}>
                <span className="battle-step" aria-hidden="true">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <div>
                  <span
                    className={
                      round.winnerSide === "player"
                        ? "battle-your-ko"
                        : "battle-opponent-ko"
                    }
                  >
                    {round.winnerSide === "player" ? "Your " : "Opponent’s "}
                    <strong>{displayName(round.winner.name)}</strong>
                  </span>{" "}
                  beat {round.winnerSide === "player" ? "opponent’s " : "your "}
                  <strong>{displayName(round.loser.name)}</strong>.
                  <p>
                    {round.attacks} {round.attacks === 1 ? "attack" : "attacks"}{" "}
                    · Winner has {round.remainingHp} HP left
                  </p>
                  {round.basicStrikeSides.length > 0 && (
                    <p>
                      Neutral basic strike:{" "}
                      {round.basicStrikeSides
                        .map((side) =>
                          side === "player"
                            ? "your Pokémon"
                            : "opponent’s Pokémon",
                        )
                        .join(" and ")}
                      .
                    </p>
                  )}
                </div>
              </li>
            ))}
          </ol>
          <p role="status" className={`battle-outcome ${battle.winner}`}>
            <strong>
              {battle.winner === "player"
                ? "Your team won!"
                : "Your team lost."}
            </strong>
            <span>
              {battle.remaining} Pokémon left on{" "}
              {battle.winner === "player" ? "your team" : "the opponent’s team"}{" "}
              · {battle.attacks} total{" "}
              {battle.attacks === 1 ? "attack" : "attacks"}
            </span>
          </p>
        </div>
      )}
      <details className="battle-rules">
        <summary>Simple battle rules</summary>
        <p>
          Teams enter in their displayed order. Base HP is starting health; the
          faster Pokémon attacks first in each matchup. Your Pokémon goes first
          on a speed tie. A knockout ends that exchange, and the winner keeps
          its remaining HP.
        </p>
        <p>
          Damage = floor(20 × Attack ÷ Defense × best type multiplier), with at
          least 1 damage. The multiplier is the same one shown in Deals / Takes.
          If it is 0×, a weaker neutral basic strike uses 10 × Attack ÷ Defense
          instead. HP, Attack and Defense have a minimum of 1.
        </p>
        <p>
          This simplified simulation uses physical attacks only. No movesets,
          abilities, items, critical hits, randomness or switching. The same
          lineups give the same result; the Edge score and difficulty label do
          not guarantee the winner.
        </p>
      </details>
    </section>
  );
}
