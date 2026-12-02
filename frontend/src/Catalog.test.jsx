import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Catalog from "./Catalog.jsx";
import { api } from "./api.js";

vi.mock("./api.js", () => ({ api: vi.fn() }));
const pokemon = {
  id: 1,
  name: "bulbasaur",
  types: ["grass", "poison"],
  sprite: null,
  stats: {
    hp: 45,
    attack: 49,
    defense: 49,
    "special-attack": 65,
    "special-defense": 65,
    speed: 45,
  },
};

it("shows all stats and searches across the catalogue", async () => {
  api.mockResolvedValueOnce({ items: [pokemon], total: 1000 });
  api.mockResolvedValueOnce({ items: [], total: 0 });
  render(<Catalog />);
  expect(
    await screen.findByRole("heading", { name: "bulbasaur" }),
  ).toBeInTheDocument();
  expect(screen.getByText("SP. DEF")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Search Pokémon by name or number"), {
    target: { value: "missing" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Search", exact: true }));
  expect(await screen.findByText(/No Pokémon found/)).toBeInTheDocument();
  expect(api.mock.lastCall[0]).toContain("q=missing&offset=0");
});

it("offers recovery after upstream failure", async () => {
  api.mockRejectedValueOnce(new Error("Upstream offline"));
  api.mockResolvedValueOnce({ items: [pokemon], total: 1 });
  render(<Catalog />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Retry catalogue" }),
  );
  expect(
    await screen.findByRole("heading", { name: "bulbasaur" }),
  ).toBeInTheDocument();
});
