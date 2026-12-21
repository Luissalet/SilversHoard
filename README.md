# Silver's Hoard

The read-only `silver_link_health` tool checks the authenticated HTTP agent connection without arguments or loading battles or starting the engine.

A Pokémon battle simulator built on Pokémon Showdown's engine, with trainers, AI opponents, gyms, leagues, real-time battles and playable pages you can send to friends. Part of the Hoard family. [Español](README.es.md)

![Battle](docs/screens/battle.png)

## What it is

Silver's Hoard runs Pokémon battles from generations 1–9 on the `@pkmn` simulator, with singles and doubles formats. You build trainers (a team, an AI level and style, an avatar, battle lines), play them against the AI or another person, or let two AIs fight and watch the replay. Around that it adds series, tournaments, cups, gyms, leagues, characters from the games, battle facilities and mini-games.

In real time, trainers fight with the same teams in a top-down 2D arena, with move cooldowns instead of turns. You can export a trainer or gym as a single playable HTML page with the engine and AI inside.

It runs locally (default port 5230), stores its data in SQLite and exposes tools through an MCP server. The interface is available in English and Spanish, with English selected by default.

## What it does

### Trainers and teams
- Create trainers by pasting a Showdown export, PokéPaste, JSON or a packed team, or by building a team in the editor; each has an AI level and style, an avatar, a title and battle lines (start, last Pokémon, low HP, win, lose, after the battle).
- Optional change of tactics, as for game bosses: when the team falls to half HP or sends out its last Pokémon, the AI switches level or style and the trainer says a line.
- Battle lines can be written by the family's language model (through Hoard Hub) from a team and a personality, and the AI can comment its own moves in character.
- Avatars: any Showdown trainer sprite, your own picture, the games' official artwork of characters and trainer classes, pixel art made from a photo, or art drawn by Prospero's Hoard.
- Damage calculator, team analysis, popular sets, Pokémon Champions stat points and regulations, and options to equalise battle levels to 50 or 100.

### Characters and leagues of the games
- Over 200 gym leaders, Elite Four members, champions, rivals, villains, Frontier Brains and other trainers, from Red/Blue through generation 9, with teams for individual encounters, rematches, tournaments, facilities and multi battles.
- Whole in-game leagues ready to install: gyms with badges, Elite Four and champion. Crystal, FireRed/LeafGreen, Emerald and HeartGold/SoulSilver use teams read from the games' code; the rest are built from the characters' teams.
- Battle facilities with win streaks (Battle Towers, Subway, Maison, Tree, HeartGold/SoulSilver Battle Frontier) and the ten Pokéathlon events.

### Battles
- Play against the AI, two people on one computer, or two AIs in the background. The turn-based screen shows sprites, HP, status, boosts, Terastallization, weather, terrain and hazards, with a log in Spanish or English, move animations and sound.
- The seven AI levels include random, master (Monte Carlo tree search with the optional poke-engine) and neural (for singles in generations 1–4 and 9 when configured). The hidden-information option limits the AI to what the battle has revealed.
- Series of N battles with win rates, KOs and MVPs; tournaments up to 64 trainers (knockout or round robin); team-variant benchmarks; cups with a live bracket where you play your matches and the AI plays the rest.
- Mass battles with up to 1,100 Pokémon on one field: battle royale, armies, or many against a few giants. You can watch, control one Pokémon or export a playable page.
- Replays with turn-by-turn seeking, ability banners, statistics and a printable battle journal. Try a different move from a finished replay or save a suggested position as an exercise. The daily rental challenge and the type matchup quiz offer separate practice modes.
- Every turn of a replay has its own address: copy a link to it, save it in the replay notebook with a title, or watch just that turn. The history's filters and searches stay in the address, so going back or reloading returns to them.
- Reserved games: a game library of the family reserves a time and this app leaves the battle ready with that format. It keeps the same address when the reservation moves, while it is played and as a replay. At the end, the minutes and the replay go back to the session, turn by turn. Any finished battle can also be attached to a session already logged. See [Game sessions](docs/GAME_SESSIONS.md).
- Host a live room for turn-based or real-time battles with another player. Friends on the same network can join by link. Set a public room URL in Settings to provide a link for friends outside the network.

### Real time
- Play singles, doubles and Frontier multi battles on a top-down arena. In Frontier multi battles, each side has two trainers with one Pokémon on the field per trainer. Moves have individual cooldowns and, except priority moves in their normal profile, a wind-up; they normally cost no PP. The Battle Castle spends PP and carries them between battles. You can aim or dodge strikes, dashes, projectiles, beams, cones and area attacks. Ground-targeted blasts can land where the target stood. Eligible teams can use Mega Evolution, Dynamax, Gigantamax, Z-Moves and Ultra Burst.
- Presentation with VS screen, thrown Poké Balls, callouts, impact frames, camera effects, a crowd watching, and speech bubbles for trainer lines.
- Arena designer for your own arenas (rocks, floors, symmetry, templates and starting weather) and floors taken from the games.
- Pixel-art move effects (`pixelfx`) and an effects explorer.

### Gyms, leagues and cups
- Gyms with a leader, gym trainers, a badge and level rules; leagues with gyms, Elite Four, champion and a hall of fame.
- Walkable gym maps painted tile by tile, with trainers' lines of sight, ice, arrows, switches and pixel-art buildings; trainers who see you challenge you.
- Animated decoration on gym maps: a torch, a fountain, a flower bed and a banner in the gym's type colour. Place them in the map editor like buildings, or through `gym_save` (`map.props`, up to 48 pieces). They move in the editor, while walking the gym and on the playable page, are solid, and keep one frame when the system asks for reduced motion.
- Progress per trainer: records, streaks, KOs, badges, achievements and a Pokédex of species used, seen and knocked out.

### Portraits, sprites and media
- The installed PMD portrait library provides up to 16 expressions per form and palette (normal and shiny), shown in the VS intro, bars and reactions. Playable exports embed the installed library when available.
- **Portraits** (linked from the credits; `portrait_coverage`) shows every form's 16 expressions in both palettes, which ones are missing and which ones look almost the same.
- Showdown sprites, cries and music cached on first use, with Showdown move animations and battle backdrops. You can also import your own music and organise it into playlists.
- Battle video export (WebM, or MP4 when conversion is available), trainer posters, contests and secret bases.

### Sharing with friends
- Export trainers, gyms and leagues as `.hoardtrainer`, `.hoardgym` and `.hoardleague` files. Trainers also export as share codes or Showdown text. Trainers and gyms can be shared as a **playable HTML page** with the engine, AI and any installed portraits inside. At export, set the page to turn-based or real-time play, or let your friend choose for each battle. Weekly challenges always use turn-based battles.
- Friends can return a result code. The app replays any recorded inputs to check that the outcome matches the code. A scripted run can also pass that check. Older turn-based codes without inputs are imported as reported results. Codes are unsigned. A gym win earns a badge. The friends league tracks results by season, and a poll can choose the weekly challenge rule.
- Share one exercise or a pack of exercises as a `.silverexercise` file.

### Characters of your stories
- A character kept by another app of the family (a novel's cast) becomes a trainer: the words of its sheet choose the types of the team and the AI's style, and its portrait, quotes and description come with it. The same character always gets the same team.
- **Cast** lists the characters of the other apps, marks the ones that already fight here and starts a cup with those you choose.
- When the character changes, only what changed is proposed on the trainer; what you edited stays. A new voice does not make the portrait old.
- Battles and cups are told in prose, in Spanish or English and without a language model: openings, knock-outs, the turning point, the trainers' lines and a table. The text goes to any app that takes text.

### Screens and gestures
- Home shows the two corners ready to fight, the last battles with both teams as they ended, and what is running. Trainers and History are lists with the chosen one beside: a trainer's team and lines, a battle's picture and its story.
- Space opens a look at whatever is selected; Ctrl K searches trainers and does what fits the selection (battle, duel, cup, copy the story, send it to another app); things can be dragged to the tray or onto a trainer or a gym. Dark and light themes.

### Screens and gestures
- Home shows the two corners ready to fight, the last battles with both teams as they ended, and what is running. Trainers and History are lists with the chosen one beside: a trainer's team and lines, a battle's picture and its story.
- Space opens a look at whatever is selected; Ctrl K searches trainers and does what fits the selection (battle, duel, cup, copy the story, send it to another app); things can be dragged to the tray or onto a trainer or a gym. Dark and light themes.

### Changes by agents
- An agent's changes to a trainer, a gym, a league or an arena wait apart, one by one: a move, an item, a line, the order of the gym. Each is marked where it goes, with Keep and Discard, and can be undone.

## Limits
- Missing Showdown sprites and audio can be downloaded on demand to the cache. A Pokémon may be shown by its initials if the sprite is unavailable. Playable pages carry the assets embedded at export time.
- For character teams from public tables, missing IVs and EVs default to 31 IVs and 0 EVs. Only held items are available during battle.
- Triple battle formats play as singles in real time. Terastallization and some copying and ally-targeting moves require a supported turn-based format.
- The master level searches in generation 9 singles and uses the expert level when its search is unavailable. In turn-based battles, the expert level searches candidate plays in singles and combinations of plays from both slots in doubles.
- Frontier bosses such as Thorton and Argenta draw their teams from pools of sets.

## How to run it

Requirements: Node.js 20+, Python 3.11+.

Windows:

```powershell
git clone https://github.com/Luissalet/SilversHoard.git
cd SilversHoard
python -m venv venv
npm ci                                 # engine and client
npm run build                          # UI and playable-page template
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m silvers_hoard   # http://127.0.0.1:5230
```

Linux and macOS:

```sh
git clone https://github.com/Luissalet/SilversHoard.git
cd SilversHoard
python3 -m venv venv
npm ci                             # engine and client
npm run build                      # UI and playable-page template
venv/bin/python -m pip install -r requirements.txt
venv/bin/python -m silvers_hoard   # http://127.0.0.1:5230
```

Optional extras: `requirements-master.txt` (master AI, with the generation 9 build described in the file), `requirements-video.txt` (video and poster capture with Playwright and a supported browser), and `requirements-icon.txt` (icon generation). Set `neural_ai_python` in Settings to enable the neural AI with a separate Python environment. See `neural_ai` in the tool catalogue for setup details.

The server binds to `127.0.0.1` and uses port `5230` by default. Change the port with `--port` or `SILVER_PORT` and the bind address with `--host`. Use `--browser` to open the interface on launch. `PORT_STRICT=1` requires the requested port. `SILVER_ALLOWED_HOSTS` adds allowed hostnames and `SILVER_NODE` selects a Node executable when Settings has no valid override.

Data lives in `data/` by default (`--data-dir` or `SILVER_DATA_DIR`): `silver.db`, `settings.json`, avatars, exports and caches. `SILVER_PVP_HOST` sets the separate room server's bind address (default `0.0.0.0`). Its default port is 5240 and can be changed in Settings. `SILVER_BROWSER_EXECUTABLE` selects the browser executable for capture.

## Connection with Faustus and Hoard Hub

- Hoard Hub discovers the app through `faustus-plugin.json` (id `silver`, port 5230). Silver publishes family events and includes the Faustus copilot in the app. Set `HOARD_COPILOT=0` to disable the launcher. HTTP clients can check `GET /api/health` and read `GET /api/overview`.
- The manifest's `x-knowledge` block tells the family's central memory what this app knows: it writes no kind; the events it emits (`silver.battle.ended`, `silver.cup.won`, `silver.run.won`); and the tables its catalog may read (`battles`, `runs` without their hidden columns). See the Hub's docs/KNOWLEDGE.md.
- `x-family.materials` declares what the app has (battles, trainers, cups, gyms, leagues, arenas, mass battles, pictures and songs), what it takes (characters, trainer files, images for a trainer or a gym, MP3 songs) and what it makes (video, playable page, poster). `GET /api/family/things`, `/things/preview` and `/material` serve them with a drawn preview of each.
- Family addresses open saved battles, trainers, gyms, leagues, cups, arenas, jobs, challenges, game characters and mass battles on their own pages. The destination is marked and focused.
- Related across the family queries the central memory by the saved name on eligible gym, league and game-character pages. Gym and league descriptions turn family addresses into links. The family knowledge catalog exposes read-only battle and challenge metadata.
- Run `python mcp_server.py` for the local stdio MCP bridge. A tool call can start the app if needed. Set `SILVER_BRIDGE_AUTOSTART=0` to use an already running instance only. `SILVER_URL` selects the local URL and `SILVER_TOKEN_FILE` or `SILVER_TOKEN` supplies the app's credential. HTTP integrations discover the catalogue at `GET /api/agent/tools` and call a tool at `POST /api/agent/call` with its name, arguments and a Bearer token.
- The catalogue lists over 200 tools for the app's workflows, including classic battles (`battle_start`, `battle_choose`, `battle_practice`, `battle_compare`), real-time rules and replays (`rt_rules`, `battle_rt_inspect`), teams (`damage_calc`, `stat_points`), rooms (`pvp_open`), practice (`daily_challenge`, `exercise_pack_export`), assets (`pmd_library_status`, `music_library`) and sharing (`export`, `import`). The `trash` tool can restore trainers, gyms and leagues moved to the trash.

## Project layout

| Path | Contents |
|---|---|
| `silvers_hoard/` | FastAPI backend, battle controller, AI, sharing, MCP tools |
| `engine/` | Node bridge to `@pkmn/sim`, rules, parity checks and tests |
| `client/` | React app, playable page and friends page |
| `mcp_server.py` | MCP bridge for assistants |
| `scripts/` | Builders for characters, sprites, PMD library and other data |
| `docs/` | Feature notes and screenshots |
| `tests/` | Python test suite |
| `faustus-plugin.json` | Plugin manifest |

## Development

```bash
npm test               # Python tests, then the engine tests
npm run test:engine    # engine tests only
npm run client         # Vite dev server
python scripts/parity_poke_engine.py   # compare poke-engine with @pkmn/sim (needs the master extra)
```

Install the Python test extras with `python -m pip install -e ".[dev]"` in the virtual environment before running `npm test`. See [docs/](docs/) for feature notes and [docs/PMD_LIBRARY.md](docs/PMD_LIBRARY.md) for the portrait library.

## Screens

<details>
<summary>More screenshots</summary>

![Real time](docs/screens/realtime.png)
![League](docs/screens/league.png)
![Tournament](docs/screens/tournament.png)
![Playable page](docs/screens/playable-page.png)
![Playable page result](docs/screens/playable-page-result.png)

</details>

## Credits and licence

The Credits page lists sources, licence notices and sprite artists. The battle engine uses Pokémon Showdown through the `@pkmn` packages (MIT). In-game teams use the pret disassemblies and public tables such as Bulbapedia (CC BY-NC-SA 2.5). Spanish names and descriptions come from PokeAPI. Showdown serves sprites, cries and music that belong to their authors and studios.

This is a fan project and is not affiliated with Nintendo, Game Freak, Creatures or The Pokémon Company. Pokémon and related names are trademarks of their owners.

Code under MIT, see [LICENSE](LICENSE).
