"""x-family.open: the Hub's own resolver turns the URI of a saved battle, trainer, gym, league or cup into the page
this app serves for it. Silver mounts neither «related across the family» nor «family links»: it publishes nothing to
the central memory and its pages show no text written elsewhere."""

from __future__ import annotations

import json
import os
import re
import subprocess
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
}
# (uri, path expected under the app's address)
CASES = [(f"hoard://silver/{kind}/x_7f3a", f"/#/{page}/x_7f3a") for kind, (page, _, _) in KINDS.items()] + [
    ("hoard://silver/battle/b%20x", "/#/combate/b%20x"),
    ("hoard://silver/trainer/t_1#turn:4", "/#/entrenador/t_1"),
]
NOT_LINKED = ["hoard://silver/job/j_1", "hoard://silver/arena/a_1", "hoard://silver/battle/b_1/extra"]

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
    python = next((HUB / rel for rel in (".venv/Scripts/python.exe", ".venv/bin/python", "venv/Scripts/python.exe",
                                         "venv/bin/python") if (HUB / rel).is_file()), None)
    if python is None or not (HUB / "hoard_link" / "hub" / "open_uri.py").is_file():
        pytest.skip("the Hub repository (with its venv) is not next to this one; set HOARD_HUB_DIR")
    script = tmp_path / "resolve_with_hub.py"
    script.write_text(RESOLVER, encoding="utf-8")
    out = subprocess.run([str(python), str(script), str(HUB)], input=json.dumps({"manifest": _manifest(), "cases": cases}),
                         capture_output=True, text=True, timeout=120, cwd=str(tmp_path))
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_open_patterns_are_valid_for_the_hub(tmp_path):
    declared = _manifest()["x-family"]["open"]
    answer = _hub_resolve(tmp_path, [])
    assert answer["errors"] == [] and answer["patterns"] == len(declared) == len(KINDS)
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
        assert re.search(r'api\.call\("%s", \{ id: param\b' % tool, text), kind


def test_the_shipped_interface_has_those_pages(client):
    page = client.get("/")
    assert page.status_code == 200 and '<div id="root">' in page.text.replace("'", '"')
    bundle = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "silvers_hoard" / "static" / "assets").glob("*.js"))
    for kind, (page_name, tool, _) in KINDS.items():
        assert f'"{page_name}"' in bundle and tool in bundle, kind


def test_no_family_question_leaves_this_app(client):
    # neither «related across the family» nor «family links» is mounted: no route, no script, nothing to ask
    for path in ("/api/family/related", "/api/family/related.js", "/api/family/open", "/api/family/uri-links.js"):
        r = client.get(path, params={"uri": "hoard://silver/battle/b_1", "title": "Invented"})
        assert r.status_code == 404 or "text/html" in r.headers.get("content-type", ""), path
    source = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "silvers_hoard").glob("*.py"))
    assert "fam_related" not in source and "fam_open" not in source
