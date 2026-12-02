import httpx

from silvers_hoard.hoard_link import where


def test_cold_copilot_info_does_not_discover_upstream(client, monkeypatch):
    def unexpected_discovery(*args, **kwargs):
        raise AssertionError("cold info tried to discover Faustus")

    monkeypatch.setattr(where, "faustus_urls", unexpected_discovery)
    response = client.get("/api/copilot/info")

    assert response.status_code == 200
    info = response.json()
    assert info["app_id"] == info["tool_server_id"] == "silver"
    assert info["data_space_id"]
    assert info["panel_url"] == "/api/copilot/panel.js"
    assert info["destination"] == "unknown"
    assert info["settings_url"] is None


def test_copilot_launcher_and_explicit_recheck_share_the_cached_destination(client, monkeypatch):
    upstream = "http://127.0.0.1:9"
    checks = []

    async def probe(_client, url, **kwargs):
        checks.append(url)
        return httpx.Response(200, json={"contract_version": "test"})

    monkeypatch.setattr(where, "faustus_urls", lambda *args, **kwargs: [upstream])
    monkeypatch.setattr(httpx.AsyncClient, "get", probe)
    selected = client.get("/api/copilot/info?recheck=1").json()
    assert selected["destination"] == "pc"
    assert selected["settings_url"] == f"{upstream}/studio/settings"
    assert client.get("/api/copilot/info").json() == selected
    assert checks == [f"{upstream}/api/hoard-copilot/capabilities"]
    launcher = client.get("/api/copilot/launcher.js")
    assert launcher.status_code == 200
    assert "/api/copilot/info?recheck=1" in launcher.text
