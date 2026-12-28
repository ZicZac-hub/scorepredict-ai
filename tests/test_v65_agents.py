"""The ten agents around V65: the critic, the register, the independent audit, prices, scenarios, reports and the outside panel."""
from datetime import timedelta
import json
from pathlib import Path

import numpy as np
import pytest

import v65_state as G
import v65_model as X
import zz_agent_critic as critic
import zz_agent_market as market
import zz_agent_tasks as tasks
import zz_agent_tools as tools
import zz_agent_v65 as Z65
import zz_agent_worker as worker
import zz_agents as Z
from test_v64_worker import KO, MIN, capture, fixture, put
from zz_agent_tools import read, write

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data"
STATE = json.loads((DATA / "v65/state_model.json").read_text(encoding="utf-8"))


def decision(day):
    return read(DATA / "zz_agents/exact_five_big/decisions" / f"{day}.json")


# ------------------------------------------------------------------ zz-critic

def test_the_critic_sees_that_both_away_sides_had_to_stay_scoreless():
    """28 December: Club Africain and CS Sfaxien at home on every line, and both away teams scored."""
    rec = decision("2026-12-28")
    r = critic.review([x["fixture"] for x in rec["legs"]], [x["grid"] for x in rec["legs"]], rec["lines"], [{"V63": x["grid"], "prices": x["market_grid"]} for x in rec["legs"]])
    assert r["must_stay_scoreless_on_every_line"] == ["CS Hammam-Lif", "ES Metlaoui"]
    for m in r["matches"]:
        away = m["teams"][m["match"].split(" v ")[1]]
        assert away["lines_needing_no_goal"] == 5 and m["ending_events"][0]["event"].endswith(" score")
    assert .55 < r["either_match_ends_all"]["chance"] < .75 and r["one_event_ends_all"]["event"] == "ES Metlaoui score"
    assert r["changes_scores"] is False and r["alternative"]["used"] is False and r["alternative"]["change_in_expected_hits"] < 0
    assert critic.sentences(r)[0] == "All 5 lines need CS Hammam-Lif and ES Metlaoui to stay scoreless."


def test_the_critic_reads_a_published_win_by_the_same_rule():
    rec = decision("2026-12-27")
    r = critic.review([x["fixture"] for x in rec["legs"]], [x["grid"] for x in rec["legs"]], rec["lines"])
    assert r["must_stay_scoreless_on_every_line"] == ["US Ben Guerdane"]       # it did, and the pick won: a warning is not a forecast
    assert {c["day"]: c["result"] for c in critic._cases(DATA)} == {"2026-12-28": "missed", "2026-12-27": "won"}


def test_lines_that_differ_in_everything_have_no_single_ending():
    q = X.grid(np.full((11, 11), 1/121))
    f = [{"home_team": "A", "away_team": "B"}, {"home_team": "C", "away_team": "D"}]
    lines = [["0-0", "0-0"], ["4-5", "5-4"], ["5-4", "4-5"], ["0-5", "5-0"], ["5-0", "0-5"]]
    r = critic.review(f, [q, q], lines)
    assert r["one_event_ends_all"] is None and critic.sentences(r)[-1] == "No single plain event ends every line."
    assert r == critic.review(f, [q, q], lines)


def test_a_recheck_is_asked_for_once_and_never_changes_the_lines(tmp_path, monkeypatch):
    q, p = (X.grid(np.outer(a, b)) for a, b in ((np.r_[.5, .3, .2, np.zeros(8)], np.r_[.6, .3, .1, np.zeros(8)]), (np.r_[.3, .4, .3, np.zeros(8)], np.r_[.3, .4, .3, np.zeros(8)])))
    f = [{**fixture(x), "kickoff_utc": KO.isoformat()} for x in ("5", "6")]
    item = {"day": "2027-01-03", "track": "official", "locked": False, "engine": "V65", "fixtures": f, "grids": [q, q], "lines": [["0-0", "0-0"], ["1-0", "0-0"], ["0-0", "1-0"], ["1-0", "1-0"], ["2-0", "0-0"]],
            "parts": [{"V63": q, "V64": p}]*2, "sha256": "s", "first": KO, "coverage": .5, "cutoff": KO.isoformat()}
    monkeypatch.setattr(Z65, "sets", lambda root, now: [item])

    def run(at):
        o = Z.Orchestrator(tmp_path, now=at, env={})
        o.load()
        ctx = Z.Context(o, "zz-critic", {"kind": "review"})
        return critic.task(ctx)["metrics"]["asked"], o
    assert run(KO - 120*MIN)[0] == ["zz-market.history", "zz-news.search"]
    assert run(KO - 20*MIN)[0] == [] and item["lines"][0] == ["0-0", "0-0"]              # too late for new evidence to count
    saved = read(tmp_path / "zz_agents/v65/critic/2027-01-03_official_preview.json")
    assert saved["own_view_first"] is True and saved["review"]["strongest_contrary_evidence"]["source"] == "V64"
    assert read(tmp_path / "zz_agents/v65/views/2027-01-03_official.json")["views"].keys() == {"zz-critic"}


# ------------------------------------------------------------------ zz-market

@pytest.fixture
def priced(tmp_path):
    for minutes, rates in ((1500, (1.2, 1.2)), (400, (1.6, 1.)), (70, (1.3, 1.1)), (10, (2.4, .6))):
        capture(tmp_path, "5", KO - minutes*MIN, rates=rates)
    return tmp_path


def test_every_moment_uses_only_what_had_arrived_by_then(priced):
    got = market.history(priced, fixture("5"), KO - 5*MIN)
    m = got["moments"]
    assert got["missing"] == {"48 h": "no price had been stored by then"}
    assert m["24 h"]["received"] == (KO - 1500*MIN).isoformat() and m["6 h"]["received"] == (KO - 400*MIN).isoformat() == m["120 min"]["received"]
    assert m["60 min"]["received"] == m["30 min"]["received"] == (KO - 70*MIN).isoformat() and m["latest"]["received"] == (KO - 10*MIN).isoformat()
    assert m["12 h"]["stale"] and not m["60 min"]["stale"] and m["60 min"]["markets"]["exact scores"]["bookmakers"] == 4
    assert market.history(priced, fixture("5"), KO - 300*MIN)["missing"]["3 h"] == "not reached yet"
    assert abs(sum(m["60 min"]["markets"]["win/draw/win"]["fair"].values()) - 1) < 2e-3


def test_prices_after_a_lock_are_for_the_audit_only(priced):
    got = market.history(priced, fixture("5"), KO - 5*MIN, cutoff=(KO - 60*MIN).isoformat())
    assert got["moments"]["30 min"]["after_lock"] and got["moments"]["latest"]["after_lock"] and "after_lock" not in got["moments"]["60 min"]
    home = got["movement"]["home"]
    assert home["answers"] == 3 and home["turns"] == 1 and home["to"] == got["moments"]["60 min"]["markets"]["win/draw/win"]["fair"]["home"]


def test_handicaps_are_paired_by_their_margin_and_kept_out_of_every_engine():
    from v47_archive import compact_handicaps, compact_markets
    own = {"Home -0.5": 2.0, "Away +0.5": 1.88, "Away -0.5": 1.3, "Home +0.5": 1.3}
    assert market._handicap(own) == {"home": 2.0, "away": 1.88, "line": -.5}
    assert market._handicap({"Home -0.5": 2.0, "Away -0.5": 1.88}) == {"home": 2.0, "away": 1.88, "line": -.5}
    assert market._handicap({"Home -0.5": 2.0}) is None
    item = {"update": KO.isoformat(), "bookmakers": [{"name": "Book", "bets": [{"name": "Asian Handicap", "values": [{"value": "Home -0.5", "odd": "2.00"}, {"value": "Away +0.5", "odd": "1.88"}]}]}]}
    assert compact_handicaps(item)["Book"]["prices"] == {"Home -0.5": 2.0, "Away +0.5": 1.88} and compact_markets(item) == {}


def test_a_match_without_prices_says_so(tmp_path):
    got = market.history(tmp_path, fixture("5"), KO)
    assert got["answers"] == 0 and got["moments"] == {} and got["note"] == "no stored price answer for this kickoff"


# ------------------------------------------------------------------ zz-tactics

@pytest.mark.parametrize("rates", [(1.45, 1.05), (.6, .5), (2.8, .6)])
def test_the_simulation_agrees_with_the_exact_calculation_and_repeats(rates):
    model, shape = STATE["fitted"], np.array(STATE["minute_shape"])
    exact, (drawn, about) = G.chain(rates, model, shape), G.simulate(rates, model, shape)
    assert about["converged"] and np.abs(exact - drawn).max() < 5*about["largest_standard_error"] and exact.sum() == pytest.approx(1)
    again, _ = G.simulate(rates, model, shape)
    assert (again == drawn).all() and not (G.simulate(rates, model, shape, seed=1)[0] == drawn).all()


def test_the_state_effect_is_separated_from_strength_and_has_no_live_weight():
    m = STATE["fitted"]["multiplier"]
    assert m["behind by 1"] > 1 > m["level"] and STATE["live_weight"] == 0
    raw = STATE["fitted"]["without_separating_strength"]
    assert raw["ahead by 2 or more"] > m["ahead by 2 or more"]                 # a lead also shows who is better


def test_known_effects_are_found_again():
    rng, n = np.random.default_rng(3), 60000
    rates = rng.uniform(.6, 2.2, (n, 2))
    first = rng.poisson(.45*rates)
    at = np.stack([G.state(first[:, 0], first[:, 1]), G.state(first[:, 1], first[:, 0])], 1)
    true = np.array([1.1, 1.1, .95, .95, 1.])
    second = rng.poisson(.55*rates*true[at])
    got = G.fit(rates, first, second, shape_ladder=(1000.,))
    assert np.allclose(np.array(list(got["multiplier"].values()))/got["multiplier"]["level"], true/.95, atol=.035)


def test_what_if_answers_start_from_the_named_score():
    s = G.scenarios((1.3, 1.1), STATE["fitted"], STATE["minute_shape"])
    assert s["home leads 1-0 after 75'"]["home"] > .8 > s["home scores first at 20'"]["home"] > .55 and s["0-0 after 60'"]["draw"] > .4


# ------------------------------------------------------------------ the register and the audit

def _register_row(fid="5", made=KO - 30*MIN, cutoff=KO - 60*MIN, source="x", v64=None):
    import v47_pro_five as V
    q = np.round(X.grid(np.outer([.4, .3, .2, .1] + [0]*7, [.4, .3, .2, .1] + [0]*7)), 7).ravel().tolist()
    row = {"fixture": fid, "day": "2027-01-03", "kickoff": KO.isoformat(), "cutoff": cutoff.isoformat(), "made": made.isoformat(), "source_sha256": source, "weights_sha256": "w",
           "state": "combined", "why": None, "v64": v64 or q, "v65": q}
    return {**row, "sha256": V.digest(row)}


def test_a_register_row_made_after_kickoff_or_changed_later_never_counts(tmp_path, monkeypatch):
    rows = [_register_row(made=KO + MIN), {**_register_row("6"), "v65": [0]*121}]
    path = tmp_path / "zz_agents/v65/register/2027-01-03.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n")
    assert [r["fixture"] for r in Z65.register_rows(tmp_path)] == ["5"]               # the changed row and the broken line are gone
    write(tmp_path / "v47_pro_five/v52_game_sets/2027-01-03/5.json", Z65.base.seal({"fixture": fixture("5")}))
    got = Z65.match_table(tmp_path, KO + timedelta(days=1), {})
    assert got["compared"] == 0 and got["states"] == {"invalid": 1}


def test_ranges_resample_days_and_one_day_gives_none():
    assert Z65.spread([1., 2.], ["a", "a"])["low"] is None
    got = Z65.spread(np.r_[np.full(50, .01), np.full(50, .02)], ["a"]*50 + ["b"]*50)
    assert got["mean"] == .015 and got["low"] == .01 and got["high"] == .02


def test_the_rollback_trigger_needs_a_clear_and_large_loss():
    clear = {"compared": 250, "gain_on": {"v63": {"mean": -.02, "high": -.01}}}
    assert Z65.triggers(None, {}, clear, [])["V65 clearly behind V63"] is True
    for other in ({**clear, "compared": 150}, {"compared": 250, "gain_on": {"v63": {"mean": -.02, "high": .001}}}, {"compared": 0}):
        assert Z65.triggers(None, {}, other, [])["V65 clearly behind V63"] is False


def test_wins_and_losses_are_reviewed_alike(tmp_path):
    """Real settled picks in a copy of their records. The review names the shared dependence of 28 December."""
    import shutil
    for day in ("2026-12-27", "2026-12-28"):
        for track, sub in (("official", "exact_five_big"), ("unofficial", "unofficial_pairs")):
            target = tmp_path / f"zz_agents/{sub}/decisions/{day}.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(DATA / f"zz_agents/{sub}/decisions/{day}.json", target)
            for leg in read(target)["legs"]:
                src = DATA / f"v47_pro_five/results/{leg['fixture']['fixture_id']}.json"
                (tmp_path / "v47_pro_five/results").mkdir(parents=True, exist_ok=True)
                shutil.copy(src, tmp_path / "v47_pro_five/results" / src.name)
    now = tools.utc("2026-12-29T00:00:00+00:00")
    finals = Z65.V._results(tmp_path)
    assert Z65.reviews(tmp_path, now, finals) == {"written": 4, "verified": 4}
    lost, won = (read(tmp_path / f"zz_agents/v65/reviews/official/{d}.json") for d in ("2026-12-28", "2026-12-27"))
    assert (lost["result"], won["result"], won["winning_line"]) == ("miss", "hit", 5) and lost["scores"] == ["2-1", "1-1"]
    text = " ".join(e["text"] for e in lost["explanations"])
    assert "CS Hammam-Lif and ES Metlaoui to stay scoreless" in text and "proves no skill" in " ".join(e["text"] for e in won["explanations"])
    assert {e["status"] for e in lost["explanations"] + won["explanations"]} <= {"finding", "hypothesis"} and lost["known_before_kickoff"]["locked_at"] < lost["known_before_kickoff"]["matches"][0]["kickoff"]
    assert Z65.reviews(tmp_path, now, finals)["written"] == 0                          # nothing new, nothing rewritten


# ------------------------------------------------------------------ ten workers

def test_ten_agents_each_with_work_a_limit_and_no_keys():
    assert len(tools.AGENTS) == 10 and {"zz-tactics", "zz-market", "zz-critic"} < set(tools.AGENTS)
    for agent, kind, every, _, limit in tools.SCHEDULE:
        assert (agent, kind) in tasks.HANDLERS and 5 <= every <= 60 and 30 <= limit <= 80
    keys = {"API_FOOTBALL_KEY": "a", "OPENAI_API_KEY": "b", "GH_TOKEN": "c", "V65_ENGINE": "off"}
    for agent, kind in (("zz-tactics", "scenarios"), ("zz-market", "history"), ("zz-critic", "review"), ("zz-scores", "register"), ("zz-audit", "engines"), ("zz-update", "release")):
        passed = worker.worker_env(agent, kind, keys)
        assert not {"API_FOOTBALL_KEY", "OPENAI_API_KEY", "GH_TOKEN"} & set(passed) and passed["V65_ENGINE"] == "off"


def test_an_optional_agent_that_fails_never_stops_the_pick(tmp_path):
    ran = []

    def broken(ctx):
        raise RuntimeError("no data")
    handlers = {("zz-critic", "review"): broken, ("zz-tactics", "scenarios"): broken, ("zz-pairs", "five_select"): lambda c: ran.append(1) or {"summary": "decided"}}
    o = Z.Orchestrator(tmp_path, now=KO, env={}, handlers=handlers, schedule=tuple((a, k, 5, 0, 60) for a, k in handlers))
    o.tick(force=True)
    assert ran == [1] and o.state["agents"]["zz-pairs"]["completed"] == 1
    assert [t["agent"] for t in o.queue["open"]] == ["zz-critic", "zz-tactics"]          # both wait for their retry
    o.now = o.now + timedelta(minutes=5)
    report = read(tmp_path / "zz_agents/findings/zz-critic.json")["tasks"]["review"]
    assert report["outcome"] == "retry" and "no data" in report["error"] and report["influence"] == "none on a pick"


def test_every_job_leaves_a_complete_report(tmp_path):
    out = {"summary": "two sets", "metrics": {"requests": 0}, "views": {"d_official": {"set_sha256": "s", "any_line": .1}}, "finding": {"sources": ["a"], "recommendations": ["test b"]}}
    o = Z.Orchestrator(tmp_path, now=KO, env={}, handlers={("zz-market", "history"): lambda c: out}, schedule=(("zz-market", "history", 5, 0, 60),))
    o.tick(force=True)
    saved = read(tmp_path / "zz_agents/findings/zz-market.json")
    row = saved["tasks"]["history"]
    for field in ("job", "agent", "version", "received", "started", "completed", "sources", "confidence", "observations", "recommendations", "influence", "error", "provider_requests",
                  "cost_note", "next"):
        assert field in row
    assert row["version"] == tools.VERSION and row["sources"] == ["a"] and row["cost"] is None and saved["views"]["d_official"]["any_line"] == .1
    log = tmp_path / "zz_agents/findings/log" / f"{KO:%Y-%m-%d}.jsonl"
    assert len(log.read_text().splitlines()) == 1
    o.tick(force=True)
    assert len(log.read_text().splitlines()) == 1                                       # the same answer again adds no line


def test_the_archive_reads_every_new_record():
    from archive_tools import history
    class Store:
        now, added = KO.isoformat(), []

        def add(self, *a):
            self.added.append(a)
            return 1
    s = Store()
    name = next(n for n, c in vars(history).items() if hasattr(c, "v65_register"))
    reader = getattr(history, name)(s, DATA.parent)
    reader.v65_register("data/zz_agents/v65/register/2027-01-03.jsonl", [json.dumps(_register_row())])
    assert {a[0] for a in s.added} == {"prediction-history/register/V65", "prediction-history/register/V64"} and s.added[0][3]["official"] is False
    for path in ("data/zz_agents/v65/register/2027-01-03.jsonl", "data/zz_agents/v65/reviews/official/2027-01-03.json", "data/zz_agents/v65/critic/2027-01-03_official_lock.json",
                 "data/zz_agents/findings/log/2027-01-03.jsonl", "data/zz_agents/v65/market/5.json"):
        assert reader.handler(path), path


# ------------------------------------------------------------------ the outside panel

def test_an_unknown_key_that_answers_400_is_a_key_problem_not_a_model_problem():
    import llm_research_panel as panel

    class Reply:
        status_code, headers = 400, {}

        def json(self):
            return {"code": "Client specified an invalid argument", "error": "Incorrect API key provided: xa***yz. You can obtain an API key from the console."}
    err = panel.requests.HTTPError("400")
    err.response = Reply()
    assert panel.classify_provider_error(err)["reason"] == "invalid_or_expired_key"
    import v52_1_diagnostics as D
    row = D.ai_report({"XAI_API_KEY": "k", "XAI_MODEL": "grok-4.3"}, get=lambda *a, **k: Reply())["grok"]
    assert row["state"] == "key_rejected" and "replace the API key" in row["fix"] and "xa***" not in json.dumps(row)


def test_outside_research_is_bound_to_the_pair_of_the_engine_that_decides(tmp_path):
    from zz_agent_shadow import official_targets
    now = KO - 200*MIN
    f = [fixture("5"), fixture("6")]
    view = Z65.base.seal({"day": "2027-01-03", "prediction_engine": "V65", "preview_only": True, "fixtures": f, "as_of": now.isoformat(), "expires": (now + 30*MIN).isoformat()})
    write(tmp_path / "zz_agents/exact_five_big/v65_preview.json", view)
    got, about = official_targets(tmp_path, now + MIN)
    assert [t["fixture_id"] for t in got] == ["5", "6"] and about["engine"] == "V65" and about["kind"] == "official preview" and "lines" not in json.dumps(got)
    assert official_targets(tmp_path, now + 31*MIN) == ([], None)
    write(tmp_path / "zz_agents/exact_five_big/v65_preview.json", {**view, "fixtures": [fixture("5"), {**fixture("6"), "fixture_id": "9"}]})
    assert official_targets(tmp_path, now + MIN) == ([], None)                            # a changed preview binds nothing


def test_only_answers_from_before_the_cutoff_count_as_evidence(tmp_path):
    row = {"research_only": True, "fixture_id": "5", "home_team_id": "10", "away_team_id": "11", "kickoff_utc": KO.isoformat(), "models": {"openai": "m"}, "shared_evidence_sha256": "e",
           "votes": {"openai": {"home": .5, "draw": .3, "away": .2, "score": [1, 0]}}}
    put(tmp_path / "llm_research/forecasts/API-Football_5_a.json", {**row, "captured_at_utc": (KO - 90*MIN).isoformat()})
    put(tmp_path / "llm_research/forecasts/API-Football_5_b.json", {**row, "captured_at_utc": (KO - 10*MIN).isoformat(), "votes": {"gemini": {"home": .1, "draw": .1, "away": .8, "score": [0, 3]}}})
    got = Z65.panel(tmp_path, fixture("5"), (KO - 25*MIN).isoformat())
    assert set(got["votes"]) == {"openai"} and got["mean"] == {"home": .5, "draw": .3, "away": .2}
