import io
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from silvers_hoard.engine import Engine
from silvers_hoard.errors import SilverError
from silvers_hoard.services import Services


def test_delayed_exit_of_old_engine_does_not_fail_new_call(tmp_path):
    engine = Engine(lambda: "", tmp_path, tmp_path)
    old = SimpleNamespace(stdout=iter(()))
    stdin = io.StringIO()
    replacement = SimpleNamespace(stdin=stdin, poll=lambda: None)
    engine._proc = replacement

    def flush():
        request_id = json.loads(stdin.getvalue())["id"]
        engine._read(old)
        assert not engine._pending[request_id]["event"].is_set()
        replacement.stdout = iter([json.dumps({"id": request_id, "ok": True, "result": "new engine"})])
        engine._read(replacement)

    stdin.flush = flush
    assert engine.call("ping", timeout=0) == "new engine"


def test_current_engine_exit_still_wakes_its_caller(tmp_path):
    engine = Engine(lambda: "", tmp_path, tmp_path)
    stdin = io.StringIO()
    proc = SimpleNamespace(stdin=stdin, stdout=iter(()), poll=lambda: None)
    engine._proc = proc
    stdin.flush = lambda: engine._read(proc)

    with pytest.raises(SilverError) as failure:
        engine.call("ping", timeout=0)
    assert failure.value.code == "engine_unavailable"


@pytest.mark.parametrize("broken", ["engine", "neural"])
def test_shutdown_closes_remaining_components_after_failure(broken):
    svc = SimpleNamespace(_cancel={"active": False}, cups=SimpleNamespace(stopped=False),
                          pool=Mock(), engine=Mock(), neural=Mock(), pvp=Mock(), store=Mock())
    getattr(svc, broken).stop.side_effect = OSError("stop failed")

    with pytest.raises(OSError, match="stop failed"):
        Services.stop(svc)

    assert svc._cancel == {"active": True}
    assert svc.cups.stopped
    svc.pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    svc.engine.stop.assert_called_once_with()
    svc.neural.stop.assert_called_once_with()
    svc.pvp.stop.assert_called_once_with()
    svc.store.close.assert_called_once_with()
