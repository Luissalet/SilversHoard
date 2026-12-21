"""Still pictures of what the app holds, for a quick look and for the other apps: a finished battle with both teams as they ended,
a trainer with their team, a gym, a league, a cup's bracket and an arena seen from above.

Drawn here with Pillow from the sprites the app already keeps, one PNG per revision in ``data/cache/scenes``."""

from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, Optional

from .errors import SilverError
from .hoard_link.atomic import write_bytes_atomic

if TYPE_CHECKING:  # pragma: no cover
    from PIL import Image

    from .services import Services

W, H = 960, 540
GROUND, LINE, INK, DIM = (22, 27, 33), (52, 61, 70), (232, 236, 238), (138, 150, 158)
CORNERS = {"p1": (36, 60, 72), "p2": (72, 44, 44)}
MARKS = {"p1": (108, 214, 236), "p2": (250, 139, 129)}
GOLD = (243, 205, 105)
TYPE_COLOURS = {"Normal": "#9a9a7a", "Fire": "#e8743b", "Water": "#5c8fe6", "Electric": "#e6c13b", "Grass": "#6fae4b", "Ice": "#84c9c9", "Fighting": "#b8433a",
                "Poison": "#9a4f9a", "Ground": "#cfae62", "Flying": "#9a8fe0", "Psychic": "#ea6189", "Bug": "#9aa83a", "Rock": "#ae9a45", "Ghost": "#6f5a94",
                "Dragon": "#6d49e0", "Dark": "#6a5648", "Steel": "#a5a5bd", "Fairy": "#dd8fa9"}
FLOOR_COLOURS = {"grass": ("#5f8f46", "#6a9a4f"), "sand": ("#c9a964", "#d3b572"), "ice": ("#a9cfde", "#b8dae6"), "cave": ("#5d5147", "#685b50"),
                 "indoor": ("#8c7a5e", "#978468"), "water": ("#3f7fa6", "#4a8bb2"), "pyre": ("#6e4a3e", "#7a5548"), "summit": ("#7d8791", "#89939d"),
                 "meteor": ("#574a5e", "#63556b"), "champion": ("#54467a", "#5f5088"), "castle": ("#7b7486", "#878092")}
HYPHENATED = ("ho-oh", "porygon-z", "jangmo-o", "hakamo-o", "kommo-o", "ting-lu", "chien-pao", "wo-chien", "chi-yu", "nidoran-f", "nidoran-m")
FONT = Path(__file__).resolve().parent / "presets" / "BarlowCondensed-ExtraBoldItalic.ttf"


def to_id(text: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def sprite_id(species: Any) -> str:
    """Showdown's sprite id for a species name (the client's ``spriteId`` in battle/dex.js)."""
    s = str(species or "").strip().lower()
    for name in HYPHENATED:
        if s == name or s.startswith(name + "-"):
            rest = s[len(name) + 1:]
            return to_id(name) + (f"-{to_id(rest)}" if rest else "")
    head, _, tail = s.partition("-")
    return to_id(head) + (f"-{to_id(tail)}" if tail else "")


def _still(path: Path) -> "Image.Image":
    from PIL import Image
    with Image.open(path) as im:
        im.seek(0)
        return im.convert("RGBA")


def _fit(im: "Image.Image", w: int, h: int) -> "Image.Image":
    """Pixel art grows by whole steps; anything larger than its place shrinks smoothly."""
    from PIL import Image
    box = im.getbbox()
    im = im.crop(box) if box else im
    k = min(w / im.width, h / im.height)
    if k >= 1 and max(im.size) <= 200:
        k = max(1, int(k))
        return im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)
    k = min(k, 1.0) if max(im.size) <= 200 else k
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.Resampling.LANCZOS)


class Scenes:
    def __init__(self, svc: "Services"):
        self.svc = svc
        self.dir = svc.config.data_dir / "cache" / "scenes"

    # ------------------------------------------------------------ parts
    def _sprite(self, species: str) -> Optional["Image.Image"]:
        sid = sprite_id(species)
        if not sid:
            return None
        try:
            return _still(self.svc.sprites.pokemon(sid, set_="gen5"))
        except (SilverError, OSError, ValueError):
            return None

    def sprites(self, species: Iterable[str]) -> dict[str, Any]:
        names = [s for s in dict.fromkeys(species) if s]
        if not names:
            return {}
        with ThreadPoolExecutor(max_workers=8) as pool:   # the first time they are downloaded
            return dict(zip(names, pool.map(self._sprite, names)))

    def avatar_file(self, avatar: str) -> Optional[Path]:
        try:
            if avatar.startswith("sd:"):
                return self.svc.sprites.trainer(avatar[3:])
            if avatar.startswith("file:"):
                return self.svc.sprites.avatar_path(avatar[5:])
        except SilverError:
            pass
        return None

    def _person(self, avatar: str) -> Optional["Image.Image"]:
        path = self.avatar_file(avatar or "")
        try:
            return _still(path) if path else None
        except (OSError, ValueError):
            return None

    @staticmethod
    def _font(size: int) -> Any:
        from PIL import ImageFont
        try:
            return ImageFont.truetype(str(FONT), size)
        except OSError:
            return ImageFont.load_default(size)

    @staticmethod
    def _paste(im: "Image.Image", part: Optional["Image.Image"], cx: float, bottom: float, w: int, h: int, *, fainted: bool = False) -> None:
        if part is None:
            return
        part = _fit(part, w, h)
        if fainted:
            alpha = part.getchannel("A").point(lambda a: a * 38 // 100)
            part = part.convert("LA").convert("RGBA")
            part.putalpha(alpha)
        im.alpha_composite(part, (max(0, round(cx - part.width / 2)), max(0, round(bottom - part.height))))

    def _name(self, draw: Any, text: str, x: float, y: float, width: int, size: int, *, anchor: str = "ls", fill: Any = INK) -> None:
        text = str(text or "")
        font = self._font(size)
        while size > 14 and draw.textlength(text, font=font) > width:
            size -= 2
            font = self._font(size)
        while len(text) > 1 and draw.textlength(text, font=font) > width:
            text = text[:-2].rstrip() + "…"
        draw.text((x, y), text, font=font, fill=fill, anchor=anchor)

    # ------------------------------------------------------------ scenes
    def _kept(self, kind: str, key: Any, draw: Any) -> Path:
        name = f"{kind}-{hashlib.sha1(repr(key).encode('utf-8')).hexdigest()[:24]}.png"
        path = self.dir / name
        if not path.is_file():
            import io
            buffer = io.BytesIO()
            draw().convert("RGB").save(buffer, "PNG", optimize=True)
            self.dir.mkdir(parents=True, exist_ok=True)
            write_bytes_atomic(path, buffer.getvalue(), fsync=False)
        return path

    def battle(self, b: dict[str, Any]) -> Path:
        sides = (b.get("summary") or {}).get("sides") or {}
        seats = {}
        for side in ("p1", "p2"):
            seat = b.get(side) or {}
            mons = [(m.get("species") or "", bool(m.get("fainted"))) for m in (sides.get(side) or {}).get("pokemon") or []]
            known = {to_id(s) for s, _ in mons}
            mons += [(s.get("species") or "", False) for s in seat.get("sets") or [] if to_id(s.get("species")) not in known]
            seats[side] = {"name": seat.get("name") or side, "avatar": seat.get("avatar") or "", "mons": mons[:6]}
        winner = b.get("winner_side") or ""
        return self._kept("battle", ("v1", b["id"], seats, winner), lambda: self._battle(seats, winner))

    def _battle(self, seats: dict[str, Any], winner: str) -> "Image.Image":
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (W, H), GROUND)
        d = ImageDraw.Draw(im)
        d.polygon([(0, 0), (W / 2 + 60, 0), (W / 2 - 60, H), (0, H)], fill=CORNERS["p1"])
        d.polygon([(W / 2 + 60, 0), (W, 0), (W, H), (W / 2 - 60, H)], fill=CORNERS["p2"])
        pictures = self.sprites([s for seat in seats.values() for s, _ in seat["mons"]])
        for side, seat in seats.items():
            left = side == "p1"
            self._paste(im, self._person(seat["avatar"]), 118 if left else W - 118, 400, 190, 300)
            for i, (species, fainted) in enumerate(seat["mons"]):
                x = (268 + (i % 2) * 104 + (18 if i < 2 else 0 if i < 4 else -14)) if left else (W - 268 - (i % 2) * 104 + (18 if i < 2 else 0 if i < 4 else -14))
                self._paste(im, pictures.get(species), x, 160 + (i // 2) * 122, 100, 112, fainted=fainted)
            self._name(d, seat["name"], 32 if left else W - 32, 492, 380, 46, anchor="ls" if left else "rs", fill=GOLD if winner == side else INK)
        return im

    def trainer(self, t: dict[str, Any]) -> Path:
        team = [s.get("species") or "" for s in t.get("team") or []][:6]
        return self._kept("trainer", ("v1", t["name"], t.get("avatar"), team), lambda: self._trainer(t["name"], t.get("avatar") or "", team))

    def _trainer(self, name: str, avatar: str, team: list[str]) -> "Image.Image":
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (W, H), GROUND)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 330, H), fill=CORNERS["p1"])
        self._paste(im, self._person(avatar), 165, 430, 280, 390)
        self._name(d, name, 165, 500, 290, 48, anchor="ms")
        pictures = self.sprites(team)
        for i, species in enumerate(team):
            self._paste(im, pictures.get(species), 440 + (i % 3) * 200, 240 + (i // 3) * 240, 190, 200)
        return im

    def gym(self, g: dict[str, Any], leader: Optional[dict[str, Any]], badge: Optional[Path]) -> Path:
        team = [s.get("species") or "" for s in (leader or {}).get("team") or []][:6]
        key = ("v1", g["name"], g.get("type"), str(badge or ""), (leader or {}).get("name"), (leader or {}).get("avatar"), team)

        def draw() -> "Image.Image":
            from PIL import Image, ImageDraw
            im = Image.new("RGBA", (W, H), GROUND)
            d = ImageDraw.Draw(im)
            d.rectangle((0, H - 118, W, H), fill=TYPE_COLOURS.get(g.get("type") or "", "#415360"))
            self._paste(im, self._person((leader or {}).get("avatar") or ""), 190, H - 118, 300, 380)
            pictures = self.sprites(team)
            for i, species in enumerate(team):
                self._paste(im, pictures.get(species), 430 + (i % 3) * 180, 215 + (i // 3) * 190, 170, 176)
            self._name(d, g["name"], 36, H - 38, 720, 56, fill=(16, 20, 24))
            if badge:
                try:
                    self._paste(im, _still(badge), W - 84, H - 16, 92, 92)
                except (OSError, ValueError):
                    pass
            return im
        return self._kept("gym", key, draw)

    def people(self, kind: str, title: str, avatars: list[str], *, last: str = "") -> Path:
        """A row of people under a title (a league's leaders, Elite Four and champion; a cup's entrants)."""
        def draw() -> "Image.Image":
            from PIL import Image, ImageDraw
            im = Image.new("RGBA", (W, H), GROUND)
            d = ImageDraw.Draw(im)
            faces = [a for a in avatars if a][:16]
            per = 8 if len(faces) > 8 else max(1, len(faces))
            rows = -(-len(faces) // per) or 1
            tall = 330 // rows
            step = (W - 80) / per
            for i, avatar in enumerate(faces):
                self._paste(im, self._person(avatar), 40 + step * (i % per + .5), 60 + tall * (i // per + 1), int(step) - 6, tall - 14)
            d.line((40, H - 128, W - 40, H - 128), fill=LINE, width=2)
            self._name(d, title, 40, H - 48, W - 260 if last else W - 80, 58)
            if last:
                self._name(d, last, W - 40, H - 48, 200, 40, anchor="rs", fill=GOLD)
            return im
        return self._kept(kind, ("v1", title, avatars, last), draw)

    def arena(self, a: dict[str, Any]) -> Path:
        from .arenas import ARENA_H, ARENA_W, HOME
        rocks = a.get("rocks") or []

        def draw() -> "Image.Image":
            from PIL import Image, ImageDraw
            k = 40
            w, h = round(ARENA_W * k), round(ARENA_H * k)
            one, two = FLOOR_COLOURS.get(a.get("floor") or "", FLOOR_COLOURS["grass"])
            im = Image.new("RGBA", (w, h), one)
            d = ImageDraw.Draw(im)
            for i in range(0, int(ARENA_W), 4):
                d.rectangle((i * k, 0, (i + 2) * k, h), fill=two)
            line = (255, 255, 255)
            d.rectangle((k * .4, k * .4, w - k * .4, h - k * .4), outline=line, width=3)
            d.line((w / 2, k * .4, w / 2, h - k * .4), fill=line, width=3)
            d.ellipse((w / 2 - 2.5 * k, h / 2 - 2.5 * k, w / 2 + 2.5 * k, h / 2 + 2.5 * k), outline=line, width=3)
            for (x, y), side in zip(HOME, ("p1", "p2")):
                d.ellipse(((x - .7) * k, (y - .7) * k, (x + .7) * k, (y + .7) * k), outline=MARKS[side], width=5)
            for r in rocks:
                x, y, rad = r["x"] * k, r["y"] * k, r["r"] * k
                d.ellipse((x - rad, y - rad + 6, x + rad, y + rad + 6), fill=(38, 38, 40))
                d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=(122, 118, 112))
                d.ellipse((x - rad * .7, y - rad * .78, x + rad * .5, y + rad * .3), fill=(150, 146, 138))
            return im
        return self._kept("arena", ("v1", a.get("floor"), rocks), draw)
