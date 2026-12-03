import { useState } from "react";
import { api } from "./api.js";

const FIELD_NAMES = {
  "stats.hp": "HP",
  "stats.attack": "Attack",
  "stats.defense": "Defense",
  "stats.special-attack": "Special Attack",
  "stats.special-defense": "Special Defense",
  "stats.speed": "Speed",
  types: "Types",
  name: "Name",
};
const title = (value) =>
  value.replaceAll("-", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
const valueText = (value) =>
  Array.isArray(value) ? value.map(title).join("/") : String(value);
const fieldName = (field) => {
  if (field.startsWith("type_chart.")) {
    const [, attack, defender] = field.split(".");
    return `${title(attack)} → ${title(defender)} effectiveness`;
  }
  return FIELD_NAMES[field] || field;
};
const changeValue = (field, value) =>
  field.startsWith("type_chart.") ? `${value}×` : valueText(value);

function teamNames(teams) {
  if (teams.length === 1) return teams[0].name;
  if (teams.length === 2) return `${teams[0].name} and ${teams[1].name}`;
  return `${teams[0].name}, ${teams[1].name} and ${teams.length - 2} more`;
}

export default function AlertBanner({ request, onSessionExpired }) {
  const { data, error, loading, reload } = request;
  const [dismissing, setDismissing] = useState(false);
  const [dismissError, setDismissError] = useState("");

  async function dismiss() {
    const through = data.latest_event_id; // Capture what was displayed, never a later server ID.
    setDismissing(true);
    setDismissError("");
    try {
      await api("/alerts/dismiss", {
        method: "PUT",
        body: JSON.stringify({ through }),
      });
      reload();
    } catch (error) {
      if (error.status === 401) onSessionExpired();
      else setDismissError(error.message);
    } finally {
      setDismissing(false);
    }
  }

  if (error) {
    if (error.status === 401) return null;
    return (
      <div className="alert-load-error error" role="alert">
        <p>Could not load team updates. {error.message}</p>
        <button className="button" onClick={reload} disabled={loading}>
          Retry updates
        </button>
      </div>
    );
  }
  if (!data?.teams?.length) return null;
  return (
    <section className="alert-banner" aria-labelledby="team-alerts-heading">
      <div className="alert-banner-header">
        <div>
          <p className="eyebrow">ROSTER UPDATE</p>
          <h2 id="team-alerts-heading">
            {data.pokemon_count} Pokémon on {teamNames(data.teams)}{" "}
            {data.pokemon_count === 1 ? "has" : "have"} updates
          </h2>
          <p className="alert-found-at">
            Found in our PokéAPI check on{" "}
            <time dateTime={data.detected_at}>
              {new Date(data.detected_at).toLocaleString(undefined, {
                month: "short",
                day: "numeric",
                hour: "numeric",
                minute: "2-digit",
              })}
            </time>
          </p>
        </div>
        <button
          className="button subtle"
          onClick={dismiss}
          disabled={dismissing || loading}
        >
          {dismissing
            ? "Dismissing…"
            : dismissError
              ? "Retry dismissal"
              : "Dismiss updates"}
        </button>
      </div>
      {dismissError && (
        <p role="alert" className="error">
          Could not dismiss updates. {dismissError}
        </p>
      )}
      <div className="alert-teams">
        {data.teams.map((team) => (
          <details key={team.id}>
            <summary>
              {team.name} <span>{team.pokemon.length} Pokémon</span>
            </summary>
            <ul className="alert-pokemon">
              {team.pokemon.map((pokemon) => (
                <li key={pokemon.id}>
                  <h3>{title(pokemon.name)}</h3>
                  <ul>
                    {pokemon.changes.map((change, index) => (
                      <li key={index}>
                        <span>
                          {fieldName(change.field)}{" "}
                          {changeValue(change.field, change.old)} → {changeValue(change.field, change.new)}
                        </span>
                        {change.detected_at && (
                          <span className="alert-change-time">
                            {" · Found "}
                            <time dateTime={change.detected_at}>
                              {new Date(change.detected_at).toLocaleString(undefined, {
                                month: "short",
                                day: "numeric",
                                hour: "numeric",
                                minute: "2-digit",
                                second: "2-digit",
                                timeZoneName: "short",
                              })}
                            </time>
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          </details>
        ))}
      </div>
    </section>
  );
}
