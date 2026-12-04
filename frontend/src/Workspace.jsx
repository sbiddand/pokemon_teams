import { useEffect, useState } from "react";
import { api } from "./api.js";
import { useApi } from "./useApi.js";
import Catalog from "./Catalog.jsx";
import TeamPanel from "./TeamPanel.jsx";
import AlertBanner from "./AlertBanner.jsx";
import OpponentPanel from "./OpponentPanel.jsx";

// First "Team N" name not already in use.
function nextTeamName(teams) {
  const names = new Set(teams.map((team) => team.name));
  let number = 1;
  while (names.has(`Team ${number}`)) number += 1;
  return `Team ${number}`;
}

export default function Workspace({ onSessionExpired }) {
  const teamsRequest = useApi("/teams");
  const alertsRequest = useApi("/alerts");
  const teams = teamsRequest.data || [];
  const [activeId, setActiveId] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const selected =
    teams.find((team) => team.id === activeId) || teams[0] || null;
  const busy = saving || teamsRequest.loading;
  const loadError = teamsRequest.error;

  useEffect(() => {
    if (loadError?.status === 401 || alertsRequest.error?.status === 401)
      onSessionExpired();
  }, [loadError, alertsRequest.error, onSessionExpired]);

  // Runs one change, then reloads teams so the server stays the source of truth.
  async function mutate(request, message) {
    if (busy) return;
    setSaving(true);
    setError("");
    setStatus("");
    try {
      const team = await request();
      setActiveId(team?.id ?? null);
      setStatus(message);
      teamsRequest.reload();
      alertsRequest.reload();
    } catch (error) {
      setError(error.message);
      if (error.status === 401) onSessionExpired();
    } finally {
      setSaving(false);
    }
  }
  function create(name = nextTeamName(teams), ids = []) {
    const body = JSON.stringify({ name, pokemon_ids: ids });
    return mutate(
      () => api("/teams", { method: "POST", body }),
      "Team created.",
    );
  }
  function save(pokemon, name = selected.name) {
    const body = JSON.stringify({
      name,
      pokemon_ids: pokemon.map((p) => p.id),
    });
    return mutate(
      () => api(`/teams/${selected.id}`, { method: "PUT", body }),
      "Team saved.",
    );
  }
  function add(pokemon) {
    return selected
      ? save([...selected.pokemon, pokemon])
      : create("My first team", [pokemon.id]);
  }
  function removeTeam() {
    return mutate(
      () => api(`/teams/${selected.id}`, { method: "DELETE" }),
      "Team deleted.",
    );
  }

  const shownError =
    error || (loadError && loadError.status !== 401 ? loadError.message : "");
  return (
    <main className="arena-main">
      <AlertBanner
        request={alertsRequest}
        onSessionExpired={onSessionExpired}
      />
      <div className="workspace-banner">
        <p className="eyebrow">BUILD YOUR LINEUP</p>
        <p>Six slots. A world of possibilities.</p>
      </div>
      {shownError && (
        <p role="alert" className="error">
          {shownError}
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
            // A new key resets the panel's form state when another team is selected.
            key={selected?.id ?? "none"}
            teams={teams}
            selected={selected}
            onSelect={(id) => {
              setActiveId(id);
              setStatus("");
            }}
            onCreate={() => create()}
            onSave={save}
            onDelete={removeTeam}
            busy={busy}
          />
          <p className="save-status" role="status">
            {busy ? "Saving or loading…" : status}
          </p>
          <OpponentPanel
            // Remount when the team, its name or its roster changes.
            key={JSON.stringify(selected)}
            team={selected}
            onSave={create}
            disabled={busy}
            onSessionExpired={onSessionExpired}
          />
        </aside>
      </div>
    </main>
  );
}
