"""V58's own daily pick uses the same checks as a named pair, on the match forecasts frozen before it."""
from datetime import timedelta

import pytest

import v57_big_five as D
import v62_official as X
import website_routing as routing
from test_zz_agent_v57 import DAY, GRID, KO, NOW, PATH, PROBS, base, context, decision, game, lineups
from zz_agent_tools import read, write

MIN = D.MINUTE
AT = KO - 24*MIN
CUT = KO - 60*MIN


def quotes(names=("a", "b", "c"), *, updated=100, stale=None):
    """Lists before the match forecast and before the decision, minutes before kickoff."""
    out = []
    for name in names:
        for seen, upd in ((62, updated), (26, updated - 40)):
            if name == stale and seen == 62:
                upd = 60 + 400
            elif name == stale:
                continue
            out += [{"market": "correct_score_90min", "kickoff_utc": KO.isoformat(), "bookmaker": name, "score": s, "decimal_odds": .9/p,
                     "observed_at_utc": (KO - seen*MIN).isoformat(), "updated_at_utc": (KO - max(upd, seen)*MIN).isoformat()} for s, p in PROBS.items()]
    return out


@pytest.fixture
def pool(tmp_path, monkeypatch):
    monkeypatch.setattr(routing, "V58_FROM_DAY", DAY)
    monkeypatch.setattr(routing, "V58_START_UTC", (NOW - timedelta(days=1)).isoformat())
    monkeypatch.setitem(D.PRIMARY, "from_day", DAY)
    for i in (1, 2):
        write(tmp_path / PATH / f"{i}.json", base.seal({
            "fixture": game(i), "sydney_date": DAY, "status": "frozen", "prospective": True, "cutoff_utc": CUT.isoformat(),
            "v52_grid": GRID, "predicted_at_utc": (CUT + MIN).isoformat(), "market_grid": GRID, "evidence": {"core_evidence": True},
            "prediction_engine": "V58", "v58": {"engine": "V58", "cutoff_utc": CUT.isoformat(), "adjusted": False}}))
    monkeypatch.setattr(base.V, "load_quotes", lambda *_: quotes())
    lineups(monkeypatch, confirmed=())
    return tmp_path


def run(root, at=AT):
    ctx = context(root, at)
    return next(s for s in D.select(ctx)["metrics"]["slates"] if s["day"] == DAY), ctx


def valid(root, rec, **kw):
    return D.validate(root, rec, DAY, read(D.folder(root) / "registration.json"), KO, **kw)


def resealed(rec, **change):
    return base.seal({k: v for k, v in {**rec, **change}.items() if k != "record_sha256"})


def test_the_daily_pick_locks_with_its_proof(pool):
    before = {p: p.read_bytes() for p in (pool / PATH).glob("*.json")}
    assert run(pool)[0]["status"] == "saved"
    rec = decision(pool)
    assert rec["input_rules"] == X.VERSION and valid(pool, rec) and valid(pool, rec, archive=True)
    assert before == {p: p.read_bytes() for p in (pool / PATH).glob("*.json")}       # the forecasts stay as frozen
    legs = [dict(x) for x in rec["legs"]]
    for change in ({"gap": .98}, {"player_adjustment": True}, {"reliability": 1.}, {"market_grid": None},
                   {"books": [*legs[0]["books"][:2], {**legs[0]["books"][2], "bookmaker": ""}]}):
        assert not valid(pool, resealed(rec, legs=[{**legs[0], **change}, legs[1]])), change
    assert not valid(pool, resealed({k: v for k, v in rec.items() if k != "input_rules"}))


def test_a_forecast_made_with_an_expired_book_is_not_used_for_a_new_pick(pool, monkeypatch):
    for bad, words in ((quotes(("a", "b", "c", "old"), stale="old"), "outside the limits"), (quotes(("a", "b", "c"), stale="c"), "without three")):
        monkeypatch.setattr(base.V, "load_quotes", lambda *_: bad)
        out, _ = run(pool)
        assert out["status"] == "waiting" and not decision(pool) and any(words in k for k in out["excluded"]), out


def test_a_called_off_or_moved_match_is_not_paired(pool):
    row = {**{k: game(2)[k] for k in ("fixture_id", "home_team_id", "away_team_id", "home_team", "away_team")}}
    for status, ko, words in (("PST", KO, "called off"), ("NS", KO + 60*MIN, "kick-off has changed")):
        write(pool / "v47_pro_five/fixtures/2026-12-20.json", {"date": "2026-12-20", "fetched_at_utc": AT.isoformat(),
              "fixtures": [{**row, "status": status, "kickoff_utc": ko.isoformat()}]})
        out, _ = run(pool)
        assert not decision(pool) and any(words in k for k in out["excluded"])
    write(pool / "v47_pro_five/fixtures/2026-12-20.json", {"date": "2026-12-20", "fetched_at_utc": AT.isoformat(),
          "fixtures": [{**row, "status": "NS", "kickoff_utc": KO.isoformat()}]})
    assert run(pool)[0]["status"] == "saved"


def test_a_record_from_before_the_rules_keeps_its_own(pool):
    run(pool)
    rec = decision(pool)
    plain = [{k: v for k, v in leg.items() if k not in ("market_grid", "prices_sha256", "prices_expire")} for leg in rec["legs"]]
    old = resealed({k: v for k, v in rec.items() if k != "input_rules"}, legs=plain)
    assert not valid(pool, old)
    (D.folder(pool) / X.INPUTS_FILE).unlink()
    assert valid(pool, old)
