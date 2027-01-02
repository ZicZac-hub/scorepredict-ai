"""From the provider's answer to V70's evidence: suspensions, withdrawals and the identity of a match survive the storage, and nobody else sees a difference."""
from datetime import timedelta
import json

import pytest

import v47_pro_five as V47
import v70_config as C
import v70_validation as V
from v47_archive import market_status
from v66_data import digest
from v70_world import DAY

NIGHT = C.midnight(DAY)
MINUTE, HOUR = timedelta(minutes=1), timedelta(hours=1)
KICKOFF = NIGHT + 6*HOUR
FIXTURE = {"fixture_id": "100", "kickoff_utc": KICKOFF.isoformat(), "home_team_id": "1", "away_team_id": "2"}
ROW = {"id": 100, "ko": KICKOFF.timestamp(), "h": 1, "a": 2, "l": 1, "season": 2026}
SCORES = {"1:0": 6., "0:0": 7.5, "1:1": 6.5, "0:1": 8., "2:1": 9.}


def raw(at, *, scores=True, shut=(), league=1, date=KICKOFF, main=True):
    """One answer of the provider. ``shut``: the bets, or single values, that are suspended."""
    flag = lambda name: {"suspended": True} if name in shut else {}          # noqa: E731
    bets = [{"name": "Match Winner", **flag("Match Winner"), "values": [{"value": k, "odd": v, **flag(k)} for k, v in (("Home", "2.50"), ("Draw", "2.90"), ("Away", "3.00"))]},
            {"name": "Goals Over/Under", **flag("Goals Over/Under"), "values": [{"value": k, "odd": v, **flag(k)} for k, v in (("Over 2.5", "2.60"), ("Under 2.5", "1.50"), ("Over 4.5", "9.00"))]}] if main else []
    if scores:
        bets.append({"name": "Exact Score", **flag("Exact Score"), "values": [{"value": k, "odd": str(v), **flag(k)} for k, v in SCORES.items()]})
    return [{"fixture": {"id": 100, "date": date.isoformat()}, "league": {"id": league, "season": 2026}, "update": (at - 10*MINUTE).isoformat(), "bookmakers": [{"id": 8, "name": "Bet365", "bets": bets}]}]


def save(root, at, **kw):
    return V47._save_quotes(root/"v47_pro_five", FIXTURE, raw(at, **kw), at, at.isoformat(), "late", {"fixture": 100})


def seen(root, at=NIGHT):
    return V.evidence(root, ROW, at)


def stored(root, folder="odds"):
    return [json.loads(p.read_text()) for p in sorted((root/"v47_pro_five"/folder/"100").glob("*.json"))]


def test_an_open_market_is_usable_and_says_which_match_it_is(tmp_path):
    assert save(tmp_path, NIGHT - HOUR) == 1
    rec, got = stored(tmp_path)[0], seen(tmp_path)
    assert "market_status" not in rec and rec["record_sha256"] == digest({k: v for k, v in rec.items() if k != "record_sha256"})
    assert rec["match_identity"] == {"kickoff_utc": KICKOFF.isoformat(), "home_team_id": "1", "away_team_id": "2", "provider_kickoff_utc": KICKOFF.isoformat(), "provider_league_id": 1, "provider_season": 2026}
    assert got["state"] == "ok" and len(got["lists"]["Bet365"][1]) == 5


@pytest.mark.parametrize("shut, main, scores", [("Match Winner", "failed", 5), ("Goals Over/Under", "failed", 5), ("Draw", "failed", 5), ("Under 2.5", "failed", 5), ("Over 4.5", "ok", 5), ("Exact Score", "ok", 0), ("1:1", "ok", 4)])
def test_a_suspension_reaches_the_evidence(tmp_path, shut, main, scores):
    save(tmp_path, NIGHT - 2*HOUR)
    save(tmp_path, NIGHT - HOUR, shut=(shut,))
    got = seen(tmp_path)
    assert got["state"] == main and len(got["lists"].get("Bet365", (0, {}))[1]) == scores


def test_another_league_or_kickoff_at_the_provider_is_another_match(tmp_path):
    save(tmp_path, NIGHT - HOUR, league=9)
    assert seen(tmp_path)["state"] == "failed"
    save(tmp_path, NIGHT - MINUTE, date=KICKOFF + 4*MINUTE)                 # the collector allows five minutes, V70 none
    assert "another kickoff" in seen(tmp_path)["why"]


def test_withdrawn_exact_scores_are_noted_once_and_end_the_older_list(tmp_path):
    assert save(tmp_path, NIGHT - 4*HOUR, scores=False) == 0 and stored(tmp_path, "odds_gaps") == []       # never had any: nothing was withdrawn
    save(tmp_path, NIGHT - 3*HOUR)
    for n in (120, 105, 90):
        assert save(tmp_path, NIGHT - n*MINUTE, scores=False) == 0
    gaps = stored(tmp_path, "odds_gaps")
    assert len(gaps) == 1 and gaps[0]["observed_at_utc"] == (NIGHT - 2*HOUR).isoformat() and len(stored(tmp_path)) == 1
    assert seen(tmp_path)["lists"] == {} and seen(tmp_path)["state"] == "ok" and seen(tmp_path, NIGHT - 150*MINUTE)["lists"]
    save(tmp_path, NIGHT - HOUR)                                            # back again, and gone again
    assert len(seen(tmp_path)["lists"]["Bet365"][1]) == 5
    save(tmp_path, NIGHT - 30*MINUTE, scores=False, main=False)
    assert len(stored(tmp_path, "odds_gaps")) == 2 and seen(tmp_path)["lists"] == {} and seen(tmp_path)["state"] == "missing"


def test_the_other_readers_see_the_same_prices_as_before(tmp_path):
    """V65's gate, V67's and V69's readers work on an answer with the new fields exactly as on one without them."""
    import v63_inputs
    import v69_data
    save(tmp_path, NIGHT - HOUR, shut=("Over 4.5",))
    save(tmp_path, NIGHT - 30*MINUTE, scores=False)
    path = next((tmp_path/"v47_pro_five/odds/100").glob("*.json"))
    new = json.loads(path.read_text())
    old = {k: v for k, v in new.items() if k not in ("match_identity", "market_status", "record_sha256")}
    old["record_sha256"] = digest(old)

    def read():
        got = v63_inputs._capture(json.loads(path.read_text()), "100", NIGHT, KICKOFF)
        return got[0], got[2], V47.load_quotes(tmp_path, "100"), V47.load_other_markets(tmp_path, "100"), v69_data.quotes(tmp_path, 100)
    with_fields = read()
    path.write_text(json.dumps(old))
    assert read() == with_fields and "market_status" in new


def test_the_status_of_strange_answers():
    assert market_status(None) == {} == market_status({"bookmakers": [None, {"name": ""}, {"name": "A", "bets": [None, {"name": "Corners", "suspended": True}]}]})
    assert market_status({"bookmakers": [{"name": "A", "suspended": True, "bets": [{"name": "Match Winner"}]}]}) == {"A": {"1x2": {"suspended": True, "values": []}}}
