import { useEffect, useState } from "react";
import { api } from "./api.js";
import PokemonCard from "./PokemonCard.jsx";

export default function Catalog({ onAdd, full = false, selectedSpecies = [] }) {
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const limit = 24;

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    api(
      `/pokemon?q=${encodeURIComponent(query)}&offset=${offset}&limit=${limit}`,
      { signal: controller.signal },
    )
      .then((data) => {
        if (!controller.signal.aborted) setPage(data);
      })
      .catch((error) => {
        if (error.name !== "AbortError") setError(error.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [query, offset, retry]);

  function submit(event) {
    event.preventDefault();
    setOffset(0);
    setQuery(search);
  }
  return (
    <section className="catalog" aria-label="Pokémon catalogue">
      <div className="section-heading">
        <div>
          <p className="eyebrow">THE ROSTER</p>
          <h2>Choose your fighters.</h2>
        </div>
        <span className="muted">
          {page
            ? `${page.total.toLocaleString()} Pokémon`
            : "Discover the roster"}
        </span>
      </div>
      <form className="search-form" onSubmit={submit}>
        <label className="sr-only" htmlFor="pokemon-search">
          Search Pokémon by name or number
        </label>
        <input
          id="pokemon-search"
          placeholder="Find a Pokémon by name or number…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button className="button" type="submit">
          Search
        </button>
      </form>
      {error ? (
        <div className="error" role="alert">
          {error}{" "}
          <button className="button subtle" onClick={() => setRetry(retry + 1)}>
            Retry catalogue
          </button>
        </div>
      ) : loading ? (
        <div className="catalog-loading" role="status">
          Calling up the roster…
        </div>
      ) : (
        <>
          {page?.items.length ? (
            <div className="pokemon-grid">
              {page.items.map((pokemon) => (
                <PokemonCard
                  key={pokemon.id}
                  pokemon={pokemon}
                  onAdd={onAdd}
                  disabled={full}
                  alreadySelected={selectedSpecies.includes(pokemon.species_id)}
                />
              ))}
            </div>
          ) : (
            <p className="empty">
              No Pokémon found. Try another name or number.
            </p>
          )}
          <nav className="pagination" aria-label="Catalogue pages">
            <button
              className="button subtle"
              onClick={() => setOffset(Math.max(0, offset - limit))}
              disabled={offset === 0}
            >
              Previous
            </button>
            <span>
              {page?.total
                ? `${offset + 1}–${Math.min(offset + limit, page.total)} of ${page.total}`
                : "0 results"}
            </span>
            <button
              className="button subtle"
              onClick={() => setOffset(offset + limit)}
              disabled={!page || offset + limit >= page.total}
            >
              Next
            </button>
          </nav>
        </>
      )}
    </section>
  );
}
