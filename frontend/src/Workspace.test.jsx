import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Workspace from "./Workspace.jsx";
import { api } from "./api.js";

vi.mock("./api.js", () => ({ api: vi.fn() }));
// The catalogue has its own tests; here it only needs an "add" button.
vi.mock("./Catalog.jsx", () => ({
  default: ({ onAdd, full }) => (
    <button
      disabled={full}
      onClick={() =>
        onAdd({ id: 7, species_id: 7, name: "squirtle", sprite: null })
      }
    >
      Add squirtle
    </button>
  ),
}));

// A minimal in-memory /teams endpoint.
function serve(teams) {
  api.mockImplementation(async (path, { method = "GET", body } = {}) => {
    const data = body && JSON.parse(body);
    if (path === "/alerts")
      return {
        teams: [],
        pokemon_count: 0,
        latest_event_id: 0,
        detected_at: null,
      };
    if (path.endsWith("/opponents"))
      return {
        difficulty: data.difficulty,
        score: 0.2,
        assessment: "Opponent favored by this model",
        pokemon: [
          { id: 25, species_id: 25, name: "pikachu", types: ["electric"] },
        ],
        explanations: [
          {
            best_against: "squirtle",
            watch_out_for: "squirtle",
            attack_multiplier: 2,
            incoming_multiplier: 1,
            matchups: [
              {
                pokemon_id: 7,
                name: "squirtle",
                score: 0.2,
                attack_multiplier: 2,
                incoming_multiplier: 1,
              },
            ],
          },
        ],
        candidate_count: 10,
        model_version: "type-stats-v2",
        limitation: "Scores are not win probabilities.",
      };
    if (method === "GET") return teams;
    if (method === "POST") {
      const team = {
        id: `t${teams.length + 1}`,
        name: data.name,
        pokemon: data.pokemon_ids.map((id) => ({
          id,
          species_id: id,
          name: "squirtle",
        })),
      };
      teams = [...teams, team];
      return team;
    }
    if (method === "DELETE") {
      teams = teams.filter((team) => path !== `/teams/${team.id}`);
      return null;
    }
  });
}

// Query on every attempt: the team panel remounts when the selected team changes.
async function click(name) {
  await waitFor(() =>
    expect(screen.getByRole("button", { name })).toBeEnabled(),
  );
  fireEvent.click(screen.getByRole("button", { name }));
}

it("adding to an empty profile creates a first team", async () => {
  serve([]);
  render(<Workspace onSessionExpired={vi.fn()} />);
  await click("Add squirtle");
  expect(await screen.findByText("squirtle")).toBeInTheDocument();
  expect(screen.getByRole("combobox")).toHaveDisplayValue("My first team");
  expect(api).toHaveBeenCalledWith("/teams", {
    method: "POST",
    body: '{"name":"My first team","pokemon_ids":[7]}',
  });
});

it("names a new team with the first unused number", async () => {
  serve([{ id: "a", name: "Team 2", pokemon: [] }]);
  render(<Workspace onSessionExpired={vi.fn()} />);
  await click("New team");
  await waitFor(() =>
    expect(api).toHaveBeenCalledWith("/teams", {
      method: "POST",
      body: '{"name":"Team 1","pokemon_ids":[]}',
    }),
  );
});

it("reports a deletion and selects the remaining team", async () => {
  serve([
    { id: "a", name: "Alpha", pokemon: [] },
    { id: "b", name: "Beta", pokemon: [] },
  ]);
  render(<Workspace onSessionExpired={vi.fn()} />);
  await click("Delete team");
  await click("Confirm delete");
  expect(await screen.findByText("Team deleted.")).toBeInTheDocument();
  expect(screen.getByRole("combobox")).toHaveDisplayValue("Beta");
});

it("switching teams resets the rename field", async () => {
  serve([
    { id: "a", name: "Alpha", pokemon: [] },
    { id: "b", name: "Beta", pokemon: [] },
  ]);
  render(<Workspace onSessionExpired={vi.fn()} />);
  fireEvent.change(await screen.findByLabelText("Team name"), {
    target: { value: "Draft" },
  });
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "b" } });
  expect(screen.getByLabelText("Team name")).toHaveValue("Beta");
});

it("ends the session when loading teams is unauthorized", async () => {
  api.mockRejectedValue(Object.assign(new Error("expired"), { status: 401 }));
  const expired = vi.fn();
  render(<Workspace onSessionExpired={expired} />);
  await waitFor(() => expect(expired).toHaveBeenCalled());
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("generates from the selected team and saves the returned opponent", async () => {
  serve([
    {
      id: "a",
      name: "Starters",
      pokemon: [{ id: 7, species_id: 7, name: "squirtle" }],
    },
  ]);
  render(<Workspace onSessionExpired={vi.fn()} />);
  await click("hard");
  await click("Find my opponent");
  expect(
    await screen.findByText("Opponent favored by this model"),
  ).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith(
    "/teams/a/opponents",
    expect.objectContaining({ method: "POST", body: '{"difficulty":"hard"}' }),
  );
  await click("Save opponent as a team");
  await waitFor(() =>
    expect(screen.getByRole("combobox")).toHaveDisplayValue(
      "Starters · hard rival",
    ),
  );
  expect(api).toHaveBeenCalledWith("/teams", {
    method: "POST",
    body: '{"name":"Starters · hard rival","pokemon_ids":[25]}',
  });
});
