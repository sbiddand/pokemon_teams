import { useState } from "react";

const LABELS = {
  hp: "HP",
  attack: "ATK",
  defense: "DEF",
  "special-attack": "SP. ATK",
  "special-defense": "SP. DEF",
  speed: "SPD",
};
export const displayName = (name) => name.replaceAll("-", " ");

export default function PokemonCard({
  pokemon,
  onAdd,
  disabled = false,
  alreadySelected = false,
}) {
  const [broken, setBroken] = useState(false);
  return (
    <article className={`pokemon-card type-${pokemon.types[0]}`}>
      <div className="card-top">
        <span className="pokemon-number">
          #{String(pokemon.id).padStart(3, "0")}
        </span>
        <div className="types">
          {pokemon.types.map((type) => (
            <span className={`type-badge type-${type}`} key={type}>
              {type}
            </span>
          ))}
        </div>
      </div>
      <div className="sprite-stage">
        {pokemon.sprite && !broken ? (
          <img
            src={pokemon.sprite}
            alt={displayName(pokemon.name)}
            width="144"
            height="144"
            loading="lazy"
            onError={() => setBroken(true)}
          />
        ) : (
          <span
            className="sprite-fallback"
            role="img"
            aria-label={`${displayName(pokemon.name)} image unavailable`}
          >
            ?
          </span>
        )}
      </div>
      <h3>{displayName(pokemon.name)}</h3>
      <dl className="stats">
        {Object.entries(LABELS).map(([name, label]) => (
          <div key={name}>
            <dt>{label}</dt>
            <dd>{pokemon.stats[name]}</dd>
          </div>
        ))}
      </dl>
      {onAdd && (
        <button
          className="button add-button"
          disabled={disabled || alreadySelected}
          onClick={() => onAdd(pokemon)}
          aria-label={
            alreadySelected
              ? `${displayName(pokemon.name)} already on team`
              : `Add ${displayName(pokemon.name)} to team`
          }
        >
          {alreadySelected ? "Already on team" : "Add to team"}
        </button>
      )}
    </article>
  );
}
