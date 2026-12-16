import hashlib
import json
from types import SimpleNamespace

from silvers_hoard.pmd import EMOTIONS
from silvers_hoard.portrait_coverage import PortraitCoverage
from silvers_hoard.portrait_tools import CoverageArgs, _report


class Portraits:
    """The installed library as its reader sees it: one manifest on disk."""

    def __init__(self, root, entries):
        self.root = root
        (root / "manifest.json").write_text(json.dumps({"emotions": EMOTIONS, "entries": entries}), "utf8")

    def _snapshot(self):
        return json.loads((self.root / "manifest.json").read_text("utf8"))

    def save_review(self, **review):
        sha = hashlib.sha256((self.root / "manifest.json").read_bytes()).hexdigest()
        (self.root / "review.json").write_text(json.dumps({"manifest_sha256": sha, "threshold": 3, "drawn": {}, "alike": {}, **review}), "utf8")


def mon(sid, name, num):
    return {"id": sid, "name": name, "num": num}


def setup(tmp_path):
    full = {e: e + ".png" for e in EMOTIONS}
    portraits = Portraits(tmp_path, {"delphox|0": full, "delphox|1": full, "delphoxmega|0": full,
                                     "delphoxmega|1": {"Normal": "n.png"}, "abra|0": full, "abra|1": full})
    roster = [mon("abra", "Abra", 63), mon("delphox", "Delphox", 655), mon("delphoxmega", "Delphox-Mega", 655), mon("newmon", "Newmon", 1026)]
    return portraits, SimpleNamespace(manifest={"roster": roster})


def test_missing_lists_forms_without_any_portrait_before_the_partial_ones(tmp_path):
    portraits, walking = setup(tmp_path)
    report = PortraitCoverage(portraits, walking).report(show="missing")
    assert report["totals"] == {"forms": 4, "complete": 2, "missing": 47, "alike_forms": 0}
    assert [f["name"] for f in report["forms"]] == ["Newmon", "Delphox-Mega"]
    assert report["forms"][0]["normal"]["missing"] == EMOTIONS
    shiny = report["forms"][1]["shiny"]
    assert shiny["have"] == 1 and "Normal" not in shiny["missing"] and report["forms"][1]["normal"]["missing"] == []


def test_a_written_name_finds_its_form_and_the_pages_follow_each_other(tmp_path):
    coverage = PortraitCoverage(*setup(tmp_path))
    assert [f["id"] for f in coverage.report("Mega Delphox")["forms"]] == ["delphoxmega"]
    assert [f["id"] for f in coverage.report("delphox")["forms"]] == ["delphox", "delphoxmega"]
    assert coverage.report("¿?")["matches"] == 0
    first = coverage.report(limit=3)
    assert first["next_offset"] == 3 and first["matches"] == 4
    last = coverage.report(limit=3, offset=3)
    assert [f["id"] for f in last["forms"]] == ["newmon"] and last["next_offset"] is None


def test_pairs_that_look_alike_count_only_for_the_library_they_were_compared_on(tmp_path):
    portraits, walking = setup(tmp_path)
    coverage = PortraitCoverage(portraits, walking)
    assert coverage.report(show="alike")["reviewed"] is False
    portraits.save_review(alike={"abra|1": [["Sad", "Worried", 0]], "delphox|0": [["Happy", "Joyous", 2], ["Pain", "Sigh", 1]]},
                          drawn={"abra|1": 0b101})
    report = coverage.report(show="alike")
    assert report["reviewed"] and [f["id"] for f in report["forms"]] == ["delphox", "abra"]
    assert report["forms"][1]["shiny"]["alike"] == [{"a": "Sad", "b": "Worried", "pixels": 0}] and report["forms"][1]["shiny"]["drawn"] == 2
    assert [f["id"] for f in coverage.report(show="alike", colour="normal")["forms"]] == ["delphox"]
    Portraits(tmp_path, {"abra|0": {"Normal": "other.png"}})
    assert coverage.report()["reviewed"] is False


def test_the_tool_follows_a_replaced_library(tmp_path):
    portraits, walking = setup(tmp_path)
    s = SimpleNamespace(pmd=SimpleNamespace(portrait_library=portraits, library=walking))
    assert _report(s, CoverageArgs(query="abra"))["forms"][0]["shiny"]["have"] == 16
    (tmp_path / "other").mkdir()
    s.pmd.portrait_library = Portraits(tmp_path / "other", {"abra|0": {"Normal": "n.png"}})
    assert _report(s, CoverageArgs(query="abra"))["forms"][0]["shiny"]["have"] == 0
