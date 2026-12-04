import { useState } from "react";
import { api } from "./api.js";
import { displayName } from "./PokemonCard.jsx";
import ScoreHint, { signedScore } from "./ScoreHint.jsx";
import BattleSimulation from "./BattleSimulation.jsx";

const MATCHUP_GROUPS = [
  { label: "Good against", tone: "favorable", includes: (score) => score > 0 },
  {
    label: "Weak against",
    tone: "unfavorable",
    includes: (score) => score < 0,
  },
  { label: "Even", tone: "even", includes: (score) => score === 0 },
];

function PairCalculation({ pokemon, matchup }) {
  const calculation = matchup.calculation;
  const operand = (value) => (value < 0 ? `(${value})` : value);
  const signal = (multiplier, value) =>
    multiplier === 0
      ? "0× → −3 (immunity)"
      : `${multiplier}× → log₂(${multiplier}) = ${value}`;
  return (
    <ScoreHint
      score={matchup.score}
      label={`${displayName(pokemon.name)} vs ${displayName(matchup.name)}`}
    >
      <span>Generated opponent − your Pokémon</span>
      {[
        ["type", "Type pressure"],
        ["stats", "Base-stat total"],
        ["speed", "Speed"],
      ].map(([key, label]) => {
        const part = calculation[key];
        return (
          <span className="score-term" key={key}>
            <b>
              {label} ({Math.round(part.weight * 100)}%)
            </b>
            <span>
              {part.weight} × ({operand(part.opponent)} − {operand(part.player)}
              ) ÷ {part.divisor} = {signedScore(part.value, 6)}
            </span>
            {key === "type" ? (
              <span className="score-note">
                Deals: {signal(matchup.attack_multiplier, part.opponent)}.{" "}
                Takes: {signal(matchup.incoming_multiplier, part.player)}.
              </span>
            ) : (
              <span className="score-note">
                Divisor = max({part.opponent}, {part.player}, 1).
              </span>
            )}
          </span>
        );
      })}
      <span className="score-total">
        Edge ≈ {signedScore(calculation.type.value, 6)} + (
        {signedScore(calculation.stats.value, 6)}) + (
        {signedScore(calculation.speed.value, 6)}) ={" "}
        {signedScore(matchup.score)}
      </span>
      <span className="score-note">
        Display values are rounded; the model adds unrounded contributions.
        Positive favors the generated opponent.
      </span>
    </ScoreHint>
  );
}

function MatchupBreakdown({ pokemon, matchups }) {
  const name = displayName(pokemon.name);
  return (
    <>
      <dl className="matchup-summary" aria-label={`${name} matchup summary`}>
        {MATCHUP_GROUPS.map(({ label, tone, includes }) => {
          const targets = matchups.filter((matchup) => includes(matchup.score));
          return targets.length ? (
            <div className={tone} key={label}>
              <dt>{label}</dt>
              <dd>
                {targets.map((target) => displayName(target.name)).join(", ")}
              </dd>
            </div>
          ) : null;
        })}
      </dl>
      <details className="matchup-details">
        <summary>All {matchups.length} matchups</summary>
        <p>
          Deals / takes: type effectiveness. Hover, focus or tap an Edge score
          for the math.
        </p>
        <table className="matchup-table">
          <caption className="sr-only">{name} against your team</caption>
          <thead>
            <tr>
              <th scope="col">Your Pokémon</th>
              <th scope="col">Deals</th>
              <th scope="col">Takes</th>
              <th scope="col">Edge</th>
            </tr>
          </thead>
          <tbody>
            {matchups.map((matchup) => (
              <tr key={matchup.pokemon_id}>
                <th scope="row">{displayName(matchup.name)}</th>
                <td>{matchup.attack_multiplier}×</td>
                <td>{matchup.incoming_multiplier}×</td>
                <td>
                  {matchup.calculation ? (
                    <PairCalculation pokemon={pokemon} matchup={matchup} />
                  ) : (
                    signedScore(matchup.score)
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </>
  );
}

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
            Matchup edge:{" "}
            {result.score_calculation ? (
              <ScoreHint score={result.score} label="Whole-team edge">
                <span>
                  The team edge averages {result.score_calculation.pair_count}{" "}
                  {result.score_calculation.pair_count === 1 ? "pair" : "pairs"}{" "}
                  ({result.pokemon.length} × {team.pokemon.length}).
                </span>
                <span className="score-total">
                  {signedScore(result.score_calculation.total_pair_score, 6)} ÷{" "}
                  {result.score_calculation.pair_count} ≈{" "}
                  {signedScore(result.score)}
                </span>
                <span className="score-note">
                  The model averages unrounded scores. Positive favors the
                  opponent; negative favors your team. This is not a win
                  probability.
                </span>
              </ScoreHint>
            ) : (
              signedScore(result.score)
            )}{" "}
            · positive favors the opponent.
          </p>
          <p className="muted matchup-guide">
            Every opponent is compared with all {team.pokemon.length} members of
            your team. Good / weak / even use the same type, stats and speed
            model.
          </p>
          <BattleSimulation team={team} opponent={result} disabled={disabled} />
          <ol>
            {result.pokemon.map((pokemon, index) => {
              const reason = result.explanations[index];
              return (
                <li key={pokemon.id}>
                  <div className="opponent-heading">
                    {pokemon.sprite && (
                      <img src={pokemon.sprite} width="64" height="64" alt="" />
                    )}
                    <div>
                      <strong>{displayName(pokemon.name)}</strong>
                      <p className="muted">
                        {pokemon.types?.map(displayName).join(" / ")}
                      </p>
                    </div>
                  </div>
                  <MatchupBreakdown
                    pokemon={pokemon}
                    matchups={reason.matchups}
                  />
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
              Each pair uses the best attack among each Pokémon’s own types.
              Positive edge favors the generated opponent; negative favors your
              Pokémon. Even means the score rounds to zero at four decimals.
              Both Pokémon can deal super-effective damage to each other, so the
              full table shows both directions.
            </p>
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
