"""V65.1's reports in plain Markdown: the historical study, and the private record of the shadow run."""


def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + " --- |"*len(head), *("| " + " | ".join(str(c) for c in r) + " |" for r in rows), ""]


def _span(g):
    return f"{g['gain']:+.4f} ({g['low']:+.4f} to {g['high']:+.4f})" if g else "cannot be tried"


LABELS = {"control": "V65: 65% V63, 35% V64", "v63": "V63", "v64": "V64", "market": "exact-score prices alone", "cap3": "V65, no score on more than three lines",
          "blend_40_60": "40% V63, 60% V64", "pool": "fitted pool of four parts", "power": "one fitted sharpness", "league": "each competition's goal level, pooled", "uncapped": "capped prices left out",
          "A": "A team strength", "B": "B expected goals", "C": "C players", "D": "D tactics", "E": "E fatigue", "F": "F importance", "all_blocks": "A to F together",
          "blocks_from_history": "A to F, coefficients from the long history"}


ARMS = {"fifth": "change result on line five", "underdog": "V64 underdog alternative", "control": "main: V65's grid", "cap3": "no score on more than three lines", "blend_40_60": "40% V63, 60% V64", "intel": "with the football blocks", "v63": "V63 alone", "v64": "V64 alone"}


def _doubles(table, base="V65"):
    words = {**LABELS, "control": LABELS["control"] if base == "V65" else "V64, fitted on earlier days", "cap3": f"{base}, no score on more than three lines"}
    return _table(("Rule", "Hits", "Expected", f"Won against {base}", "Lost", "Chance of such a split", "Lines shared", "Joint log loss"),
                  [(words[k], f"{v['hits']} of {v['doubles']}", v["expected"], v["gained"], v["lost"], v["sign_test_p"], v["shared_lines"], v["mean_joint_log_loss"]) for k, v in table.items()])


def study(r):
    i, d, t, sel = r["inputs"], r["doubles"], r["timing"], r["selection"]["rules"]
    out = ["# V65.1: tests on finished matches", "", f"Made {r['made'][:16].replace('T', ' ')} UTC by `python v65_1_research.py --study`. Rules and departures from them: `protocol.json`. Numbers: `results.json`.", "",
           "**Every number here is a replay of days that had been looked at before. None of it is a V65.1 result, and none proves a better hit rate.**", "",
           f"{i['accepted_price_matches']} matches had prices that a lock accepts. {i['matched']} of them had both engines' grids; {i['matched_tested']} on {len(i['matched_days'])} days were judged with everything fitted on "
           f"earlier days. Beside V64's grid alone {i['wide_tested']} matches on {len(i['wide_days'])} days could be judged. A result counted from the moment it was received; for {i['result_times_assumed']} archive matches "
           f"without a stored time it was taken as known 135 minutes after kickoff. For {i['receipts_not_judged']} archive matches only the bookmaker's own time could be checked.", "",
           "Statistics and line-ups of earlier matches count as known once those matches were over, also where the project fetched them later. A match's own line-up is the published eleven, which is out about an hour "
           "before kickoff, so any gain of block C would be an upper limit for the last stage.", "",
           "A gain is the difference in log probability of the real score per match. Above zero is better. Ranges draw whole days again and are widened for 13 ideas.", "", "## Ideas for the grid", ""]
    out += _table(("Idea", "Beside V65", "Beside V64, more matches", "Adopted"), [(LABELS[k], _span(v["beside_v65"]), _span(v["beside_v64"]), "yes" if k in r["adopted_grid_ideas"] else "no") for k, v in r["grid_ideas"].items()])
    a = r["blocks_alone"]
    out += [f"Adopted into the main arm: {', '.join(LABELS[k] for k in r['adopted_grid_ideas']) or 'none'}.", "", "### Does the football intelligence know anything?", "",
            "Each block added to V64's team strengths, without any price. Fitted March to September, judged from October. Ranges are widened for seven looks.", ""]
    out += _table(("Block", "Gain", "Matches"), [(LABELS[k], _span(v), f"{v['matches']:,}") for k, v in a.items()])
    c = r["carried_strength"]
    out += [f"Beside the prices the best common strength of all blocks was {min(c['beside_v64'].values()):.0%} to {max(c['beside_v64'].values()):.0%} on V64's grid and {min(c['beside_v65'].values()):.0%} to "
            f"{max(c['beside_v65'].values()):.0%} on V65's. Zero means the prices already hold all of it, 100% none of it.", "", "Share of values that were known:", ""]
    out += _table(("Block", "Matches of both engines", "All priced matches"), [(LABELS[k], f"{v['matched']:.0%}", f"{v['all_priced']:.0%}") for k, v in r["coverage_of_blocks"].items()])
    out += ["## Five lines on the same doubles", "", "Same kickoff, paired by fixture number, each match once.", ""] + _doubles(d) + ["More doubles, with V64's grid as the base:", ""] + _doubles(r["wide_doubles"], "V64")
    out += [f"The limit of three gives up {100*d['cap3']['coverage_given_up']:.3f} percentage points of chance per double.", "", "## Where the real pair of scores stood", ""]
    for name, words in (("matched", "V65's grid"), ("wide", "V64's grid, more doubles")):
        k = r["ranks"][name]
        out += [f"{words}, {k['doubles']} of them:", ""] + _table(("Rank", "Real", "Expected", "z"), [(b["ranks"], b["real"], b["expected"], f"{b['z']:+.1f}") for b in k["bands"]])
        m = k["misses"]
        out += [f"Of {m['misses']} misses {m['both scores missing']} had neither real score on any line, {m['one score missing']} had one, and {m['both scores right but not together']} had both but not on the same line.", ""]
    out += ["## Which two matches", ""]
    out += _table(("Rule", "Best pair a day", "Best three", "Best six", "Average chance of the best", "Days with another best pair"),
                  [(v["rule"], *(f"{v[b]['hits']} of {v[b]['pairs']} ({v[b]['expected']} expected)" for b in ("best_1", "best_3", "best_6")), f"{v['best_1']['mean_coverage']:.2%}", v["days_with_another_best_pair"]) for v in sel.values()])
    out += [f"Adopted for V65.1's own pair: {', '.join(sel[k]['rule'] for k in r['adopted_selection']) or 'none'}.", "", "## When the forecast is made", "",
            f"{t['matches']} matches on {t['days']} days had accepted prices at all three moments.", ""]
    out += _table(("Moment", "Log loss", "Hits", "Expected"), [(k, v, f"{t['hits'][k]} of {t['doubles']}", t["expected"][k]) for k, v in t["log_loss"].items()])
    out += [f"60 minutes against midnight: {_span(t['gain_on_midnight'].get('60 minutes'))}. 25 against 60 minutes: {_span(t['gain_of_25_on_60'])}. Refused or impossible: "
            + ", ".join(f"{k} {v}" for k, v in sorted(t["refused"].items())) + ".", "",
            "The 25-minute grid equals the 60-minute one wherever both exist: the collector stores no newer prices in the last hour except for the official pair. A later stage can only help when fresh prices or line-ups reach it.", "",
            "## Possible elevens", ""]
    e = r["possible_elevens"]
    out += [f"Each older eleven counts {e['chosen']} times the next newer one: the smallest squared error of {e['candidates'][0]:,} chances to start before October. On {e['candidates'][1]:,} later ones the best was "
            f"{'the same' if e['chosen_is_best_later'] else 'close to it, not the same'}.", "", "## Not collected, so not used", ""]
    out += [f"* **{k}**: {v}." for k, v in r["not_collected"].items()]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ the shadow run

def shadow(board, mode):
    """The private record of V65.1's frozen forecasts beside the other engines."""
    out = ["# V65.1 shadow record", "", f"Updated {board['updated_sydney']} Sydney time. Mode: {mode}. **V65 is the official engine. Nothing here is an official pick.**", ""]
    own, off = board["tracks"]["own"], board["tracks"]["official"]
    for title, t in (("The pair V65.1 chose", own), ("V65's official pair, V65.1's grids", off), ("Unofficial pair", board["tracks"]["unofficial"])):
        out += [f"## {title}", "", f"Pairs on {t['days']} days: {t['verified']} finished, {t['pending']} pending, {t['void']} void.", ""]
        if t["verified"]:
            for stage, arms in t["stages"].items():
                if arms:
                    out += [f"Stage {stage}:", ""] + _table(("Arm", "Hits", "Expected", "Gained", "Lost", "Joint log loss"), [(ARMS.get(k, k), f"{v['hits']} of {v['doubles']}", v["expected"], v["gained"], v["lost"], v["joint_log_loss"]) for k, v in arms.items()])
    if board.get("midnight"):
        import v65_1_midnight
        out += v65_1_midnight.report(board["midnight"], _table)
    c = board["claim"]
    out += ["## Is it better than V65?", "", f"{c['state']} {c['days']} of {c['needs']['days']} days, {c['doubles']} of {c['needs']['settled_doubles']} finished doubles, {c['matches']} of {c['needs']['matches']} matches.", "",
            "## Every day", ""]
    out += _table(("Day", "Track", "Matches", "Stages", "Scores", "Main arm"), [(r["day"], r["track"], " and ".join(r["matches"]), ", ".join(r["stages"]) or r["why"] or "none", " and ".join(s or "?" for s in r["scores"]) if r["scores"] else "", r["result"])
                                                                               for r in board["days"]])
    return "\n".join(out) + "\n"
