"""V51 research: back-fill evidence for settled games, fit every source's weight, test on later days.

Run: ``python v51_research.py`` (GitHub Actions: ``v51-research.yml``; needs
``API_FOOTBALL_KEY`` for the back-fill, works offline on what is cached).

1. **Settled games.** Every senior league game the app priced at its
   pre-match cutoff and whose 90-minute score is verified (the same games as
   ``v49_research.py`` / ``v50_research.py``).
2. **Back-fill** (API-Football, own daily budget ``V51_RESEARCH_REQUESTS``,
   default 1,500): for big games, both teams' three seasons, the leagues
   around them, head-to-head, the injury list and the confirmed line-ups;
   for every other game, its league's fixture lists (current and previous
   season). Cached for good, so each day only fetches what is new.
3. **Fit.** For every settled game with at least one extra source, the same
   per-match pieces as the live pick (``v51_full_evidence.components``) as of
   one hour before kickoff. Weights and availability coefficients are fitted
   by maximum likelihood with a prior pulling each of them to zero
   (``v51_model.fit``). The history half-life (90/180/365 days) is chosen on
   the training days only.
4. **Test.** Fitted on the first 60% of days, scored on the last 40%: the
   gain in log probability of the real score over the market alone (95%
   bootstrap range), and one big-game double a day, V51 against the market.
5. **Live weights.** Refitted on all settled days, written to
   ``data/v47_pro_five/v51/weights.json`` for the next V51 pick, and the report
   to ``data/v47_pro_five/v51/research.json`` and ``REPORT.md``.

No source gets weight unless it has at least ``v51_model.MIN_ROWS`` settled
games; nothing here changes any locked pick.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path

import numpy as np

import v47_archive as A
import v47_pro_five as V
import v48_value_research as R48
import v49_dc_challenger as C
import v50_big_games as B
import v51_full_evidence as F
import v51_model as M
import v51_sources as S

TRAIN_SHARE = 0.6
ACCOUNT_SHARE = 0.6                  # back-fill only while the whole account has used less than this
REQUEST_GAP = 0.4                    # seconds between back-fill requests (stays under the per-minute limit)
RATE_LIMIT_WAITS = 3                 # a per-minute rate-limit answer: wait a minute and go on, at most this often
LOOKBACK_DAYS = 45
LOCK_BEFORE = timedelta(minutes=F.DEFAULT_LOCK_MINUTES)


def _league(fid, row):
    try:
        from v50_research import _catalog_league
        lid = _catalog_league(fid) or row.get("league")
        return int(lid)
    except (TypeError, ValueError, ImportError):
        return None


def settled(root=V.ROOT, *, last_day=None, lead=LOCK_BEFORE):
    """Settled, priced senior league games with kickoff time and league id.

    Prices are those usable ``lead`` before kickoff, the live lock. Until 18 Dec 2026 this
    used V47's 20 minutes, so 12.7% of the training games were priced with quotes the live
    lock could not have seen (``v53_replay``)."""
    rows, _ = A.research_rows(root, lead=lead, coherent=True)
    base = A._dir(root)
    archived = {}
    for path in sorted((base / "odds").glob("*.json")):
        archived.update(((A._read(path, {}) or {}).get("fixtures") or {}))
    today = V.sydney_day(datetime.now(timezone.utc))
    first = (datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)).date().isoformat()
    out = []
    for r in rows:
        if not r["exact_pool"] or r["day"] >= (last_day or today) or r["day"] < first:
            continue
        fid = r["fixture_id"]
        quotes = V.load_quotes(root, fid) if r["source"] == "live" else (
            A._archive_quotes(fid, archived[fid]) if fid in archived else [])
        kickoff = next((q.get("kickoff_utc") for q in quotes if q.get("kickoff_utc")), None)
        if not kickoff:
            continue
        books = R48.book_prices(quotes, cutoff=V.utc(kickoff) - lead, kickoff=kickoff,
                            publication_only=r["source"] == "archive")
        lid = _league(fid, r)
        out.append(dict(r, kickoff_utc=V.utc(kickoff).isoformat(), league_id=lid, n_books=r.get("market_books", len(books)),
                        big=lid in B.BIG, price_evidence_scope=("retrospective_publication_only" if r["source"] == "archive" else "local_receipt")))
    return out


def _fixture(r):
    return {"fixture_id": r["fixture_id"], "kickoff_utc": r["kickoff_utc"], "home_team_id": r["teams"][0],
            "away_team_id": r["teams"][1], "home_team": None, "away_team": None}


STATS_PER_RUN = 120            # /fixtures?ids= requests (20 games each) per research run, last
STATS_FIRST_PER_RUN = 60       # of those budgets, taken first each run (up to 1,200 games)
STATS_GAMES_PER_TEAM = 20      # each team's most recent games needing statistics


def _match_statistics(root, order, now, api, report, cap, per_team=None):
    """Statistics (provider xG, shots) of both teams' recent games, 20 games per request.

    v5: one batched request per 20 games (``S.fixture_details``) instead of one per game,
    for every settled game's teams (big games first, newest first), so provider xG can be
    tested once enough settled games have it. ``cap`` = requests this call."""
    report.setdefault("match_statistics", 0)
    report.setdefault("match_statistics_requests", 0)
    report.setdefault("match_statistics_with_xg", 0)
    if api is None or not api.ready or cap <= 0:
        return
    ids, checked, again = {}, set(), {}
    for r in order:
        kickoff = V.utc(r["kickoff_utc"])
        leagues = [r["league_id"]] if r.get("league_id") is not None else []
        for team in r["teams"]:
            for fid in S.recent_game_ids(root, team, kickoff, per_team or STATS_GAMES_PER_TEAM, leagues):
                if fid not in checked:
                    checked.add(fid)
                    rec = S.cached(root, f"stats_{fid}")
                    if rec is None:                                # games still missing
                        ids[fid] = True
                    elif not S.has_xg(rec):                        # answered, but empty or without xG
                        again.setdefault((str(team), r["kickoff_utc"], tuple(leagues)), set()).add(fid)
        if len(ids) >= cap * S.BATCH_IDS:
            break
    # Recent incomplete answers are asked for once or twice more, after the missing games and
    # only where the league's own record supports it (``S.stats_due``, shared with the live job).
    games = {}
    for (team, kickoff, leagues), want in again.items() if len(ids) < cap * S.BATCH_IDS else ():
        if V.utc(now) - V.utc(kickoff) > S.STATS_RECENT:
            continue
        for fid, ko, league in S.recent_games(root, team, V.utc(kickoff), per_team or STATS_GAMES_PER_TEAM, leagues):
            if fid in want:
                games.setdefault(fid, (ko, league))
    if not ids and not games:
        return
    try:
        res = S.fixture_details(root, api, [*ids, *(f for f in games if f not in ids)], now, job="research",
                                max_requests=cap, **({"games": games} if games else {}))
    except Exception as exc:  # noqa: BLE001
        report["errors"].append({"step": "match_statistics", "type": type(exc).__name__})
        return
    report["match_statistics"] += res["games"]
    report["match_statistics_requests"] += res["requests"]
    report["match_statistics_with_xg"] += res["with_xg"]
    for name in ("retried", "filled_by_retry", "absent"):
        if res.get(name):
            report["match_statistics_" + name] = report.get("match_statistics_" + name, 0) + res[name]


STATS_BACKFILL_GAMES_PER_TEAM = 10   # the xG source needs five per side; ten leaves room


def spread_by_day(rows):
    """Rows interleaved across Sydney days (big games first, newest first within a day), so a
    limited statistics budget reaches the training days and the test days alike."""
    days = {}
    for r in sorted(rows, key=lambda r: (not r["big"], -V.utc(r["kickoff_utc"]).timestamp())):
        days.setdefault(r["day"], []).append(r)
    queues = [days[d] for d in sorted(days)]
    out, i = [], 0
    while any(queues):
        for q in queues:
            if len(q) > i:
                out.append(q[i])
        i += 1
        if all(len(q) <= i for q in queues):
            break
    return out


def statistics_backfill(root, rows, now, api, report, *, per_team=STATS_BACKFILL_GAMES_PER_TEAM):
    """Provider xG of the settled games' teams with the statistics budget (``requests_stats``),
    every day reached in turn; stops when the account has used ACCOUNT_SHARE of its day."""
    report.setdefault("statistics_backfill", {"requests": 0, "games": 0, "with_xg": 0})
    if api is None or not api.ready:
        return
    account = S.account_status(api)
    report["statistics_backfill"]["account"] = account
    if not S.headroom(account, ACCOUNT_SHARE):
        report["statistics_backfill"]["stopped"] = "account_daily_allowance_share_reached"
        return
    cap = max(0, api.ledger.limit.get(api.PROVIDER, 0) - api.ledger.used(api.PROVIDER))
    sub = {"errors": [], "match_statistics": 0, "match_statistics_requests": 0, "match_statistics_with_xg": 0}
    _match_statistics(root, spread_by_day(rows), now, api, sub, cap, per_team=per_team)
    out = report["statistics_backfill"]
    out["requests"] += sub["match_statistics_requests"]
    out["games"] += sub["match_statistics"]
    out["with_xg"] += sub["match_statistics_with_xg"]
    if sub["errors"]:
        out["errors"] = sub["errors"][:5]


def backfill(root, rows, now, api, report):
    """Big games first (newest first), then league lists for the rest, until the budget ends.

    xG match statistics get a first share (STATS_FIRST_PER_RUN) before anything else:
    they came last and never received a request while the histories used the whole
    budget, so no xG history existed to test (12 Dec 2026)."""
    order = sorted(rows, key=lambda r: (not r["big"], -V.utc(r["kickoff_utc"]).timestamp()))
    _match_statistics(root, order, now, api, report, STATS_FIRST_PER_RUN)
    last_kickoff = {}
    for r in rows:
        if r["league_id"] is not None:
            last_kickoff[r["league_id"]] = max(last_kickoff.get(r["league_id"], ""), r["kickoff_utc"])
    done_leagues = set()
    checked_at = -1
    waits = 0
    for r in order:
        if api is not None and api.ledger.blocked(api.PROVIDER) and waits < RATE_LIMIT_WAITS \
                and not (api.ledger.refusals.get(api.PROVIDER) or {}).get("daily") \
                and api.ledger.used(api.PROVIDER) < api.ledger.limit.get(api.PROVIDER, 0):
            import time
            import api_football
            waits += 1
            report["rate_limit_waits"] = waits
            time.sleep(65)
            api.ledger.resume(api.PROVIDER)
            api_football._QUOTA_BLOCK_UNTIL.clear()
        if api is None or not api.ready:
            report["stopped"] = "budget_or_provider_pause"
            break
        if api.calls - checked_at >= 100 or checked_at < 0:
            checked_at = api.calls
            account = S.account_status(api)
            report["account"] = account
            if not S.headroom(account, ACCOUNT_SHARE):
                report["stopped"] = "account_daily_allowance_share_reached"
                break
        try:
            if r["big"]:
                res = S.collect_leg(root, _fixture(r), now, api=api, job="research", league_id=r["league_id"])
                report["big_games"] += 1
                report["new_lists"] += res["new_lists"]
                report["new_parts"] += len(res["new_parts"])
            elif r["league_id"] is not None:
                if r["league_id"] in done_leagues:
                    continue
                done_leagues.add(r["league_id"])
                _, n = S.league_history(root, api, "research", r["league_id"],
                                        V.utc(last_kickoff[r["league_id"]]), now)
                report["new_lists"] += n
                report["leagues"] += 1
        except Exception as exc:  # noqa: BLE001
            report["errors"].append({"fixture_id": r["fixture_id"], "type": type(exc).__name__})
    # Then injuries and line-ups for the other games too (newest first), so those
    # sources can be tested on enough games; league lists stand in for team histories.
    report.setdefault("other_games", 0)
    for r in order:
        if r["big"] or r["league_id"] is None:
            continue
        if api is None or not api.ready:
            report["stopped"] = "budget_or_provider_pause"
            break
        try:
            res = S.collect_leg(root, _fixture(r), now, api=api, job="research", league_id=r["league_id"],
                                team_histories=False)
            report["other_games"] += bool(res["new_parts"])
            report["new_parts"] += len(res["new_parts"])
        except Exception as exc:  # noqa: BLE001
            report["errors"].append({"fixture_id": r["fixture_id"], "type": type(exc).__name__})
    # Last: match statistics (shots, shots on target, xG, saves) of the big-game teams'
    # recent games, a bounded number per run, so attacking and defensive statistics can
    # be tested once enough are verified (they carry no weight until then).
    _match_statistics(root, order, now, api, report, STATS_PER_RUN)

def build(root, rows, half_life):
    """Per-game pieces as the live pick would have seen them one hour before kickoff."""
    weights = {"params": {p: 0.0 for p in M.PARAMS}, "half_life": half_life}
    out = []
    for r in rows:
        kickoff = V.utc(r["kickoff_utc"])
        fixture = _fixture(r)
        try:
            market = M.to_matrix(C.smooth(r["probs"]))
            ev = S.evidence(root, fixture, kickoff - LOCK_BEFORE, league_id=r["league_id"], backfilled=True)
            comps, info = F.components(root, market, ev, fixture, kickoff - LOCK_BEFORE, half_life)
        except V.BAD:
            continue
        feats = F.feats_of(ev, fixture)
        if not any(m is not None for m in comps.values()) and not (feats["has_injuries"] or feats["has_lineups"]):
            continue
        out.append({"fixture_id": r["fixture_id"], "day": r["day"], "big": r["big"], "market": market,
                    "league_id": r["league_id"], "core": comps.get("history") is not None
                    and comps.get("venue") is not None,
                    "comps": comps, "feats": feats, "actual": tuple(r["actual"]), "probs": r["probs"],
                    "teams": r["teams"], "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"],
                    "history_games": (info.get("history") or {}).get("games_in_model")})
    return out


def _grid(row, params):
    return M.combine(row["market"], row["comps"], params, row["feats"], params)


def daily_pick(rows, params, universe="big"):
    """One double a day (five and ten): V51 grids against the market alone.

    ``universe``: "big" (UEFA + top five leagues, the official rule) or "all"
    (every priced senior league game). Same days, same V49 leg rules; V51 legs
    need the core evidence (team history and home/away form) as live.
    """
    by_day = defaultdict(list)
    for r in rows:
        if (universe == "all" or r["big"]) and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]) \
                and r.get("core", True):
            by_day[r["day"]].append(r)
    out = {"days": 0, "v51": {"five": 0, "ten": 0, "expected_five": 0.0},
           "market": {"five": 0, "ten": 0, "expected_five": 0.0}}
    for day, items in sorted(by_day.items()):
        if len(items) < 2:
            continue
        out["days"] += 1
        for name, grid in (("v51", lambda r: _grid(r, params)), ("market", lambda r: r["market"])):
            best = None
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    a, b = items[i], items[j]
                    if len(set(a["teams"]) | set(b["teams"])) < 4:
                        continue
                    lines = M.five_lines(grid(a), grid(b), k=10)
                    cov = sum(x["joint_probability"] for x in lines[:5])
                    if best is None or cov > best[0]:
                        best = (cov, a, b, lines)
            if best is None:
                continue
            cov, a, b, lines = best
            real = (f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}")
            hits = [(x["score1"], x["score2"]) == real for x in lines]
            out[name]["five"] += any(hits[:5])
            out[name]["ten"] += any(hits[:10])
            out[name]["expected_five"] = round(out[name]["expected_five"] + cov, 3)
    return out


def scoring(rows, params):
    """Log loss, Brier score (all scorelines) and RPS (home/draw/away): market alone against V51."""
    if not rows:
        return None
    out = {}
    for name, grid in (("market", lambda r: r["market"]), ("v51", lambda r: _grid(r, params))):
        ll = br = rp = 0.0
        top = []
        for r in rows:
            g = grid(r)
            a = (min(r["actual"][0], M.G - 1), min(r["actual"][1], M.G - 1))
            ll -= math.log(max(float(g[a]), 1e-12))
            br += M.brier(g, r["actual"])
            rp += M.rps(g, r["actual"])
            i, j = divmod(int(np.argmax(g)), M.G)
            top.append((float(g[i, j]), int((i, j) == a)))
        n = len(rows)
        out[name] = {"log_loss": round(ll / n, 4), "brier": round(br / n, 5), "rps_1x2": round(rp / n, 5),
                     "top_score_calibration": M.reliability(top)}
    out["games"] = len(rows)
    return out


def by_competition(rows, params, min_games=40):
    """Gain over the market by competition (big games, other leagues, and each league with enough games)."""
    groups = defaultdict(list)
    for r in rows:
        groups["big games" if r["big"] else "other leagues"].append(r)
        groups[f"league {r['league_id']}"].append(r)
    return {k: M.paired_gain(v, params, reps=500) for k, v in sorted(groups.items()) if len(v) >= min_games}


def walk_forward(rows, names, test_days):
    """Expanding window: for every test day, fit on all earlier days only, score that day."""
    per_day, diffs = [], []
    for day in test_days:
        train = [r for r in rows if r["day"] < day]
        today = [r for r in rows if r["day"] == day]
        if not today or len(train) < M.MIN_ROWS:
            continue
        fitted = M.fit(train, active=[n for n in names if n in set(M.active_params(train))])
        gain = M.mean_loglik(today, fitted["params"]) - M.mean_loglik(today, {})
        per_day.append({"day": day, "games": len(today), "gain": round(gain, 5)})
        diffs.append(gain)
    if not diffs:
        return {"days": 0}
    rng = np.random.default_rng(7)
    boots = sorted(float(np.mean(rng.choice(diffs, len(diffs)))) for _ in range(2000))
    return {"days": len(diffs), "mean_daily_gain": round(float(np.mean(diffs)), 5),
            "low_95": round(boots[50], 5), "high_95": round(boots[1949], 5),
            "days_better": sum(d > 0 for d in diffs), "per_day": per_day}


LEADS = (("24h", 24 * 60), ("12h", 12 * 60), ("6h", 6 * 60), ("2h", 120), ("60m", 60), ("40m", 40))


def lead_time_study(root, rows_raw):
    """Does a later lock help? Market-only accuracy with the odds known 24h ... 40m before kickoff,
    on the very same games (only games priced at every one of those times)."""
    by_lead = {k: [] for k, _ in LEADS}
    games = 0
    for r in rows_raw:
        if r["source"] != "live":
            continue
        quotes = V.load_quotes(root, r["fixture_id"])
        kickoff = V.utc(r["kickoff_utc"])
        vals = {}
        for name, minutes in LEADS:
            dist = V.market_distribution(quotes, cutoff=kickoff - timedelta(minutes=minutes), kickoff=kickoff)
            if dist is None or len(dist["bookmakers"]) < C.MIN_BOOKS:
                break
            g = M.to_matrix(dist["probs"])
            a = (min(r["actual"][0], M.G - 1), min(r["actual"][1], M.G - 1))
            vals[name] = (math.log(max(float(g[a]), 1e-12)), dist["newest_observed_utc"])
        if len(vals) == len(LEADS) and len({v[1] for v in vals.values()}) > 1:
            games += 1
            for k, (lp, _) in vals.items():
                by_lead[k].append(lp)
    if not games:
        return {"games": 0, "note": "no game had fresh prices at every lead time"}
    base = by_lead["24h"]
    return {"games": games, "note": "games whose prices changed between 24h and 40m before kickoff",
            "mean_log_prob": {k: round(float(np.mean(v)), 5) for k, v in by_lead.items()},
            "gain_vs_24h": {k: round(float(np.mean(np.array(v) - np.array(base))), 5) for k, v in by_lead.items()}}


def version_audit(root):
    """Every version's genuine pre-kickoff exact five-double record (locked before kickoff, verified)."""
    from five_double_accuracy import wilson
    base = Path(root)
    status = S._read(base / V.OUT_NAME / "status.json", {}) or {}
    rows = []

    def add(name, rec, note=""):
        if isinstance(rec, dict) and rec.get("verified_sets") is not None:
            n, h = int(rec["verified_sets"]), int(rec.get("hits") or 0)
            rows.append({"version": name, "verified": n, "hits": h,
                         "hit_rate": round(h / n, 3) if n else None, "wilson_95": wilson(h, n),
                         "model_expected_hits": round(rec.get("expected_hits_from_model") or 0, 2) or None,
                         "note": note})
    add("V47 pro five (sets)", status.get("record"))
    add("Official daily pair (V48, big games from 11 Dec)", (status.get("pair_record") or {}).get("five"))
    add("V49 challenger", (status.get("v49_record") or {}).get("five"))
    for k, label in (("big", "V50 big-game double"), ("strong", "V50 strong-team double"),
                     ("cl_pro", "V50 Champions League Pro")):
        add(label, ((status.get("v50_record") or {}).get(k) or {}).get("five"))
    v51 = (S._read(S.base(root) / "status.json", {}) or {}).get("record") or {}
    add("V51 full evidence", v51.get("five"))
    matched = S._read(base / "accuracy_diagnosis" / "v8_v25_matched.json", {}) or {}
    for k, label in (("v8", "V8 (original)"), ("v25", "V25")):
        if isinstance(matched.get(k), dict) and matched.get("verified_matched_pairs"):
            add(label, {"verified_sets": matched["verified_matched_pairs"],
                        "hits": matched[k].get("five_double_hits", 0)}, "matched pairs")
    v45 = S._read(base / "v45_daily_selection" / "status.json", {}) or {}
    if v45.get("verified_pairs") is not None:
        add("V45 daily selection", {"verified_sets": v45["verified_pairs"], "hits": v45.get("hits", 0)})
    ex = status.get("exact70_record") or {}
    add("V47 Exact70 (many lines, a different bet)", ex, "not comparable: covers far more scorelines")
    return rows


def fit_and_test(root, rows_raw):
    days = sorted({r["day"] for r in rows_raw})
    if len(days) < 4:
        return {"status": "not_enough_days", "days": len(days)}
    split = days[int(len(days) * TRAIN_SHARE)]
    results, built = {}, {}
    for hl in M.HALF_LIVES:
        built[hl] = build(root, rows_raw, hl)
        train = [r for r in built[hl] if r["day"] < split]
        results[hl] = M.fit(train)
    best_hl = max(M.HALF_LIVES, key=lambda hl: (results[hl].get("mean_log_prob") or -99)
                  - (results[hl].get("market_mean_log_prob") or 0))
    rows = built[best_hl]
    train = [r for r in rows if r["day"] < split]
    test = [r for r in rows if r["day"] >= split]
    # Live weights only for sources fitted on the training days that also helped on
    # the later test days (a source seen mostly on recent days waits for more data).
    groups, steps = M.validated_groups(train, test)
    names = [n for g in groups for n in M.GROUPS[g]]
    fitted = M.fit(train, active=names)
    final = M.fit(rows, active=names)
    counts = {c: sum(r["comps"][c] is not None for r in rows) for c in M.COMPONENTS}
    for group, flag in M.GROUP_FLAGS.items():
        counts[group] = sum(bool(r["feats"].get(flag)) for r in rows)
    test_days = sorted({r["day"] for r in test})
    return {"status": "ok", "games_with_extra_sources": len(rows), "big_games": sum(r["big"] for r in rows),
            "days": len(days), "train_days": f"{days[0]} to {days[days.index(split) - 1]}",
            "test_days": f"{split} to {days[-1]}", "source_counts": counts,
            "half_life_days": best_hl, "validated_sources": groups, "validation_steps": steps,
            "half_life_check": {hl: round((results[hl].get("mean_log_prob") or 0)
                                          - (results[hl].get("market_mean_log_prob") or 0), 5)
                                for hl in M.HALF_LIVES},
            "train_fit": fitted, "test_gain_vs_market": M.paired_gain(test, fitted["params"]),
            "test_gain_big_games": M.paired_gain([r for r in test if r["big"]], fitted["params"]),
            "test_daily_pick": daily_pick(test, fitted["params"]),
            "test_daily_pick_worldwide": daily_pick(test, fitted["params"], universe="all"),
            "test_scoring": scoring(test, fitted["params"]),
            "test_by_competition": by_competition(test, fitted["params"]),
            "walk_forward": walk_forward(rows, names, test_days),
            "ablation": _ablation(train, test, groups),
            "final_fit": final, "fitted_through_day": days[-1],
            "_rows": rows, "_names": names}


def _ablation(train, test, groups):
    try:
        return M.ablation(train, test, groups)
    except Exception as exc:  # noqa: BLE001  a report section never stops the weights
        return {"error": type(exc).__name__, "detail": str(exc)[:200]}


# --------------------------------------------------------------- re-check of earlier predictions

PAIR_FOLDERS = (("sets", "V47 pro five"), ("pair_sets", "Official daily pair"), ("custom_sets", "Owner's own pair"),
                ("v49_sets", "V49 challenger"), ("v50_big_sets", "V50 big games"),
                ("v50_strong_sets", "V50 strong teams"), ("v50_cl_pro_sets", "V50 Champions League Pro"))
RECHECK_NOTE = ("Re-run after the matches with the newest model: odds and team history only from before "
                "each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted "
                "in the live hit rates.")


def _label(cell):
    return f"{cell[0]}-{cell[1]}"


def _earlier_predictions(root):
    """Every saved pre-kickoff prediction: pairs per folder, single games with their top score."""
    base = Path(root) / V.OUT_NAME
    pairs, games = [], {}
    for folder, name in PAIR_FOLDERS:
        for path in sorted((base / folder).glob("*.json")):
            rec = S._read(path) or {}
            legs = rec.get("fixtures") or []
            five = (rec.get("five") or {}).get("lines") or rec.get("five_doubles") or []
            if len(legs) == 2:
                pairs.append({"source": name, "folder": folder, "day": path.stem, "legs": legs,
                              "five": [(x["score1"], x["score2"]) for x in five if "score1" in x][:5],
                              "ten": [(x["score1"], x["score2"]) for x in (rec.get("ten") or {}).get("lines") or []
                                      if "score1" in x][:10]})
    for folder in ("v50_match_sets", "v50_board_sets", "v50_big_sets", "v50_strong_sets", "pair_sets", "sets"):
        for path in sorted((base / folder).glob("*.json")):
            rec = S._read(path) or {}
            for leg in rec.get("fixtures") or []:
                pred = leg.get("v50_prediction") or {}
                top = (pred.get("top_scores") or leg.get("top_scores") or [{}])[0].get("score")
                fid = str(leg.get("fixture_id"))
                if top and (fid not in games or folder == "v50_match_sets"):
                    games[fid] = {"original_top": top, "original_from": folder, "home_team": leg.get("home_team"),
                                  "away_team": leg.get("away_team")}
    return pairs, games


def _day_params(train_rows, names, days):
    """Weights as they could have been known on each day: fitted on earlier days only."""
    out = {}
    for day in days:
        train = [r for r in train_rows if r["day"] < day]
        if len(train) < M.MIN_ROWS:
            out[day] = ({}, "market_only_not_enough_earlier_games")
        else:
            out[day] = (M.fit(train, active=[n for n in names if n in set(M.active_params(train))])["params"],
                        "fitted_on_earlier_days")
    return out


def recheck(root, rows_raw, train_rows, half_life, names):
    pairs, games = _earlier_predictions(root)
    targets = {g for g in games} | {str(l["fixture_id"]) for p in pairs for l in p["legs"]}
    weights = {"params": {q: 0.0 for q in M.PARAMS}, "half_life": half_life}
    rows = {}
    for r in rows_raw:
        if str(r["fixture_id"]) not in targets and not r["big"]:
            continue
        kickoff = V.utc(r["kickoff_utc"])
        fixture = _fixture(r)
        try:
            market = M.to_matrix(C.smooth(r["probs"]))
            ev = S.evidence(root, fixture, kickoff - LOCK_BEFORE, league_id=r["league_id"], backfilled=True)
            comps, info = F.components(root, market, ev, fixture, kickoff - LOCK_BEFORE, weights["half_life"])
        except V.BAD:
            continue
        rows[str(r["fixture_id"])] = {**r, "market": market, "comps": comps, "feats": F.feats_of(ev, fixture),
                                      "core": comps.get("history") is not None and comps.get("venue") is not None}
    params = _day_params(train_rows, names, sorted({r["day"] for r in rows.values()}))
    grids = {fid: _grid(r, params[r["day"]][0]) for fid, r in rows.items()}

    def top(fid, n):
        g = grids[fid]
        return [_label(c) for _, c in sorted(((float(g[h, a]), (h, a)) for h in range(M.G) for a in range(M.G)),
                                             reverse=True)[:n]]

    def real(fid):
        return _label(rows[fid]["actual"])

    game_rows = []
    for fid, g in sorted(games.items()):
        if fid not in rows:
            continue
        r, mk = rows[fid], rows[fid]["market"]
        market_top = _label(max(((h, a) for h in range(M.G) for a in range(M.G)), key=lambda c: float(mk[c])))
        h, d, a = M.outcome(grids[fid])
        game_rows.append({"fixture_id": fid, "day": r["day"], "home_team": g["home_team"], "away_team": g["away_team"],
                          "actual": real(fid), "original_top": g["original_top"], "original_from": g["original_from"],
                          "v51_top": top(fid, 1)[0], "v51_seven": top(fid, 7), "market_top": market_top,
                          "v51_home_draw_away": [round(h, 4), round(d, 4), round(a, 4)],
                          "weights": params[r["day"]][1]})
    for g in game_rows:
        g["original_hit"], g["v51_hit"] = g["original_top"] == g["actual"], g["v51_top"] == g["actual"]
        g["v51_seven_hit"] = g["actual"] in g["v51_seven"]

    def lines_for(a, b):
        first, second = sorted((a, b), key=lambda f: (rows[f]["kickoff_utc"], f))
        lines, _ = V.optimal_five(M.to_probs(grids[first]), M.to_probs(grids[second]), k=10)
        return first, second, lines

    pair_rows = []
    for p in pairs:
        fa, fb = (str(l["fixture_id"]) for l in p["legs"])
        if fa not in rows or fb not in rows:
            continue
        first, second, lines = lines_for(fa, fb)
        actual = (real(first), real(second))
        joint = [(x["score1"], x["score2"]) for x in lines]
        orig_actual = tuple(real(str(l["fixture_id"])) for l in p["legs"])
        names_of = {str(l["fixture_id"]): f"{l.get('home_team')} v {l.get('away_team')}" for l in p["legs"]}
        pair_rows.append({"source": p["source"], "day": p["day"], "teams": [names_of[first], names_of[second]],
                          "actual": list(actual), "original_five_hit": orig_actual in p["five"] if p["five"] else None,
                          "original_ten_hit": orig_actual in p["ten"] if p["ten"] else None,
                          "v51_five": [f"{x} & {y}" for x, y in joint[:5]],
                          "v51_ten": [f"{x} & {y}" for x, y in joint[:10]],
                          "v51_five_hit": actual in joint[:5], "v51_ten_hit": actual in joint[:10],
                          "v51_five_chance": round(sum(x["joint_probability"] for x in lines[:5]), 4),
                          "weights": params[rows[first]["day"]][1]})

    # V51's own picks on every past day (big games, the live rules): the double and the one-game seven.
    names_by_fid = {fid: (g["home_team"], g["away_team"]) for fid, g in games.items()}
    archived = {}
    for path in sorted((Path(root) / V.OUT_NAME / "archive" / "results").glob("*.json")):
        archived.update((S._read(path) or {}).get("fixtures") or {})
    finals = V._results(Path(root))
    for fid in rows:
        if fid not in names_by_fid:
            res = (S._read(Path(root) / V.OUT_NAME / "results" / f"{fid}.json") or archived.get(fid)
                   or finals.get(("API-Football", fid)) or {})
            if res.get("home_team") and res.get("away_team"):
                names_by_fid[fid] = (res["home_team"], res["away_team"])
    own_double, own_single = [], []
    by_day = defaultdict(list)
    for fid, r in rows.items():
        if r["big"] and r["core"] and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]):
            by_day[r["day"]].append(fid)
    for day, fids in sorted(by_day.items()):
        best = None
        for i in range(len(fids)):
            for j in range(i + 1, len(fids)):
                if len(set(rows[fids[i]]["teams"]) | set(rows[fids[j]]["teams"])) < 4:
                    continue
                first, second, lines = lines_for(fids[i], fids[j])
                cov = sum(x["joint_probability"] for x in lines[:5])
                if best is None or cov > best[0]:
                    best = (cov, first, second, lines)
        if best:
            cov, first, second, lines = best
            joint = [(x["score1"], x["score2"]) for x in lines]
            actual = (real(first), real(second))
            own_double.append({"day": day, "fixture_ids": [first, second],
                               "teams": [" v ".join(names_by_fid.get(f) or ("?", "?")) for f in (first, second)],
                               "actual": list(actual), "v51_five": [f"{x} & {y}" for x, y in joint[:5]],
                               "v51_ten": [f"{x} & {y}" for x, y in joint[:10]],
                               "five_hit": actual in joint[:5], "ten_hit": actual in joint[:10],
                               "five_chance": round(cov, 4), "weights": params[day][1]})
        ranked = sorted(fids, key=lambda f: (-sum(sorted(M.to_probs(grids[f]).values(), reverse=True)[:7]), f))
        if ranked:
            f = ranked[0]
            seven = top(f, 7)
            own_single.append({"day": day, "fixture_id": f, "teams": " v ".join(names_by_fid.get(f) or ("?", "?")),
                               "actual": real(f), "v51_seven": seven, "hit": real(f) in seven,
                               "chance": round(sum(sorted(M.to_probs(grids[f]).values(), reverse=True)[:7]), 4),
                               "weights": params[day][1]})

    def rate(items, key):
        done = [x[key] for x in items if isinstance(x.get(key), bool)]
        return {"n": len(done), "hits": sum(done)}

    return {"note": RECHECK_NOTE, "half_life": half_life, "sources_with_weight": names,
            "games": game_rows, "pairs": pair_rows, "own_double": own_double, "own_single": own_single,
            "summary": {
                "games": {"original_top": rate(game_rows, "original_hit"), "v51_top": rate(game_rows, "v51_hit"),
                          "v51_seven": rate(game_rows, "v51_seven_hit"),
                          "market_top": {"n": len(game_rows),
                                         "hits": sum(g["market_top"] == g["actual"] for g in game_rows)}},
                "same_pairs": {"original_five": rate(pair_rows, "original_five_hit"),
                               "v51_five": rate(pair_rows, "v51_five_hit"),
                               "original_ten": rate(pair_rows, "original_ten_hit"),
                               "v51_ten": rate(pair_rows, "v51_ten_hit")},
                "own_double": {"five": rate(own_double, "five_hit"), "ten": rate(own_double, "ten_hit"),
                               "expected_five": round(sum(x["five_chance"] for x in own_double), 2)},
                "own_single": {**rate(own_single, "hit"),
                               "expected": round(sum(x["chance"] for x in own_single), 2)}}}


def report_md(rec):
    t = rec.get("test") or {}
    L = ["# V51 full-evidence research (generated)", "",
         f"Written {rec['written_at_utc']}. Settled games looked at: {rec['settled_games']} "
         f"({rec['settled_big_games']} big games). Historical research and held-out tests below are NOT "
         "genuine predictions; only picks locked before kickoff (section 1) are.", ""]
    L += ["## 1. Genuine pre-kickoff exact five-double records, every version", "",
          "| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for v in rec.get("version_audit") or []:
        lo, hi = (v.get("wilson_95") or [None, None])[:2]
        rng = f"{lo:.0%}-{hi:.0%}" if lo is not None else ""
        rate = f"{v['hit_rate']:.0%}" if v.get("hit_rate") is not None else ""
        L.append(f"| {v['version']} | {v['verified']} | {v['hits']} | {rate} | {rng} | "
                 f"{v.get('model_expected_hits') or ''} | {v.get('note', '')} |")
    L.append("")
    if t.get("status") != "ok":
        return "\n".join(L + [f"Not enough data yet: {t.get('status')} ({t.get('days')} days).", ""]) + "\n"
    params, steps = t["final_fit"]["params"], t.get("validation_steps") or {}
    L += ["## 2. Sources, weights and the later-days test", "",
          f"Games with at least one extra source: {t['games_with_extra_sources']} (big games {t['big_games']}). "
          f"Training days {t['train_days']}, test days {t['test_days']}; history half-life {t['half_life_days']} days. "
          "A source keeps weight only if it was fitted on the training days and made the test days' real "
          "scores more likely.", "", "| Source | Settled games with it | Weight / coefficients now | Later-days test |",
          "| --- | --- | --- | --- |"]
    for group, names in M.GROUPS.items():
        n = t["source_counts"].get(group, t["games_with_extra_sources"])
        L.append(f"| {group} | {n} | {' / '.join(f'{params[x]:.3f}' for x in names)} | "
                 f"{(steps.get(group) or {}).get('status', '')} |")
    gain, big = t.get("test_gain_vs_market") or {}, t.get("test_gain_big_games") or {}
    L += ["", f"Test-day gain in log probability of the real score over the market alone: {gain.get('mean')} "
          f"(95% range {gain.get('low_95')} to {gain.get('high_95')}, {gain.get('n')} games); big games only: "
          f"{big.get('mean')} ({big.get('low_95')} to {big.get('high_95')}, {big.get('n')} games).", ""]
    sc = t.get("test_scoring") or {}
    if sc:
        L += ["## 3. Scoring rules on the test days (lower is better)", "",
              "| | Log loss | Brier (all scores) | RPS home/draw/away |", "| --- | --- | --- | --- |"]
        for k in ("market", "v51"):
            L.append(f"| {k} | {sc[k]['log_loss']} | {sc[k]['brier']} | {sc[k]['rps_1x2']} |")
        L += ["", "Most likely score: predicted chance against how often it happened (V51).", "",
              "| Predicted | Games | Predicted avg | Happened |", "| --- | --- | --- | --- |"]
        for b in sc["v51"]["top_score_calibration"]:
            L.append(f"| {b['bin']} | {b['games']} | {b['predicted']:.1%} | {b['happened']:.1%} |")
        L.append("")
    wf = t.get("walk_forward") or {}
    if wf.get("days"):
        L += ["## 4. Walk-forward (fit on all earlier days, score the next day)", "",
              f"{wf['days']} days: mean daily gain {wf['mean_daily_gain']} (95% range {wf['low_95']} to "
              f"{wf['high_95']}); better than the market on {wf['days_better']} of {wf['days']} days.", ""]
    ab = t.get("ablation") or {}
    if ab.get("alone_vs_market"):
        L += ["## 4b. Each source on its own and inside the selected set (v5 ablation)", "",
              "Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; "
              "p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected "
              "p below 0.05.", "",
              "| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |",
              "| --- | --- | --- | --- | --- | --- |"]
        drop = ab.get("contribution_in_selected_set") or {}
        for g, v in ab["alone_vs_market"].items():
            d = drop.get(g)
            dtext = f"{d['mean']} ({d['low_95']} to {d['high_95']})" if d else ""
            if v.get("status") != "tested":
                L.append(f"| {g} | too few training games ({v.get('training_games')}) | | | | {dtext} |")
            else:
                L.append(f"| {g} | {v['mean']} | {v['low_95']} to {v['high_95']} | {v.get('p_holm')} | "
                         f"{'yes' if v.get('meaningful') else 'no'} | {dtext} |")
        L.append("")
    comp = t.get("test_by_competition") or {}
    if comp:
        L += ["## 5. By competition (test days, gain over the market)", "", "| Group | Games | Gain | 95% range |",
              "| --- | --- | --- | --- |"]
        for k, g in comp.items():
            L.append(f"| {k} | {g['n']} | {g['mean']} | {g['low_95']} to {g['high_95']} |")
        L.append("")
    lt = rec.get("lead_time") or {}
    L += ["## 6. Does a later lock help? (market odds only, same games)", ""]
    if lt.get("games"):
        L += [f"{lt['games']} games ({lt['note']}).", "", "| Odds known | Mean log prob of real score | vs 24h |",
              "| --- | --- | --- |"]
        for k, _ in LEADS:
            L.append(f"| {k} before | {lt['mean_log_prob'][k]} | {lt['gain_vs_24h'][k]:+} |")
    else:
        L.append(str(lt.get("note") or lt.get("error") or "not available"))
    L.append("")
    for key, label in (("test_daily_pick", "big games (official rule)"), ("test_daily_pick_worldwide", "every league")):
        pick = t.get(key) or {}
        L.append(f"One double a day, {label}, test days ({pick.get('days', 0)}): V51 five won "
                 f"{pick.get('v51', {}).get('five')} (ten {pick.get('v51', {}).get('ten')}), market alone five "
                 f"{pick.get('market', {}).get('five')} (ten {pick.get('market', {}).get('ten')}); expected five "
                 f"wins by the model {pick.get('v51', {}).get('expected_five')}.")
    L += ["", "Overlapping pairs are never counted twice: one pick per day.", ""]
    rc = rec.get("recheck") or {}
    L += ["## 7. Re-check: the newest model on games and doubles already predicted", ""]
    if rc.get("summary"):
        sm = rc["summary"]
        g, sp, od, os_ = sm["games"], sm["same_pairs"], sm["own_double"], sm["own_single"]
        L += [rc["note"], "",
              "| What | Settled | Earlier prediction won | Newest model won |", "| --- | --- | --- | --- |",
              f"| Exact score, most likely score of each game | {g['v51_top']['n']} | {g['original_top']['hits']} "
              f"| {g['v51_top']['hits']} (market alone {g['market_top']['hits']}) |",
              f"| Exact score, game in its seven most likely scores | {g['v51_seven']['n']} | | {g['v51_seven']['hits']} |",
              f"| Exact five, the very same pairs | {sp['v51_five']['n']} | {sp['original_five']['hits']} "
              f"| {sp['v51_five']['hits']} |",
              f"| Exact ten, the very same pairs | {sp['v51_ten']['n']} | {sp['original_ten']['hits']} "
              f"| {sp['v51_ten']['hits']} |",
              f"| Its own big-game double each day, five | {od['five']['n']} | | {od['five']['hits']} "
              f"(model expected {od['expected_five']}) |",
              f"| Its own big-game double each day, ten | {od['ten']['n']} | | {od['ten']['hits']} |",
              f"| Its own one-game seven scores each day | {os_['n']} | | {os_['hits']} (model expected {os_['expected']}) |",
              ""]
    else:
        L += [str(rc.get("error") or "not available"), ""]
    return "\n".join(L) + "\n"


def main():
    env = os.environ
    root = V.ROOT
    now = datetime.now(timezone.utc)
    rows = settled(root)
    report = {"big_games": 0, "leagues": 0, "new_lists": 0, "new_parts": 0, "errors": []}
    if env.get("API_FOOTBALL_KEY") and str(env.get("V51_BACKFILL", "")).lower() != "false":
        ledger = S.Ledger(root, now, "research", S.limits("research", env))
        ledger.autosave = True
        api = S.ApiFootball(env.get("API_FOOTBALL_KEY"), ledger, min_interval=REQUEST_GAP)
        backfill(root, rows, now, api, report)
        ledger.save()
        report["requests"] = ledger.summary()
        # v5: provider xG for the settled games, on its own budget (V51_STATS_REQUESTS).
        stats_ledger = S.Ledger(root, now, "stats", S.limits("stats", env))
        stats_ledger.autosave = True
        stats_api = S.ApiFootball(env.get("API_FOOTBALL_KEY"), stats_ledger, min_interval=REQUEST_GAP)
        try:
            statistics_backfill(root, rows, now, stats_api, report)
        except Exception as exc:  # noqa: BLE001  a back-fill fault never stops the weights
            report["errors"].append({"step": "statistics_backfill", "type": type(exc).__name__})
        stats_ledger.save()
        report["statistics_backfill"]["requests_ledger"] = stats_ledger.summary()
    test = fit_and_test(root, rows)
    rec = {"version": F.VERSION, "written_at_utc": now.isoformat(), "settled_games": len(rows),
           "settled_big_games": sum(r["big"] for r in rows), "backfill": report, "test": test}
    train_rows, names = test.pop("_rows", []), test.pop("_names", [])
    if test.get("status") == "ok":
        try:
            full = recheck(root, rows, train_rows, test["half_life_days"], names)
            full["written_at_utc"] = now.isoformat()
            S._write(S.base(root) / "recheck.json", json.loads(json.dumps(full, default=str)))
            rec["recheck"] = {k: full[k] for k in ("note", "summary")}
        except Exception as exc:  # noqa: BLE001  a report section never stops the weights
            rec["recheck"] = {"error": type(exc).__name__, "detail": str(exc)[:300]}
    try:
        import v51_score_research as SR
        cal = SR.calibration_report(rows, lambda r: M.to_matrix(C.smooth(r["probs"])))
        S._write(S.base(root) / "score_calibration.json", json.loads(json.dumps(
            {"written_at_utc": now.isoformat(), "grid": "V51 market base (V49-smoothed)", **cal}, default=str)))
        rec["score_calibration"] = {k: cal[k] for k in ("games", "rank")}
    except Exception as exc:  # noqa: BLE001
        rec["score_calibration"] = {"error": type(exc).__name__, "detail": str(exc)[:200]}
    if str(os.environ.get("V51_SCORE_RESEARCH", "true")).lower() != "false":
        try:
            import v51_score_research as SR
            score = SR.run_all(root)
            S._write(S.base(root) / "score_research.json", json.loads(json.dumps(score, default=str)))
            (S.base(root) / "SCORE_RESEARCH.md").write_text(SR.report_md(score), encoding="utf-8")
            rec["score_research"] = "written"
        except Exception as exc:  # noqa: BLE001  a report section never stops the weights
            rec["score_research"] = {"error": type(exc).__name__, "detail": str(exc)[:200]}
    for key, fn in (("lead_time", lambda: lead_time_study(root, rows)), ("version_audit", lambda: version_audit(root))):
        try:
            rec[key] = fn()
        except Exception as exc:  # noqa: BLE001  a report section never stops the weights
            rec[key] = {"error": type(exc).__name__}
    out = S.base(root)
    S._write(out / "research.json", json.loads(json.dumps(rec, default=str)))
    (out / "REPORT.md").write_text(report_md(rec), encoding="utf-8")
    if test.get("status") == "ok":
        final = test["final_fit"]
        weights = {"version": F.VERSION, "fitted_at_utc": now.isoformat(),
                   "fitted_through_day": test["fitted_through_day"],
                   "params": final["params"], "active": final["active"], "n": final["n"],
                   "validated_sources": test["validated_sources"],
                   "half_life": test["half_life_days"],
                   "test_gain_vs_market": test["test_gain_vs_market"]}
        S._write(out / "weights.json", weights)
        # Write-once history, so a pick uses the weights in force at its decision cutoff
        # (v51_full_evidence.load_weights(as_of=...)), never ones fitted after it.
        V._once(out / "weights_history" / f"{S._stamp(now)}.json", weights)
    print(json.dumps({"settled": len(rows), "backfill": {k: v for k, v in report.items() if k != "errors"},
                      "test": {k: test.get(k) for k in ("status", "games_with_extra_sources", "half_life_days",
                                                        "test_gain_vs_market", "test_daily_pick")}},
                     default=str)[:4000])


if __name__ == "__main__":
    main()
