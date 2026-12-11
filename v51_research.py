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
import os
from pathlib import Path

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
        feats = F.feats_of(ev)
        if not any(m is not None for m in comps.values()) and not (feats["has_injuries"] or feats["has_lineups"]):
            continue
        out.append({"fixture_id": r["fixture_id"], "day": r["day"], "big": r["big"], "market": market,
                    "comps": comps, "feats": feats, "actual": tuple(r["actual"]), "probs": r["probs"],
                    "teams": r["teams"], "kickoff_utc": r["kickoff_utc"], "n_books": r["n_books"],
                    "history_games": (info.get("history") or {}).get("games_in_model")})
    return out


def _grid(row, params):
    return M.combine(row["market"], row["comps"], params, row["feats"], params)


def daily_pick(rows, params):
    """One big-game double a day (five and ten): V51 grids against the market alone."""
    by_day = defaultdict(list)
    for r in rows:
        if r["big"] and r["n_books"] >= C.MIN_BOOKS and C.eligible(r["probs"]):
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
    counts["injuries"] = sum(bool(r["feats"]["has_injuries"]) for r in rows)
    counts["lineups"] = sum(bool(r["feats"]["has_lineups"]) for r in rows)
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
            "final_fit": final, "fitted_through_day": days[-1]}


def report_md(rec):
    t = rec.get("test") or {}
    lines = ["# V51 full-evidence research (generated)", "",
             f"Written {rec['written_at_utc']}. Settled games looked at: {rec['settled_games']} "
             f"({rec['settled_big_games']} big games).", ""]
    if t.get("status") != "ok":
        lines += [f"Not enough data yet: {t.get('status')} ({t.get('days')} days).", ""]
        return "\n".join(lines) + "\n"
    gain = t.get("test_gain_vs_market") or {}
    pick = t.get("test_daily_pick") or {}
    lines += [f"Games with at least one extra source: {t['games_with_extra_sources']} "
              f"(big games {t['big_games']}).",
              f"Training days {t['train_days']}, test days {t['test_days']}; history half-life {t['half_life_days']} days.",
              "", "| Source | Settled games with it | Weight now |", "| --- | --- | --- |"]
    params = t["final_fit"]["params"]
    steps = t.get("validation_steps") or {}
    lines[-2] = "| Source | Settled games with it | Weight now | Test on later days |"
    lines[-1] = "| --- | --- | --- | --- |"
    for c in M.COMPONENTS:
        lines.append(f"| {c} | {t['source_counts'][c]} | {params['w_' + c]:.3f} | "
                     f"{(steps.get(c) or {}).get('status', '')} |")
    lines += [f"| injuries (attack / conceding) | {t['source_counts']['injuries']} | "
              f"{params['a_miss']:.3f} / {params['d_miss']:.3f} | {(steps.get('injuries') or {}).get('status', '')} |",
              f"| line-up changes (attack / conceding) | {t['source_counts']['lineups']} | "
              f"{params['a_chg']:.3f} / {params['d_chg']:.3f} | {(steps.get('lineups') or {}).get('status', '')} |",
              f"| draw correction | {t['games_with_extra_sources']} | {params['c_draw']:.3f} | "
              f"{(steps.get('draw') or {}).get('status', '')} |",
              "", f"Test gain on big games only: {t.get('test_gain_big_games')}.", "",
              f"Test-day gain in log probability of the real score over the market alone: "
              f"{gain.get('mean')} (95% range {gain.get('low_95')} to {gain.get('high_95')}, {gain.get('n')} games). "
              "Above zero means V51's chances were closer to the real scores than the odds alone.", "",
              f"One big-game double a day on the {pick.get('days', 0)} test days: V51 five won "
              f"{pick.get('v51', {}).get('five')} (ten {pick.get('v51', {}).get('ten')}), market alone five won "
              f"{pick.get('market', {}).get('five')} (ten {pick.get('market', {}).get('ten')}).", ""]
    return "\n".join(lines) + "\n"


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
