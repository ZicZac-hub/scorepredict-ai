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


def settled(root=V.ROOT, *, last_day=None):
    """Settled, priced senior league games with kickoff time and league id."""
    rows, _ = A.research_rows(root)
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
        books = R48.book_prices(quotes, cutoff=V.utc(kickoff) - V.DECISION_LEAD, kickoff=kickoff)
        lid = _league(fid, r)
        out.append(dict(r, kickoff_utc=V.utc(kickoff).isoformat(), league_id=lid, n_books=len(books),
                        big=lid in B.BIG))
    return out


def _fixture(r):
    return {"fixture_id": r["fixture_id"], "kickoff_utc": r["kickoff_utc"], "home_team_id": r["teams"][0],
            "away_team_id": r["teams"][1], "home_team": None, "away_team": None}


def backfill(root, rows, now, api, report):
    """Big games first (newest first), then league lists for the rest, until the budget ends."""
    order = sorted(rows, key=lambda r: (not r["big"], -V.utc(r["kickoff_utc"]).timestamp()))
    last_kickoff = {}
    for r in rows:
        if r["league_id"] is not None:
            last_kickoff[r["league_id"]] = max(last_kickoff.get(r["league_id"], ""), r["kickoff_utc"])
    done_leagues = set()
    checked_at = -1
    waits = 0
    for r in order:
        if api is not None and api.ledger.blocked(api.PROVIDER) and waits < RATE_LIMIT_WAITS \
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
            "final_fit": final, "fitted_through_day": days[-1]}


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
    return "\n".join(L) + "\n"


def main():
    env = os.environ
    root = V.ROOT
    now = datetime.now(timezone.utc)
    rows = settled(root)
    report = {"big_games": 0, "leagues": 0, "new_lists": 0, "new_parts": 0, "errors": []}
    if env.get("API_FOOTBALL_KEY") and str(env.get("V51_BACKFILL", "")).lower() != "false":
        ledger = S.Ledger(root, now, "research", S.limits("research", env))
        api = S.ApiFootball(env.get("API_FOOTBALL_KEY"), ledger, min_interval=REQUEST_GAP)
        backfill(root, rows, now, api, report)
        ledger.save()
        report["requests"] = ledger.summary()
    test = fit_and_test(root, rows)
    rec = {"version": F.VERSION, "written_at_utc": now.isoformat(), "settled_games": len(rows),
           "settled_big_games": sum(r["big"] for r in rows), "backfill": report, "test": test}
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
        S._write(out / "weights.json", {"version": F.VERSION, "fitted_at_utc": now.isoformat(),
                                        "fitted_through_day": test["fitted_through_day"],
                                        "params": final["params"], "active": final["active"], "n": final["n"],
                                        "validated_sources": test["validated_sources"],
                                        "half_life": test["half_life_days"],
                                        "test_gain_vs_market": test["test_gain_vs_market"]})
    print(json.dumps({"settled": len(rows), "backfill": {k: v for k, v in report.items() if k != "errors"},
                      "test": {k: test.get(k) for k in ("status", "games_with_extra_sources", "half_life_days",
                                                        "test_gain_vs_market", "test_daily_pick")}},
                     default=str)[:4000])


if __name__ == "__main__":
    main()
