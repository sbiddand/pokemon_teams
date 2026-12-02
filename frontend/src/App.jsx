import { useEffect, useState } from "react";
import { api } from "./api.js";

export default function App() {
  const [profile, setProfile] = useState(null);
  const [username, setUsername] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    api("/me", { signal: controller.signal })
      .then(setProfile)
      .catch((error) => {
        if (error.name !== "AbortError" && error.status !== 401)
          setError("The arena is unavailable. Please try again.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, []);

  async function enter(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      setProfile(
        await api("/session", {
          method: "POST",
          body: JSON.stringify({ username }),
        }),
      );
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function leave() {
    setBusy(true);
    setError("");
    try {
      await api("/session", { method: "DELETE" });
      setProfile(null);
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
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
      {error && (
        <p className="error global-error" role="alert">
          {error}
        </p>
      )}
      {loading ? (
        <main className="loading" role="status">
          Opening the arena…
        </main>
      ) : profile ? (
        <main className="entry">
          <p className="eyebrow">TRAINER READY</p>
          <h1>
            Welcome,
            <br />
            <em>{profile.username}.</em>
          </h1>
          <p>
            Your trainer profile is saved. The team builder is the next slice.
          </p>
        </main>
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
