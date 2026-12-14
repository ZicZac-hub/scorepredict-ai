"""V48 money check: what the daily picks actually pay at real bookmaker prices.

Research only. Reads the same settled, no-look-ahead fixtures as the V47
archive validation (prices last updated at least 20 minutes before kickoff)
and asks the question a professional bettor asks first: not "how often does
it hit?" but "how much comes back for every 1 staked?".

Run: ``python v48_value_research.py`` (writes
``data/v47_pro_five/value_research.json``; never touches the frozen picks).
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import random
import statistics

import v47_archive as A
import v47_pro_five as V
import v48_bookmaker_challenger as challenger
import v48_money as M
from five_double_accuracy import wilson
from v48_score_diagnostics import coverage_frontier, score_attribution

ROOT = Path("data")
OUT = "value_research.json"
TOP_SCORES = 6


# Same price filters as the live money check (one source of truth).
book_prices = M.book_prices
double_prices = M.double_prices


# ------------------------------------------------------------------ data

def load(root=ROOT):
    """Research rows plus each fixture's bookmaker price lists at the lock."""
    rows, counts = A.research_rows(root)
    base = A._dir(root)
    archived = {}
    for path in sorted((base / "odds").glob("*.json")):
        archived.update(((A._read(path, {}) or {}).get("fixtures") or {}))
    kept = []
    for r in rows:
        fid = r["fixture_id"]
        if r["source"] == "live":
            quotes = V.load_quotes(root, fid)
        else:
            quotes = A._archive_quotes(fid, archived[fid])
        kickoff = None
        for q in quotes:
            kickoff = q.get("kickoff_utc")
            if kickoff:
                break
        if not kickoff:
            continue
        books = book_prices(quotes, cutoff=V.utc(kickoff) - V.DECISION_LEAD, kickoff=kickoff,
                            publication_only=r["source"] == "archive")
        if len(books) >= 3:
            kept.append(dict(r, books=books))
    return kept, counts


# ------------------------------------------------------------------ helpers

def _ci(values, *, reps=2000, seed=11):
    """Mean and 95% bootstrap interval (resampling the given units)."""
    if not values:
        return None
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return {"mean": round(sum(values) / n, 4), "low": round(means[int(0.025 * reps)], 4),
            "high": round(means[int(0.975 * reps) - 1], 4), "n": n}


def _pairs_of_day(items, k=5, top=30, lines=None):
    """The ``top`` same-day pairs ranked by the chance of their k best lines.

    Ranking is vectorised (as in the archive validation) so days with
    hundreds of games stay fast; lines are built only for the kept pairs.
    """
    import numpy as np
    if len(items) < 2:
        return []
    width = max(len(r["topk"]) for r in items)
    p = np.array([sorted(r["topk"].values(), reverse=True) + [0.0] * (width - len(r["topk"])) for r in items])
    rank = np.full(len(items), -1)
    i, j = A._pair_index(items)
    if not len(i):
        return []
    coverage, _ = A._best_five(p, rank, i, j, k)
    order = np.argsort(-coverage, kind="stable")[:top]
    out = []
    for n in order.tolist():
        a, b = int(i[n]), int(j[n])
        cov = float(coverage[n])
        found, _ = V.optimal_five(items[a]["topk"], items[b]["topk"], k=lines or k)
        out.append((cov, a, b, found))
    out.sort(key=lambda x: -x[0])
    return out


def _grade_exact(first, second, lines):
    """Flat 1 unit per line: stake, return at median / best book, model EV."""
    actual = (f"{first['actual'][0]}-{first['actual'][1]}", f"{second['actual'][0]}-{second['actual'][1]}")
    stake = ret_med = ret_best = ev_med = ev_best = 0.0
    hit = False
    for line in lines:
        sa = tuple(int(x) for x in line["score1"].split("-"))
        sb = tuple(int(x) for x in line["score2"].split("-"))
        price = double_prices(first["books"], second["books"], sa, sb)
        if price is None:
            return None
        stake += 1
        ev_med += line["joint_probability"] * price["median"]
        ev_best += line["joint_probability"] * price["best"]
        if (line["score1"], line["score2"]) == actual:
            hit = True
            ret_med += price["median"]
            ret_best += price["best"]
    return {"stake": stake, "hit": hit, "return_median": ret_med, "return_best": ret_best,
            "model_ev_median": ev_med / stake, "model_ev_best": ev_best / stake}


# ------------------------------------------------------------------ studies

def exact_pick_returns(rows, top_per_day=(1, 30), rank_k=5, lines=(0, 5)):
    """Return per unit staked on the daily exact-score lines (flat stakes).

    Pairs are ranked by the chance of their ``rank_k`` most likely joint
    lines, as the live pick is; the bet is joint lines ``lines[0]+1`` to
    ``lines[1]`` of that pair (``(5, 15)`` is "the next ten").
    """
    k = max(rank_k, lines[1])
    by_day = defaultdict(list)
    for r in rows:
        if r.get("exact_pool", True):
            by_day[r["day"]].append(dict(r, topk=dict(sorted(r["probs"].items(),
                                                              key=lambda kv: (-kv[1], kv[0]))[:k])))
    out = {}
    ranked = {day: _pairs_of_day(items, rank_k, max(top_per_day), lines=k)
              for day, items in by_day.items()}
    for top in top_per_day:
        graded, days = [], 0
        for day, items in sorted(by_day.items()):
            pairs = ranked[day][:top]
            if pairs:
                days += 1
            for _, a, b, all_lines in pairs:
                bet = all_lines[lines[0]:lines[1]]
                g = _grade_exact(items[a], items[b], bet)
                if g:
                    graded.append(dict(g, day=day, coverage=sum(x["joint_probability"] for x in bet)))
        if not graded:
            continue
        stake = sum(g["stake"] for g in graded)
        out[f"top_{top}_per_day"] = {
            "days": days, "sets": len(graded), "hits": sum(g["hit"] for g in graded),
            "hit_rate": round(sum(g["hit"] for g in graded) / len(graded), 4),
            "mean_estimated_hit": round(statistics.mean(g["coverage"] for g in graded), 4),
            "return_per_unit_median_price": round(sum(g["return_median"] for g in graded) / stake, 4),
            "return_per_unit_best_book": round(sum(g["return_best"] for g in graded) / stake, 4),
            "model_expected_return_median_price": round(statistics.mean(g["model_ev_median"] for g in graded), 4),
            "model_expected_return_best_book": round(statistics.mean(g["model_ev_best"] for g in graded), 4),
            "per_set_return_best_book_ci": _ci([g["return_best"] / g["stake"] for g in graded]),
        }
    return out


def _price_batches(quotes):
    """Group quotes by when the live collector could use and expire them."""
    batches = defaultdict(list)
    for quote in quotes:
        try:
            observed = V.utc(quote["observed_at_utc"])
            updated = V.utc(quote.get("updated_at_utc") or quote["observed_at_utc"])
        except V.BAD:
            continue
        batches[(max(observed, updated), observed + V.MAX_QUOTE_AGE)].append(quote)
    return tuple((start, end, batch) for (start, end), batch in sorted(batches.items()))


def _active_batches(batches, cutoff):
    return tuple(i for i, (start, end, _) in enumerate(batches) if start <= cutoff <= end)


def _active_quotes(batches, indexes):
    return [quote for i in indexes for quote in batches[i][2]]


def _replay_probabilities(item, cutoff, temper_at):
    """Price one fixture at the shared decision cutoff, caching equal price states."""
    active = _active_batches(item["prices"], cutoff)
    if not active:
        return None
    other = _active_batches(item["other"], cutoff)
    model = next((i for i, (at, _) in enumerate(item["history"])
                  if at <= cutoff <= at + V.MAX_FORECAST_AGE), None)
    key = (active, other, model)
    if key != item.get("price_state"):
        kickoff = item["kickoff"]
        item["price_state"] = key
        item["probs"] = None
        item["full_probs"] = None
        market = V.market_distribution(_active_quotes(item["prices"], active), cutoff=cutoff, kickoff=kickoff)
        if market and len(market["bookmakers"]) >= A._world().MIN_BOOKS_WORLD:
            try:
                grid = V.grid_probs(item["history"][model][1]) if model is not None else None
            except V.BAD:
                grid = None
            probs = V.exact_calibrated(grid, market["probs"], temper_at=temper_at)
            consensus = V.other_market_consensus(_active_quotes(item["other"], other),
                                                  cutoff=cutoff, kickoff=kickoff)
            if consensus:
                probs = V.multi_market(probs, consensus)
            item["full_probs"] = probs
            item["probs"] = dict(sorted(probs.items(), key=lambda pair: (-pair[1], pair[0]))[:10])
    return item["probs"]


def _lock_day(items, temper_at, *, include_details=False):
    """Rank the still-eligible pairs at each scheduled 20-minute lock event."""
    items = sorted(items, key=lambda item: (item["kickoff"], item["fixture"]["fixture_id"]))
    for cutoff in sorted({item["kickoff"] - V.DECISION_LEAD for item in items}):
        eligible = []
        for item in items:
            if not V.MIN_LEAD < item["kickoff"] - cutoff <= V.EARLY_CAPTURE_HORIZON:
                continue
            probs = _replay_probabilities(item, cutoff, temper_at)
            if probs:
                eligible.append(dict(item, topk=probs))
        ranked = _pairs_of_day(eligible, top=1, lines=10)
        if not ranked:
            continue
        _, a, b, lines = ranked[0]
        if eligible[a]["kickoff"] - V.DECISION_LEAD <= cutoff:
            first, second = eligible[a], eligible[b]
            pick = cutoff, first["fixture"], second["fixture"], lines
            return (*pick, first, second) if include_details else pick
    return None


def _actual_joint_rank(first, second, actual):
    """Rank range accounts for ties. Scores outside the supported grid have no rank."""
    probability = first.get(actual[0], 0.0) * second.get(actual[1], 0.0)
    if probability == 0:
        return probability, None

    greater = tied = 0
    for left in first.values():
        for right in second.values():
            product = left * right
            greater += product > probability
            tied += product == probability
    return probability, [greater + 1, greater + tied]


def _range_summary(values):
    if not values:
        return None
    return {"n": len(values), "min": min(values), "median": statistics.median(values), "max": max(values)}


def _summarize_five_diagnostics(rows, settled):
    diagnostics = [row["five_diagnostics"] for row in rows if "five_diagnostics" in row]
    graded = [row["five_diagnostics"] for row in settled]
    result = {
        "selected_days": len(diagnostics),
        "settled_days": len(graded),
        "estimated_five_coverage": _range_summary([d["estimated_five_coverage"] for d in diagnostics]),
        "classifications": dict(Counter(d["classification"] for d in graded)),
        "actual_joint_best_rank": _range_summary(
            [d["actual_joint_rank"][0] for d in graded if d["actual_joint_rank"] is not None]
        ),
        "actual_joint_score_unrepresented": sum(d["actual_joint_rank"] is None for d in graded),
    }
    for key in ("lines_for_50_pct", "lines_for_70_pct", "five_line_dependence_bound"):
        result[key] = _range_summary([d[key] for d in diagnostics if d[key] is not None])
    return result


def shared_cutoff_replay(root=ROOT, *, now=None):
    """Retrospective V48-style daily replay using only actual pre-lock captures."""
    now = V.utc(now or datetime.now(timezone.utc))
    root = Path(root)
    by_day = defaultdict(list)
    mix_other = V.multi_market_on(root)
    temper_at = V.exact_temper(root)
    for fixture, kickoff, history in A.replay_fixtures(root, before_day=V.sydney_day(now)):
        fid = fixture["fixture_id"]
        prices = _price_batches(V.load_quotes(root, fid))
        if not prices:
            continue
        teams = {f"id:{fixture[side + '_team_id']}" for side in ("home", "away")}
        teams.update(f"name:{V._team_key(fixture[side + '_team'])}" for side in ("home", "away"))
        if len(teams) < 4:
            continue
        other = _price_batches(V.load_other_markets(root, fid)) if mix_other else ()
        by_day[V.sydney_day(kickoff)].append({"fixture": fixture, "kickoff": kickoff, "history": history,
                                             "prices": prices, "other": other, "teams": tuple(teams)})

    finals = V._results(root)
    world = A._world()
    rows = []
    for day, items in sorted(by_day.items()):
        pick = _lock_day(items, temper_at, include_details=True)
        if pick is None:
            rows.append({"day": day, "status": "no_pair"})
            continue
        cutoff, first, second, lines, first_item, second_item = pick
        first_probs, second_probs = first_item["full_probs"], second_item["full_probs"]
        shadow = challenger.select_lines(
            first_probs, second_probs,
            first_quotes=_active_quotes(first_item["prices"], _active_batches(first_item["prices"], cutoff)),
            second_quotes=_active_quotes(second_item["prices"], _active_batches(second_item["prices"], cutoff)),
            first_kickoff=first_item["kickoff"], second_kickoff=second_item["kickoff"], cutoff=cutoff,
        )
        ids = [fixture["fixture_id"] for fixture in (first, second)]
        actual = [V._final(fixture, finals.get(("API-Football", fid)), now)
                  for fixture, fid in zip((first, second), ids)]
        void = any(world.is_void(root, fid, kickoff=fixture["kickoff_utc"], as_of=now)
                   for fixture, fid in zip((first, second), ids))
        status = "void" if void else "pending" if None in actual else "settled"
        scores = [f"{score[0]}-{score[1]}" if score is not None else None for score in actual]
        row = {"day": day, "status": status, "cutoff_utc": cutoff.isoformat(), "fixture_ids": ids,
               "kickoffs_utc": [first["kickoff_utc"], second["kickoff_utc"]], "actual_scores": scores}
        for name, size in (("exact_five", 5), ("ten_with_five", 10)):
            selected = lines[:size]
            pairs = [[line["score1"], line["score2"]] for line in selected]
            row[name] = {"lines": pairs, "estimated_coverage": sum(line["joint_probability"] for line in selected),
                         "hit": scores in pairs if status == "settled" else None}
        diagnostics = coverage_frontier(first_probs, second_probs)
        diagnostics["estimated_five_coverage"] = row["exact_five"]["estimated_coverage"]
        if status == "settled":
            probability, rank = _actual_joint_rank(first_probs, second_probs, actual)
            diagnostics.update(score_attribution(lines[:5], scores), actual_joint_probability=probability,
                               actual_joint_rank=rank)
        row["five_diagnostics"] = diagnostics
        if shadow:
            row["bookmaker_challenger"] = {
                **shadow,
                "hit": any([line["score1"], line["score2"]] == scores for line in shadow["lines"])
                if status == "settled" else None,
            }
        rows.append(row)

    settled = [row for row in rows if row["status"] == "settled"]
    shadow_rows = [row for row in rows if "bookmaker_challenger" in row]
    comparison = challenger.summarize([(row["exact_five"]["hit"], row["bookmaker_challenger"]["hit"])
                                       for row in settled if "bookmaker_challenger" in row])
    comparison.update(eligible_days=len(shadow_rows),
                      pending_days=sum(row["status"] == "pending" for row in shadow_rows),
                      void_days=sum(row["status"] == "void" for row in shadow_rows))
    result = {
        "rule": "One replayed pair per Sydney day, selected from live-captured prices at a common cutoff. "
                "Rankings use both legs' data as of the same scheduled lock event.",
        "limits": "Uses saved captures and available historical fixture identities, applies current calibration "
                  "retrospectively, and approximates poll timing without sibling locks, custom picks or optional "
                  "Sportmonks promotion. The prospective daily record measures live performance.",
        "days": len(rows), "fixtures": sum(map(len, by_day.values())), "rows": rows,
        "no_pair_days": sum(row["status"] == "no_pair" for row in rows),
        "pending_days": sum(row["status"] == "pending" for row in rows),
        "void_days": sum(row["status"] == "void" for row in rows),
        "five_diagnostics": _summarize_five_diagnostics(rows, settled),
        "bookmaker_challenger": comparison,
    }
    for name in ("exact_five", "ten_with_five"):
        hits = sum(row[name]["hit"] for row in settled)
        n = len(settled)
        result[name] = {"hits": hits, "days": n, "hit_rate": hits / n if n else None,
                        "wilson_95": wilson(hits, n),
                        "mean_estimated_hit": statistics.mean(row[name]["estimated_coverage"] for row in settled)
                        if n else None}
    return result


def single_score_value(rows):
    """Do "value" prices exist? Back each top scoreline at the best bookmaker.

    The model's expected return of a bet is p * price. If the best price
    across bookmakers is sometimes above the consensus-fair price, bets with
    p * best > 1 should really return more than 1 per unit. Bootstrapped by
    fixture, because scorelines of one match are not independent.
    """
    buckets = {"<0.80": (0, 0.80), "0.80-0.90": (0.80, 0.90), "0.90-1.00": (0.90, 1.00),
               "1.00-1.10": (1.00, 1.10), ">=1.10": (1.10, 99)}
    per_fixture = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    flat_all = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        if not r.get("exact_pool", True):
            continue
        actual = tuple(r["actual"])
        top = sorted(r["probs"].items(), key=lambda kv: -kv[1])[:TOP_SCORES]
        for score, p in top:
            prices = [b[score] for b in r["books"].values() if score in b]
            if len(prices) < 3:
                continue
            best, med = max(prices), statistics.median(prices)
            won = score == actual
            for kind, price in (("best", best), ("median", med)):
                flat_all[kind][0] += 1
                flat_all[kind][1] += price if won else 0.0
            ev = p * best
            for name, (lo, hi) in buckets.items():
                if lo <= ev < hi:
                    cell = per_fixture[name][r["fixture_id"]]
                    cell[0] += 1
                    cell[1] += best if won else 0.0
    report = {"all_top_scores": {k: {"bets": int(n), "return_per_unit": round(ret / n, 4)}
                                 for k, (n, ret) in flat_all.items() if n}}
    rng = random.Random(5)
    table = []
    for name in buckets:
        fixtures = list(per_fixture[name].values())
        if not fixtures:
            continue
        n = sum(c[0] for c in fixtures)
        ret = sum(c[1] for c in fixtures)
        boots = []
        for _ in range(1000):
            sample = [fixtures[rng.randrange(len(fixtures))] for _ in fixtures]
            bn = sum(c[0] for c in sample)
            boots.append(sum(c[1] for c in sample) / bn if bn else 0)
        boots.sort()
        table.append({"model_ev_at_best_price": name, "bets": int(n), "fixtures": len(fixtures),
                      "return_per_unit": round(ret / n, 4),
                      "ci95": [round(boots[25], 4), round(boots[974], 4)]})
    report["by_model_ev"] = table
    return report


def one_x_two_margin(root=ROOT):
    """Bookmaker margin on match-winner prices (raw prices kept since 6 Dec)."""
    margins = []
    for path in (Path(root) / V.OUT_NAME / "odds").glob("*/*.json"):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for book, kinds in (rec.get("other_markets") or {}).items():
            prices = ((kinds or {}).get("1x2") or {}).get("prices") or {}
            vals = [prices.get(k) for k in ("Home", "Draw", "Away")]
            if all(isinstance(x, (int, float)) and x > 1 for x in vals):
                margins.append(sum(1 / x for x in vals) - 1)
    if not margins:
        return None
    return {"quotes": len(margins), "median_margin": round(statistics.median(margins), 4),
            "p10": round(sorted(margins)[len(margins) // 10], 4),
            "p90": round(sorted(margins)[9 * len(margins) // 10], 4)}


def result_pick_returns(rows, margin):
    """Result Five Double, best pair per day: what a "win" actually pays.

    Match-winner prices are fair (from the same correct-score consensus the
    pick uses) divided by (1 + margin) per leg, with the measured median
    match-winner margin. Two stake plans: 1 unit on each of the five lines,
    and dutching (stakes split so every line returns the same amount).
    """
    from v47_result_five import optimal_five as result_five, result_probs
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["day"]].append(dict(r, hda=result_probs(r["result_basis"])))
    flat, dutch, lines_out = [], [], []
    winning_days_that_lost = 0
    wins = 0
    for day, items in sorted(by_day.items()):
        best = None
        for a in range(len(items)):
            for b in range(a + 1, len(items)):
                if set(items[a]["teams"]) & set(items[b]["teams"]):
                    continue
                five, cov = result_five(items[a]["hda"], items[b]["hda"])
                if best is None or cov > best[0]:
                    best = (cov, a, b, five)
        if best is None:
            continue
        cov, a, b, five = best
        fair_a = result_probs(items[a]["result_basis"])
        fair_b = result_probs(items[b]["result_basis"])
        outcome = lambda s: "H" if s[0] > s[1] else "D" if s[0] == s[1] else "A"
        actual = (outcome(items[a]["actual"]), outcome(items[b]["actual"]))
        odds = []
        for line in five:
            oa = 1 / (fair_a[line["result1"]] * (1 + margin))
            ob = 1 / (fair_b[line["result2"]] * (1 + margin))
            odds.append((line, oa * ob))
        hit_line = next(((ln, o) for ln, o in odds if (ln["result1"], ln["result2"]) == actual), None)
        flat_return = hit_line[1] if hit_line else 0.0
        dutch_return = 5 / sum(1 / o for _, o in odds) if hit_line else 0.0
        flat.append(flat_return / 5)
        dutch.append(dutch_return / 5)
        if hit_line:
            wins += 1
            if flat_return < 5:
                winning_days_that_lost += 1
        lines_out.append({"day": day, "coverage": round(cov, 4), "hit": bool(hit_line),
                          "flat_return_per_5": round(flat_return, 3),
                          "dutched_return_per_5": round(dutch_return, 3),
                          "most_likely_line_pays": round(odds[0][1], 3)})
    return {"days": len(flat), "wins": wins,
            "flat_stakes": {"return_per_unit": _ci(flat),
                            "winning_days_that_still_lost_money": winning_days_that_lost},
            "dutched_stakes": {"return_per_unit": _ci(dutch),
                               "dutched_win_returns_per_5_staked": sorted(
                                   {round(x["dutched_return_per_5"], 2) for x in lines_out if x["hit"]})},
            "margin_used": margin, "rows": lines_out}


def league_record(rows, min_games=8):
    """How reliable the prices have been in each league (exact-score pool only)."""
    by_league = defaultdict(list)
    for r in rows:
        if r.get("exact_pool", True) and r.get("league") not in (None, "None"):
            by_league[r["league"]].append(r)
    out = {}
    for league, items in by_league.items():
        if len(items) < min_games:
            continue
        top5 = [sorted(r["probs"].items(), key=lambda kv: -kv[1])[:5] for r in items]
        out[league] = {
            "games": len(items),
            "top5_predicted": round(statistics.mean(sum(p for _, p in t) for t in top5), 4),
            "top5_actual": round(statistics.mean(tuple(r["actual"]) in {k for k, _ in t}
                                                 for r, t in zip(items, top5)), 4),
            "top1_predicted": round(statistics.mean(t[0][1] for t in top5), 4),
            "top1_actual": round(statistics.mean(tuple(r["actual"]) == t[0][0] for r, t in zip(items, top5)), 4),
            "mean_goals": round(statistics.mean(sum(r["actual"]) for r in items), 3)}
    return out


def run(root=ROOT):
    rows, counts = load(root)
    margin = one_x_two_margin(root)
    report = {
        "rule": "prices as they stood 20 minutes before kickoff; doubles priced at one bookmaker; "
                "flat 1 unit per line unless stated",
        "fixtures_with_3plus_price_lists": len(rows), "sources": counts,
        "price_evidence_scope": "archive rows use retrospective publication-only diagnostics; live rows require actual receipt",
        "priced_rows_by_source": {source: sum(r["source"] == source for r in rows) for source in ("live", "archive")},
        "days": len({r["day"] for r in rows}),
        "exact_five": exact_pick_returns(rows),
        "ten_with_five": exact_pick_returns(rows, lines=(0, 10)),
        "daily_ten": exact_pick_returns(rows, rank_k=10, lines=(0, 10)),
        "league_record": league_record(rows),
        "single_score_value": single_score_value(rows),
        "match_winner_margin": margin,
        "shared_cutoff": shared_cutoff_replay(root),
    }
    if margin:
        report["result_five"] = result_pick_returns(rows, margin["median_margin"])
    path = Path(root) / V.OUT_NAME / OUT
    path.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run()
    printable = {k: v for k, v in rep.items() if k not in ("result_five", "league_record")}
    if "result_five" in rep:
        printable["result_five"] = {k: v for k, v in rep["result_five"].items() if k != "rows"}
    print(json.dumps(printable, indent=1, sort_keys=True))
