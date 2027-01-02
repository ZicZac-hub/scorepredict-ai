"""V64 can never reach V63's official pick, its records, its requests or its page (owner, 27 Dec 2026: "keep v63 still primary")."""
import ast
import json
from datetime import timedelta
from pathlib import Path
import re

import matchday_site as M
import v57_big_five as D
import v64_config as C
import v64_worker as W
from test_v61_owner_lock import DAY, MIDNIGHT, MIN, decision, named                         # noqa: F401
from test_v64_worker import KO, at, everything, result, root, saved                         # noqa: F401

ROOT = Path(M.__file__).parent
OURS = {p.stem for p in ROOT.glob("v64_*.py")}


def imports(path):
    out = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module.split(".")[0])
    return out


def test_only_the_website_view_and_v65_know_v64():
    users = {p.name: imports(p) & OURS for p in ROOT.glob("*.py") if p.stem not in OURS and imports(p) & OURS}
    # Since 28 December 2026 V65 reads V64 through one adapter. Its research and the read-only price agents use V64's
    # mathematics. V63's own files still never import it, so V63 stays an independent comparison.
    assert users.pop("matchday_site.py") == {"v64_site"}
    assert users.pop("v65_adapters.py") == {"v64_worker", "v64_config"}
    # The private V65.1 shadow reads V64's mathematics, data and record helpers. It is no official module (test_v65_1_isolation).
    assert {name for name in users if name.startswith("v65_1_")} == {"v65_1_intel.py", "v65_1_midnight.py", "v65_1_record.py", "v65_1_research.py", "v65_1_worker.py"}
    # The V67 testing engine uses V64's mathematics, and its price side the function that reads raw goal markets. It is no
    # official module either (test_v67_isolation), and it reads none of V64's forecasts.
    assert users.pop("v67_football.py") == {"v64_model"} and users.pop("v67_market.py") == {"v64_model", "v64_data"}
    # V68's Claude helper turns web prices into a grid with the same mathematics as V67. It is a test without weight and reads no
    # forecast of V64 either (test_v68_helper).
    assert users.pop("v68_helper.py") == {"v64_model"}
    assert {name for name in users if not name.startswith("v65_1_")} == {"v65_train.py", "v65_research.py", "zz_agent_market.py", "zz_agent_tactics.py"}
    assert not {p.name for p in ROOT.glob("v6[0-3]_*.py") if imports(p) & OURS}
    for path in [*(ROOT / ".github/workflows").glob("*.yml"), *(ROOT / "scripts").glob("*")]:
        if path.name != "v64-unofficial.yml" and path.is_file():
            assert "v64" not in path.read_text(encoding="utf-8").lower(), path.name


def test_v64_asks_no_provider_and_holds_no_key():
    for name in OURS:
        assert not imports(ROOT / f"{name}.py") & {"requests", "urllib", "http", "api_football", "sportmonks", "socket"}, name
    text = (ROOT / ".github/workflows/v64-unofficial.yml").read_text(encoding="utf-8")
    assert "secrets." not in text and not re.search(r"API_FOOTBALL|GOAL_API|API_KEY", text) and "group: v64-" in text


def test_a_full_v64_day_changes_no_other_file(root):                                        # noqa: F811
    before = {k: v for k, v in everything(root).items() if not k.startswith("v64/")}
    for minutes in (200, 115, 55, 25, 5):
        at(root, minutes)
    result(root, "5", 1, 0)
    result(root, "6", 1, 1)
    before.update({k: v for k, v in everything(root).items() if "/results/" in k})
    at(root, -180)
    assert saved(root) and {k: v for k, v in everything(root).items() if not k.startswith("v64/")} == before
    assert not (root / "zz_agents").exists()


def test_the_official_lock_is_the_same_with_and_without_v64(named, monkeypatch):             # noqa: F811
    named["run"](MIDNIGHT)
    alone = decision(named["root"])
    (D.folder(named["root"]) / "decisions" / (DAY + ".json")).unlink()
    folder = C.folder(named["root"])
    folder.mkdir()
    (folder / "switch.json").write_text(json.dumps({"mode": "live", "approved_by_owner": "2026-12-26"}))
    (folder / "weights.json").write_text("broken")
    W.run(named["root"], (MIDNIGHT - MIN).isoformat())
    named["run"](MIDNIGHT)
    again = decision(named["root"])
    changing = ("issued", "record_sha256")
    assert {k: v for k, v in again.items() if k not in changing} == {k: v for k, v in alone.items() if k not in changing}


def test_the_page_data_is_untouched_while_v64_is_private(root, monkeypatch):                 # noqa: F811
    monkeypatch.delenv("V64_PRIVATE_PREVIEW", raising=False)
    at(root, 55)
    assert M._v64(root, KO, {}) == {}
    (root / "v64/switch.json").write_text(json.dumps({"mode": "live", "approved_by_owner": "2027-01-01"}))
    assert set(M._v64(root, KO, {})) == {"v64"}
    for p in (root / "v64/locks").glob("*.json"):
        p.write_text("{}")
    assert M._v64(root, KO, {})["v64"]["days"][0]["state"] == "invalid"
    monkeypatch.setattr("v64_site.view", lambda *a: 1/0)
    assert M._v64(root, KO, {}) == {}


def test_the_repository_starts_in_shadow_mode_with_reviewed_weights():
    assert C.switch(ROOT / "data")[0] == "shadow"
    rec = W.weights(ROOT / "data")
    assert rec["never_used"] == ["1557530", "1557531"] and rec["mixture"]["scores"] + rec["mixture"]["market"] > 0


def test_the_page_says_it_is_not_official():
    text = (ROOT / "matchday_web/app.js").read_text(encoding="utf-8")
    assert "It is not the official pick and never counts in the official record." in text and "'V64 Unofficial'" in text


def test_v64_and_the_lock_deadline_match_v63s_rule():
    import v59_owner_pair as owner
    assert C.LAST_LOCK == owner.LAST_LOCK and C.PUBLISH_WAIT < timedelta(minutes=10)
