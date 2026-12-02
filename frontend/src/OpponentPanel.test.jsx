import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import OpponentPanel from "./OpponentPanel.jsx";
import { api } from "./api.js";

vi.mock("./api.js", () => ({ api: vi.fn() }));
const team = {
  id: "one",
  revision: 1,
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

it("clears an obsolete result when the saved team changes", async () => {
  api.mockResolvedValue(result);
  const { rerender } = render(<OpponentPanel team={team} />);
  fireEvent.click(screen.getByRole("button", { name: "Find my opponent" }));
  await screen.findByText("Opponent favored by this model");
  rerender(<OpponentPanel team={{ ...team, revision: 2 }} />);
  expect(
    screen.queryByText("Opponent favored by this model"),
  ).not.toBeInTheDocument();
});
