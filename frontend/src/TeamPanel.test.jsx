import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import TeamPanel from "./TeamPanel.jsx";

const squirtle = {
  id: 7,
  species_id: 7,
  name: "squirtle",
  sprite: null,
  types: ["water"],
  stats: {
    hp: 44,
    attack: 48,
    defense: 65,
    "special-attack": 50,
    "special-defense": 64,
    speed: 43,
  },
};
const charizard = { ...squirtle, id: 6, species_id: 6, name: "charizard" };
const selected = {
  id: "one",
  name: "Starters",
  pokemon: [squirtle, charizard],
};

it("reorders and removes members using their explicit slots", () => {
  const save = vi.fn();
  render(<TeamPanel teams={[selected]} selected={selected} onSave={save} />);
  fireEvent.click(
    screen.getByRole("button", { name: "Move charizard earlier" }),
  );
  expect(save).toHaveBeenCalledWith([charizard, squirtle]);
  fireEvent.click(screen.getByRole("button", { name: "Remove squirtle" }));
  expect(save).toHaveBeenCalledWith([charizard]);
});

it("requires a deliberate delete confirmation", () => {
  const remove = vi.fn();
  render(
    <TeamPanel teams={[selected]} selected={selected} onDelete={remove} />,
  );
  fireEvent.click(screen.getByRole("button", { name: "Delete team" }));
  expect(remove).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Confirm delete" }));
  expect(remove).toHaveBeenCalledOnce();
});

it("keeps a typed name when the roster changes", () => {
  const { rerender } = render(
    <TeamPanel teams={[selected]} selected={selected} onSave={vi.fn()} />,
  );
  fireEvent.change(screen.getByLabelText("Team name"), {
    target: { value: "Water squad" },
  });
  const saved = { ...selected, pokemon: [squirtle] };
  rerender(<TeamPanel teams={[saved]} selected={saved} onSave={vi.fn()} />);
  expect(screen.getByLabelText("Team name")).toHaveValue("Water squad");
});
