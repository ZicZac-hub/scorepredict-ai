"""Daily auto-research bench against the CURRENT V51 (from 12 Dec 2026 the official pick).

Research only. It never touches a locked record, V49's rules or V51's live
weights; it reads settled games and the local evidence caches and writes a report.

Same data, split and fitting as V51's own validation (``v51_research``):

* settled games: ``v51_research.settled`` (priced senior league games, 90-minute
  scores verified), evidence as of 60 minutes before kickoff
  (``v51_sources.evidence`` + ``v51_full_evidence.components``), the live
  history half-life;
* BUILD days = the first 60% of Sydney days (``v51_research.TRAIN_SHARE``),
  UNSEEN days = the rest. Everything is fitted on BUILD days only
  (``v51_model.fit``: maximum likelihood with a prior pulling every weight to
  zero, no source fitted with fewer than 150 games);
* "current V51" = V51's live source set (``weights.json`` ``validated_sources``)
  refitted on BUILD days; each new method = that set plus the method's own
  weight(s), refitted on BUILD days.

Reported on UNSEEN days only:

* gain in log probability of the real score per game over current V51, with a
  95% range from resampling whole days (``v51_model.day_block_gain``) and from
  resampling games;
* one big-game double a day (V51's official universe) and one from every
  league (comparison): Five and Ten hits, and the expected hits the model
  itself gave the chosen lines (``v51_research.daily_pick`` rule);
* a walk-forward check: each UNSEEN day fitted on all earlier days only.

New methods are pre-specified here (no tuning on any day):

``common_opp``   common opponents: both teams' results against the same
                 opponents give the home-minus-away strength directly
                 (the opponent cancels), venue-adjusted with the fitted home
                 advantage, shrunk towards the history model by five
                 opponents' worth; total goals from the market.
``similar_opp``  similar-strength opponents: each side's goals for/against,
                 against what the history model expected, in games against
                 opponents rated like today's opponent (Gaussian kernel on the
                 overall rating, width 0.3), shrunk by six games.
``matchup``      attack v defence match-up: one fitted coefficient on
                 attack x opponent's defensive weakness (history model
                 ratings), i.e. whether a strong attack against a leaky
                 defence scores more (or less) than a multiplicative model
                 and the market say.

Run: ``python research/auto/v51_bench.py [--cache PATH] [--out PATH]``
"""
from collections import defaultdict
from datetime import timedelta
import argparse
import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import v47_pro_five as V  # noqa: E402
import v49_dc_challenger as C  # noqa: E402
import v51_full_evidence as F  # noqa: E402
import v51_model as M  # noqa: E402
import v51_research as R  # noqa: E402
import v51_sources as S  # noqa: E402

# ------------------------------------------------------------------ pre-specified settings
CO_HALF_LIFE = 365          # common-opponent games: one year half-life (needs breadth)
CO_PRIOR = 5.0              # shrink towards the history model by five common opponents' worth
CO_MIN_OPPONENTS = 3
SIM_WIDTH = 0.3             # kernel width on the overall rating (att + def), log-goal units
SIM_PRIOR = 6.0             # shrink by six games (as V51's venue source)
SIM_MIN_WEIGHT = 3.0        # at least three games' worth of similar opponents per side
NEW = ("common_opp", "similar_opp", "matchup")


def extend_model():
    """Add the new methods to V51's model in this process only (nothing on disk changes)."""
    if "common_opp" in M.COMPONENTS:
        return
    M.COMPONENTS = M.COMPONENTS + ("common_opp", "similar_opp")
    M.EFFECTS = dict(M.EFFECTS, c_avd=("avd_h", "avd_a"))
    M.FEATURE_NAMES = M.FEATURE_NAMES + ("avd_h", "avd_a")
    M.COEFS = tuple(M.EFFECTS) + ("c_draw", "c_temp")
    M.PARAMS = tuple("w_" + c for c in M.COMPONENTS) + M.COEFS
    M.GROUPS = dict(M.GROUPS, common_opp=("w_common_opp",), similar_opp=("w_similar_opp",),
                    matchup=("c_avd",))
    M.GROUP_FLAGS = dict(M.GROUP_FLAGS, matchup="has_matchup")


# ------------------------------------------------------------------ the new sources

def _games(games, before):
    return M._clean(games, before)        # (t, home, away, hg, ag), one per fixture, before the cutoff


def common_opp(games, strength, hid, aid, kickoff, total):
    if not strength:
        return None, 0
    home = strength["home"]
    cutoff = M._ts(kickoff)
    per = {hid: defaultdict(lambda: [0.0, 0.0, 0.0]), aid: defaultdict(lambda: [0.0, 0.0, 0.0])}
    for t, h, a, hg, ag in _games(games, kickoff):
        w = 0.5 ** ((cutoff - t) / 86400.0 / CO_HALF_LIFE)
        for team in (hid, aid):
            if team == h and a not in (hid, aid):
                opp, gf, ga = a, hg / math.exp(home), ag            # own goals at home -> neutral
            elif team == a and h not in (hid, aid):
                opp, gf, ga = h, ag, hg / math.exp(home)            # opponent's goals at home -> neutral
            else:
                continue
            s = per[team][opp]
            s[0] += w * gf
            s[1] += w * ga
            s[2] += w
    common = set(per[hid]) & set(per[aid])
    if len(common) < CO_MIN_OPPONENTS:
        return None, len(common)
    num = den = 0.0
    for c in common:
        h, a = per[hid][c], per[aid][c]
        gf_h, ga_h, gf_a, ga_a = h[0] / h[2], h[1] / h[2], a[0] / a[2], a[1] / a[2]
        d = math.log((gf_h + 0.5) / (gf_a + 0.5)) + math.log((ga_a + 0.5) / (ga_h + 0.5))
        om = h[2] * a[2] / (h[2] + a[2])
        num += om * d
        den += om
    att, dfn = strength["att"], strength["def"]
    prior = att.get(hid, 0.0) - att.get(aid, 0.0) + dfn.get(hid, 0.0) - dfn.get(aid, 0.0)
    sup = (CO_PRIOR * prior + num) / (CO_PRIOR + den)
    r = math.exp(home + sup)
    lh, la = total * r / (1 + r), total / (1 + r)
    return (min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0)), len(common)


def similar_opp(games, strength, hid, aid, kickoff, half_life):
    if not strength:
        return None
    att, dfn, mu, home = strength["att"], strength["def"], strength["mu"], strength["home"]
    rating = lambda t: att.get(t, 0.0) + dfn.get(t, 0.0)    # noqa: E731
    cutoff = M._ts(kickoff)
    out = {}
    for side, team, opp in (("h", hid, aid), ("a", aid, hid)):
        target = rating(opp)
        sf = ef = sa = ea = wsum = 0.0
        for t, h, a, hg, ag in _games(games, kickoff):
            if team not in (h, a) or opp in (h, a):
                continue
            other = a if team == h else h
            k = math.exp(-0.5 * ((rating(other) - target) / SIM_WIDTH) ** 2)
            w = k * 0.5 ** ((cutoff - t) / 86400.0 / half_life)
            eh = math.exp(mu + home + att.get(h, 0.0) - dfn.get(a, 0.0))
            eaw = math.exp(mu + att.get(a, 0.0) - dfn.get(h, 0.0))
            if team == h:
                sf, ef, sa, ea = sf + w * hg, ef + w * eh, sa + w * ag, ea + w * eaw
            else:
                sf, ef, sa, ea = sf + w * ag, ef + w * eaw, sa + w * hg, ea + w * eh
            wsum += k
        if wsum < SIM_MIN_WEIGHT or ef <= 0 or ea <= 0:
            return None
        # per-game expectation for the prior: weighted mean
        pf, pa = ef / max(wsum, 1e-9), ea / max(wsum, 1e-9)
        out[side + "_for"] = (sf + SIM_PRIOR * pf) / (ef + SIM_PRIOR * pf)
        out[side + "_against"] = (sa + SIM_PRIOR * pa) / (ea + SIM_PRIOR * pa)
    base = M.match_rates(strength, hid, aid)
    lh = base[0] * out["h_for"] * out["a_against"]
    la = base[1] * out["a_for"] * out["h_against"]
    return (min(max(lh, 0.05), 6.0), min(max(la, 0.05), 6.0))


def matchup_feats(strength, hid, aid):
    att, dfn = strength["att"], strength["def"]
    return att.get(hid, 0.0) * -dfn.get(aid, 0.0), att.get(aid, 0.0) * -dfn.get(hid, 0.0)


# ------------------------------------------------------------------ rows

def build(root, rows_raw, half_life):
    out = []
    for r in rows_raw:
        kickoff = V.utc(r["kickoff_utc"])
        fixture = R._fixture(r)
        try:
            market = M.to_matrix(C.smooth(r["probs"]))
            ev = S.evidence(root, fixture, kickoff - R.LOCK_BEFORE, league_id=r["league_id"], backfilled=True)
            comps, info = F.components(root, market, ev, fixture, kickoff - R.LOCK_BEFORE, half_life)
        except V.BAD:
            continue
        feats = F.feats_of(ev, fixture)
        if not any(m is not None for m in comps.values()) and not (feats["has_injuries"] or feats["has_lineups"]):
            continue
        hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
        new = {"common_opp": None, "similar_opp": None}
        feats.update({"avd_h": 0.0, "avd_a": 0.0, "has_matchup": False})
        n_common = 0
        if comps.get("history") is not None:      # same gate as V51's team-history sources
            strength = M.fit_strength(ev["games"], kickoff, half_life=half_life)
            total = sum(M.expected_goals(market))
            co, n_common = common_opp(ev["games"], strength, hid, aid, kickoff, total)
            if co:
                new["common_opp"] = M.dc_matrix(*co)
            so = similar_opp(ev["games"], strength, hid, aid, kickoff, half_life)
            if so:
                new["similar_opp"] = M.dc_matrix(*so)
            ah, aa = matchup_feats(strength, hid, aid)
            feats.update({"avd_h": ah, "avd_a": aa, "has_matchup": True})
        comps.update(new)
        out.append({"fixture_id": r["fixture_id"], "day": r["day"], "big": r["big"], "market": market,
                    "league_id": r["league_id"], "core": comps.get("history") is not None
                    and comps.get("venue") is not None, "comps": comps, "feats": feats,
                    "actual": tuple(r["actual"]), "probs": r["probs"], "teams": r["teams"],
                    "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"], "n_common": n_common})
    return out


# ------------------------------------------------------------------ measures

def gain_vs(rows, params, base, reps=2000, seed=51):
    """Per-game gain of ``params`` over ``base``: day-block range (V51's) and game-resample range."""
    if not rows:
        return None
    day = M.day_block_gain(rows, params, base, reps=reps, seed=seed)
    st = M._stack(rows)
    diff = M.loglik(st, params) - M.loglik(st, base)
    rng = np.random.default_rng(seed)
    means = np.sort([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(reps)])
    day["game_low_95"] = round(float(means[int(0.025 * reps)]), 5)
    day["game_high_95"] = round(float(means[int(0.975 * reps) - 1]), 5)
    return day


def daily_doubles(rows, grids, universe="big"):
    """V51's research rule (``v51_research.daily_pick``): one pair a day, the highest five-line
    coverage among eligible games; per method the Five/Ten hits and the model's own expected hits."""
    by_day = defaultdict(list)
    for r in rows:
        if (universe == "all" or r["big"]) and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]) \
                and r.get("core", True):
            by_day[r["day"]].append(r)
    out = {name: {"days": 0, "five": 0, "ten": 0, "expected_five": 0.0, "expected_ten": 0.0, "per_day": []}
           for name in grids}
    for day, items in sorted(by_day.items()):
        if len(items) < 2:
            continue
        for name, grid in grids.items():
            g = {r["fixture_id"]: grid(r) for r in items}
            best = None
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    a, b = items[i], items[j]
                    if len(set(a["teams"]) | set(b["teams"])) < 4:
                        continue
                    lines = M.five_lines(g[a["fixture_id"]], g[b["fixture_id"]], k=10)
                    cov = sum(x["joint_probability"] for x in lines[:5])
                    if best is None or cov > best[0]:
                        best = (cov, a, b, lines)
            if best is None:
                continue
            cov, a, b, lines = best
            real = (f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}")
            hits = [(x["score1"], x["score2"]) == real for x in lines]
            o = out[name]
            o["days"] += 1
            o["five"] += any(hits[:5])
            o["ten"] += any(hits[:10])
            o["expected_five"] += cov
            o["expected_ten"] += sum(x["joint_probability"] for x in lines[:10])
            o["per_day"].append({"day": day, "pair": [a["fixture_id"], b["fixture_id"]],
                                 "five": any(hits[:5]), "ten": any(hits[:10]), "five_cov": round(cov, 4)})
    for o in out.values():
        o["expected_five"] = round(o["expected_five"], 3)
        o["expected_ten"] = round(o["expected_ten"], 3)
    return out


def walk_forward(rows, base_names, new_names, test_days):
    diffs = []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        b = M.fit(train, active=base_names)["params"]
        active = set(M.active_params(train))
        n = M.fit(train, active=base_names + [x for x in new_names if x in active])["params"]
        diffs.append(M.mean_loglik(today, n) - M.mean_loglik(today, b))
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": int(sum(d > 0 for d in diffs))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    ap.add_argument("--out")
    args = ap.parse_args()
    extend_model()
    live = json.loads((ROOT / "data/v47_pro_five/v51/weights.json").read_text())
    half_life = int(live.get("half_life") or M.DEFAULT_HALF_LIFE)
    base_groups = list(live.get("validated_sources") or [])
    cache = Path(args.cache) if args.cache else None
    if cache and cache.exists():
        rows = pickle.loads(cache.read_bytes())
    else:
        import os
        os.chdir(ROOT)                    # V.ROOT is the relative "data" folder
        rows_raw = R.settled(V.ROOT)
        rows = build(V.ROOT, rows_raw, half_life)
        if cache:
            cache.write_bytes(pickle.dumps(rows))
    days = sorted({r["day"] for r in rows})
    split = days[int(len(days) * R.TRAIN_SHARE)]
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    test_days = sorted({r["day"] for r in test})
    base_names = [n for g in base_groups for n in M.GROUPS[g]]
    trainable = set(M.active_params(train))
    base = M.fit(train, active=base_names)
    rep = {"generated_for": "auto research", "half_life": half_life, "v51_sources": base_groups,
           "games": len(rows), "build_days": f"{days[0]} to {days[days.index(split) - 1]}",
           "unseen_days": f"{split} to {days[-1]}", "n_unseen_days": len(test_days),
           "build_games": len(train), "unseen_games": len(test),
           "v51_build_fit": {k: v for k, v in base["params"].items() if v},
           "v51_vs_market_unseen": gain_vs(test, base["params"], {}), "methods": {}}
    grids = {"market": lambda r: r["market"], "v51": lambda r, p=base["params"]: R._grid(r, p)}
    fitted = {}
    for name in NEW:
        names = list(M.GROUPS[name])
        have_train = sum(M._has(r, name) for r in train)
        have_test = sum(M._has(r, name) for r in test)
        entry = {"build_games_with_it": have_train, "unseen_games_with_it": have_test}
        if not all(n in trainable for n in names):
            entry["status"] = "too_few_build_games"
            rep["methods"][name] = entry
            continue
        fit = M.fit(train, active=base_names + names)
        p = fit["params"]
        fitted[name] = p
        entry.update({"status": "tested", "fit": {k: v for k, v in p.items() if v},
                      "own_params": {k: p[k] for k in names},
                      "gain_vs_v51_unseen_all": gain_vs(test, p, base["params"]),
                      "gain_vs_v51_unseen_with_it": gain_vs([r for r in test if M._has(r, name)], p,
                                                            base["params"]),
                      "gain_vs_v51_build": gain_vs(train, p, base["params"]),
                      "walk_forward_vs_v51": walk_forward(rows, base_names, names, test_days)})
        rep["methods"][name] = entry
        grids[name] = (lambda r, p=p: R._grid(r, p))
    rep["doubles_unseen_big"] = daily_doubles(test, grids, "big")
    rep["doubles_unseen_all"] = daily_doubles(test, grids, "all")
    rep["doubles_build_big"] = {k: {kk: vv for kk, vv in v.items() if kk != "per_day"}
                                for k, v in daily_doubles(train, grids, "big").items()}
    text = json.dumps(rep, indent=1, default=str)
    if args.out:
        Path(args.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
