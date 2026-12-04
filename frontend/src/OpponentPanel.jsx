import { useState } from "react";
import { api } from "./api.js";
import { displayName } from "./PokemonCard.jsx";

// Workspace remounts this panel (via `key`) whenever the team or its roster
// changes, so a result, or a late response, never outlives its team.
export default function OpponentPanel({
  team,
  onSave,
  disabled,
  onSessionExpired,
}) {
  const [difficulty, setDifficulty] = useState("medium");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function findOpponent() {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(
        await api(`/teams/${team.id}/opponents`, {
          method: "POST",
          body: JSON.stringify({ difficulty }),
        }),
      );
    } catch (error) {
      if (error.status === 401) onSessionExpired();
      else setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="opponent-panel" aria-label="Opponent generator">
      <p className="eyebrow">PICK YOUR CHALLENGE</p>
      <h2>Meet your match.</h2>
      <fieldset disabled={busy || disabled}>
        <legend>Opponent difficulty</legend>
        <div className="difficulty-options">
          {["easy", "medium", "hard"].map((level) => (
            <button
              className={difficulty === level ? "selected" : ""}
              type="button"
              key={level}
              aria-pressed={difficulty === level}
              onClick={() => {
                setDifficulty(level);
                setResult(null);
              }}
            >
              {level}
            </button>
          ))}
        </div>
      </fieldset>
      <p className="muted">
        {difficulty === "easy"
          ? "An advantage for your team."
          : difficulty === "hard"
            ? "A rival built to challenge your lineup."
            : "A closer contest on paper."}
      </p>
      <button
        className="button primary generate-button"
        onClick={findOpponent}
        disabled={busy || disabled || !team?.pokemon.length}
      >
        {busy ? "Scouting opponents…" : "Find my opponent"}
      </button>
      {!team?.pokemon.length && (
        <p className="muted">Add a Pokémon to your team to begin.</p>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {result && (
        <div className="opponent-result">
          <div className="versus" aria-label="Opponent ready">
            VS <span>CHALLENGER READY</span>
          </div>
          <p className="assessment">{result.assessment}</p>
          <p className="muted">
            Matchup edge: {result.score > 0 ? "+" : ""}
            {result.score.toFixed(3)} · positive favors the opponent.
          </p>
          <ol>
            {result.pokemon.map((pokemon, index) => {
              const reason = result.explanations[index];
              return (
                <li key={pokemon.id}>
                  {pokemon.sprite && (
                    <img src={pokemon.sprite} width="64" height="64" alt="" />
                  )}
                  <div>
                    <strong>{displayName(pokemon.name)}</strong>
                    <p className="muted">
                      {pokemon.types?.map(displayName).join(" / ")}
                    </p>
                    <p>
                      Best model matchup: {displayName(reason.best_against)} (
                      {reason.attack_multiplier}× type effectiveness).
                    </p>
                    <p>
                      Watch: {displayName(reason.watch_out_for)} (
                      {reason.incoming_multiplier}× incoming type
                      effectiveness).
                    </p>
                  </div>
                </li>
              );
            })}
          </ol>
          <button
            className="button"
            disabled={disabled}
            onClick={() =>
              onSave(
                `${team.name.slice(0, 32)} · ${result.difficulty} rival`,
                result.pokemon.map((p) => p.id),
              )
            }
          >
            Save opponent as a team
          </button>
          <details>
            <summary>How this matchup was chosen</summary>
            <p>{result.limitation}</p>
            <p>
              {result.method}. {result.candidate_count} candidates considered.
              Model: {result.model_version}.
            </p>
          </details>
        </div>
      )}
    </section>
  );
}
