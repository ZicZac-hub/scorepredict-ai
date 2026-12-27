"""V64's reports in plain Markdown: the study of ``v64_train`` and the private record of the shadow run."""

MIN_DAYS = 10
NOTE = "A replay is a test on stored data, not a live result. Nothing here changes V63."


def _range(x, digits=4):
    return "not enough days" if not x else f"{x['gain']:+.{digits}f} ({x['low']:+.{digits}f} to {x['high']:+.{digits}f})"


def _verdict(x):
    """A range from a few days is too narrow to trust, so it can never say more than which side is ahead."""
    if not x or x["days"] < MIN_DAYS:
        return "too few days" + (" to judge" if not x else f" to judge ({x['days']})")
    return "better" if x["low"] > 0 else "worse" if x["high"] < 0 else "not proven"


def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |", *("| " + " | ".join(map(str, r)) + " |" for r in rows), ""]


def _periods(rep):
    return [(name, rep[key]) for name, key in (("13 to 21 December (walk-forward)", "walk_forward"), ("22 to 26 December (final)", "final"),
                                               ("both", "both")) if rep.get(key)]


def study(rep):
    s, lines = rep["settings"], ["# V64: tests against V63", "",
        f"Made {rep['made'][:16].replace('T', ' ')} UTC by `python v64_train.py --study`. Rules, periods and where the work departed from them: "
        f"`protocol.json`. All numbers: `results.json`. {NOTE}", "",
        "A gain is the difference in log probability of the real score, per match. Above zero is better. The range is 95%, resampling whole days. "
        "Everton v Sunderland and Fulham v Brighton are left out everywhere.", "", "## V64 against V63, same matches, same moment", ""]
    lines += _table(("Period", "Matches", "V63 log loss", "V64 log loss", "Gain (range)", "Verdict"),
                    [(n, x["matches"], x["v63"]["log_loss"], x["v64"]["log_loss"], _range(x["gain"]), _verdict(x["gain"])) for n, x in _periods(rep)])
    lines += ["**The final period is not an untouched test.** Two comparisons made while building V64 included it, and the study was run three times. "
              "Only days after 27 December can prove a gain. The first run held a few postponed matches under their original "
              "kick-off. They made the training for 15 and 16 December use far too few matches. Those rows are now left out. No setting was changed. First run: +0.0033 (-0.0032 to +0.0099), final +0.0052 (+0.0035 to +0.0067), both +0.0037 (-0.0012 to +0.0087).", "",
              "The same matches as doubles (same kick-off, paired by fixture number, each match once):", ""]
    lines += _table(("Period", "Doubles", "V63 hits (expected)", "V64 hits (expected)", "Gained / lost by V64", "Middle rank of the real pair, V63 / V64"),
                    [(n, d["doubles"], f"{d['v63']['hits']} ({d['v63']['expected']:.1f})", f"{d['v64']['hits']} ({d['v64']['expected']:.1f})",
                      f"{d['gained']} / {d['lost']}", f"{d['v63']['median_rank']:.0f} / {d['v64']['median_rank']:.0f}")
                     for n, d in ((n, x["doubles"]) for n, x in _periods(rep))])
    both = rep["both"]
    lines += ["## Are high scores, away wins and blanks underrated?", "",
              "Expected and real number of matches, both periods. A z beyond 2 either way would be a warning.", ""]
    lines += _table(("Event", "Real", "V63 expected (z)", "V64 expected (z)"),
                    [(k, x["real"], f"{both['calibration']['v63'][k]['expected']} ({both['calibration']['v63'][k]['z']:+.1f})", f"{x['expected']} ({x['z']:+.1f})")
                     for k, x in both["calibration"]["v64"].items()])
    fav = both["favourites"]
    rows = []
    for k, x in fav["v64"].items():
        y = fav["v63"][k]
        if "right" in x:
            rows.append((k, f"{y['right']} of {y.get('called', y.get('matches'))}", f"{x['right']} of {x.get('called', x.get('matches'))}"))
        else:
            rows.append((k, *(f"{z['real_goals']} goals, {z['expected_goals']} expected; {z['real_wins']} wins, {z['expected_wins']} expected ({z['matches']} matches)" for z in (y, x))))
    lines += _table(("Matches", "V63", "V64"), rows)
    lines += ["## Which goal model", "", f"Team strengths learned from {rep['history_matches']:,} matches ({rep['with_measured_xg']:,} with measured expected goals). "
              "Every model was fitted on March to September 2026 and judged on October to 12 December.", ""]
    lines += _table(("Goal model", "Log loss", "Gain over plain Poisson"), [(m["model"], m["log_loss"], _range(m["against_poisson"], 5)) for m in rep["goal_models"]])
    lines += [f"Used: negative binomial with Dixon-Coles (size {s['shape']['size']}, rho {s['shape']['rho']}).", "", "## Which football evidence", "",
              "Alone: added to team strength. Beside prices: added once the bookmakers' prices are in, fitted to 12 December and judged 13 to 21 December. "
              f"Ranges are widened for {len(rep['features_alone'])} features. Kept only when both help.", ""]
    beside = {x["feature"]: x for x in rep["features_beside_prices"]}
    lines += _table(("Evidence", "Alone", "Beside prices", "Kept"),
                    [(x["feature"], f"{_range(x)}, {x['matches']:,} matches", f"{_range(beside[x['feature']])}, {beside[x['feature']]['matches']:,} matches",
                      "yes" if x["helps"] and beside[x["feature"]]["helps"] else "no") for x in rep["features_alone"]])
    w = rep["first_weights"]
    lines += ["Expected goals and shots on target are part of the team strengths themselves, where they helped. The provider delivers no big-chance counts, and no "
              "verified measure of a replacement player's quality, so neither could be tested.", "", "## Sources and weights", ""]
    lines += _table(("Source", "Log loss alone, to 12 December", "First weight"),
                    [({"scores": "Bookmakers' exact scores", "market": "Goal model at bookmakers' goal prices", "strength": "Goal model at V64's team strengths"}[k],
                      rep["sources_alone"][k], w[k]) for k in w])
    lines += _table(("Way to remove the bookmaker's margin", "Log loss"), rep["margin_methods"].items())
    lines += ["## Which five lines", "", "On both periods' doubles, with V64's grids.", ""]
    lines += _table(("Rule", "Doubles", "Expected hits", "Hits", "95% range of the hit rate"),
                    [(k, v["doubles"], v["expected"], v["hits"], f"{100*v['range'][0]:.1f}% to {100*v['range'][1]:.1f}%" if v["range"] else "") for k, v in rep["line_rules"].items()])
    win = rep["windows"]
    lines += ["The likeliest five are used. Any other rule gives up expected hits.", "", "## 120, 60 or 30 minutes before kick-off", ""]
    lines += _table(("Forecast", f"Prices accepted by the time limits, of {win['live_price_matches']}", f"Log loss on {win['same_matches']} matches", "Against 60 minutes"),
                    [(k + " minutes", v["prices_accepted"], v["log_loss"], _range(v["against_60"]) if "against_60" in v else "") for k, v in win["windows"].items()])
    return "\n".join(lines)


def shadow(rows, mode):
    """The private page: every V64 pick, its result, and V63's rule on the same pair at the same moment."""
    word = lambda x: "" if x is None else "hit" if x else "miss"                                          # noqa: E731
    lines = ["# V64 shadow record", "", f"Mode: **{mode}**. Only the pairs named by hand as unofficial. Not official, not betting advice. Made by `v64_worker.py`.", ""]
    settled = [r for r in rows if r["lock"].get("hit") is not None]
    if settled:
        both = [r for r in settled if r["lock"].get("v63")]
        lines += [f"Settled: {len(settled)}. V64 hit {sum(r['lock']['hit'] for r in settled)}, expected {sum(r['record']['any_line'] for r in settled):.2f}. "
                  f"On the {len(both)} with V63's rule beside it: V64 {sum(r['lock']['hit'] for r in both)}, V63's rule {sum(r['lock']['v63']['hit'] for r in both)}.", "",
                  "A handful of doubles proves nothing in either direction.", ""]
    body = []
    for r in reversed(rows):
        rec, got = r["record"], r["lock"]
        if rec is None:
            body.append((r["day"], got["state"].replace("_", " "), "", "", "", "", ""))
            continue
        teams = " + ".join(f"{x['fixture']['home_team']} v {x['fixture']['away_team']}" for x in rec["legs"])
        body.append((r["day"], teams, "; ".join(" & ".join(x) for x in rec["lines"]), f"{rec['any_line']:.1%}",
                     word(got.get("hit")) or got["state"], " & ".join(s for s in got["scores"] if s), word((got.get("v63") or {}).get("hit"))))
    lines += _table(("Day", "Pair", "Five lines", "Any line", "V64", "Scores", "V63's rule"), body)
    each = []
    for name in ("same_as_v63", "120", "60", "30"):
        have = [r["forecasts"][name] for r in rows if name in r["forecasts"]]
        done = [x for x in have if x.get("hit") is not None]
        each.append((name.replace("_", " "), len(have), sum(x["state"] == "no_pick" for x in have), len(done), sum(x["hit"] for x in done),
                     f"{sum(x['log_loss'] for x in done)/len(done):.3f}" if done else ""))
    return "\n".join([*lines, *_table(("Forecast", "Saved", "Too little evidence", "Settled", "Hits", "Mean joint log loss"), each)])
