"""What Silver has for the rest of the family (``x-family.materials``): the things of the person, a look at each and each one as a file."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from typing import Any, Optional

from fastapi import FastAPI

from . import APP_ID, battle_journal, chronicle, sharing
from .cast_tools import told_cup
from .errors import SilverError
from .hoard_link import fam_materials as fm

RESULTS = {"won": ("Ganó {}", "{} won"), "tie": ("Empate", "Tie")}
SOFT = ("updated_at", "created_at", "wins", "losses", "ties", "favorite", "deleted_at")


def revision(row: dict[str, Any]) -> str:
    """Changes with what the thing is, not with the battles it has fought."""
    kept = {k: v for k, v in row.items() if k not in SOFT}
    return "r-" + hashlib.sha1(json.dumps(kept, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:16]


def install(app: FastAPI) -> None:
    def svc() -> Any:
        return app.state.services

    # ------------------------------------------------------------ things
    def trainer_row(t: dict[str, Any]) -> dict[str, Any]:
        team = [s.get("species") or "" for s in t.get("team") or []]
        return fm.thing("trainer", t["id"], t["name"], updated=t["updated_at"], created=t["created_at"], revision=revision(t),
                        summary=" · ".join(x for x in (t.get("title"), ", ".join(team[:6])) if x))

    def battle_row(b: dict[str, Any]) -> dict[str, Any]:
        names = [(b.get(p) or {}).get("name") or "?" for p in ("p1", "p2")]
        won = b.get("winner_name")
        end = f"{'Gana ' + won if won else 'Empate'} · {b.get('turns') or 0} turnos" if b["status"] == "ended" else "En juego"
        return fm.thing("battle", b["id"], b.get("title") or f"{names[0]} vs {names[1]}", updated=b["updated_at"], created=b["created_at"],
                        revision=f"{b['status']}-{b.get('turns') or 0}-{b.get('winner_side') or ''}", summary=end)

    def gym_row(g: dict[str, Any]) -> dict[str, Any]:
        return fm.thing("gym", g["id"], g["name"], updated=g["updated_at"], created=g["created_at"], revision=revision(g),
                        summary=" · ".join(x for x in (g.get("city"), g.get("badge")) if x))

    def league_row(lg: dict[str, Any]) -> dict[str, Any]:
        return fm.thing("league", lg["id"], lg["name"], updated=lg["updated_at"], created=lg["created_at"], revision=revision(lg),
                        summary=f"{len(lg.get('gyms') or [])} gimnasios · {len(lg.get('elite_four') or [])} de Alto Mando")

    def cup_row(c: dict[str, Any]) -> dict[str, Any]:
        champion = next((e["name"] for e in c.get("entrants") or [] if e["id"] == c.get("champion")), "")
        return fm.thing("cup", c["id"], c["title"], updated=c["updated_at"], created=c["created_at"], revision=revision(c),
                        summary=f"{len(c.get('entrants') or [])} participantes" + (f" · gana {champion}" if champion else " · en juego"))

    def arena_row(a: dict[str, Any]) -> dict[str, Any]:
        return fm.thing("arena", a["id"], a["name"], updated=a["updated_at"], created=a["created_at"], revision=revision(a),
                        summary=f"{len(a.get('rocks') or [])} rocas")

    def mass_row(m: dict[str, Any]) -> dict[str, Any]:
        return fm.thing("mass", m["id"], m["title"], updated=m["created_at"], created=m["created_at"], revision=m.get("hash") or m["id"],
                        summary=f"{m.get('units') or 0} Pokémon" + (f" · gana {m['winner_name']}" if m.get("winner_name") else ""))

    def picture_row(p: dict[str, Any]) -> dict[str, Any]:
        return fm.thing("picture", p["file"].rsplit(".", 1)[0], p["title"] or ", ".join(p["trainers"]) or p["file"], updated=p["modified"], created=p["modified"],
                        revision=f"{p['width']}x{p['height']}-{int(p['modified'])}", summary=f"{p['width']} × {p['height']}" + (f" · {', '.join(p['in_use'])}" if p["in_use"] else ""))

    def song_row(s: dict[str, Any]) -> dict[str, Any]:
        path = svc().sounds.library.root / f"{s['id']}.mp3"
        when = path.stat().st_mtime if path.is_file() else None
        return fm.thing("song", s["id"], s["title"], updated=when, created=when, revision=s["id"][-16:], summary=f"{s['bytes'] / 1e6:.1f} MB")

    def one(kind: str, ident: str) -> Optional[dict[str, Any]]:
        store = svc().store
        try:
            if kind == "trainer":
                return trainer_row(store.trainer(ident))
            if kind == "battle":
                return battle_row(store.battle(ident))
            if kind == "gym":
                return gym_row(store.gym(ident))
            if kind == "league":
                return league_row(store.league(ident))
            if kind == "cup":
                return cup_row(store.cup(ident))
            if kind == "arena":
                return arena_row(store.arena(ident))
            if kind == "mass":
                return mass_row(svc().mass.get(ident))
        except SilverError:
            return None
        if kind == "picture":
            return next((picture_row(p) for p in svc().avatar_images(limit=400)["images"] if p["file"] == f"{ident}.png"), None)
        if kind == "song":
            return next((song_row(s) for s in svc().sounds.library.snapshot()["tracks"] if s["id"] == ident), None)
        return None

    def things(q: fm.Query) -> list[dict[str, Any]]:
        if q.id is not None:
            return [r for r in (one(k, q.id) for k in q.kinds or []) if r]
        store = svc().store
        # those installed from the games are there to be found, but are not what the person made
        mine = lambda rows: [r for r in rows if q.text or r.get("origin") != "canon"]  # noqa: E731
        out: list[dict[str, Any]] = []
        if q.wants("trainer"):
            out += [{**trainer_row(t), "matched": True} for t in mine(store.trainers(query=q.text, limit=q.limit * 2))]
        if q.wants("battle"):
            out += [battle_row(b) for b in store.battles(limit=min(500, q.limit * 4 if q.text else q.limit * 2)) if not b.get("job_id")]
        if q.wants("gym"):
            out += [gym_row(g) for g in mine(store.gyms(query=q.text))]
        if q.wants("league"):
            out += [league_row(lg) for lg in store.leagues()]
        if q.wants("cup"):
            out += [cup_row(c) for c in store.cups(limit=min(50, q.limit))]
        if q.wants("arena"):
            out += [arena_row(a) for a in store.arenas()]
        if q.wants("mass"):
            out += [mass_row(m) for m in svc().mass.list(20)]
        if q.wants("picture"):
            out += [picture_row(p) for p in svc().avatar_images(limit=120)["images"]]
        if q.wants("song"):
            out += [song_row(s) for s in svc().sounds.library.snapshot()["tracks"] if not s.get("archived")]
        return out

    # ------------------------------------------------------------ preview
    def seats_table(b: dict[str, Any]) -> Optional[dict[str, Any]]:
        rows = chronicle.rows(b)
        if len(rows) < 2:
            return None
        return fm.table(["Pokémon", "Entrenador", "KO", "Daño"], [[r[2] or r[1], r[0], r[3], r[4]] for r in rows[1:]])

    def preview(ref: fm.Ref) -> Optional[list[Any]]:
        s = svc()
        scenes = s.scenes
        try:
            if ref.kind == "trainer":
                t = s.store.trainer(ref.id)
                lines = "\n".join(f"- {v}" for k, v in (t.get("dialogue") or {}).items() if k in ("intro", "win", "lose", "last", "low") and v)
                return [fm.image(scenes.trainer(t), t["name"], width=960, height=540),
                        fm.facts([(("Título", "Title"), t.get("title")), (("Formato", "Format"), t["format"]), (("Estilo", "Style"), t.get("ai_style")),
                                  (("Récord", "Record"), f"{t['wins']}-{t['losses']}" if t["wins"] + t["losses"] else "")]),
                        *([fm.text(lines, format="markdown")] if lines else [])]
            if ref.kind == "battle":
                b = s.store.battle(ref.id)
                table = seats_table(b)
                told = chronicle.tell(b, "es") if b["status"] == "ended" else ""
                return [fm.image(scenes.battle(b), battle_row(b)["title"], width=960, height=540),
                        fm.facts([(("Resultado", "Result"), battle_row(b)["summary"]), (("Formato", "Format"), b["format"])]),
                        *([fm.text(told.split("| Pokémon", 1)[0], format="markdown")] if told else []), *([table] if table else [])]
            if ref.kind == "gym":
                g = s.store.gym(ref.id)
                return [fm.image(self_gym(g), g["name"], width=960, height=540),
                        fm.facts([(("Ciudad", "City"), g.get("city")), (("Tipo", "Type"), g.get("type")), (("Medalla", "Badge"), g.get("badge"))]),
                        *([fm.text(g["description"])] if g.get("description") else [])]
            if ref.kind == "league":
                view = s.league_get(ref.id)
                people = [x.get("leader") for x in view.get("gym_list") or []] + list(view.get("elite_list") or []) + [view.get("champion")]
                people = [p for p in people if isinstance(p, dict)]
                return [fm.image(scenes.people("league", view["name"], [p.get("avatar") or "" for p in people], last=(view.get("champion") or {}).get("name", "") if isinstance(view.get("champion"), dict) else ""), view["name"], width=960, height=540),
                        fm.table(["Gimnasio", "Ciudad", "Líder", "Medalla"], [[g["name"], g.get("city"), (g.get("leader") or {}).get("name"), g.get("badge")] for g in view.get("gym_list") or []]),
                        *([fm.text(view["description"])] if view.get("description") else [])]
            if ref.kind == "cup":
                c = s.store.cup(ref.id)
                champion = next((e["name"] for e in c["entrants"] if e["id"] == c.get("champion")), "")
                table = cup_table(c)
                return [fm.image(scenes.people("cup", c["title"], [e.get("avatar") or "" for e in c["entrants"]], last=champion), c["title"], width=960, height=540),
                        fm.table(table[0], table[1:]), *([fm.text(told_cup(s, ref.id, "es"), format="markdown")] if champion else [])]
            if ref.kind == "arena":
                a = s.store.arena(ref.id)
                return [fm.image(scenes.arena(a), a["name"], width=1120, height=680), fm.facts([(("Suelo", "Floor"), a["floor"]), (("Rocas", "Rocks"), len(a["rocks"])), (("Tiempo", "Weather"), a.get("weather"))])]
            if ref.kind == "mass":
                m = s.mass.get(ref.id)
                return [fm.facts([(("Pokémon", "Pokémon"), m["units"]), (("Gana", "Winner"), m.get("winner_name")), (("Duración", "Length"), f"{m.get('seconds') or 0} s"), (("Mejor", "Best"), m.get("mvp"))]),
                        fm.table(["Bando", "Tamaño", "En pie"], [[t["name"], t["size"], t["alive"]] for t in m.get("teams") or []])]
            if ref.kind == "picture":
                row = one("picture", ref.id)
                return row and [fm.image(s.sprites.avatar_path(f"{ref.id}.png"), row["title"])]
            if ref.kind == "song":
                row = one("song", ref.id)
                return row and [fm.audio(s.sounds.library.path(ref.id))]
        except SilverError as exc:
            if exc.code == "not_found":
                return None
            raise
        return None

    def self_gym(g: dict[str, Any]) -> Any:
        s = svc()
        try:
            leader = s.store.trainer(g["leader_id"]) if g.get("leader_id") else None
        except SilverError:
            leader = None
        image = str(g.get("badge_image") or "")
        try:
            badge = s.sprites.avatar_path(image[5:]) if image.startswith("file:") else None
        except SilverError:
            badge = None
        return s.scenes.gym(g, leader, badge)

    def cup_table(c: dict[str, Any]) -> list[list[Any]]:
        names = {e["id"]: e["name"] for e in c.get("entrants") or []}
        out: list[list[Any]] = [["Ronda", "A", "B", "Gana"]]
        for r, matches in enumerate(c.get("rounds") or [], 1):
            out += [[r, names.get(m.get("a"), ""), names.get(m.get("b"), ""), names.get(m.get("winner"), "")] for m in matches if not m.get("bye")]
        return out

    # ------------------------------------------------------------ material
    def csv_of(rows: list[list[Any]]) -> dict[str, Any]:
        sink = io.StringIO()
        csv.writer(sink, lineterminator="\n").writerows(rows)
        return fm.content(sink.getvalue(), "table/csv")

    def shared(kind: str, ident: str) -> dict[str, Any]:
        """The same file a friend would get (.hoardtrainer, .hoardgym, .hoardleague), as data."""
        return fm.data(json.loads(svc().config.exports_dir.joinpath(svc().export(kind, ident)["file"]).read_text(encoding="utf-8")), "game/json")

    def material(ref: fm.Ref, type_: str) -> Any:
        s = svc()
        try:
            if ref.kind == "trainer":
                t = s.store.trainer(ref.id)
                if type_ == "character/json":
                    return fm.data(character(t), type_)
                if type_ == "image/png":
                    return fm.file(s.scenes.trainer(t), type_, name=sharing.safe_filename(t["name"], "png"))
                if type_ == "text/plain":
                    return fm.content(s.export_team(t["team"]) if t["team"] else "", type_)
                return shared("trainer", ref.id)
            if ref.kind == "battle":
                b = s.store.battle(ref.id)
                if type_ == "image/png":
                    return fm.file(s.scenes.battle(b), type_, name=sharing.safe_filename(battle_row(b)["title"], "png"))
                if type_ == "text/markdown":
                    return fm.content(chronicle.tell(b, s.language()), type_)
                if type_ == "table/csv":
                    return csv_of(chronicle.rows(b))
                if type_ == "document/html":
                    out = battle_journal.export(s, ref.id, s.language())
                    return fm.file(s.config.exports_dir / out["file"], type_, name=sharing.safe_filename(battle_row(b)["title"], "html"))
                return fm.data({"kind": "silvers-hoard/battle", "id": b["id"], "format": b["format"], "winner": b.get("winner_name"), "turns": b.get("turns"),
                                "p1": s._public_seat(b["p1"]), "p2": s._public_seat(b["p2"]), "summary": b.get("summary"), "log": b.get("log_text")}, "game/json")
            if ref.kind == "gym":
                g = s.store.gym(ref.id)
                if type_ == "image/png":
                    return fm.file(self_gym(g), type_, name=sharing.safe_filename(g["name"], "png"))
                return shared("gym", ref.id)
            if ref.kind == "league":
                return shared("league", ref.id)
            if ref.kind == "cup":
                c = s.store.cup(ref.id)
                if type_ == "text/markdown":
                    return fm.content(told_cup(s, ref.id, s.language()), type_)
                return csv_of(cup_table(c)) if type_ == "table/csv" else fm.data(c, "game/json")
            if ref.kind == "arena":
                a = s.store.arena(ref.id)
                return fm.file(s.scenes.arena(a), type_, name=sharing.safe_filename(a["name"], "png")) if type_ == "image/png" else fm.data(
                    {k: a[k] for k in ("name", "floor", "rocks", "weather", "weather_rules")}, "place/json")
            if ref.kind == "mass":
                m = s.mass.get(ref.id)
                if type_ == "table/csv":
                    return csv_of([["side", "size", "standing"], *[[t["name"], t["size"], t["alive"]] for t in m.get("teams") or []]])
                return fm.data(m, "game/json")
            if ref.kind == "picture":
                return fm.file(s.sprites.avatar_path(f"{ref.id}.png"), "image/png")
            if ref.kind == "song":
                track = one("song", ref.id)
                return fm.file(s.sounds.library.path(ref.id), "audio/mp3", name=sharing.safe_filename((track or {}).get("title") or ref.id, "mp3"))
        except SilverError as exc:
            if exc.code == "not_found":
                return None
            raise
        return None

    def character(t: dict[str, Any]) -> dict[str, Any]:
        s = svc()
        sheet = (t.get("source") or {}).get("sheet") or {}
        portrait = s.scenes.avatar_file(t.get("avatar") or "")
        lines = [v for k, v in (t.get("dialogue") or {}).items() if v and k in ("intro", "win", "lose", "last", "low", "after")]
        out = {**{k: v for k, v in sheet.items() if k != "portrait"}, "name": t["name"], "role": t.get("title") or sheet.get("role") or "",
               "description": t.get("notes") or sheet.get("description") or "", "quotes": [{"text": x} for x in dict.fromkeys([*lines, *sheet.get("quotes", [])])],
               "team": [x.get("species") for x in t.get("team") or []], "uri": f"hoard://{APP_ID}/trainer/{t['id']}", "revision": revision(t)}
        if portrait:
            out["portrait"] = str(portrait)
        if (t.get("source") or {}).get("uri"):
            out["made_from"] = t["source"]["uri"]
        return {k: v for k, v in out.items() if v not in ("", [], None)}

    fm.install_fastapi(app, APP_ID, things=things, preview=preview, material=material)
