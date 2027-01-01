"""V65.1 can never reach an official pick, its records, its weights or its page. The official engine does not know it exists."""
import ast
import json
from pathlib import Path
import re

import pytest

import v65_1_config as C
import v65_1_worker as W
from test_v65_1_worker import CHOSEN, KO, MIN, finish, root, whole_day                      # noqa: F401

ROOT = Path(C.__file__).parent
OURS = {p.stem for p in ROOT.glob("v65_1_*.py")}
MAY_KNOW = {"app.py": {"v65_1_page"}, "v51_full_evidence.py": {"v65_1_collect"},       # the private page's address, and the loop's last, capped step
            "v67_math.py": {"v65_1_model"}}                                             # the testing engine's pair table: pure mathematics, no forecast


def imports(path):
    out = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module.split(".")[0])
    return out


def test_no_official_module_knows_v65_1():
    # V68 is no official module either: it borrows V65.1's plain arithmetic, and tests/test_v68_select.py proves that nobody official reads V68.
    users = {p.name: imports(p) & OURS for p in ROOT.glob("*.py") if p.stem not in OURS and not p.stem.startswith("v68_") and imports(p) & OURS}
    assert users == MAY_KNOW


def test_the_live_loop_calls_it_last_and_survives_its_failure():
    text = (ROOT / "v51_full_evidence.py").read_text(encoding="utf-8")
    at = text.index("import v65_1_collect")
    assert text.index("v65_week.collect(") < at and text.index("v59_owner_pair.prepare(") < at
    block = text[at - 40:at + 520]
    assert "try:" in block and "except Exception" in block and '"shadow_pair"' in block
    assert text[:at].rindex('if log and mode == "normal" and api is not None:') > text.index("v57_big_five.collect(")      # ordinary mode only


def test_the_shadow_holds_no_key_and_only_the_loop_can_send():
    for name in OURS:
        assert not imports(ROOT / f"{name}.py") & {"requests", "urllib", "http", "api_football", "sportmonks", "socket"}, name
    text = (ROOT / ".github/workflows/v65-1-shadow.yml").read_text(encoding="utf-8")
    assert "secrets." not in text and not re.search(r"API_FOOTBALL|GOAL_API|API_KEY", text) and "V65_1_SHADOW" in text and "group: v65-1-" in text


def everything(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_a_whole_day_changes_no_other_file(root):                                        # noqa: F811
    other = root["root"] / "zz_agents/exact_five_big/decisions/2027-01-09.json"
    other.parent.mkdir(parents=True)
    other.write_text(json.dumps({"status": "skipped", "version": "v63", "reason": "none"}))
    before = {k: v for k, v in everything(root["root"]).items() if not k.startswith("v65_1/")}
    whole_day(root)
    finish(root, {"1": "1-0", "2": "0-0"})
    root["go"](KO + 300*MIN)
    after = everything(root["root"])
    assert {k: v for k, v in after.items() if not k.startswith("v65_1/")} == before and any(k.startswith("v65_1/forecasts/") for k in after)
    assert after["v65_1/switch.json"] == b'{"mode": "shadow"}'


def test_it_has_no_mode_that_makes_it_official():
    assert C.MODES == ("off", "shadow") and "official" not in C.MODES
    body = (ROOT / "v65_1_worker.py").read_text(encoding="utf-8")
    assert "exact_five_big" not in body and body.count('"official": False') >= 2 and '"official": True' not in body


def test_the_released_files_are_usable():
    data = ROOT / "data"
    assert C.mode(data, {}) == "shadow" and C.mode(data, {"V65_1_SHADOW": "off"}) == "off" and all(C.part(data, p) for p in C.PARTS)
    w = W.weights(data)
    assert w and w["proven"] is False and 0 <= w["strength"] <= 1 and w["used_by"] == "the shadow arm intel only"
    rules = json.loads((ROOT / "research/v65_1/protocol.json").read_text(encoding="utf-8"))
    found = json.loads((ROOT / "research/v65_1/results.json").read_text(encoding="utf-8"))
    assert found["protocol"] == rules["version"] and found["counts_as_v65_1_results"] is False
    # What runs is what the written rule allowed: no grid idea passed, so the main arm is V65's own grid.
    assert found["adopted_grid_ideas"] == [] and C.MAIN == "control" and C.CHOICE in found["adopted_selection"]
    assert rules["prospective"]["claim_needs"]["settled_doubles"] == 60 and rules["prospective"]["claim_needs"]["matches"] == 1000


@pytest.mark.parametrize("path,locked", [("data/v65_1/forecasts/2027-01-10/own_1.json", True), ("data/v65_1/selection/2027-01-10.json", True), ("data/v65_1/grids/2027-01-10.json", True), ("data/v65_1/midnight/2027-01-10.json", True),
                                         ("data/v65_1/scoreboard.json", False), ("data/v65_1/status.json", False)])
def test_the_archive_keeps_and_guards_every_record(path, locked):
    from archive_tools import history, integrity, versions
    assert bool(integrity.LOCKED.match(path)) is locked
    reader = next(c for c in vars(history).values() if hasattr(c, "v65_register"))(type("Store", (), {"now": "2027-01-10", "add": lambda self, *a: 1})(), ROOT)
    assert bool(reader.handler(path)) is locked and reader.handler("data/v65_1/reviews/2027-01-10_own.json")
    assert versions.label_of("v65_1_model.py") == "V65.1" and versions.ANNOUNCED.match("v65_1_model.py")
