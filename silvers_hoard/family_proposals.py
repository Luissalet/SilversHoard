"""What an agent changes in a trainer, a gym, a league or an arena, kept apart until the person keeps or discards each change.

A team is a list of Pokémon with a name of their own (``garchomp``, ``garchomp-2``), so that a change has a place that lasts:
``team/garchomp/moves/2``, ``team/garchomp/item``, ``dialogue/win``. Keeping one goes through the same functions as the screens."""

from __future__ import annotations

import copy
import re
from typing import TYPE_CHECKING, Any, Optional

from . import APP_ID
from .errors import SilverError
from .hoard_link import fam_proposals

if TYPE_CHECKING:  # pragma: no cover
    from .services import Services

MISSING = fam_proposals.MISSING
STATS = (("hp", "HP"), ("atk", "Atk"), ("def", "Def"), ("spa", "SpA"), ("spd", "SpD"), ("spe", "Spe"))
TRAINER_FIELDS = ("name", "title", "owner", "format", "ai_level", "ai_style", "avatar", "notes", "tags", "favorite")
GYM_FIELDS = ("name", "city", "type", "badge", "badge_color", "badge_image", "description", "format", "rules", "level_rules", "leader_id", "rt_arena", "backdrop", "map")
LEAGUE_FIELDS = ("name", "description", "format", "rules", "level_rules", "champion_id", "badges_required")
ARENA_FIELDS = ("name", "floor", "rocks", "weather", "weather_rules")
MEMBER_FIELDS = ("species", "name", "item", "ability", "nature", "teraType", "gender", "level", "shiny", "happiness", "hpType", "gigantamax", "dynamaxLevel", "pokeball")
LABELS = {
    "name": "nombre", "title": "título", "owner": "dueño", "format": "formato", "ai_level": "nivel de la IA", "ai_style": "estilo de la IA", "avatar": "retrato",
    "notes": "notas", "tags": "etiquetas", "team": "equipo", "city": "ciudad", "type": "tipo", "badge": "medalla", "badge_color": "color de la medalla",
    "badge_image": "dibujo de la medalla", "description": "descripción", "rules": "reglas", "level_rules": "niveles", "leader_id": "líder", "trainers": "entrenadores",
    "rt_arena": "arena", "backdrop": "fondo", "map": "mapa", "gyms": "gimnasios", "elite_four": "Alto Mando", "champion_id": "campeón", "badges_required": "medallas necesarias",
    "floor": "suelo", "rocks": "rocas", "weather": "tiempo", "weather_rules": "efectos del tiempo", "species": "Pokémon", "item": "objeto", "ability": "habilidad",
    "nature": "naturaleza", "teraType": "teratipo", "gender": "sexo", "level": "nivel", "shiny": "variocolor", "evs": "EV", "ivs": "IV", "moves": "movimiento",
    "favorite": "favorito", "happiness": "amistad", "hpType": "tipo de Poder Oculto", "gigantamax": "Gigamax", "dynamaxLevel": "nivel de Dinamax", "pokeball": "Poké Ball",
}
LINES = {"intro": "al empezar", "last": "con el último Pokémon", "last_low": "con el último, malherido", "win": "al ganar", "lose": "al perder", "after": "tras el combate",
         "on_ko": "al derribar", "on_faint": "al perder un Pokémon", "on_super": "con un golpe supereficaz", "on_switch": "al cambiar", "phase": "al cambiar de táctica",
         "phase_when": "cuándo cambia de táctica", "phase_level": "nivel tras el cambio", "phase_style": "estilo tras el cambio"}
REHEARSED = ("trainer_get", "trainers_list", "trainer_update", "gym_get", "gyms_list", "gym_save", "league_get", "leagues_list", "league_save", "arena_get", "arenas_list", "arena_save")


# ------------------------------------------------------------ teams
def _slug(species: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(species or "").lower()).strip("-") or "pokemon"


def _spread(values: Optional[dict[str, Any]], usual: int) -> str:
    return " / ".join(f"{int(values[k])} {label}" for k, label in STATS if k in (values or {}) and int(values[k]) != usual)


def _unspread(text: Any, usual: int) -> dict[str, int]:
    out = {k: usual for k, _ in STATS}
    for amount, label in re.findall(r"(\d{1,3})\s*(HP|Atk|Def|SpA|SpD|Spe)\b", str(text or ""), re.I):
        out[next(k for k, name in STATS if name.lower() == label.lower())] = int(amount)
    return out


def member_ids(team: list[dict[str, Any]]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for one in team:
        slug = _slug(one.get("species"))
        seen[slug] = seen.get(slug, 0) + 1
        out.append(slug if seen[slug] == 1 else f"{slug}-{seen[slug]}")
    return out


def _blank(value: Any) -> bool:
    return value is None or value is False or value == ""     # 0 is a value: a friendship of 0 is what Frustration wants


def member_view(one: dict[str, Any], ident: str) -> dict[str, Any]:
    out: dict[str, Any] = {"id": ident, **{k: one[k] for k in MEMBER_FIELDS if not _blank(one.get(k))}}
    out["moves"] = {str(i): m for i, m in enumerate(one.get("moves") or [], 1) if m}
    evs, ivs = _spread(one.get("evs"), 0), _spread(one.get("ivs"), 31)
    return {**out, **({"evs": evs} if evs else {}), **({"ivs": ivs} if ivs else {})}


def member_of(view: dict[str, Any], base: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    out = copy.deepcopy(base or {})
    for key in MEMBER_FIELDS:
        if _blank(view.get(key)):
            out.pop(key, None)
        else:
            out[key] = view[key]
    moves = view.get("moves") or {}
    out["moves"] = [moves[k] for k in sorted(moves, key=lambda k: int(k) if str(k).isdigit() else 99) if moves[k]] if isinstance(moves, dict) else list(moves)
    for key, usual in (("evs", 0), ("ivs", 31)):
        if key in view:
            out[key] = _unspread(view[key], usual)
        else:
            out.pop(key, None)
    return out


# ------------------------------------------------------------ loading
def _items(ids: Optional[list[str]]) -> list[dict[str, Any]]:
    return [{"id": i} for i in dict.fromkeys(ids or [])]


def load_trainer(svc: "Services", ident: str) -> Any:
    t = svc.store.trainer(ident)
    team = t.get("team") or []
    return {**{k: t.get(k) for k in TRAINER_FIELDS}, "favorite": bool(t.get("favorite")), "dialogue": dict(t.get("dialogue") or {}),
            "team": [member_view(m, i) for m, i in zip(team, member_ids(team))]}


def load_gym(svc: "Services", ident: str) -> Any:
    g = svc.store.gym(ident)
    return {**{k: g.get(k) for k in GYM_FIELDS}, "trainers": _items(g.get("trainers"))}


def load_league(svc: "Services", ident: str) -> Any:
    lg = svc.store.league(ident)
    return {**{k: lg.get(k) for k in LEAGUE_FIELDS}, "gyms": _items(lg.get("gyms")), "elite_four": _items(lg.get("elite_four"))}


def load_arena(svc: "Services", ident: str) -> Any:
    a = svc.store.arena(ident)
    return {k: a.get(k) for k in ARENA_FIELDS}


# ------------------------------------------------------------ keeping
def _placed(items: list[Any], ids: list[str], ref: fam_proposals.Ref, make: Any) -> list[Any]:
    """The list after inserting, moving or taking out the item ``ref`` names."""
    key, out, names = ref.parts[1], list(items), list(ids)
    at = names.index(key) if key in names else -1
    moving = len(ref.parts) == 3 and ref.parts[2] == fam_proposals.AFTER
    item = out.pop(at) if at >= 0 else make
    if at >= 0:
        names.pop(at)
    if ref.op == "delete" and not moving:
        return out
    before = ref.change.get("after") if moving and ref.op == "set" else ref.after
    place = names.index(str(before)) + 1 if before is not None and str(before) in names else 0 if before is None else len(out)
    out.insert(place, item)
    return out


def apply_trainer(svc: "Services", ref: fam_proposals.Ref, value: Any) -> Any:
    head = ref.parts[0]
    if head == "dialogue":
        if len(ref.parts) == 1:
            raise SilverError("invalid", "Change the lines one by one: dialogue/<line>.")
        svc.trainer_update(ref.id, {"dialogue": {ref.parts[1]: "" if value is MISSING else value}})
        return None
    if head != "team":
        empty = {"tags": [], "favorite": False}.get(head, "")
        svc.trainer_update(ref.id, {head: empty if value is MISSING else value})
        return None
    team = svc.store.trainer(ref.id).get("team") or []
    ids = member_ids(team)
    if len(ref.parts) == 1:
        svc.trainer_update(ref.id, {"team": [member_of(v) for v in ([] if value is MISSING else value)]})
        return None
    if len(ref.parts) == 2 or ref.parts[2] == fam_proposals.AFTER:
        if len(ref.parts) == 3:
            ref.change = {**ref.change, "after": value}
        made = member_of(value) if len(ref.parts) == 2 and value is not MISSING else None
        if made is not None and ref.parts[1] in ids:   # the whole Pokémon written again
            changed = [made if i == ref.parts[1] else m for m, i in zip(team, ids)]
        else:
            changed = _placed(team, ids, ref, made)
        svc.trainer_update(ref.id, {"team": changed})
        if made is not None:
            now = svc.store.trainer(ref.id)["team"]
            return "team/" + member_ids(now)[next((i for i, m in enumerate(changed) if m is made), 0)]
        return None
    at = ids.index(ref.parts[1])
    view = member_view(team[at], ids[at])
    if ref.parts[2] == "moves" and len(ref.parts) == 4:
        moves = {k: v for k, v in view["moves"].items() if k != ref.parts[3]}
        view["moves"] = moves if value is MISSING else {**moves, ref.parts[3]: value}
    elif value is MISSING:
        view.pop(ref.parts[2], None)
    else:
        view[ref.parts[2]] = value
    svc.trainer_update(ref.id, {"team": [member_of(view, m) if i == at else m for i, m in enumerate(team)]})
    return None


def _apply_places(store_get: Any, save: Any, lists: tuple[str, ...]) -> Any:
    def apply(svc: "Services", ref: fam_proposals.Ref, value: Any) -> Any:
        head = ref.parts[0]
        if head in lists:
            ids = list(store_get(svc, ref.id).get(head) or [])
            if len(ref.parts) == 1:
                ids = [v["id"] for v in ([] if value is MISSING else value)]
            else:
                if len(ref.parts) == 3:
                    ref.change = {**ref.change, "after": value}
                ids = _placed(ids, ids, ref, ref.parts[1])
            save(svc, ref.id, {head: ids})
            return None
        if value is MISSING or value is None:
            value = [] if head in ("rules", "rocks") else {} if head in ("level_rules", "map") else 0 if head in ("badges_required", "weather_rules") else ""
        save(svc, ref.id, {head: value})
        return None
    return apply


def _load_or_none(load: Any) -> Any:
    def one(svc: "Services", ident: str) -> Any:
        try:
            return load(svc, ident)
        except SilverError as exc:
            if exc.code == "not_found":
                return None
            raise
    return one


def _label(doc: Any, path: str) -> str:
    parts = fam_proposals.split_path(path)
    if not parts:
        return ""
    head = parts[0]
    if head == "dialogue" and len(parts) > 1:
        return "Frase " + LINES.get(parts[1], parts[1])
    if head == "team" and len(parts) > 1:
        member = next((m for m in (doc or {}).get("team") or [] if m["id"] == parts[1]), {})
        name = member.get("name") or member.get("species") or parts[1].replace("-", " ").title()
        if len(parts) == 2:
            return str(name)
        field = "orden" if parts[2] == fam_proposals.AFTER else LABELS.get(parts[2], parts[2])
        return f"{name}, {field}" + (f" {parts[3]}" if len(parts) > 3 else "")
    label = LABELS.get(head, head)
    return label[:1].upper() + label[1:]


def build(data_dir: Any, ctx: Any) -> fam_proposals.Proposals:
    from .agent_tools import TOOLS
    from .hoard_link.agentkit import call_tool

    proposals = fam_proposals.Proposals(data_dir, app=APP_ID, ctx=ctx, sandbox=lambda svc: svc.store.db.tx())
    common = {"label": _label}
    proposals.kind("trainer", load=_load_or_none(load_trainer), apply=apply_trainer, title=lambda svc, i: svc.store.trainer(i)["name"],
                   url=lambda i, path: f"/#/entrenador/{i}", **common)
    proposals.kind("gym", load=_load_or_none(load_gym), title=lambda svc, i: svc.store.gym(i)["name"], url=lambda i, path: f"/#/gimnasio/{i}",
                   apply=_apply_places(lambda svc, i: svc.store.gym(i), lambda svc, i, v: svc.gym_save(i, **v), ("trainers",)), **common)
    proposals.kind("league", load=_load_or_none(load_league), title=lambda svc, i: svc.store.league(i)["name"], url=lambda i, path: f"/#/liga/{i}",
                   apply=_apply_places(lambda svc, i: svc.store.league(i), lambda svc, i, v: svc.league_save(i, **v), ("gyms", "elite_four")), **common)
    proposals.kind("arena", load=_load_or_none(load_arena), title=lambda svc, i: svc.store.arena(i)["name"], url=lambda i, path: f"/#/arena/{i}",
                   apply=_apply_places(lambda svc, i: svc.store.arena(i), lambda svc, i, v: svc.arenas.save(i, **v), ()), **common)

    def things(name: str, args: dict[str, Any], result: Any) -> list[str]:
        kind = next((k for k in ("trainer", "gym", "league", "arena") if name.startswith(k)), "")
        ident = args.get("id") or args.get(f"{kind}_id") if kind else args.get("trainer_id") or args.get("gym_id")
        return [f"hoard://{APP_ID}/{kind or ('trainer' if args.get('trainer_id') else 'gym')}/{ident}"] if ident else []

    proposals.tools(TOOLS, call=lambda svc, name, args: call_tool(TOOLS, svc, name, args, cap=False), rehearse=REHEARSED,
                    covers={"trainers", "gyms", "leagues", "arenas"}, things=things)
    return proposals
