import { act, fireEvent, render, screen } from "@testing-library/react";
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
