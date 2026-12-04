import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import OpponentPanel from "./OpponentPanel.jsx";
import { api } from "./api.js";

vi.mock("./api.js", () => ({ api: vi.fn() }));
const team = {
  id: "one",
  name: "Starters",
  pokemon: [{ id: 7, name: "squirtle" }],
};
const result = {
  difficulty: "hard",
  score: 0.21,
  assessment: "Opponent favored by this model",
  pokemon: [{ id: 25, name: "pikachu", sprite: null }],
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
          score: 0.21,
          attack_multiplier: 2,
          incoming_multiplier: 1,
        },
      ],
    },
  ],
  candidate_count: 12,
  model_version: "type-stats-v1",
  method: "60% type pressure, 30% base-stat total, 10% speed",
  limitation: "Scores are not win probabilities.",
};

it("generates the chosen difficulty and saves the actual returned roster", async () => {
  api.mockResolvedValue(result);
  const save = vi.fn();
  render(<OpponentPanel team={team} onSave={save} />);
  fireEvent.click(screen.getByRole("button", { name: "hard" }));
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  expect(
    await screen.findByText("Opponent favored by this model"),
  ).toBeInTheDocument();
  expect(api.mock.lastCall[0]).toBe("/teams/one/opponents");
  expect(JSON.parse(api.mock.lastCall[1].body)).toEqual({ difficulty: "hard" });
  fireEvent.click(
    screen.getByRole("button", { name: "Save opponent as a team" }),
  );
  expect(save).toHaveBeenCalledWith("Starters · hard rival", [25]);
});

it("accounts for all six targets once in the summary and shows both attack directions", async () => {
  const matchups = [
    {
      pokemon_id: 4,
      name: "charmander",
      score: 0.12,
      attack_multiplier: 1,
      incoming_multiplier: 1,
    },
    {
      pokemon_id: 3,
      name: "venusaur",
      score: -0.2,
      attack_multiplier: 0.5,
      incoming_multiplier: 1,
    },
    {
      pokemon_id: 7,
      name: "squirtle",
      score: 0.3,
      attack_multiplier: 2,
      incoming_multiplier: 1,
    },
    {
      pokemon_id: 74,
      name: "geodude",
      score: -0.6,
      attack_multiplier: 0,
      incoming_multiplier: 2,
    },
    {
      pokemon_id: 132,
      name: "ditto",
      score: 0,
      attack_multiplier: 1,
      incoming_multiplier: 1,
    },
    {
      pokemon_id: 150,
      name: "mewtwo",
      score: 0.05,
      attack_multiplier: 2,
      incoming_multiplier: 2,
    },
  ];
  api.mockResolvedValue({ ...result, explanations: [{ matchups }] });
  render(<OpponentPanel team={{ ...team, pokemon: matchups }} />);
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  const summary = await screen.findByLabelText("pikachu matchup summary");
  expect(summary).toHaveTextContent("Good againstcharmander, squirtle, mewtwo");
  expect(summary).toHaveTextContent("Weak againstvenusaur, geodude");
  expect(summary).toHaveTextContent("Evenditto");
  expect(within(summary).getAllByRole("definition")).toHaveLength(3);
  expect(screen.queryByText(/Best model matchup:/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByText("All 6 matchups"));
  const table = screen.getByRole("table", {
    name: "pikachu against your team",
  });
  expect(within(table).getAllByRole("row")).toHaveLength(7); // Header plus all six targets.
  expect(
    within(table).getByRole("row", { name: "geodude 0× 2× -0.6000" }),
  ).toBeInTheDocument();
  expect(
    within(table).getByRole("row", { name: "mewtwo 2× 2× +0.0500" }),
  ).toBeInTheDocument();
  expect(
    within(table)
      .getAllByRole("rowheader")
      .map((row) => row.textContent),
  ).toEqual(matchups.map((m) => m.name));
});

it("does not generate for empty teams", () => {
  render(<OpponentPanel team={{ ...team, pokemon: [] }} />);
  expect(
    screen.getByRole("button", { name: "Find my opponent" }),
  ).toBeDisabled();
});

// Workspace keys the panel by the team snapshot; these tests do the same.
const changedTeam = { ...team, pokemon: [{ id: 25, name: "pikachu" }] };
const keyed = (value, props = {}) => (
  <OpponentPanel key={JSON.stringify(value)} team={value} {...props} />
);

it("clears an obsolete result when the saved team changes", async () => {
  api.mockResolvedValue(result);
  const { rerender } = render(keyed(team));
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  await screen.findByText("Opponent favored by this model");
  rerender(keyed(changedTeam));
  expect(
    screen.queryByText("Opponent favored by this model"),
  ).not.toBeInTheDocument();
});

it("ignores a late response for the previous roster", async () => {
  let finish;
  api.mockImplementation(
    () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  );
  const { rerender } = render(keyed(team));
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  rerender(keyed(changedTeam));
  await act(async () => finish(result));
  expect(
    screen.queryByText("Opponent favored by this model"),
  ).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Find my opponent" }),
  ).toBeEnabled();
});

it("explains the method returned by the server", async () => {
  api.mockResolvedValue(result);
  render(keyed(team));
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  expect(
    await screen.findByText(
      /60% type pressure, 30% base-stat total, 10% speed\. 12 candidates considered\./,
    ),
  ).toBeInTheDocument();
});

it("shows a failure and lets the user retry", async () => {
  api
    .mockRejectedValueOnce(new Error("Matchup data unavailable"))
    .mockResolvedValueOnce(result);
  render(<OpponentPanel team={team} />);
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Matchup data unavailable",
  );
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  expect(
    await screen.findByText("Opponent favored by this model"),
  ).toBeInTheDocument();
});

it("ends the session on unauthorized generation", async () => {
  const expired = vi.fn();
  api.mockRejectedValue(Object.assign(new Error("expired"), { status: 401 }));
  render(<OpponentPanel team={team} onSessionExpired={expired} />);
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  await screen.findByRole("button", { name: "Find my opponent" });
  await act(async () => {});
  expect(expired).toHaveBeenCalledOnce();
});
