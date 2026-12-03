import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import PokemonCard from "./PokemonCard.jsx";

const squirtle = {
  id: 7,
  species_id: 7,
  name: "squirtle",
  sprite: null,
  types: ["water"],
  stats: {},
};

it("prevents adding a species already in the roster", () => {
  const add = vi.fn();
  render(<PokemonCard pokemon={squirtle} onAdd={add} alreadySelected />);
  const button = screen.getByRole("button", {
    name: "squirtle already on team",
  });
  expect(button).toBeDisabled();
  fireEvent.click(button);
  expect(add).not.toHaveBeenCalled();
});
