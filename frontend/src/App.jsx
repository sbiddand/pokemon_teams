import { useState } from "react";
import { api } from "./api.js";
import { useApi } from "./useApi.js";
import Workspace from "./Workspace.jsx";

export default function App() {
  const me = useApi("/me");
  const profile = me.error ? null : me.data;
  const [username, setUsername] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const unavailable = me.error && me.error.status !== 401;

  async function run(request) {
    setBusy(true);
    setError("");
    try {
      await request();
      me.reload();
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }
  function enter(event) {
    event.preventDefault();
    run(() =>
      api("/session", { method: "POST", body: JSON.stringify({ username }) }),
    );
  }
  function leave() {
    run(() => api("/session", { method: "DELETE" }));
  }

  return (
    <div className="app-shell">
      <header className="masthead">
        <a className="brand" href="/">
          POKÉMON <span>TEAM ARENA</span>
        </a>
        {profile && (
          <button className="button subtle" onClick={leave} disabled={busy}>
            Switch trainer · {profile.username}
          </button>
        )}
      </header>
      {(error || unavailable) && (
        <p className="error global-error" role="alert">
          {error || "The arena is unavailable. Please try again."}
        </p>
      )}
      {me.loading && !me.data ? (
        <main className="loading" role="status">
          Opening the arena…
        </main>
      ) : profile ? (
        <Workspace key={profile.id} onSessionExpired={me.reload} />
      ) : (
        <main className="entry">
          <div className="entry-art" aria-hidden="true">
            <div className="arena-ball">
              <i />
            </div>
            <span className="orbit orbit-one" />
            <span className="orbit orbit-two" />
          </div>
          <p className="eyebrow">YOUR TEAM. YOUR CHALLENGE.</p>
          <h1>
            Enter the
            <br />
            <em>arena.</em>
          </h1>
          <p className="intro">Every great matchup starts with a trainer.</p>
          <form onSubmit={enter} className="entry-form">
            <label htmlFor="username">Trainer name</label>
            <div className="input-row">
              <input
                id="username"
                name="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                minLength={3}
                maxLength={24}
                pattern="[A-Za-z0-9_]{3,24}"
                autoComplete="username"
                placeholder="e.g. ash_ketchum"
                aria-describedby="username-help"
              />
              <button className="button primary" disabled={busy}>
                {busy ? "Entering…" : "Enter arena"}
              </button>
            </div>
            <p id="username-help" className="muted">
              3–24 letters, numbers or underscores. Names are case-insensitive.
            </p>
            <p className="demo-note">
              Demo profiles are shared by name. Anyone using the same name can
              access that profile.
            </p>
          </form>
        </main>
      )}
      <footer>
        BUILT FOR THE MATCHUP <span>Pokémon Team Builder · Demo</span>
      </footer>
    </div>
  );
}
