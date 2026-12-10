"""Exercise the built family UI over HTTP using only synthetic records."""

import os
import socket
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn

from silvers_hoard.config import Config
from silvers_hoard.hoard_link import fam_know, fam_open, fam_related
from silvers_hoard import main


@pytest.fixture
def family_server(monkeypatch, tmp_path):
    static = os.environ.get("SILVER_TEST_STATIC")
    if static:
        monkeypatch.setattr(main, "STATIC_DIR", Path(static))
    monkeypatch.setenv("HOARD_COPILOT", "0")
    fam_related.forget()
    calls = []

    def recall(query, **options):
        calls.append(("recall", query))
        if query == "Silent Observatory":
            return {"ok": False, "kind": "app_down"}
        if query == "Broken Observatory":
            return {"ok": False, "kind": "tool_error"}
        if query == "Quiet Observatory":
            return {"ok": True, "result": {"hits": []}}
        time.sleep(2.5)
        return {"ok": True, "result": {"hits": [{
            "uri": "hoard://notes/document/fixture",
            "title": "Observatory notebook",
            "app": "notes",
            "snippet": "<b>Invented excerpt</b>",
            "locator": "page:3",
            "scope": fam_related.DEFAULT_SCOPE,
        }]}}

    def resolve(uri, locator=None, **options):
        calls.append(("resolve", uri))
        return {"ok": True, "url": url + "/#/gimnasios", "exact": True,
                "app": "notes", "app_name": "Notes", "action": "open"}

    def open_in_app(uri, locator=None, **options):
        calls.append(("open", uri))
        return {"ok": True, "opened": True, "status": 200}

    monkeypatch.setattr(fam_know, "recall", recall)
    monkeypatch.setattr(fam_open, "open_target", resolve)
    monkeypatch.setattr(fam_open, "open_in_app", open_in_app)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("localhost", 0))
        port = listener.getsockname()[1]
        url = f"http://localhost:{port}"
        app = main.create_app(Config(data_dir=tmp_path / "silver", data_dir_configured=True, port=port, background=False))
        server = uvicorn.Server(uvicorn.Config(app, interface="asgi3", log_level="error"))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            start = time.monotonic()
            while not server.started and worker.is_alive() and time.monotonic() - start < 10:
                time.sleep(0.025)
            assert server.started

            def create(name, description=""):
                with httpx.Client(base_url=url, trust_env=False) as http:
                    leader = http.post("/api/ui/call", json={"name": "trainer_create", "arguments": {
                        "name": "Fixture Leader", "format": "gen9customgame",
                        "team": [{"species": "Pikachu", "moves": ["Thunderbolt"]}],
                    }})
                    assert leader.is_success, leader.text
                    result = http.post("/api/ui/call", json={"name": "gym_save", "arguments": {
                        "name": name, "description": description, "leader_id": leader.json()["id"],
                    }})
                    assert result.is_success, result.text
                    return result.json()["id"]

            yield url, calls, create
        finally:
            server.should_exit = True
            worker.join(timeout=10)
            fam_related.forget()


@pytest.fixture
def chromium():
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as runtime:
        if not Path(runtime.chromium.executable_path).is_file():
            pytest.skip("install the Playwright Chromium browser")
        with runtime.chromium.launch(headless=True) as browser:
            yield browser


@pytest.mark.parametrize(("width", "lang"), [(1440, "es"), (390, "en")])
def test_family_arrival_related_and_links(family_server, chromium, width, lang):
    from playwright.sync_api import expect

    url, calls, create = family_server
    gym_id = create("Amber Observatory", "<b>Invented note</b> hoard://notes/document/fixture")
    page = chromium.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
    page.add_init_script(f"localStorage.setItem('silver-lang', '{lang}')")
    page.goto(f"{url}/#/gimnasio/{gym_id}?from=family")
    heading = page.get_by_role("heading", name="Amber Observatory")
    expect(heading).to_be_focused()
    expect(heading).to_have_attribute("data-hoard-arrived", "")
    expect(page.locator("html")).to_have_attribute("lang", lang)
    live = "Abierto desde la familia: Amber Observatory" if lang == "es" else "Opened from the family: Amber Observatory"
    expect(page.get_by_text(live, exact=True)).to_be_attached()
    expect(page.locator("hoard-links")).to_contain_text("<b>Invented note</b>")
    assert page.locator("hoard-links b").count() == 0
    expect(page.locator("hoard-links a[data-hoard-uri]")).to_be_visible()

    related = page.locator("hoard-related")
    related.scroll_into_view_if_needed()
    expect(page.get_by_text("Sigue buscando…" if lang == "es" else "Still looking…")).to_be_visible()
    result = related.get_by_role("link", name="Observatory notebook", exact=False)
    expect(result).to_be_visible()
    expect(related.get_by_text("<b>Invented excerpt</b>", exact=True)).to_be_visible()
    assert related.locator("b").count() == 0
    assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
    expect(heading).not_to_have_attribute("data-hoard-arrived", "", timeout=7000)

    result.focus()
    with page.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/api/family/open")):
        page.keyboard.press("Enter")
    assert ("open", "hoard://notes/document/fixture#page%3A3") in calls
    assert [query for action, query in calls if action == "recall"] == ["Amber Observatory"]
    assert errors == []

    page.goto(f"{url}/#/gimnasio/absent?from=family")
    missing = "Este elemento ya no está" if lang == "es" else "This item is no longer available"
    expect(page.get_by_role("heading", name=missing)).to_be_focused()
    back = page.get_by_role("link", name="Volver a la lista" if lang == "es" else "Back to the list")
    back.focus()
    page.keyboard.press("Enter")
    expect(page).to_have_url(f"{url}/#/gimnasios")
    page.close()


def test_memory_stopped_error_and_empty_are_distinct(family_server, chromium):
    from playwright.sync_api import expect

    url, _, create = family_server
    page = chromium.new_page(viewport={"width": 390, "height": 820})
    page.add_init_script("localStorage.setItem('silver-lang', 'es')")
    for title, message in (
        ("Silent Observatory", "La memoria central no está en marcha."),
        ("Broken Observatory", "La memoria central no ha podido contestar."),
        ("Quiet Observatory", "Nada relacionado en otras aplicaciones"),
    ):
        gym_id = create(title)
        page.goto(f"{url}/#/gimnasio/{gym_id}")
        related = page.locator("hoard-related")
        related.scroll_into_view_if_needed()
        expect(related.get_by_text(message, exact=True)).to_be_visible()
    page.close()
