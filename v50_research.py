"""Research behind v50_big_games.py: big games, the Champions League and strong teams.

Run: ``python v50_research.py`` (writes data/v47_pro_five/v50_research.json).

Same settled games and prices as v49_research.py (every senior league game the
app priced at its pre-match cutoff), up to the last complete Sydney day when
V50 was written. Each match gets V49 probabilities; then

* ``segments``: how often the top 1 / 3 / 5 / 7 scores came in against the
  chance the probabilities gave them, for UEFA club games, the Champions
  League alone, the top five European leagues, other leagues, and matches
  with or without a strong favourite;
* ``daily_pick``: one double a day (five and ten lines) for V49, the
  strong-team double and the big-game double;
* ``big_seven``: one big game a day, its seven most likely scores.
"""
from collections import defaultdict
import json
import math
from pathlib import Path

import v49_dc_challenger as C
import v49_research as R49
import v50_big_games as B

LAST_DAY = "2026-12-08"
OUT = Path("data") / "v47_pro_five" / "v50_research.json"


def _catalog_league(fixture_id):
    folder = Path("data") / "v24_market_catalog" / "fixtures" / str(fixture_id)
    files = sorted(folder.glob("*.json")) if folder.exists() else []
    try:
        return json.loads(files[-1].read_text()).get("source_league_id") if files else None
    except (OSError, ValueError):
        return None


def rows():
    import v48_value_research as R
    loaded, _ = R.load()
    out = []
    for r in loaded:
        if not r["exact_pool"] or r["day"] > LAST_DAY:
            continue
        lid = _catalog_league(r["fixture_id"]) or r.get("league")
        try:
            lid = int(lid)
        except (TypeError, ValueError):
            lid = None
        v49 = C.smooth(r["probs"])
        out.append(dict(r, v48=r["probs"], v49=v49, keep=C.eligible(r["probs"]),
                        books_ok=len(r["books"]) >= C.MIN_BOOKS, league_id=lid,
                        favourite=B.favourite(v49)))
    return out


SEGMENTS = (("uefa_club_games", lambda r: r["league_id"] in B.UEFA),
            ("champions_league", lambda r: r["league_id"] == 2),
            ("top_five_leagues", lambda r: r["league_id"] in B.TOP5),
            ("other_leagues", lambda r: r["league_id"] not in B.BIG),
            ("strong_favourite", lambda r: r["favourite"] >= B.STRONG_MIN),
            ("no_strong_favourite", lambda r: r["favourite"] < B.STRONG_MIN))


def segments(data):
    out = {}
    for name, test in SEGMENTS:
        group = [r for r in data if test(r)]
        if not group:
            continue
        n = len(group)
        block = {"games": n,
                 "goals_per_game": round(sum(sum(r["actual"]) for r in group) / n, 2),
                 "expected_goals_per_game": round(sum(sum((h + a) * p for (h, a), p in r["v49"].items())
                                                      for r in group) / n, 2),
                 "log_loss": round(-sum(math.log(max(r["v49"].get(tuple(r["actual"]), 0), 1e-6))
                                        for r in group) / n, 3)}
        for k in (1, 3, 5, 7):
            came = sum(tuple(r["actual"]) in [s for s, _ in R49._top(r["v49"], k)] for r in group)
            said = sum(sum(p for _, p in R49._top(r["v49"], k)) for r in group)
            block[f"top{k}"] = {"came_in": round(came / n, 4), "predicted": round(said / n, 4)}
        out[name] = block
    return out


VARIANTS = (("v49", lambda r: True),
            ("strong_team_double", lambda r: r["favourite"] >= B.STRONG_MIN),
            ("big_game_double", lambda r: r["league_id"] in B.BIG))


def daily(data):
    by_day = defaultdict(list)
    for r in data:
        by_day[r["day"]].append(r)
    out = {}
    for name, test in VARIANTS:
        for k in (5, 10):
            record = []
            for day, day_rows in sorted(by_day.items()):
                pick = R49.best_pair([r for r in day_rows if test(r)], "v49", "skip+books", k, 10)
                if pick:
                    record.append(dict(pick, day=day))
            staked = sum(r["lines"] for r in record) or 1
            out[f"{name}_{k}"] = {"days_with_a_pick": len(record), "days": len(by_day),
                                  "days_won": sum(r["hit"] for r in record),
                                  "prices_said": round(sum(r["estimated"] for r in record), 2),
                                  "back_per_1_best_bookmaker": round(sum(r["returned_best"] for r in record)
                                                                     / staked, 2),
                                  "record": [{x: r[x] for x in ("day", "hit", "fixtures", "scores")}
                                             for r in record]}
    return out


def big_seven(data):
    by_day = defaultdict(list)
    for r in data:
        if r["keep"] and r["books_ok"] and r["league_id"] in B.BIG:
            by_day[r["day"]].append(r)
    won = said = 0
    days = []
    for day, day_rows in sorted(by_day.items()):
        best = max(day_rows, key=lambda r: (sum(p for _, p in R49._top(r["v49"], B.SEVEN)), str(r["fixture_id"])))
        top = R49._top(best["v49"], B.SEVEN)
        hit = tuple(best["actual"]) in [s for s, _ in top]
        won += hit
        said += sum(p for _, p in top)
        days.append({"day": day, "fixture": best["fixture_id"], "hit": hit})
    return {"days": len(days), "days_won": won, "prices_said": round(said, 2), "record": days}


def main():
    data = rows()
    report = {"games": len(data), "days": len({r["day"] for r in data}), "last_day": LAST_DAY,
              "method": B.VERSION, "segments": segments(data), "daily_pick": daily(data),
              "big_seven": big_seven(data),
              "note": "All found on days already played; only the locked records in v50_*_sets/ are a clean test."}
    OUT.write_text(json.dumps(report, indent=1))
    for name, block in report["segments"].items():
        print(f"{name:22s} {block['games']:5d} games | " + " ".join(
            f"top{k} {block[f'top{k}']['came_in']:.1%} (said {block[f'top{k}']['predicted']:.1%})" for k in (1, 3, 5, 7)))
    for name, block in report["daily_pick"].items():
        print(f"{name:24s} won {block['days_won']}/{block['days_with_a_pick']} days "
              f"(prices said {block['prices_said']}), back per 1 at best book {block['back_per_1_best_bookmaker']}")
    s = report["big_seven"]
    print(f"big-game seven: won {s['days_won']}/{s['days']} days (prices said {s['prices_said']})")


if __name__ == "__main__":
    main()
