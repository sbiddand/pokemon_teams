import { useEffect, useState } from "react";
import { api } from "./api.js";
import Catalog from "./Catalog.jsx";
import TeamPanel from "./TeamPanel.jsx";
import OpponentPanel from "./OpponentPanel.jsx";

export default function Workspace({ onSessionExpired }) {
  const [teams, setTeams] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const selected = teams.find((team) => team.id === activeId) || null;

  useEffect(() => {
    const controller = new AbortController();
    api("/teams", { signal: controller.signal })
      .then((teams) => {
        if (!controller.signal.aborted) {
          setTeams(teams);
          setActiveId(teams[0]?.id || null);
        }
      })
      .catch((error) => {
        if (error.name !== "AbortError") setError(error.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false);
      });
    return () => controller.abort();
  }, []);

  async function mutate(operation) {
    if (busy) return;
    setBusy(true);
    setError("");
    setStatus("");
    try {
      await operation();
      setStatus("Team saved.");
    } catch (error) {
      setError(error.message);
      if (error.status === 401) onSessionExpired();
      if (error.status === 409) {
        try {
          setTeams(await api("/teams"));
        } catch {
          setError("Could not reload teams. Refresh and try again.");
        }
      }
    } finally {
      setBusy(false);
    }
  }

  function replace(team) {
    setTeams((current) => [
      team,
      ...current.filter((item) => item.id !== team.id),
    ]);
    setActiveId(team.id);
  }
  function create(name = "New team", ids = []) {
    return mutate(async () =>
      replace(
        await api("/teams", {
          method: "POST",
          body: JSON.stringify({ name, pokemon_ids: ids }),
        }),
      ),
    );
  }
  function save(pokemon, name = selected.name) {
    return mutate(async () =>
      replace(
        await api(`/teams/${selected.id}`, {
          method: "PUT",
          body: JSON.stringify({
            name,
            pokemon_ids: pokemon.map((p) => p.id),
            revision: selected.revision,
          }),
        }),
      ),
    );
  }
  function add(pokemon) {
    return selected
      ? save([...selected.pokemon, pokemon])
      : create("My first team", [pokemon.id]);
  }
  function removeTeam() {
    return mutate(async () => {
      await api(`/teams/${selected.id}?revision=${selected.revision}`, {
        method: "DELETE",
      });
      const remaining = teams.filter((team) => team.id !== selected.id);
      setTeams(remaining);
      setActiveId(remaining[0]?.id || null);
    });
  }

  return (
    <main className="arena-main">
      <div className="workspace-banner">
        <p className="eyebrow">BUILD YOUR LINEUP</p>
        <p>Six slots. A world of possibilities.</p>
      </div>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <div className="workspace-grid">
        <Catalog
          onAdd={add}
          full={busy || selected?.pokemon.length >= 6}
          selectedSpecies={selected?.pokemon.map((p) => p.species_id) || []}
        />
        <aside className="team-sidebar">
          <TeamPanel
            teams={teams}
            selected={selected}
            onSelect={(id) => {
              setActiveId(id);
              setStatus("");
            }}
            onCreate={create}
            onSave={save}
            onDelete={removeTeam}
            busy={busy}
          />
          <p className="save-status" role="status">
            {busy ? "Saving or loading…" : status}
          </p>
          <OpponentPanel team={selected} onSave={create} disabled={busy} />
        </aside>
      </div>
    </main>
  );
}
