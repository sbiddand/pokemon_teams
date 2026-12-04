import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import BattleSimulation from "./BattleSimulation.jsx";

const team = {
  pokemon: [
    {
      id: 7,
      name: "squirtle",
      stats: { hp: 40, attack: 50, defense: 50, speed: 60 },
    },
  ],
};
const opponent = {
  pokemon: [
    {
      id: 4,
      name: "charmander",
      stats: { hp: 40, attack: 50, defense: 50, speed: 50 },
    },
  ],
  explanations: [
    {
      matchups: [
        { pokemon_id: 7, attack_multiplier: 1, incoming_multiplier: 1 },
      ],
    },
  ],
};

it("shows ordered knockouts followed by the result and reruns from full HP", () => {
  render(<BattleSimulation team={team} opponent={opponent} />);
  expect(screen.queryByRole("list")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Battle Simulation" }));
  const log = screen.getByRole("list", { name: "Knockouts in order" });
  expect(within(log).getByRole("listitem")).toHaveTextContent(
    "Your squirtle beat opponent’s charmander.",
  );
  expect(log).toHaveTextContent("3 attacks · Winner has 20 HP left");
  expect(screen.getByRole("status")).toHaveTextContent("Your team won!");
  fireEvent.click(screen.getByRole("button", { name: "Battle Simulation" }));
  expect(within(log).getAllByRole("listitem")).toHaveLength(1);
  expect(log).toHaveTextContent("Winner has 20 HP left");
});

it("shows a loss with unambiguous ownership for matching species", () => {
  render(
    <BattleSimulation
      team={team}
      opponent={{
        ...opponent,
        pokemon: [
          {
            ...team.pokemon[0],
            stats: { hp: 40, attack: 100, defense: 100, speed: 100 },
          },
        ],
      }}
    />,
  );
  fireEvent.click(screen.getByRole("button", { name: "Battle Simulation" }));
  expect(screen.getByRole("listitem")).toHaveTextContent(
    "Opponent’s squirtle beat your squirtle.",
  );
  expect(screen.getByRole("status")).toHaveTextContent("Your team lost.");
});

it("blocks simulation during a team save and reports missing data honestly", () => {
  const { rerender } = render(
    <BattleSimulation team={team} opponent={opponent} disabled />,
  );
  expect(
    screen.getByRole("button", { name: "Battle Simulation" }),
  ).toBeDisabled();
  rerender(
    <BattleSimulation
      team={team}
      opponent={{ ...opponent, explanations: [] }}
    />,
  );
  fireEvent.click(screen.getByRole("button", { name: "Battle Simulation" }));
  expect(screen.getByRole("alert")).toHaveTextContent(
    "Type data is incomplete",
  );
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
});
