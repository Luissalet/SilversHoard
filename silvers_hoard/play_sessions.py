"""Game sessions and replay notes.

A game app of the family reserves a time to play and asks this app to prepare the battle (``prepare_game_session``). The battle keeps
the reservation's identity: the same address before, during and after playing. When it ends, its minutes and its replay (turn by turn,
each turn with its own address) go back to the session that reserved it. Any other finished battle can be attached to a session too.

Replay notes are the moments of a replay somebody wants to come back to: they have an address and are the turns a session highlights."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import random
import re
import threading
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import quote, unquote

from .errors import SilverError
from .hoard_link import family
from .hoard_link._famsvc import call_tool, is_unavailable

log = logging.getLogger("silver")

SCHEMA = """
CREATE TABLE play_sessions (
  id TEXT PRIMARY KEY,
  origin_uri TEXT NOT NULL,
  session_key TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'prepared',
  request_json TEXT NOT NULL DEFAULT '{}',
  result_json TEXT NOT NULL DEFAULT '{}',
  revision INTEGER NOT NULL DEFAULT 1,
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL
);
CREATE UNIQUE INDEX play_sessions_origin ON play_sessions(origin_uri, session_key);
CREATE TABLE play_session_battles (
  battle_id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  position INTEGER NOT NULL DEFAULT 0,
  started_at REAL,
  ended_at REAL,
  sent_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX play_session_battles_session ON play_session_battles(session_id, position);
CREATE TABLE family_deliveries (
  request_id TEXT PRIMARY KEY,
  operation TEXT NOT NULL,
  fingerprint TEXT NOT NULL,
  response_json TEXT NOT NULL,
  created_at REAL NOT NULL
);
CREATE TABLE replay_marks (
  id TEXT PRIMARY KEY,
  battle_id TEXT NOT NULL,
  mode TEXT NOT NULL DEFAULT 'classic',
  position INTEGER NOT NULL DEFAULT 0,
  title TEXT NOT NULL DEFAULT '',
  note TEXT NOT NULL DEFAULT '',
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL
);
CREATE INDEX replay_marks_battle ON replay_marks(battle_id, position)
"""

GAME_APP = "gamerhoard"
MAX_TURNS = 400
TICKS = 30
REALTIME = re.compile(r"tiempo\s*real|real[\s-]*time|leyendas|legends|z-?a\b", re.I)
STAMP = re.compile(r"^\[(\d+(?:\.\d+)?)\] (.*)$")


def _norm(value: Any) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(value or "")).casefold() if c.isalnum())


def _hash(*parts: Any) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:24]


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _when(text: Any) -> Optional[float]:
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _ref(value: Any) -> bool:
    return isinstance(value, dict) and bool(value.get("uri")) and bool(value.get("revision"))


def battle_uri(id_: str) -> str:
    return f"hoard://silver/battle/{quote(id_, safe='')}"


def game_id(uri: Any) -> str:
    match = re.match(rf"^hoard://{GAME_APP}/game/([^/?#]+)$", str(uri or ""))
    return unquote(match.group(1)) if match else ""


def session_uri(game: str, session: str) -> str:
    pair = json.dumps([game, session], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return f"hoard://{GAME_APP}/session/" + base64.urlsafe_b64encode(pair).decode().rstrip("=")


# ------------------------------------------------------------ the turns of a replay
def replay_turns(battle: dict[str, Any]) -> list[dict[str, Any]]:
    """Every turn of a turn-based replay, or the knockouts of a real-time one, with the locator that opens the battle right there."""
    if battle.get("mode") == "realtime":
        return _moments(battle)
    out: list[dict[str, Any]] = []
    for line in str(battle.get("log_text") or "").splitlines():
        parts = line.split("|")
        if len(parts) < 3:
            continue
        command = parts[1]
        if command == "turn" and parts[2].isdigit():
            n = int(parts[2])
            out.append({"turn": n, "index": n - 1, "locator": f"turn:{n}", "moves": [], "faints": []})
        elif out and command == "move" and len(parts) > 3:
            out[-1]["moves"].append({"side": parts[2][:2], "pokemon": parts[2].partition(": ")[2], "move": parts[3]})
        elif out and command == "faint":
            out[-1]["faints"].append({"side": parts[2][:2], "pokemon": parts[2].partition(": ")[2]})
    return out


def _moments(battle: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for line in str(battle.get("log_text") or "").splitlines():
        stamp = STAMP.match(line)
        if not stamp or " fainted" not in stamp.group(2):
            continue
        seconds = float(stamp.group(1))
        tick = max(0, int(seconds * TICKS) - 3 * TICKS)
        out.append({"tick": tick, "index": len(out), "locator": f"tick:{tick}", "seconds": seconds, "text": stamp.group(2)})
    return out


def session_turns(turns: list[dict[str, Any]], marks: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    """The turns a session keeps: every one of them, each with its place, and a label on the noted ones and the knockouts."""
    noted = {m["position"]: m["title"] for m in marks}
    if mode == "realtime":
        rows = {t["tick"]: {**t, "label": t["text"]} for t in turns}
        for at, title in noted.items():
            rows[at] = {"tick": at, "locator": f"tick:{at}", "label": title or rows.get(at, {}).get("label", "")}
        return [{**rows[k], "index": n} for n, k in enumerate(sorted(rows)[:MAX_TURNS])]
    out = []
    for t in turns[:MAX_TURNS]:
        label = noted.get(t["turn"]) or (("K. O. " + ", ".join(f["pokemon"] for f in t["faints"])) if t["faints"] else "")
        out.append({**t, "label": label, "noted": t["turn"] in noted})
    return out


class PlaySessions:
    def __init__(self, services: Any):
        self.s = services
        self.db = services.store.db
        self._guard = threading.RLock()
        self._sending: set[str] = set()

    # ------------------------------------------------------------ rows
    def _row(self, row: Any) -> Optional[dict[str, Any]]:
        if row is None:
            return None
        out = dict(row)
        out["request"] = json.loads(out.pop("request_json") or "{}")
        out["result"] = json.loads(out.pop("result_json") or "{}")
        return out

    def _session(self, id_: str) -> dict[str, Any]:
        row = self._row(self.db.one("SELECT * FROM play_sessions WHERE id = ?", (id_,)))
        if not row:
            raise SilverError("not_found", f"Session not found: {id_}")
        return row

    def _battles(self, session_id: str) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT * FROM play_session_battles WHERE session_id = ? ORDER BY position", (session_id,))
        return [{**dict(r), "sent": json.loads(r["sent_json"] or "{}")} for r in rows]

    def of_battle(self, battle_id: str) -> Optional[dict[str, Any]]:
        link = self.db.one("SELECT session_id FROM play_session_battles WHERE battle_id = ?", (battle_id,))
        return self._session(link["session_id"]) if link else None

    def _save_result(self, id_: str, **changes: Any) -> dict[str, Any]:
        with self._guard:
            row = self._session(id_)
            result = {**row["result"], **changes}
            self.db.execute("UPDATE play_sessions SET result_json = ?, updated_at = ? WHERE id = ?",
                            (json.dumps(result, ensure_ascii=False), time.time(), id_))
        return result

    def view(self, battle_id: str) -> Optional[dict[str, Any]]:
        """What the battle's screen shows of its session: the reservation, where it stands and what the other app answered."""
        row = self.of_battle(battle_id)
        return self._view(row) if row else None

    def _view(self, row: dict[str, Any]) -> dict[str, Any]:
        request, result = row["request"], row["result"]
        payload = request.get("payload") or {}
        battles = self._battles(row["id"])
        return {"id": row["id"], "status": row["status"], "title": payload.get("caption") or "", "start": payload.get("start") or "",
                "end": payload.get("end") or "", "format": payload.get("format") or "", "session_key": row["session_key"], "cancelled": payload.get("state") == "cancelled",
                "origin": request.get("origin"), "game": payload.get("game"), "battles": [b["battle_id"] for b in battles],
                "minutes": result.get("minutes") or self._minutes(battles), "delivery": result.get("delivery") or "",
                "error": result.get("error") or "", "session": result.get("session"), "attached": sum(1 for b in battles if b["sent"].get("result"))}

    def list(self, status: str = "", limit: int = 50) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT * FROM play_sessions WHERE (? = '' OR status = ?) ORDER BY updated_at DESC LIMIT ?", (status, status, limit))
        views = [self._view(self._row(r)) for r in rows]
        return sorted(views, key=lambda v: _when(v["start"]) or 0) if status == "prepared" else views

    # ------------------------------------------------------------ what other apps send
    def delivery_get(self, request_id: str) -> dict[str, Any]:
        row = self.db.one("SELECT response_json FROM family_deliveries WHERE request_id = ?", (request_id,))
        return json.loads(row["response_json"]) if row else {"status": "missing", "request_id": request_id}

    def receive(self, operation: str, request: dict[str, Any], work: Any) -> dict[str, Any]:
        """One delivery of the family contract: the same request gets the same answer, also after a lost reply."""
        request_id = str(request.get("request_id") or "")
        failed = lambda code, retry=False: {"status": "failed", "request_id": request_id, "code": code, "retryable": retry}  # noqa: E731
        if request.get("v") != 1 or not request_id or not _ref(request.get("origin")) or not isinstance(request.get("payload"), dict):
            return failed("invalid_arguments")
        mark = _hash(operation, request)
        with self._guard:
            saved = self.db.one("SELECT fingerprint, response_json FROM family_deliveries WHERE request_id = ?", (request_id,))
            if saved:
                return json.loads(saved["response_json"]) if saved["fingerprint"] == mark else failed("request_mismatch")
            try:
                result, details = work(request)
            except SilverError as exc:
                return failed(exc.code or "failed", exc.status >= 500)
            response = {"status": "done", "request_id": request_id, "result": result, "outputs": [result], "details": details}
            self.db.insert("family_deliveries", {"request_id": request_id, "operation": operation, "fingerprint": mark,
                                                 "response_json": json.dumps(response, ensure_ascii=False), "created_at": time.time()})
        return response

    def prepare(self, request: dict[str, Any]) -> dict[str, Any]:
        return self.receive("prepare_game_session", request, self._prepare)

    def _prepare(self, request: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        payload = request["payload"]
        key, text = str(payload.get("session_key") or "").strip(), str(payload.get("format") or "").strip()
        if not key or not text or not _ref(payload.get("game")):
            raise SilverError("invalid_arguments", "game, session_key and format are needed.")
        fmt, mode = self.resolve_format(text)
        now = time.time()
        title = str(payload.get("caption") or "")[:120]
        status = "cancelled" if payload.get("state") == "cancelled" else "prepared"
        row = self._row(self.db.one("SELECT * FROM play_sessions WHERE origin_uri = ? AND session_key = ?", (request["origin"]["uri"], key)))
        battle = None
        if row:
            for link in self._battles(row["id"]):
                try:
                    battle = self.s.store.battle(link["battle_id"])
                    break
                except SilverError:
                    self.db.execute("DELETE FROM play_session_battles WHERE battle_id = ?", (link["battle_id"],))
        if battle is None:
            human = self._usual_trainer()
            battle_id = self.s.store.add_battle({
                "kind": "play", "mode": mode, "status": status, "format": fmt, "rules": [], "level_rules": {}, "title": title,
                "p1": {"trainer_id": human.get("id", ""), "name": human.get("name", ""), "avatar": human.get("avatar", ""),
                       "avatar_url": self.s.avatar_url(human.get("avatar", "")), "human": True},
                "p2": {"trainer_id": "", "name": "", "avatar": "", "avatar_url": "", "human": False}, "replay": {}})
        else:
            battle_id = battle["id"]
            if battle["status"] in ("prepared", "cancelled") and not battle.get("log_text"):
                self.s.store.update_battle(battle_id, {"format": fmt, "mode": mode, "title": title or battle.get("title") or "", "status": status})
                if row["status"] in ("prepared", "cancelled"):
                    self.db.execute("UPDATE play_sessions SET status = ? WHERE id = ?", (status, row["id"]))
        body = json.dumps(request, ensure_ascii=False)
        if row:
            revision = row["revision"] + 1
            self.db.execute("UPDATE play_sessions SET request_json = ?, revision = ?, updated_at = ? WHERE id = ?", (body, revision, now, row["id"]))
            session_id = row["id"]
        else:
            revision, session_id = 1, "ses_" + _hash(request["origin"]["uri"], key)
            self.db.insert("play_sessions", {"id": session_id, "origin_uri": request["origin"]["uri"], "session_key": key, "status": status,
                                             "request_json": body, "result_json": "{}", "revision": 1, "created_at": now, "updated_at": now})
        if battle is None:
            self.db.insert("play_session_battles", {"battle_id": battle_id, "session_id": session_id, "position": 0})
        self.s.emit("session.prepared", {"id": battle_id, "session": session_id, "title": title})
        return ({"uri": battle_uri(battle_id), "revision": str(revision)},
                {"url": f"/#/combate/{battle_id}", "format": fmt, "mode": mode, "session_key": key})

    def resolve_format(self, text: str) -> tuple[str, str]:
        """The format a free text names ("OU", "gen9ou", "dobles", "tiempo real"...), or the one set in Settings."""
        mode = "realtime" if REALTIME.search(text) else "classic"
        default = self.s.settings["default_format"]
        wanted = _norm(REALTIME.sub(" ", text))
        wanted = {"dobles": "doubles", "dobleslibre": "doubles", "libre": "", "todovale": "", "individual": "", "singles": ""}.get(wanted, wanted)
        if not wanted:
            return default, mode
        rows = self.s.formats().get("formats") or []
        ids = {_norm(r.get("id")): r["id"] for r in rows}
        if wanted in ids:
            return ids[wanted], mode
        named = {_norm(r.get("name")): r["id"] for r in rows}
        if wanted in named:
            return named[wanted], mode
        newest = sorted(rows, key=lambda r: -int(r.get("gen") or 0))
        for test in (lambda r: _norm(r["id"]).endswith(wanted), lambda r: wanted in _norm(r["id"]) or wanted in _norm(r.get("name"))):
            found = next((r["id"] for r in newest if test(r)), "")
            if found:
                return found, mode
        return default, mode

    # ------------------------------------------------------------ playing it
    def _usual_trainer(self) -> dict[str, Any]:
        """The trainer the person played last, else the first of their own."""
        for b in self.s.store.battles(limit=60):
            for side in ("p1", "p2"):
                seat = b.get(side) or {}
                if seat.get("human") and seat.get("trainer_id"):
                    try:
                        found = self.s.store.trainer(seat["trainer_id"])
                    except SilverError:
                        continue
                    if found.get("team"):
                        return found
        own = [t for t in self.s.store.trainers(origin="own", limit=50) or self.s.store.trainers(limit=50) if t.get("team")]
        return own[0] if own else {}

    def play(self, battle_id: str, *, trainer_id: str = "", rival_id: str = "", lang: str = "en") -> dict[str, Any]:
        """Start a prepared battle at once: the trainer the person usually plays against one of the saved rivals (or the chosen ones)."""
        battle = self.s.store.battle(battle_id)
        if battle["status"] != "prepared":
            return self.s.battle_get(battle_id)
        mine = trainer_id or (battle.get("p1") or {}).get("trainer_id") or self._usual_trainer().get("id") or self.s.trainer_random()["id"]
        if not rival_id:
            others = [t["id"] for t in self.s.store.trainers(limit=400) if t["id"] != mine and t.get("team")]
            rival_id = random.choice(others) if others else self.s.trainer_random()["id"]
        return self.s.battle_start(p1={"trainer_id": mine, "human": True}, p2={"trainer_id": rival_id, "human": False}, format_=battle["format"],
                                   mode=battle.get("mode") or "classic", lang=lang, battle_id=battle_id)

    def open_battle(self, values: dict[str, Any], battle_id: str = "") -> str:
        """Where a new battle is written: its own row, or the row a reservation prepared (the address it had is the one it keeps).
        A finished battle of a session gets a new one beside it."""
        if not battle_id:
            return self.s.store.add_battle(values)
        row = self.of_battle(battle_id)
        current = self.s.store.battle(battle_id)
        if current["status"] in ("live", "running"):
            raise SilverError("conflict", "That battle is already being played.")
        if current["status"] not in ("prepared", "failed"):
            if not row:
                raise SilverError("conflict", "That battle was not prepared for a session.")
            new_id = self.s.store.add_battle({**values, "title": values.get("title") or current.get("title") or ""})
            links = self._battles(row["id"])
            self.db.insert("play_session_battles", {"battle_id": new_id, "session_id": row["id"], "position": len(links), "started_at": time.time()})
            return new_id
        self.s.store.update_battle(battle_id, {**values, "title": values.get("title") or current.get("title") or ""})
        self.db.execute("UPDATE play_session_battles SET started_at = ? WHERE battle_id = ?", (time.time(), battle_id))
        if row:
            self.db.execute("UPDATE play_sessions SET status = 'playing', updated_at = ? WHERE id = ?", (time.time(), row["id"]))
        return battle_id

    def ended(self, battle_id: str) -> None:
        row = self.of_battle(battle_id)
        if not row:
            return
        self.db.execute("UPDATE play_session_battles SET ended_at = ? WHERE battle_id = ? AND ended_at IS NULL", (time.time(), battle_id))
        self.db.execute("UPDATE play_sessions SET status = 'played', updated_at = ? WHERE id = ?", (time.time(), row["id"]))
        if game_id(((row["request"].get("payload") or {}).get("game") or {}).get("uri")):
            self._save_result(row["id"], delivery="sending", error="")
            threading.Thread(target=self._deliver_quietly, args=(row["id"],), name="silver-session", daemon=True).start()

    # ------------------------------------------------------------ back to the game app
    @staticmethod
    def _minutes(battles: list[dict[str, Any]]) -> int:
        played = sum(max(0.0, (b["ended_at"] or b["started_at"] or 0) - (b["started_at"] or 0)) for b in battles)
        return max(1, round(played / 60)) if played else 0

    def _call(self, tool: str, args: dict[str, Any], *, start: bool) -> Any:
        res = call_tool(GAME_APP, tool, args, timeout_s=20)
        if not res["ok"] and start and is_unavailable(res):
            family._post(f"/api/apps/{GAME_APP}/start", {}, 30)
            for _ in range(20):
                time.sleep(1)
                res = call_tool(GAME_APP, tool, args, timeout_s=20)
                if res["ok"] or not is_unavailable(res):
                    break
        if not res["ok"]:
            raise SilverError("unavailable" if is_unavailable(res) else "refused", str(res.get("error") or "no answer"))
        data = res["data"]
        if isinstance(data, dict) and data.get("status") == "failed":
            raise SilverError("refused", str(data.get("code") or "failed"))
        return data

    def _deliver_quietly(self, session_id: str) -> None:
        try:
            self.deliver(session_id, start=False)
        except SilverError as exc:
            log.info("session %s not sent yet: %s", session_id, exc.message)
        except Exception:  # noqa: BLE001 - the battle is saved; the panel offers to send it again
            log.exception("session %s", session_id)

    def deliver(self, session_id: str, *, minutes: int = 0, start: bool = True) -> dict[str, Any]:
        """Log the session in the game app (time, duration, reservation) and attach each replay with its turns. Sending it again updates it."""
        row = self._session(session_id)
        with self._guard:
            if session_id in self._sending:
                return self._view(row)
            self._sending.add(session_id)
        try:
            payload = row["request"].get("payload") or {}
            game = game_id((payload.get("game") or {}).get("uri"))
            if not game:
                raise SilverError("invalid", "The app that reserved this session does not keep game sessions.")
            battles = [b for b in self._battles(session_id) if b["ended_at"]]
            if not battles:
                raise SilverError("conflict", "Nothing has been played in this session yet.")
            result = self._save_result(session_id, delivery="sending", error="")
            key = result.get("session_id")
            if not key:   # the person may have logged the time from the reservation already: the replay joins that one
                key = self._logged_session(game, row["session_key"], start=start)
                own = not key
                key = key or f"silver-{session_id}"
                result = self._save_result(session_id, session_id=key, own=own)
            if minutes:
                result = self._save_result(session_id, minutes=int(minutes))
            total = result.get("minutes") or self._minutes(battles) or 1
            if result.get("own") or minutes:
                logged = {"id": game, "sessionId": key, "minutes": total, "playedAt": _iso(battles[0]["started_at"] or battles[0]["ended_at"])}
                if result.get("own"):
                    logged["planKey"] = row["session_key"]
                self._call("gamer_log_session", logged, start=start)
            session = {"uri": session_uri(game, key), "revision": str(row["revision"])}
            for link in battles:
                answer = self._attach(self.s.store.battle(link["battle_id"]), session, row["request"], start=start)
                self.db.execute("UPDATE play_session_battles SET sent_json = ? WHERE battle_id = ?",
                                (json.dumps({"result": answer.get("result"), "request_id": answer.get("request_id")}, ensure_ascii=False), link["battle_id"]))
                session = {**session, **(answer.get("result") or {})}
            self._save_result(session_id, delivery="done", error="", session=session)
            self.s.emit("session.saved", {"id": battles[-1]["battle_id"], "session": session["uri"]})
        except SilverError as exc:
            self._save_result(session_id, delivery="pending" if exc.code == "unavailable" else "failed", error=exc.message)
            if start:
                raise
        except Exception as exc:
            self._save_result(session_id, delivery="failed", error=str(exc)[:200])
            raise
        finally:
            with self._guard:
                self._sending.discard(session_id)
        return self._view(self._session(session_id))

    def _logged_session(self, game: str, key: str, *, start: bool) -> str:
        found = self._call("gamer_reservation", {"id": game, "key": key}, start=start)
        return str(((found or {}).get("reservation") or {}).get("sessionId") or "")

    def _attach(self, battle: dict[str, Any], session: dict[str, Any], context: Optional[dict[str, Any]], *, start: bool) -> dict[str, Any]:
        uri = battle_uri(battle["id"])
        revision = _hash(battle.get("log_text") or "", battle.get("winner_side") or "")
        me = {"uri": uri, "revision": revision}
        rows = session_turns(replay_turns(battle), self.marks(battle["id"]), battle.get("mode") or "classic")
        turns = [{"index": t["index"], "source": {**me, "locator": t["locator"]}, **({"at_ms": int(t["tick"] * 1000 / TICKS)} if "tick" in t else {}),
                  **({"label": t["label"][:160]} if t.get("label") else {})} for t in rows]
        body = {"v": 1, "flow_id": (context or {}).get("flow_id") or f"silver-{battle['id']}", "origin": me,
                "scope": (context or {}).get("scope") or {"sphere": "personal"}, "project": (context or {}).get("project") or me,
                "payload": {"session": session, "replay": me, "turns": turns}}
        return self._call("attach_game_replay", {**body, "request_id": "silver-" + _hash(body)}, start=start)

    def recent_game_sessions(self, query: str = "", limit: int = 20) -> dict[str, Any]:
        """Sessions of the game app a finished battle can join."""
        data = self._call("gamer_sessions", {"limit": limit, **({"query": query} if query else {})}, start=True)
        rows = data.get("sessions") or data.get("entries") or data.get("items") or []
        out = []
        for r in rows:
            game = r.get("game") if isinstance(r.get("game"), dict) else {}
            gid, sid = str(r.get("gameId") or game.get("id") or ""), str(r.get("sessionId") or r.get("id") or "")
            if gid and sid:
                out.append({"uri": session_uri(gid, sid), "game": r.get("title") or r.get("gameTitle") or game.get("title") or "",
                            "played_at": r.get("playedAt") or "", "minutes": r.get("minutes") or 0, "notes": str(r.get("notes") or "")[:200]})
        return {"sessions": out}

    def attach(self, battle_id: str, session: str) -> dict[str, Any]:
        """Attach a finished battle's replay to a session already logged in the game app."""
        battle = self.s.store.battle(battle_id)
        if battle["status"] != "ended":
            raise SilverError("conflict", "Only a finished battle has a replay to attach.")
        if not str(session).startswith(f"hoard://{GAME_APP}/session/"):
            raise SilverError("invalid", "session is the address of a game session.")
        answer = self._attach(battle, {"uri": session, "revision": "1"}, None, start=True)
        replay = {**(battle.get("replay") or {}), "game_session": answer.get("result")}
        self.s.store.update_battle(battle_id, {"replay": replay})
        return {"battle_id": battle_id, "session": answer.get("result"), "request_id": answer.get("request_id")}

    # ------------------------------------------------------------ replay notes
    def marks(self, battle_id: str = "", query: str = "", limit: int = 500) -> list[dict[str, Any]]:
        rows = [dict(r) for r in self.db.query(
            "SELECT * FROM replay_marks WHERE (? = '' OR battle_id = ?) ORDER BY " + ("position" if battle_id else "updated_at DESC") + " LIMIT ?",
            (battle_id, battle_id, limit))]
        term = _norm(query)
        return [self._mark(m) for m in rows if not term or term in _norm(m["title"] + " " + m["note"])]

    @staticmethod
    def _mark(m: dict[str, Any]) -> dict[str, Any]:
        unit = "tick" if m["mode"] == "realtime" else "turn"
        return {**m, "uri": f"hoard://silver/moment/{m['id']}", "source": battle_uri(m["battle_id"]), "locator": f"{unit}:{m['position']}",
                "path": f"#/combate/{quote(m['battle_id'], safe='')}?{unit}={m['position']}"}

    def mark_get(self, id_: str) -> dict[str, Any]:
        row = self.db.one("SELECT * FROM replay_marks WHERE id = ?", (id_,))
        if not row:
            raise SilverError("not_found", f"Note not found: {id_}")
        return self._mark(dict(row))

    def marks_view(self, battle_id: str = "", query: str = "", limit: int = 200) -> dict[str, Any]:
        out = []
        for m in self.marks(battle_id, query, limit):
            try:
                out.append({**m, "battle": self.s.battle_card(self.s.store.battle(m["battle_id"]))})
            except SilverError:   # its battle was deleted
                self.db.execute("DELETE FROM replay_marks WHERE id = ?", (m["id"],))
        return {"marks": out}

    def mark_save(self, battle_id: str = "", *, position: int = 0, title: str = "", note: str = "", id_: str = "") -> dict[str, Any]:
        now = time.time()
        if id_:
            self.mark_get(id_)
            self.db.execute("UPDATE replay_marks SET title = ?, note = ?, updated_at = ? WHERE id = ?", (title.strip(), note.strip(), now, id_))
        else:
            battle = self.s.store.battle(battle_id)
            if battle["status"] != "ended":
                raise SilverError("conflict", "Notes are for finished battles.")
            realtime = battle.get("mode") == "realtime"
            last = int((battle.get("replay") or {}).get("tick") or 0) if realtime else int(battle.get("turns") or 0)
            if position > last:
                raise SilverError("invalid", f"The replay ends at {'tick' if realtime else 'turn'} {last}.")
            id_ = "rm_" + _hash(battle_id, position, now)[:16]
            self.db.insert("replay_marks", {"id": id_, "battle_id": battle_id, "mode": "realtime" if realtime else "classic", "position": position,
                                            "title": title.strip(), "note": note.strip(), "created_at": now, "updated_at": now})
        mark = self.mark_get(id_)
        self._refresh_session(mark["battle_id"])
        return mark

    def mark_remove(self, id_: str) -> dict[str, Any]:
        mark = self.mark_get(id_)
        self.db.execute("DELETE FROM replay_marks WHERE id = ?", (id_,))
        self._refresh_session(mark["battle_id"])
        return {"removed": id_}

    def _refresh_session(self, battle_id: str) -> None:
        """The session's highlighted turns follow the notes."""
        row = self.of_battle(battle_id)
        if row and row["result"].get("delivery") == "done":
            threading.Thread(target=self._deliver_quietly, args=(row["id"],), name="silver-session", daemon=True).start()

    def turns(self, battle_id: str) -> dict[str, Any]:
        battle = self.s.store.battle(battle_id)
        uri = battle_uri(battle_id)
        mode = battle.get("mode") or "classic"
        return {"battle_id": battle_id, "uri": uri, "mode": mode, "status": battle["status"],
                "turns": [{**t, "uri": f"{uri}#{quote(t['locator'], safe='')}"} for t in replay_turns(battle)]}

    def forget(self, ids: list[str]) -> None:
        for id_ in ids:
            row = self.of_battle(id_)
            self.db.execute("DELETE FROM replay_marks WHERE battle_id = ?", (id_,))
            self.db.execute("DELETE FROM play_session_battles WHERE battle_id = ?", (id_,))
            if row and not self._battles(row["id"]):
                self.db.execute("DELETE FROM play_sessions WHERE id = ?", (row["id"],))
