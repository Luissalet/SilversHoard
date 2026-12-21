"""Tools of the characters of your stories as trainers, and of the battles and cups told in prose."""

from __future__ import annotations

from typing import Any, Literal, Union

from pydantic import BaseModel, Field

from . import chronicle
from .errors import SilverError
from .hoard_link.agentkit import Tool, ann

R, W = ann(read_only=True), ann(draft_safe=True)


class CastListArgs(BaseModel):
    query: str = Field("", max_length=120)


class FromCharacterArgs(BaseModel):
    character: Union[dict[str, Any], str, None] = Field(None, description="The character: {name, role, description, appearance, personality, speech, quotes, portrait}. Empty = read it from uri.")
    uri: str = Field("", max_length=300, description="Its address in the family (hoard://…, with #at:<moment> for a moment of the story): the trainer remembers it and can be brought up to date later.")
    revision: str = Field("", max_length=120)
    ai_level: Literal["", "random", "easy", "normal", "hard", "expert", "master", "neural"] = ""
    format: str = Field("", max_length=120)


class RefreshArgs(BaseModel):
    id: str = Field(..., min_length=1, max_length=80, description="The trainer.")


class BringArgs(BaseModel):
    uris: list[str] = Field(..., min_length=1, max_length=64, description="Addresses of characters, from cast_list.")
    cup: bool = Field(False, description="Also start a cup between them.")
    title: str = Field("", max_length=80, description="The cup's title.")
    ai_level: Literal["", "random", "easy", "normal", "hard", "expert", "master", "neural"] = ""
    format: str = Field("", max_length=120)
    lang: Literal["es", "en"] = "es"


class TellArgs(BaseModel):
    id: str = Field(..., min_length=1, max_length=80)
    lang: Literal["es", "en"] = "es"


def _from_character(s: Any, a: FromCharacterArgs) -> Any:
    if a.character:
        return s.cast.create(a.character, uri=a.uri, revision=a.revision, format_=a.format, ai_level=a.ai_level)
    if not a.uri:
        raise SilverError("invalid", "Give character or uri.")
    sheet, revision = s.cast.current(a.uri)
    out = s.cast.create(sheet, uri=a.uri, revision=revision, format_=a.format, ai_level=a.ai_level)
    if not out["existing"]:
        s.cast.tell_world(out["trainer"], a.uri)
    return out


def _tell_battle(s: Any, a: TellArgs) -> Any:
    b = s.store.battle(a.id)
    return {"id": a.id, "title": b.get("title") or "", "markdown": chronicle.tell(b, a.lang)}


def told_cup(s: Any, id_: str, lang: str) -> str:
    def battle_of(ident: str) -> Any:
        try:
            return s.store.battle(ident) if ident else None
        except SilverError:
            return None
    return chronicle.tell_cup(s.store.cup(id_), battle_of, lang)


def _tell_cup(s: Any, a: TellArgs) -> Any:
    return {"id": a.id, "title": s.store.cup(a.id)["title"], "markdown": told_cup(s, a.id, a.lang)}


TOOLS = [
    Tool("cast_list", "Characters of the other apps (a novel's cast), with their trainer here if they have one. Reparto.\n"
                      "changed=true: the character's sheet is newer than its trainer; trainer_refresh_character proposes what changed.\n"
                      "Sinónimos: personajes de mi novela, reparto, elenco", CastListArgs, R, lambda s, a: s.cast.listing(a.query), 30.0),
    Tool("cast_bring", "Make trainers of several characters at once and, with cup, a cup between them. Traer personajes.\n"
                       "The words of each sheet choose the team's types and the AI's style; the same character always gets the same team.\n"
                       "Sinónimos: copa de mi novela, que luchen mis personajes", BringArgs, W,
         lambda s, a: s.cast.bring(a.uris, ai_level=a.ai_level, format_=a.format, cup=a.cup, title=a.title, lang=a.lang), 180.0),
    Tool("trainer_from_character", "Make a trainer from a character: team, style, portrait and quotes from its sheet. Personaje a entrenador.\n"
                                   "Give the character itself or its family address. An existing trainer of that character comes back with what changed.\n"
                                   "Sinónimos: convertir personaje, protagonista", FromCharacterArgs, W, _from_character, 120.0),
    Tool("trainer_refresh_character", "Read a trainer's character again and leave what changed as a proposal. Poner al día con su ficha.\n"
                                      "Only what the character changed is proposed; what you edited in the trainer stays.", RefreshArgs, W, lambda s, a: s.cast.refresh(a.id), 60.0),
    Tool("battle_tell", "A finished battle told in prose, from its log: openings, knock-outs, turning point. Crónica del combate.\n"
                        "No language model. Markdown, with a table of knock-outs and damage.\nSinónimos: narrar combate, relato, crónica", TellArgs, R, _tell_battle),
    Tool("cup_tell", "A cup told round by round, with the final at length. Crónica de la copa.\nSinónimos: narrar torneo, relato de la copa", TellArgs, R, _tell_cup),
]
