"""V64's worker on real files in an empty data folder: only the owner's unofficial pair, written once, never official."""
from datetime import timedelta
import json

import pytest

import v47_pro_five as V
import v59_owner_pair as O
import v64_config as C
import v64_model as M
import v64_site as site
import v64_worker as W

DAY = "2027-01-03"
KO = V.utc("2027-01-03T04:00:00+00:00")                      # 15:00 in Sydney
MIN = timedelta(minutes=1)
GAMES = ({"home_team_id": "10", "away_team_id": "11", "home_team": "Team 10", "away_team": "Team 11"},
         {"home_team_id": "12", "away_team_id": "13", "home_team": "Team 12", "away_team": "Team 13"})
PAIR = {"asked": "2027-01-02T01:00:00+00:00", "games": GAMES}
RATES = {"5": (1.5, 1.), "6": (1.1, 1.8)}
SETTINGS = {"version": C.VERSION, "strength": {"team_var": .05, "league_var": .1, "fade": 8e-5, "link": .85, "xg_share": .85, "shot_share": .7, "goals_per_shot": .31},
            "shape": {"size": 43.7, "rho": -.035}, "strength_line": [.09, .91, .05, .945], "margin_method": "shin",
            "mixture": {"scores": .4, "market": .55, "strength": .1}}


def put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def fixture(fid, minutes=0, status="NS"):
    g = GAMES[int(fid) - 5]
    return {**g, "fixture_id": fid, "kickoff_utc": (KO + minutes*MIN).isoformat(), "status": status, "provider": "API-Football", "league_id": 41}


def listing(root, *rows, at=KO - timedelta(hours=20)):
    put(root / "v47_pro_five/fixtures/2027-01-03.json", {"fetched_at_utc": at.isoformat(), "fixtures": list(rows)})


def capture(root, fid, at, *, updated=None, rates=None, books=4, broken="no"):
    """One stored provider answer: exact scores, win/draw/win, goal lines and both teams to score."""
    q, f = M.goal_grid(*(rates or RATES[fid]), SETTINGS["shape"]), fixture(fid)
    updated, p = (updated or at - 20*MIN).isoformat(), M._marginals(q)
    odds = lambda x: round(1/(1.06*x), 4)                                                               # noqa: E731
    quotes, other = [], {}
    for n in range(books):
        name = f"Book {n}"
        quotes += [{"fixture_id": fid, "provider": "API-Football", "market": "correct_score_90min", "bookmaker": name, "score": [h, a], "decimal_odds": round(1/(1.2*q[h, a]), 4),
                    "kickoff_utc": f["kickoff_utc"], "observed_at_utc": at.isoformat(), "updated_at_utc": updated} for h in range(5) for a in range(5)]
        lines = {f"{word} {n}.5": odds(x) for n in range(1, 5) for word, x in (("Over", p[f"over_{n}.5"]), ("Under", 1 - p[f"over_{n}.5"]))}
        other[name] = {"1x2": {"update_utc": updated, "prices": {k.title(): odds(p[k]) for k in ("home", "draw", "away")}},
                       "over_under": {"update_utc": updated, "prices": lines}, "btts": {"update_utc": updated, "prices": {"Yes": odds(p["btts"]), "No": odds(1 - p["btts"])}}}
    if broken != "no":
        for row in quotes:
            row["decimal_odds"] = broken
    body = {"fixture_id": fid, "observed_at_utc": at.isoformat(), "correct_score_market_quotes": quotes, "other_markets": other}
    put(root / f"v47_pro_five/odds/{fid}/{at:%Y%m%dT%H%M%SZ}.json", {**body, "record_sha256": V.digest(body)})


def result(root, fid, home, away):
    f = fixture(fid)
    put(root / f"v47_pro_five/results/{fid}.json", {**{k: f[k] for k in ("home_team_id", "away_team_id", "home_team", "away_team", "kickoff_utc")}, "fixture_id": fid,
        "provider": "API-Football", "home_goals": home, "away_goals": away, "score_basis": "regulation", "status": "FT", "source": "test",
        "verified_at_utc": (KO + timedelta(hours=2)).isoformat()})


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(O, "PAIRS", {})
    monkeypatch.setattr(O, "EXTRAS", {DAY: PAIR})
    monkeypatch.delenv("V64_WORKER", raising=False)
    put(tmp_path / "v64/switch.json", {"mode": "shadow"})
    put(tmp_path / "v64/weights.json", W.seal(SETTINGS))
    listing(tmp_path, fixture("5"), fixture("6"))
    for team, other, goals in (("10", "11", (2, 1)), ("12", "13", (0, 2))):
        rows = [[f"{team}{n}", (KO - timedelta(days=7*n + 3)).isoformat(), team, other, *goals, 41] for n in range(12)]
        put(tmp_path / f"v47_pro_five/v51/cache_live/team_{team}_2026.json", {"fetched_at_utc": (KO - timedelta(days=1)).isoformat(), "games": rows})
    for fid in RATES:
        for minutes in (130, 70, 40):
            capture(tmp_path, fid, KO - minutes*MIN)
    return tmp_path


def at(root, minutes):
    return W.run(root, (KO - minutes*MIN).isoformat())


def saved(root):
    return W.read(W.lock_path(root, DAY))


def everything(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_three_forecasts_and_one_lock(root):
    assert at(root, 200)["pairs"][0]["windows"] == {"120": "due", "60": "due", "30": "due"} and saved(root) is None
    assert at(root, 115)["pairs"][0]["windows"]["120"] == "ready" and saved(root) is None
    assert at(root, 55)["pairs"][0]["state"] == "locked"
    rec = saved(root)
    assert rec["official"] is False and rec["window"] == "60" and W.valid_lock(root, DAY)
    assert len({tuple(x) for x in rec["lines"]}) == 5 and rec["any_line"] + rec["no_line"] == pytest.approx(1)
    assert [x["evidence"]["have"][:3] for x in rec["legs"]] == [["exact-score prices", "goal prices", "team strengths"]]*2
    assert at(root, 25)["pairs"][0]["windows"]["30"] == "ready" and saved(root) == rec


def test_no_pair_named_by_the_owner_means_no_pick(root, monkeypatch):
    monkeypatch.setattr(O, "EXTRAS", {})
    monkeypatch.setattr("v65_early.nomination", lambda day, root=None: PAIR if day == DAY else None)      # the official pair is not V64's business
    assert at(root, 55)["pairs"] == [] and not (root / "v64/forecasts").exists() and saved(root) is None


def test_it_picks_exactly_the_two_named_matches(root):
    listing(root, fixture("5"), fixture("6"), {**fixture("5"), "fixture_id": "99", "home_team_id": "50", "away_team_id": "51", "home_team": "X", "away_team": "Y"})
    capture(root, "5", KO - 65*MIN)
    at(root, 55)
    assert [x["fixture"]["fixture_id"] for x in saved(root)["legs"]] == ["5", "6"]


def test_nothing_received_after_the_cutoff_is_used(root):
    at(root, 55)
    rec = saved(root)
    capture(root, "5", KO - 59*MIN, rates=(.3, 4.))                                # one minute too late for the 60-minute forecast
    W.lock_path(root, DAY).unlink()
    for p in (root / "v64/forecasts").rglob("60.json"):
        p.unlink()
    at(root, 54)
    assert saved(root)["lines"] == rec["lines"] and [x["grid"] for x in saved(root)["legs"]] == [x["grid"] for x in rec["legs"]]


def test_a_result_received_after_the_cutoff_is_not_known(root):
    import v64_data as D
    late = (KO - 30*MIN).isoformat()
    put(root / "v47_pro_five/v51/cache_live/team_11_2026.json", {"fetched_at_utc": late, "games": [["777", (KO - timedelta(days=2)).isoformat(), "11", "12", 9, 0, 41]]})
    assert "777" not in {m[0] for m in D.history(root, KO - 60*MIN)} and "777" in {m[0] for m in D.history(root, KO - 20*MIN)}


def test_old_or_missing_prices_give_no_pick_and_no_invented_one(root):
    for p in (root / "v47_pro_five/odds").rglob("*.json"):
        p.unlink()
    at(root, 55)
    row = at(root, 25)["pairs"][0]
    assert row["state"] == "no_pick" and "fewer than three bookmakers" in row["windows"]["60"] and saved(root) is None
    assert at(root, 10)["pairs"][0]["state"] == "closed"


@pytest.mark.parametrize("broken", [-3, 0, 1, "x", None])
def test_impossible_prices_are_refused(root, broken):
    for p in (root / "v47_pro_five/odds/5").glob("*.json"):
        p.unlink()
    capture(root, "5", KO - 70*MIN, broken=broken)
    for p in (root / "v47_pro_five/odds/5").glob("*.json"):                        # the goal prices of that answer too
        rec = json.loads(p.read_text())
        for kinds in rec["other_markets"].values():
            for entry in kinds.values():
                entry["prices"] = dict.fromkeys(entry["prices"], broken)
        body = {k: v for k, v in rec.items() if k != "record_sha256"}
        put(p, {**body, "record_sha256": V.digest(body)})
    assert "fewer than three bookmakers" in at(root, 55)["pairs"][0]["windows"]["60"]


def test_the_latest_good_forecast_is_locked_when_the_main_one_lacks_evidence(root):
    for p in (root / "v47_pro_five/odds").rglob("*.json"):
        p.unlink()
    for fid in RATES:
        capture(root, fid, KO - 130*MIN, updated=KO - timedelta(hours=7, minutes=10))      # good at 120 minutes, too old at 60
    assert at(root, 115)["pairs"][0]["windows"]["120"] == "ready"
    assert at(root, 55)["pairs"][0]["state"] == "waiting" and saved(root) is None
    assert at(root, 25)["pairs"][0]["state"] == "locked" and saved(root)["window"] == "120"


def test_a_worker_that_wakes_up_late_still_uses_only_the_old_information(root):
    at(root, 55)
    want = saved(root)["lines"]
    for p in (root / "v64").rglob("*.json"):
        if p.name not in ("switch.json", "weights.json"):
            p.unlink()
    assert at(root, 21)["pairs"][0]["state"] == "locked" and saved(root)["lines"] == want
    W.lock_path(root, DAY).unlink()
    assert at(root, 19)["pairs"][0]["state"] == "closed" and saved(root) is None


def test_nothing_is_forecast_after_kickoff(root):
    assert set(at(root, -5)["pairs"][0]["windows"].values()) == {"missed"} and not (root / "v64/forecasts").exists()


def test_a_crash_between_two_files_is_repaired_by_the_next_pass(root, monkeypatch):
    real = W.once
    monkeypatch.setattr(W, "once", lambda path, rec: (_ for _ in ()).throw(OSError("disk full")) if "locks" in str(path) else real(path, rec))
    status = at(root, 55)
    assert "disk full" in status["problem"] and saved(root) is None
    monkeypatch.setattr(W, "once", real)
    assert at(root, 50)["pairs"][0]["state"] == "locked" and not list((root / "v64").rglob("*.tmp"))


def test_two_workers_cannot_make_two_locks(root):
    at(root, 55)
    rec = saved(root)
    assert W.once(W.lock_path(root, DAY), {"another": "lock"}) is False and saved(root) == rec


@pytest.mark.parametrize("change", [{"official": True}, {"lines": [["0-0", "0-0"]]*5}, {"any_line": .9}, {"locked": KO.isoformat()}, {"day": "2027-01-04"}])
def test_a_changed_lock_is_refused(root, change):
    at(root, 55)
    rec = {k: v for k, v in saved(root).items() if k != "record_sha256"}
    put(W.lock_path(root, DAY), W.seal({**rec, **change}))
    assert not W.valid_lock(root, DAY) and at(root, 50)["pairs"][0]["state"] == "invalid"


def test_another_pair_named_before_the_lock_starts_again(root, monkeypatch):
    at(root, 115)
    monkeypatch.setattr(O, "EXTRAS", {DAY: {"asked": (KO - 100*MIN).isoformat(), "games": GAMES[::-1]}})
    assert "120" not in at(root, 90)["pairs"][0]["windows"]                        # asked after that cutoff
    assert at(root, 55)["pairs"][0]["state"] == "locked" and saved(root)["pair"]["games"][0]["home_team"] == "Team 12"


def test_a_moved_or_cancelled_match_gives_no_pick(root):
    listing(root, fixture("5"), fixture("6", status="PST"), at=KO - 90*MIN)
    assert "postponed" in at(root, 55)["pairs"][0]["windows"]["60"] and saved(root) is None


@pytest.mark.parametrize("hit", [True, False])
def test_the_result_is_graded_by_itself(root, hit):
    at(root, 55)
    a, b = saved(root)["lines"][3] if hit else ("0-2", "0-4")
    assert W.results(root, KO + timedelta(hours=3))[0]["lock"]["state"] == "pending"
    for fid, score in (("5", a), ("6", b)):
        result(root, fid, *map(int, score.split("-")))
    before = saved(root)
    W.run(root, (KO + timedelta(hours=3)).isoformat())
    got = W.results(root, KO + timedelta(hours=3))[0]["lock"]
    assert (got["state"], got["hit"], got["scores"]) == ("verified", hit, [a, b]) and (got["rank"] <= 5) is hit
    assert (",HIT," if hit else ",MISS,") in (root / "v64/record.csv").read_text() and saved(root) == before


def test_a_disputed_or_unfinished_result_is_not_counted(root):
    at(root, 55)
    result(root, "5", 1, 0)
    assert W.results(root, KO + timedelta(hours=3))[0]["lock"]["state"] == "pending"
    result(root, "6", 1, 1)
    path = root / "v47_pro_five/results/6.json"
    put(path, {**json.loads(path.read_text()), "score_basis": "after extra time"})
    assert W.results(root, KO + timedelta(hours=3))[0]["lock"]["state"] == "pending"


# ------------------------------------------------------------------ switch, rollback, website

@pytest.mark.parametrize("content,mode", [({"mode": "shadow"}, "shadow"), ({"mode": "off"}, "off"), ({"mode": "live"}, "shadow"), ({"mode": "live", "approved_by_owner": "2027-02-01"}, "live"),
                                          ({"mode": "live", "approved_by_owner": "yes"}, "off"), ({"mode": "official"}, "off"), ([], "off"), ({}, "off")])
def test_the_switch(root, content, mode):
    put(root / "v64/switch.json", content)
    assert C.switch(root)[0] == mode and C.worker_mode(root, {"V64_WORKER": "off"}) == "off"


def test_switched_off_it_does_nothing_and_back_on_it_goes_on(root):
    at(root, 115)
    kept = everything(root)
    put(root / "v64/switch.json", {"mode": "off"})
    assert at(root, 55) is None and site.view(root, KO, {}, {"V64_PRIVATE_PREVIEW": "true"}) is None
    put(root / "v64/switch.json", {"mode": "shadow"})
    assert everything(root) == {**kept, "v64/switch.json": (root / "v64/switch.json").read_bytes()}
    assert at(root, 50)["pairs"][0]["state"] == "locked"


@pytest.mark.parametrize("damage", [None, {}, {**SETTINGS, "mixture": {"scores": -1, "market": 1, "strength": 0}}, {**SETTINGS, "version": "other"}])
def test_damaged_weights_stop_the_forecast_not_the_worker(root, damage):
    path = root / "v64/weights.json"
    path.unlink() if damage is None else put(path, W.seal(damage) if damage else {"x": 1})
    status = at(root, 55)
    assert status["problem"] and saved(root) is None


def test_the_website_shows_nothing_in_shadow_mode(root):
    at(root, 55)
    assert site.view(root, KO - 50*MIN, {}, {}) is None
    seen = site.view(root, KO - 50*MIN, {}, {"V64_PRIVATE_PREVIEW": "true"})
    day, = seen["days"]
    assert seen["mode"] == "private" and day["state"] == "locked" and len(day["lines"]) == 5 and day["any_line"] + day["no_line"] == pytest.approx(100, abs=.11)
    assert seen["record"]["settled"] == 0 and day["legs"][0]["lineups"] is False and day["warnings"]


def test_the_website_shows_a_forecast_before_the_lock_and_the_result_after(root):
    put(root / "v64/switch.json", {"mode": "live", "approved_by_owner": "2027-01-01"})
    assert site.view(root, KO - 200*MIN, {}, {})["days"][0]["state"] == "waiting"
    at(root, 115)
    assert site.view(root, KO - 110*MIN, {}, {})["days"][0]["state"] == "preview"
    at(root, 55)
    for fid, score in zip(("5", "6"), saved(root)["lines"][0]):
        result(root, fid, *map(int, score.split("-")))
    seen = site.view(root, KO + timedelta(hours=3), V._results(root), {})
    assert seen["days"][0]["won"] is True and seen["record"]["hits"] == 1 and seen["record"]["rate"] == 100


def test_open_pairs_end_with_the_result(root):
    assert W.open_pairs(root, KO - 55*MIN)
    at(root, 55)
    assert W.open_pairs(root, KO + timedelta(hours=1))
    result(root, "5", 1, 0)
    result(root, "6", 1, 1)
    assert not W.open_pairs(root, KO + timedelta(hours=3))
