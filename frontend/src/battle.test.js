import { expect, it } from "vitest";
import { simulateBattle } from "./battle.js";

const pokemon = (id, hp = 50, speed = 50, attack = 50, defense = 50) => ({
  id,
  name: `pokemon-${id}`,
  stats: { hp, speed, attack, defense },
});
const pairs = (player, opponent, attack = 1, incoming = 1) =>
  opponent.map(() => ({
    matchups: player.map((p) => ({
      pokemon_id: p.id,
      attack_multiplier: attack,
      incoming_multiplier: incoming,
    })),
  }));

it("runs the whole roster in order, carries HP forward and never changes the inputs", () => {
  const player = [pokemon(1, 50, 60), pokemon(2, 60, 40)];
  const opponent = [pokemon(3, 30, 50), pokemon(4, 60, 50)];
  const inputs = structuredClone({ player, opponent });
  const result = simulateBattle(player, opponent, pairs(player, opponent));
  expect(result.winner).toBe("player");
  expect(result.remaining).toBe(1);
  expect(result.attacks).toBe(9);
  expect(
    result.knockouts.map((ko) => [
      ko.winner.id,
      ko.loser.id,
      ko.remainingHp,
      ko.attacks,
    ]),
  ).toEqual([
    [1, 3, 30, 3],
    [4, 1, 20, 4],
    [2, 4, 40, 2],
  ]);
  expect({ player, opponent }).toEqual(inputs);
  expect(simulateBattle(player, opponent, pairs(player, opponent))).toEqual(
    result,
  );
});

it("lets a faster opponent knock out every teammate without a fainted counterattack", () => {
  const player = [pokemon(1, 20), pokemon(2, 20)];
  const opponent = [pokemon(3, 50, 60)];
  const result = simulateBattle(player, opponent, pairs(player, opponent));
  expect(result).toMatchObject({
    winner: "opponent",
    remaining: 1,
    attacks: 2,
  });
  expect(result.knockouts.map((ko) => ko.loser.id)).toEqual([1, 2]);
  expect(result.knockouts.map((ko) => ko.remainingHp)).toEqual([50, 50]);
});

it("uses the correct type direction, including resistance and 4× damage", () => {
  const player = [pokemon(1, 80, 60)];
  const opponent = [pokemon(2, 80, 50)];
  // Generated opponent deals 4×, takes 0.5×: player deals 10, opponent 80.
  const result = simulateBattle(
    player,
    opponent,
    pairs(player, opponent, 4, 0.5),
  );
  expect(result).toMatchObject({ winner: "opponent", attacks: 2 });
  expect(result.knockouts[0].remainingHp).toBe(70);
});

it("resolves same-species mirrors and speed ties with the stated player-first rule", () => {
  const player = [pokemon(25, 40)];
  const opponent = [pokemon(25, 40)];
  const result = simulateBattle(player, opponent, pairs(player, opponent));
  expect(result).toMatchObject({ winner: "player", attacks: 3 });
  expect(result.knockouts[0].remainingHp).toBe(20);
});

it("uses weaker neutral strikes for mutual immunity so the battle can finish", () => {
  const player = [pokemon(1, 30)];
  const opponent = [pokemon(2, 30)];
  const result = simulateBattle(
    player,
    opponent,
    pairs(player, opponent, 0, 0),
  );
  expect(result).toMatchObject({ winner: "player", attacks: 5 });
  expect(result.knockouts[0]).toMatchObject({
    remainingHp: 10,
    basicStrikeSides: ["player", "opponent"],
  });
});

it("only reports a neutral strike if that Pokémon actually got to attack", () => {
  const player = [pokemon(1, 20, 60)];
  const opponent = [pokemon(2, 20, 50)];
  const result = simulateBattle(
    player,
    opponent,
    pairs(player, opponent, 0, 1),
  );
  expect(result.knockouts[0].basicStrikeSides).toEqual([]);
});

it("floors zero stats and tiny resisted damage to keep battles finite", () => {
  const player = [pokemon(1, 0, 0, 0, 0)];
  const opponent = [pokemon(2, 2, 0, 0, 1000)];
  const result = simulateBattle(
    player,
    opponent,
    pairs(player, opponent, 0.25, 0.25),
  );
  expect(result).toMatchObject({ winner: "opponent", attacks: 2 });
  expect(result.knockouts[0].remainingHp).toBe(1);
});

it("handles full six-member teams and very large HP without a per-hit loop", () => {
  const player = Array.from({ length: 6 }, (_, i) => pokemon(i + 1, 1_000_000));
  const opponent = Array.from({ length: 6 }, (_, i) =>
    pokemon(i + 7, 1_000_000),
  );
  const result = simulateBattle(player, opponent, pairs(player, opponent));
  expect(result.knockouts).toHaveLength(11);
  expect(
    result.knockouts.filter((ko) => ko.winnerSide === "player"),
  ).toHaveLength(6);
  expect(result.winner).toBe("player");
  expect(result.knockouts.every((ko) => ko.remainingHp > 0)).toBe(true);
});

it("rejects empty rosters, missing stats or incomplete pair data", () => {
  const player = [pokemon(1)];
  const opponent = [pokemon(2)];
  expect(() => simulateBattle([], opponent, [])).toThrow("1–6");
  expect(() => simulateBattle([{ id: 1 }], opponent, [])).toThrow("incomplete");
  expect(() => simulateBattle(player, opponent, [])).toThrow(
    "Type data is incomplete",
  );
  expect(() =>
    simulateBattle(player, opponent, pairs(player, opponent, NaN)),
  ).toThrow("Type data is incomplete");
});
