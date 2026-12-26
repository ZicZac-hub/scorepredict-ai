"""One time and identity rule for every price behind an official five (26 Dec 2026)."""
from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import shutil

import numpy as np
import pytest

import v47_pro_five as V
import v52_live as live
import v52_xg_totals as XT
import v54_goals
import v56_double as base
import v57_big_five as five
import v59_owner_pair as owner
import v61_owner_lock as L
import v62_official as official
import v62_prices as P
import v63_double as h
import v63_inputs as I
import website_routing as routing
from test_zz_agent_v57 import context
from zz_agent_tools import read, write

DATA = Path(__file__).resolve().parent.parent / "data"
MIN, SEC = timedelta(minutes=1), timedelta(seconds=1)
CUT = V.utc("2026-12-29T13:00:00Z")
KO = CUT + timedelta(hours=5)
F = {"provider": "API-Football", "fixture_id": "5", "home_team_id": "1", "away_team_id": "2", "home_team": "A", "away_team": "B",
     "kickoff_utc": KO.isoformat()}
MARKETS = {"1x2": {"Home": 2.0, "Draw": 3.4, "Away": 3.9},
           "over_under": {"Over 1.5": 1.3, "Under 1.5": 3.5, "Over 2.5": 1.95, "Under 2.5": 1.87, "Over 3.5": 3.4, "Under 3.5": 1.32,
                          "Over 4.5": 6.5, "Under 4.5": 1.11},
           "btts": {"Yes": 1.85, "No": 1.95}}
BOOKS = ("alpha", "beta", "gamma", "delta")


def prices(step=0.):
    return {kind: {k: round(x*(1 + step), 4) for k, x in book.items()} for kind, book in MARKETS.items()}


def capture(root, *, received=5*MIN, updated=60*MIN, books=BOOKS, kickoff=KO, fid="5", cutoff=CUT, change=None, at=None, name=None):
    """One stored answer. Ages count back from ``cutoff``."""
    seen, stamp = at or cutoff - received, (cutoff - updated).isoformat()
    markets = {b: {kind: {"update_utc": stamp, "prices": p} for kind, p in prices(i*.01).items()} for i, b in enumerate(books)}
    if change:
        change(markets)
    rec = {"fixture_id": fid, "observed_at_utc": seen.isoformat(), "other_markets": markets, "correct_score_market_quotes": [
        {"provider": "API-Football", "fixture_id": fid, "kickoff_utc": kickoff.isoformat(), "observed_at_utc": seen.isoformat()}]}
    rec["record_sha256"] = V.digest(rec)
    write(root / V.OUT_NAME / "odds" / "5" / (name or f"{seen:%Y%m%dT%H%M%S}.json"), rec)
    return rec


def books(found, kind="over_under"):
    return {a["book"] for a in found["accepted"] if a["market"] == kind}


# ------------------------------------------------------------------ the gap, and the old rule that stays for old records

@pytest.mark.parametrize("received, updated", [(10*MIN, 420*MIN), (91*MIN, 120*MIN)])
def test_the_earlier_readers_took_prices_the_lock_refuses(tmp_path, received, updated):
    capture(tmp_path, received=received, updated=updated)
    old = V.other_market_consensus(V.load_other_markets(tmp_path, "5"), cutoff=CUT, kickoff=KO)
    assert old and v54_goals.at_lock(tmp_path, "5", cutoff=CUT, kickoff=KO) and XT.totals(tmp_path, F, CUT)
    found = I.gather(tmp_path, F, CUT)
    assert not found["accepted"] and sum(found["rejected"].values()) == 12
    assert V.other_market_consensus(I.quotes(found), cutoff=CUT, kickoff=KO) is None
    assert v54_goals.at_lock(tmp_path, "5", cutoff=CUT, kickoff=KO, support=found) is None
    assert XT.totals(tmp_path, F, CUT, support=found) is None


# ------------------------------------------------------------------ the limits, to the second

@pytest.mark.parametrize("received, updated, ok, why", [
    (0*MIN, 0*MIN, True, None), (90*MIN, 120*MIN, True, None), (5*MIN, 360*MIN, True, None), (90*MIN, 360*MIN, True, None),
    (90*MIN + SEC, 120*MIN, False, "receipt_too_old"), (5*MIN, 360*MIN + SEC, False, "provider_update_too_old"),
    (10*MIN, 10*MIN - SEC, False, "updated_after_receipt"), (5*MIN, -SEC, False, "updated_after_receipt")])
def test_limits(tmp_path, received, updated, ok, why):
    capture(tmp_path, received=received, updated=updated)
    found = I.gather(tmp_path, F, CUT)
    assert (len(found["accepted"]) == 12) is ok and found["rejected"] == ({} if ok else {why: 12})
    if ok:
        assert min(a["expires"] for a in found["accepted"]) == min(CUT - updated + P.PROVIDER_LIMIT, CUT - received + P.RECEIPT_LIMIT)


def test_an_answer_received_after_the_cutoff_is_invisible(tmp_path):
    capture(tmp_path)
    before = I.gather(tmp_path, F, CUT)
    capture(tmp_path, at=CUT + SEC, updated=0*MIN, books=("alpha",))
    assert I.gather(tmp_path, F, CUT) == before


def test_a_later_download_does_not_make_the_bookmakers_price_newer(tmp_path):
    capture(tmp_path, received=80*MIN, updated=355*MIN)
    late = CUT + 10*MIN
    capture(tmp_path, at=late - MIN, updated=355*MIN)                          # the same prices, downloaded again
    assert I.gather(tmp_path, F, late)["rejected"] == {"provider_update_too_old": 12}


@pytest.mark.parametrize("change, why", [
    (dict(kickoff=KO + 6*MIN), "capture_other_kickoff"), (dict(fid="6"), "capture_other_fixture")])
def test_identity(tmp_path, change, why):
    capture(tmp_path, **change)
    found = I.gather(tmp_path, F, CUT)
    assert not found["accepted"] and found["rejected"] == {why: 1}


def test_an_answer_without_exact_scores_has_no_identity(tmp_path):
    rec = capture(tmp_path)
    rec["correct_score_market_quotes"] = []
    rec["record_sha256"] = V.digest({k: v for k, v in rec.items() if k != "record_sha256"})
    write(next((tmp_path / V.OUT_NAME / "odds" / "5").glob("*.json")), rec)
    assert I.gather(tmp_path, F, CUT)["rejected"] == {"capture_no_exact_scores": 1}


def test_a_capture_changed_after_saving_is_refused(tmp_path):
    rec = capture(tmp_path)
    rec["other_markets"]["alpha"]["1x2"]["prices"]["Home"] = 1.2
    write(next((tmp_path / V.OUT_NAME / "odds" / "5").glob("*.json")), rec)
    assert I.gather(tmp_path, F, CUT)["rejected"] == {"capture_changed_after_saving": 1}


def test_other_providers_and_past_kickoffs_have_no_prices(tmp_path):
    capture(tmp_path)
    assert not I.gather(tmp_path, {**F, "provider": "GOAL API"}, CUT)["accepted"]
    assert not I.gather(tmp_path, {**F, "kickoff_utc": CUT.isoformat()}, CUT)["accepted"]


def test_two_spellings_are_one_bookmaker_and_two_different_lists_are_none(tmp_path):
    def twice(markets):
        markets["ALPHA "] = deepcopy(markets["alpha"])
        markets["Beta"] = deepcopy(markets["beta"])
        markets["Beta"]["btts"]["prices"]["Yes"] = 1.5
    capture(tmp_path, change=twice)
    found = I.gather(tmp_path, F, CUT)
    keys = [b.casefold() for b in books(found)]
    assert sorted(keys) == ["alpha", "beta", "delta", "gamma"] and {b.casefold() for b in books(found, "btts")} == {"alpha", "delta", "gamma"}
    assert found["rejected"] == {"contradictory": 1, "duplicate_name_or_answer": 5}


def test_the_same_answer_saved_twice_counts_once(tmp_path):
    capture(tmp_path, name="a.json")
    capture(tmp_path, name="b.json")
    assert len(I.gather(tmp_path, F, CUT)["accepted"]) == 12


@pytest.mark.parametrize("change, kind, why", [
    (lambda m: m["alpha"]["btts"].update(suspended=True), "btts", "suspended"),
    (lambda m: m["alpha"].pop("btts"), "btts", "withdrawn"),
    (lambda m: m["alpha"]["btts"]["prices"].update(Yes=1.0), "btts", "invalid_price"),
    (lambda m: m["alpha"]["btts"].update(update_utc=None), "btts", "no_provider_time")])
def test_a_newer_suspended_withdrawn_or_faulty_list_ends_the_older_one(tmp_path, change, kind, why):
    capture(tmp_path, received=30*MIN)
    capture(tmp_path, received=5*MIN, change=change)
    found = I.gather(tmp_path, F, CUT)
    assert "alpha" not in books(found, kind) and "alpha" in books(found, "1x2") and found["rejected"] == {why: 1}


@pytest.mark.parametrize("price", [float("nan"), float("inf"), True, "x", None, 0, -2])
def test_an_impossible_price_refuses_the_list(price):
    assert I._fault({"update_utc": CUT.isoformat(), "prices": {"Yes": price, "No": 2.}}, CUT, CUT)[0] == "invalid_price"


def test_the_archive_horizon_of_research_is_untouched(tmp_path):
    capture(tmp_path, received=47*60*MIN, updated=47*60*MIN)
    assert V.MAX_QUOTE_AGE == timedelta(hours=48) and v54_goals.at_lock(tmp_path, "5", cutoff=CUT, kickoff=KO)


# ------------------------------------------------------------------ the real call chain, on real captures

@pytest.fixture
def world(tmp_path):
    """The stored data with the price folder of Kawkab v FUS Rabat copied, so it can be changed."""
    root = tmp_path / "data"
    (root / V.OUT_NAME / "odds").mkdir(parents=True)
    for path in DATA.iterdir():
        if path.name not in (V.OUT_NAME, "zz_agents"):
            (root / path.name).symlink_to(path)
    for path in (DATA / V.OUT_NAME).iterdir():
        if path.name not in ("odds", "v52_game_sets"):
            (root / V.OUT_NAME / path.name).symlink_to(path)
    for fid in ("1657502", "1654618"):
        shutil.copytree(DATA / V.OUT_NAME / "odds" / fid, root / V.OUT_NAME / "odds" / fid)
    return root


REAL = json.loads((five.folder(DATA) / "decisions" / "2026-12-26.json").read_text(encoding="utf-8"))
AT = V.utc(REAL["cutoff"])


def real_row(i=1):
    f = REAL["games"][i]["fixture"]
    return {"provider": "API-Football", "model_key": "market_only", "forecast_id": None, "input_digest": None, "captured_at_utc": AT.isoformat(),
            **{k: f[k] for k in ("fixture_id", "kickoff_utc", "home_team", "away_team", "home_team_id", "away_team_id", "competition", "league_id")}}


def rebuilt(root, i=1, *, strict, now=AT):
    f = real_row(i)
    exact = P.for_fixture(root, f, now)
    support = {"support": I.gather(root, f, now)} if strict else {}
    row = V.candidate(root, f, now, market=P.consensus(exact), **support)
    row.update(support)
    return L.forecast(root, row, now)


def grid(game):
    return np.array(game["v52_grid"])


def edit(root, change, fid="1657502"):
    """Change every stored answer's side markets and seal it again, as if the provider had said so."""
    for path in (root / V.OUT_NAME / "odds" / fid).glob("*.json"):
        rec = read(path)
        seen = V.utc(rec["observed_at_utc"])
        if seen > AT:
            continue
        for kinds in (rec.get("other_markets") or {}).values():
            for kind, entry in kinds.items():
                change(kind, entry, seen)
        rec["record_sha256"] = V.digest({k: v for k, v in rec.items() if k != "record_sha256"})
        path.write_text(json.dumps(rec), encoding="utf-8")


def distort(kind, entry, seen):
    entry["prices"] = {k: 1.02 if k in ("Home", "Under 2.5", "Under 1.5", "Under 3.5", "Under 4.5", "No") else 21.0 if k in ("Draw",) else 30.0
                       for k in entry["prices"]}


def test_the_repaired_route_gives_the_same_grid_when_every_price_was_fresh():
    """No stale price took part in any of the six V63 matches settled by 26 December."""
    for i in (0, 1):
        clean = rebuilt(DATA, i, strict=True)
        assert np.array_equal(grid(clean), grid(rebuilt(DATA, i, strict=False))) and all(
            clean["support"]["rejected"].get(why, 0) == 0 for why in ("provider_update_too_old", "receipt_too_old"))
        # On 26 December this rebuilt the locked grid to the last digit. Stored team histories can grow later.
        assert np.abs(grid(clean) - grid(REAL["games"][i])).max() < .01


def test_refused_side_prices_cannot_reach_the_grid(world):
    """Valid exact scores, stale side markets: 361 minutes old at the lock."""
    exact = P.for_fixture(world, real_row(), AT)
    edit(world, lambda kind, entry, seen: entry.update(update_utc=(AT - 361*MIN).isoformat()))
    assert P.digest(P.for_fixture(world, real_row(), AT)) == P.digest(exact) and exact["ok"]
    stale, old = rebuilt(world, strict=True), rebuilt(world, strict=False)
    proof = stale["support"]
    assert proof["used"] == {"other_markets": False, "goal_lines": False, "totals": False} and set(proof["fallbacks"]) == set(proof["used"])
    assert proof["accepted"] == [] and proof["rejected"]["provider_update_too_old"] > 20
    assert proof["effective_weights"]["other_markets"] == 0 and "w_goals" not in proof["effective_weights"]["layer"]
    assert I.problem(stale, AT) is None and I.archive_problem(world, stale, AT) is None and official.engine_problem(stale) is None
    edit(world, distort)                                                             # wildly different refused values
    again = rebuilt(world, strict=True)
    assert np.array_equal(grid(again), grid(stale)) and again["v52_layer"] == stale["v52_layer"]
    assert np.abs(grid(rebuilt(world, strict=False)) - grid(old)).max() > .01        # the earlier rule did let them in


def test_only_the_market_that_failed_is_left_out(world):
    edit(world, lambda kind, entry, seen: entry.update(update_utc=(AT - 361*MIN).isoformat()) if kind == "btts" else None)
    got = rebuilt(world, strict=True)["support"]
    assert got["used"] == {"other_markets": True, "goal_lines": True, "totals": True} and "btts_yes" not in got["consensus"]


def test_a_changed_proof_is_refused(world):
    game = rebuilt(world, strict=True)
    assert I.problem(game, AT) is None and I.archive_problem(world, game, AT) is None
    def broken(change):
        copy = deepcopy(game)
        change(copy["support"])
        return I.problem(copy, AT)
    old = (AT - 361*MIN).isoformat()
    assert broken(lambda p: p["accepted"][0].update(provider_update=old)) and broken(lambda p: p["accepted"].append(p["accepted"][0]))
    assert broken(lambda p: p["used"].update(goal_lines=False)) and broken(lambda p: p.update(accepted=[]))
    assert broken(lambda p: p.pop("used")) and I.problem({k: v for k, v in game.items() if k != "support"}, AT)
    changed = deepcopy(game)
    changed["v52_layer"]["goal_lines"]["home_goals"] += .1
    assert I.archive_problem(world, changed, AT)
    edit(world, distort)
    assert I.archive_problem(world, game, AT) == "the other markets' prices differ from the price archive"


def test_a_price_file_published_later_does_not_undo_a_record(world):
    game = rebuilt(world, strict=True)
    folder = world / V.OUT_NAME / "odds" / "1657502"
    rec = read(sorted(folder.glob("*.json"))[-1])
    seen = AT - MIN
    rec["observed_at_utc"] = seen.isoformat()
    for q in rec["correct_score_market_quotes"]:
        q["observed_at_utc"] = seen.isoformat()
    rec["record_sha256"] = V.digest({k: v for k, v in rec.items() if k != "record_sha256"})
    write(folder / "late.json", rec)
    assert I.archive_problem(world, game, AT) is None


# ------------------------------------------------------------------ versions, the switch and the lock itself

def test_the_switch_and_the_first_day():
    assert not I.wanted("2026-12-27", {}) and I.wanted("2026-12-28", {}) and not I.wanted("2026-12-28", {I.SWITCH: "off"})
    assert I.FROM_DAY == "2026-12-28"                       # the pair approved for the 27th locks under the rule it was shown with


@pytest.fixture
def lockable(world, monkeypatch):
    """The real pair of 26 December, locked again in a copy at its own instant, with the rule in force that day."""
    day = "2026-12-26"
    monkeypatch.setattr(I, "FROM_DAY", day)
    monkeypatch.setitem(I.RULES, "from_day", day)
    monkeypatch.setattr(routing, "V58_FROM_DAY", "2026-12-22")
    folder = five.folder(world)
    for name in ("v63_registration.json", "owner_midnight_registration_2.json", "official_inputs_registration.json", "registration.json",
                 "v58_live_registration.json"):
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(five.folder(DATA) / name, folder / name)
    listed = {str(g["fixture"]["fixture_id"]): ({**real_row(i), "status": "NS"}, AT - MIN) for i, g in enumerate(REAL["games"])}
    monkeypatch.setattr(official, "newest_rows", lambda root: listed)
    monkeypatch.setattr(V, "latest_forecasts", lambda root, now, **kw: {str(real_row(i)["fixture_id"]): real_row(i) for i in (0, 1)})
    return world, folder, day


def test_the_lock_under_the_rule(lockable, monkeypatch):
    root, folder, day = lockable
    got = L.decide(context(root, AT), day, folder)
    assert got["status"] == "saved", got
    rec = read(folder / "decisions" / (day + ".json"))
    assert rec["input_policy"] == I.VERSION and len({tuple(x) for x in rec["lines"]}) == 5 and rec["coverage"] == pytest.approx(REAL["coverage"], abs=.01)
    assert all(g["support"]["version"] == I.VERSION for g in rec["games"])
    check = lambda r: L.validate(r, day, folder, AT + MIN, root=root)  # noqa: E731
    assert check(rec) and not L.validate(read(five.folder(DATA) / "decisions" / (day + ".json")), day, folder, AT + 60*MIN)   # made before: silent
    def changed(edit_it):
        copy = deepcopy(rec["v58_reference"])
        edit_it(copy)
        copy["games"] = [base.seal({k: v for k, v in g.items() if k != "record_sha256"}) for g in copy["games"]]
        for leg, g in zip(copy["legs"], copy["games"]):
            leg["source"] = g["record_sha256"]
        ref = base.seal({k: v for k, v in copy.items() if k != "record_sha256"})
        return h.promote(ref, h.active(folder, day, AT), named=True)
    assert check(changed(lambda r: None))
    assert not check(changed(lambda r: r.pop("input_policy"))) and not check(changed(lambda r: r.update(input_policy="other")))
    old = (AT - 361*MIN).isoformat()
    assert not check(changed(lambda r: r["games"][0]["support"]["accepted"][0].update(provider_update=old)))
    before = (folder / "decisions" / (day + ".json")).read_bytes()
    monkeypatch.setenv(I.SWITCH, "off")
    assert L.decide(context(root, AT + 5*MIN), day, folder)["status"] in ("saved", "conflict")
    assert (folder / "decisions" / (day + ".json")).read_bytes() == before                 # one lock a day, never replaced


def test_the_preview_shows_what_the_lock_then_saves(lockable, monkeypatch):
    """Same instant, same prices: the page's preview and the official lock may not disagree. The preview writes nothing."""
    import v56_official as site
    root, folder, day = lockable
    fixtures = [{**real_row(i), "core": True} for i in (0, 1)]
    monkeypatch.setattr(site, "outlook", lambda *a, **k: {"as_of": AT.isoformat(), "fixtures": fixtures})
    before = sorted(p.name for p in folder.rglob("*"))
    view = h.preview(root, AT, day)
    assert view["state"] == "preview only" and view["preview_only"] and sorted(p.name for p in folder.rglob("*")) == before
    assert all(step["support"]["accepted"] >= 20 for step in view["readiness"])
    assert L.decide(context(root, AT), day, folder)["status"] == "saved"
    rec = read(folder / "decisions" / (day + ".json"))
    assert [[x["score1"], x["score2"]] for x in view["lines"]] == rec["lines"] and view["coverage"] == pytest.approx(rec["coverage"], abs=1e-12)
    assert view["risk"] == h.concentration(rec["legs"], rec["lines"])


def test_switched_off_the_lock_says_so_and_can_be_checked(lockable, monkeypatch):
    root, folder, day = lockable
    I.registration(folder, start=AT - 60*MIN)
    monkeypatch.setenv(I.SWITCH, "off")
    assert L.decide(context(root, AT), day, folder)["status"] == "saved"
    rec = read(folder / "decisions" / (day + ".json"))
    assert rec["input_policy"] == I.OFF and "support" not in rec["games"][0] and L.validate(rec, day, folder, AT + MIN, root=root)


def test_stale_side_markets_still_lock_with_the_fallback(lockable):
    root, folder, day = lockable
    for fid in ("1657502", "1654618"):
        edit(root, lambda kind, entry, seen: entry.update(update_utc=(AT - 361*MIN).isoformat()), fid)
    assert L.decide(context(root, AT), day, folder)["status"] == "saved"
    rec = read(folder / "decisions" / (day + ".json"))
    assert all(set(g["support"]["fallbacks"]) == {"other_markets", "goal_lines", "totals"} for g in rec["games"])
    assert not any(g["v58"]["adjusted"] for g in rec["games"]) and L.validate(rec, day, folder, AT + MIN, root=root)


def test_the_automatic_route_reads_the_clean_forecast(world, monkeypatch):
    """The match forecast frozen an hour before kickoff keeps V58's numbers and holds the clean ones beside them."""
    monkeypatch.setattr(I, "FROM_DAY", "2026-12-26")
    monkeypatch.setattr(owner, "PAIRS", {})
    at = V.utc("2026-12-25T15:00:00Z")
    f = real_row()
    row = V.candidate(world, f, at, market=P.consensus(P.for_fixture(world, f, at)))
    model = live.leg_model(world, row, at, live.F51.load_weights(world, as_of=at))
    body = live._game_body(model, 60)
    own = body["v63_inputs"]
    assert own["ready"] and own["largest_change"] < 1e-6 and body["input_states"]["of"] == 8
    game, why = I.repaired(base.seal({**body, "cutoff_utc": at.isoformat()}))
    assert why is None and official.engine_problem(game) is None and I.problem(game, at) is None and I.archive_problem(world, game, at) is None
    assert np.array_equal(game["v52_grid"], own["v52_grid"])
    assert I.repaired({"v52_grid": body["v52_grid"]})[1] and I.repaired({"v63_inputs": {"version": I.VERSION, "ready": False}})[1]
    monkeypatch.setattr(owner, "PAIRS", {"2026-12-26": {"asked": "2026-12-25T00:00:00+00:00", "games": ()}})
    assert "v63_inputs" not in live._game_body(model, 60)                                   # a named day does not need it
    monkeypatch.setattr(owner, "PAIRS", {})
    monkeypatch.setenv(I.SWITCH, "off")
    assert "v63_inputs" not in live._game_body(model, 60)


def test_registration_is_checked(tmp_path):
    assert I.registration(tmp_path) is None
    I.registration(tmp_path, start=CUT)
    I.registration(tmp_path, start=CUT + 60*MIN)
    assert I.registration(tmp_path)["started"] == CUT.isoformat()                           # the first one stands
    write(tmp_path / I.FILE, {**read(tmp_path / I.FILE), "max_provider_minutes": 999})
    with pytest.raises(ValueError):
        I.registration(tmp_path)


def test_a_record_must_fit_the_rule_of_its_time(tmp_path):
    rec = {"cutoff": CUT.isoformat(), "day": "2026-12-30"}
    assert I.in_force(tmp_path, rec) is False
    with pytest.raises(ValueError):
        I.in_force(tmp_path, {**rec, "input_policy": I.VERSION})                            # nothing registered yet
    I.registration(tmp_path, start=CUT)
    assert I.in_force(tmp_path, {**rec, "input_policy": I.VERSION}) and not I.in_force(tmp_path, {**rec, "input_policy": I.OFF})
    assert not I.in_force(tmp_path, {**rec, "cutoff": (CUT - SEC).isoformat()})
    for bad in ({}, {"input_policy": "v0"}):
        with pytest.raises(ValueError):
            I.in_force(tmp_path, {**rec, **bad})
