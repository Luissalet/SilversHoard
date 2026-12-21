"""Characters of your own stories as trainers.

A character that comes from a writing app (``character/json``: name, role, description, personality, how they speak, quotes, a
portrait) becomes a trainer that plays the way they are: the words of the sheet choose the types of the team and the AI's style, the
quotes are at hand for the battle lines and the portrait is the picture. The same sheet always gives the same team.

The trainer remembers where it came from and at which revision. When the sheet changes, :func:`refresh` compares it with the copy
kept here and proposes only what the character changed, so what was edited in the trainer stays."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import quote

from . import APP_ID
from .errors import SilverError
from .hoard_link import family
from .hoard_link._hubclient import fetch

if TYPE_CHECKING:  # pragma: no cover
    from .services import Services

FIELDS = ("name", "role", "summary", "description", "appearance", "clothes", "personality", "speech")
LOOK = ("look", "clothes", "age")   # the parts of a character a portrait shows
# What the words of a sheet say about a team: stems of Spanish and English words, without accents.
TYPE_WORDS: dict[str, tuple[str, ...]] = {
    "Fire": ("fuego", "llama", "ardiente", "impulsiv", "coleric", "pasion", "volcan", "fragua", "herrer", "fire", "flame", "fiery", "passion", "temper", "blacksmith", "forge"),
    "Water": ("agua", "mar", "marin", "oceano", "rio", "puerto", "barc", "pesca", "naveg", "farer", "faro", "costa", "costera", "marea", "sereno", "serena", "adaptable", "water", "sea", "sailor", "ocean", "river", "harbour", "harbor", "ship", "lighthouse", "coast", "tide", "calm", "serene"),
    "Electric": ("electric", "rayo", "tormenta", "inquiet", "nervios", "veloz", "ingenier", "relojer", "mecanic", "lightning", "storm", "restless", "nervous", "engineer", "clockmaker", "mechanic"),
    "Grass": ("bosque", "planta", "botanic", "jardin", "huert", "paciente", "pacien", "forest", "plant", "botan", "garden", "patient", "gentle"),
    "Ice": ("hielo", "nieve", "invierno", "frio", "fria", "distante", "gelid", "norte", "ice", "snow", "winter", "cold", "distant", "aloof"),
    "Fighting": ("lucha", "guerrer", "soldad", "boxe", "capitan", "honor", "disciplin", "valiente", "deport", "fight", "warrior", "soldier", "captain", "boxer", "brave", "athlet"),
    "Poison": ("veneno", "toxic", "alquimi", "farmac", "resentid", "envidi", "poison", "alchem", "bitter", "envious"),
    "Ground": ("tierra", "desierto", "mina", "miner", "granj", "campesin", "terco", "terca", "practic", "earth", "desert", "miner", "farm", "stubborn", "practical"),
    "Flying": ("cielo", "viento", "ave", "pajaro", "piloto", "viajer", "libre", "sky", "wind", "bird", "pilot", "traveller", "traveler", "free-spirit"),
    "Psychic": ("mente", "sabi", "profesor", "intuitiv", "vident", "telepat", "erudit", "matemat", "inteligen", "mind", "wise", "scholar", "psychic", "intuitive", "clever", "intelligen", "teacher"),
    "Bug": ("insecto", "abeja", "arana", "meticulos", "hormiga", "insect", "bee", "spider", "meticulous"),
    "Rock": ("piedra", "roca", "montana", "canter", "escult", "impasible", "firme", "stone", "rock", "mountain", "sculpt", "steadfast"),
    "Ghost": ("fantasma", "muert", "tumba", "espirit", "misterios", "secreto", "duelo", "ghost", "dead", "grave", "spirit", "myster", "haunt", "secretive"),
    "Dragon": ("dragon", "noble", "orgullos", "rey", "reina", "leyenda", "ambicios", "proud", "king", "queen", "legend", "ambitious", "noble"),
    "Dark": ("oscur", "sombra", "ladron", "espia", "cinic", "mentir", "noche", "astut", "cruel", "dark", "shadow", "thief", "spy", "cynic", "liar", "night", "cunning", "ruthless"),
    "Steel": ("acero", "metal", "maquina", "robot", "fri", "calculador", "guard", "policia", "ley", "steel", "machine", "calculating", "guard", "police", "law"),
    "Fairy": ("hada", "magia", "magic", "dulce", "sonador", "infantil", "alegre", "encanto", "cantante", "fairy", "sweet", "dream", "cheerful", "charm", "singer"),
    "Normal": ("normal", "corriente", "vecin", "ordinary", "everyday", "neighbour", "neighbor"),
}
STYLE_WORDS: dict[str, tuple[str, ...]] = {
    "aggressive": ("impulsiv", "agresiv", "coleric", "violent", "temerari", "impacien", "valiente", "impetuos", "aggressive", "reckless", "impatient", "bold", "fierce", "hot-headed"),
    "defensive": ("prudente", "cautel", "protector", "leal", "timid", "cuidados", "careful", "cautious", "protective", "loyal", "shy", "guarded"),
    "setup": ("calculador", "estrateg", "metodic", "ambicios", "astut", "planific", "inteligen", "calculating", "strategic", "methodical", "ambitious", "cunning", "planner"),
    "stall": ("pacien", "terco", "terca", "tozud", "sereno", "serena", "imperturbable", "stubborn", "patient", "unflappable", "relentless"),
}


def _plain(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        value = ", ".join(str(v.get("text") if isinstance(v, dict) else v) for v in value)
    text = unicodedata.normalize("NFD", str(value or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _found(text: str, words: tuple[str, ...]) -> list[str]:
    """The words of the text that start with one of the stems, as they are written (a stem of three letters or fewer must be the word)."""
    out = []
    for word in re.findall(r"[a-zñ-]+", text):
        if any(word == stem if len(stem) <= 3 else word.startswith(stem) for stem in words) and word not in out:
            out.append(word)
    return out


def clean(character: Any) -> dict[str, Any]:
    """The sheet as it is kept here, whatever came with it."""
    if isinstance(character, str):
        try:
            character = json.loads(character)
        except ValueError:
            raise SilverError("invalid", "The character is not JSON.") from None
    if not isinstance(character, dict):
        raise SilverError("invalid", "The character is an object with at least a name.")
    character = character.get("character") if isinstance(character.get("character"), dict) else character
    out: dict[str, Any] = {}
    for key in FIELDS:
        value = character.get(key)
        if isinstance(value, (list, tuple)):
            value = ", ".join(str(v.get("text") if isinstance(v, dict) else v) for v in value if v)
        if value:
            out[key] = " ".join(str(value).split())[:4000]
    out.setdefault("role", " ".join(str(character.get("title") or "").split())[:200])
    if not out.get("name"):
        raise SilverError("invalid", "The character has no name.")
    quotes = []
    for q in character.get("quotes") or []:
        text = " ".join(str(q.get("text") if isinstance(q, dict) else q or "").split()).strip("—–-«»\"“” ")
        if 2 < len(text) <= 280 and text not in quotes:
            quotes.append(text)
    out["quotes"] = quotes[:24]
    if character.get("portrait"):
        out["portrait"] = str(character["portrait"])[:1000]
    traits = {str(part): str(row.get("revision") or "") for part, row in (character.get("traits") or {}).items() if isinstance(row, dict)} if isinstance(character.get("traits"), dict) else {}
    if traits:
        out["traits"] = traits
    if isinstance(character.get("at"), dict):   # the moment of the story the sheet is about
        out["at"] = {k: character["at"].get(k) for k in ("id", "label", "order")}
    return out


def temperament(sheet: dict[str, Any]) -> dict[str, Any]:
    """``{types, style, why}``: the types and the AI style the words of the sheet ask for, and those words."""
    # what someone is counts more than what they wear or what happens to them
    weighed = [(3, _plain(sheet.get("personality"))), (3, _plain(sheet.get("role"))), (1, _plain(f"{sheet.get('summary', '')} {sheet.get('description', '')}")),
               (1, _plain(sheet.get("appearance")))]
    points: dict[str, int] = {}
    why: dict[str, list[str]] = {}
    for table, prefix in ((TYPE_WORDS, "type:"), (STYLE_WORDS, "style:")):
        for name, stems in table.items():
            for weight, text in weighed:
                hits = _found(text, stems)
                if hits:
                    points[prefix + name] = points.get(prefix + name, 0) + weight * len(hits)
                    why.setdefault(name, []).extend(h for h in hits if h not in why.get(name, []))
    types = sorted((k[5:] for k in points if k.startswith("type:")), key=lambda n: (-points["type:" + n], n))[:3]
    styles = sorted((k[6:] for k in points if k.startswith("style:")), key=lambda n: (-points["style:" + n], n))
    return {"types": types, "style": styles[0] if styles else "", "why": {k: why[k][:3] for k in [*types, *styles[:1]]}}


def seed_of(key: str, n: int) -> str:
    digest = hashlib.sha256(f"{key}|{n}".encode("utf-8")).digest()
    return ",".join(str(int.from_bytes(digest[i:i + 2], "big")) for i in range(0, 8, 2))


class Cast:
    def __init__(self, svc: "Services"):
        self.svc = svc

    def team(self, key: str, types: list[str]) -> list[dict[str, Any]]:
        """Six sets that suit the types, out of the random-battle sets; the same key gives the same six."""
        pool: dict[str, tuple[dict[str, Any], list[str]]] = {}
        for n in range(48 if types else 1):
            drawn = self.svc.random_team("gen9randombattle", seed_of(key, n))
            for one, seen in zip(drawn["sets"], self._types(drawn)):
                pool.setdefault(one["species"], (one, seen))
            if not types:
                return drawn["sets"]
        chosen: list[str] = []
        room = {t: n for t, n in zip(types, (3, 2, 1))}
        for t in types:
            for name, (_, own) in pool.items():
                if room[t] and name not in chosen and t in own:
                    chosen.append(name)
                    room[t] -= 1
        used = [t for name in chosen for t in pool[name][1]]
        for name, (_, own) in sorted(pool.items(), key=lambda kv: sum(used.count(t) for t in kv[1][1])):
            if len(chosen) >= 6:
                break
            if name not in chosen:
                chosen.append(name)
        return [pool[name][0] for name in chosen[:6]]

    def _types(self, drawn: dict[str, Any]) -> list[list[str]]:
        rows = drawn.get("pokemon") or self.svc.team_summary(drawn["sets"], "gen9nationaldexag")
        return [list(r.get("types") or []) for r in rows]

    def _portrait(self, sheet: dict[str, Any], trainer_id: str, uri: str) -> str:
        """The portrait as one of the app's own pictures; "" when there is none to read."""
        source = sheet.get("portrait") or ""
        if not source:
            return ""
        try:
            data = Path(source).read_bytes()
        except (OSError, ValueError):
            return ""
        try:
            return self.svc.avatar_from_photo(data, mode="upload", kind="image", source=uri, title=sheet["name"], trainer_id="")["avatar"]
        except SilverError:
            return ""

    @staticmethod
    def notes(sheet: dict[str, Any]) -> str:
        return "\n\n".join(sheet[k] for k in ("summary", "description", "personality", "appearance", "clothes", "speech") if sheet.get(k))[:4000]

    @staticmethod
    def origin(trainer: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Where a trainer came from, in what the screens need: the address, the app, the moment of the story and why its team is that one."""
        source = trainer.get("source") or {}
        if not source.get("uri") and not source.get("sheet"):
            return None
        uri, sheet = str(source.get("uri") or ""), source.get("sheet") or {}
        return {"uri": uri, "app": uri[8:].split("/", 1)[0] if uri.startswith("hoard://") else "", "revision": str(source.get("revision") or ""),
                "name": str(sheet.get("name") or ""), "at": sheet.get("at"), "mood": source.get("mood") or {}}

    def of(self, uri: str) -> Optional[dict[str, Any]]:
        """The trainer made from this character, if there is one."""
        row = self.svc.store.db.one("SELECT id FROM trainers WHERE deleted_at IS NULL AND json_extract(source_json, '$.uri') = ?", (uri,)) if uri else None
        return self.svc.store.trainer(row["id"]) if row else None

    def create(self, character: Any, *, uri: str = "", revision: str = "", format_: str = "", ai_level: str = "") -> dict[str, Any]:
        """A trainer from a character. The one already made from that character comes back as it is, with what has changed since."""
        raw = json.loads(character) if isinstance(character, str) and character.lstrip().startswith("{") else character
        sheet = clean(raw)
        uri = uri or str((raw or {}).get("uri") or "") if isinstance(raw, dict) else uri
        revision = revision or str((raw or {}).get("revision") or "") if isinstance(raw, dict) else revision
        if uri.startswith(f"hoard://{APP_ID}/"):
            raise SilverError("invalid", "That character is already a trainer here.")
        known = self.of(uri)
        if known:
            return {"trainer": self.svc.trainer_get(known["id"]), "existing": True, **self.compare(known, sheet, revision)}
        mood = temperament(sheet)
        team = self.team(uri or sheet["name"], mood["types"])
        made = self.svc.trainer_create(name=sheet["name"], title=(sheet.get("role") or "")[:60], team=team, format_=format_, ai_level=ai_level,
                                       ai_style=mood["style"], avatar=self._portrait(sheet, "", uri), notes=self.notes(sheet), tags=["cast"],
                                       dialogue=dict(zip(("intro", "win", "lose"), sheet.get("quotes") or [])))
        self.svc.store.update_trainer(made["id"], {"source": {"uri": uri, "revision": revision, "sheet": sheet, "mood": mood}})
        return {"trainer": self.svc.trainer_get(made["id"]), "existing": False, "changes": []}

    # ------------------------------------------------------------ the characters the other apps have
    def listing(self, query: str = "") -> dict[str, Any]:
        """The characters of the other apps, with the trainer each one already has here and whether its sheet has changed since."""
        found = f"&q={quote(query, safe='')}" if query else ""
        status, body = fetch(f"{family._hub()}/api/things?type=character&limit=500{found}", timeout=10.0, headers=family._headers())
        rows = body.get("things") if status == 200 and isinstance(body, dict) else None
        if rows is None:
            return {"characters": [], "hub": False}
        made = {}
        for row in self.svc.store.db.query("SELECT id, name, avatar, source_json FROM trainers WHERE deleted_at IS NULL AND json_extract(source_json, '$.uri') <> ''"):
            source = json.loads(row["source_json"])
            made[source["uri"].split("#", 1)[0]] = {"id": row["id"], "name": row["name"], "avatar_url": self.svc.avatar_url(row["avatar"] or ""), "revision": source.get("revision") or ""}
        out = []
        for row in rows:
            if row.get("app") == APP_ID:
                continue
            trainer = made.get(row["uri"])
            out.append({**{k: row.get(k) for k in ("uri", "app", "app_name", "title", "summary", "updated", "revision", "project")},
                        "trainer": {k: trainer[k] for k in ("id", "name", "avatar_url")} if trainer else None,
                        "changed": bool(trainer and trainer["revision"] and row.get("revision") and trainer["revision"] != row["revision"])})
        return {"characters": out, "hub": True}

    def bring(self, uris: list[str], *, ai_level: str = "", format_: str = "", cup: bool = False, title: str = "", lang: str = "es") -> dict[str, Any]:
        """Several characters at once as trainers, and a cup between them if asked. One that cannot be read does not stop the others."""
        trainers, failed = [], []
        for uri in dict.fromkeys(uris):
            try:
                known = self.of(uri)
                if known:
                    trainers.append({"id": known["id"], "name": known["name"], "uri": uri, "existing": True})
                    continue
                sheet, revision = self.current(uri)
                made = self.create(sheet, uri=uri, revision=revision, ai_level=ai_level, format_=format_)["trainer"]
                self.tell_world(made, uri)
                trainers.append({"id": made["id"], "name": made["name"], "uri": uri, "existing": False})
            except SilverError as exc:
                failed.append({"uri": uri, "error": exc.message})
        out: dict[str, Any] = {"trainers": trainers, "failed": failed}
        if cup:
            if len(trainers) < 2:
                raise SilverError("invalid", "A cup needs at least two characters.", hint="; ".join(f["error"] for f in failed[:2]) or None)
            out["cup"] = {k: v for k, v in self.svc.cups.create(trainer_ids=[t["id"] for t in trainers], title=title, lang=lang).items() if k in ("id", "title", "status")}
        return out

    @staticmethod
    def tell_world(trainer: dict[str, Any], uri: str) -> None:
        """The Hub keeps which character each thing came from; what it makes itself (a conversion) it already knows."""
        fetch(f"{family._hub()}/api/world/made", {"result": {"uri": f"hoard://{APP_ID}/trainer/{trainer['id']}", "type": "character", "title": trainer["name"]}, "from": uri},
              timeout=4.0, headers=family._headers())

    # ------------------------------------------------------------ when the character changes
    def compare(self, trainer: dict[str, Any], sheet: dict[str, Any], revision: str = "") -> dict[str, Any]:
        """What changed in the character since the trainer was made or last brought up to date, as changes of the trainer."""
        old = (trainer.get("source") or {}).get("sheet") or {}
        changes: list[dict[str, Any]] = []
        for key, path in (("name", "name"), ("role", "title")):
            if sheet.get(key) and sheet.get(key) != old.get(key):
                changes.append({"path": path, "after": sheet[key][:60]})
        if self.notes(sheet) != self.notes(old):
            changes.append({"path": "notes", "after": self.notes(sheet)})
        before, after = temperament(old), temperament(sheet)
        if after["style"] and after["style"] != before["style"]:
            changes.append({"path": "ai_style", "after": after["style"], "reason": ", ".join(after["why"].get(after["style"], []))})
        was, now = old.get("traits") or {}, sheet.get("traits") or {}
        looks = any(was.get(p) != now.get(p) for p in LOOK) if was and now else sheet.get("portrait") != old.get("portrait")
        if sheet.get("portrait") and looks:
            changes.append({"path": "avatar", "portrait": sheet["portrait"]})
        return {"changes": changes, "new_quotes": [q for q in sheet.get("quotes", []) if q not in (old.get("quotes") or [])],
                "sheet": sheet, "revision": revision}

    def current(self, uri: str) -> tuple[dict[str, Any], str]:
        """The character as its app has it now, through the Hub."""
        status, body = fetch(f"{family._hub()}/api/things/material?uri={quote(uri, safe='')}&type=character%2Fjson", timeout=30.0, headers=family._headers())
        if status != 200 or not isinstance(body, dict) or not body.get("ok"):
            raise SilverError("unavailable" if status != 404 else "not_found", "The character could not be read from its app.",
                              hint="Open Hoard Hub and the app the character lives in, and try again.")
        value = body.get("json") if body.get("json") is not None else body.get("text")
        if value is None and body.get("path"):
            value = Path(body["path"]).read_text(encoding="utf-8")
        return clean(value), str(body.get("revision") or "")

    def refresh(self, trainer_id: str, *, character: Any = None, revision: str = "") -> dict[str, Any]:
        """Read the character again and leave what changed as a proposal on the trainer."""
        trainer = self.svc.store.trainer(trainer_id)
        source = trainer.get("source") or {}
        if not source.get("uri") and character is None:
            raise SilverError("invalid", "This trainer does not come from a character.")
        sheet, revision = (clean(character), revision) if character is not None else self.current(source["uri"])
        found = self.compare(trainer, sheet, revision)
        proposal = None
        changes = []
        for change in found["changes"]:
            if "portrait" in change:
                avatar = self._portrait(sheet, trainer_id, source.get("uri") or "")
                if not avatar:
                    continue
                change = {"path": "avatar", "after": avatar}
            changes.append(change)
        self.svc.store.update_trainer(trainer_id, {"source": {**source, "revision": revision or source.get("revision") or "", "sheet": sheet, "mood": temperament(sheet)}})
        proposals = getattr(self.svc, "proposals", None)
        if changes and proposals is not None:
            opened = proposals.open(f"hoard://silver/trainer/{trainer_id}", "Poner al día con su ficha", agent="silver", bind=False)
            proposals.add(opened["id"], changes)
            ready = proposals.ready(opened["id"], sheet["name"])
            proposal = ready.get("proposal") or ready
        return {"trainer_id": trainer_id, "changed": len(changes), "new_quotes": found["new_quotes"], "revision": revision,
                "proposal": {k: proposal[k] for k in ("id", "uri", "counts") if k in proposal} if proposal else None}
