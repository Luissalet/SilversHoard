from fastapi.testclient import TestClient


def test_silver_link_health_uses_only_the_http_bridge(tmp_path, monkeypatch):
    from silvers_hoard import main
    from silvers_hoard.config import Config
    from silvers_hoard.hoard_link import family

    class TokenOnly:
        config = Config(data_dir=tmp_path / "data", port=59125)
        token = "synthetic-link-health-token"

        def start(self):
            pass

        def stop(self):
            pass

        def __getattr__(self, name):
            raise AssertionError(f"Probe accessed {name}")

    def forbidden(*args, **kwargs):
        raise AssertionError("Probe emitted an audit event")

    monkeypatch.setattr(family, "record_call", forbidden)
    static = tmp_path / "static"
    static.mkdir()
    monkeypatch.setattr(main, "STATIC_DIR", static)
    app = main.create_app(services=TokenOnly())
    with TestClient(app, base_url="http://127.0.0.1:59125") as client:
        before = sorted(tmp_path.rglob("*"))
        probe = next(t for t in client.get("/api/agent/tools").json()["tools"] if t["name"] == "silver_link_health")
        assert probe["annotations"]["readOnlyHint"] is True
        assert not probe["inputSchema"].get("required")
        body = {"name": probe["name"]}
        headers = {"Authorization": "Bearer " + TokenOnly.token}
        for path, history in (("/api/agent/call", []), ("/api/agent/call/", [307])):
            assert client.post(path, json=body).status_code == 401
            result = client.post(path, json=body, headers=headers)
            assert result.status_code == 200
            assert result.json() == {"ok": True, "app": "silver", "status": "ready"}
            assert [entry.status_code for entry in result.history] == history
        for path in ("/api/agent/CALL", "/api/agent/CALL/"):
            assert client.post(path, json=body, headers=headers).status_code in (404, 405)
        assert client.post("/api/agent/call", json={**body, "arguments": {"extra": 1}},
                           headers=headers).status_code == 400
        assert sorted(tmp_path.rglob("*")) == before
