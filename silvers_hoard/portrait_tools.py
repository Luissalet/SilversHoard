"""Tool that says which expression portraits each Pokémon form has."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .agent_tools import R, _d
from .hoard_link.agentkit import Tool
from .portrait_coverage import PortraitCoverage


class CoverageArgs(BaseModel):
    query: str = Field("", max_length=80, description="Part of a species or form name, in English or Spanish words (Mega Delphox, Rotom Lavado). Empty: every form.")
    show: Literal["all", "missing", "alike"] = Field("all", description="missing: forms without some expression. alike: forms with expressions that differ in very few pixels, the worst first.")
    colour: Literal["both", "normal", "shiny"] = "both"
    limit: int = Field(30, ge=1, le=200)
    offset: int = Field(0, ge=0)


def _report(s: Any, a: CoverageArgs) -> Any:
    reader = getattr(s.pmd, "portrait_coverage", None)
    if reader is None or reader.portraits is not s.pmd.portrait_library:
        reader = s.pmd.portrait_coverage = PortraitCoverage(s.pmd.portrait_library, s.pmd.library)
    return reader.report(a.query, a.show, a.colour, a.limit, a.offset)


TOOLS = [
    Tool("portrait_coverage", _d("Expression portraits each Pokémon form has or lacks, normal and shiny. Cobertura de retratos.",
                                 "Totals for the whole library, then one page of forms: expressions had of 16, the missing ones, how many were drawn for this app and the "
                                 "pairs that are hard to tell apart (pixels = figure pixels that differ). The page #/retratos shows the same with the pictures.",
                                 synonyms="retratos que faltan, caras, expresiones, gestos parecidos, shiny"), CoverageArgs, R, _report),
]
