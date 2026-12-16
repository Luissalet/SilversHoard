from conftest import TEAM, needs_engine, wait_for
from test_battles import first_choice

from silvers_hoard import play_sessions as ps

pytestmark = needs_engine
GAME = {"uri": "hoard://gamerhoard/game/demo", "revision": "2026-12-16T10:00:00Z"}


def request(id_="r1", fmt="gen9customgame", start="2026-12-20T18:00:00Z"):
    return {"v": 1, "request_id": id_, "flow_id": "f1", "origin": {"uri": "hoard://gamerhoard/plan/demo", "locator": "k1", "revision": id_},
            "scope": {"sphere": "personal"}, "project": {"uri": "hoard://atlas/project/p", "revision": "1"},
            "payload": {"game": GAME, "session_key": "k1", "format": fmt, "caption": "Demo", "start": start}}


def play_out(call, battle):
    since = battle["log_length"]
    for _ in range(400):
        req = battle["requests"].get("p1")
        if not req or battle["status"] != "live":
            break
        battle = call("battle_choose", {"id": battle["id"], "side": "p1", "choice": first_choice(req), "since": since})
        since = battle["log_length"]
    assert battle["status"] == "ended"
    return battle


def test_reservation_battle_and_replay_share_one_address(call, services, monkeypatch):
    sent = []

    def fake(app, tool, args, timeout_s=0):
        sent.append((tool, args))
        if tool == "gamer_reservation":
            return {"ok": True, "data": {"reservation": {"key": "k1", "state": "planned"}}}
        if tool == "attach_game_replay":
            return {"ok": True, "data": {"status": "done", "request_id": args["request_id"], "result": {**args["payload"]["session"], "revision": "9"}}}
        return {"ok": True, "data": {}}

    monkeypatch.setattr(ps, "call_tool", fake)
    me = call("trainer_create", {"name": "Player A", "paste": TEAM})
    foe = call("trainer_create", {"name": "Player B", "paste": TEAM})
    first = call("prepare_game_session", request())
    assert first["status"] == "done" and call("prepare_game_session", request()) == first
    assert call("prepare_game_session", {**request(), "flow_id": "other"})["code"] == "request_mismatch"
    assert call("family_delivery_get", {"request_id": "r1"}) == first
    moved = call("prepare_game_session", request("r2", "gen9ou", "2026-12-21T18:00:00Z"))
    assert moved["result"]["uri"] == first["result"]["uri"] and moved["result"]["revision"] == "2"
    bid = first["result"]["uri"].rsplit("/", 1)[1]
    ready = call("battle_get", {"id": bid})
    assert ready["status"] == "prepared" and ready["format"] == "gen9ou" and ready["session"]["start"].startswith("2026-12-21")
    assert [s["battles"] for s in call("game_sessions_list", {"status": "prepared"})["sessions"]] == [[bid]]

    live = call("battle_start", {"p1": {"trainer_id": me["id"], "human": True}, "p2": {"trainer_id": foe["id"]}, "format": "gen9customgame", "battle_id": bid})
    assert live["id"] == bid and live["status"] == "live"
    play_out(call, live)
    done = wait_for(lambda: (v := call("battle_get", {"id": bid})["session"])["delivery"] == "done" and v)
    assert done["session"]["uri"] == ps.session_uri("demo", f"silver-{done['id']}") and done["attached"] == 1
    log_args = next(a for t, a in sent if t == "gamer_log_session")
    assert log_args["planKey"] == "k1" and log_args["minutes"] >= 1
    turns = next(a for t, a in sent if t == "attach_game_replay")["payload"]["turns"]
    assert [t["source"]["locator"] for t in turns][:2] == ["turn:1", "turn:2"] and turns[0]["index"] == 0

    again = call("battle_start", {"p1": {"trainer_id": me["id"], "human": True}, "p2": {"trainer_id": foe["id"]}, "format": "gen9customgame", "battle_id": bid})
    assert again["id"] != bid and again["session"]["battles"] == [bid, again["id"]]


def test_turns_have_addresses_and_notes_keep_them(call, services):
    log = "|start\n|turn|1\n|move|p1a: A|Tackle|p2a: B\n|turn|2\n|faint|p2a: B\n|win|X"
    bid = services.store.add_battle({"kind": "watch", "status": "ended", "format": "gen9ou", "log_text": log, "turns": 2, "p1": {"name": "X"}, "p2": {"name": "Y"}})
    got = call("battle_turns", {"id": bid})
    assert [t["uri"] for t in got["turns"]] == [f"hoard://silver/battle/{bid}#turn%3A1", f"hoard://silver/battle/{bid}#turn%3A2"]
    assert got["turns"][1]["faints"] == [{"side": "p2", "pokemon": "B"}]
    note = call("replay_mark_save", {"battle_id": bid, "position": 2, "title": "El golpe"})
    assert note["path"].endswith("?turn=2") and call("replay_mark_get", {"id": note["id"]})["title"] == "El golpe"
    call("replay_mark_save", {"battle_id": bid, "position": 9}, status=400)
    assert call("replay_mark_save", {"id": note["id"], "title": "Otro"})["position"] == 2
    assert len(call("replay_marks", {"query": "otro"})["marks"]) == 1
    call("battles_delete", {"ids": [bid]})
    assert call("replay_marks", {})["marks"] == []


def test_formats_named_with_words(services):
    names = [services.play_sessions.resolve_format(x) for x in ("gen9ou", "OU", "tiempo real", "dobles ou")]
    assert names[0] == ("gen9ou", "classic") and names[1][0].endswith("ou") and names[2][1] == "realtime"


def test_session_turns_label_notes_and_knockouts():
    turns = [{"turn": n, "index": n - 1, "locator": f"turn:{n}", "moves": [], "faints": [{"pokemon": "Rotom"}] if n == 10 else []} for n in range(1, 41)]
    rows = ps.session_turns(turns, [{"position": 4, "title": "Apertura"}], "classic")
    assert len(rows) == 40 and {t["turn"]: t["label"] for t in rows if t["label"]} == {4: "Apertura", 10: "K. O. Rotom"}
