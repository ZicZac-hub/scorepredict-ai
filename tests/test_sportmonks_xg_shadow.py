from datetime import datetime, timedelta, timezone
import copy
import numpy as np
from sportmonks_xg_shadow import candidate

NOW = datetime(2026,11,29,10,tzinfo=timezone.utc)

def evidence():
    original={"provider":"API-Football","fixture_id":"10","model_key":"v8",
              "forecast_id":"frozen","input_digest":"digest","home_team":"A","away_team":"B",
              "captured_at_utc":(NOW-timedelta(days=1)).isoformat(),
              "kickoff_utc":(NOW+timedelta(hours=3)).isoformat(),
              "score_matrix":[[.2,.15],[.35,.3]]}
    packet={"provider":"Sportmonks","forecast_provider":"API-Football",
            "research_only":True,"not_automatically_promoted":True,"xg_type_id":5304,
            "api_football_fixture_id":"10","sportmonks_fixture_id":"90",
            "sportmonks_home_team_id":"31","sportmonks_away_team_id":"32",
            "source_forecast_id":"frozen","source_input_digest":"digest",
            "home_team":"A","away_team":"B","kickoff_utc":original["kickoff_utc"],
            "captured_at_utc":NOW.isoformat(),"historical_xg_home_count":6,
            "historical_xg_away_count":6,"historical_xg":[]}
    for side,team in enumerate(("31","32")):
        for i in range(6):
            h,a=(team,"80") if i<3 else ("80",team)
            packet["historical_xg"].append({
                "sportmonks_fixture_id":str(100+side*6+i),
                "home_team_id":h,"away_team_id":a,"home_xg":1.8,"away_xg":.7,
                "source":"Sportmonks","type_id":5304,
                "kickoff_utc":(NOW-timedelta(days=i+1)).isoformat(),
                "available_before_target_kickoff":True})
    return packet,original

def test_valid_xg_changes_only_separate_normalized_research_grid():
    packet,original=evidence()
    before=copy.deepcopy(original)
    result=candidate(packet,original,now=NOW)
    assert result["ready"]
    assert result["profile"]["counts"]=={"home":{"overall":6,"venue":3},"away":{"overall":6,"venue":3}}
    assert np.isclose(np.sum(result["with_xg"]),1)
    assert not np.allclose(result["with_xg"],result["baseline"])
    assert original==before

def test_xg_refuses_wrong_source_and_after_kickoff():
    packet,original=evidence()
    assert not candidate(packet,original,now=NOW+timedelta(hours=3))["ready"]
    packet["source_input_digest"]="wrong"
    assert not candidate(packet,original,now=NOW)["ready"]

def test_xg_refuses_undersampled_venue_even_with_six_matches():
    packet,original=evidence()
    row=packet["historical_xg"][0]
    row["home_team_id"],row["away_team_id"]=row["away_team_id"],row["home_team_id"]
    assert candidate(packet,original,now=NOW)["reason"]=="insufficient_six_overall_three_venue"
