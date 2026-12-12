"""The method catalogue: every listed source exists, stages and AI use are labelled."""
from pathlib import Path

import method_registry as M

REPO = Path(__file__).resolve().parents[1]


def test_every_listed_source_file_exists():
    reg = M.registry(REPO)
    missing = {m["id"]: m["sources_missing"] for m in reg["methods"] if m["sources_missing"]}
    assert missing == {}


def test_entries_are_labelled_and_unique():
    stages = {"collection", "forecast", "ranking", "selection", "calibration", "evaluation", "settlement"}
    ids = [m["id"] for m in M.METHODS]
    assert len(ids) == len(set(ids))
    for m in M.METHODS:
        assert m["section"] in M.SECTIONS and set(m["stages"]) <= stages and m["stages"]
        assert m["ai"] in {"none", "commentary", "numerical", "unverified"}
    assert next(m for m in M.METHODS if m["id"] == "V1")["confirmed"] is False


def test_branch_names_are_classified_without_counting_them():
    out = M.branch_experiments(["main", "exact-strong-11", "data/analyst-2026-12-11", "claude/research-2026-12-13",
                                "archive/pre-reference-upgrade-v6-2026-11-13"])
    assert [b["branch"] for b in out] == ["claude/research-2026-12-13", "exact-strong-11"]
    assert all(b["frozen_records_on_main"] is False for b in out)


def test_history_series_link_to_registry_entries():
    import exact_five_history as H
    linked = {s for m in M.METHODS for s in m["series"]}
    for series in ("v48_daily", "v51_big", "v50_strong", "v47_pro", "v49", "v23_baseline_v8"):
        assert series in linked
    assert H.CATEGORY_LABELS["daily"] == "Daily picks"
