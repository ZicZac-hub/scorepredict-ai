"""Read-only display of existing graded predictions; never creates forecasts.

Each row keeps two separate facts:
    original_official  the flag stored in the frozen record itself (None when the record has none)
    role / official    how the website showed it, from the one date-based mapping in
                       ``website_routing`` (``official`` is True only for the record that was
                       the website's daily double that Sydney day)
"""
from pathlib import Path
import json

import website_routing

ROLE_TEXT = {"website_daily": "Website daily pick", "earlier_daily_series": "Earlier daily series · not shown that day",
             "comparison": "Comparison", "research": "Research record", "recheck": "Re-checked after the match"}


def read(path):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def score_lines(lines):
    out = []
    for line in lines or []:
        if isinstance(line, str):
            out.append(line)
        elif isinstance(line, dict):
            if "score1" in line and "score2" in line:
                out.append(f"{line['score1']} & {line['score2']}")
            elif "result1" in line and "result2" in line:
                out.append(f"{line['result1']} & {line['result2']}")
            elif "score" in line:
                out.append(str(line["score"]))
    return out


def older_summaries(root):
    """Published prospective research cohorts only; keep overlapping cohorts separate."""
    root = Path(root)
    out = []

    def get(path):
        return read(root / path)

    def add(label, report, wins, settled, pending=None):
        if not isinstance(wins, int) or not isinstance(settled, int) or not 0 <= wins <= settled:
            return
        out.append({"model": label, "kind": "Exact five", "wins": wins,
                    "losses": settled - wins, "pending": pending,
                    "rate": round(100 * wins / settled, 1) if settled else None,
                    "checked_at": report.get("evaluated_at_utc") or report.get("generated_at_utc"),
                    "summary_only": True})

    r = get("prematch/prospective_double_comparison.json")
    for key, label in (("original", "Original archive"), ("balanced", "Balanced archive"),
                       ("diversified", "Diversified archive")):
        add(label, r, (r.get("methods", {}).get(key) or {}).get("wins"), r.get("pairs_verified"))
    r = get("v10_prospective/performance.json")
    a = r.get("five_doubles", {})
    add("V8 prospective", r, a.get("wins"), a.get("verified_pairs"))
    for key, label in (("v7_diversified_same_pair", "V7 diversified"),
                       ("v14_robust_same_pair", "V14 same pair")):
        m = a.get("same_pair_challengers", {}).get(key, {})
        add(label, r, m.get("challenger_wins"), m.get("same_pair_verified_days"))
    a = r.get("v14_independently_selected_five_doubles", {})
    add("V14 independent", r, a.get("wins"), a.get("verified_pairs"))
    r = get("v15_ai_double/evaluation.json")
    add("V15 Multi-AI", r, r.get("ai_assisted_hits"), r.get("verified_pairs"), r.get("pending_pairs"))
    for directory, method, label, hit_key in (
        ("v21_prospective", "poisson_marginal", "V21 Poisson", "wins"),
        ("v22_prospective", "v22_research", "V22", "hits"),
        ("v23_prospective", "v23_market_form", "V23", "hits"),
    ):
        r = get(directory + "/performance.json")
        m = r.get("methods", {}).get(method, {})
        add(label, r, m.get(hit_key), m.get("verified"), m.get("pending"))
    r = get("accuracy_diagnosis/v8_v25_matched.json")
    add("V25 matched", r, r.get("v25", {}).get("five_double_hits"),
        r.get("verified_matched_pairs"), r.get("pending_matched_pairs"))
    r = get("v25_anchored_challenger/status.json")
    add("V25 anchored", r, r.get("same_original_pair_matched_policy_wins", {}).get("anchored_v25"),
        r.get("verified_matched_pair_days"), r.get("pending_pair_days"))
    r = get("v26_temporal_calibration/status.json")
    a = r.get("prospective_verified", {})
    add("V26", r, a.get("same_pair_five_hits", {}).get("v26_calibrated"), a.get("verified_pairs"), a.get("pending_pairs"))
    r = get("v27_pair_selection/status.json")
    a = r.get("prospective_comparison", {})
    add("V27", r, a.get("wins_on_same_completed_days", {}).get("v27_selected_robust"),
        a.get("both_policies_verified_same_days"), a.get("v27_pending_pair_results"))
    r = get("v28_independent_pair_trial/status.json")
    a = r.get("verified_comparison", {})
    add("V28", r, a.get("quality_wins"), a.get("verified_paired_days"), a.get("pending_days"))
    r = get("v29_pair_sensitivity/status.json")
    a = r.get("research", {}).get("v29_distinct_pair_experiment", {})
    add("V29", r, a.get("alternative_five_wins"), a.get("both_arms_verified_days"), a.get("pending_alternatives"))
    for directory, method, label, count in (
        ("v35_continuous_challengers", "high_goal_tilt_0_15", "V35 high-goal", "verified_same_pair_days"),
        ("v36_prospective_challengers", "tail_shift_0_10", "V36 tail shift", "verified_independent_sydney_days"),
        ("v38_prospective_challengers", "conditional_margin_125", "V38", "verified_independent_sydney_days"),
        ("v39_prospective_challengers", "poisson_marginal", "V39", "verified_independent_sydney_days"),
    ):
        r = get(directory + "/status.json")
        m = r.get("methods", {}).get(method, {})
        add(label, r, m.get("hits"), m.get(count), r.get("pending_days", r.get("pending_same_pair_days")))
    for directory, method, label in (
        ("v40_poisson_xg_ablation", "poisson_xg", "V40 xG protocol 1"),
        ("v40_poisson_xg_ablation_v2", "poisson_xg", "V40 xG protocol 2"),
        ("v41_unified_ensemble", "unified_final", "V41 protocol 1"),
        ("v41_unified_ensemble_v2", "unified_final", "V41 protocol 2"),
        ("v42_research", "unified_final", "V42 protocol 1"),
        ("v42_research_v2", "unified_final", "V42 protocol 2"),
        ("v42_late_research", "unified_final", "V42 late protocol 1"),
        ("v42_late_research_v2", "unified_final", "V42 late protocol 2"),
    ):
        r = get(directory + "/performance.json")
        m = r.get("methods", {}).get(method, {})
        add(label, r, m.get("hits"), m.get("verified"), m.get("pending"))
    for directory, method, label in (
        ("v44_ratings_prospective", "ratings_blend", "V44 ratings"),
        ("v44_fresh_history_study_v2", "fresh_blend", "V44 fresh history"),
    ):
        r = get(directory + "/performance.json")
        m = r.get("comparisons", {}).get(method, {})
        add(label, r, m.get("hits"), m.get("pairs"), r.get("counts", {}).get("pending"))
    r = get("professional_double_shadow/performance.json")
    add("Professional Optimizer", r, r.get("hits"), r.get("verified_sets"), r.get("pending_sets"))
    return out


RECHECK = "Newest model re-check (after the match)"
RECHECK_PAIRS = "Newest model re-check of earlier pairs"


def recheck_rows(base):
    """The newest model re-run on games and doubles that were already settled.

    Shown apart and labelled: it was made after the matches (with pre-kickoff
    odds and earlier-days weights), so it is never a locked prediction and never
    counts toward any live hit rate.
    """
    rc = read(Path(base) / "v51" / "recheck.json")
    out = []

    def add(model, kind, day, teams, finals, lines, hit, note=""):
        if not isinstance(day, str) or not isinstance(hit, bool):
            return
        out.append({"model": model, "kind": kind, "day": day, "teams": teams, "finals": finals,
                    "lines": lines, "hit": hit, "status": "rechecked", "official": False, "recheck": True,
                    "role": "recheck", "role_text": ROLE_TEXT["recheck"], "original_official": None,
                    "note": note, "line_count": len(lines)})

    for row in rc.get("own_double", []):
        add(RECHECK, "Exact five", row.get("day"), row.get("teams", []), row.get("actual", []),
            row.get("v51_five", []), row.get("five_hit"))
        add(RECHECK, "Exact ten", row.get("day"), row.get("teams", []), row.get("actual", []),
            row.get("v51_ten", []), row.get("ten_hit"))
    for row in rc.get("pairs", []):
        note = "Same pair as " + str(row.get("source"))
        add(RECHECK_PAIRS, "Exact five", row.get("day"), row.get("teams", []), row.get("actual", []),
            row.get("v51_five", []), row.get("v51_five_hit"), note)
        add(RECHECK_PAIRS, "Exact ten", row.get("day"), row.get("teams", []), row.get("actual", []),
            row.get("v51_ten", []), row.get("v51_ten_hit"), note)
    for row in rc.get("own_single", []):
        add(RECHECK, "Single match seven scores", row.get("day"), [row.get("teams", "?")], [row.get("actual")],
            row.get("v51_seven", []), row.get("hit"))
    for row in rc.get("games", []):
        add(RECHECK, "Single exact score", row.get("day"), [f"{row.get('home_team')} v {row.get('away_team')}"],
            [row.get("actual")], [row.get("v51_top")] if row.get("v51_top") else [], row.get("v51_hit"),
            "Earlier locked score " + str(row.get("original_top")))
    return out


def archive(root, *, now=None, finals=None):
    root = Path(root)
    base = root / "v47_pro_five"
    status = read(base / "status.json")
    rows = []

    def flag(folder, day):
        """The record's own 'official' flag, exactly as stored (None when absent)."""
        if not folder:
            return None
        return read(base / folder / (day + ".json")).get("official")

    def add(label, kind, row, arm=None, lines=None, official=False, series=None, folder=None, role=None):
        if not isinstance(row, dict) or not isinstance(row.get("day"), str):
            return
        if series in (website_routing.V48_DAILY, website_routing.V51_BIG, website_routing.V52_BIG,
                      website_routing.V56_BIG):
            shown = website_routing.shows(series, row["day"])
            role = "website_daily" if shown else "earlier_daily_series"
            official = shown
        role = role or ("website_daily" if official else "research")
        arm = row if arm is None else arm
        if not isinstance(arm, dict):
            return
        fixtures = row.get("fixtures") or ([row["fixture"]] if row.get("fixture") else [])
        teams = [f"{f.get('home_team', '?')} v {f.get('away_team', '?')}" for f in fixtures
                 if isinstance(f, dict)]
        if not teams:
            return
        finals = row.get("actual_scores") or ([row["actual_score"]] if row.get("actual_score") else [])
        state = row.get("status", "pending")
        # Older snapshots may grade an early elimination before the second final arrives.
        if (kind in ("Exact five", "Exact ten") and state == "verified"
                and (len(finals) != 2 or not all(isinstance(score, str) and score for score in finals))):
            state = "pending"
        hit = arm.get("hit")
        # Only explicitly verified graded rows can count as hits or misses.
        hit = hit if state == "verified" and isinstance(hit, bool) else None
        combinations = score_lines(lines if lines is not None else arm.get("lines", row.get("five_doubles")))
        rows.append({"model": label, "kind": kind, "day": row["day"], "teams": teams,
                     "finals": finals, "lines": combinations, "hit": hit,
                     "status": state, "official": official, "role": role, "role_text": ROLE_TEXT.get(role, role),
                     "original_official": flag(folder, row["day"]),
                     "line_count": row.get("line_count", len(combinations))})

    def both(label, report, official=False, series=None, folder=None, role=None):
        for row in report.get("rows", []):
            for key, kind in (("five", "Exact five"), ("ten", "Exact ten")):
                if isinstance(row.get(key), dict):
                    add(label, kind, row, row[key], official=official, series=series, folder=folder, role=role)

    for row in status.get("record", {}).get("rows", []):
        add("V47 separate pair", "Exact five", row)
    pair = status.get("pair_record", {})
    both("V48 daily pair", pair, series=website_routing.V48_DAILY, folder="pair_sets")
    for row in pair.get("rows", []):
        arm = row.get("bookmaker_challenger")
        if isinstance(arm, dict):
            saved = read(base / "pair_sets" / (row["day"] + ".json"))
            add("V48 bookmaker challenger", "Exact five", row, arm,
                (saved.get("bookmaker_challenger") or {}).get("lines", []))
    both("V49", status.get("v49_record", {}), folder="v49_sets")
    v50 = status.get("v50_record", {})
    for key, label, folder in (("big", "V50 Big Games", "v50_big_sets"), ("strong", "V50 Strong Teams", "v50_strong_sets"),
                               ("cl_pro", "V50 Champions League Pro", "v50_cl_pro_sets")):
        both(label, v50.get(key, {}), folder=folder, role="comparison" if key == "strong" else None)
    v51 = read(base / "v51" / "status.json").get("record", {})
    # V51 doubles: graded here from the frozen records with the same grader the website
    # uses (v51_settle), so the two can never disagree about one record.
    try:
        from datetime import datetime, timezone
        import v51_full_evidence as F
        import v51_settle
        now = now or datetime.now(timezone.utc)
        import v52_live as F52
        for folder, label, series in ((F.SET_DIR, "V51 Full Evidence", website_routing.V51_BIG),
                                      (F.WORLD_DIR, "V51 Full Evidence worldwide", None),
                                      (F52.SET_DIR, "V52 Calibrated Ensemble", website_routing.V52_BIG),
                                      (F52.WORLD_DIR, "V52 Calibrated Ensemble worldwide", None)):
            for row in v51_settle.grade_pair_dir(root, folder, now, finals)[0]:
                shown = label
                if folder in (F52.SET_DIR, F52.WORLD_DIR):
                    rec = read(base / folder / (row["day"] + ".json"))
                    if (rec.get("v525_primary") or {}).get("status") == "v525_primary":
                        shown = "V52.5" + (" worldwide" if folder == F52.WORLD_DIR else "")
                if row["status"] == "pending" and all(F52.V.utc(f["kickoff_utc"]) > now
                                                       for f in row["fixtures"]):
                    row = dict(row, status="locked")
                both(shown, {"rows": [row]}, series=series, folder=folder)
    except Exception:  # noqa: BLE001  fall back to the live loop's snapshot
        both("V51 Full Evidence", v51, series=website_routing.V51_BIG, folder="v51_sets")
        both("V51 Full Evidence worldwide", v51.get("worldwide", {}) if isinstance(v51, dict) else {},
             folder="v51_world_sets")
    # V56 five-line decisions: the website's daily exact five from V56_FROM_DAY (owner, 21 Dec
    # 2026). Read-only, graded with the same rules as the main screen (v56_official).
    try:
        from datetime import datetime, timezone
        import v56_official
        for row in v56_official.rows(root, now or datetime.now(timezone.utc), finals):
            if "fixtures" not in row:      # skipped or failed its checks: no lines to list
                continue
            graded = {"day": row["day"], "fixtures": row["fixtures"], "status": row["status"],
                      "actual_scores": row["actual_scores"] or []}
            add(website_routing.five_label(row["day"], row.get("record")), "Exact five", graded, {"hit": row["hit"]}, lines=row["lines"],
                series=website_routing.V56_BIG)
    except Exception:  # noqa: BLE001  the archive never depends on the V56 records
        pass
    for row in ((v51.get("single") or {}) if isinstance(v51, dict) else {}).get("rows", []):
        if isinstance(row, dict) and isinstance(row.get("seven"), dict):
            add("V51 Full Evidence single", "Single match seven scores", row, row["seven"])
    for row in read(root / "v45_daily_selection" / "status.json").get("rows", []):
        add("V45 daily selection", "Exact five", row)
    for row in status.get("result_record", {}).get("rows", []):
        add("V47 Result Five", "Win / draw / loss double", row)
    for row in status.get("exact70_record", {}).get("rows", []):
        saved = read(base / "exact70_sets" / (row["day"] + ".json"))
        add("V47 expanded exact", "Expanded exact (more than five)", row,
            lines=saved.get("lines", []))
    for row in status.get("v49_seven_record", {}).get("rows", []):
        if isinstance(row.get("seven"), dict):
            add("V49 single match", "Single match seven scores", row, row["seven"])
    for row in v50.get("board", {}).get("rows", []):
        seven = row.get("seven")
        if isinstance(seven, dict):
            add("V50 Big Game single", "Single match seven scores",
                {**seven, "day": row.get("day")})

    rows += recheck_rows(base)
    rows.sort(key=lambda row: (row["day"], row["model"], row["kind"]), reverse=True)
    summaries = {}
    for row in rows:
        key = (row["model"], row["kind"])
        summary = summaries.setdefault(key, {"model": key[0], "kind": key[1],
                                             "wins": 0, "losses": 0, "pending": 0, "void": 0,
                                             "recheck": bool(row.get("recheck"))})
        if row["hit"] is True:
            summary["wins"] += 1
        elif row["hit"] is False:
            summary["losses"] += 1
        elif row["status"] == "void":
            summary["void"] += 1
        else:
            summary["pending"] += 1
    for summary in summaries.values():
        n = summary["wins"] + summary["losses"]
        summary["rate"] = round(100 * summary["wins"] / n, 1) if n else None
    return {"rows": rows, "summaries": list(summaries.values()),
            "older_summaries": older_summaries(root),
            "checked_at": (status.get("capture") or {}).get("checked_at_utc")}
