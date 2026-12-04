// A deterministic roster-order battle using the generated matchup snapshot.
// This is separate from the Edge score and never changes saved Pokémon stats.
function fighters(roster) {
  if (!roster?.length || roster.length > 6) {
    throw new Error("Battle simulation needs 1–6 Pokémon on each team.");
  }
  return roster.map((pokemon) => {
    for (const stat of ["hp", "attack", "defense", "speed"]) {
      if (
        !Number.isSafeInteger(pokemon.stats?.[stat]) ||
        pokemon.stats[stat] < 0
      ) {
        throw new Error(
          "Battle data is incomplete. Generate an opponent again.",
        );
      }
    }
    return { pokemon, hp: Math.max(1, pokemon.stats.hp) };
  });
}

function damage(attacker, defender, multiplier) {
  if (!Number.isFinite(multiplier) || multiplier < 0) {
    throw new Error("Type data is incomplete. Generate an opponent again.");
  }
  // An immune target gets a weaker, typeless basic strike instead.
  const power = multiplier === 0 ? 10 : 20 * multiplier;
  return Math.max(
    1,
    Math.floor(
      (power * Math.max(1, attacker.attack)) / Math.max(1, defender.defense),
    ),
  );
}

export function simulateBattle(playerRoster, opponentRoster, explanations) {
  const player = fighters(playerRoster);
  const opponent = fighters(opponentRoster);
  const knockouts = [];
  let playerIndex = 0;
  let opponentIndex = 0;
  let attacks = 0;

  while (playerIndex < player.length && opponentIndex < opponent.length) {
    const yours = player[playerIndex];
    const theirs = opponent[opponentIndex];
    const matchup = explanations?.[opponentIndex]?.matchups?.find(
      (pair) => pair.pokemon_id === yours.pokemon.id,
    );
    const yourDamage = damage(
      yours.pokemon.stats,
      theirs.pokemon.stats,
      matchup?.incoming_multiplier,
    );
    const theirDamage = damage(
      theirs.pokemon.stats,
      yours.pokemon.stats,
      matchup?.attack_multiplier,
    );
    const youGoFirst = yours.pokemon.stats.speed >= theirs.pokemon.stats.speed;
    const yourHits = Math.ceil(theirs.hp / yourDamage);
    const theirHits = Math.ceil(yours.hp / theirDamage);
    const youWin =
      yourHits < theirHits || (yourHits === theirHits && youGoFirst);
    const winner = youWin ? yours : theirs;
    const loser = youWin ? theirs : yours;
    const winnerHits = youWin ? yourHits : theirHits;
    // Damage is constant: count alternating attacks directly, ending at the KO.
    const loserHits = winnerHits - (youWin === youGoFirst ? 1 : 0);
    winner.hp -= loserHits * (youWin ? theirDamage : yourDamage);
    loser.hp = 0;
    attacks += winnerHits + loserHits;
    knockouts.push({
      winner: winner.pokemon,
      loser: loser.pokemon,
      winnerSide: youWin ? "player" : "opponent",
      remainingHp: winner.hp,
      attacks: winnerHits + loserHits,
      basicStrikeSides: [
        ...(matchup.incoming_multiplier === 0 &&
        (youWin ? winnerHits : loserHits) > 0
          ? ["player"]
          : []),
        ...(matchup.attack_multiplier === 0 &&
        (youWin ? loserHits : winnerHits) > 0
          ? ["opponent"]
          : []),
      ],
    });
    if (youWin) opponentIndex += 1;
    else playerIndex += 1;
  }

  const winner = playerIndex < player.length ? "player" : "opponent";
  return {
    winner,
    knockouts,
    attacks,
    remaining:
      winner === "player"
        ? player.length - playerIndex
        : opponent.length - opponentIndex,
  };
}
