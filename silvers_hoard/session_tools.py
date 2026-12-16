"""Tools of game sessions (reserved in another app, played here, saved back there) and replay notes."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .agent_tools import IdArg, R, W, D, _d
from .hoard_link.agentkit import Tool


class Ref(BaseModel):
    uri: str = Field(..., min_length=1, max_length=1000)
    locator: Optional[str] = Field(None, max_length=300)
    revision: str = Field(..., min_length=1, max_length=200)


class Scope(BaseModel):
    model_config = ConfigDict(extra="allow")
    sphere: str = Field(..., min_length=1, max_length=80)


class PreparePayload(BaseModel):
    model_config = ConfigDict(extra="allow")
    game: Ref
    session_key: str = Field(..., min_length=1, max_length=200, description="Identity of the reservation in the app that made it; sending it again updates the same battle.")
    format: str = Field(..., min_length=1, max_length=120, description="A format id or words: OU, gen9ou, dobles, tiempo real...")
    caption: Optional[str] = Field(None, max_length=200, description="What the reservation is called.")
    start: Optional[str] = Field(None, max_length=60, description="ISO 8601 with offset.")
    end: Optional[str] = Field(None, max_length=60)
    state: Optional[Literal["planned", "cancelled"]] = Field(None, description="cancelled keeps the battle aside until the reservation is planned again.")


class PrepareArgs(BaseModel):
    v: Literal[1]
    request_id: str = Field(..., min_length=1, max_length=200)
    flow_id: str = Field(..., min_length=1, max_length=200)
    origin: Ref
    scope: Scope
    project: Ref
    payload: PreparePayload


class DeliveryArgs(BaseModel):
    request_id: str = Field(..., min_length=1, max_length=200)


class SessionsArgs(BaseModel):
    status: Literal["", "prepared", "playing", "played"] = ""
    limit: int = Field(50, ge=1, le=200)


class SessionPlayArgs(BaseModel):
    id: str = Field(..., min_length=1, max_length=80, description="The prepared battle.")
    trainer_id: str = Field("", max_length=80, description="Empty: the trainer the person played last.")
    rival_id: str = Field("", max_length=80, description="Empty: one of the saved trainers, at random.")
    lang: Literal["es", "en"] = "en"


class SessionSaveArgs(BaseModel):
    id: str = Field(..., min_length=1, max_length=80, description="Any battle of the session.")
    minutes: int = Field(0, ge=0, le=1440, description="0 keeps the time played in the battles.")


class RecentArgs(BaseModel):
    query: str = Field("", max_length=120)
    limit: int = Field(20, ge=1, le=100)


class AttachArgs(BaseModel):
    id: str = Field(..., min_length=1, max_length=80, description="A finished battle.")
    session: str = Field(..., min_length=10, max_length=1000, description="The session's family address (game_sessions_recent lists them).")


class MarkSaveArgs(BaseModel):
    id: str = Field("", max_length=80, description="An existing note: changes its title and text.")
    battle_id: str = Field("", max_length=80)
    position: int = Field(0, ge=0, le=1_000_000, description="The turn, or the tick (30 per second) of a real-time replay.")
    title: str = Field("", max_length=160)
    note: str = Field("", max_length=4000)


class MarksArgs(BaseModel):
    battle_id: str = Field("", max_length=80)
    query: str = Field("", max_length=160)
    limit: int = Field(200, ge=1, le=500)


def _of(s: Any, battle_id: str) -> str:
    from .errors import SilverError
    row = s.play_sessions.of_battle(battle_id)
    if not row:
        raise SilverError("not_found", "That battle does not belong to a game session.")
    return row["id"]


TOOLS = [
    Tool("prepare_game_session", _d("Prepare the battle of a reserved game session and return its address. Preparar partida reservada.",
         "Family contract, version 1. The battle waits with the reservation's format and time until somebody picks the teams and plays it, and keeps "
         "the same address before, during and after. The same origin and session_key update that battle; the same request_id returns the same answer. "
         "When it ends, its minutes and replay go back to the session.", synonyms="reserva de partida, dejar lista la partida"),
         PrepareArgs, W, lambda s, a: s.play_sessions.prepare(a.model_dump(exclude_none=True)), 60.0),
    Tool("family_delivery_get", _d("The saved answer of a family delivery by its request_id. Estado de una entrega.", synonyms="recuperar entrega"),
         DeliveryArgs, R, lambda s, a: s.play_sessions.delivery_get(a.request_id)),
    Tool("game_sessions_list", _d("Battles prepared by a reservation, being played or already played. Partidas reservadas.",
                                  synonyms="sesiones de juego, qué tengo preparado"), SessionsArgs, R,
         lambda s, a: {"sessions": s.play_sessions.list(a.status, a.limit)}),
    Tool("game_session_play", _d("Start a prepared battle now with the usual trainer and a saved rival. Jugar la partida reservada.",
                                 "battle_start with battle_id starts it with the seats and rules you choose instead.", synonyms="empezar sesión"),
         SessionPlayArgs, W, lambda s, a: s.play_sessions.play(a.id, trainer_id=a.trainer_id, rival_id=a.rival_id, lang=a.lang), 180.0),
    Tool("game_session_save", _d("Send a played session back: minutes, replay and turns. Guardar la partida en su sesión.",
                                 "It is sent by itself when the battle ends; use it to retry or to correct the minutes. Sending it again updates the same session.",
                                 synonyms="registrar tiempo jugado, enviar repetición"),
         SessionSaveArgs, W, lambda s, a: s.play_sessions.deliver(_of(s, a.id), minutes=a.minutes), 120.0),
    Tool("game_sessions_recent", _d("Sessions logged in the game library that a replay can join. Sesiones de juego recientes.", synonyms="diario de partidas"),
         RecentArgs, R, lambda s, a: s.play_sessions.recent_game_sessions(a.query, a.limit), 60.0),
    Tool("battle_attach_session", _d("Attach a finished battle's replay and its turns to a logged game session. Vincular repetición a una sesión.",
                                     synonyms="añadir repetición a la partida"), AttachArgs, W, lambda s, a: s.play_sessions.attach(a.id, a.session), 60.0),
    Tool("battle_turns", _d("The turns of a battle, each with its own address, moves and knockouts. Turnos de una repetición.",
                            "Turn-based battles list every turn (locator turn:N); real-time ones list the knockouts (locator tick:N, 30 per second, three seconds before).",
                            synonyms="enlace al turno, cuarto turno"), IdArg, R, lambda s, a: s.play_sessions.turns(a.id)),
    Tool("replay_mark_save", _d("Note a moment of a replay, or change a note's title and text. Guardar momento de una repetición.",
                                "The note has its own address and opens the battle at that turn. The notes of a session's battle are the turns it highlights.",
                                synonyms="marcador, apuntar turno, cuaderno"), MarkSaveArgs, W,
         lambda s, a: s.play_sessions.mark_save(a.battle_id, position=a.position, title=a.title, note=a.note, id_=a.id)),
    Tool("replay_marks", _d("The noted moments of the replays, or of one battle. Cuaderno de repeticiones.", synonyms="marcadores, momentos guardados"),
         MarksArgs, R, lambda s, a: s.play_sessions.marks_view(a.battle_id, a.query, a.limit)),
    Tool("replay_mark_get", _d("One noted moment by its id. Ver momento guardado."), IdArg, R, lambda s, a: s.play_sessions.mark_get(a.id)),
    Tool("replay_mark_remove", _d("Remove a noted moment; the battle stays. Quitar momento guardado."), IdArg, D, lambda s, a: s.play_sessions.mark_remove(a.id)),
]
