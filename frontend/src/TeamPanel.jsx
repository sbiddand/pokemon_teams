import { useState } from "react";
import { displayName } from "./PokemonCard.jsx";

// The parent remounts this panel (via `key`) when a different team is
// selected, so local form state never needs syncing from props.
export default function TeamPanel({
  teams,
  selected,
  onSelect,
  onCreate,
  onSave,
  onDelete,
  busy,
}) {
  const [name, setName] = useState(selected?.name || "");
  const [confirmDelete, setConfirmDelete] = useState(false);
  function move(index, direction) {
    const pokemon = [...selected.pokemon];
    [pokemon[index], pokemon[index + direction]] = [
      pokemon[index + direction],
      pokemon[index],
    ];
    onSave(pokemon);
  }
  return (
    <section className="team-panel" aria-label="Saved teams">
      <div className="team-title">
        <h2>Your team</h2>
        <span className="team-count">{selected?.pokemon.length || 0} / 6</span>
      </div>
      <div className="team-picker">
        {!!teams.length && (
          <>
            <label className="sr-only" htmlFor="team-picker">
              Select saved team
            </label>
            <select
              id="team-picker"
              value={selected?.id || ""}
              onChange={(e) => onSelect(e.target.value)}
              disabled={busy}
            >
              {teams.map((team) => (
                <option value={team.id} key={team.id}>
                  {team.name}
                </option>
              ))}
            </select>
          </>
        )}
        <button className="button subtle" disabled={busy} onClick={onCreate}>
          New team
        </button>
      </div>
      {selected && (
        <form
          className="team-name"
          onSubmit={(event) => {
            event.preventDefault();
            onSave(selected.pokemon, name);
          }}
        >
          <label className="sr-only" htmlFor="team-name">
            Team name
          </label>
          <input
            id="team-name"
            placeholder="Name your team"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            maxLength={48}
            disabled={busy}
          />
          <button className="button" disabled={busy || !name.trim()}>
            Rename
          </button>
        </form>
      )}
      <ol className="team-slots">
        {Array.from({ length: 6 }, (_, index) => {
          const pokemon = selected?.pokemon[index];
          return (
            <li
              className={pokemon ? "team-slot occupied" : "team-slot"}
              key={index}
            >
              <span className="slot-number">
                {String(index + 1).padStart(2, "0")}
              </span>
              {pokemon ? (
                <>
                  {pokemon.sprite && (
                    <img src={pokemon.sprite} alt="" width="56" height="56" />
                  )}
                  <div className="slot-detail">
                    <strong>{displayName(pokemon.name)}</strong>
                    <div className="slot-controls">
                      <button
                        disabled={busy || index === 0}
                        onClick={() => move(index, -1)}
                        aria-label={`Move ${displayName(pokemon.name)} earlier`}
                      >
                        <span aria-hidden="true">↑</span>
                      </button>
                      <button
                        disabled={busy || index === selected.pokemon.length - 1}
                        onClick={() => move(index, 1)}
                        aria-label={`Move ${displayName(pokemon.name)} later`}
                      >
                        <span aria-hidden="true">↓</span>
                      </button>
                      <button
                        disabled={busy}
                        onClick={() =>
                          onSave(selected.pokemon.filter((_, i) => i !== index))
                        }
                        aria-label={`Remove ${displayName(pokemon.name)}`}
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                </>
              ) : (
                <span className="empty-slot">Choose a Pokémon</span>
              )}
            </li>
          );
        })}
      </ol>
      <p className="muted">One per species. Order is saved automatically.</p>
      {selected &&
        (confirmDelete ? (
          <div className="delete-confirm">
            <p>Delete “{selected.name}”?</p>
            <button
              className="button danger"
              disabled={busy}
              onClick={onDelete}
            >
              Confirm delete
            </button>{" "}
            <button
              className="button subtle"
              onClick={() => setConfirmDelete(false)}
              disabled={busy}
            >
              Cancel
            </button>
          </div>
        ) : (
          <button
            className="delete-link"
            disabled={busy}
            onClick={() => setConfirmDelete(true)}
          >
            Delete team
          </button>
        ))}
    </section>
  );
}
