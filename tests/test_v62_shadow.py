"""Research comparison: earlier days only, one use per match, and no verdict from too little data."""
from datetime import datetime, timedelta, timezone

import numpy as np

import v62_shadow as S
from zz_agent_tools import read

T0 = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def rows(days=8, each=50, known=5):
    """Real scores come from a flatter grid than the forecast, so a power below one must be learned."""
    rng, out = np.random.default_rng(1), []
    q = S.shape.grid(np.fromfunction(lambda h, a: np.exp(-1.3*h - 1.5*a), (11, 11))/np.fromfunction(
        lambda h, a: np.exp(-1.3*h - 1.5*a), (11, 11)).sum())
    truth = S.power(q, .8).ravel()
    for d in range(days):
        for i in range(each):
            at = T0 + timedelta(days=d)
            out.append({"id": f"{d}-{i:02d}", "day": at.date().isoformat(), "cutoff": at, "kickoff": at + timedelta(hours=1),
                        "known": at + timedelta(hours=known), "score": tuple(divmod(int(rng.choice(121, p=truth)), 11)), "v58": q, "market": q,
                        "fixture": {"fixture_id": f"{d}-{i}", "home_team_id": f"h{d}-{i}", "away_team_id": f"a{d}-{i}",
                                    "home_team": f"H{d}-{i}", "away_team": f"A{d}-{i}"}})
    return out


def test_a_power_is_learned_from_earlier_days_only():
    data = rows()
    chosen = S.recalibrate(data)
    assert min(chosen) == "2026-12-06" and all(p < 1 for p in chosen.values())          # five earlier days first
    again = rows()
    for r in again:
        if r["day"] >= "2026-12-07":
            r["score"] = (0, 0)                                                       # later results change nothing before them
    assert S.recalibrate(again)["2026-12-06"] == chosen["2026-12-06"] and S.recalibrate(again)["2026-12-07"] == chosen["2026-12-07"]
    assert not S.recalibrate(rows(known=24*30))                                       # finals not received yet


def test_little_data_gives_no_verdict_and_ranges_use_whole_days():
    out = S.compare(rows())
    assert out["verdict"].startswith("insufficient: 3 of 28") and out["held_out"]["v58"]["single"]["games"] == 150
    gain = out["paired_gain_per_match"]["recalibrated over v58"]
    assert gain["days"] == 3 and gain["low"] <= gain["mean"] <= gain["high"]
    pairs = S.doubles(rows(days=1), "v58")
    assert pairs["sets"] == 25                                                        # each match in one double at most


def test_the_registered_minimums_are_the_codes_own():
    protocol = read(S.PROTOCOL)
    assert protocol["enough_evidence"] == {"unseen_days": S.MIN_DAYS, "matches": S.MIN_GAMES}
