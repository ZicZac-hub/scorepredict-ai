"""Prospective routing checks using synthetic forecasts and the live pair ranker."""
from datetime import timedelta
from types import SimpleNamespace

import numpy as np

import v52_live as live

DAY = "2026-12-16"
AT = live.V.utc("2026-12-15T14:00:00+00:00")


def slate(majors=0, missing=()):
    rows = []
    for i in range(4):
        rows.append({"forecast": dict(fixture_id=str(i), league_id=39 if i < majors else 233,
                                      home_team_id=i*2, away_team_id=i*2+1,
                                      home_team="Home"+chr(65+i), away_team="Away"+chr(65+i),
                                      kickoff_utc=(AT+timedelta(hours=1)).isoformat())})

    def model(row, at):
        q = np.zeros((11, 11))
        q[:4, :4] = 1
        if row["forecast"]["league_id"] == 233:
            q[1, 0] = 8
        return dict(row=row, core_evidence=int(row["forecast"]["fixture_id"]) not in missing,
                    matrix=q/q.sum())

    return SimpleNamespace(rows_at=lambda at: {"big": {DAY: rows[:majors]}, "world": {DAY: rows}},
                           model=model, weights=lambda at: {})


def decide(source):
    return live.E.evaluate_instant(live._OfficialPairSlates(source), "big", DAY, AT, 60)


def test_world_day_is_scheduled_without_adding_singles(monkeypatch):
    pools = {"big": {}, "world": {DAY: [1, 2], "2026-12-15": [3, 4]}}
    monkeypatch.setattr(live.F51, "_candidates", lambda *a, **kw: pools)
    assert live._candidates(None, AT)["big"] == {DAY: []}


def test_fallback_preview_and_lock():
    source = slate()
    view = live._OfficialPairSlates(source)
    _, preview = live.E._preview(view, "big", DAY, AT-timedelta(minutes=5), 60)
    result = decide(source)
    assert result["decided"] and len(result["ranked"]) == 6
    assert result["ranked"][0][3][:5] == preview[0][3][:5]
    assert len({(x["score1"], x["score2"]) for x in preview[0][3][:5]}) == 5
    assert source.rows_at(AT)["big"][DAY] == []
    assert len(source.rows_at(AT)["world"][DAY]) == 4


def test_major_priority_even_with_higher_world_mass():
    result = decide(slate(2))
    assert len(result["ranked"]) == 1
    assert all(m["_official_pool"] == "big" for m in result["ranked"][0][1:3])
    assert decide(slate(2, (0,)))["ranked"][0][1]["_official_pool"] == "world"


def test_insufficient_evidence_blocks_pick():
    assert not decide(slate(0, (0, 1, 2)))["ranked"]


def test_missed_lock_and_existing_record(tmp_path):
    now = AT+timedelta(minutes=11)
    args = tmp_path, slate(), "big", DAY, now, lambda: now, 60, timedelta(minutes=10)
    assert live.decide_day(*args, publish=False)["status"] == "missed_lock"
    path = tmp_path / live.V.OUT_NAME / live.SET_DIR / (DAY+".json")
    path.parent.mkdir(parents=True)
    path.write_text("{}")
    assert live.decide_day(*args)["status"] == "already_frozen"
    assert path.read_text() == "{}"
