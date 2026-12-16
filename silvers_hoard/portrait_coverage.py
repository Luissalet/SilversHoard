"""Which expression portraits each form has, which are missing and which are hard to tell apart.

The roster is the one of the walking sprites, so a new form shows up as missing before anyone draws it. The pairs that look alike
come from ``review.json`` next to the portraits (scripts/review_portraits.py writes it); a review of another library is ignored.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from .errors import SilverError
from .species_names import candidates

COLOURS = ("normal", "shiny")


def _toid(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


class PortraitCoverage:
    def __init__(self, portraits: Any, walking: Any):
        self.portraits, self.walking = portraits, walking
        self._review: tuple[Any, dict[str, Any]] = (None, {})

    def _reviewed(self) -> dict[str, Any]:
        """The saved review when it was made on the installed portraits; hashing the manifest once per file version."""
        root = self.portraits.root
        try:
            stats = [(p.stat().st_mtime_ns, p.stat().st_size) for p in (root / "manifest.json", root / "review.json")]
        except FileNotFoundError:
            return {}
        if self._review[0] != stats:
            review = json.loads((root / "review.json").read_text("utf8"))
            same = review.get("manifest_sha256") == hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()
            self._review = (stats, review if same else {})
        return self._review[1]

    def report(self, query: str = "", show: str = "all", colour: str = "both", limit: int = 30, offset: int = 0) -> dict[str, Any]:
        manifest = self.portraits._snapshot()
        emotions, entries = manifest.get("emotions", []), manifest.get("entries", {})
        if not emotions:
            raise SilverError("not_found", "The portrait library is not installed.")
        review = self._reviewed()
        alike, drawn = review.get("alike", {}), review.get("drawn", {})
        colours = [c for c in COLOURS if colour in ("both", c)]
        roster = {m["id"]: m for m in self.walking.manifest.get("roster", [])}
        for key in entries:
            roster.setdefault(key.split("|")[0], {"id": key.split("|")[0], "name": key.split("|")[0], "num": 0})
        wanted = {_toid(c) for c in candidates(query)} - {""}
        exact = wanted & roster.keys()
        totals = {"forms": len(roster), "complete": 0, "missing": 0, "alike_forms": 0}
        found = []
        for sid, mon in sorted(roster.items(), key=lambda row: (row[1].get("num") or 99999, row[0])):
            row: dict[str, Any] = {"id": sid, "name": mon.get("name") or sid, "num": mon.get("num") or 0}
            missing = pairs = 0
            for name in colours:
                key = f"{sid}|{COLOURS.index(name)}"
                have = entries.get(key, {})
                lacks = [e for e in emotions if e not in have]
                same = [{"a": a, "b": b, "pixels": n} for a, b, n in alike.get(key, [])]
                row[name] = {"have": len(emotions) - len(lacks), "missing": lacks, "alike": same}
                if key in drawn:
                    row[name]["drawn"] = sum(1 for i in range(len(emotions)) if drawn[key] >> i & 1)
                missing, pairs = missing + len(lacks), pairs + len(same)
            totals["missing"] += missing
            totals["complete"] += not missing
            totals["alike_forms"] += bool(pairs)
            if show == "missing" and not missing or show == "alike" and not pairs:
                continue
            if query.strip() and not any(w in sid for w in wanted):
                continue
            found.append((sid not in exact, -(missing if show == "missing" else pairs if show == "alike" else 0), row))
        found.sort(key=lambda x: x[:2])  # the form asked for first, then the ones with most to do; the Pokédex order inside
        page = [row for *_, row in found[offset:offset + limit]]
        end = offset + len(page)
        return {"emotions": emotions, "totals": totals, "reviewed": bool(review), "alike_pixels": review.get("threshold"),
                "matches": len(found), "forms": page, "next_offset": end if end < len(found) else None}
