"""Characters as trainers, battles told in prose, what agents propose and what the other apps can read (family_materials)."""
import json
from pathlib import Path

import pytest

from silvers_hoard import cast, chronicle, family_proposals
from silvers_hoard.hoard_link import fam_materials

from conftest import needs_engine

ROOT = Path(__file__).resolve().parent.parent
TEAM = """Garchomp @ Leftovers
Ability: Rough Skin
EVs: 252 Atk / 4 SpD / 252 Spe
Jolly Nature
- Earthquake
- Outrage

Gengar @ Life Orb
Ability: Cursed Body
- Shadow Ball
- Sludge Bomb"""
NOA = {"name": "Noa Ferrer", "role": "Farera", "personality": "Paciente y terca; guarda secretos del mar.", "speech": "Habla poco.",
       "quotes": [{"text": "—La luz no espera a nadie."}], "revision": "r1", "uri": "hoard://writer/character/7"}


@pytest.fixture
def call(client, services):
    token = {"Authorization": f"Bearer {services.token}"}

    def run(name, args=None, **headers):
        answer = client.post("/api/agent/call", json={"name": name, "arguments": args or {}}, headers={**token, **headers})
        assert answer.status_code == 200, answer.text
        body = answer.json()
        return body.get("result", body)
    run.client, run.token = client, token
    return run


def test_temperament_reads_words_not_pieces():
    mood = cast.temperament(cast.clean(NOA))
    assert mood["style"] == "stall" and "Water" in mood["types"]
    assert "mar" in mood["why"]["Water"]
    assert "Water" not in cast.temperament({"personality": "Marcos marca el paso"})["types"]


def test_member_round_trip_keeps_what_it_does_not_show():
    one = {"species": "Garchomp", "moves": ["Earthquake", "Outrage"], "evs": {"hp": 0, "atk": 252, "def": 0, "spa": 0, "spd": 4, "spe": 252}, "happiness": 12}
    view = family_proposals.member_view(one, "garchomp")
    assert view["evs"] == "252 Atk / 4 SpD / 252 Spe" and view["moves"] == {"1": "Earthquake", "2": "Outrage"}
    assert family_proposals.member_of(view, one) == one
    assert family_proposals.member_ids([{"species": "Mr. Mime"}, {"species": "Mr. Mime"}]) == ["mr-mime", "mr-mime-2"]
    rare = {"species": "Pikachu", "moves": ["Frustration"], "happiness": 0, "gigantamax": True, "dynamaxLevel": 0, "hpType": "Ice", "pokeball": "Luxury Ball"}
    back = family_proposals.member_of(family_proposals.member_view(rare, "pikachu"))      # written again from what a change keeps
    assert back == rare


@needs_engine
def test_a_favourite_waits_too_and_a_pokemon_comes_back_whole(call):
    paste = TEAM + "\n\nPikachu @ Light Ball\nAbility: Static\nHappiness: 0\nPokeball: Luxury Ball\nGigantamax: Yes\n- Surf"
    t = call("trainer_create", {"name": "Marina", "paste": paste})
    mine = {"X-Agent-Session": "s2", "X-Hoard-Mode": "propose"}
    call("trainer_update", {"id": t["id"], "favorite": True, "owner": "Bego", "team": t["team"][:2]}, **mine)
    row = call("proposal_list", {"uri": f"hoard://silver/trainer/{t['id']}"})["proposals"][0]
    whole = call("proposal_get", {"proposal": row["id"]})
    changes = {c["path"]: c["n"] for c in (whole.get("proposal") or whole)["changes"]}
    assert set(changes) == {"favorite", "owner", "team/pikachu"}
    call("proposal_decide", {"proposal": row["id"], "keep": list(changes.values())})
    now = call("trainer_get", {"id": t["id"]})
    assert now["favorite"] and now["owner"] == "Bego" and len(now["team"]) == 2
    call("proposal_undo", {"proposal": row["id"], "changes": list(changes.values())})
    now = call("trainer_get", {"id": t["id"]})
    assert not now["favorite"] and now["owner"] == t["owner"] and now["team"] == t["team"]


@needs_engine
def test_an_agents_changes_wait_and_are_kept_one_by_one(call):
    t = call("trainer_create", {"name": "Marina", "paste": TEAM, "dialogue": {"win": "Otra vez será."}})
    uri, mine = f"hoard://silver/trainer/{t['id']}", {"X-Agent-Session": "s1"}
    opened = call("proposal_open", {"uri": uri, "request": "Más dura"}, **mine)
    team = t["team"]
    team[0]["moves"][1], team[0]["item"] = "Swords Dance", "Choice Scarf"
    out = call("trainer_update", {"id": t["id"], "team": team[:1], "title": "Capitana", "dialogue": {"win": "Vuelve cuando baje la marea."}}, **mine)
    assert out["proposal"]["applied"] is False and call("trainer_get", {"id": t["id"]})["title"] == ""
    whole = call("proposal_get", {"proposal": opened["id"]})
    changes = {c["path"]: c for c in (whole.get("proposal") or whole)["changes"]}
    assert set(changes) == {"title", "dialogue/win", "team/garchomp/moves/2", "team/garchomp/item", "team/gengar"}
    assert changes["team/garchomp/moves/2"]["label"] == "Garchomp, movimiento 2"
    call("proposal_decide", {"proposal": opened["id"], "keep": [changes[p]["n"] for p in ("title", "team/garchomp/moves/2", "team/gengar")],
                             "discard": [changes["dialogue/win"]["n"]]})
    now = call("trainer_get", {"id": t["id"]})
    assert now["title"] == "Capitana" and [m["species"] for m in now["team"]] == ["Garchomp"]
    assert now["team"][0]["moves"] == ["Earthquake", "Swords Dance"] and now["team"][0]["item"] == "Leftovers" and now["dialogue"]["win"] == "Otra vez será."
    call("proposal_undo", {"proposal": opened["id"], "changes": [changes["team/gengar"]["n"]]})
    assert [m["species"] for m in call("trainer_get", {"id": t["id"]})["team"]] == ["Garchomp", "Gengar"]


@needs_engine
def test_a_character_becomes_a_trainer_and_only_what_changed_is_proposed(call, services):
    made = call("trainer_from_character", {"character": NOA})
    t = made["trainer"]
    assert made["existing"] is False and t["title"] == "Farera" and t["ai_style"] == "stall" and len(t["team"]) == 6 and t["dialogue"] == {"intro": "La luz no espera a nadie."}
    assert t["made_from"]["uri"] == NOA["uri"]
    again = call("trainer_from_character", {"character": {**NOA, "role": "Capitana", "revision": "r2"}})
    assert again["existing"] is True and again["trainer"]["id"] == t["id"] and [c["path"] for c in again["changes"]] == ["title"]
    call("trainer_update", {"id": t["id"], "notes": "Mis apuntes"})
    out = services.cast.refresh(t["id"], character={**NOA, "role": "Capitana"}, revision="r2")
    assert out["changed"] == 1 and out["proposal"]["counts"]["pending"] == 1
    assert call("trainer_get", {"id": t["id"]})["notes"] == "Mis apuntes"
    assert services.cast.refresh(t["id"], character={**NOA, "role": "Capitana"}, revision="r2")["changed"] == 0


def test_a_portrait_is_stale_only_when_the_looks_change(services):
    parts = {"look": {"revision": "a"}, "voice": {"revision": "a"}}
    old = cast.clean({**NOA, "portrait": "/a.png", "traits": parts})
    trainer = {"source": {"sheet": old}}
    voice = cast.clean({**NOA, "portrait": "/b.png", "traits": {**parts, "voice": {"revision": "b"}}})
    looks = cast.clean({**NOA, "portrait": "/b.png", "traits": {**parts, "look": {"revision": "b"}}})
    assert [c["path"] for c in services.cast.compare(trainer, voice)["changes"]] == []
    assert [c["path"] for c in services.cast.compare(trainer, looks)["changes"]] == ["avatar"]


@needs_engine
def test_a_battle_and_a_cup_are_told(call, services):
    import time
    ids = [call("trainer_random", {"name": n, "seed": f"{i + 1},2,3,4"})["id"] for i, n in enumerate(("Noa", "Bruno"))]
    cup = call("cup_start", {"title": "Copa del faro", "trainer_ids": ids, "pace": 0})
    for _ in range(240):
        view = call("cup_get", {"id": cup["id"]})
        if view["status"] == "done":
            break
        time.sleep(0.25)
    told = call("cup_tell", {"id": cup["id"]})["markdown"]
    champion = view["names"][view["champion"]]["name"]
    assert told.startswith("# Copa del faro") and "## Final" in told and f"{champion} ganó la copa" in told
    battle = view["rounds"][0][0]["games"][0]["battle_id"]
    es, en = (call("battle_tell", {"id": battle, "lang": lang})["markdown"] for lang in ("es", "en"))
    assert f"Ganó {champion}" in es and f"{champion} won" in en and "| Pokémon | De |" in es
    things = call.client.get("/api/family/things", headers=call.token).json()["things"]
    assert {"trainer", "battle", "cup"} <= {t["kind"] for t in things}
    for kind in ("battle", "cup", "trainer"):
        uri = next(t["uri"] for t in things if t["kind"] == kind)
        look = call.client.get("/api/family/things/preview", params={"uri": uri}, headers=call.token).json()
        assert look["blocks"][0]["as"] == "image"
        assert call.client.get(look["blocks"][0]["src"], headers=call.token).content[:4] == b"\x89PNG"


def test_a_knock_out_by_another_cause_and_a_comeback():
    log = "|start\n|switch|p1a: Ana|Ana, L50|100/100\n|switch|p2a: Bea|Bea, L50|100/100\n|turn|1\n|move|p1a: Ana|Earthquake|p2a: Bea\n|-crit|p2a: Bea\n|-damage|p2a: Bea|0 fnt\n|faint|p2a: Bea\n|turn|2\n|-damage|p1a: Ana|0 fnt|[from] psn\n|faint|p1a: Ana"
    found = [e for e in chronicle.events(log) if e["is"] == "ko"]
    assert found[0] == {"at": 1, "is": "ko", "side": "p2", "mon": "Bea", "by": "Ana", "move": "Earthquake", "crit": True} and found[1]["cause"] == "psn" and len(found) == 2


def test_the_manifest_says_what_the_app_takes_and_gives():
    manifest = json.loads((ROOT / "faustus-plugin.json").read_text(encoding="utf-8"))
    kinds = {t["kind"] for t in manifest["x-family"]["materials"]["things"]}
    assert {"trainer", "battle", "cup", "gym", "league", "arena"} <= kinds
    from silvers_hoard.agent_tools import TOOLS_BY_NAME
    for entry in [*manifest["x-family"]["materials"]["accepts"], *manifest["x-family"]["materials"]["delivers"]]:
        assert entry["tool"] in TOOLS_BY_NAME
    assert fam_materials
