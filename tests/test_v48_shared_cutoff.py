import json

import pytest

import v48_value_research as research


FIRST = "2026-11-29T08:00:00Z"
SECOND = "2026-11-29T10:00:00Z"
EARLY = "2026-11-29T07:30:00Z"
LATE = "2026-11-29T09:00:00Z"
NOW = "2026-11-30T12:00:00Z"


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _fixture(fid, kickoff):
    return {"provider": "API-Football", "fixture_id": fid, "kickoff_utc": kickoff, "league": "Test League",
            "home_team": f"City {fid}", "away_team": f"United {fid}",
            "home_team_id": fid + "1", "away_team_id": fid + "2"}


def _capture(base, fixture, observed, updated, preferred=(0, 0)):
    fid = fixture["fixture_id"]
    quotes = [{"fixture_id": fid, "kickoff_utc": fixture["kickoff_utc"], "bookmaker": f"Book {book}",
               "market": "correct_score_90min", "score": [h, a],
               "decimal_odds": 2 if (h, a) == preferred else 10,
               "observed_at_utc": observed, "updated_at_utc": updated}
              for book in range(3) for h in range(4) for a in range(3)]
    stamp = observed.replace(":", "").replace("-", "")
    _write(base / "odds" / fid / f"{stamp}.json", {"correct_score_market_quotes": quotes})


def _setup(tmp_path):
    base = tmp_path / "v47_pro_five"
    fixtures = [_fixture("1", FIRST), _fixture("2", SECOND)]
    _write(base / "fixtures" / "2026-11-29.json", {"fixtures": fixtures})
    for fixture in fixtures:
        _write(base / "results" / f"{fixture['fixture_id']}.json", {
            **fixture, "evidence_version": 2, "score_basis": "regulation", "status": "FT",
            "verified_at_utc": NOW, "home_goals": 0, "away_goals": 0,
        })
    _capture(base, fixtures[0], EARLY, EARLY)
    return base, fixtures


def test_later_leg_uses_prices_observed_before_earlier_lock(tmp_path):
    base, fixtures = _setup(tmp_path)
    _capture(base, fixtures[1], EARLY, EARLY)
    _capture(base, fixtures[1], LATE, LATE, preferred=(3, 2))

    report = research.shared_cutoff_replay(tmp_path, now=NOW)

    [day] = report["rows"]
    assert day["cutoff_utc"] == "2026-11-29T07:40:00+00:00"
    assert day["fixture_ids"] == ["1", "2"]
    assert day["exact_five"]["lines"][0] == ["0-0", "0-0"]
    assert day["exact_five"]["lines"] == day["ten_with_five"]["lines"][:5]
    assert report["exact_five"]["hits"] == report["exact_five"]["days"] == 1


@pytest.mark.parametrize("observed,updated", [(LATE, EARLY), (EARLY, LATE)])
def test_pair_never_locks_when_second_leg_only_has_future_quote(tmp_path, observed, updated):
    base, fixtures = _setup(tmp_path)
    _capture(base, fixtures[1], observed, updated)

    report = research.shared_cutoff_replay(tmp_path, now=NOW)

    assert report["rows"] == [{"day": "2026-11-29", "status": "no_pair"}]
    assert report["exact_five"]["days"] == 0


def test_replay_does_not_drop_pair_with_unverified_final(tmp_path):
    base, fixtures = _setup(tmp_path)
    _capture(base, fixtures[1], EARLY, EARLY)

    report = research.shared_cutoff_replay(tmp_path, now="2026-11-30T08:00:00Z")

    [day] = report["rows"]
    assert day["status"] == "pending"
    assert day["fixture_ids"] == ["1", "2"]
    assert day["exact_five"]["hit"] is None
    assert report["exact_five"]["days"] == 0
