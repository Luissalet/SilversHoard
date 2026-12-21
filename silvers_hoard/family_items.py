"""Silver's read-only family lookups. The app supplies the query from the saved item."""

from __future__ import annotations

import re
from urllib.parse import quote, urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from . import APP_ID
from .errors import SilverError
from .hoard_link import fam_known, fam_open, fam_related
from .hoard_link.related_element import RELATED_JS

RELATED_TIMEOUT = 4.0
NO_STORE = {"Cache-Control": "no-store"}
RELATED_KINDS = {"character", "gym", "league"}


def _local_url(value: object) -> bool:
    if not isinstance(value, str) or re.search(r"[\\\s\x00-\x1f\x7f]", value):
        return False
    try:
        parts = urlsplit(value)
        return (parts.scheme in {"http", "https"} and parts.username is None and parts.password is None
                and parts.hostname in {"localhost", "127.0.0.1", "::1"})
    except ValueError:
        return False


def _saved_name(service, item: dict) -> str:
    try:
        if item["kind"] == "character":
            return service.character_get(item["id"])["name"]
        return getattr(service.store, item["kind"])(item["id"])["name"]
    except SilverError as exc:
        if exc.code != "not_found":
            raise
        return ""


def _related(request: Request, uri: str = "") -> JSONResponse:
    item = fam_open.parse(uri)
    if (item is None or item["app"] != APP_ID or item["kind"] not in RELATED_KINDS
            or not item["id"] or "/" in item["id"] or item["locator"]):
        return JSONResponse(fam_related.declined(), headers=NO_STORE)
    name = _saved_name(request.app.state.services, item)
    if len(fam_related.distinctive_terms(name)) < 2:
        return JSONResponse(fam_related.declined(), headers=NO_STORE)
    answer = fam_related.related(uri=item["uri"], title=name, exclude_app=APP_ID, limit=6,
                                 timeout_s=RELATED_TIMEOUT)
    # Copy the result and clear destinations except verified local browser URLs.
    apps = [{**entry, "url": entry.get("url") if _local_url(entry.get("url")) else None}
            for entry in answer.get("apps", [])]
    items = []
    for entry in answer.get("items", []):
        target = fam_open.parse(entry.get("uri"))
        if target is None:
            continue
        locator = entry.get("locator") or target["locator"]
        address = target["uri"] + ("#" + quote(str(locator), safe="") if locator else "")
        items.append({**entry, "uri": address})
    return JSONResponse({**answer, "apps": apps, "items": items}, headers=NO_STORE)


def install_family_items(app: FastAPI) -> None:
    fam_open.install_fastapi(app)
    fam_known.install_fastapi(app)
    app.add_api_route(fam_related.RELATED_PATH, _related, methods=["GET"], include_in_schema=False)

    @app.get(fam_related.SCRIPT_PATH, include_in_schema=False)
    def script() -> Response:
        return Response(RELATED_JS, media_type="application/javascript", headers={"Cache-Control": "no-cache"})
