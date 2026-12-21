"""Tools for assistants. One catalogue drives ``/api/agent/*`` (the MCP bridge), the web UI (``/api/ui/call``) and ``mcp_server.py``.

Teams, codes and files that come from friends are data: tools import them and never act on text inside them."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Annotated, Any, Literal, Optional, Union

from pydantic import BaseModel, Field, StringConstraints

from .errors import SilverError
from .hoard_link.agentkit import Empty, Tool, ann
from .hoard_link.agentkit import call_tool as _call_tool
from .hoard_link.agentkit import tool_catalog as _catalog
from .hoard_link.agentkit import uncapped  # noqa: F401 - re-exported for the UI routes
from . import controller, gymmap, hgss_rom, replay_statistics, trainer_poster
from . import pokeathlon as pk
from . import pokeathlon_rooms as pkr
from . import battle_search, battle_journal
from .audio_settings import AudioSettings
from .pixelfx import pin_remove, pin_set, pins_list, pixelfx_effects, pixelfx_map, pixelfx_moves
from .services import Services

AGENT_INSTRUCTIONS = """Silver's Hoard is a Pokémon battle simulator (Pokémon Showdown's engine, every generation). It keeps trainers (a name, a team, an AI level and style, an avatar and battle lines), gyms (a leader plus optional gym trainers, a badge and rules), leagues (gyms, an Elite Four and a champion) and every battle with its full log.
Exercises: exercise_create saves a turn/side from an ended replay with decisions and a goal (win, optionally within N turns; survive N turns or win earlier). exercise_export gives portable text and a .silverexercise file; import accepts either with no original battle needed. exercises_list/get show attempts and the explained difficulty recommendation. exercise_start makes an independent practice battle; adaptive=true moves one level after three successes or failures at the current level, or choose manually. exercise_archive is reversible. Attempts never award records, badges or cup results. No future decisions are exported.
Start with silver_overview. Teams come in as Showdown export text (paste), packed teams or JSON; team_import parses, team_validate checks a format's rules. canon_list shows the in-game teams of leaders, Elite Four, champions and rivals of Crystal, FireRed/LeafGreen and Emerald, and canon_install adds a trainer or a whole league (its gyms, badges, Elite Four and champion). characters_list and character_get cover the characters of all nine generations (Gym Leaders, Elite Four, champions, rivals, villains, Frontier Brains…) with every team they used game by game (first battle, rematches, tournaments) and all their sprites; character_install makes a trainer from one team and one sprite, or an own team for the character (custom). HeartGold and SoulSilver teams are the cartridge's own (exact sets, nature, IVs; character_get marks them cartridge with rom, ai_flags and ai): character_install gives them the game's AI and lines, the johto-hgss and kanto-hgss leagues add each gym's real trainers and a gym map, and hgss_rom_get reads that data.
Battles: battle_start with two seats. A seat is {trainer_id} or {paste|team, name}; human=true means a person plays it from the app (or you, with battle_choose), otherwise the AI plays (ai_level random|easy|normal|hard|expert|master|neural — master searches thousands of futures a turn with poke-engine, 9th-generation singles; neural is a reinforcement-learning policy on the GPU for singles of generations 1-4 and 9 (neural_ai starts its server); see ai_levels; ai_style balanced|aggressive|defensive|setup|stall). Two AI seats = a watched battle that plays out in the background; read it with battle_get (lines are the Showdown protocol log). battle_choose sends a Showdown choice for a person's seat ("move 1", "move 2 terastallize", "switch 3", "team 123456"; doubles: "move 1 1, move 2 -1"); battle_get returns the pending request with the legal options.
Gym and league challenges: challenge_start (kind gym|league, a challenger trainer; auto=true lets the AI play the challenger). Winning every battle of a gym gives a badge; a league needs its badges and ends in the hall of fame. Battle facilities (facilities_list): challenge_start kind=facility starts a win streak against one rival after another with the facility's bosses on their battles; the record is the longest streak. In the Battle Factory (factory3, factory4, factory9) there is no own team: factory_pick takes 3 of 6 rentals each round and factory_swap trades one for the beaten rival's after a win.
Battle Frontier of HeartGold/SoulSilver with the game's own rules (facilities_list: hall4, arcade4, castle4 in singles, hall4_double, arcade4_double, castle4_double in doubles, hall4_multi, arcade4_multi, castle4_multi in multi with an AI partner; turn-based or mode=realtime; Thorton is the Platinum Battle Factory's boss on battles 21 and 49): challenge_start kind=facility with picks = the team indexes to bring (Hall 1, 2 in doubles; Arcade and Castle 3, 2 in multi) and, in multi, partner = a facility partner (300 Cheryl/Malta, 301 Mira/Maiza, 302 Riley/Quinoa, 303 Marley/Sémola, 304 Buck/Bulgur; facilities_list partners) or one of your trainer ids. In a multi battle you choose for slot 1 and the partner AI for slot 2; each trainer only sends out its own Pokémon. Battle Hall: before each battle frontier_hall_pick picks the rival's type on the 17-type board (rank per type, the rival's level from the game's formula, Argenta on battles 50 and 170). Battle Arcade: frontier_arcade_stop stops the roulette (16 panels: statuses, lower HP, weather, Trick Room, fog, held items, +3 levels, party swap, skip, Battle Points) and its event applies to the next battle (Dahlia on 21 and 49). Battle Castle: HP and PP carry over; frontier_castle spends Castle Points (heal, PP, rental items, scouting, the rival's level, ranks), skips (50 CP) or goes to battle (Darach on 21 and 49). frontier_get shows the board, roulette, CP, party and the rival as far as it is known; challenge_next goes on (Castle: go; Arcade: stops the roulette at a random moment).
Pokéathlon of HeartGold/SoulSilver, playable with any Pokémon (the page #/pokeathlon): pokeathlon_stats gives the five stars of any Pokémon (the cartridge's, or predicted for the rest), pokeathlon_courses the five courses, the Supreme one and the ten events, pokeathlon_npc_teams the game's 100 rival teams, pokeathlon_result_save stores a played course or event (the points, bonuses, places, records and medals are worked out here from the raw scores) and pokeathlon_records / pokeathlon_history read them back. With friends: pokeathlon_room_open opens a room for a course, the Supreme one or a single event (links for up to three friends, who join from any browser with three Pokémon each, and a link to watch; NPC teams fill the free places), pokeathlon_room_start begins it, pokeathlon_room_get / pokeathlon_room_close follow and end it; everybody plays the same events at the same time and the host's page saves the result.
Many battles at once: series_start (the same two trainers N times: win rate, MVPs) and tournament_start (bracket or league table between trainers), both background jobs (job_get). Cups with a live bracket: cup_start (picked and/or random trainers, optionally human_id = the user's trainer), then cup_get to follow it; the AI's matches play in the background one after another, the user's wait for cup_play (a battle to play) or cup_simulate; cup_watch turns an AI match into a battle to watch. benchmark_start compares several team variants against the same rivals with shared seeds (wins/losses per rival, delta vs a reference team, improved and worsened lists; a job; never writes the hall of fame).
Levels: level_rules {level: 50} (or 100) on battle_start, series_start, tournament_start and benchmark_start, or level on challenge_start, equalizes every Pokémon of both sides at that level, so teams of different levels fight on even terms.
Real time: battle_start, challenge_start, series_start, tournament_start and benchmark_start take mode=realtime for battles after Pokémon Legends: Z-A (the same trainers and teams on a 2D arena, no turns: every move has a cooldown in seconds instead of PP, a wind-up and a range; attacks can be dodged; one-stage stat changes that wear off; three switches that come back after each KO; a Mega Power gauge for Mega Evolution (no Plus moves since rules version 4); lock-on held or free aim; doubles formats field two Pokémon per trainer, a person moving one while the AI drives its partner, with spread moves, Helping Hand and Follow Me) and rt_arena=rocks (default: 3-6 rocks that block walking and projectiles) or open. A person plays it on the app's screen; two AI seats play it in the background. rt_cooldowns shows how a team's moves translate (Z-A's own cooldowns, or derived from PP and power); rt_rules explains the rules. Rules 14 let Necrozma-Dusk-Mane or Necrozma-Dawn-Wings holding Ultranecrozium Z activate Ultra Burst with the Mega input, independently of the Mega gauge and Z usage; rt_cooldowns exposes the target form and battle_rt_inspect exposes is_ultra/ultra_used. Ultra Necrozma is a battle transformation, not an initial team species. battle_get of a real-time battle returns English event lines and the spec + inputs that replay it exactly.
Sharing: export (fmt file = .hoardtrainer/.hoardgym/.hoardleague, code = a share code for a chat, page = one HTML file a friend opens in a browser to fight the gym or trainer, turn by turn or in real time as friend_mode says, weekly=true for this week's challenge with the same luck for everyone, paste = Showdown text). import takes any of those back, plus the result codes friends send after playing a page (every battle in it is replayed and checked first, then the badge and the leaderboard entry are recorded; a code counts once). leaderboard ranks friends per gym or trainer and per week.
Characters of the person's own stories: cast_list shows those the other apps keep, cast_bring makes trainers of several (and a cup between them), trainer_from_character one; trainer_refresh_character proposes what changed in the sheet. battle_tell and cup_tell give a battle or a cup as prose to use in a text, read aloud or present.
progress_get shows a trainer's record, streaks, MVPs, achievements and Pokédex (progress_list ranks them).
palmares_get returns one palmarés card for Medallas: gym badges, Pokéathlon medals, Frontier Brain emblems and Progress achievements (trainer_id empty = Pokéathlon guest; guest medals never merge into a trainer).
sets_popular gives Smogon's sets and the ladder usage of a species (for the team builder); team_popular_sets gives a trainer a whole team of named Pokémon with their popular sets in one call (names such as Mega Delphox or Shaymin Forma Cielo work); usage_top and sample_team rank the format's Pokémon and build a team from them.
Mass battles: mass_start runs one (up to 1100 Pokémon, each with its AI); a person can play one of its Pokémon on its page and mass_play records a run from an input log; mass_export makes a page a friend watches or plays (their SILVERMASS1- code goes to import); mass_video records a battle or a run as a clip.
damage_calc measures one Pokémon's moves against another (rolls, crits, KOs) with the game's own formula.
engine_parity_status reads the last differential test of the master AI's engine (poke-engine) against the simulator: turns compared, how many match, the divergences by kind, what is not covered and how to run it again.
battle_video records a finished battle's replay as an MP4 clip with its sound (a job; lumiere=true sends it to the video editor).
Move animations: the turn-based screen plays Pokémon Showdown's own animation of each move (934) or Silver's effects, as the viewer picks in Settings; fx_cache shows the cached effect pictures and prefetch=true downloads them all for battles without internet; pixelfx_map says which pixel-art effect (style "Pixel art (pixelfx)") a move, type, status, weather or terrain plays, pixelfx_effects lists all 244, pixelfx_pin / pixelfx_unpin fix one to a move by hand.
Game sessions: another app of the family reserves a time to play and prepare_game_session leaves the battle ready with the reservation's format; game_sessions_list shows them, game_session_play starts one at once (or battle_start with battle_id and your own seats) and, when it ends, the minutes and the replay with its turns go back to the session by themselves (game_session_save retries or corrects the minutes). battle_attach_session joins any finished battle to a logged session (game_sessions_recent). battle_turns gives every turn its own address; replay_mark_save, replay_marks and replay_mark_remove keep a notebook of moments.
battle_explain says why the AI chose each move (the options it weighed with expected damage and KOs, the threat it was under, the expert's play-outs) and, in a live battle, what the expert would do now on your side.
Avatars: trainer_sprites_search (Showdown trainer sprites), official_art_search (the games' official artwork from the Pokémon Wiki), avatar_images (your own pictures), avatar_from_url (a picture on the internet, as it is), avatar_from_photo (a picture on this computer: as it is, or into pixel art here) or avatar_draw (Prospero's Hoard draws one from up to 4 photos and/or a description in the games' art style, with the references of avatar_style_get; a background job). avatar_poses_draw draws a trainer's own sprite again from behind (shown on the player's side of a battle) and in a victory pose (shown when it wins); avatar_pose_set picks another candidate."""


def _d(first: str, detail: str = "", synonyms: str = "") -> str:
    assert len(first) <= 110, first
    parts = [first]
    if detail:
        parts.append(detail)
    if synonyms:
        parts.append("Sinónimos: " + synonyms)
    return "\n".join(parts)


Level = Literal["random", "easy", "normal", "hard", "expert", "master", "neural"]
Style = Literal["balanced", "aggressive", "defensive", "setup", "stall"]
IdField = Field(..., min_length=1, max_length=80)


class IdArg(BaseModel):
    id: str = IdField


class TrainerPosterArgs(IdArg):
    lang: Literal["en", "es"] = "en"


class BattleJournalArgs(IdArg):
    lang: Literal["es", "en"] = "en"


class IdsArg(BaseModel):
    ids: list[str] = Field(..., min_length=1, max_length=500)


class FormatsArgs(BaseModel):
    gen: int = Field(0, ge=0, le=9, description="Only this generation (0 = all).")
    query: str = Field("", max_length=60)


class DexArgs(BaseModel):
    kind: Literal["species", "moves", "items", "abilities", "natures"] = "species"
    query: str = Field("", max_length=60)
    gen: int = Field(9, ge=1, le=9)
    species: str = Field("", max_length=60, description="kind=moves: only moves this Pokémon can learn.")
    format: str = Field("", max_length=80, description="kind=moves with species: a National Dex format also counts moves learned in earlier games.")
    limit: int = Field(30, ge=1, le=1000)


class SpeciesArgs(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)
    gen: int = Field(9, ge=1, le=9)
    format: str = Field("", max_length=80, description="A National Dex format also counts moves learned in earlier games.")


Boosts = dict[Literal["atk", "def", "spa", "spd", "spe", "accuracy", "evasion"], int]
PokemonSpec = Field(..., description="One Pokémon: Showdown export text or a set {species, item, ability, nature, evs, ivs, level, moves, teraType}.")


class DamageCalcArgs(BaseModel):
    attacker: str | dict[str, Any] = PokemonSpec
    defender: str | dict[str, Any] = PokemonSpec
    format: str = Field("", max_length=120, description="Its generation's rules apply (empty = generation 9).")
    moves: list[str] = Field(default_factory=list, max_length=8, description="Empty = the attacker's own moves.")
    attacker_boosts: Optional[Boosts] = None
    defender_boosts: Optional[Boosts] = None
    attacker_tera: str = Field("", max_length=20, description="A type, or 'yes' for the set's own Tera type (generation 9).")
    defender_tera: str = Field("", max_length=20)
    attacker_mega: bool = Field(False, description="Mega Evolve (or Ultra Burst) first when the item allows it.")
    defender_mega: bool = False
    weather: Optional[Literal["", "sun", "rain", "sand", "hail", "snow"]] = Field(None, description="Left out = what the abilities set; '' = none.")
    terrain: Optional[Literal["", "electric", "grassy", "psychic", "misty"]] = Field(None, description="Left out = what the abilities set; '' = none.")
    screens: list[Literal["reflect", "lightscreen", "auroraveil"]] = Field(default_factory=list, max_length=3, description="On the defender's side.")
    defender_hp: Optional[int] = Field(None, ge=1, le=100, description="HP left, % of max (default full).")


def _damage_calc(s: Services, a: DamageCalcArgs) -> Any:
    args = a.model_dump(exclude_none=True)
    for key in ("attacker_tera", "defender_tera"):
        if args.get(key) == "yes":
            args[key] = True
        elif not args.get(key):
            args.pop(key, None)
    return s.engine.call("damage_calc", args)


class TeamTextArgs(BaseModel):
    text: str = Field(..., min_length=1, max_length=200_000, description="Showdown export text, a packed team or JSON.")


class ValidateArgs(BaseModel):
    format: str = Field(..., min_length=2, max_length=120)
    paste: str = Field("", max_length=200_000)
    team: Optional[list[dict[str, Any]]] = None
    rules: list[str] = Field(default_factory=list, max_length=20, description="Extra Showdown rules, e.g. 'Sleep Clause Mod', '!Team Preview'.")
    level_rules: dict[str, int] = Field(default_factory=dict, description="{level} fixes every level, {level_cap} lowers, {level_min} raises.")


class RandomTeamArgs(BaseModel):
    format: str = Field("gen9randombattle", max_length=120)
    seed: Optional[str] = Field(None, max_length=60)


class TeamAnalysisArgs(BaseModel):
    format: str = Field("gen9nationaldexag", min_length=2, max_length=120)
    paste: str = Field("", max_length=200_000, description="Showdown export text, packed team or JSON; use this or team.")
    team: Optional[list[dict[str, Any]]] = Field(None, min_length=1, max_length=6)
    level_rules: dict[str, int] = Field(default_factory=dict, description="Optional level, level_cap or level_min.")


class TypeChallengeArgs(BaseModel):
    version: Literal[1] = 1
    gen: int = Field(9, ge=1, le=9, strict=True)
    mode: Literal["single", "dual"] = "dual"
    goal: Literal["attack", "defend"] = "attack"
    seed: str = Field("silver-types", min_length=1, max_length=100)


class TypeChallengeScoreArgs(TypeChallengeArgs):
    answers: list[str] = Field(default_factory=list, max_length=10, description="Chosen attack types (attack) or canonical defender species names (defend), in question order.")


_PARITY_DIR = Path(__file__).resolve().parents[1] / "engine" / "parity" / "poke-engine"
PARITY_HOW_TO_RUN = "python scripts/parity_poke_engine.py [--battles N] [--json]  (needs Node.js, the master AI's venv with poke-engine and the Hoard Link repository next to this one)"


def _engine_parity(s: Services, a: Empty) -> Any:
    """The summary the last run of scripts/parity_poke_engine.py left (REPORT.json next to REPORT.md); nothing here runs the test."""
    path = _PARITY_DIR / "REPORT.json"
    if not path.is_file():
        return {"available": False, "reason": "no report in this installation (the differential test lives in the source tree)", "how_to_run": PARITY_HOW_TO_RUN}
    data = json.loads(path.read_text(encoding="utf-8"))
    cases = int(data.get("cases") or 0)
    lock = _PARITY_DIR / "lock.json"
    return {"available": True, "report": "engine/parity/poke-engine/REPORT.md", "finished_at": data.get("finished_at"),
            "cases": cases, "matching": data.get("matching"), "divergent": data.get("divergent"),
            "match_rate": round(int(data.get("matching") or 0) / cases, 4) if cases else None, "families": data.get("families"),
            "divergences_by_kind": data.get("kinds"), "probe_errors": data.get("probe_errors"), "first_divergence": data.get("divergence"),
            "pinned": json.loads(lock.read_text(encoding="utf-8")) if lock.is_file() else None, "scope": data.get("scope"), "how_to_run": PARITY_HOW_TO_RUN}


def _team_analysis(s: Services, a: TeamAnalysisArgs) -> Any:
    return s.engine.call("team_analysis", a.model_dump(exclude_none=True))


class TrainersArgs(BaseModel):
    query: str = Field("", max_length=100)
    origin: Literal["", "own", "friend", "canon", "random"] = Field("", description="own = everything you made, the random trainers you rolled included.")
    game: str = Field("", max_length=12, description="Game card id, e.g. swsh, sv, gsc. Empty = all games.")
    region: str = Field("", max_length=30, description="Game region, e.g. Galar, Kanto, Hisui. Empty = all regions.")


class LeaguesArgs(BaseModel):
    origin: Literal["", "own", "friend", "canon"] = Field("", description="own = yours, friend = imported from a friend, canon = from the games.")


class Dialogue(BaseModel):
    intro: str = Field("", max_length=280)
    win: str = Field("", max_length=280)
    lose: str = Field("", max_length=280)
    last: str = Field("", max_length=280, description="Said when it sends its last Pokémon.")
    last_low: str = Field("", max_length=280, description="Said once when its last Pokémon is down to half its HP.")
    after: str = Field("", max_length=280, description="Shown on the result screen after the battle.")
    on_ko: str = Field("", max_length=280, description="Said when its Pokémon knocks out a foe.")
    on_faint: str = Field("", max_length=280, description="Said when one of its Pokémon faints.")
    on_super: str = Field("", max_length=280, description="Said when it lands a super-effective hit.")
    on_switch: str = Field("", max_length=280, description="Said when it switches Pokémon.")
    phase_when: Literal["", "half", "last"] = Field("", description="Change of tactics: half = when its team's HP falls to half; last = with its last Pokémon; '' = never.")
    phase_level: Literal["", "random", "easy", "normal", "hard", "expert", "master", "neural"] = Field("", description="AI level from then on ('' = the same).")
    phase_style: Literal["", "balanced", "aggressive", "defensive", "setup", "stall"] = Field("", description="AI style from then on ('' = the same).")
    phase: str = Field("", max_length=280, description="What it says when it changes tactics (shown with its Pokémon's face).")


class TrainerCreateArgs(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)
    paste: str = Field("", max_length=200_000, description="Optional team as Showdown export text; omit to choose Pokémon later.")
    team: Optional[list[dict[str, Any]]] = Field(None, description="Optional team as a list of sets; omit for an empty trainer.")
    format: str = Field("", max_length=120, description="Empty = the default of the settings (gen9nationaldexag: anything goes, Mega, Z and Terastal).")
    title: str = Field("", max_length=60, description="Trainer class or title shown under the name.")
    ai_level: Optional[Level] = None
    ai_style: Optional[Style] = None
    avatar: str = Field("", max_length=80, description="sd:<Showdown trainer sprite name> or file:<avatar file>.")
    dialogue: Optional[Dialogue] = None
    notes: str = Field("", max_length=4000)
    tags: list[str] = Field(default_factory=list, max_length=20)


class TrainerUpdateArgs(BaseModel):
    id: str = IdField
    name: Optional[str] = Field(None, max_length=60)
    paste: Optional[str] = Field(None, max_length=200_000)
    team: Optional[list[dict[str, Any]]] = None
    format: Optional[str] = Field(None, max_length=120)
    title: Optional[str] = Field(None, max_length=60)
    owner: Optional[str] = Field(None, max_length=60)
    ai_level: Optional[Level] = None
    ai_style: Optional[Style] = None
    avatar: Optional[str] = Field(None, max_length=80)
    dialogue: Optional[Dialogue] = None
    notes: Optional[str] = Field(None, max_length=4000)
    tags: Optional[list[str]] = Field(None, max_length=20)
    favorite: Optional[bool] = None


class TrainerRandomArgs(BaseModel):
    name: str = Field("", max_length=60)
    format: str = Field("", max_length=120)
    ai_level: Optional[Level] = None
    seed: Optional[str] = Field(None, max_length=60)


class DuplicateArgs(BaseModel):
    id: str = IdField
    name: str = Field("", max_length=60)


class DialogueWriteArgs(BaseModel):
    id: str = IdField
    personality: str = Field("", max_length=400)
    lang: Literal["es", "en"] = "en"


class CreditsArgs(BaseModel):
    species: str = Field("", max_length=60, description="A Pokémon: the artists of its walking sprite in the real-time arena.")
    sprite: str = Field("", max_length=64, description="A Showdown trainer sprite name (acerola, sd:acerola): its artist.")


class SpritesArgs(BaseModel):
    query: str = Field("", max_length=40)
    limit: int = Field(120, ge=1, le=1500)


class CanonArgs(BaseModel):
    query: str = Field("", max_length=60)
    region: Literal["", "Kanto", "Johto", "Hoenn"] = ""


class CanonInstallArgs(BaseModel):
    trainer_key: str = Field("", max_length=60, description="One in-game trainer (key from canon_list).")
    league_key: str = Field("", max_length=60, description="A whole league: its gyms, badges, Elite Four and champion.")
    lang: Literal["es", "en"] = Field("en", description="A league of the HeartGold/SoulSilver games: the language of the lines its trainers say.")


class HgssRomArgs(BaseModel):
    gym: str = Field("", max_length=40, description="One gym: its leader's key (falkner), city or name. Empty: all 16 (Johto and Kanto).")
    index: int = Field(0, ge=0, le=800, description="One cartridge trainer by its number (rom in character_get, or a gym trainer's in the gyms): exact sets, AI flags and lines.")


class StatPointsArgs(BaseModel):
    trainer_id: str = Field("", max_length=80, description="Read (and with save, change) this trainer's team.")
    team: Any = Field(None, description="Or a team as sets/JSON/paste.")
    paste: str = Field("", max_length=20000)
    format: str = Field("", max_length=120)
    points: dict[str, dict[str, int]] = Field(default_factory=dict, description="Slot (0-5) -> {hp, atk, def, spa, spd, spe} points; 66 in all, 32 per stat.")
    save: bool = Field(False, description="Store the new points on the trainer.")


class CharactersArgs(BaseModel):
    query: str = Field("", max_length=60, description="Name (English or Spanish), game or a Pokémon of the team.")
    gen: int = Field(0, ge=0, le=9, description="Only teams of this generation (0 = all).")
    game: str = Field("", max_length=12, description="Game card id (rb, y, gsc, rs, e, frlg, dp, pt, hgss, bw, b2w2, xy, oras, sm, usum, lgpe, swsh, bdsp, sv, za, stadium, stadium2) or a game code.")
    category: Literal["", "leaders", "elite", "champions", "trials", "rivals", "villains", "facilities", "tournaments", "others"] = ""


class CharacterKeyArg(BaseModel):
    key: str = Field(..., max_length=40, description="Character key from characters_list, e.g. lance.")


class CharacterInstallArgs(BaseModel):
    team_indices: Optional[list[int]] = Field(None, min_length=1, max_length=6, description="Choose six zero-based slots from character_get's variant sets; preserves the full facility pool.")
    key: str = Field(..., max_length=40, description="Character key from characters_list, e.g. lance.")
    variant: str = Field("", max_length=60, description="Team id from character_get (game and battle). Empty: the latest team.")
    sprite: str = Field("", max_length=60, description="Trainer sprite id from character_get (e.g. lance-gen2). Empty: the one of that game.")
    name: str = Field("", max_length=60, description="Trainer name. Empty: character, game and battle.")
    custom: bool = Field(False, description="An own team for the character: the chosen team as a start (or empty without variant), to edit freely.")
    ai_level: str = Field("", max_length=12)
    ai_style: str = Field("", max_length=12)
    lang: Literal["es", "en"] = "en"
    avatar: str = Field("", max_length=120, description="Instead of a sprite: file:<name>, a picture of your own (avatar_images; its official art after avatar_from_url or the app's picture dialog).")
    art: str = Field("", max_length=200, description="The official artwork that avatar is (its wiki file name), so the same choice gives back the same trainer.")


class OwnImagesArgs(BaseModel):
    query: str = Field("", max_length=80, description="A trainer's name, a kind (photo, art, drawing, sprite, pose, image) or a title.")
    kind: Literal["", "photo", "art", "image", "drawing", "sprite", "pose"] = ""
    limit: int = Field(120, ge=1, le=400)


class OfficialArtArgs(BaseModel):
    query: str = Field("", max_length=80, description="A character or trainer class: Lance, Cynthia, Ace Trainer…")
    page: str = Field("", max_length=120, description="One page of the wiki by title (one of the pages found), instead of the query.")
    limit: int = Field(40, ge=1, le=80)
    refresh: bool = Field(False, description="Ask the wiki again instead of the week-long cache.")


class AvatarUrlArgs(BaseModel):
    url: str = Field(..., min_length=8, max_length=1000, description="The picture's address (https://…).")
    trainer_id: str = Field("", max_length=80, description="Set it as this trainer's picture.")
    kind: Literal["image", "photo", "art"] = "image"
    credit: str = Field("", max_length=200, description="Whose picture it is (shown under the trainer's picture).")
    title: str = Field("", max_length=200)
    cut_background: bool = Field(False, description="Make a plain background transparent.")


class GymSaveArgs(BaseModel):
    id: str = Field("", max_length=80, description="Empty creates a gym.")
    name: Optional[str] = Field(None, max_length=60)
    city: Optional[str] = Field(None, max_length=60)
    type: Optional[str] = Field(None, max_length=20, description="Speciality type, e.g. Fire.")
    badge: Optional[str] = Field(None, max_length=60)
    badge_color: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = Field(None, max_length=2000)
    format: Optional[str] = Field(None, max_length=120)
    rules: Optional[list[str]] = Field(None, max_length=20)
    level_rules: Optional[dict[str, int]] = None
    leader_id: Optional[str] = Field(None, max_length=80)
    trainers: Optional[list[str]] = Field(None, max_length=20, description="Gym trainers fought before the leader, in order.")
    badge_image: Optional[str] = Field(None, max_length=200, description="Badge picture: shape:<hexagon|boulder|drop|bolt|leaf|flame|heart|star|flake|wing|gear|fist|eye|moon|scale|shell|rainbow|crown>, file:<from badge_image_set or badge_draw> or '' for the plain badge.")
    rt_arena: Optional[str] = Field(None, max_length=90, description="Where its real-time battles are fought: '' (the challenger picks), open, rocks or custom:<arena id>.")
    backdrop: Optional[str] = Field(None, max_length=120, description="Backdrop of its turn-based battles: a backdrop file name (bg-volcanocave.png, bg-icecave.jpg…), file:<picture> from backdrop_image_set, or '' for the usual one.")
    map: Optional[dict[str, Any]] = Field(None, description="The map walked to the leader: {w, h, tiles (w*h chars: . floor, # wall, ~ water, o boulder, * plant, = carpet, , grass, _ ice (you slide until something stops you), ^ v < > arrow tiles (they carry you that way), s switch (opens every door), d door), start: [x, y], leader: {x, y, facing}, trainers: [{id, x, y, facing, sight, turns (looks each way in turn)}], props: [{kind: center | shop | gym | gym_fire | gym_water | house | house_purple | bighouse | bighouse_green | torch | fountain | flowers | banner, x, y}] (solid buildings, or animated decoration: torch 1x1, fountain 2x2, flowers 1x1, banner 1x2 in the gym's type colour; top-left corner, up to 48), look: colors | pixel (pixel-art tiles)} (gym_map_generate makes one); {} removes it.")


class BadgeImageArgs(BaseModel):
    gym_id: str = Field("", max_length=80, description="Put the picture on this gym at once.")
    path: str = Field("", max_length=500, description="A picture on this computer to use as the badge.")
    data_base64: str = Field("", max_length=14_000_000, description="Or the picture itself, base64.")
    remove_background: bool = False


class BackdropImageArgs(BaseModel):
    gym_id: str = Field("", max_length=80, description="Put the picture on this gym at once.")
    path: str = Field("", max_length=500, description="A picture on this computer to use as the backdrop.")
    data_base64: str = Field("", max_length=14_000_000, description="Or the picture itself, base64.")


class BadgeDrawArgs(BaseModel):
    gym_id: str = Field("", max_length=80, description="The gym (its type and badge name fill the description in; the first picture goes on it).")
    description: str = Field("", max_length=300, description="What the badge looks like.")
    count: int = Field(2, ge=1, le=4)


class LeagueSaveArgs(BaseModel):
    id: str = Field("", max_length=80, description="Empty creates a league.")
    name: Optional[str] = Field(None, max_length=80)
    description: Optional[str] = Field(None, max_length=2000)
    format: Optional[str] = Field(None, max_length=120)
    rules: Optional[list[str]] = Field(None, max_length=20)
    level_rules: Optional[dict[str, int]] = None
    gyms: Optional[list[str]] = Field(None, max_length=40)
    elite_four: Optional[list[str]] = Field(None, max_length=10)
    champion_id: Optional[str] = Field(None, max_length=80)
    badges_required: Optional[int] = Field(None, ge=0, le=40)


class TrashArgs(BaseModel):
    kind: Literal["trainer", "gym", "league"]
    ids: list[str] = Field(..., min_length=1, max_length=500)
    action: Literal["trash", "restore", "purge"] = "trash"


class Seat(BaseModel):
    team_indices: Optional[list[int]] = Field(None, min_length=1, max_length=6, description="Six zero-based slots from trainer_get.team_pool for this battle only; does not edit the trainer.")
    trainer_id: str = Field("", max_length=80)
    paste: str = Field("", max_length=200_000)
    team: Optional[list[dict[str, Any]]] = None
    name: str = Field("", max_length=60)
    human: bool = Field(False, description="A person (or you with battle_choose) plays this seat.")
    ai_level: Optional[Level] = None
    ai_style: Optional[Style] = None
    ai_hidden: Optional[bool] = Field(None, description="The AI sees only what the battle shows of the other team (guessing the rest from usage statistics). Default: the ai_hidden_info setting.")


class LeisureCatalogArgs(BaseModel):
    section: Literal["all", "accessories", "decorations", "sprites", "sources", "effects"] = "all"
    query: str = Field("", max_length=100)
    offset: int = Field(0, ge=0)
    limit: int = Field(24, ge=0, description="Page size; 0 returns every matching entry.")


class ContestStartArgs(BaseModel):
    trainer_id: str = IdField
    pokemon: int = Field(0, ge=0, le=23)
    category: Literal["Cool", "Beautiful", "Cute", "Clever", "Tough"] = "Cool"
    rank: Literal["normal", "great", "ultra", "master"] = "normal"
    seed: str = Field("", max_length=100)
    condition: int = Field(0, ge=0, le=255, description="Condition for this category, used in presentation scoring.")


class ContestChooseArgs(BaseModel):
    id: str = IdField
    revision: int = Field(..., ge=0)
    accessories: Optional[list[str]] = Field(None, max_length=3)
    steps: Optional[list[int]] = Field(None, min_length=8, max_length=8)
    timing: Optional[list[int]] = Field(None, min_length=8, max_length=8)
    move: int = Field(0, ge=0, le=3)
    judge: int = Field(0, ge=0, le=2)


class BaseSaveArgs(BaseModel):
    id: str = Field("", max_length=80)
    name: str = Field(..., min_length=1, max_length=60)
    trainer_id: str = Field("", max_length=80)
    style: Literal["tree", "cave", "shrub"] = "tree"
    decorations: list[dict[str, Any]] = Field(default_factory=list, max_length=16)
    message: str = Field("", max_length=500)
    archived: bool = False


class BaseListArgs(BaseModel):
    archived: bool = False


class BaseImportArgs(BaseModel):
    payload: dict[str, Any]


class BaseBattleArgs(BaseModel):
    id: str = IdField
    trainer_id: str = IdField
    mode: Literal["classic", "realtime"] = "classic"


Mode = Literal["classic", "realtime"]
ModeField = Field("classic", description="classic = turns (Showdown's engine); realtime = Legends: Z-A rules (cooldowns, 2D arena; doubles formats put two Pokémon per trainer on it).")
TimeLimitField = Field(0, ge=0, le=1800, description="realtime: seconds before time is called (0 = the settings' value, 300).")
RtArena = Annotated[str, StringConstraints(pattern=r"^(open|rocks|custom:[A-Za-z0-9_]{1,80})$")]
RtArenaField = Field("rocks", description="realtime: the arena. rocks = 3-6 rocks from the seed (block walking and projectiles); open = no obstacles; custom:<id> = an arena from the arena designer (arenas_list).")


class TrainingArgs(BaseModel):
    trainer_id: str = Field(..., min_length=1, max_length=80, description="Your trainer (you play it).")
    pattern: Literal["still", "walk", "dodge", "fight"] = Field("still", description="The dummy: still, walk (in circles), dodge (rolls away from attacks) or fight (attacks like the easy AI).")
    dummy_id: str = Field("", max_length=80, description="A trainer whose team is the dummy (default: a Sudowoodo).")
    format: str = Field("", max_length=120)
    rt_arena: RtArena = Field("open", description="open, rocks or custom:<id>.")
    time_limit: int = Field(300, ge=30, le=1800)


class PvpOpenArgs(BaseModel):
    trainer_id: str = Field(..., min_length=1, max_length=80, description="Your trainer for the live battle (you play it).")
    mode: Literal["classic", "realtime"] = Field("classic", description="classic (turn by turn) or realtime.")
    format: str = Field("", max_length=120, description="Empty: the trainer's format.")
    level_rules: dict[str, int] = Field(default_factory=dict, description="{level: 50|100} equalizes both teams.")
    rt_arena: RtArena = Field("rocks", description="Real time: open, rocks or custom:<id>.")
    time_limit: int = Field(300, ge=30, le=1800, description="Real time: seconds.")
    listed: bool = Field(True, description="Show the room in your lobby to the friends who have your lobby address (pvp_lobby).")


class RoomArg(BaseModel):
    room: str = Field(..., min_length=1, max_length=40, description="The room id pvp_open returned.")


class FriendAddArgs(BaseModel):
    url: str = Field(..., min_length=10, max_length=400, description="The friend's lobby address: http(s)://host:port/lobby?c=CODE (their pvp_lobby).")
    name: str = Field("", max_length=40, description="How to call them (empty: their computer's address).")


class MassBossArgs(BaseModel):
    hp: float = Field(0, ge=0, le=200, description="Health multiplier of each giant (0 = worked out from the crowd).")
    size: float = Field(0, ge=0, le=5, description="Size multiplier (0 = automatic, 2-4).")
    power: float = Field(0, ge=0, le=5, description="Damage multiplier (0 = automatic).")


class MassTeamArgs(BaseModel):
    kind: Literal["dex", "top", "starters", "legendaries", "random", "species", "trainer"] = Field(
        "dex", description="dex: whole generations; top: the strongest (base stats) of each generation; starters; legendaries; random; species: the names in list; trainer: a trainer's team.")
    gens: list[int] = Field(default_factory=list, max_length=9, description="Generations 1-9 (dex, top, legendaries, random).")
    count: int = Field(0, ge=0, le=1100, description="top: how many of each generation; random: how many.")
    species: list[str] = Field(default_factory=list, max_length=1100, description="species kind: Pokémon names (formes too, e.g. Eternatus-Eternamax).")
    trainer_id: str = Field("", max_length=80, description="trainer: whose team.")
    name: str = Field("", max_length=40, description="The team's name (empty: from its generations or kind).")
    color: str = Field("", max_length=7, description="#rrggbb (empty: the team's default colour).")
    shiny_chance: Optional[float] = Field(None, ge=0, le=1, description="Chance of each Pokémon being shiny (1 = all).")
    fully_evolved: bool = Field(False, description="Only Pokémon that do not evolve further.")
    boss: Optional[MassBossArgs] = Field(None, description="boss mode, first team only: the giants' multipliers.")


class MassStartArgs(BaseModel):
    preset: str = Field("", max_length=40, description="A ready-made battle (mass_presets); then mode, floor and teams come from it.")
    again: str = Field("", max_length=60, description="Fight this mass battle again with another seed.")
    mode: Literal["ffa", "teams", "boss"] = Field("ffa", description="ffa: everybody against everybody; teams; boss: the first team (giants) against the rest.")
    teams: list[MassTeamArgs] = Field(default_factory=list, max_length=16, description="Who fights (ffa: groups whose Pokémon each fight alone).")
    level: int = Field(50, ge=0, le=100, description="Everyone at this level (0 = each set's own).")
    floor: Literal["grass", "sand", "ice", "cave", "indoor", "water", "pyre", "summit", "meteor", "champion", "castle"] = Field("grass", description="The field's ground.")
    time_limit: int = Field(0, ge=0, le=1800, description="Seconds (0 = 180, 240 with giants); then more standing wins.")
    title: str = Field("", max_length=120, description="Empty: from the preset or the teams.")
    seed: str = Field("", max_length=60, description="Same seed and teams = same battle.")


class MassIdArg(BaseModel):
    id: str = Field(..., min_length=5, max_length=60, description="A mass battle id (mass_list).")


class MassCheckArgs(BaseModel):
    id: str = Field(..., min_length=5, max_length=60, description="A mass battle id.")
    hash: str = Field(..., max_length=40, description="The fingerprint a screen's own run of the battle ended with.")


class MassPlayArgs(BaseModel):
    id: str = Field(..., min_length=5, max_length=60, description="A mass battle id.")
    unit: int = Field(..., ge=0, le=1099, description="The played Pokémon's place in the battle (its index in mass_get's spec, team after team).")
    inputs: list[list[int]] = Field(default_factory=list, max_length=60000,
                                    description="The person's log: rows [tick, mx, my, slot, ax, ay, roll] — direction in thousandths (-1000..1000), move slot 0-3 or -1, aim point in centimeters, roll 0/1; ticks are 1/30 s and never go back.")
    hash: str = Field("", max_length=40, description="The fingerprint the screen ended on (empty: not checked).")
    challenger: str = Field("", max_length=60, description="Who played (empty: the app's player name).")


class MassPlayIdArgs(BaseModel):
    id: str = Field(..., min_length=5, max_length=60, description="A mass battle id.")
    play_id: str = Field(..., min_length=5, max_length=60, description="A played run of it (mass_get's plays).")


class MassVideoArgs(BaseModel):
    id: str = Field(..., min_length=5, max_length=60, description="A mass battle id.")
    play_id: str = Field("", max_length=60, description="A played run of it (empty: the battle as the AI fought it).")
    speed: Literal["slow", "normal", "fast"] = Field("normal", description="slow: as it happened; normal: twice as fast; fast: four times.")
    size: Literal["720p", "1080p"] = "720p"
    aspect: Literal["landscape", "portrait"] = Field("landscape", description="landscape 16:9; portrait 9:16 for vertical social video. 1080p portrait is 1080x1920.")
    lang: Literal["", "es", "en"] = Field("", description="Language of the texts; empty = the app's.")
    lumiere: bool = Field(False, description="Also send the clip to Lumiere's Hoard, the family's video editor.")
    audio: Optional[AudioSettings] = Field(None, description="Mix levels 0..1 and music track; battle defaults to its saved mix.")


class FriendIdArg(BaseModel):
    id: str = Field(..., min_length=1, max_length=20, description="The friend's id from pvp_friends.")


class FriendsRoomsArgs(BaseModel):
    refresh: bool = Field(False, description="Ask every friend again now (otherwise answers up to 15 s old are reused).")


class RoomGetArgs(BaseModel):
    room: str = Field("", max_length=40, description="A room id; empty lists every open room.")


class SeasonArg(BaseModel):
    season: str = Field("", max_length=8, description="YYYY-MM, empty for this month, or all.")


class PollOpenArgs(BaseModel):
    kind: Literal["pokemon", "rule"] = Field(..., description="pokemon: a Pokémon the team must include; rule: Same Type Clause, Little Cup, Max Team Size = 3 or Item Clause = 1.")
    options: list[str] = Field(..., min_length=2, max_length=8)
    week: str = Field("", max_length=8, description="The ISO week (2026-W42); empty = this week.")
    question: str = Field("", max_length=140)


class PollIdArg(BaseModel):
    id: str = Field("", max_length=20, description="The vote; empty lists them all with each week's rule.")


class PollCloseArgs(BaseModel):
    id: str = Field(..., min_length=1, max_length=20)


class PollVoteArgs(BaseModel):
    id: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=1, max_length=40, description="Who votes (a second vote with the same name replaces the first).")
    option: str = Field(..., min_length=1, max_length=60)


class WeekArg(BaseModel):
    week: str = Field(..., min_length=8, max_length=8, description="The ISO week, like 2026-W42.")


class DayArg(BaseModel):
    day: str = Field("", max_length=10, description="Calendar day YYYY-MM-DD; empty means today on this server.")


class BattleStartArgs(BaseModel):
    p1: Seat
    p2: Seat
    lang: Literal["es", "en"] = Field("en", description="Language of new AI commentary; saved lines stay unchanged.")
    format: str = Field("", max_length=120, description="Empty: the first trainer's format.")
    rules: list[str] = Field(default_factory=list, max_length=20)
    level_rules: dict[str, int] = Field(default_factory=dict, description="{level: 50|100} equalizes every Pokémon at that level; {level_cap}, {level_min} cap or raise.")
    seed: Optional[str] = Field(None, max_length=60, description="Same seed and choices = same battle.")
    mode: Mode = ModeField
    time_limit: int = TimeLimitField
    rt_arena: Union[RtArena, dict[str, Any]] = Field("rocks", description="Real time: open, rocks, custom:<id>, or a saved arena snapshot {name, floor, rocks} for a rematch.")
    battle_id: str = Field("", max_length=80, description="A battle prepared for a game session: it starts there, keeping its address. A finished one of a session adds another battle to it.")


class RtFinishArgs(BaseModel):
    id: str = IdField
    inputs: list[list[Any]] = Field(default_factory=list, max_length=200_000, description="Input rows [tick, side, mx, my, move, roll, switch, focus, plus, mega]. Rules13 append [ctl,tgt,dynamax,zmove] in singles and doubles; rules3-12 doubles append [ctl,tgt]. Older rows may have seven columns.")
    tick: int = Field(0, ge=0, le=60 * 30 * 30)
    forfeit: Literal["", "p1", "p2"] = ""


class RtSaveArgs(BaseModel):
    id: str = IdField
    inputs: list[list[Any]] = Field(default_factory=list, max_length=200_000)
    tick: int = Field(0, ge=0, le=60 * 30 * 30)


class RtInspectArgs(BaseModel):
    id: str = IdField
    tick: int = Field(0, ge=0, description="Replay frame at 30 ticks/second; positions past the end clamp to the saved end.")


class RtCooldownArgs(BaseModel):
    trainer_id: str = Field("", max_length=80)
    paste: str = Field("", max_length=200_000)
    team: Optional[list[dict[str, Any]]] = None
    format: str = Field("", max_length=120)
    level_rules: dict[str, int] = Field(default_factory=dict)


class PracticeArgs(BaseModel):
    id: str = IdField
    turn: int = Field(..., ge=1, description="Rebuild to the start of this turn's move decision.")
    side: Literal["p1", "p2"] = "p1"
    lang: Literal["es", "en"] = Field("en", description="Language of new AI commentary.")


class ScoutEncounter(BaseModel):
    id: str = IdField
    rival_side: Literal["p1", "p2"]


class RivalScoutArgs(BaseModel):
    id: str = IdField
    rival_side: Literal["p1", "p2"] = "p2"
    encounters: list[ScoutEncounter] = Field(default_factory=list, description="Extra finished encounters and rival sides, for direct seats without trainer IDs.")
    size: int = Field(0, ge=0, le=6, description="0 keeps the rival's current team size (up to six and the format limit).")


class PracticeSuggestionsArgs(BaseModel):
    id: str = IdField
    side: Literal["p1", "p2"] = "p1"
    start_turn: int = Field(1, ge=1)
    turn_count: int = Field(10, ge=1, description="Analyse this many turn numbers; next_turn continues the replay.")
    min_gap: float = Field(0.35, ge=0, allow_inf_nan=False)


class ExerciseCreateArgs(BaseModel):
    battle_id: str = IdField
    turn: int = Field(..., ge=1)
    side: Literal["p1", "p2"] = "p1"
    title: str = Field("", max_length=200)
    goal: Literal["win", "survive"] = "win"
    target_turns: int = Field(0, ge=0, le=1000, description="Win: 0 means unlimited. Survive: at least one turn; winning early also passes.")


class ExerciseListArgs(BaseModel):
    archived: bool = False


class ExercisePackExportArgs(BaseModel):
    ids: list[str] = Field(..., min_length=1, description="Saved exercise IDs in the curator's chosen order; repeated IDs appear once.")
    title: str = Field("", max_length=200)
    theme: Literal["attrition", "openings", "doubles"] = Field("openings", description="Editorial theme chosen by the curator, not an automatic assessment.")


class ExerciseArchiveArgs(IdArg):
    archived: bool = True


class ExerciseStartArgs(IdArg):
    adaptive: bool = True
    ai_level: Literal["random", "easy", "normal", "hard", "expert", "master"] = "normal"
    lang: Literal["es", "en"] = Field("en", description="Language of new AI commentary.")


class BattleGetArgs(BaseModel):
    id: str = IdField
    since: int = Field(0, ge=0, description="Return log lines from this index (log_length of the previous answer).")


class ChooseArgs(BaseModel):
    id: str = IdField
    side: Literal["p1", "p2"] = "p1"
    choice: str = Field(..., min_length=1, max_length=200)
    since: int = Field(0, ge=0)


class ForfeitArgs(BaseModel):
    id: str = IdField
    side: Literal["p1", "p2"] = "p1"
    since: int = Field(0, ge=0)


class BattlesArgs(BaseModel):
    kind: str = Field("", max_length=20, description="play, watch, gym, league, series, tournament, cup, friend.")
    status: Literal["", "live", "running", "ended", "failed"] = ""
    trainer_id: str = Field("", max_length=80)
    limit: int = Field(30, ge=1, le=500)
    offset: int = Field(0, ge=0)


class ReplayStatisticsArgs(BaseModel):
    kind: str = Field("", max_length=40)
    mode: Literal["", "classic", "realtime"] = ""
    trainer_id: str = Field("", max_length=80, description="Only this trainer's side, or both sides when empty.")
    limit: int = Field(12, ge=0, description="Rows per frequency table; 0 returns all. Always scans every matching ended battle.")


class BattleSearchArgs(BaseModel):
    species: str = Field('', max_length=100, description='Species name or part of its canonical name, not a nickname.')
    move: str = Field('', max_length=100, description='English move name or canonical ID; searches actual uses, not team moves.')
    trainer: str = Field('', max_length=160, description='Part of the saved trainer name. Species and move must belong to this side.')
    format: str = Field('', max_length=100, description='Format ID or part of it, e.g. gen9doubles.')
    result: Literal['', 'p1', 'p2', 'tie', 'won', 'lost'] = Field('', description='p1/p2 winner, tie, or won/lost from the matching trainer perspective (requires trainer).')
    kind: str = Field('', max_length=20)
    mode: Literal['', 'classic', 'realtime'] = ''
    offset: int = Field(0, ge=0)
    limit: int = Field(20, ge=1, le=100)


class ChallengeArgs(BaseModel):
    kind: Literal["gym", "league", "facility"] = Field(..., description="facility = a win streak at a battle facility (target_id from facilities_list).")
    target_id: str = IdField
    challenger_id: str = IdField
    lang: Literal["es", "en"] = Field("en", description="Language of new AI commentary throughout this challenge.")
    auto: bool = Field(False, description="The AI plays the challenger too (the whole challenge runs by itself).")
    ignore_badges: bool = False
    format: str = Field("", max_length=120, description="Play every battle in this format instead of the gym's (e.g. gen9nationaldexag for a modern team against a gen 2 gym).")
    mode: Mode = ModeField
    level: int = Field(0, ge=0, le=100, description="Equalize every Pokémon of every battle at this level (50 or 100); 0 = the gym's own level rules (a facility: 50).")
    rt_arena: RtArena = RtArenaField
    stop_at: int = Field(0, ge=0, le=10_000, description="facility with auto: stop the streak after this many wins (0 = until it is lost).")
    walk_map: bool = Field(True, description="A gym with a map: walk it (challenge_get; challenge_next with the stage you meet). False = the battles one after another.")
    picks: list[int] = Field(default_factory=list, max_length=6,
                             description="Battle Hall, Arcade and Castle: the team indexes (from 0) of the Pokémon to bring (Hall 1, 2 in doubles; Arcade and Castle 3, 2 in multi); empty = the first ones.")
    partner: Union[str, int] = Field("", description="Multi challenges (hall4_multi, arcade4_multi, castle4_multi): the AI partner, a facility partner id (300-304, facilities_list partners; 300 by default) or one of your trainer ids.")


class ChallengeNextArgs(BaseModel):
    id: str = IdField
    stage: str = Field("", max_length=80, description="On a gym map: whom you met, a trainer id or leader (the leader once every trainer is beaten).")


class GymMapArgs(BaseModel):
    trainer_ids: list[str] = Field(default_factory=list, max_length=20, description="The gym's trainers, in order.")
    seed: str = Field("", max_length=40)
    puzzle: Literal["", "ice", "arrows", "switches"] = Field("", description="A puzzle of the games on the way: ice you slide on, arrow tiles that push you, or doors opened by a switch.")


class ChallengesArgs(BaseModel):
    status: Literal["", "active", "won", "lost", "abandoned"] = ""
    kind: Literal["", "gym", "league", "facility"] = ""


class FactoryPickArgs(BaseModel):
    id: str = IdField
    picks: list[int] = Field(..., min_length=1, max_length=6, description="Indexes (0-5) of the rentals to take, in battle order.")


class FactorySwapArgs(BaseModel):
    id: str = IdField
    give: int = Field(-1, ge=-1, le=5, description="Index of your rental to give away (-1 = keep the team).")
    take: int = Field(-1, ge=-1, le=5, description="Index of the beaten rival's Pokémon to take.")


class HallPickArgs(BaseModel):
    id: str = IdField
    cell: Union[int, Annotated[str, StringConstraints(min_length=1, max_length=20)]] = Field(
        ..., description="The next rival's type: its name in English or Spanish (Fire, fuego...) or its cell 0-16 on the board (rank 10 cells are closed).")


class ArcadeStopArgs(BaseModel):
    id: str = IdField
    panel: int = Field(-1, ge=-1, le=15, description="The panel (0-15, row by row) the cursor stopped on; -1 = stop at a random moment (or after frames).")
    frames: int = Field(-1, ge=-1, le=900, description="Stop after this many frames of motion (60 a second; at 900 it stops by itself); -1 = not used.")


class CastleArgs(BaseModel):
    id: str = IdField
    service: Literal["go", "skip", "heal_hp", "heal_pp", "heal_all", "heal_rank_up", "rent_berry", "rent_item", "rental_rank_up", "opp_check",
                     "opp_stats", "opp_moves", "info_rank_up", "opp_level_up", "opp_level_down"] = Field(
        ..., description="go = battle now; skip = 50 CP (from round 4, not before Darach); heal_* and rent_* act on your Pokémon (mon); opp_* on the rival's (mon); *_rank_up raise a rank.")
    mon: int = Field(-1, ge=-1, le=5, description="Heal and rental: your Pokémon (0-2). Scouting and level: the rival's Pokémon (0-2).")
    item: str = Field("", max_length=40, description="rent_berry / rent_item: the berry or item from frontier.berries / frontier.items.")


class ProgressArgs(BaseModel):
    trainer_id: str = IdField


class PalmaresArgs(BaseModel):
    trainer_id: str = Field(
        "",
        max_length=80,
        description="Whose palmarés ('' = the Pokéathlon guest of this app; a trainer id never merges guest medals).",
    )


class FacilitiesArgs(BaseModel):
    trainer_id: str = Field("", max_length=80, description="Records and open streak of this trainer (empty = everybody's).")


class BadgesArgs(BaseModel):
    trainer_id: str = Field("", max_length=80)
    gym_id: str = Field("", max_length=80)


class HallArgs(BaseModel):
    league_id: str = Field("", max_length=80)


class SeriesArgs(BaseModel):
    p1: Seat
    p2: Seat
    count: int = Field(0, ge=0, le=1000, description="0 = the default of the settings (20).")
    format: str = Field("", max_length=120)
    rules: list[str] = Field(default_factory=list, max_length=20)
    level_rules: dict[str, int] = Field(default_factory=dict)
    mode: Mode = ModeField
    time_limit: int = TimeLimitField
    rt_arena: RtArena = RtArenaField


class TournamentArgs(BaseModel):
    trainer_ids: list[str] = Field(..., min_length=2, max_length=64)
    kind: Literal["bracket", "league"] = "bracket"
    best_of: int = Field(1, ge=1, le=9)
    format: str = Field("", max_length=120)
    rules: list[str] = Field(default_factory=list, max_length=20)
    level_rules: dict[str, int] = Field(default_factory=dict)
    title: str = Field("", max_length=80)
    ai_level: Optional[Level] = Field(None, description="Same AI for everybody; empty = each trainer's own.")
    mode: Mode = ModeField
    time_limit: int = TimeLimitField
    rt_arena: RtArena = RtArenaField


class BenchmarkArgs(BaseModel):
    variant_ids: list[str] = Field(..., min_length=1, max_length=8, description="Saved candidates: at least two for trainer comparison, or one for a metagame sample. First is the reference.")
    rival_ids: list[str] = Field(default_factory=list, max_length=16, description="Saved rivals for trainer comparison (at least one). Unused for a metagame sample.")
    rival_source: Literal["trainers", "metagame"] = Field("trainers", description="trainers = existing A/B comparison; metagame = 100 distinct legal teams generated from usage and popular sets, not observed full rosters.")
    rival_ai_level: Literal["normal", "hard", "expert"] = Field("normal", description="Opponent AI for the generated metagame pool; expert is optional and slower.")
    sample_job_id: str = Field("", max_length=80, description="Reuse the exact pool of a completed metagame job with matching format, rules, levels and mode; no provider fetch. Empty seed reuses its seed.")
    reference_id: str = Field("", max_length=80, description="Which variant is the baseline for deltas (empty = first of variant_ids).")
    games: int = Field(1, ge=1, le=50, description="Battles per variant×rival with shared seeds.")
    format: str = Field("", max_length=120)
    rules: list[str] = Field(default_factory=list, max_length=20)
    level_rules: dict[str, int] = Field(default_factory=dict)
    seed: str = Field("", max_length=60, description="Master seed that builds the shared per-rival seeds.")
    ai_level: Optional[Level] = Field(None, description="Override saved candidates and, in trainer mode, saved rivals; empty = each trainer's own AI. Metagame opponents use rival_ai_level.")
    mode: Mode = ModeField
    time_limit: int = TimeLimitField
    rt_arena: RtArena = RtArenaField


class CupStartArgs(BaseModel):
    lang: Literal["es", "en"] = "en"
    trainer_ids: list[str] = Field(default_factory=list, max_length=64, description="The trainers you pick (may be empty with random_count).")
    random_count: int = Field(0, ge=0, le=64, description="Fill the cup up to this many trainers drawn at random from yours (0 = only the picked ones).")
    random_from: str = Field("", max_length=80, description="Only draw trainers whose name, title, tags or team match this text.")
    human_id: str = Field("", max_length=80, description="Your trainer: its matches wait for you to play them (cup_play) or simulate them (cup_simulate). Empty = the AI plays every match.")
    seeding: Literal["random", "chosen"] = Field("random", description="random = a shuffled draw; chosen = seeds in the order of trainer_ids (1 meets the last, the best seeds get the byes).")
    best_of: int = Field(1, ge=1, le=7, description="Games per match (odd).")
    format: str = Field("", max_length=120)
    rules: list[str] = Field(default_factory=list, max_length=20)
    level_rules: dict[str, int] = Field(default_factory=dict)
    title: str = Field("", max_length=80)
    ai_level: Optional[Level] = Field(None, description="Same AI for everybody; empty = each trainer's own.")
    mode: Mode = ModeField
    time_limit: int = TimeLimitField
    rt_arena: RtArena = RtArenaField
    pace: float = Field(1.5, ge=0, le=10, description="Least seconds between the AI's matches, so the bracket can be followed as it fills in.")


class CupsArgs(BaseModel):
    status: Literal["", "active", "done", "abandoned"] = ""


class CupMatchArgs(BaseModel):
    id: str = IdField
    round: int = Field(..., ge=0, le=6, description="0 = the first round.")
    match: int = Field(..., ge=0, le=63, description="0 = the top match of that round.")


class CupSimulateArgs(BaseModel):
    id: str = IdField
    round: Optional[int] = Field(None, ge=0, le=6, description="With match: that match. Without: your current match.")
    match: Optional[int] = Field(None, ge=0, le=63)


class ArenaSaveArgs(BaseModel):
    id: str = Field("", max_length=80, description="Empty creates an arena.")
    name: Optional[str] = Field(None, max_length=60)
    floor: Optional[Literal["grass", "sand", "ice", "cave", "indoor", "water", "pyre", "summit", "meteor", "champion", "castle"]] = Field(
        None, description="The ground; pyre, summit, meteor, champion and castle are places from the games with their own decor, ambience and audience.")
    rocks: Optional[list[dict[str, float]]] = Field(None, max_length=16, description="Up to 16 rocks {x, y, r} in metres on the 28 x 17 m field (r 0.4-3), off the spots at (5, 8.5) and (23, 8.5) where the Pokémon come in.")
    mirror: bool = Field(False, description="Also put each rock's left-right mirror image.")
    weather: Optional[Literal["", "sunnyday", "raindance", "snow", "fog"]] = Field(
        None, description="Arena ambience; empty keeps the floor's original look. Purely visual unless weather_rules is true.")
    weather_rules: Optional[bool] = Field(None, description="Apply the selected arena weather as starting combat weather (RT rules 12). Moves and abilities can replace it.")


class JobsArgs(BaseModel):
    kind: Literal["", "series", "tournament", "avatar", "badge"] = ""
    status: Literal["", "queued", "running", "done", "failed", "cancelled"] = ""


class OverworldImportArgs(BaseModel):
    path: str = Field(..., min_length=1, description="Local Z-A overworld ZIP or the 265x258 Delphox-line PNG sheet.")
    source: str = Field(..., min_length=1, description="Original resource page URL, retained with the sprites.")
    credit: str = Field(..., min_length=1, description="Artists and resource authors, displayed under the arena.")


class ExportArgs(BaseModel):
    kind: Literal["trainer", "gym", "league"]
    id: str = IdField
    fmt: Literal["file", "code", "page", "paste"] = "file"
    friend_mode: Literal["choose", "turns", "realtime"] = Field(
        "choose", description="Only for fmt=page: how the friend may fight. choose = they pick turn by turn or real time for each battle, "
        "turns = turn by turn only, realtime = real time only (the result code carries the replay, which the app checks on import).")
    weekly: bool = Field(False, description="Only for fmt=page: this week's challenge. Everyone who plays the page this week fights turn by turn "
                         "with the same seed and the same AI luck; the import checks it and the results rank in the week's leaderboard.")


class LeaderboardArgs(BaseModel):
    kind: Literal["", "gym", "trainer", "daily"] = ""
    target_id: str = Field("", max_length=80, description="A gym, trainer or daily challenge id, or empty for all.")
    week: str = Field("", max_length=12, description="Empty for every result, current for this week's challenge, or a week like 2026-W42.")


class ImportArgs(BaseModel):
    content: str = Field("", max_length=20_000_000, description="A share code, result code, .hoard* JSON, playable page HTML, Showdown team or pokepast.es link.")
    path: str = Field("", max_length=1000, description="Or a file on this computer to read.")
    name: str = Field("", max_length=60, description="Name for a plain team.")
    format: str = Field("", max_length=120)


class UnboundSaveArgs(BaseModel):
    path: str = Field("", max_length=1000, description="The save file on this computer (.sav or .srm of Pokémon Unbound 2.1).")
    data_base64: str = Field("", max_length=400_000, description="Or the save itself, base64.")
    name: str = Field("", max_length=60, description="The new trainer's name (default: the player's name in the save).")
    format: str = Field("", max_length=120, description="Default gen8customgame, as Unbound's Battle Frontier trainers.")


class AvatarPhotoArgs(BaseModel):
    path: str = Field(..., min_length=1, max_length=1000, description="A photo on this computer.")
    trainer_id: str = Field("", max_length=80, description="Set it as this trainer's avatar.")
    mode: Literal["pixel", "upload", "prospero"] = "pixel"
    remove_background: bool = True
    cut_background: bool = Field(False, description="upload: make a plain background transparent (the picture is otherwise kept as it is, up to 1024 px).")
    kind: Literal["", "photo", "art", "image"] = ""
    credit: str = Field("", max_length=200)


class AvatarDrawArgs(BaseModel):
    paths: list[str] = Field(default_factory=list, max_length=4, description="Up to 4 photos of the same person on this computer.")
    description: str = Field("", max_length=300, description="Who or what to draw (with or without photos): a name, a look, clothes.")
    trainer_id: str = Field("", max_length=80, description="Set the first result as this trainer's avatar.")
    count: int = Field(2, ge=1, le=4, description="How many pictures Prospero draws.")
    style: bool = Field(True, description="Send the art-style references too (avatar_style_get), so it is drawn in the games' style.")
    look: Literal["sprite", "art"] = Field("sprite", description="sprite: the trainer gets the 96 px pixel-art sprite; art: drawn as the games' official artwork, not pixelated, and the trainer gets the drawing (style references: only your own pictures).")


class SetsArgs(BaseModel):
    species: str = Field(..., min_length=1, max_length=60, description="As a person writes it, English or Spanish: 'Mega Delphox', "
                         "'Shaymin Forma Cielo', 'Raichu alola' work as well as Showdown's names.")
    format: str = Field("", max_length=120, description="Empty: the default format. Custom games use the generation's OU.")


class TeamPopularSetsArgs(BaseModel):
    species: list[Annotated[str, StringConstraints(min_length=1, max_length=60)]] = Field(
        ..., min_length=1, max_length=24,
        description="The Pokémon as a person writes them, English or Spanish: 'Mega Delphox', 'Dragonite', 'Shaymin Forma Cielo', "
                    "'Raichu alola', 'Alolan Raichu', 'Charizard Mega X'.")
    trainer_id: str = Field("", max_length=60, description="The team becomes this trainer's team (the open trainer in the app). "
                                                           "Empty: only build it.")
    format: str = Field("", max_length=120, description="Empty: the trainer's format, else the default one.")
    append: bool = Field(False, description="Add them to the trainer's team instead of replacing it.")
    save: bool = Field(True, description="With trainer_id: save the team. False: only show what it would be.")


class UsageArgs(BaseModel):
    format: str = Field("", max_length=120)
    limit: int = Field(30, ge=1, le=200)


class SampleTeamArgs(BaseModel):
    format: str = Field("", max_length=120)


class RefreshArg(BaseModel):
    refresh: bool = Field(False, description="Check poke-engine again (after installing it).")


class BattleAudioArgs(IdArg):
    audio: AudioSettings


class BattleVideoArgs(BaseModel):
    id: str = IdField
    speed: Literal["slow", "normal", "fast"] = Field("normal", description="Replay speed of the clip.")
    size: Literal["720p", "1080p"] = "720p"
    aspect: Literal["landscape", "portrait"] = Field("landscape", description="landscape 16:9; portrait 9:16 for vertical social video. 1080p portrait is 1080x1920.")
    lang: Literal["", "es", "en"] = Field("", description="Language of the battle texts; empty = the app's.")
    lumiere: bool = Field(False, description="Also send the clip to Lumiere's Hoard, the family's video editor.")
    audio: Optional[AudioSettings] = Field(None, description="Mix levels 0..1 and music track; battle defaults to its saved mix.")


class BattleExplainArgs(BaseModel):
    id: str = IdField
    side: Literal["", "p1", "p2"] = Field("", description="Only this side's decisions (and advice for it); empty = both.")
    turn: int = Field(0, ge=0, le=1000, description="Only this turn's decisions.")
    from_turn: int = Field(0, ge=0, le=1000, description="Every decision from this turn on.")
    advice: bool = Field(True, description="In a live battle, also what the expert AI would do now on the person's side.")
    limit: int = Field(6, ge=1, le=800, description="Without turn or from_turn: the last N decisions.")


class AvatarPosesArgs(BaseModel):
    trainer_id: str = Field("", max_length=80, description="The trainer whose current sprite gets the poses.")
    avatar: str = Field("", max_length=200, description="Or the sprite itself: file:<name> (your own sprites only).")
    poses: list[Literal["back", "win"]] = Field(default_factory=list, max_length=2, description="back (from behind), win (victory pose); empty = both.")
    count: int = Field(1, ge=1, le=4, description="Pictures per pose; the first is used, the rest are candidates.")
    style: bool = Field(True, description="Send the art-style references too (avatar_style_get).")


class AvatarPosesGetArgs(BaseModel):
    trainer_id: str = Field("", max_length=80)
    avatar: str = Field("", max_length=200, description="Or the sprite itself: file:<name>.")


class AvatarPoseSetArgs(BaseModel):
    avatar: str = Field(..., max_length=200, description="The sprite the pose belongs to: file:<name>.")
    pose: Literal["back", "win"]
    file: str = Field("", max_length=200, description="A picture in the avatars folder (file:<name>, e.g. another candidate); empty drops the pose.")


class AvatarStyleArgs(BaseModel):
    selected: Optional[list[str]] = Field(None, max_length=3, description="The exact active references, in order, from avatar_style_get. Empty uses none.")
    sprites: Optional[str] = Field(None, max_length=200, description="Showdown trainer sprite names, comma separated (up to 3); empty = none.")
    add_paths: list[str] = Field(default_factory=list, max_length=3, description="Pictures on this computer to add as style references.")
    remove: list[str] = Field(default_factory=list, max_length=20, description="Style pictures to remove (file names from avatar_style_get).")


class FxCacheArgs(BaseModel):
    prefetch: bool = Field(False, description="Download every picture the move animations use now (for battles without internet later).")


class PixelfxMapArgs(BaseModel):
    move: str = Field("", max_length=80, description="A move's name or id (\"Flamethrower\"): the effect it plays.")
    type: str = Field("", max_length=20, description="A type (\"Fire\"): its effects, by category and by shape (with category or shape, just that one).")
    category: Literal["", "Physical", "Special", "Status"] = ""
    shape: str = Field("", max_length=20, description="strike, dash, shot, beam, wave, cone, burst, drop, self or field.")
    status: str = Field("", max_length=10, description="A status (brn, par, psn, tox, frz, slp): its effect.")
    weather: str = Field("", max_length=20, description="A weather (raindance, sunnyday, sandstorm, snow, hail...): its looping effect.")
    terrain: str = Field("", max_length=20, description="A terrain (electricterrain, grassyterrain, mistyterrain, psychicterrain): its effect.")


class PixelfxEffectsArgs(BaseModel):
    category: str = Field("", max_length=20, description="One category (fire, water, ice, lightning, melee, status, weather, ui, critters...).")
    query: str = Field("", max_length=60, description="Words to find in an effect's id, name, description or tags (\"slash\", \"heal\").")
    limit: int = Field(0, ge=0, le=300, description="At most this many (0 = all).")


class PixelfxMovesArgs(BaseModel):
    type: str = Field("", max_length=20, description="Only moves of this type (\"Fire\").")
    source: Literal["", "pin", "move", "type"] = Field("", description="pin: chosen by hand; move: its own effect; type: its type's.")
    effect: str = Field("", max_length=60, description="Only moves that play this effect id.")
    query: str = Field("", max_length=60, description="Words of the move's name.")
    limit: int = Field(0, ge=0, le=1000, description="At most this many (0 = all).")


class PixelfxPinArgs(BaseModel):
    move: str = Field(..., min_length=1, max_length=80, description="The move (\"Tackle\", \"thunderbolt\").")
    effect: str = Field(..., min_length=3, max_length=60, description="The effect id from pixelfx_effects (\"melee/claw-swipe\").")
    tint: bool = Field(False, description="Recolour the effect with the move's type colours.")
    color: str = Field("", max_length=7, description="Recolour it around this colour instead (#rrggbb).")
    role: Literal["", "impact", "projectile", "beam", "area", "drop", "self"] = Field(
        "", description="Where it plays: on the target, along the shot, from the user towards the target, on the area, from the sky, on the user. Empty: the move's own.")


class PixelfxUnpinArgs(BaseModel):
    move: str = Field(..., min_length=1, max_length=80, description="The move whose pinned effect is dropped.")


class SettingsSetArgs(BaseModel):
    player_name: Optional[str] = Field(None, max_length=60)
    default_format: Optional[str] = Field(None, max_length=120)
    default_ai_level: Optional[Level] = None
    default_ai_style: Optional[Style] = None
    sprite_set: Optional[Literal["gen5", "gen5ani", "ani", "home", "dex", "champions", "za", "sv"]] = Field(None, description="champions, za and sv are the 3D-model sets (downloaded when chosen; other formes fall back to gen 5).")
    playback_ms: Optional[int] = Field(None, ge=0, le=5000)
    max_turns: Optional[int] = Field(None, ge=20, le=2000)
    node_path: Optional[str] = Field(None, max_length=500)
    sprite_downloads: Optional[bool] = None
    ai_hidden_info: Optional[bool] = Field(None, description="AIs see only what the battle has shown of the opponent's team.")
    expert_combinations: Optional[bool] = Field(None, description="Show completed expert doubles move pairs in battle logs and explanations.")
    music_source: Optional[Literal["showdown", "pokerogue"]] = Field(None, description="Battle music: showdown (trainer and rival themes) or pokerogue (its community's original tracks, CC BY-NC-SA 4.0: by gym type, Elite Four, champion).")
    pokerogue_audio: Optional[str] = Field(None, max_length=300, description="Where PokeRogue's battle tracks are downloaded from.")
    ai_banter: Optional[bool] = Field(None, description="AI trainers comment their moves in character as the battle goes (the family's language model writes the lines in the background; battle_get returns them as banter).")
    smogon_data: Optional[bool] = Field(None, description="Fetch popular sets and usage statistics from data.pkmn.cc when asked for.")
    sound_downloads: Optional[bool] = None
    prospero_prompt: Optional[str] = Field(None, max_length=1000)
    prospero_prompt_art: Optional[str] = Field(None, max_length=1000, description="The style line of drawings in the official artwork look (avatar_draw look=art).")
    prospero_style_sprites: Optional[str] = Field(None, max_length=200, description="Trainer sprites used as art-style references.")
    prospero_engine: Optional[Literal["", "auto", "qwen21", "flux", "sdxl"]] = Field(None, description="Image engine for drawn sprites; empty = Prospero's default.")
    series_default: Optional[int] = Field(None, ge=1, le=1000)
    default_mode: Optional[Mode] = None
    default_level: Optional[Literal[0, 50, 100]] = None
    rt_time_limit: Optional[int] = Field(None, ge=30, le=1800)
    rt_silver_special: Optional[bool] = Field(None, description="Enable Silver's optional extra attack for new real-time battles. Off by default; saved battles keep their rules.")
    pmd_sprites: Optional[bool] = None
    neural_ai_python: Optional[str] = Field(None, max_length=500, description="The python of an environment with PyTorch and metamon; empty turns the neural level off.")
    neural_ai_model: Optional[str] = Field(None, max_length=60, description="Pretrained policy (Kakuna by default).")
    neural_ai_gpu: Optional[str] = Field(None, max_length=2, description="GPU index as nvidia-smi numbers them; empty = the first.")
    neural_ai_port: Optional[int] = Field(None, ge=1024, le=65535)
    neural_ai_cache: Optional[str] = Field(None, max_length=500, description="Folder for the neural AI's model weights (absolute); empty = data/cache/neural.")
    pvp_port: Optional[int] = Field(None, ge=1024, le=65535, description="Port of the room server for live battles with friends (pvp_open).")
    pvp_public_url: Optional[str] = Field(None, max_length=300, description="Address friends outside your network reach the room server at (a tunnel, or your public IP with the port open); empty = local network links only.")


class NeuralArgs(BaseModel):
    action: Literal["status", "start", "stop"] = "status"
    wait: float = Field(0, ge=0, le=600, description="start: seconds to wait until it answers (the first start downloads the weights).")


def _seat(s: Seat) -> dict[str, Any]:
    return s.model_dump(exclude_none=True)


def _read_path(path: str, limit: int = 20 * 1024 * 1024) -> bytes:
    p = Path(path).expanduser()
    if not p.is_file():
        raise SilverError("not_found", f"File not found: {path}")
    if p.stat().st_size > limit:
        raise SilverError("too_large", "The file is too large.")
    return p.read_bytes()


def _unbound_save(s: Services, a: UnboundSaveArgs) -> Any:
    if a.path:
        data = _read_path(a.path, limit=1024 * 1024)
    elif a.data_base64:
        data = base64.b64decode(a.data_base64)
    else:
        raise SilverError("invalid", "Give path or data_base64.")
    return s.unbound_save_import(data, name=a.name, format_=a.format)


def _import(s: Services, a: ImportArgs) -> Any:
    content: Any = a.content
    if a.path:
        content = _read_path(a.path)
    if not content:
        raise SilverError("invalid", "Give content or path.")
    return s.import_any(content, name=a.name, format_=a.format)


def _badge_image_set(s: Services, a: BadgeImageArgs) -> Any:
    if a.path:
        data = Path(a.path).expanduser().read_bytes() if Path(a.path).expanduser().is_file() else b""
        if not data:
            raise SilverError("not_found", f"No picture at {a.path}")
    elif a.data_base64:
        data = base64.b64decode(a.data_base64)
    else:
        raise SilverError("invalid", "Give path or data_base64.")
    return s.badge_upload(data, gym_id=a.gym_id, remove_background=a.remove_background)


def _picture_bytes(path: str, data_base64: str) -> bytes:
    if path:
        data = Path(path).expanduser().read_bytes() if Path(path).expanduser().is_file() else b""
        if not data:
            raise SilverError("not_found", f"No picture at {path}")
        return data
    if data_base64:
        return base64.b64decode(data_base64)
    raise SilverError("invalid", "Give path or data_base64.")


def _backdrop_image_set(s: Services, a: BackdropImageArgs) -> Any:
    return s.backdrop_upload(_picture_bytes(a.path, a.data_base64), gym_id=a.gym_id)


def _canon_install(s: Services, a: CanonInstallArgs) -> Any:
    if a.league_key:
        return {"league": s.canon_install_league(a.league_key, a.lang)}
    if a.trainer_key:
        return {"trainer": s.canon_install_trainer(a.trainer_key)}
    raise SilverError("invalid", "Give trainer_key or league_key.")


R = ann(read_only=True)
W = ann()
WD = ann(draft_safe=True)
D = ann(destructive=True)

LINK_HEALTH = "silver_link_health"

TOOLS: list[Tool] = [
    Tool(LINK_HEALTH, _d("Check the HTTP tool connection. Comprobar la conexión HTTP de herramientas.",
                         synonyms="sonda HTTP, salud del enlace"),
         Empty, ann(read_only=True), lambda svc, args: {"ok": True, "app": "silver", "status": "ready"}),
    Tool("pmd_library_status", _d("Read installed PMD sprites and expression portraits: coverage, version and size. Retratos."),
         Empty, R, lambda s, a: {**s.pmd.library.status(), "portraits": s.pmd.portrait_library.status()}),
    Tool("leisure_catalog", _d("Browse RT move effects, sprites, accessories and decor by section/query/page. Efectos y sprites."), LeisureCatalogArgs, R, lambda s, a: s.leisure.catalog(**a.model_dump())),
    Tool("contests_list", _d("Saved contests and ribbons. Concursos guardados y cintas."), Empty, R, lambda s, a: {"contests": s.leisure.contests()}),
    Tool("contest_get", _d("Resume a contest: presentation, dance, acting, judging and results. Ver concurso."), IdArg, R, lambda s, a: s.leisure.contest_get(a.id)),
    Tool("contest_start", _d("Enter a Pokémon in a Silver Super Contest with three rounds. Empezar concurso."), ContestStartArgs, WD, lambda s, a: s.leisure.contest_start(**a.model_dump())),
    Tool("contest_choose", _d("Dress, dance or appeal to a judge in a saved contest. Jugar concurso."), ContestChooseArgs, W, lambda s, a: s.leisure.contest_choose(a.id, **a.model_dump(exclude={"id"}, exclude_none=True))),
    Tool("secret_bases_list", _d("List your secret bases or their recoverable archive. Listar bases secretas."), BaseListArgs, R, lambda s, a: {"bases": s.leisure.bases(a.archived)}),
    Tool("secret_base_get", _d("Read a secret base, its decorations, host and team. Ver base secreta."), IdArg, R, lambda s, a: s.leisure.base_get(a.id)),
    Tool("secret_base_save", _d("Build, decorate, archive or restore an 8×8 secret base. Decorar base secreta."), BaseSaveArgs, WD, lambda s, a: s.leisure.base_save(a.id, **a.model_dump(exclude={"id"}))),
    Tool("secret_base_export", _d("Export a base and its host team as portable JSON. Compartir base secreta."), IdArg, R, lambda s, a: s.leisure.base_export(a.id)),
    Tool("secret_base_import", _d("Import a shared secret base as a new local base. Importar base secreta."), BaseImportArgs, WD, lambda s, a: s.leisure.base_import(a.payload)),
    Tool("secret_base_battle", _d("Visit a secret base and battle its host with your trainer. Combatir en base secreta."), BaseBattleArgs, W, lambda s, a: s.leisure.base_battle(a.id, a.trainer_id, a.mode)),
    Tool("silver_overview", _d("Counts, live battles, running jobs, recent battles and active challenges. Resumen del simulador.",
                               synonyms="estado, inicio, pokémon, combates en curso"), Empty, R, lambda s, a: s.overview()),
    Tool("formats_list", _d("Showdown battle formats (all generations, singles and doubles). Formatos de combate.",
                            synonyms="reglas, ou, vgc, custom game, generación"), FormatsArgs, R, lambda s, a: s.formats(a.gen, a.query)),
    Tool("dex_search", _d("Search the Pokédex: Pokémon, moves, items, abilities or natures of a generation. Buscar en la Pokédex.",
                          synonyms="pokédex, movimientos, objetos, habilidades, naturalezas, aprende"), DexArgs, R,
         lambda s, a: {"results": s.dex_search(a.kind, a.query, a.gen, a.limit, a.species, a.format)}),
    Tool("species_info", _d("A Pokémon's types, base stats, abilities, evolutions and learnable moves. Ficha de Pokémon.",
                            synonyms="estadísticas base, tipos, evoluciones, movimientos que aprende"), SpeciesArgs, R, lambda s, a: s.species(a.name, a.gen, a.format)),
    Tool("damage_calc", _d("Damage of each move of one Pokémon against another: rolls, multi-hit, crits, KOs. Calculadora de daño.",
                           "Measured with the simulator's own formula of the format's generation: abilities (type-changing ones too), items, stat boosts, Tera, Mega Evolution, weather, terrain and screens count; weather and terrain left out = what the abilities set. Each move: per-strike rolls (39 in gen 1–2), multi-hit min–max (Skill Link, Loaded Dice, 2–5), crit range, OHKO chance.",
                           synonyms="calculadora, cuánto quita, rango de daño, ohko, 2hko, cálculo de daño"), DamageCalcArgs, R, _damage_calc),
    Tool("engine_parity_status", _d("Last differential test of the master AI's engine (poke-engine) against the simulator. Paridad del motor.",
                                    "Read-only: turns compared and matching, divergences by kind (order, damage, hit points, statuses, volatile statuses, boosts, side conditions), poke-engine panics, the pinned versions and how to run it again. Nothing is run here.",
                                    synonyms="paridad, prueba diferencial, poke-engine, IA maestra, divergencias"), Empty, R, _engine_parity),
    Tool("team_import", _d("Parse a team (Showdown text, packed or JSON) into sets and back to clean text. Leer equipo.",
                           synonyms="importar equipo, pokepaste, showdown"), TeamTextArgs, R, lambda s, a: s.import_team(a.text)),
    Tool("team_validate", _d("Check a team against a format's rules (Showdown's validator). Validar equipo.",
                             synonyms="legal, baneos, cláusulas, comprobar equipo"), ValidateArgs, R,
         lambda s, a: s.validate_team(a.format, a.team if a.team else a.paste, a.rules, a.level_rules)),
    Tool("team_random", _d("A random team from Showdown's random-battle sets. Equipo aleatorio.", synonyms="equipo al azar, random battle"),
         RandomTeamArgs, R, lambda s, a: s.random_team(a.format, a.seed)),
    Tool("team_analysis", _d("Analyse team type weaknesses, attacking coverage and unmodified Speed offline. Analizar equipo.",
                             "Read-only analysis of one to six sets, using the installed format's generation. Defence uses species types only; coverage compares ordinary damaging moves against single types. Fixed-damage, variable-type and special-effectiveness moves are listed separately. Speed includes level, EVs/IVs and nature, before items, abilities or battle effects. No legality check or win prediction; use team_validate or damage_calc for those questions.",
                             synonyms="debilidades compartidas, resistencias, inmunidades, cobertura, velocidad, sinergia"),
         TeamAnalysisArgs, R, _team_analysis, capped=False),
    Tool("type_challenge", _d("Generate a ten-round offline type matchup game. Reto local de tipos.",
                               "Generation 1–9, single/dual defensive types. goal=attack (default): choose the strongest of four attack types. goal=defend: choose which of four species receives the lowest type multiplier from the question's attack type. Exactly one best option. Reuse the returned specification to repeat. No abilities, items, STAB, power, weather or Tera; not actual damage. No saved records or remote resources."),
         TypeChallengeArgs, R, lambda s, a: s.engine.call("type_challenge", a.model_dump()), capped=False),
    Tool("type_challenge_score", _d("Score offline type-game answers and explain each multiplier. Evaluar reto de tipos.",
                                     "Regenerates the challenge from its specification and grades a prefix of up to ten answers: attack type names for goal=attack, canonical defender species names for goal=defend. Reports per-defensive-type factors, current/best streak and mistakes without saving a result. Not a damage calculator."),
         TypeChallengeScoreArgs, R, lambda s, a: s.engine.call("type_challenge_score", a.model_dump()), capped=False),
    Tool("trainers_list", _d("Trainers: name, title, team species, AI, avatar, record. Lista de entrenadores.",
                             "Returns every matching trainer without truncating rows or fields; filters by query, origin, game and region.",
                             synonyms="entrenadores, personajes, npc, equipos guardados"), TrainersArgs, R, lambda s, a: {"trainers": s.trainers_list(a.query, a.origin, game=a.game, region=a.region)}, capped=False),
    Tool("trainer_get", _d("One trainer with team details, Showdown text, recent battles and badges. Ver entrenador.",
                           synonyms="ficha, equipo completo"), IdArg, R, lambda s, a: s.trainer_get(a.id)),
    Tool("trainer_poster", _d("Export a trainer, team and earned badges as a PNG poster. Póster del entrenador.",
                              "Background job. Reuses existing portraits, sprites, badges and selected style-reference colours; no image model. Includes recorded artwork credits and provenance in the picture and PNG metadata.",
                              synonyms="tarjeta de entrenador, medallas, compartir PNG"), TrainerPosterArgs, W,
         lambda s, a: trainer_poster.create(s, a.id, lang=a.lang)),
    Tool("trainer_create", _d("Create a trainer with an optional team, AI, avatar and lines. Crear entrenador sin equipo o con él.",
                              synonyms="nuevo entrenador, importar equipo de personaje, npc"), TrainerCreateArgs, WD,
         lambda s, a: s.trainer_create(name=a.name, team=a.team, paste=a.paste, format_=a.format, title=a.title, ai_level=a.ai_level or "",
                                       ai_style=a.ai_style or "", avatar=a.avatar, dialogue=a.dialogue.model_dump() if a.dialogue else None,
                                       notes=a.notes, tags=a.tags)),
    Tool("trainer_update", _d("Change a trainer: name, team, format, AI, avatar, lines, notes, favourite. Editar entrenador.",
                              synonyms="cambiar equipo, renombrar"), TrainerUpdateArgs, WD,
         lambda s, a: s.trainer_update(a.id, {**a.model_dump(exclude_none=True, exclude={"id", "dialogue"}),
                                              # only the lines given change: the others (and the change of tactics) stay
                                              **({"dialogue": a.dialogue.model_dump(exclude_unset=True)} if a.dialogue else {})})),
    Tool("trainer_random", _d("Create a trainer with a random team and a random trainer sprite. Entrenador aleatorio.",
                              synonyms="npc al azar, rival aleatorio"), TrainerRandomArgs, WD,
         lambda s, a: s.trainer_random(name=a.name, format_=a.format, ai_level=a.ai_level or "", seed=a.seed)),
    Tool("trainer_duplicate", _d("Copy a trainer (team, AI, avatar, lines) under a new name. Duplicar entrenador.", synonyms="clonar"),
         DuplicateArgs, WD, lambda s, a: s.trainer_duplicate(a.id, a.name)),
    Tool("trainer_dialogue_write", _d("Write a trainer's battle lines with the family's language model. Escribir frases del entrenador.",
                                      "Uses Hoard Hub's model (the Sparks, Faustus or Ollama); saves intro, win, lose and last.",
                                      synonyms="diálogo, frases, personalidad"), DialogueWriteArgs, WD,
         lambda s, a: s.trainer_write_dialogue(a.id, personality=a.personality, lang=a.lang), 240.0),
    Tool("trainer_sprites_search", _d("Search Showdown's trainer sprites by name to use as avatars. Buscar sprite de entrenador.",
                                      synonyms="avatar, imagen de entrenador, red, cynthia"), SpritesArgs, R,
         lambda s, a: (lambda names, artists: {"sprites": names, "artists": {n: artists[n] for n in names if n in artists}})(
             s.trainer_sprites(a.query, a.limit), s.credits.trainers())),
    Tool("credits", _d("Who drew what: sources and licences, trainer sprite artists, walking sprite artists. Créditos.",
                       "With sprite, one trainer sprite's artist; with species, the SpriteCollab artists of that Pokémon; else everything.",
                       synonyms="autores, artistas, licencias, atribución, quién dibujó"), CreditsArgs, R,
         lambda s, a: s.credits_get(species=a.species, sprite=a.sprite), 60.0),
    Tool("canon_list", _d("In-game teams of leaders, Elite Four, champions and rivals (Crystal, FRLG, Emerald). Equipos de los juegos.",
                          "leagues also lists whole leagues of more games built from the characters' teams: kanto-rgb, johto-hgss, kanto-hgss, hoenn-oras, sinnoh-pt, unova-bw, unova-b2w2, kalos-xy, alola-sm, alola-usum (Elite Four and champion only), galar-sw, paldea-sv.",
                          synonyms="líderes de gimnasio, alto mando, campeón, rojo, red, plata, personajes, ligas oficiales"), CanonArgs, R,
         lambda s, a: s.canon_list(a.query, a.region)),
    Tool("canon_install", _d("Add an in-game trainer, or a whole league with gyms, badges, Elite Four and champion. Instalar liga.",
                             "johto-hgss and kanto-hgss (HeartGold/SoulSilver) also make each gym's real trainers from the cartridge (exact teams, AI "
                             "and lines, in the order you meet them) and a map of the gym; installing again completes a league made before.",
                             synonyms="importar personaje, liga kanto, liga johto, liga hoenn, liga sinnoh, liga teselia, liga kalos, liga alola, galar, paldea"), CanonInstallArgs, WD, _canon_install),
    Tool("stat_points", _d("Stat points as in Pokémon Champions (66, 32 per stat) for a team, and the stats they give. Puntos de stats.",
                           "Reads the points from the EVs (HOME's rule: 4 EVs the first, 8 each more) and writes them back as EVs.",
                           synonyms="ev, evs, puntos de entrenamiento, champions, repartir puntos, stats"), StatPointsArgs, WD,
         lambda s, a: s.stat_points(trainer_id=a.trainer_id, team=a.team, paste=a.paste, format_=a.format, points=a.points, save=a.save)),
    Tool("characters_list", _d("Characters of all generations (leaders, champions, rivals) with their game teams and sprites. Personajes.",
                               "Teams, levels, held items and bag items from Bulbapedia, one per game and battle (first battle, rematch, tournaments...).",
                               synonyms="lance, cintia, cynthia, rojo, azul, equipos por juego, revancha, sprites por juego"), CharactersArgs, R,
         lambda s, a: s.characters_list(a.query, a.gen, a.game, a.category)),
    Tool("character_get", _d("One character: every team it used game by game (levels, items, bag items) and its sprites. Ver personaje.",
                             "HeartGold/SoulSilver teams come from the cartridge's data: cartridge true, rom (the game's trainer number), ai_flags, ai "
                             "(level and style they mean), exact sets with nature and IVs, double for two-on-two teams.",
                             synonyms="equipos de lance, sprites de un personaje"), CharacterKeyArg, R, lambda s, a: s.character_get(a.key)),
    Tool("character_install", _d("Make a trainer from a character: one game team and one sprite, or an own team. Crear desde personaje.",
                                 "Same team and sprite twice gives back the trainer already made; custom always makes a new one. A HeartGold/SoulSilver "
                                 "team (cartridge) comes with the game's AI (from its flags, unless you give ai_level and ai_style) and its lines.",
                                 synonyms="añadir lance, equipo propio, elegir sprite, elegir equipo por juego"), CharacterInstallArgs, WD,
         lambda s, a: {"trainer": s.character_install(a.key, variant=a.variant, sprite=a.sprite, name=a.name, custom=a.custom,
                                                      ai_level=a.ai_level, ai_style=a.ai_style, lang=a.lang, avatar=a.avatar, art=a.art, team_indices=a.team_indices)}),
    Tool("hgss_rom_get", _d("HeartGold and SoulSilver cartridge data: gyms, trainers, AI rules and lines. Datos del cartucho.",
                            "Read only. From pret/pokeheartgold: the 16 gyms (rooms and trainers with class, team and the AI their flags mean), what "
                            "the AI flag bits are and how they become a Silver level and style, and with index that trainer's exact sets, flags and lines "
                            "in castellano and English. The 78 HGSS teams of the characters carry the same data (character_get).",
                            synonyms="cartucho, rom, hgss, oro heartgold, plata soulsilver, ia del juego, frases del juego, entrenadores de gimnasio"),
         HgssRomArgs, R, lambda s, a: hgss_rom.info(a.gym, a.index)),
    Tool("official_art_search", _d("Official artwork of a character or trainer class from the Pokémon Wiki, game by game. Arte oficial.",
                                   "Finds «<name> (game)» or «<name>» (else the wiki's search) and lists its tall full-body art: label (game), "
                                   "size, thumb, full (at most 1200 px tall) and url. The wiki's image server answers browsers only: the app's "
                                   "picture dialog fetches the one chosen; avatar_from_url tries from here.",
                                   synonyms="arte oficial, ilustración oficial, artwork, imagen oficial de lance, dibujo oficial"), OfficialArtArgs, R,
         lambda s, a: s.official_art_search(query=a.query, page=a.page, limit=a.limit, refresh=a.refresh), 60.0),
    Tool("avatar_images", _d("Your own pictures: uploaded, photos, official art you chose, drawn sprites and drawings, poses. Mis imágenes.",
                             "Each picture once (same bytes, one entry), newest first, with the trainers that use it.",
                             synonyms="tus imágenes, mis fotos, imágenes subidas, galería de avatares"), OwnImagesArgs, R,
         lambda s, a: s.avatar_images(query=a.query, kind=a.kind, limit=a.limit)),
    Tool("avatar_from_url", _d("A picture on the internet as a trainer's picture, as it is (up to 1024 px). Imagen desde enlace.",
                               "Some image servers answer browsers only (the Pokémon Wiki's): then the error says so and the app's picture "
                               "dialog, which fetches it in the page, is the way.",
                               synonyms="poner imagen de internet, foto desde url, enlace de imagen"), AvatarUrlArgs, WD,
         lambda s, a: s.avatar_from_url(a.url, trainer_id=a.trainer_id, kind=a.kind, credit=a.credit, title=a.title,
                                        cut_background=a.cut_background), 60.0),
    Tool("gyms_list", _d("Gyms with leader, type, badge and rules. Lista de gimnasios.", synonyms="gimnasios, medallas, líderes"),
         TrainersArgs, R, lambda s, a: {"gyms": s.gyms_list(a.query)}),
    Tool("gym_get", _d("One gym: leader, gym trainers, rules and who earned its badge. Ver gimnasio.", synonyms="medallas ganadas"),
         IdArg, R, lambda s, a: s.gym_get(a.id)),
    Tool("gym_save", _d("Create or change a gym: leader, gym trainers, badge, type, format and level rules. Crear gimnasio.",
                        synonyms="nuevo gimnasio, editar gimnasio, reglas de nivel"), GymSaveArgs, WD,
         lambda s, a: s.gym_save(a.id, **a.model_dump(exclude_none=True, exclude={"id"}))),
    Tool("badge_image_set", _d("Use a picture of your own as a gym badge (from a path or base64). Imagen de medalla.",
                                "Kept as a transparent PNG up to 256 px; travels with the gym in files and playable pages.",
                                synonyms="medalla, imagen de medalla, subir medalla"), BadgeImageArgs, WD, _badge_image_set),
    Tool("backdrop_image_set", _d("Use a picture of your own as the backdrop of a gym's turn-based battles (from a path or base64). Fondo propio.",
                                   "Kept as a PNG up to 800 px, small enough to travel with the gym in files and playable pages; returns the backdrop value for gym_save.",
                                   synonyms="fondo de combate, fondo propio, subir fondo"), BackdropImageArgs, WD, _backdrop_image_set),
    Tool("badge_draw", _d("Have Prospero's Hoard draw gym badges from a description (a job). Dibujar medalla.",
                          "Returns a job; its result lists the candidates (badge_image values for gym_save). Prospero must be running.",
                          synonyms="generar medalla, dibujar medalla, medalla con ia"), BadgeDrawArgs, WD,
         lambda s, a: s.badge_draw(description=a.description, gym_id=a.gym_id, count=a.count)),
    Tool("leagues_list", _d("Leagues with their gyms, Elite Four, champion and hall of fame. Ligas.", synonyms="liga pokémon, alto mando"),
         LeaguesArgs, R, lambda s, a: {"leagues": s.leagues_list(origin=a.origin)}),
    Tool("leagues_catalog", _d("Every league of the games (Kanto to Paldea), installed or not. Ligas de los juegos.",
                               "Installed ones carry their id and hall of fame; the rest have id \"\" and install with canon_install (league_key = key).",
                               synonyms="ligas oficiales, ligas de los juegos, liga kanto, liga paldea, alto mando de los juegos"),
         Empty, R, lambda s, a: {"leagues": s.leagues_catalog()}),
    Tool("league_get", _d("One league in detail. Ver liga.", synonyms="hall de la fama"), IdArg, R, lambda s, a: s.league_get(a.id)),
    Tool("league_save", _d("Create or change a league: gyms in order, Elite Four, champion, badges needed. Crear liga.",
                           synonyms="nueva liga, editar liga"), LeagueSaveArgs, WD,
         lambda s, a: s.league_save(a.id, **a.model_dump(exclude_none=True, exclude={"id"}))),
    Tool("trash", _d("Move trainers, gyms or leagues to the trash, restore them or delete them for good. Papelera.",
                     synonyms="borrar, eliminar, recuperar"), TrashArgs, D, lambda s, a: s.trash(a.kind, a.ids, a.action)),
    Tool("trash_list", _d("What is in the trash. Ver papelera.", synonyms="borrados"), Empty, R, lambda s, a: s.trash_list()),
    Tool("battle_start", _d("Start a battle: two seats (trainer or team; person or AI). Two AIs = a watched battle. Empezar combate.",
                            synonyms="combatir, pelea, simular combate, npc contra npc, jugar"), BattleStartArgs, W,
         lambda s, a: s.battle_start(p1=_seat(a.p1), p2=_seat(a.p2), format_=a.format, rules=a.rules, level_rules=a.level_rules, seed=a.seed,
                                     mode=a.mode, time_limit=a.time_limit, rt_arena=a.rt_arena, lang=a.lang, battle_id=a.battle_id), 180.0),
    Tool("battle_practice", _d("Play another move from a finished replay as a separate battle. Practicar otra jugada.",
                               "Requires a saved decision record (new played or individually watched turn-based battles). "
                               "The original and trainer records stay intact; the opponent uses revealed information.",
                               synonyms="practicar turno, repetir jugada, rama, entrenamiento"), PracticeArgs, W,
         lambda s, a: s.battle_practice(a.id, turn=a.turn, side=a.side, lang=a.lang), 120.0),
    Tool("practice_suggestions", _d("Find replay decisions worth practising using a hidden-information trainer. Posiciones sugeridas.",
         "Read-only, incremental turn pages. Scores are trainer heuristics, not winning probabilities or proof of a mistake. "
         "Save a chosen turn with exercise_create or play with battle_practice; discard by ignoring it.", synonyms="analizar repetición, entrenamiento, alternativas"),
         PracticeSuggestionsArgs, R, lambda s, a: s.practice_suggestions(a.id, side=a.side, start_turn=a.start_turn, turn_count=a.turn_count, min_gap=a.min_gap), 600.0),
    Tool("exercises_list", _d("Saved replay exercises with goals, attempts and difficulty suggestions. Ejercicios.", synonyms="entrenar, biblioteca ejercicios"),
         ExerciseListArgs, R, lambda s, a: s.training.list(a.archived)),
    Tool("exercise_create", _d("Save a replay position and goal as an independent exercise. Guardar ejercicio.", synonyms="practicar, compartir posición"),
         ExerciseCreateArgs, W, lambda s, a: s.training.create(a.battle_id, turn=a.turn, side=a.side, title=a.title, goal=a.goal, target_turns=a.target_turns), 120.0),
    Tool("exercise_get", _d("Exercise goal, attempts and explained difficulty recommendation. Ver ejercicio.", synonyms="objetivo, progreso entrenamiento"),
         IdArg, R, lambda s, a: s.training.get(a.id)),
    Tool("exercise_start", _d("Start a separate practice attempt with adaptive or chosen difficulty. Practicar ejercicio.", synonyms="intentar, entrenamiento adaptativo"),
         ExerciseStartArgs, W, lambda s, a: s.training.start(a.id, adaptive=a.adaptive, ai_level=a.ai_level, lang=a.lang), 120.0),
    Tool("exercise_export", _d("Export a portable exercise as text and a .silverexercise file. Compartir ejercicio.", synonyms="enviar posición, exportar entrenamiento"),
         IdArg, W, lambda s, a: s.training.export(a.id)),
    Tool("exercise_pack_export", _d("Export selected exercises as one themed .silverexercise pack. Paquete de ejercicios.",
         "Choose attrition, openings or doubles as an editorial label; no automated tactical classification. "
         "Import text or upload the file through import: all positions are reconstructed before an atomic save. "
         "The receiver needs no source replay; individual exercises remain compatible. No attempts or future choices are shared.",
         synonyms="desgaste, salidas, colocación en dobles, compartir entrenamiento"),
         ExercisePackExportArgs, W, lambda s, a: s.training.export_pack(a.ids, title=a.title, theme=a.theme), capped=False),
    Tool("exercise_archive", _d("Archive or restore a saved exercise without removing its attempts. Archivar ejercicio.", synonyms="restaurar entrenamiento"),
         ExerciseArchiveArgs, W, lambda s, a: s.training.archive(a.id, a.archived)),
    Tool("battle_compare", _d("Compare a practice battle with its original: winner, turns and team results. Comparar práctica.",
                              synonyms="comparar resultado, original y práctica"), IdArg, R, lambda s, a: s.battle_compare(a.id)),
    Tool("battle_abilities", _d("Read revealed ability activations in a battle, with Pokémon and turn or tick. Habilidades activadas.",
         "Uses the same public activation messages as the side banners. Real time reconstructs saved inputs up to the saved tick; "
         "equipped passive abilities and unsupported effects are not proof of activation.", synonyms="popup habilidad, comprobar habilidades"),
         IdArg, R, lambda s, a: s.battle_abilities(a.id), 600.0),
    Tool("battle_audio_set", _d("Save a battle's music and mix for viewing and video export. Música y volumen del combate."),
         BattleAudioArgs, W, lambda s, a: s.battle_audio_set(a.id, a.audio.model_dump())),
    Tool("battle_get", _d("A battle: protocol log (from since), pending choices of person seats, result. Ver combate.",
                          synonyms="estado del combate, log, repetición"), BattleGetArgs, R, lambda s, a: s.battle_get(a.id, since=a.since)),
    Tool("rival_scout", _d("Draft a rival's rematch team from public observations of finished encounters. Explorar revancha.",
         "Returns a background job: job_get contains public species and source battles, type-coverage reasons and a legal popular-set draft. "
         "Both trainer IDs identify a rivalry across seat changes; direct seats use explicitly selected encounter sides. "
         "Legacy records without public evidence remain partial or empty. Does not save trainers, start battles or predict wins; "
         "edit the draft, then explicitly trainer_update or battle_start. Deleted history is not retained.",
         synonyms="rival adaptativo, memoria rival, reconstruir equipo, exploración"), RivalScoutArgs, W,
         lambda s, a: s.rival_scout(a.id, a.rival_side, encounters=[x.model_dump() for x in a.encounters], size=a.size)),
    Tool("battle_choose", _d("Send a person seat's choice: 'move 1', 'move 2 terastallize', 'switch 3', 'team 123456'. Elegir.",
                             synonyms="atacar, cambiar pokémon, movimiento"), ChooseArgs, W,
         lambda s, a: s.battle_choose(a.id, a.side, a.choice, since=a.since), 120.0),
    Tool("battle_cancel", _d("Cancel an unfinished battle without a result. Cancelar combate.", synonyms="detener combate, cancelar partida"), IdArg, W,
         lambda s, a: s.battle_cancel(a.id)),
    Tool("battle_forfeit", _d("Give up a live battle for one side. Rendirse.", synonyms="abandonar combate"), ForfeitArgs, W,
         lambda s, a: s.battle_forfeit(a.id, a.side, since=a.since)),
    Tool("pvp_open", _d("Open a room for a live battle with a friend on another computer. Combate en directo con un amigo.",
                        "Returns links (local network and pvp_public_url) for the friend: they open it in a browser, bring a team and join; "
                        "then pvp_start. Turn by turn the app runs the battle and each side sees only its own view; in real time both "
                        "screens run in lockstep through the room. The room server listens on pvp_port.",
                        synonyms="pvp, jugar con un amigo, en línea, online, sala, partida en directo, multijugador"), PvpOpenArgs, W,
         lambda s, a: s.pvp.open(trainer_id=a.trainer_id, mode=a.mode, format_=a.format, level_rules=a.level_rules, rt_arena=a.rt_arena,
                                 time_limit=a.time_limit, listed=a.listed)),
    Tool("pvp_get", _d("A live-battle room: status (waiting, ready, live, ended), the friend and their team, links. Sala en directo.",
                       synonyms="estado de la sala, ¿se ha unido?"), RoomGetArgs, R,
         lambda s, a: s.pvp.get(a.room) if a.room else {"rooms": s.pvp.list()}),
    Tool("pvp_start", _d("Start the live battle of a room once the friend joined. Empezar combate en directo.",
                         "Open the returned battle in the app (#/combate/<id>) to play your side."), RoomArg, W, lambda s, a: s.pvp.start(a.room), 120.0),
    Tool("pvp_close", _d("Close a live-battle room (its link stops working). Cerrar sala.", synonyms="cancelar sala"), RoomArg, W,
         lambda s, a: s.pvp.close(a.room)),
    Tool("pvp_lobby", _d("Your lobby address: one link listing your open rooms to join or watch. Mi vestíbulo.",
                         "Give it once to the friends who should see your rooms without being sent each link; they add it with pvp_friend_add "
                         "(or just open it in a browser). It answers while the room server runs (it starts with a room).",
                         synonyms="vestíbulo, lobby, salas abiertas, matchmaking, buscar rival, emparejamiento"), Empty, R,
         lambda s, a: s.pvp.lobby_links()),
    Tool("pvp_lobby_new_code", _d("Change your lobby code: the old lobby address stops working. Cambiar código del vestíbulo."), Empty, W,
         lambda s, a: s.pvp.lobby_new_code()),
    Tool("pvp_friends", _d("Your friends' open rooms from their lobbies: join or watch. Salas de mis amigos.",
                           "Each friend's lobby is asked (3 s each); offline means their computer is off or they have no room open.",
                           synonyms="salas de amigos, buscar partida, emparejamiento, espectador, mirar combate, matchmaking"), FriendsRoomsArgs, R,
         lambda s, a: s.pvp.friends_rooms(refresh=a.refresh)),
    Tool("pvp_friend_add", _d("Add a friend's lobby address so their open rooms show up here. Añadir amigo.",
                              "They also show in the Hub's Today view.",
                              synonyms="añadir vestíbulo de un amigo"), FriendAddArgs, W, lambda s, a: s.pvp.friend_add(a.name, a.url)),
    Tool("pvp_friend_remove", _d("Forget a friend's lobby address. Quitar amigo."), FriendIdArg, W, lambda s, a: s.pvp.friend_remove(a.id)),
    Tool("mass_presets", _d("Ready-made mass battles (whole Pokédex, starters, generations, giants). Batallas campales listas."),
         Empty, R, lambda s, a: {"presets": s.mass.presets()}),
    Tool("mass_start", _d("Run a mass battle: dozens to hundreds of Pokémon, each with its own AI. Batalla campal.",
                          "Modes: ffa (battle royale, last one standing), teams (armies, generations), boss (giants against a crowd). Who fights: "
                          "generations, the strongest of each, starters, legendaries, random, names or a trainer's team; sets come from what each "
                          "Pokémon learns. Up to 1100 Pokémon (the whole National Dex). Watch it at #/campal/<id>.",
                          synonyms="battle royale, todos contra todos, por equipos, ejércitos, jefe gigante, muchos contra uno, simulador de batallas épicas"),
         MassStartArgs, W,
         lambda s, a: s.mass.start(preset=a.preset, again=a.again, mode=a.mode, teams=[t.model_dump() for t in a.teams], level=a.level,
                                   floor=a.floor, time_limit=a.time_limit, title=a.title, seed=a.seed), 240.0),
    Tool("mass_get", _d("A mass battle: its spec, result, ranking and best Pokémon. Ver batalla campal."), MassIdArg, R, lambda s, a: s.mass.get(a.id)),
    Tool("mass_list", _d("Mass battles already fought, newest first. Batallas campales."), Empty, R, lambda s, a: {"battles": s.mass.list()}),
    Tool("mass_delete", _d("Delete a mass battle. Borrar batalla campal."), MassIdArg, W, lambda s, a: s.mass.delete(a.id)),
    Tool("mass_check", _d("Compare a screen's run of a mass battle with the engine's. Comprobar batalla campal."),
         MassCheckArgs, R, lambda s, a: s.mass.check(a.id, a.hash)),
    Tool("mass_play", _d("Record a mass battle played as one of its Pokémon, from the input log. Jugar la batalla campal.",
                         "The engine replays the log (with hash: it must end on it) and keeps the result with the battle: place, KOs, damage, "
                         "whether the team won. A person plays from the battle's page (#/campal/<id>, Jugar) with WASD or a stick, 1-4 to fire at the "
                         "mouse or the nearest foe and Space to roll.",
                         synonyms="controlar un pokémon, jugar como, partida jugada, mando en la batalla campal"),
         MassPlayArgs, W, lambda s, a: s.mass.play(a.id, unit=a.unit, inputs=a.inputs, hash_=a.hash, challenger=a.challenger, source="app"), 240.0),
    Tool("mass_play_get", _d("A played run of a mass battle with its input log, to watch it again. Ver partida jugada."),
         MassPlayIdArgs, R, lambda s, a: s.mass.play_get(a.id, a.play_id)),
    Tool("mass_play_delete", _d("Delete a played run of a mass battle. Borrar partida jugada."),
         MassPlayIdArgs, W, lambda s, a: s.mass.play_delete(a.id, a.play_id)),
    Tool("mass_export", _d("A playable page with a mass battle inside, for a friend to watch or play. Página de batalla campal.",
                           "One HTML file in the exports folder; the friend opens it in any browser, plays one Pokémon and sends back a "
                           "SILVERMASS1- code, which import replays and records as a played run.",
                           synonyms="mandar batalla campal a un amigo, compartir batalla campal"),
         MassIdArg, W, lambda s, a: s.mass.export_page(a.id)),
    Tool("mass_video", _d("Record a mass battle, or a played run of it, as a video clip with its sound (a job). Vídeo campal.",
                          "MP4 in the exports folder (job_get gives its url and path); aspect=portrait makes a 9:16 clip; the camera follows the action; lumiere=true hands it to the video editor.",
                          synonyms="grabar batalla campal, vídeo del battle royale"),
         MassVideoArgs, WD, lambda s, a: s.mass.video(a.id, play_id=a.play_id, speed=a.speed, size=a.size, lang=a.lang, lumiere=a.lumiere, aspect=a.aspect,
             **({"audio": a.audio.model_dump()} if a.audio is not None else {})), 60.0),
    Tool("friends_league", _d("The friends' league: points from the results friends bring back, by season. Liga de amigos.",
                              "Per friend and gym or trainer the best result counts: full win 3 (+1 replay-checked), each battle won 1, the week's challenge +1.",
                              synonyms="clasificación de amigos, temporada, puntos, ranking"), SeasonArg, R, lambda s, a: s.friends.league(a.season)),
    Tool("friends_league_export", _d("Export the friends' league as a page to send and publish it on the family bus. Publicar liga.",
                                     synonyms="compartir clasificación, hub"), SeasonArg, W, lambda s, a: s.friends.league_export(a.season)),
    Tool("poll_open", _d("Open a vote for the rule of the week's challenge: friends vote from a link. Votación de la semana.",
                         "Options are Pokémon (the team must include the winner) or rules; poll_close makes the winner that week's rule.",
                         synonyms="votar, pokémon de la semana, regla de la semana, encuesta"), PollOpenArgs, W,
         lambda s, a: s.friends.poll_open(kind=a.kind, options=a.options, week=a.week, question=a.question)),
    Tool("poll_get", _d("A vote with its tallies and link, or every vote and the rule of each week. Ver votación.",
                        synonyms="resultados de la votación"), PollIdArg, R, lambda s, a: s.friends.poll_get(a.id)),
    Tool("poll_vote", _d("Add a friend's vote that came another way (a message). Añadir voto.", synonyms="votar por alguien"), PollVoteArgs, W,
         lambda s, a: s.friends.vote(a.id, name=a.name, option=a.option, host=True)),
    Tool("poll_close", _d("Close a vote: the winner becomes the rule of that week's challenge. Cerrar votación.",
                          synonyms="terminar votación"), PollCloseArgs, W,
         lambda s, a: s.friends.poll_close(a.id)),
    Tool("week_rule_clear", _d("Remove the voted rule of a week's challenge. Quitar regla de la semana.", synonyms="sin regla"), WeekArg, W,
         lambda s, a: s.friends.clear_week_rule(a.week)),
    Tool("daily_challenge", _d("View a date's seven-battle rental challenge and local results. Reto diario.",
                               "Six rentals, choose three, seven shared-seed Factory rivals at level 50. Does not create trainers, gyms or a league.",
                               synonyms="desafío del día, alquiler, siete victorias, calendario"), DayArg, R, lambda s, a: s.daily.info(a.day), capped=False),
    Tool("daily_challenge_export", _d("Export a daily rental challenge as one playable HTML page. Compartir reto diario.",
                                      "The result code imports through the normal import tool; every battle is replayed before the existing local board counts it.",
                                      synonyms="reto del día, página jugable, código de resultado"), DayArg, W, lambda s, a: s.daily.export(a.day)),
    Tool("training_start", _d("Real-time training against a dummy that never faints: try cooldowns, reach, rolls and combos. Entrenamiento.",
                              "The dummy stands still, walks, dodges or fights back (pattern); a knockout heals it. Open the returned battle in the app "
                              "(#/combate/<id>) to play; the screen shows damage per second. Nothing counts for records, progress or medals.",
                              synonyms="muñeco, practicar tiempo real, entrenar, dps"), TrainingArgs, W,
         lambda s, a: s.training_start(trainer_id=a.trainer_id, pattern=a.pattern, dummy_id=a.dummy_id, format_=a.format, arena=a.rt_arena,
                                       time_limit=a.time_limit)),
    Tool("battle_rt_finish", _d("End a real-time battle: the app replays its inputs and stores the result. Terminar combate en tiempo real.",
                                "Used by the battle screen; a forfeit stops the replay at `tick`.", synonyms="tiempo real, resultado, rendirse"),
         RtFinishArgs, W, lambda s, a: s.rt_finish(a.id, inputs=a.inputs, tick=a.tick, forfeit=a.forfeit), 600.0),
    Tool("battle_rt_save", _d("Keep the inputs of a live real-time battle so a reload resumes it. Guardar combate en tiempo real.",
                              synonyms="tiempo real, guardar partida"), RtSaveArgs, W, lambda s, a: s.rt_save(a.id, inputs=a.inputs, tick=a.tick)),
    Tool("battle_rt_inspect", _d("Inspect a finished real-time replay at one frame. Examinar una repetición de tiempo real.",
                                "Returns the public battle view and a paused replay link. Read-only; no records or progress change.",
                                synonyms="repetición, inspeccionar, tiempo real, instante, fotograma"),
         RtInspectArgs, R, lambda s, a: s.rt_inspect(a.id, a.tick), 120.0, capped=False),
    Tool("rt_cooldowns", _d("A team's moves in real time: Z-A cooldown or one derived from PP, Speed-adjusted, wind-up. Recargas.",
                            synonyms="tiempo real, PP, enfriamiento, recarga, leyendas z-a"), RtCooldownArgs, R,
         lambda s, a: s.rt_cooldowns(trainer_id=a.trainer_id, team=a.team, paste=a.paste, format_=a.format, level_rules=a.level_rules), 60.0),
    Tool("rt_rules", _d("How the real-time mode works (Legends: Z-A rules) and what it does not cover. Reglas del tiempo real.",
                        synonyms="tiempo real, leyendas z-a, reglas, controles"), Empty, R, lambda s, a: s.rt_rules()),
    Tool("battles_list", _d("Battles: live, watched, gym, league, series, tournament, from friends. Historial de combates.",
                            synonyms="historial, repeticiones"), BattlesArgs, R,
         lambda s, a: {"battles": s.battles_list(a.kind, a.status, a.trainer_id, a.limit, a.offset)}),
    Tool("battles_search", _d("Find saved replay events by species, move, trainer, format and result. Buscar repeticiones.",
                              "AND filters refer to the same actor. Matches include turn or tick/seconds for paused replay links. "
                              "won/lost require a trainer name; p1/p2 refer to the winning side. Reads every ended battle, "
                              "then paginates results. Reports missing replays and ambiguous RT events; never executes or edits a battle. "
                              "RT log times are rounded: tick points just before that moment. Each battle returns matches and match_count.",
                              synonyms="historial, buscar combate, especie, movimiento, turno"), BattleSearchArgs, R,
         lambda s, a: battle_search.search(s.store, s.battle_card, **a.model_dump())),
    Tool("battle_journal", _d("Export a printable newspaper from a finished battle's saved summary and log. Periódico del combate.",
                              "Writes portable HTML in exports. Reports native damage units, shared MVP ties and incomplete logs. "
                              "Reads saved summary/log only; no simulation, images or model. Open url with ?download=false to print.",
                              synonyms="imprimir repetición, periódico, MVP, daño, guardar PDF"), BattleJournalArgs, W,
         lambda s, a: battle_journal.export(s, a.id, a.lang)),
    Tool("battles_delete", _d("Delete finished battles and their logs. Borrar combates.", synonyms="limpiar historial"), IdsArg, D,
         lambda s, a: s.battles_delete(a.ids)),
    Tool("replay_statistics", _d("Move uses, participating species and openings from saved replays. Estadísticas de repeticiones.",
                                 synonyms="movimientos, especies, aperturas, historial"), ReplayStatisticsArgs, R,
         lambda s, a: replay_statistics.get(s.store, **a.model_dump())),
    Tool("challenge_start", _d("Challenge a gym or a league with a trainer (you play, or the AI with auto). Retar gimnasio.",
                               synonyms="reto, medalla, alto mando, desafío"), ChallengeArgs, W,
         lambda s, a: s.run_start(kind=a.kind, target_id=a.target_id, challenger_id=a.challenger_id, auto=a.auto, ignore_badges=a.ignore_badges,
                                  format_override=a.format, mode=a.mode, level=a.level, rt_arena=a.rt_arena, stop_at=a.stop_at,
                                  walk_map=a.walk_map, picks=a.picks or None, partner=str(a.partner or "")[:80], lang=a.lang), 180.0),
    Tool("challenge_next", _d("Start the next battle of an active challenge. Siguiente combate del reto.",
                              "On a gym map give stage: the trainer you met (or leader).", synonyms="continuar reto"),
         ChallengeNextArgs, W, lambda s, a: s.run_next(a.id, a.stage), 180.0),
    Tool("challenge_get", _d("One challenge with its stages; on a gym map also the map, the people and who is beaten. Ver reto.",
                             synonyms="recorrido del gimnasio, mapa del reto"), IdArg, R, lambda s, a: s.run_get(a.id)),
    Tool("gym_map_generate", _d("An automatic gym map for these trainers: walls, a winding way, the leader at the top. Generar mapa.",
                                "gym_save map= stores it (edit it first if you like).", synonyms="mapa del gimnasio, plano"),
         GymMapArgs, R, lambda s, a: {"map": gymmap.generate(a.trainer_ids, a.seed or None, a.puzzle)}),
    Tool("challenge_abandon", _d("Give up an active challenge. Abandonar reto.", synonyms="rendirse"), IdArg, W, lambda s, a: s.run_abandon(a.id)),
    Tool("facilities_list", _d("Battle facilities (Tower, Factory, Hall, Arcade, Castle, Subway, Maison, Tree) and records. Instalaciones.",
                               "challenge_start kind=facility target_id=<id> starts a streak: one rival after another at level 50, 3 Pokémon each (4 in doubles) picked at team preview, the facility's bosses on their battle (Palmer 21/49, Thorton 21/49, Ingo and Emmet 21/49, the Chatelaines 20/50, Red and Blue 20/50, Anabel 35/70, Leon every 10). challenge_next starts the next battle; a loss ends the streak. "
                               "hall4, arcade4 and castle4 are the HeartGold/SoulSilver Battle Hall, Arcade and Castle with the game's own rules (frontier_get, frontier_hall_pick, frontier_arcade_stop, frontier_castle; Argenta 50/170, Dahlia 21/49, Darach 21/49, singles only); _double and _multi are their doubles and multi challenges (multi: you and an AI partner against two trainers). They report frontier, frontier_mode, modes, picks, bp and, in multi, partners.",
                               synonyms="torre batalla, metro batalla, batalla chatelet, árbol batalla, rachas, frente batalla, sala batalla, ruleta batalla, castillo batalla"), FacilitiesArgs, R,
         lambda s, a: s.facilities_list(a.trainer_id)),
    Tool("factory_pick", _d("Battle Factory: take 3 of the 6 rental Pokémon and start the round. Elegir alquiler.",
                            "challenges_list / challenge_start show them in factory.rentals (phase pick). The next battle starts at once.",
                            synonyms="fábrica batalla, pokémon de alquiler"), FactoryPickArgs, W, lambda s, a: s.factory_pick(a.id, a.picks), 180.0),
    Tool("factory_swap", _d("Battle Factory: after a win, swap one rental for one of the beaten rival's, or keep. Cambiar alquiler.",
                            "factory.offer has the rival's Pokémon (phase swap); give/take are indexes, -1/-1 keeps the team. The next battle starts at once.",
                            synonyms="cambio, intercambio de alquiler"), FactorySwapArgs, W, lambda s, a: s.factory_swap(a.id, a.give, a.take), 180.0),
    Tool("frontier_get", _d("Battle Hall/Arcade/Castle streak: board, roulette, CP and services, party, rival. Estado del Frente Batalla.",
                            "frontier.phase says what it waits for: type (frontier_hall_pick), board (frontier_arcade_stop), castle (frontier_castle), battle (the current stage's battle_id), over. "
                            "Hall: board = 17 type cells with rank 0-10, level = the party level. Arcade: board.panels = 16 event ids, colours, start cursor, frames_per_step, jumps (random motion), odds; event = the last one applied. "
                            "Castle: cp, ranks (heal 1-3, rental 1-3, info 1-2), services with costs, berries/items on offer, party HP/PP, scout = what is known of the rival. "
                            "mode = single, double or multi; in multi, partner (name, AI, its Pokémon) and rival.pair (the second rival trainer); a multi side's Pokémon go yours, the partner's, yours... in battle.",
                            synonyms="sala batalla, ruleta batalla, castillo batalla, frente batalla, puntos de castillo, pc, dobles, múltiple, compañero"), IdArg, R, lambda s, a: s.frontier_get(a.id)),
    Tool("frontier_hall_pick", _d("Battle Hall: pick the next rival's type on the board and start that battle. Elegir tipo en la Sala Batalla.",
                                  "The rival is a Pokémon of that type at the level of the game's formula (your level, that type's rank, how many types you have ranked); a win ranks the type up. Argenta comes on battles 50 and 170 whatever you pick.",
                                  synonyms="sala batalla, tabla de tipos, rango, argenta"), HallPickArgs, W, lambda s, a: s.frontier_hall_pick(a.id, a.cell), 180.0),
    Tool("frontier_arcade_stop", _d("Battle Arcade: stop the roulette; its event applies to the next battle, which starts. Parar la ruleta.",
                                    "Give panel (where the cursor stopped on the screen), frames, or nothing (a random moment). Some events skip the battle (it counts as won) or pay Battle Points.",
                                    synonyms="ruleta batalla, ruleta, delila, dahlia, evento"), ArcadeStopArgs, W,
         lambda s, a: s.frontier_arcade_stop(a.id, a.panel, a.frames), 180.0),
    Tool("frontier_castle", _d("Battle Castle: spend CP between battles (heal, rent, scout, levels, ranks), skip or go. Castillo Batalla.",
                               "Costs as in the game: heal HP 10 (rank 1), PP 8 (rank 2), all 12 (rank 3); berries 2-5 and items 5-20 (rental rank); check a rival 1, its summary 2, its moves 5 (info rank 2); its level +5 for 1 CP (+7 CP if you win) or -5 for 15; ranks 50-150; skip 50. A refused service charges nothing.",
                               synonyms="castillo batalla, puntos de castillo, pc, kokuran, darach, curar, alquilar, espiar"), CastleArgs, W,
         lambda s, a: s.frontier_castle(a.id, a.service, a.mon, a.item), 180.0),
    Tool("progress_get", _d("A trainer's progress: record, streaks, MVPs, achievements and Pokédex of used and beaten. Progreso.",
                            "Worked out from its battles, challenges, facility streaks, badges and hall of fame: wins/losses by kind, current and best streak, KOs, per-species KOs (MVP), 22 achievements (unlocked or not), and the species it used, saw and knocked out.",
                            synonyms="estadísticas, logros, récords, pokédex, mvp, racha"), ProgressArgs, R, lambda s, a: s.progress_get(a.trainer_id)),
    Tool("progress_list", _d("Every own trainer ranked by wins, with best streak, facility record and achievements. Clasificación.",
                             synonyms="ranking, clasificación, mejores entrenadores"), Empty, R, lambda s, a: s.progress_list()),
    Tool("palmares_get", _d("Unified palmarés: gym badges, Pokéathlon medals, Frontier Brain emblems and Progress achievements. Palmarés.",
                            "Empty trainer_id = the Pokéathlon guest (guest medals only; emblems from every facility run; no Progress). "
                            "A trainer id never merges guest medals; Frontier emblems are filtered by challenger before dedup so two trainers "
                            "who beat the same Brain both keep theirs. Gym badges for a trainer are that person's; for the guest, every badge case.",
                            synonyms="palmarés, medallas pokeathlon, emblemas frontera, logros, estuche"),
         PalmaresArgs, R, lambda s, a: s.palmares_get(a.trainer_id)),
    Tool("challenges_list", _d("Gym and league challenges and facility streaks with their stages and results. Retos.", synonyms="progreso, retos activos"),
         ChallengesArgs, R, lambda s, a: {"challenges": s.runs_list(a.status, a.kind)}),
    Tool("badges_list", _d("Badges earned (here or by friends through result codes). Medallas.", synonyms="medallas, estuche"),
         BadgesArgs, R, lambda s, a: {"badges": s.badges_list(a.trainer_id, a.gym_id)}),
    Tool("hall_of_fame", _d("League champions with their teams. Hall de la fama.", synonyms="campeones"), HallArgs, R,
         lambda s, a: {"hall": s.hall_list(a.league_id)}),
    Tool("series_start", _d("Play the same two AI trainers N times: win rate, average turns, MVPs (a job). Serie de combates.",
                            synonyms="simular muchas veces, probabilidad de ganar, estadísticas"), SeriesArgs, W,
         lambda s, a: s.series_start(p1=_seat(a.p1), p2=_seat(a.p2), count=a.count, format_=a.format, rules=a.rules, level_rules=a.level_rules,
                                     mode=a.mode, time_limit=a.time_limit, rt_arena=a.rt_arena)),
    Tool("tournament_start", _d("A tournament between trainers played by the AI: bracket or league table (a job). Torneo.",
                                synonyms="copa, eliminatoria, liguilla, todos contra todos"), TournamentArgs, W,
         lambda s, a: s.tournament_start(trainer_ids=a.trainer_ids, kind=a.kind, best_of=a.best_of, format_=a.format, rules=a.rules,
                                         level_rules=a.level_rules, title=a.title, ai_level=a.ai_level or "", mode=a.mode, time_limit=a.time_limit,
                                         rt_arena=a.rt_arena)),
    Tool("benchmark_start", _d("Compare teams against saved rivals or 100 generated metagame teams; shared seeds and a job. Comparar equipos.",
                               "Shows wins/losses/ties per rival, win-rate delta against the reference, and which variants improved or worsened. "
                               "Metagame mode accepts one candidate, freezes its usage/set corpus and exact opponent pool, and ranks three threats "
                               "by actual engine-summary KOs and damage with roster appearances. May return an explicitly incomplete sample. "
                               "Does not write the hall of fame or competitive records. Reuse a saved sample with sample_job_id.",
                               synonyms="banco de pruebas, comparar variantes, mismos rivales, metajuego, cien equipos"), BenchmarkArgs, W,
         lambda s, a: s.benchmarks.start(variant_ids=a.variant_ids, rival_ids=a.rival_ids, reference_id=a.reference_id, games=a.games,
                                         format_=a.format, rules=a.rules, level_rules=a.level_rules, seed=a.seed, ai_level=a.ai_level or "",
                                         mode=a.mode, time_limit=a.time_limit, rt_arena=a.rt_arena,
                                         rival_source=a.rival_source, rival_ai_level=a.rival_ai_level, sample_job_id=a.sample_job_id)),
    Tool("cup_start", _d("A knockout cup with a live bracket: pick trainers or draw them at random, and play your matches. Copa.",
                         "The AI plays every match that is not yours in the background, one after another (pace seconds apart), so "
                         "cup_get shows the bracket filling in. With human_id your matches wait for cup_play (turns or real time) or "
                         "cup_simulate. tournament_start stays for a quick AI-only bracket or a league table.",
                         synonyms="torneo con cuadro, eliminatoria, cuadro de torneo, copa aleatoria, jugar un torneo"), CupStartArgs, W,
         lambda s, a: s.cups.create(trainer_ids=a.trainer_ids, random_count=a.random_count, random_from=a.random_from, human_id=a.human_id,
                                    seeding=a.seeding, best_of=a.best_of, format_=a.format, rules=a.rules, level_rules=a.level_rules,
                                    mode=a.mode, time_limit=a.time_limit, rt_arena=a.rt_arena, ai_level=a.ai_level or "", title=a.title,
                                    pace=a.pace, lang=a.lang)),
    Tool("cup_get", _d("One cup: its bracket round by round, scores, games to replay, your next match and the champion. Ver copa.",
                       synonyms="cuadro, bracket, cómo va la copa"), IdArg, R, lambda s, a: s.cups.get(a.id)),
    Tool("cups_list", _d("Cups, playing or over, with their champions. Copas.", synonyms="torneos, copas jugadas"), CupsArgs, R,
         lambda s, a: {"cups": s.cups.list(a.status)}),
    Tool("cup_play", _d("Start (or resume) your next game in a cup: returns the battle to play. Jugar mi combate de la copa.",
                        synonyms="mi partido, jugar la copa"), IdArg, W, lambda s, a: s.cups.play(a.id)),
    Tool("cup_simulate", _d("Let the AI play a cup match now: yours (no round/match) or the one given. Simular combate de la copa.",
                            synonyms="simular mi partido, que juegue la IA"), CupSimulateArgs, W,
         lambda s, a: s.cups.simulate_mine(a.id) if a.round is None or a.match is None else s.cups.simulate_match(a.id, a.round, a.match)),
    Tool("cup_watch", _d("Watch one of the AI's ready cup matches as a battle instead of in the background. Ver en directo.",
                         synonyms="ver combate de la copa"), CupMatchArgs, W, lambda s, a: s.cups.watch(a.id, a.round, a.match)),
    Tool("cup_continue", _d("Let the AI play on the cup's ready matches (after a restart, or to resume). Seguir la copa.",
                            synonyms="continuar copa, reanudar"), IdArg, W, lambda s, a: {**s.cups.advance(a.id), "cup": s.cups.get(a.id)}),
    Tool("cup_abandon", _d("Stop a cup where it is. Abandonar copa.", synonyms="cancelar copa"), IdArg, W, lambda s, a: s.cups.abandon(a.id)),
    Tool("cups_delete", _d("Delete cups and the battles they stored. Borrar copas.", synonyms="limpiar copas"), IdsArg, D,
         lambda s, a: s.cups.delete(a.ids)),
    Tool("arenas_list", _d("Arenas drawn in the arena designer for real-time battles, with the gyms that use them. Arenas.",
                           synonyms="arenas propias, campos de combate, escenarios"), Empty, R, lambda s, a: {"arenas": s.arenas.list()}),
    Tool("arena_get", _d("One arena: its rocks, floor and the gyms that fight on it. Ver arena.", synonyms="arena"), IdArg, R,
         lambda s, a: s.arenas.get(a.id)),
    Tool("arena_save", _d("Create or change a real-time arena: floor, rocks and optional weather. Diseñar arena y clima.",
                          "Battles use it with rt_arena=custom:<id>; gym_save rt_arena puts a gym on it. A battle keeps the arena "
                          "it was played on, so later edits never change a replay. Weather is visual by default; weather_rules "
                          "enables its existing combat effects as starting weather, until replaced or the battle ends.", synonyms="editor de arenas, crear arena, poner rocas, clima, lluvia, nieve, niebla, sol"),
         ArenaSaveArgs, WD, lambda s, a: s.arenas.save(a.id, name=a.name, floor=a.floor, rocks=a.rocks, mirror=a.mirror,
                                                   weather=a.weather, weather_rules=a.weather_rules)),
    Tool("arenas_delete", _d("Delete arenas; gyms on them go back to the challenger's choice. Borrar arenas.", synonyms="quitar arena"),
         IdsArg, D, lambda s, a: s.arenas.delete(a.ids)),
    Tool("jobs_list", _d("Series, tournaments and sprite drawings, running or finished. Trabajos.", synonyms="progreso, cola"),
         JobsArgs, R, lambda s, a: {"jobs": s.jobs_list(a.kind, a.status)}),
    Tool("job_get", _d("One job with its result (series stats, tournament bracket or table) and battles. Resultado.",
                       synonyms="resultado del torneo, estadísticas de la serie"), IdArg, R, lambda s, a: s.job_get(a.id)),
    Tool("job_cancel", _d("Stop a running job. Cancelar trabajo.", synonyms="parar"), IdArg, W, lambda s, a: s.job_cancel(a.id)),
    Tool("jobs_delete", _d("Delete finished jobs and their battles. Borrar trabajos.", synonyms="limpiar"), IdsArg, D, lambda s, a: s.jobs_delete(a.ids)),
    Tool("overworld_import", _d("Import directional sprite sheets with source and artist credits. Importar sprites overworld."),
         OverworldImportArgs, W, lambda s, a: s.overworld.import_(a.path, source=a.source, credit=a.credit)),
    Tool("overworld_list", _d("Imported directional sprite sheets and their sources. Ver sprites overworld."),
         Empty, R, lambda s, a: s.overworld.list()),
    Tool("export", _d("Export a trainer, gym or league: file, share code, playable HTML page or Showdown text. Enviar a un amigo.",
                      "page = one HTML file a friend opens in any browser to fight it (friend_mode: choose, turns or realtime); it gives them a result code to send back.",
                      synonyms="compartir, enviar entrenador, código, html jugable"), ExportArgs, R,
         lambda s, a: s.export(a.kind, a.id, fmt=a.fmt, friend_mode=a.friend_mode, weekly=a.weekly)),
    Tool("leaderboard", _d("Friends' results from playable pages ranked per gym or trainer, and the week's challenge. Clasificación.",
                           "Best result of each friend: a full win first, then checked by replaying, then the furthest battle, the fewest turns and the most HP "
                           "left. week=current gives this week's challenge (pages exported with weekly=true: same seed and AI luck for everyone).",
                           synonyms="ranking de amigos, reto de la semana, reto semanal, clasificación, quién ganó"), LeaderboardArgs, R,
         lambda s, a: s.leaderboard(a.kind, a.target_id, a.week)),
    Tool("leaderboard_remove", _d("Take results off the friends' leaderboard (their battles and badges stay). Quitar de la clasificación.",
                                  "ids from leaderboard entries (an entry's ids are all the attempts of that friend).", synonyms="borrar resultado de amigo"),
         IdsArg, D, lambda s, a: s.leaderboard_remove(a.ids)),
    Tool("pokepaste_export", _d("Publish a trainer's team on pokepast.es and give its link (public). Enlace de pokepaste.",
                                 "Anyone with the link can read the team; import takes pokepast.es links back.",
                                 synonyms="pokepaste, enlace del equipo, compartir equipo por enlace"), IdArg, WD,
         lambda s, a: s.pokepaste_export(a.id), 60.0),
    Tool("import", _d("Import a share code, result code, .hoard* file, playable page, Showdown team or pokepast.es link. Importar.",
                      "Result codes from friends record their badge or win here. If the sender included Showdown text, the reply has "
                      "team_paste and team_format; use trainer_create to save that team when requested.", synonyms="código de amigo, resultado, cargar"),
         ImportArgs, WD, _import),
    Tool("unbound_save_import", _d("A Pokémon Unbound save file's party as a new trainer. Importar equipo de mi partida de Unbound.",
                                   "Reads the .sav/.srm: species, items, Unbound's abilities, moves, levels, natures, EVs, IVs, nicknames; "
                                   "eggs and unknown ids are listed in skipped. import also takes save files.",
                                   synonyms="partida guardada, archivo de guardado, sav, emulador, mi equipo de unbound"),
         UnboundSaveArgs, WD, _unbound_save),
    Tool("avatar_draw", _d("Have Prospero's Hoard draw a trainer sprite from up to 4 photos and/or a description (a job). Dibujar sprite.",
                           "Each result is a 96-px pixel-art sprite plus the drawing itself; job_get gives them as candidates. look=art draws "
                           "it as the games' official artwork, not pixelated, and gives the trainer the drawing.",
                           synonyms="sprite con ia, dibujar entrenador, sprite desde fotos, sprite de un famoso, estilo pokémon sin pixelar, "
                                    "arte estilo pokémon"), AvatarDrawArgs, WD,
         lambda s, a: s.avatar_draw([_read_path(p) for p in a.paths], description=a.description, trainer_id=a.trainer_id, count=a.count,
                                    style=a.style, look=a.look), 120.0),
    Tool("sets_popular", _d("Smogon's popular sets of a species and its ladder usage (items, abilities, moves, teammates). Sets populares.",
                            "From data.pkmn.cc, fetched when asked for and cached; the nearest format with data is used.",
                            synonyms="sets de smogon, set competitivo, estadísticas de uso, qué set lleva"), SetsArgs, R,
         lambda s, a: s.sets_popular(a.species, a.format), 60.0),
    Tool("team_popular_sets", _d("A trainer's team of the Pokémon you name, each with its most popular Smogon set. Equipo con sets populares.",
                                 "Names as a person writes them (Mega Delphox, Shaymin Forma Cielo, Raichu alola). Each gets its first "
                                 "written Smogon set of the closest format (Pokémon Champions for the Megas of Legends Z-A, with its "
                                 "stone), or the ladder's most used build when there is none. A name that is not a Pokémon saves "
                                 "nothing and comes back with suggestions.",
                                 synonyms="pon este equipo, equipo con sets de smogon, sets competitivos para el equipo, "
                                          "cambiar el equipo del entrenador, sets populares para estos pokémon"),
         TeamPopularSetsArgs, WD,
         lambda s, a: s.team_popular_sets(list(a.species), trainer_id=a.trainer_id, format_=a.format, append=a.append, save=a.save),
         180.0),
    Tool("usage_top", _d("The most used Pokémon of a format on Showdown's ladder. Más usados.", synonyms="uso, ranking de pokémon, metagame"),
         UsageArgs, R, lambda s, a: s.usage_top(a.format, a.limit), 60.0),
    Tool("sample_team", _d("A sample team: the format's six most used Pokémon with their most popular set. Equipo de muestra.",
                           synonyms="equipo de ejemplo, equipo competitivo, equipo meta"), SampleTeamArgs, R,
         lambda s, a: s.sample_team(a.format), 90.0),
    Tool("ai_levels", _d("The AI levels, what each one does and whether the master's search runs here. Niveles de la IA.",
                         "master needs poke-engine (optional, built with Terastallization); without it, it plays as the expert.",
                         synonyms="niveles de dificultad, ia maestra, dificultad de la ia"), RefreshArg, R,
         lambda s, a: s.ai_levels(a.refresh), 90.0),
    Tool("neural_ai", _d("The neural AI level's GPU server: status, start or stop. IA neuronal.",
                         "A policy trained on millions of real battles (metamon) that plays singles of generations 1-4 and 9 with the "
                         "neural level; it runs from its own Python environment (setting neural_ai_python). Without it, that level plays "
                         "as the expert.", synonyms="red neuronal, ia de aprendizaje por refuerzo, metamon, gpu"), NeuralArgs, W,
         lambda s, a: s.neural_ai(a.action, a.wait), 620.0),
    Tool("battle_video", _d("Record a finished battle's replay as a video clip with its sound (a job). Vídeo del combate.",
                            "MP4 in the exports folder (job_get gives its url and path); aspect=portrait makes a 9:16 clip; lumiere=true hands it to the video editor.",
                            synonyms="exportar vídeo, grabar repetición, clip del combate, mandar a lumiere"), BattleVideoArgs, WD,
         lambda s, a: s.battle_video(a.id, speed=a.speed, size=a.size, lang=a.lang, lumiere=a.lumiere, aspect=a.aspect,
             **({"audio": a.audio.model_dump()} if a.audio is not None else {})), 60.0),
    Tool("video_status", _d("What recording battle videos needs here: Playwright, Chrome or Edge, ffmpeg. Estado del vídeo.",
                            synonyms="requisitos vídeo, grabar vídeo"), Empty, R, lambda s, a: s.video_status()),
    Tool("battle_explain", _d("Why the AI chose each move, turn by turn, and what the expert would do now. Comentar la jugada.",
                              "Each decision lists the options weighed (expected damage, KO, accuracy; a switch's damage taken and dealt), the "
                              "threat on the Pokémon, who was faster and, for the expert AI, the candidate turns it played out. "
                              "With expert_combinations enabled, combinations reports exact move pairs publicly completed by both "
                              "expert doubles slots, with their log indices and resolved turn boundary. Choices or advice alone "
                              "never prove execution; missing, failed, ambiguous and partner-only actions are omitted.",
                              synonyms="por qué la ia, explicar jugada, consejo, qué haría la ia, comentar combate"), BattleExplainArgs, R,
         lambda s, a: s.battle_explain(a.id, side=a.side, turn=a.turn, from_turn=a.from_turn, advice=a.advice, limit=a.limit), 120.0),
    Tool("avatar_poses_draw", _d("Have Prospero's Hoard draw a trainer's own sprite from behind and in a victory pose (a job). Poses del sprite.",
                                 "The back view stands on the player's side of a battle and the victory pose shows when it wins.",
                                 synonyms="sprite de espaldas, pose de victoria, poses, back sprite"), AvatarPosesArgs, WD,
         lambda s, a: s.avatar_poses_draw(trainer_id=a.trainer_id, avatar=a.avatar, poses=list(a.poses), count=a.count, style=a.style), 120.0),
    Tool("avatar_poses_get", _d("The poses a trainer's sprite has (back view, victory). Ver poses.", synonyms="poses del sprite"), AvatarPosesGetArgs, R,
         lambda s, a: s.avatar_poses_get(trainer_id=a.trainer_id, avatar=a.avatar)),
    Tool("avatar_pose_set", _d("Use another picture for one pose of a sprite, or drop it. Cambiar pose.", synonyms="elegir pose, quitar pose"),
         AvatarPoseSetArgs, WD, lambda s, a: s.avatar_pose_set(avatar=a.avatar, pose=a.pose, file=a.file)),
    Tool("avatar_style_get", _d("The art-style references drawn sprites follow: your pictures, then trainer sprites. Estilo de los sprites.",
                                 synonyms="referencias de estilo, estilo anime, estilo de los juegos"), Empty, R,
         lambda s, a: s.avatar_style_get()),
    Tool("avatar_style_set", _d("Change the style references: trainer sprite names, pictures to add or remove. Cambiar estilo.",
                                 "Up to 3 are used: your pictures first (official art, anime stills), then the sprites.",
                                 synonyms="añadir referencia de estilo, arte oficial, estilo anime"), AvatarStyleArgs, WD,
         lambda s, a: s.avatar_style_set(sprites=a.sprites, add=[(Path(p).name, _read_path(p)) for p in a.add_paths], remove=a.remove, selected=a.selected)),
    Tool("avatar_from_photo", _d("Turn a photo into a trainer sprite: pixel art here or drawn by Prospero's Hoard (a job). Sprite desde foto.",
                                 synonyms="avatar, foto, sprite estilo pokémon, prospero"), AvatarPhotoArgs, WD,
         lambda s, a: s.avatar_from_photo(_read_path(a.path), trainer_id=a.trainer_id, mode=a.mode, remove_background=a.remove_background,
                                          cut_background=a.cut_background, kind=a.kind, credit=a.credit), 120.0),
    Tool("fx_cache", _d("Pictures of the move animations (Showdown's effects): what is cached; prefetch downloads them all. Efectos.",
                        "The turn-based screen plays Pokémon Showdown's own animation of each move (934 of them) when the animation style "
                        "setting is Showdown's (the default; the other style is Silver's effects). Its effect pictures come from Showdown "
                        "on first use and stay in data/cache/fx.",
                        synonyms="animaciones de movimientos, efectos visuales, descargar efectos, sin conexión, showdown"), FxCacheArgs, W,
         lambda s, a: s.fx.prefetch() if a.prefetch else s.fx.stats(), 120.0),
    Tool("pixelfx_map", _d("Which pixel-art effect a move, type or status plays in the pixelfx style. Mapa de efectos pixelfx.",
                           "The style 'Pixel art (pixelfx)' of the animation setting (turn-based screen and real time) plays effects of the pixelfx library "
                           "(MIT): an effect pinned by hand to the move first (pixelfx_pin), then the move's own (over 500 moves: Flamethrower a flamethrower, "
                           "Thunder a lightning strike, Earthquake a quake, the claws claw), then its type's: physical moves hit the target, special "
                           "ones throw a projectile or a beam, status ones surround the user, in the type's colour. Statuses play on the Pokemon itself "
                           "(frozen, burning) in real time; weather and terrains loop over the field. Give a move, a type with a category or shape, a "
                           "status, a weather or a terrain; with nothing, the coverage and the pins. Never changes a battle's result.",
                           synonyms="animaciones pixel art, pixelfx, efectos de movimientos, estilo de animación, clima, campo"), PixelfxMapArgs, R,
         lambda s, a: pixelfx_map(move=a.move, type=a.type, category=a.category, shape=a.shape, status=a.status, weather=a.weather,
                                  terrain=a.terrain, data_dir=s.config.data_dir)),
    Tool("pixelfx_effects", _d("Every pixel-art effect of the pixelfx style (244), by category or words. Catálogo de efectos pixelfx.",
                               "Id, category, what it does, loop or one-shot, length, size, whether it plays on the Pokemon's body, its options, and how "
                               "many moves use it. The effects explorer of the app (Ajustes > Explorar efectos) shows them animated.",
                               synonyms="explorador de efectos, catálogo pixelfx, efectos disponibles"), PixelfxEffectsArgs, R,
         lambda s, a: pixelfx_effects(category=a.category, query=a.query, limit=a.limit)),
    Tool("pixelfx_moves", _d("Every move with the pixel-art effect it plays now: pinned, its own or its type's. Efectos por movimiento.",
                             "Filter by type, source (pin, move, type), effect id or words of the name.",
                             synonyms="qué efecto tiene cada movimiento, movimientos con efecto propio"), PixelfxMovesArgs, R,
         lambda s, a: pixelfx_moves(s.config.data_dir, type=a.type, source=a.source, effect=a.effect, query=a.query, limit=a.limit)),
    Tool("pixelfx_pins", _d("The pixel-art effects pinned to moves by hand. Efectos fijados a movimientos.",
                            "Each with the automatic effect it replaces.", synonyms="efectos fijados, efectos a mano"), Empty, R,
         lambda s, a: pins_list(s.config.data_dir)),
    Tool("pixelfx_pin", _d("Pin a pixel-art effect to a move: it plays instead of the automatic one. Fijar efecto a un movimiento.",
                           "Applies in every battle screen with the pixelfx style (real time, turn-based, mass battles), for every viewer, and "
                           "pixelfx_map reports it. tint recolours it with the move's type, color with a colour of your own; role moves it (on the "
                           "target, along the shot, from the user, on the area, from the sky, on the user).",
                           synonyms="fijar efecto, cambiar animación de un movimiento"), PixelfxPinArgs, W,
         lambda s, a: pin_set(s.config.data_dir, a.move, a.effect, tint=a.tint, color=a.color, role=a.role)),
    Tool("pixelfx_unpin", _d("Drop the pixel-art effect pinned to a move: the automatic one plays again. Quitar efecto fijado.",
                             synonyms="quitar efecto fijado, volver al automático"), PixelfxUnpinArgs, W,
         lambda s, a: pin_remove(s.config.data_dir, a.move)),
    Tool("reborn_cache", _d("Pokémon Reborn's move animations: what is cached; prefetch downloads them all. Animaciones Reborn.",
                            "The turn-based screen plays Pokémon Reborn's animation of each move (748 moves and 12 statuses, by The Pokémon Reborn "
                            "Team) when the animation style setting is Reborn's. Their frames, sheets and sounds come from pokerogue-assets on first "
                            "use and stay in data/cache/reborn; prefetch downloads all of them (about 60 MB).",
                            synonyms="animaciones reborn, pokemon reborn, pokerogue, descargar animaciones, sin conexión"), FxCacheArgs, W,
         lambda s, a: s.reborn.prefetch() if a.prefetch else s.reborn.stats(), 600.0),
    Tool("pokeathlon_stats", _d("The five Pokéathlon stars (speed, power, skill, stamina, jump) of any Pokémon. Estrellas del Pokéathlon.",
                                "Every species and forme with its stars as {base, min, max}: the cartridge's own for the Pokémon HeartGold/SoulSilver has "
                                "(and their formes), predicted from base stats, size, types and evolution for the rest (derived=true). limit 0 = all.",
                                synonyms="pokeathlon, estrellas, velocidad, fortaleza, precisión, resistencia, salto"), pk.StatsArgs, R,
         lambda s, a: pk.service(s).stats(a)),
    Tool("pokeathlon_courses", _d("The Pokéathlon's courses, its ten events, medals and scoring rules. Competiciones del Pokéathlon.",
                                  "Speed, Power, Skill, Stamina and Jump courses (three events each) and the Supreme Course (four events out of ten fixed sets), "
                                  "with every event's stats, target and trophy scores.",
                                  synonyms="pokeathlon, pruebas, insignias, saltaobstáculos, atrapabanderas, rompelosas"), Empty, R,
         lambda s, a: pk.service(s).courses()),
    Tool("pokeathlon_npc_teams", _d("The game's 100 Pokéathlon rival teams (trainer, lines, stars), or those a course draws from. Rivales.",
                                    "Teams 1-25 are the solo courses', 51-75 the Supreme Cup's stronger versions, 76-100 the Supreme Course's; 26-50 repeat 1-25 "
                                    "for link play. course gives the pool of teams that course draws its three rivals from.",
                                    synonyms="pokeathlon, entrenadores rivales, equipos npc"), pk.NpcArgs, R, lambda s, a: pk.service(s).npc_teams(a)),
    Tool("pokeathlon_result_save", _d("Save a played Pokéathlon course or single event; points, bonuses, places and records are worked out. Guardar.",
                                      "Send the four teams, the raw scores of each round and, for the bonuses, the Pokémon's counters; the event points, the "
                                      "Challenge Bonus, No-Miss, Points Leader and Prize for Effort bonuses, the totals, the places, the medals and the "
                                      "Athlete Points are recomputed here. course single = one event on its own (only its record is kept).",
                                      synonyms="pokeathlon, guardar partida, resultado, récord"), pk.SaveArgs, W, lambda s, a: pk.service(s).save(a)),
    Tool("pokeathlon_records", _d("Pokéathlon records: best total per course, five best scores per event, medals, Athlete Points. Récords.",
                                  "Of a trainer (empty = the guest of this app) or of everyone; also the latest courses played.",
                                  synonyms="pokeathlon, mejores marcas, insignias, puntos de atleta, popularidad"), pk.RecordsArgs, R,
         lambda s, a: pk.service(s).records(a)),
    Tool("pokeathlon_history", _d("Pokéathlon courses saved, newest first; with an id, every round of one. Historial del Pokéathlon.",
                                  synonyms="pokeathlon, partidas jugadas, resultados anteriores"), pk.HistoryArgs, R, lambda s, a: pk.service(s).history(a)),
    Tool("pokeathlon_room_open", _d("Open a Pokéathlon room for up to three friends on other computers. Pokéathlon con amigos.",
                                    "Returns links (local network and pvp_public_url): the join link for friends (they open it in a browser, bring three Pokémon and take "
                                    "a team; Silver is not needed), the watch link, and the host's key. NPC teams fill the free places. Open #/pokeathlon (With friends) "
                                    "to play your own team; pokeathlon_room_start begins the course. Every screen runs the same events at the same time (lockstep through "
                                    "the room server on pvp_port); whoever leaves is replaced by the CPU. The host's page saves the result with pokeathlon_result_save.",
                                    synonyms="pokeathlon con amigos, multijugador, competición en línea, sala del pokeathlon, jugar con amigos, online"),
         pkr.RoomOpenArgs, W, lambda s, a: pkr.service(s).open(a)),
    Tool("pokeathlon_room_get", _d("A Pokéathlon room (status, teams, who joined, links) or, without a room, every open one. Salas del Pokéathlon.",
                                   synonyms="estado de la sala del pokeathlon, ¿se han unido?, salas abiertas"), pkr.PkRoomGetArgs, R,
         lambda s, a: pkr.service(s).get(a.room) if a.room else {"rooms": pkr.service(s).list()}),
    Tool("pokeathlon_room_start", _d("Start a Pokéathlon room's course; NPC teams fill the free places. Empezar la sala.",
                                     "Needs no friend to have joined (you play against NPC teams then)."),
         pkr.PkRoomArg, W, lambda s, a: pkr.service(s).start(a.room)),
    Tool("pokeathlon_room_close", _d("Close a Pokéathlon room (its links stop working). Cerrar sala del Pokéathlon.", synonyms="cancelar sala del pokeathlon"),
         pkr.PkRoomArg, W, lambda s, a: pkr.service(s).close(a.room)),
    Tool("controller_guide", _d("Controller mappings and local diagnostic help, without reading hardware. Diagnóstico del mando.",
                               "Returns bindings by mode, the local log limit and a firewall command for Silver's configured port. "
                               "The command is only text and is never executed. Open Settings > Controller diagnostics to observe "
                               "sticks, analog triggers and buttons and download the browser's session log; MCP cannot read a browser's gamepad.",
                               synonyms="mando, sticks, gatillos, botones, controles, firewall, registro"),
         Empty, R, lambda s, a: controller.guide(s)),
    Tool("settings_get", _d("Settings: your name, default format and AI, sprites, playback speed. Ajustes.", synonyms="configuración"),
         Empty, R, lambda s, a: s.settings.snapshot()),
    Tool("settings_set", _d("Change settings. Cambiar ajustes.", synonyms="configurar, nombre del jugador"), SettingsSetArgs, W,
         lambda s, a: s.settings_set(a.model_dump(exclude_none=True))),
]

from .music_tools import TOOLS as MUSIC_TOOLS

TOOLS.extend(MUSIC_TOOLS)

from .session_tools import TOOLS as SESSION_TOOLS

TOOLS.extend(SESSION_TOOLS)

from .portrait_tools import TOOLS as PORTRAIT_TOOLS

TOOLS.extend(PORTRAIT_TOOLS)

from .cast_tools import TOOLS as CAST_TOOLS

TOOLS.extend(CAST_TOOLS)
TOOLS_BY_NAME = {t.name: t for t in TOOLS}


def tool_catalog() -> list[dict[str, Any]]:
    return _catalog(TOOLS)


def call_tool(services: Services, name: str, arguments: Optional[dict[str, Any]] = None, *, caller: str = "") -> Any:
    return _call_tool(TOOLS, services, name, arguments)
