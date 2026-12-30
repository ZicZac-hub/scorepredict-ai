"""A file name or same day alone is never evidence for a scored forecast."""
from datetime import timedelta

import pytest

import v67_config as C
import v67_results as R
import v67_select as S
from test_v67_worker import locked
from v67_world import DAY, MIDNIGHT, put


def saved(root, f, at, **changes):
    row = {**f, "provider": "API-Football", "status": "FT", "score_basis": "regulation",
           "home_goals": 2, "away_goals": 1, "verified_at_utc": at.isoformat(), **changes}
    put(root / f"v47_pro_five/results/{f['fixture_id']}.json", row)


@pytest.mark.parametrize("field", ["fixture_id", "home_team_id", "away_team_id"])
def test_a_final_in_the_right_file_must_still_name_the_right_game(tmp_path, field):
    f = {"fixture_id": "12", "home_team_id": "41", "away_team_id": "5", "kickoff_utc": MIDNIGHT.isoformat()}
    at = MIDNIGHT + timedelta(hours=3)
    saved(tmp_path, f, at, **{field: "33"})
    assert R.Scores(tmp_path, at).of(f, MIDNIGHT - timedelta(hours=1)) == ("invalid", None)


def test_after_an_earlier_kickoff_a_late_forecast_is_void(tmp_path):
    f = {"fixture_id": "12", "home_team_id": "41", "away_team_id": "5", "kickoff_utc": MIDNIGHT.isoformat()}
    at = MIDNIGHT + timedelta(hours=3)
    saved(tmp_path, f, at, kickoff_utc=(MIDNIGHT - timedelta(minutes=25)).isoformat())
    assert R.Scores(tmp_path, at).of(f, MIDNIGHT - timedelta(minutes=20)) == ("void", None)
    assert R.Scores(tmp_path, at).of(f, MIDNIGHT - timedelta(minutes=30)) == ("finished", [2, 1])


def test_a_fresh_seal_does_not_bind_swapped_grids_to_other_teams(tmp_path):
    _, rec = locked(tmp_path)
    assert S.valid(rec)
    assert not S.valid(C.seal({**rec, "fixtures": rec["fixtures"][::-1]}))


def test_an_unrelated_or_wrongly_paid_grade_cannot_count(tmp_path):
    _, rec = locked(tmp_path)
    at = C.utc(rec["first_kickoff"]) + timedelta(hours=5)
    for f, score in zip(rec["fixtures"], rec["lines"][0]):
        h, a = map(int, score.split("-"))
        saved(tmp_path, f, at, home_goals=h, away_goals=a)
    R.settle(tmp_path, at)
    path = S.path_of(tmp_path, "results", DAY)
    valid = C.read(path)
    assert R.pair_table(tmp_path, at)["won"] == 1
    for change in ({"decision": "other"}, {"state": "lost"}, {"matches": valid["matches"][::-1]},
                   {"at": (at + timedelta(hours=1)).isoformat()}):
        put(path, {**valid, **change})
        assert R.pair_table(tmp_path, at)["settled"] == 0
        assert R.comparisons(tmp_path, R.Scores(tmp_path, at))["finished_pairs"] == 0


def test_official_total_includes_verified_fallbacks(tmp_path):
    record = {"issued": {"picks": 4, "hits": 2, "range": [.1, .9], "expected": .4},
              "compared": 3, "arms": {"v65": {"hits": 1}, "v63": {"hits": 1}}}
    put(tmp_path / "zz_agents/v65/scoreboard.json", {"pairs": {"official": record}})
    result = R.other_engines(tmp_path)
    assert (result["V65"]["settled"], result["V65"]["won"]) == (4, 2)
    assert (result["V63"]["settled"], result["V63"]["won"]) == (3, 1)


def sealed(row, key="sha256"):
    from v66_data import digest
    return {**row, key: digest(row)}


def test_comparison_requires_both_verified_locks_and_preserves_each_order(tmp_path):
    _, shadow = locked(tmp_path)
    at = C.utc(shadow["first_kickoff"]) + timedelta(hours=8)
    for f, score in zip(shadow["fixtures"], shadow["lines"][0]):
        h, a = map(int, score.split("-"))
        saved(tmp_path, f, at, home_goals=h, away_goals=a)
    R.settle(tmp_path, at)
    found = R.Scores(tmp_path, at)
    graded = R.pair_table(tmp_path, at, found)
    assert graded["won"] == 1
    def compare(legs, state="verified"):
        row = sealed({"day": DAY, "status": "frozen", "prediction_engine": "V65", "issued": shadow["issued"],
                      "cutoff": shadow["cutoff"], "legs": [{"fixture": f} for f in legs],
                      "lines": [line[::-1] for line in shadow["lines"]]}, "record_sha256")
        put(tmp_path / f"zz_agents/exact_five_big/decisions/{DAY}.json", row)
        summary = {"state": state, "sha256": row["record_sha256"]}
        put(tmp_path / "zz_agents/v65/scoreboard.json", sealed({"engine": "V65", "checked_at": at.isoformat(),
                "decisions": {"official": {DAY: summary}}}))
        return R.matched.pairs(tmp_path, at, graded, found)
    two, one = shadow["fixtures"]
    assert compare([one, two]) == {"matched": 1, "V65_hits": 1, "V67_hits": 1, "same_cutoff": 1}
    assert compare([one, two], "pending") == {"no_verified_lock": 1}
    assert compare([one, {**two, "fixture_id": "1"}]) == {"different_pair": 1}


def test_match_register_excludes_conflicting_duplicates_and_unlinked_games(tmp_path):
    import json
    import numpy as np
    f = {"provider": "API-Football", "fixture_id": "12", "home_team_id": "41", "away_team_id": "5",
         "kickoff_utc": (MIDNIGHT + timedelta(hours=2)).isoformat()}
    at = MIDNIGHT + timedelta(hours=5)
    saved(tmp_path, f, at)
    game = sealed({"fixture": f, "status": "frozen", "prospective": True, "sydney_date": DAY,
                   "cutoff_utc": MIDNIGHT.isoformat(), "predicted_at_utc": MIDNIGHT.isoformat()}, "record_sha256")
    put(tmp_path / f"v47_pro_five/v52_game_sets/{DAY}/12.json", game)
    grid = np.ones((11,11))/121.
    row = {"day": DAY, "fixture": "12", "source_sha256": game["record_sha256"], "inputs": "accepted-prices-1",
           "kickoff": f["kickoff_utc"], "cutoff": game["cutoff_utc"], "made": game["predicted_at_utc"],
           "v65": grid.ravel().tolist(), "market": grid.ravel().tolist()}
    path = tmp_path / f"zz_agents/v65/register/{DAY}.jsonl"
    path.parent.mkdir(parents=True)
    def scored(*versions):
        path.write_text("".join(json.dumps(sealed(r)) + "\n" for r in versions))
        obs = {"fixture": f, "q": grid, "cutoff": MIDNIGHT, "day": DAY, "score": [2, 1], "expiry_recorded": True}
        return R.matched.matches(tmp_path, at, [obs, obs], R.Scores(tmp_path, at))
    data = scored(row, row)
    assert data["matches"] == data["counts"]["same_cutoff"] == data["counts"]["duplicate"] == 1
    assert scored(row, {**row, "made": (MIDNIGHT+timedelta(seconds=2)).isoformat()})["matches"] == 0
    assert scored({**row, "source_sha256": "other"})["matches"] == 0
    assert scored({**row, "made": f["kickoff_utc"]})["matches"] == 0
