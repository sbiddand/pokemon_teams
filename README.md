# Pokémon Team Arena

Build Pokémon teams, face a challenger, and find out when your Pokémon change.

**Live site:** https://45.63.11.163 (type any name to start, or use `case_study_check` to see ready-made teams) · **Code:** https://github.com/sbiddand/pokemon_teams · [Checklist](#checklist)

**Run it yourself:** clone the repo, then [build and run it locally](docs/DEVELOPMENT.md) or [deploy it to a server](docs/DEPLOYMENT.md).

## Key features (functional requirements)

- **Sign in with a name.** No password.
- **See every Pokémon.** All 1,351 (with special forms), 24 per page, with search. Cards show the picture, types and six stats.
- **Build teams.** Save many teams of up to 6, in your order. One of each species per team.
- **Face a challenger.** Pick Easy, Medium or Hard. The app builds a team the same size as yours and lets you save it. Each pick shows how it does against every Pokémon on your team. Hover, tab to or tap any edge score to see its math.
- **Bonus: Battle Simulation.** After making a challenger, click **Battle Simulation** to watch the two teams fight it out, one knockout at a time, ending in “Your team won!” or “Your team lost.” [Why and how](#5-bonus-battle-simulation).
- **Get change alerts.** A weekly job checks PokéAPI. If a Pokémon on your team changed in the last 7 days, a banner says what changed.

## Non-functional requirements

- **Works on phones and computers.**
- **Works even if PokéAPI is down.** The app reads its own saved copy.
- **Keeps data safe.** Data lives on the server's disk. A daily backup keeps the last 7 copies.
- **Each profile sees only its own teams.** The server checks that a team belongs to the signed-in profile before it shows or changes it. But anyone who types the same name gets that profile (see [Deep dive 2](#2-usernames-now-real-login-later)).
- **Safe to change.** About 130 automated tests run in GitHub Actions. They cover the backend, the frontend and backups.

## Core entities

The 7 tables in [`models.py`](backend/app/models.py):

| Table | Holds | Key fields |
|---|---|---|
| `Profile` | A trainer | `username`, `alerts_seen_through` |
| `DemoSession` | A signed-in browser, for 7 days | `token_hash`, `profile_id`, `expires_at` |
| `Pokemon` | Our copy of one Pokémon | `name`, `species_id`, `types`, `stats`, `sprite` |
| `TypeChart` | How hard one type hits each type | `name`, `damage_to` |
| `Team` | A saved team | `profile_id`, `name` |
| `TeamMember` | One spot on a team | `team_id`, `position`, `pokemon_id` |
| `ChangeEvent` | One change the sync found | `pokemon_id`, `field`, `old_value`, `new_value`, `detected_at` |

## API design

FastAPI builds live API docs from the code, so they always match it:

- [**Swagger UI**](https://45.63.11.163/docs): see every endpoint and try it from your browser.
- [**ReDoc**](https://45.63.11.163/redoc): the same docs as one page to read.

There are 12 endpoints. They cover sign-in, Pokémon search, teams, challengers, alerts and a health check.

## High-level design

```mermaid
flowchart LR
  Browser -->|HTTPS| Caddy --> App["FastAPI<br/>(React site + API)"] --> DB[("SQLite")]
  Cron["Weekly cron"] --> Sync["Sync job"] -->|reads| PokeAPI
  Sync -->|writes| DB
```

It all runs in Docker on one Vultr server. Your browser only talks to our app. Only the sync job talks to PokéAPI.

## Deep dive

### 1. Tech stack, and why

- **FastAPI (Python):** a friend showed it to me. It is quick to write, checks every request's data, and makes API docs for free.
- **React (JavaScript):** I learned it at Meta. Small parts make the screen easy to build and test.
- **SQLite:** I learned it at Bloomberg. The whole database is one file, which suits one server. For many servers, I would switch to PostgreSQL.
- **Docker and Caddy:** Docker runs the same build everywhere. Caddy gets the HTTPS certificate by itself.

**Pros**
- One server, one app and one database file. It is easy to run, copy and back up.
- FastAPI serves the React site too, so the site and API share one address. No extra setup is needed for the browser to call the API.
- Pages never wait on PokéAPI, because only the sync job calls it.

**Improvements**

| Limit | Today | Next |
|---|---|---|
| One server: if it goes down, the site goes down | Docker restarts the app if it stops, and checks its health | Run a second server once the database can be shared |
| SQLite allows one write at a time | Fine for low traffic, since each write is short | Move to PostgreSQL, then add app servers behind Caddy |
| No database migrations | `create_all` adds new tables; changing an old one needs a reset (documented) | Add a migration tool before the next table change |
| Backups stay on the same server | A daily backup is checked before it counts, and the last 7 are kept | Copy each backup to storage off the server |

### 2. Usernames now, real login later

**Today** you just type a name. It can use 3 to 24 letters, numbers or underscores. The same name opens the same profile, so this is not real security. We chose a simple username to start, and planned real login for later. After you sign in, a cookie holds a secret token for 7 days. The server keeps only a scrambled (hashed) copy. Signing out deletes it.

**Later:**
1. A login service, like Google or GitHub, proves who you are.
2. We link that login to your profile ID, never to your name.
3. We add limits on wrong tries, and a way to get back into your account.

**Pros**
- No sign-up step, so anyone can try the demo right away. We store no passwords or personal data.
- Sessions already work the way real login needs: hashed tokens that expire and can be revoked. Real login only replaces the first step.

**Improvements**

| Limit | Today | Next |
|---|---|---|
| Anyone who types your name gets your teams | The sign-in screen warns that profiles are shared by name | Real login, as planned above |
| No limits on sign-in tries | None | Rate limits in Caddy or FastAPI |

### 3. How the challenger team is picked

We chose fun matchups with three levels over a team built only to win.

1. **Score** each possible challenger against each Pokémon on your team: **score = 0.6 × type edge + 0.3 × stat edge + 0.1 × speed edge**. Each edge goes from −1 to 1. Above 0 helps the challenger. Below 0 helps you.
2. **Average** each challenger's scores across your whole team.
3. **Pick** from the sorted list. **Hard** takes the highest. **Easy** takes the lowest. **Medium** takes the closest to 0, for a fair fight.

The challenger matches your team's size, with one of each species. Ties go to the lower Pokémon number, so a team always gets the same answer.

Each pick lists who on your team it is good against, weak against, or even with. A table shows every pair: the hit it deals, the hit it takes, and the edge. Hover, tab to or tap any edge to see its full math: the type counts, stat totals, speeds, weights and result. The team's overall edge explains its average the same way. The server sends these numbers from the same code that picks the team, so the math on screen always matches.

<details>
<summary><b>How each edge is worked out</b></summary>

- **Type edge (60%).** Some types hit others harder. This comes from PokéAPI's [type data](https://pokeapi.co/docs/v2#types): `double_damage_to` is 2×, `half_damage_to` is ½×, `no_damage_to` is 0×, and the rest are 1×. Two types multiply: Water hits Rock/Ground for 2 × 2 = 4×. We take each side's best hit and count its doublings: 4× is +2, 2× is +1, 1× is 0, ½× is −1, ¼× is −2, and 0× is −3. Type edge = (challenger's count − your count) ÷ 5.
- **Stat edge (30%).** Add up each Pokémon's six base stats. Stat edge = (challenger's total − your total) ÷ the bigger total.
- **Speed edge (10%).** Stat edge, but for speed only. Speed edge = (challenger's speed − your speed) ÷ the faster speed.

</details>

<details>
<summary><b>Example: a challenger for Charmander and Squirtle</b></summary>

Your team is Charmander (Fire) and Squirtle (Water). To keep it small, pretend the catalogue has only four other Pokémon. (The real app checks all 1,351.)

Here is one score worked out: Pikachu against Squirtle.
- Type edge: Electric hits Water 2×, so +1. Water hits Electric 1×, so 0. (1 − 0) ÷ 5 = **0.2**.
- Stat edge: totals are 320 and 314. (320 − 314) ÷ 320 = **0.02**.
- Speed edge: speeds are 90 and 43. (90 − 43) ÷ 90 = **0.52**.
- Score: 0.6 × 0.2 + 0.3 × 0.02 + 0.1 × 0.52 = **0.18**.

The same math gives every score below:

| Challenger | vs Charmander | vs Squirtle | Average |
|---|---|---|---|
| Pikachu | +0.04 | +0.18 | **+0.11** |
| Bulbasaur | −0.14 | +0.25 | **+0.05** |
| Pidgey | −0.07 | −0.04 | **−0.05** |
| Geodude | +0.16 | −0.31 | **−0.07** |

Your team has 2 Pokémon, so each level picks 2:
- **Hard:** the two highest, Pikachu and Bulbasaur.
- **Medium:** the two closest to 0, Bulbasaur and Pidgey.
- **Easy:** the two lowest, Geodude and Pidgey.

</details>

**Pros**
- Scoring is easy to explain. You can check any score by hand, like the example.
- It only uses data we already save (types and base stats), so it never waits on PokéAPI.
- It is fair both ways: A against B is the exact opposite of B against A.
- Each level has one simple rule: take from the top, the bottom or the middle.
- The same team always gets the same challenger, so results are easy to test and explain.
- Nothing is hidden. Every edge on screen can show its math, and the math comes from the scoring code itself.

**Improvements**

| Limit | Today | Next |
|---|---|---|
| Challenger scoring leaves out moves, abilities and items | The optional Battle Simulation runs a separate, simple HP battle; it does not change the score | Add real moves and validate the model against richer battles |
| The 60/30/10 weights are guesses | The weights live in one place in the code, and every edge shows how they were used | Tune them with many Battle Simulation runs and player feedback |
| Speed counts twice (in the stat total and on its own) | Its own weight is small (10%) | Leave speed out of the stat total |
| A score is not a chance of winning | The app never calls it one | Once battles include luck, run many and turn scores into win chances |
| Challengers are picked one at a time, so picks can pile onto one type | Each pick lists who on your team it is good and weak against, so pile-ups are easy to spot | Add a team step that spreads out types |
| Your team's order is saved but not scored | Battle Simulation uses roster order; challenger scoring still averages all pairs | Evaluate how order should affect challenger selection |
| An average near 0 can hide one-sided fights | Every pair's edge is shown, with its math | Also limit how one-sided any single fight can be |
| The ends feel odd: Hard picked legendary forms like Palkia Origin, and Easy picked very weak Pokémon like Sunkern (December 3 test) | None | Add a legendary filter and a minimum strength for Easy |

[More detail](docs/MATCHUPS.md)

### 4. The weekly check

`python -m app.sync` is the only code that talks to PokéAPI. It downloads every Pokémon and the chart for all 18 types. Then it compares them with our saved copy. It saves the new data and a list of changes together, so nothing is half saved. A new Pokémon makes no alert. If a download fails, we keep the old data. On the server, cron runs it every Monday at 14:00 UTC.

A change to stats, types, names or type matchups makes an alert for everyone with that Pokémon on a team. Alerts show in one banner, grouped by team, for 7 days or until you hide them.

Two commands help with the demo:

```sh
python -m app.rewind pikachu:speed=80   # change only our saved copy
python -m app.sync --pokemon pikachu    # get the real value; record the change
```

**Pros**
- Only one piece of code calls PokéAPI, so it is easy to test, run by hand and schedule.
- Changes save all at once, and two syncs at the same time take turns, so each change is recorded once.
- A failed download never wipes good data.

**Improvements**

| Limit | Today | Next |
|---|---|---|
| With a weekly check, a change can be found up to a week late | The banner says when our check found it, not when PokéAPI changed | Run it daily: a full run on the live server took about 72 seconds |
| No alarm when the sync fails | It exits with an error code and logs to the server journal | Send failures to an alert, and watch `/api/health` |
| No alert history; hiding alerts hides everything up to that point | Kept simple on purpose | Save each alert per trainer if history is needed |
| Picture changes are not checked, only the picture's web address | Web address changes are recorded | Save a fingerprint (hash) of each picture |
| Pokémon that leave PokéAPI are never deleted | Saved teams never break | Mark missing Pokémon instead of deleting them |

[Demo steps](docs/TASK2.md)

### 5. Bonus: battle simulation

**Why I added it.** Once you build a team and meet a challenger, the next question is simple: who would win? The edge score can't answer that, because it is an average of one-on-one matchups. A battle plays the two teams out, one fight at a time. It also gives your team's order a real job, since your first Pokémon fights first. So it is a natural next step for the game.

**How it works.** After you make a challenger, click **Battle Simulation**.
- Both teams line up in the order shown. First fights first.
- The faster Pokémon hits first. If speeds tie, yours goes first.
- Each hit does 20 × Attack ÷ Defense × the type multiplier, rounded down, and at least 1. Only physical Attack and Defense are used.
- If a type can't hurt the other at all (0×), the attacker uses a weaker basic strike (10 × Attack ÷ Defense), so every battle ends.
- The winner keeps its leftover HP and faces the next Pokémon. The first team to run out loses.
- There are no moves, items or luck, so the same teams always get the same result.

It runs in your browser, using numbers already on screen. It added no server code, endpoint or table. The app also says that the edge score and difficulty don't promise who wins.

<details>
<summary><b>Example: Charmander and Squirtle against the Hard challenger (Pikachu and Bulbasaur)</b></summary>

1. **Charmander vs Pikachu.** Pikachu is faster. It hits for 25, Charmander hits back for 26, and Pikachu hits again. Charmander (39 HP) is out after 3 attacks. Pikachu has 9 HP left.
2. **Squirtle vs Pikachu.** Pikachu hits first for 33, because Electric hits Water 2×. Squirtle has 11 HP left and knocks Pikachu out with a 24-damage hit.
3. **Squirtle vs Bulbasaur.** Bulbasaur is faster (45 vs 43) and hits for 30, because Grass hits Water 2×. Squirtle is out.

**Your team lost.** Bulbasaur is left, with full HP. These numbers come from running the app's own battle code on these four Pokémon.

</details>

**Pros**
- It answers "who would win?" with a story you can follow, one knockout at a time.
- It uses your team's order.
- The same teams always get the same result, so it is easy to test. Tests check full battles against math done by hand.
- It is quick: each fight is worked out in one step, so a 6-on-6 battle takes at most 11 steps.
- It needed no new server code, endpoint or table.

**Improvements**

| Limit | Today | Next |
|---|---|---|
| Only physical Attack and Defense; no special attacks or moves | The rules are shown in the app | Use Special Attack and Special Defense too, then real moves |
| No luck, so a close battle always ends the same way | Results repeat, so they are easy to check | Add a random damage roll, run many battles, and show a win rate |
| The result can disagree with the edge score | The app says the edge doesn't promise a winner | Use many battles to tune the edge weights, and check that each level feels different |
| Speed ties always go to you | A simple rule, shown in the app | Use a coin flip once luck is added |
| Battles are not saved | The log clears when you change team or difficulty | Save battle history if players want it |
| The damage formula is a first-pass choice | It is written down in the app and in [BATTLES.md](docs/BATTLES.md) | Compare it with the main games' damage formula |

## Assumptions

- One small server is enough. Traffic is low, and one app process runs at a time.
- PokéAPI changes rarely, so checking once a week is enough.
- Types and base stats are enough to compare Pokémon. Moves and abilities are not needed for a fun challenger.
- Every one of the 1,351 entries, including legendary and special forms, can be used. Alternate forms count as the same species.
- Teams hold 0 to 6 Pokémon. Making a challenger needs at least 1.
- A trainer name is a demo login, not proof of who you are.

## What I would do next

**Engineering**, in order, with the reason:
1. **Real login and rate limits.** Shared names are the biggest risk.
2. **Off-server backups and a sync failure alert.** They protect the data and the alerts feature.
3. **Database migrations.** They are needed before any table changes.
4. **PostgreSQL and a second server.** Only once traffic needs them.

**Game and UX.** These would make the app more fun to play:
1. **Make it feel like a game.** Add sounds, animations and more game design features. Today the app has little motion and no sound. New motion should still turn off when a player's device asks for less motion, as it does now. Sound needs a mute button.
2. **Filters for finding Pokémon.** Today you can only search by name or number. Add filters, such as by type or by stats.
3. **More to the battle.** The battle uses its own rules, not the edge score's. It has no luck, so the same teams, in the same order and with the same stats, always get the same winner. Add more variables, such as special attacks, moves and a damage roll. [Its improvements table](#5-bonus-battle-simulation) has the list.
4. **A smarter, less predictable challenger.** The picker is also a simple system, and the same team always gets the same challenger. Add a team step that spreads out types, a legendary filter, and weights tuned with many simulated battles. Then add some randomness, so a rematch can bring a new team. A fixed seed would keep tests repeatable.

## Checklist

| Task | Done |
|---|---|
| 1.1 Show all Pokémon: name, types, stats, picture | ✅ |
| 1.2 Add, remove and reorder up to 6, saved across visits | ✅ |
| 1.3 Make, edit and delete many teams | ✅ |
| 1.4 Counter team of the same size | ✅ Easy, Medium, Hard |
| 2.1 Job that finds changes in the data we use | ✅ |
| 2.2 Alert users whose teams changed in the last week | ✅ |
| 2.3 Demo the alerts | ✅ `rewind`, then `sync` |
| Bonus: battle simulation between your team and the challenger | ✅ |
| 3 One-page README, live site, shared code | ✅ README and site · ⬜ repo still private |

More: [Setup and tests](docs/DEVELOPMENT.md) · [Deployment](docs/DEPLOYMENT.md) · [How I used AI](docs/AI_USAGE.md)
