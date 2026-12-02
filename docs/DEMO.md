# Task 1 demo and validation

Run the app using [DEVELOPMENT.md](DEVELOPMENT.md). The current slice is a local Task 1 demo; change scanning, alerts and public deployment are still to come.

## Five-minute walkthrough

1. Enter a demo username. Explain that it selects a shared demo profile and does not prove identity; the README describes production migration.
2. Search the roster by name or Pokédex resource number. Show a card's types, sprite and six stats; clear search and paginate to show the full catalogue.
3. Build a named team with Squirtle, Charizard and Bulbasaur. Move a member earlier, reload, and show the saved order. Create another team and switch between them.
4. Search for a selected species. Its alternate forms cannot be added to the same team. Explain: **AI initially allowed duplicates; Shiv overrode that gameplay default to enforce one per species.** Different evolutions and species shared across opponents remain allowed.
5. Generate Easy, Medium and Hard opponents for the same team. Each has the same number of members. Show the edge and per-member explanations; expand the model details. Save one generated opponent as a new team.
6. Explain one model limitation using [MATCHUPS.md](MATCHUPS.md): weights are provisional, Medium can return a mirror, and the bounded sample may include special forms. None of the scores represents a measured chance of winning.

Team edits save automatically; renaming requires Rename. Use a disposable demo team if showing deletion; the UI asks for confirmation. An empty draft can be saved, but it cannot generate an opponent. Six members is the maximum.

## Checks executed on December 2, 2026

- **Backend:** 35 passing tests covering username/session rules, file-backed persistence, profile isolation, caching and upstream failures, team limits/order, species uniqueness, stale revisions, matchup math, all sizes 1–6, reproducibility and saving generated opponents.
- **Frontend:** 10 passing interaction tests covering entry, catalogue/error states, team controls and opponent generation/save behavior. Production build passed.
- **Live browser:** real username entry, catalogue and sprites, team creation/add/reorder, persistence after reload, and all three difficulty modes against the running backend and PokéAPI cache. The live catalogue returned 1,351 entries at this snapshot.
- **Responsive inspection:** checked the 390 × 844 viewport; no horizontal document overflow. Reorder/remove controls remained visible. No browser console errors were captured in the checked session.
- **Live-data score checks:** single-type, mixed and shared-weakness teams yielded ordered Easy ≤ Medium ≤ Hard edges; the observed examples are in MATCHUPS.md.

Backend tests use synthetic deterministic upstream fixtures, not live network data. The live checks above are separate evidence. Automated tests are not evidence that the proposed model is fun or competitively realistic; Shiv's review and demo rehearsal remain necessary.

## Remaining submission work

Implement the Task 2 scanner and seven-day relevant alerts, including the labeled fixture-change demonstration; select hosting with persistent storage; verify the public URL and restart durability; rehearse the full demo. Music and additional animation are optional polish after these gates.
