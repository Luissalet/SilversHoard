"""Family addresses and privacy for the related-items lookup."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HUB = Path(os.environ.get("HOARD_HUB_DIR") or ROOT.parent / "Hoard Hub")
SRC = ROOT / "client" / "src"

# kind in the URI -> (page of the interface, tool that page reads the item with)
KINDS = {
    "battle": ("combate", "battle_get", "Combate.jsx"),
    "trainer": ("entrenador", "trainer_get", "Entrenador.jsx"),
    "gym": ("gimnasio", "gym_get", "Gimnasio.jsx"),
    "league": ("liga", "league_get", "Liga.jsx"),
    "cup": ("copa", "cup_get", "Copa.jsx"),
    "arena": ("arena", "arena_get", "Arenas.jsx"),
    "job": ("trabajo", "job_get", "Trabajo.jsx"),
    "character": ("personaje", "character_get", "Personaje.jsx"),
    "run": ("reto", "challenge_get", "Reto.jsx"),
    "mass": ("campal", "mass_get", "Campal.jsx"),
    "moment": ("momento", "replay_mark_get", "Momento.jsx"),
}
# (uri, path expected under the app's address)
CASES = [(f"hoard://silver/{kind}/x_7f3a", f"/#/{page}/x_7f3a?from=family") for kind, (page, _, _) in KINDS.items()] + [
    ("hoard://silver/battle/b%20x", "/#/combate/b%20x?from=family"),
    ("hoard://silver/trainer/t_1#turn:4", "/#/entrenador/t_1?from=family"),
    ("hoard://silver/battle/b_1#turn:4", "/#/combate/b_1?turn=4&from=family"),
    ("hoard://silver/battle/b_1#tick:300", "/#/combate/b_1?tick=300&from=family"),
]
NOT_LINKED = ["hoard://silver/unknown/x_1", "hoard://silver/battle/b_1/extra"]

RESOLVER = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from hoard_link.hub.open_uri import declared_patterns, resolve
data = json.loads(sys.stdin.read())
family = data["manifest"].get("x-family") or {}
patterns, errors = declared_patterns(family)
apps = [{"id": data["manifest"]["id"], "name": data["manifest"]["name"], "url": "http://app.test", "state": "running",
         "launchable": True, "family": family}]
print(json.dumps({"patterns": len(patterns), "errors": errors,
                  "results": [resolve(c, None, apps) for c in data["cases"]]}))
'''


def _manifest() -> dict:
    return json.loads((ROOT / "faustus-plugin.json").read_text(encoding="utf-8"))


def _hub_resolve(tmp_path: Path, cases: list) -> dict:
    if not (HUB / "hoard_link" / "hub" / "open_uri.py").is_file():
        pytest.skip("set HOARD_HUB_DIR to test the Hub's resolver")
    script = tmp_path / "resolve_with_hub.py"
    script.write_text(RESOLVER, encoding="utf-8")
    out = subprocess.run([sys.executable, str(script), str(HUB)], input=json.dumps({"manifest": _manifest(), "cases": cases}),
                         capture_output=True, text=True, timeout=120, cwd=str(tmp_path))
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_open_patterns_are_valid_for_the_hub(tmp_path):
    declared = _manifest()["x-family"]["open"]
    answer = _hub_resolve(tmp_path, [])
    assert answer["errors"] == [] and answer["patterns"] == len(declared) == len(KINDS) + 2   # a battle also opens at a turn or a tick
    assert {entry["uri"] for entry in declared} == {f"hoard://silver/{kind}/{{id}}" for kind in KINDS}


def test_each_uri_opens_the_exact_page(tmp_path):
    answer = _hub_resolve(tmp_path, [u for u, _ in CASES] + NOT_LINKED)
    results = answer["results"]
    for (uri, path), res in zip(CASES, results):
        assert res["ok"] and res["exact"], (uri, res)
        assert res["url"] == "http://app.test" + path, (uri, res["url"])
    for uri, res in zip(NOT_LINKED, results[len(CASES):]):
        assert res["exact"] is False and res["url"] == "http://app.test/", uri


def test_the_pages_exist_in_the_interface_and_read_the_id():
    app = (SRC / "App.jsx").read_text(encoding="utf-8")
    assert "window.location.hash" in app and "param={route.param}" in app
    for kind, (page, tool, source) in KINDS.items():
        assert re.search(r'\{ path: "%s", ' % page, app), kind
        text = (SRC / "pages" / source).read_text(encoding="utf-8")
        assert re.search(r'api\.call\("%s", \{ (?:id|key):? (?:param|id)\b' % tool, text) or f'api.call("{tool}", {{ id }}' in text, kind


def test_the_shipped_interface_has_those_pages(client):
    page = client.get("/")
    assert page.status_code == 200 and '<div id="root">' in page.text.replace("'", '"')
    bundle = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "silvers_hoard" / "static" / "assets").glob("*.js"))
    for kind, (page_name, tool, _) in KINDS.items():
        assert f'"{page_name}"' in bundle and tool in bundle, kind


def test_family_assets_are_served(client):
    for path in ("/api/family/related.js", "/api/family/uri-links.js"):
        response = client.get(path)
        assert response.status_code == 200 and "javascript" in response.headers["content-type"]


def test_related_reads_only_the_saved_name(client, services, monkeypatch):
    from silvers_hoard.hoard_link import fam_related

    monkeypatch.setattr(services.store, "gym", lambda item_id: {
        "id": item_id, "name": "Amber Observatory", "description": "Hidden description",
    })
    queries = []

    def recall(**query):
        queries.append(query)
        return {
            "ok": True, "items": [
                {"uri": "hoard://example/document/1", "locator": "page:3"},
                {"uri": "https://example.test/"},
            ],
            "apps": [
                {"app": "example", "url": "https://example.test/"},
                {"app": "local", "url": "http://localhost:9000"},
            ],
        }

    monkeypatch.setattr(fam_related, "related", recall)
    uri = "hoard://silver/gym/invented"
    response = client.get("/api/family/related", params={
        "uri": uri, "title": "Browser title", "text": "Browser text", "scope": "all", "limit": 20,
    })
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert queries == [{"uri": uri, "title": "Amber Observatory", "exclude_app": "silver", "limit": 6, "timeout_s": 4.0}]
    answer = response.json()
    assert [app["url"] for app in answer["apps"]] == [None, "http://localhost:9000"]
    assert [item["uri"] for item in answer["items"]] == ["hoard://example/document/1#page%3A3"]


@pytest.mark.parametrize("uri", [
    "hoard://silver/trainer/invented", "hoard://silver/gym/missing",
    "hoard://silver/gym/new", "hoard://silver/league/private",
    "hoard://silver/gym/invented#fragment", "hoard://other/gym/invented",
])
def test_unavailable_or_personal_records_do_not_query_memory(client, monkeypatch, uri):
    from silvers_hoard.hoard_link import fam_related

    def unexpected(**_):
        pytest.fail("the central memory must not be queried")

    monkeypatch.setattr(fam_related, "related", unexpected)
    response = client.get("/api/family/related", params={"uri": uri, "title": "Invented title"})
    assert response.json()["reason"] == "declined"


@pytest.mark.parametrize("url", [
    "/elsewhere", "//localhost", "http://localhost@example.test",
    "https://localhost.example.test", "file:///local", "https://localhost\\\\@example.test/",
])
def test_foreign_or_ambiguous_destinations_are_not_linked(url):
    from silvers_hoard.family_items import _local_url

    assert not _local_url(url)
