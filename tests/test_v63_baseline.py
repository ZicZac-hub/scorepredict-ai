"""The three V63 locks of 24 to 26 December 2026, worked out again without the engine's own five-line code.

Regression fixtures only. No threshold, weight or rule may ever be chosen from these results."""
import hashlib
from itertools import product
import json
from pathlib import Path

import numpy as np
import pytest

import v47_pro_five as V
import v51_settle as settle
import v52_score_shape as shape
import v57_big_five as five
import v62_official as official
import v62_prices as P
import v63_double as h

ROOT = Path(__file__).resolve().parent.parent / "data"
FOLDER = five.folder(ROOT) / "decisions"
NOW = V.utc("2026-12-26T00:00:00Z")
# Exact bytes at the audit baseline 1519b898f916bc95b52b3f3818950bdd09f6cf08.
BYTES = {"2026-12-21": "9cd6b46c1e706d3222b784c0bb6b6160bf34b2d5058433a90d3fdb5f19043b10",
         "2026-12-22": "6c9e27b3c5cf45a46d3c984617372d637dbac9bdc5336c9d1f5fda033bfcd4e3",
         "2026-12-23": "b96d20f63f8be89bb4b02785a14320e9ba632e2f349940691b422ff3439e2ece",
         "2026-12-24": "a575fa75cf3e37a796d29fa80906b9c054e9fdce03f297527ce18f3ad8909dca",
         "2026-12-25": "ed25dfd828c6c824a6d73129ae420198848a248b900ba2e6db75f42c58670abb",
         "2026-12-26": "9b050dc151753b864220c32a47e8168665148ef338a7ca8b1a123ad86672c1b3"}
CASES = {"2026-12-24": (.065731, ["0-1", "1-0"], 5, .012228, True),
         "2026-12-25": (.106748, ["2-3", "2-0"], 192, .000783, False),
         "2026-12-26": (.083801, ["0-0", "0-0"], 14, .011195, False)}


@pytest.fixture(scope="module")
def finals():
    return V._results(ROOT)


def lock(day):
    return json.loads((FOLDER / (day + ".json")).read_text(encoding="utf-8"))


def every_pair(rec):
    """[(chance, score, score)] of all 10 x 10 x 10 x 10 exact pairs, plus the folded mass. Plain loops."""
    grids = []
    for leg in rec["legs"]:
        total = sum(sum(row) for row in leg["grid"])
        grids.append([[x/total for x in row] for row in leg["grid"]])
    pairs = [(grids[0][a][b]*grids[1][c][d], f"{a}-{b}", f"{c}-{d}") for a, b, c, d in product(range(10), repeat=4)]
    return sorted(pairs, key=lambda x: -x[0]), grids


@pytest.mark.parametrize("day", BYTES)
def test_no_byte_of_an_old_decision_changed(day):
    assert hashlib.sha256((FOLDER / (day + ".json")).read_bytes()).hexdigest() == BYTES[day]


@pytest.mark.parametrize("day", CASES)
def test_the_lock_follows_from_its_own_grids(day):
    rec, (coverage, _, _, _, _) = lock(day), CASES[day]
    pairs, grids = every_pair(rec)
    top = pairs[:5]
    assert [[a, b] for _, a, b in top] == rec["lines"] and len({tuple(x) for x in rec["lines"]}) == 5
    assert all(p > q for (p, *_), (q, *_) in zip(top, top[1:]))                        # no tie decided the order
    assert sum(p for p, *_ in top) == pytest.approx(rec["coverage"], abs=1e-12) and rec["coverage"] == pytest.approx(coverage, abs=5e-7)
    # Every score of ten or more stays in the probability mass, is never a line and could not outrank one.
    folded = [max(max(q[10]), max(row[10] for row in q)) for q in grids]
    best = [max(max(row) for row in q) for q in grids]
    assert max(folded[0]*best[1], folded[1]*best[0]) < top[-1][0]
    whole = sum(p for p, *_ in pairs)
    assert whole < 1 + 1e-9 and whole == pytest.approx(np.prod([sum(sum(r[:10]) for r in q[:10]) for q in grids]), abs=1e-12)
    # Half V58, half the accepted prices, on every cell.
    for leg, ref in zip(rec["legs"], rec["v58_reference"]["legs"]):
        mixed = (shape.grid(ref["grid"]) + shape.grid(ref["market_grid"]))/2
        assert np.abs(mixed - shape.grid(leg["grid"])).max() < 1e-11


@pytest.mark.parametrize("day", CASES)
def test_times_and_receipts(day):
    rec = lock(day)
    cutoff, issued = V.utc(rec["cutoff"]), V.utc(rec["issued"])
    first = min(V.utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"])
    assert five.owner.lock_opens(day, first) <= cutoff <= issued <= first - five.owner.LAST_LOCK
    for leg in rec["legs"]:
        assert all(cutoff - P.PROVIDER_LIMIT <= V.utc(b["provider_update_utc"]) <= V.utc(b["receipt_utc"]) <= cutoff
                   and cutoff - V.utc(b["receipt_utc"]) <= P.RECEIPT_LIMIT for b in leg["books"])
        ev = P.recorded(ROOT, leg["fixture"], cutoff, leg["books"])
        assert ev["ok"] and P.digest(ev) == leg["prices_sha256"] and official.sources_problem(ROOT, leg, cutoff) is None
    assert five.validate(ROOT, rec, day, five.read(five.folder(ROOT) / "registration.json"), NOW, archive=True)


@pytest.mark.parametrize("day", CASES)
def test_settlement_and_rank(day, finals):
    rec, (_, scores, rank, chance, won) = lock(day), CASES[day]
    states = [settle.leg_state(ROOT, x["fixture"], rec["issued"], finals, NOW) for x in rec["legs"]]
    assert settle.pair_state(states) == "verified" and [s["score"] for s in states] == scores
    pairs, _ = every_pair(rec)
    place = next(i for i, (_, a, b) in enumerate(pairs, 1) if [a, b] == scores)
    assert place == rank and pairs[place-1][0] == pytest.approx(chance, abs=5e-7) and (scores in rec["lines"]) is won


def test_the_shootout_never_enters_the_score(finals):
    oman = finals[("API-Football", "1654618")]
    assert oman["status"] == "PEN" and oman["score_basis"] == "regulation" and (oman["home_goals"], oman["away_goals"]) == (0, 0)
    assert {str(x["fixture"]["fixture_id"]) for x in lock("2026-12-26")["legs"]} == {"1654618", "1657502"}


def test_version_totals_stay_apart(finals):
    """V63: one of three. The official series since 22 December also holds V58's loss. The Tunisian pair of
    the 26th was the owner's unofficial pick and is in neither."""
    won = {}
    for day in sorted(BYTES):
        rec = lock(day)
        if rec["status"] == "frozen":
            states = [settle.leg_state(ROOT, x["fixture"], rec["issued"], finals, NOW) for x in rec["legs"]]
            if settle.pair_state(states) == "verified":
                won[day] = (rec["version"], [s["score"] for s in states] in rec["lines"])
    v63 = {d: w for d, (version, w) in won.items() if version in (h.NAMED, h.VERSION)}
    assert v63 == {"2026-12-24": True, "2026-12-25": False, "2026-12-26": False}
    assert won["2026-12-22"] == (five.PRIMARY["version"], False)
    aside = json.loads((ROOT / "zz_agents/unofficial_pairs/decisions/2026-12-26.json").read_text(encoding="utf-8"))
    assert aside["official"] is False
    assert not {str(x["fixture"]["fixture_id"]) for x in aside["legs"]} & {str(x["fixture"]["fixture_id"]) for x in lock("2026-12-26")["legs"]}


def test_the_outer_weight_alone_recovers_neither_loss(finals):
    """0% to 100% bookmaker prices in one-point steps, everything else frozen. Not a tuning run."""
    ranges = {}
    for day, scores in (("2026-12-25", ((2, 3), (2, 0))), ("2026-12-26", ((0, 0), (0, 0)))):
        legs, ranks = lock(day)["v58_reference"]["legs"], []
        for w in range(101):
            qa, qb = ((1 - w/100)*shape.grid(x["grid"]) + w/100*shape.grid(x["market_grid"]) for x in legs)
            both = np.multiply.outer(qa[:10, :10], qb[:10, :10])
            ranks.append(int((both > both[scores[0] + scores[1]]).sum()) + 1)
            assert scores not in shape.five_lines(qa, qb)
        ranges[day] = min(ranks), max(ranks), ranks[50]
    assert ranges == {"2026-12-25": (191, 195, 192), "2026-12-26": (13, 17, 14)}


def test_what_the_lines_of_the_26th_needed():
    rec = lock("2026-12-26")
    seen = h.concentration(rec["legs"], rec["lines"])
    nasr, kawkab = seen["matches"]
    assert kawkab["covered"] == pytest.approx(.2451, abs=5e-5) and seen["any_line"] == pytest.approx(rec["coverage"], abs=1e-6)
    assert kawkab["repeated"] == [{"score": "1-1", "lines": 4}] and nasr["repeated"] == []
    fixed, = kawkab["same_goals_on_every_line"]
    assert (fixed["team"], fixed["goals"]) == ("Kawkab Marrakech", 1) and fixed["no_goal_chance"] == pytest.approx(.2987, abs=5e-5)
    assert nasr["same_goals_on_every_line"] == [] and seen["any_line"] + seen["no_line"] == pytest.approx(1, abs=1e-6)
    for m in seen["matches"]:
        assert sum(m["left_out_by_result"].values()) == pytest.approx(m["left_out"], abs=3e-6)
    assert "matches" not in json.dumps(rec["risk"])                                     # the sealed record keeps its own form


def test_reporting_of_the_six_matches():
    """Every one named API-Football for injuries although that provider has no injury feed for the league."""
    import v63_evidence as E
    adjusted = 0
    for day in CASES:
        rec = lock(day)
        for leg, game in zip(rec["legs"], rec["games"]):
            assert game["data_sources"]["injuries"] == "API-Football" and game["data_sources"]["api_football_share"] == 1.0
            seen = E.of_record(leg, game)["inputs"]
            assert seen["injuries"]["state"] == E.UNSUPPORTED and not seen["injuries"]["usable"] and not seen["lineups"]["confirmed"]
            stage = E.goal_stage(leg, game)
            assert leg["xg_totals"] is False and stage["applied"] == int(game["v58"]["adjusted"])
            adjusted += stage["stage"] == "match forecast"
    assert adjusted == 4
