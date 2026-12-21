"""A finished battle told in a page of prose, from its log: who came out, every knock-out and what it was with, the turns that
changed it and how it ended, with the trainers' own lines. No language model.

It is what a battle is worth to the apps that work with text: a chapter's scene to start from, something to read aloud, a slide."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from .errors import SilverError
from .scenes import to_id

ABOUT = {
    "es": {"title": "{a} contra {b}", "won": "Ganó {w} en {n} turnos.", "won_left": "Ganó {w} en {n} turnos, con {left} en pie.", "tie": "Empate en {n} turnos.",
           "won_rt": "Ganó {w} en {s} segundos.", "said": "—{line}", "says": "dijo {who}",
           "open": "{a} abrió con {x}; {b}, con {y}.",
           "ko": ("En el turno {t}, {x} derribó a {y} con {m}.", "{x} tumbó a {y} en el turno {t}, con {m}.", "{y} cayó en el turno {t} ante {m} de {x}."), "ko_same": "Con el mismo aliento cayó también {y}, alcanzado por {m} de {x}.",
           "ko_other": "En el turno {t} cayó {y}{cause}.", "cause": {"psn": ", vencido por el veneno", "tox": ", vencido por el veneno", "brn": ", consumido por la quemadura",
           "recoil": ", por la fuerza de su propio golpe", "hazard": ", nada más pisar el campo"},
           "crit": "Fue un golpe crítico.", "tera": "{x} teracristalizó en tipo {type}.", "mega": "{x} megaevolucionó.",
           "enter": ("{who} respondió con {x}.", "{who} sacó a {x}.", "Entró {x} por {who}."), "status": {"slp": "{y} se quedó dormido.", "par": "{y} quedó paralizado.", "brn": "{y} se quemó.", "psn": "{y} quedó envenenado.", "tox": "{y} quedó gravemente envenenado.", "frz": "{y} quedó congelado."},
           "count": "Iban {p} a {q}.", "turn": "Con eso le dio la vuelta al combate.", "last": "A {who} solo le quedaba {x}.",
           "best": "Quien más hizo fue {x}, de {who}: {k}.", "kos": {1: "un rival fuera de combate", 0: "sin un solo derribo"}, "kos_n": "{k} rivales fuera de combate",
           "table": "| Pokémon | De | Derribos | Daño |", "partial": "El registro de este combate no está completo."},
    "en": {"title": "{a} against {b}", "won": "{w} won in {n} turns.", "won_left": "{w} won in {n} turns with {left} still standing.", "tie": "A tie after {n} turns.",
           "won_rt": "{w} won in {s} seconds.", "said": "“{line}”", "says": "said {who}",
           "open": "{a} led with {x}; {b}, with {y}.",
           "ko": ("On turn {t}, {x} took down {y} with {m}.", "{x} dropped {y} on turn {t} with {m}.", "{y} fell on turn {t} to {x}'s {m}."), "ko_same": "{y} fell in the same breath, to {x}'s {m}.",
           "ko_other": "On turn {t}, {y} went down{cause}.", "cause": {"psn": ", worn out by poison", "tox": ", worn out by poison", "brn": ", worn out by its burn",
           "recoil": " to the force of its own blow", "hazard": " the moment it stepped onto the field"},
           "crit": "It was a critical hit.", "tera": "{x} terastallized into the {type} type.", "mega": "{x} mega evolved.",
           "enter": ("{who} answered with {x}.", "{who} sent out {x}.", "In came {x} for {who}."), "status": {"slp": "{y} fell asleep.", "par": "{y} was paralysed.", "brn": "{y} was burned.", "psn": "{y} was poisoned.", "tox": "{y} was badly poisoned.", "frz": "{y} was frozen."},
           "count": "It stood {p} to {q}.", "turn": "That turned the battle around.", "last": "{who} had only {x} left.",
           "best": "{x}, on {who}'s side, did the most: {k}.", "kos": {1: "one rival knocked out", 0: "no knock-outs"}, "kos_n": "{k} rivals knocked out",
           "table": "| Pokémon | Side | Knock-outs | Damage |", "partial": "This battle's log is not complete."},
}
HAZARDS = ("spikes", "stealthrock", "steelsurge")


@lru_cache(maxsize=1)
def names() -> dict[str, dict[str, str]]:
    path = Path(__file__).resolve().parent / "presets" / "names_es.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _named(kind: str, name: str, lang: str) -> str:
    return names().get(kind, {}).get(to_id(name), name) if lang == "es" else name


def _who(text: str) -> tuple[str, str]:
    """``p1a: Moltres`` -> ("p1", "Moltres")."""
    m = re.match(r"^(p[1-4])[a-c]?: ?(.*)$", text or "")
    return (m.group(1), m.group(2)) if m else ("", text or "")


def events(log: str) -> list[dict[str, Any]]:
    """The turns that matter, in order: what a person would tell of a battle, not every line of it."""
    out: list[dict[str, Any]] = []
    turn, last_move, crit, started = 0, None, False, False
    waiting: dict[str, bool] = {}
    for line in str(log or "").splitlines():
        parts = line.split("|")
        if len(parts) < 2:
            continue
        kind, a = parts[1], parts[2:]
        if kind == "start":
            started = True
        elif kind == "turn":
            turn, last_move, crit = int(a[0]) if a and a[0].isdigit() else turn, None, False
        elif kind in ("switch", "drag") and a:
            side, name = _who(a[0])
            out.append({"at": turn, "is": "lead" if turn == 0 else "enter" if waiting.pop(side, False) else "switch", "side": side, "mon": name})
        elif kind == "move" and len(a) > 1:
            side, name = _who(a[0])
            last_move, crit = {"side": side, "mon": name, "move": a[1]}, False
        elif kind == "-crit":
            crit = True
        elif kind == "-damage" and len(a) > 1 and a[1].startswith("0"):
            side, name = _who(a[0])
            source = next((p for p in a[2:] if p.startswith("[from]")), "")
            why = to_id(source[6:].replace("item:", "").replace("ability:", "").replace("move:", ""))
            own = last_move and last_move["side"] == side
            cause = "hazard" if why in HAZARDS else "recoil" if why == "recoil" else why if why in ("psn", "tox", "brn") else ""
            if not source and last_move and not own:
                out.append({"at": turn, "is": "ko", "side": side, "mon": name, "by": last_move["mon"], "move": last_move["move"], "crit": crit})
            else:
                out.append({"at": turn, "is": "ko", "side": side, "mon": name, "cause": cause})
            waiting[side] = True
        elif kind == "faint" and a:
            side, name = _who(a[0])
            if not any(e["is"] == "ko" and e["side"] == side and e["mon"] == name and e["at"] == turn for e in out[-6:]):
                out.append({"at": turn, "is": "ko", "side": side, "mon": name, "cause": ""})
                waiting[side] = True
        elif kind == "-status" and len(a) > 1:
            side, name = _who(a[0])
            out.append({"at": turn, "is": "status", "side": side, "mon": name, "status": a[1]})
        elif kind == "-terastallize" and len(a) > 1:
            side, name = _who(a[0])
            out.append({"at": turn, "is": "tera", "side": side, "mon": name, "type": a[1]})
        elif kind == "-mega" and a:
            side, name = _who(a[0])
            out.append({"at": turn, "is": "mega", "side": side, "mon": name})
    return out if started else []


def tell(battle: dict[str, Any], lang: str = "es") -> str:
    """The battle in Markdown."""
    if battle.get("status") != "ended":
        raise SilverError("conflict", "The battle has not finished yet.")
    s = ABOUT.get(lang) or ABOUT["en"]
    summary = battle.get("summary") or {}
    sides = summary.get("sides") or {}
    who = {side: str((battle.get(side) or {}).get("name") or (sides.get(side) or {}).get("name") or side) for side in ("p1", "p2")}
    lines = {side: (battle.get(side) or {}).get("dialogue") or {} for side in ("p1", "p2")}
    size = {side: max(len((battle.get(side) or {}).get("sets") or []), len((sides.get(side) or {}).get("pokemon") or [])) for side in ("p1", "p2")}
    winner, turns = battle.get("winner_side") or "", int(battle.get("turns") or 0)
    out = ["# " + (battle.get("title") or s["title"].format(a=who["p1"], b=who["p2"])), ""]

    def said(side: str, key: str) -> None:
        line = str(lines[side].get(key) or "").strip()
        line = line[:-1] if lang == "es" and line.endswith(".") and not line.endswith("..") else line
        if line:
            out.extend([(s["said"].format(line=line) + (f" —{s['says'].format(who=who[side])}." if lang == "es" else f" {s['says'].format(who=who[side])}.")), ""])

    left = size.get(winner, 0) - int((sides.get(winner) or {}).get("lost") or 0) if winner in who else 0
    if battle.get("mode") == "realtime":
        head = s["won_rt"].format(w=who[winner], s=round(float(summary.get("seconds") or 0))) if winner in who else s["tie"].format(n=turns)
    elif winner in who:
        head = s["won_left"].format(w=who[winner], n=turns, left=left) if left > 0 else s["won"].format(w=who[winner], n=turns)
    else:
        head = s["tie"].format(n=turns)
    out.extend([f"*{head}*", ""])
    found = events(battle.get("log_text") or "")
    said("p1", "intro")
    said("p2", "intro")
    leads = {e["side"]: e["mon"] for e in reversed(found) if e["is"] == "lead"}
    if "p1" in leads and "p2" in leads:
        out.extend([s["open"].format(a=who["p1"], b=who["p2"], x=leads["p1"], y=leads["p2"]), ""])
    lost = {"p1": 0, "p2": 0}
    ahead: Optional[str] = None
    paragraph: list[str] = []
    seen_status = 0
    last_ko = -1
    for e in found:
        side = e["side"] if e["side"] in lost else ""
        if not side:
            continue
        other = "p2" if side == "p1" else "p1"
        if e["is"] == "ko":
            lost[side] += 1
            if e.get("by"):
                text = s["ko_same"] if last_ko == e["at"] and paragraph else s["ko"][(sum(lost.values()) - 1) % len(s["ko"])]
                paragraph.append(text.format(t=e["at"], x=e["by"], y=e["mon"], m=_named("moves", e["move"], lang)))
                if e.get("crit"):
                    paragraph.append(s["crit"])
            else:
                paragraph.append(s["ko_other"].format(t=e["at"], y=e["mon"], cause=s["cause"].get(e.get("cause") or "", "")))
            last_ko = e["at"]
            now = "p1" if lost["p1"] < lost["p2"] else "p2" if lost["p2"] < lost["p1"] else ahead
            if ahead and now != ahead and lost["p1"] != lost["p2"]:
                paragraph.append(s["turn"])
            ahead = now
            if size[side] - lost[side] == 1 and size[side] > 1:
                rest = [m.get("name") for m in (sides.get(side) or {}).get("pokemon") or []]
                gone = [x["mon"] for x in found if x["is"] == "ko" and x["side"] == side and found.index(x) <= found.index(e)]
                alive = [n for n in rest if n not in gone]
                if len(alive) == 1:
                    paragraph.append(s["last"].format(who=who[side], x=alive[0]))
            elif sum(lost.values()) % 3 == 0:
                paragraph.append(s["count"].format(p=lost["p2"], q=lost["p1"]))
            if len(paragraph) >= 4:
                out.extend([" ".join(paragraph), ""])
                paragraph = []
        elif e["is"] == "enter" and size[side] > lost[side] and size[side] - lost[side] > 1:
            paragraph.append(s["enter"][(sum(lost.values()) // 2) % len(s["enter"])].format(who=who[side], x=e["mon"]))
        elif e["is"] in ("tera", "mega"):
            paragraph.append(s[e["is"]].format(x=e["mon"], type=_named("types", e.get("type", ""), lang)))
        elif e["is"] == "status" and e["status"] in s["status"] and seen_status < 3:
            seen_status += 1
            paragraph.append(s["status"][e["status"]].format(y=e["mon"]))
        del other
    if paragraph:
        out.extend([" ".join(paragraph), ""])
    if winner in who:
        said(winner, "win")
        said("p2" if winner == "p1" else "p1", "lose")
    rows = [(side, m) for side in ("p1", "p2") for m in (sides.get(side) or {}).get("pokemon") or []]
    realtime = battle.get("mode") == "realtime"
    harm = "dealt" if realtime else "damage"
    if rows:
        side, best = max(rows, key=lambda r: (r[1].get("kos") or 0, r[1].get(harm) or 0))
        kos = int(best.get("kos") or 0)
        out.extend([s["best"].format(x=best.get("name"), who=who[side], k=s["kos"].get(kos) or s["kos_n"].format(k=kos)), "", s["table"], "|---|---|---:|---:|"])
        for side, m in rows:
            hurt = m.get(harm) or 0
            out.append(f"| {m.get('name')} | {who[side]} | {m.get('kos') or 0} | {round(hurt) if realtime else f'{round(hurt * 100)} %'} |")
        out.append("")
    if not found and not realtime:
        out.extend([s["partial"], ""])
    return "\n".join(out).rstrip() + "\n"


CUP = {
    "es": {"rounds": {1: "Final", 2: "Semifinales", 4: "Cuartos de final", 8: "Octavos de final", 16: "Dieciseisavos de final"}, "round": "Ronda {n}",
           "lead": "{n} participantes. Campeón: {who}.", "going": "{n} participantes. Quedan combates por jugar.", "bye": "{who} pasó sin jugar.",
           "waiting": "{a} y {b} aún no se han enfrentado.", "beat": "{w} eliminó a {l}", "beat_n": "{w} eliminó a {l} por {x} a {y}", "final": "{w} ganó la copa a {l}"},
    "en": {"rounds": {1: "Final", 2: "Semi-finals", 4: "Quarter-finals", 8: "Round of 16", 16: "Round of 32"}, "round": "Round {n}",
           "lead": "{n} entrants. Champion: {who}.", "going": "{n} entrants. There are battles left to play.", "bye": "{who} went through without playing.",
           "waiting": "{a} and {b} have not met yet.", "beat": "{w} knocked out {l}", "beat_n": "{w} knocked out {l}, {x} to {y}", "final": "{w} won the cup against {l}"},
}


def _core(battle: dict[str, Any], lang: str) -> tuple[str, list[str]]:
    """The one-line result of a battle and its paragraphs, without title nor table."""
    lines = [x for x in tell(battle, lang).splitlines() if x and not x.startswith(("#", "|"))]
    head = lines[0].strip("*") if lines and lines[0].startswith("*") else ""
    return head, lines[1:] if head else lines


def tell_cup(cup: dict[str, Any], battle_of: Any, lang: str = "es") -> str:
    """A whole cup in Markdown: each round with its matches told in a line or two, and the final at length."""
    s = CUP.get(lang) or CUP["en"]
    names = {e["id"]: e["name"] for e in cup.get("entrants") or []}
    rounds = cup.get("rounds") or []
    champion = names.get(cup.get("champion") or "", "")
    out = [f"# {cup.get('title') or ''}", "", f"*{s['lead'].format(n=len(names), who=champion) if champion else s['going'].format(n=len(names))}*", ""]
    for n, matches in enumerate(rounds, 1):
        out.extend([f"## {s['rounds'].get(len(matches)) or s['round'].format(n=n)}", ""])
        for m in matches:
            a, b = names.get(m.get("a"), ""), names.get(m.get("b"), "")
            if m.get("bye"):
                out.extend([s["bye"].format(who=a or b), ""])
                continue
            if m.get("state") != "done":
                if a and b:
                    out.extend([s["waiting"].format(a=a, b=b), ""])
                continue
            w, lost = (a, b) if m.get("winner") == m.get("a") else (b, a)
            wins = sorted(m.get("wins") or [1, 0], reverse=True)
            last = len(matches) == 1 and n == len(rounds)
            line = s["final" if last else "beat_n" if wins[0] > 1 else "beat"].format(w=w, l=lost, x=wins[0], y=wins[1])
            told: list[str] = []
            for game in reversed(m.get("games") or []):
                battle = battle_of(game.get("battle_id") or "")
                if battle and battle.get("status") == "ended":
                    head, body = _core(battle, lang)
                    story = [p for p in body if not p.startswith(("—", "“"))]
                    told = body if last else [" ".join([head, story[-1] if story else ""]).strip()]
                    break
            if last:
                out.extend([f"**{line}.**", "", *[x for p in told for x in (p, "")]])
            else:
                out.extend([f"**{line}.** {' '.join(told)}".rstrip(), ""])
    return "\n".join(out).rstrip() + "\n"


def rows(battle: dict[str, Any]) -> list[list[Any]]:
    """The battle's numbers, one Pokémon a row (the CSV)."""
    realtime = battle.get("mode") == "realtime"
    out: list[list[Any]] = [["trainer", "pokemon", "species", "knock_outs", "damage_hp" if realtime else "damage_percent", "moves", "switches", "fainted", "won"]]
    for side in ("p1", "p2"):
        block = ((battle.get("summary") or {}).get("sides") or {}).get(side) or {}
        name = (battle.get(side) or {}).get("name") or block.get("name") or side
        for m in block.get("pokemon") or []:
            hurt = m.get("dealt" if realtime else "damage") or 0
            out.append([name, m.get("name"), m.get("species"), m.get("kos") or 0, round(hurt, 1) if realtime else round(hurt * 100, 1), m.get("moves") or 0,
                        m.get("switches") or 0, int(bool(m.get("fainted"))), int(battle.get("winner_side") == side)])
    return out
