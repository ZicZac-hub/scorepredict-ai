"""V52 historical audit: V1-V51 version registry, measured records, failures and bugs.

Read-only over every frozen record. Writes (``research/v52/``):

* ``version_registry.json`` - every version number 1-52: documents, code, data
  folders, pull requests, frozen series, measured record, evidence class, and
  "unrecoverable" where nothing was archived (never an invented number);
* ``historical_audit.json`` / ``historical_audit.md`` - per series: verified
  frozen five doubles, hits, model-expected hits, pending, quarantined; every-game
  exact-score, top-seven and win/draw/loss records; low- and high-score accuracy;
* ``failure_analysis.json`` - every settled lost daily/research double classified
  (``v52_failures``);
* ``regressions_2026_12_12_13.md`` / ``.json`` - the owner's mandatory regression
  investigations (Auxerre v Toulouse, Elche v Sevilla, Cagliari v Venezia,
  Como v Bologna);
* ``bug_registry.json`` - confirmed software bugs, where they were found, their
  status and regression test.

Original prospective records, revisions, replays and unselected candidates are
kept apart (``exact_five_history`` categories). Nothing is rewritten.
"""
from collections import defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re

import numpy as np

REPO = Path(__file__).resolve().parent
OUT = REPO / "research" / "v52"
MAX_VERSION = 52

# Curated one-line methodology for the versions whose design is documented in this
# repository (from their own documents and pull requests; see "documents" per version).
METHOD = {
    6: "Reference upgrade: original, balanced and diversified five-double selections (legacy_v6 archive).",
    7: "Shared evidence ledger and daily double revisions (v7_revision rows).",
    8: "V8 ensemble (market + statistical model keys v8 / v8_near): the long-running baseline five double.",
    9: "Market-implied exact-score model (MARKET_MODEL_V9.md).",
    10: "Multi-market blend and verified-feature prospective ledger (V10_UPGRADE.md).",
    11: "Fresh scores and doubles (V11_FRESH_SCORES_AND_DOUBLES.md).",
    12: "Exact-score calibration (V12_SCORE_CALIBRATION.md).",
    13: "Hybrid five doubles: diversified line selection (V13_HYBRID_FIVE_DOUBLES.md).",
    14: "Robust five-double selection and accuracy research (V14_*).",
    15: "Six-AI double accuracy audit, AI-assisted challenger (V15_*).",
    16: "Original-pair research upgrade and paired AI evidence (V16_*).",
    17: "Evidence-confidence research (V17_*).",
    18: "Real-accuracy evidence audit (V18_*).",
    19: "Verified match intelligence (V19_*).",
    21: "Research pipeline: provider evidence, bivariate Poisson / negative binomial / Poisson-marginal arms (V21_*).",
    22: "Evidence models with AI gate and calibration (v22_*).",
    23: "Market goal research and market-form model (V23_*).",
    24: "Broad market data capture (V24_*).",
    25: "Anchored score research, pro-analyst validation, robust five (V25_*).",
    26: "Chronological calibration (V26_*).",
    27: "Full-slate pair selection (V27_*).",
    28: "Independent pair trial: quality selection vs robustness control (V28_*).",
    29: "Pair sensitivity and readiness (V29_*).",
    30: "Full-slate ranking audit (V30_*).",
    31: "Original slate result coverage (V31_*).",
    32: "Rank discrimination research (V32_*).",
    33: "Early settled rank checkpoints (V33_*).",
    34: "Score-error research (V34_*).",
    35: "Continuous challengers: high/low-goal tilts, temperature, anchored blend (v35_*).",
    36: "Prospective challengers: tail shift and tail temperature (v36_*).",
    37: "Sparse-history research (v37_*).",
    38: "Conditional margin challenger (v38_*).",
    39: "Poisson-marginal challenger (v39_*).",
    40: "Poisson xG ablation (v40_*).",
    41: "Unified ensemble trial (v41_*).",
    42: "Late research trials: high/low goal, upset sensitivity, wide margin (v42_*).",
    43: "Daily same-pair prediction and replay (v43_*).",
    44: "Ratings, fresh history, Bayesian rate calibration and recovery studies (v44_*).",
    45: "Daily evidence selection, lineups, market capture, provider health (V45_*).",
    46: "Shared match pace research (v46_*).",
    47: "Pro five doubles: bookmaker-calibrated exact scores, post-line-up re-pricing, worldwide pool (V47_*).",
    48: "One pair a day: Bet 1 top five + Bet 2 top ten, money check, dossier (V48_*).",
    49: "Dixon-Coles-smoothed bookmaker scores, skip clear favourite's 2-0, Seven (V49_*).",
    50: "Big games, Champions League Pro, strong teams, match board (v50_*).",
    51: "Full evidence: market pooled with team history, home/away, Elo, H2H, similar opponents, rest; "
        "fitted weights; shared 60-minute lock (V51_*).",
    52: "V51 grid + chronologically validated Dixon-Coles pool layer; low/high-goal engines; registered "
        "five-line arms A-G; early elimination; result-queue repair (V52_UPGRADE.md).",
}

_VNUM = re.compile(r"(?:^|[^0-9A-Za-z])[Vv](\d{1,2})(?![0-9])")


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


_LEAD = re.compile(r"^(?:RESEARCH_)?[Vv](\d{1,2})(?:_|\.|$)")
_TITLE = re.compile(r"\bV(\d{1,2})\b")


def _versions_in(name, *, title=False):
    """Version numbers a file, folder or pull-request title belongs to.

    A leading token (``v45_...``, ``V51_AUDIT.md``, ``RESEARCH_V8.md``) is the version; a
    later ``_v2`` / ``v4`` is a protocol or point revision of it, not version 2 or 4.
    Without a leading token, a ``_vN`` suffix counts only for N >= 6 (``smart_double_v8``),
    because suffixes v1-v5 in this repository are study revisions. Pull-request titles
    count upper-case ``VN`` tokens only (``V51 v4`` is version 51)."""
    if title:
        found = {int(m) for m in _TITLE.findall(name) if 1 <= int(m) <= MAX_VERSION}
        return {n for n in found if n >= 6} or found if any(n >= 6 for n in found) else found
    lead = _LEAD.match(name)
    if lead:
        n = int(lead.group(1))
        return {n} if 1 <= n <= MAX_VERSION else set()
    return {int(m) for m in _VNUM.findall(name) if 6 <= int(m) <= MAX_VERSION}


def _series_version(series):
    s = str(series)
    if s.startswith("legacy_v6"):
        return 6
    if s.startswith("pro_study") or s in ("professional", "smart_double"):
        return None          # professional paired studies: versioned by study, not by V-number
    m = re.match(r"v(\d+)", s)
    return int(m.group(1)) if m else None


def _first_paragraph(path):
    try:
        for block in Path(path).read_text(encoding="utf-8").split("\n\n"):
            t = " ".join(x.strip() for x in block.splitlines() if x.strip() and not x.startswith("#"))
            if len(t) > 40 and not t.startswith("|"):
                return t[:400]
    except OSError:
        return None
    return None


# --------------------------------------------------------------- archive

def archive(root):
    import exact_five_history as E
    rows, retro, _ = E.collect(root, None)
    return rows, retro


def _tally(rows):
    out = {"frozen": len(rows), "verified": 0, "five_hits": 0, "ten_hits": 0, "ten_verified": 0,
           "expected_five_hits": 0.0, "pending": 0, "void": 0, "quarantined": 0, "days": set()}
    for r in rows:
        st = r["settlement"]
        out["days"].add(r.get("day"))
        if st["status"] == "verified":
            out["verified"] += 1
            out["five_hits"] += bool(st.get("five_hit"))
            if r.get("ten"):
                out["ten_verified"] += 1
                out["ten_hits"] += bool(st.get("ten_hit"))
            try:
                out["expected_five_hits"] += float(r.get("coverage5") or 0.0)
            except (TypeError, ValueError):
                pass
        elif st["status"] == "pending":
            out["pending"] += 1
        elif st["status"] == "void":
            out["void"] += 1
        elif st["status"] == "quarantined":
            out["quarantined"] += 1
    out["days"] = len(out["days"])
    out["expected_five_hits"] = round(out["expected_five_hits"], 3)
    n = out["verified"]
    if n:
        p = out["five_hits"] / n
        z = 1.96
        den = 1 + z * z / n
        centre = (p + z * z / (2 * n)) / den
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
        out["five_hit_rate"] = round(p, 4)
        out["five_hit_rate_95"] = [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]
    return out


def series_table(rows):
    by = defaultdict(list)
    for r in rows:
        by[(r["series"], r["category"])].append(r)
    out = []
    for (series, cat), rs in sorted(by.items()):
        t = _tally(rs)
        out.append({"series": series, "category": cat, "version": _series_version(series),
                    "method": rs[0].get("method"), **t})
    return out


def matched(rows, base_series=("v48_daily", "v51_big", "v8_auto")):
    """Same fixture pairs (identical pair_key), both verified: hits of each series."""
    by_key = defaultdict(dict)
    for r in rows:
        if r["settlement"]["status"] == "verified" and r["category"] in ("daily", "frozen_research"):
            by_key[r["pair_key"]].setdefault(r["series"], r)
    out = {}
    for base in base_series:
        comp = defaultdict(lambda: {"pairs": 0, "series_hits": 0, "base_hits": 0})
        for key, s in by_key.items():
            if base not in s:
                continue
            for name, r in s.items():
                if name == base:
                    continue
                c = comp[name]
                c["pairs"] += 1
                c["series_hits"] += bool(r["settlement"].get("five_hit"))
                c["base_hits"] += bool(s[base]["settlement"].get("five_hit"))
        out[base] = {k: v for k, v in sorted(comp.items())}
    return out


# --------------------------------------------------------------- every game

def game_records(root, now):
    import v47_pro_five as V
    import v51_full_evidence as F
    finals = V._results(root)
    out = {}
    try:
        import v52_live
        sources = (("v51_every_game", F.grade_games(root, now, finals, from_day="0000"), "v51_prediction", "v51_grid"),
                   ("v52_every_game", v52_live.E.grade_games(root, now, finals, from_day="0000"), "v52_prediction",
                    "v52_grid"))
    except Exception:  # noqa: BLE001
        sources = (("v51_every_game", F.grade_games(root, now, finals, from_day="0000"), "v51_prediction", "v51_grid"),)
    for name, graded, pkey, gkey in sources:
        done = [g for g in graded if g["final"] not in (None, "void")]
        top1 = top7 = wdl = low_obs = high_obs = 0
        low_exp = high_exp = top1_exp = 0.0
        for g in done:
            pred = g["record"].get(pkey) or {}
            if not pred:
                continue
            h, a = map(int, g["final"].split("-"))
            tops = [x["score"] for x in pred["top_scores"]]
            top1 += tops[0] == g["final"]
            top7 += g["final"] in tops
            top1_exp += pred["top_scores"][0]["probability"]
            pick = max(("home", pred["home_win"]), ("draw", pred["draw"]), ("away", pred["away_win"]),
                       key=lambda x: x[1])[0]
            wdl += pick == ("home" if h > a else "away" if h < a else "draw")
            grid = np.asarray(g["record"].get(gkey) or [], dtype=float)
            if grid.size:
                tot = np.add.outer(np.arange(grid.shape[0]), np.arange(grid.shape[1]))
                low_exp += float(grid[tot <= 1].sum())
                high_exp += float(grid[tot >= 4].sum())
            low_obs += (h + a) <= 1
            high_obs += (h + a) >= 4
        n = len(done)
        out[name] = {"locked": len(graded), "verified": n, "pending": sum(g["final"] is None for g in graded),
                     "void": sum(g["final"] == "void" for g in graded),
                     "exact_top_score_hits": top1, "expected_top_score_hits": round(top1_exp, 2),
                     "top_seven_hits": top7, "win_draw_loss_correct": wdl,
                     "win_draw_loss_accuracy": round(wdl / n, 4) if n else None,
                     "low_score_0_or_1_goals": {"expected": round(low_exp, 1), "observed": low_obs},
                     "high_score_4_plus_goals": {"expected": round(high_exp, 1), "observed": high_obs}}
    return out


# --------------------------------------------------------------- registry

def registry(root, rows, prs):
    md = sorted(p.name for p in REPO.glob("*.md"))
    py = sorted(p.name for p in REPO.glob("*.py"))
    data = sorted(p.name for p in (REPO / "data").iterdir() if p.is_dir())
    data += sorted("research/" + p.name for p in (REPO / "data" / "research").iterdir()
                   if p.is_dir()) if (REPO / "data" / "research").exists() else []
    data += sorted("v47_pro_five/" + p.name for p in (REPO / "data" / "v47_pro_five").iterdir() if p.is_dir())
    table = series_table(rows)
    out = []
    for n in range(1, MAX_VERSION + 1):
        docs = [x for x in md if n in _versions_in(x)]
        code = [x for x in py if n in _versions_in(x)]
        folders = [x for x in data if n in _versions_in(x.split("/")[-1])]
        pr = [{"number": p["number"], "title": p["title"], "merged": bool(p.get("merged_at"))}
              for p in prs if n in _versions_in(p["title"], title=True)]
        series = [s for s in table if s["version"] == n]
        original = [s for s in series if s["category"] in ("daily", "frozen_research")]
        verified = sum(s["verified"] for s in original)
        hits = sum(s["five_hits"] for s in original)
        expected = round(sum(s["expected_five_hits"] for s in original), 3)
        recoverable = bool(docs or code or folders or pr or series)
        entry = {"version": n, "methodology": METHOD.get(n) or (_first_paragraph(REPO / docs[0]) if docs else None),
                 "documents": docs, "code": code[:40], "code_files": len(code), "data_folders": folders[:40],
                 "pull_requests": pr, "frozen_series": [{k: s[k] for k in ("series", "category", "frozen", "verified",
                                                                          "five_hits", "ten_hits", "pending",
                                                                          "quarantined", "expected_five_hits")}
                                                         for s in series],
                 "original_prospective_five_doubles": {"verified": verified, "hits": hits,
                                                       "model_expected_hits": expected},
                 "status": ("recoverable" if series else "documented_no_frozen_five_double_archive"
                            if recoverable else "unrecoverable"),
                 "evidence_class": ("original prospective frozen records" if original else
                                    "documents / code only" if recoverable else "none found")}
        if n == 52:
            entry["status"] = "this version"
        out.append(entry)
    return out


# --------------------------------------------------------------- regressions

REGRESSIONS = (("2026-12-12", ("Auxerre", "Elche")), ("2026-12-13", ("Cagliari", "Como")))


def regressions(root, now):
    import v47_pro_five as V
    import v51_settle
    import v52_failures as FA
    import v52_model as L
    finals = V._results(root)
    graded = {r["day"]: r for r in v51_settle.grade_pair_dir(root, "v51_sets", now, finals)[0]}
    rep = _read(Path(root) / V.OUT_NAME / "v52" / "research.json") or {}
    fits = ((rep.get("summary") or {}).get("walk_forward_fits")) or {}
    out = []
    for day, _ in REGRESSIONS:
        rec = _read(Path(root) / V.OUT_NAME / "v51_sets" / f"{day}.json")
        row = graded.get(day)
        if not rec or not row:
            continue
        entry = {"day": day, "record": f"data/{V.OUT_NAME}/v51_sets/{day}.json", "version": rec.get("version"),
                 "status": row["status"], "actual_scores": row["actual_scores"],
                 "early_elimination": row.get("early_elimination"),
                 "five_lines": [[x["score1"], x["score2"], round(x["joint_probability"], 5)]
                                for x in rec["five"]["lines"]],
                 "five_coverage": round(rec["five"]["estimated_coverage"], 4), "legs": []}
        for leg, state in zip(rec["fixtures"], row["legs"]):
            g = np.asarray(leg["v51_grid"], dtype=float)
            mk = np.asarray(leg["market_grid"], dtype=float)
            item = {"match": f"{leg['home_team']} v {leg['away_team']}", "fixture_id": leg["fixture_id"],
                    "kickoff_utc": leg["kickoff_utc"], "result_state": state,
                    "v51_top_seven": [[L.label(s), round(p, 4)] for s, p in L.top_cells(g, 7)],
                    "market_top_seven": [[L.label(s), round(p, 4)] for s, p in L.top_cells(mk, 7)],
                    "expected_goals": [round(x, 2) for x in __import__("v51_model").expected_goals(g)],
                    "lineups_at_lock": ((leg.get("v51_evidence") or {}).get("lineups") or {}).get("found"),
                    "evidence_missing": ((leg.get("v51_evidence") or {}).get("evidence_quality") or {}).get("missing")}
            if state.get("score"):
                c = FA._cell(state["score"])
                item["actual_rank_v51"], item["actual_probability_v51"] = FA.leg_rank(g, c)
                item["actual_rank_market"], item["actual_probability_market"] = FA.leg_rank(mk, c)
            entry["legs"].append(item)
        if row["status"] == "verified":
            entry["analysis"] = FA.analyse(rec, row["actual_scores"], root=root, cutoff=now)
        # Retrospective reconstruction (labelled, never a prediction): the V52 layer fitted
        # only on settled days before this day, applied to the frozen V51 grids.
        prior = [d for d in fits if d < day]
        if prior:
            params = fits[max(prior)]["params"]
            grids = []
            for leg in rec["fixtures"]:
                q51 = np.asarray(leg["v51_grid"], dtype=float)
                mk = np.asarray(leg["market_grid"], dtype=float)
                dc = L.dc_grid_from_probs({(h, a): float(mk[h, a]) for h in range(mk.shape[0])
                                           for a in range(mk.shape[1]) if mk[h, a] > 0})
                grids.append((q51, L.apply(q51, {"dc": dc, "nb": q51, "biv": q51}, params)))
            arms = L.selection_arms(grids[0][1], grids[1][1], q51a=grids[0][0], q51b=grids[1][0])
            actual = row["actual_scores"]
            entry["retrospective_v52_reconstruction"] = {
                "label": "Made after the matches with the V52 layer fitted only on settled days before this day, "
                         "applied to the frozen V51 grids. Research only: never a prediction, never counted.",
                "layer_params": params,
                "arms": {k: {"five": [[L.label(a), L.label(b)] for a, b in v],
                             "would_contain_actual_pair": (None if None in actual else
                                                           list(actual) in [[L.label(a), L.label(b)] for a, b in v])}
                         for k, v in arms.items()}}
        out.append(entry)
    return out


def regressions_md(regs):
    lines = ["# Mandatory regression investigations: 12 and 13 December 2026 (Sydney)", "",
             "Only evidence frozen before each lock is used to explain the misses. The known results never "
             "change an original prediction or turn a loss into a claimed win.", ""]
    for e in regs:
        lines += [f"## {e['day']} ({e['version']}, {e['status']})", "",
                  f"Five lines (joint chance): {', '.join(f'{a} & {b} ({p:.2%})' for a, b, p in e['five_lines'])}; "
                  f"total {e['five_coverage']:.2%}.", ""]
        for leg in e["legs"]:
            st = leg["result_state"]
            score = st.get("score") or f"awaiting verified result ({st.get('reason')})"
            lines.append(f"* **{leg['match']}**: {score}. V51 top seven: "
                         + ", ".join(f"{s} {p:.1%}" for s, p in leg["v51_top_seven"]) + ".")
            if leg.get("actual_rank_v51"):
                lines.append(f"  Real score ranked {leg['actual_rank_v51']} in V51 ({leg['actual_probability_v51']:.1%}) "
                             f"and {leg['actual_rank_market']} in the market base ({leg['actual_probability_market']:.1%}). "
                             f"Expected goals {leg['expected_goals'][0]}-{leg['expected_goals'][1]}. "
                             f"Line-ups at the lock: {'yes' if leg['lineups_at_lock'] else 'no'}.")
        if e.get("early_elimination", {}).get("five") and e["status"] == "pending":
            lines.append("")
            lines.append("Five-double lost — second match awaiting final settlement.")
        a = e.get("analysis")
        if a:
            lines += ["", f"Categories: {', '.join(a['categories'])}. Real pair ranked "
                      f"{(a.get('combination') or {}).get('rank')} among all joint scores."]
        rc = e.get("retrospective_v52_reconstruction")
        if rc:
            hits = [k for k, v in rc["arms"].items() if v["would_contain_actual_pair"]]
            lines += ["", "Retrospective V52 reconstruction (research only, not a prediction): "
                      + (f"arms that would have contained the real pair: {', '.join(hits)}." if hits else
                         "no registered arm would have contained the real pair.")]
        lines.append("")
    lines += ["## Why 13 Dec's 0-0 was ranked fourth but on no line", "",
              "Under the maximum-probability rule a line's chance is the product of its two scores' chances. "
              "Cagliari 1-1 was the most likely single score of either game (13.7%), so it paired with Como's "
              "four most likely scores (1-0, 1-1, 2-0, 2-1, 10-12% each) before any combination using Cagliari's "
              "fourth score (0-0, 9.7%) could beat them: 0-0 with Como's best score is about 1.2%, below the fifth "
              "line. Four lines therefore depended on one Cagliari outcome. This is what the grids implied, not a "
              "software fault. Capping concentration (arms B and B3) was tested on 4,800 unseen same-day pairs and "
              "lowered the hit rate (cap 2: -0.77 points per day, 95% range -1.44 to -0.27), so V52 reports "
              "concentration but does not cap it. A 0-0 at about 10% is an ordinary outcome: such a score comes in "
              "about one game in ten.", ""]
    return "\n".join(lines)


# --------------------------------------------------------------- failures and bugs

def failure_analysis(root, rows, now):
    import v47_pro_five as V
    import v52_failures as FA
    out, counts = [], defaultdict(int)
    for r in rows:
        if r["category"] not in ("daily", "frozen_research"):
            continue
        st = r["settlement"]
        if st["status"] != "verified" or st.get("five_hit"):
            continue
        rec = _read(Path(root) / r["path"]) if r.get("path") else None
        lines = [list(x) for x in (r.get("lines") or [])[:5]]
        finals = st.get("finals") or []
        if rec and rec.get("fixtures") and any(f.get("v51_grid") or f.get("v52_grid") or f.get("market_grid")
                                              for f in rec["fixtures"]):
            res = FA.analyse(rec, finals, lines=lines)
        else:
            res = {"hit": False, "lines": lines, "actual": finals, "legs": [],
                   "categories": ["combination_outside_selected_lines"] + (
                       ["excessive_score_concentration"] if _concentrated(lines, finals) else []),
                   "note": "no frozen grid in this record: line-based categories only"}
        for c in res["categories"]:
            counts[c] += 1
        out.append({"series": r["series"], "day": r.get("day"), "path": r.get("path"),
                    "categories": res["categories"], "actual": finals,
                    "combination": res.get("combination"), "legs": res.get("legs")})
    return {"settled_lost_frozen_doubles": len(out), "category_counts": dict(sorted(counts.items())), "rows": out}


def _concentrated(lines, finals):
    for i in (0, 1):
        c = defaultdict(int)
        for l in lines:
            c[l[i]] += 1
        for s, n in c.items():
            if n >= 4 and i < len(finals) and finals[i] != s:
                return True
    return False


BUGS = [
    {"id": "V52-B01", "severity": "high", "area": "result settlement",
     "title": "Finals starve once V47's 60-request live bucket is spent",
     "evidence": "data/v47_pro_five/requests/2026-12-12.json: live 60/60 while the daily bucket had 265 left; "
                 "status capture 'live_request_budget_used'; Cagliari v Venezia (FT ~15:55 UTC) last tried 16:02, "
                 "stored by another workflow at 20:13 UTC; Teuta v Dinamo Tirana still missing at 21:05.",
     "fix": "v47_pro_five: finals fall back to the daily bucket (kind 'finals', at most 60 a day); pricing never can.",
     "status": "fixed in V52", "regression_test": "tests/test_v52.py::test_finals_fall_back_to_the_daily_bucket"},
    {"id": "V52-B02", "severity": "medium", "area": "result settlement / website",
     "title": "No early-elimination state: a double already lost after its first verified leg showed "
              "'Awaiting verified result' until the second leg settled",
     "evidence": "13 Dec V51 double: Cagliari 0-0 verified 20:13 UTC rules out all five lines; Como v Bologna pending.",
     "fix": "v51_settle.eliminated / early_elimination per bet; website shows 'Five-double lost — second match "
            "awaiting final settlement.' and keeps it pending (never counted until both legs are verified).",
     "status": "fixed in V52", "regression_test": "tests/test_v52.py::test_early_elimination_is_separate_from_settlement"},
    {"id": "V52-B03", "severity": "medium", "area": "model maths",
     "title": "Log-linear layer turned a whole grid into NaN when a component grid had an exact zero cell",
     "evidence": "Reconstruction of 12-13 Dec from frozen grids rounded to 6 decimals: log(0) at weight 0 gave NaN.",
     "fix": "v52_model: every component floored and renormalised; only non-zero terms computed; non-finite raises "
            "and the live leg falls back to V51's grid (recorded).",
     "status": "fixed before release", "regression_test": "tests/test_v52.py::test_zero_cells_never_make_nan"},
    {"id": "V52-B04", "severity": "medium", "area": "result queue",
     "title": "Result queue and re-check knew only V51 folders",
     "evidence": "v47_worldwide.due_results and result_recheck.PRIORITY_DIRS listed v51_* only.",
     "fix": "V52 folders added ahead of V51's (headline pairs first).",
     "status": "fixed in V52", "regression_test": "tests/test_v52.py::test_v52_records_are_in_the_result_queue"},
    {"id": "V52-O01", "severity": "info", "area": "xG evidence",
     "title": "'Zero actual xG' is Sportmonks xG only; API-Football provider xG is collected but carries weight 0",
     "evidence": "data/v47_pro_five/v51/research.json: xg (Sportmonks) 6 training games; xg_provider tested on 956 "
                 "unseen games: log-loss change -0.00213 (95% -0.00503 to -0.00028), i.e. worse than the market, "
                 "so its weight stays 0. 13 Dec legs carry provider xG from 6-10 games per side.",
     "fix": "None needed in V52: weight 0 is the validated decision. Sportmonks fixture xG remains unavailable on the "
            "existing plan.", "status": "investigated; Sportmonks part unresolved (provider plan)",
     "regression_test": None},
    {"id": "V52-O02", "severity": "info", "area": "line-ups",
     "title": "Confirmed line-ups are usually missing at the 60-minute lock",
     "evidence": "13 Dec V51 legs: lineups found = false for both; API-Football publishes 20-40 minutes before kickoff.",
     "fix": "The owner's 60-minute lock is kept (not changed without authorisation); the 40-minute lock is a "
            "registered V51 shadow arm sealed until 13 Mar 2027.", "status": "known limitation", "regression_test": None},
    {"id": "V51-B01..B13", "severity": "various", "area": "lock, settlement, collection",
     "title": "V51 v3 late-lock, as-of evidence, kickoff policy, GOAL matching, percent parsing, line-up and history "
              "bugs", "evidence": "V51_AUDIT.md section 2", "fix": "fixed in V51 v4/v5", "status": "fixed (V51)",
     "regression_test": "tests/test_v51_lock.py, tests/test_v51_settle.py, tests/test_v51_data_checks.py"},
]


# --------------------------------------------------------------- main

def _md(audit):
    lines = ["# V52 historical audit: V1-V51 frozen records, measured", "",
             f"Generated {audit['generated_at_utc']}. Read-only over every frozen record. Original prospective "
             "records (daily picks and frozen research) are kept apart from revisions, replays and unselected "
             "candidates. A pending result is never a loss; quarantined rows are never counted.", "",
             "## Exact five doubles by series (original prospective records)", "",
             "| Series | Version | Category | Frozen | Verified | Five hits | Hit rate (95%) | Model-expected hits | "
             "Ten hits | Pending | Quarantined |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in audit["series"]:
        if s["category"] not in ("daily", "frozen_research"):
            continue
        rate = (f"{s['five_hit_rate']:.1%} ({s['five_hit_rate_95'][0]:.0%}-{s['five_hit_rate_95'][1]:.0%})"
                if s.get("five_hit_rate") is not None else "-")
        lines.append(f"| {s['series']} | {s['version'] or '-'} | {s['category']} | {s['frozen']} | {s['verified']} | "
                     f"{s['five_hits']} | {rate} | {s['expected_five_hits']} | {s['ten_hits']}/{s['ten_verified']} | "
                     f"{s['pending']} | {s['quarantined']} |")
    tot = audit["totals"]
    lines += ["", f"All original prospective five doubles: {tot['verified']} verified, {tot['five_hits']} hits "
                  f"(model expected {tot['expected_five_hits']}).", "",
              "Read with care: research arms of one study were frozen on the SAME fixture pairs, so their rows "
              "are not independent trials, and one lucky pair counts once per arm. Model-expected hits of 0.0 mean "
              "the record stored no line probabilities. Only the daily series (one pick a day) is a clean "
              "prospective record.", "",
              "## Every-game predictions (locked write-once)", "",
              "| Series | Verified | Exact top score | Expected | Top seven | Win/draw/loss correct | 0-1 goals exp/obs | 4+ goals exp/obs |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, g in audit["every_game"].items():
        lines.append(f"| {k} | {g['verified']} | {g['exact_top_score_hits']} | {g['expected_top_score_hits']} | "
                     f"{g['top_seven_hits']} | {g['win_draw_loss_correct']} ({g['win_draw_loss_accuracy']}) | "
                     f"{g['low_score_0_or_1_goals']['expected']}/{g['low_score_0_or_1_goals']['observed']} | "
                     f"{g['high_score_4_plus_goals']['expected']}/{g['high_score_4_plus_goals']['observed']} |")
    lines += ["", "## Failure categories over settled, lost frozen doubles", ""]
    for c, n in audit["failures"]["category_counts"].items():
        lines.append(f"* {c}: {n}")
    lines += ["", "## Versions", "", "| Version | Status | Verified five doubles | Hits | Expected | Documents | PRs |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for v in audit["registry"]:
        o = v["original_prospective_five_doubles"]
        lines.append(f"| V{v['version']} | {v['status']} | {o['verified']} | {o['hits']} | {o['model_expected_hits']} | "
                     f"{len(v['documents'])} | {len(v['pull_requests'])} |")
    lines += ["", "Versions marked unrecoverable left no document, code, data folder, pull request or frozen record "
                  "in this repository; no performance is stated for them.", ""]
    return "\n".join(lines)


def dashboard_md(root, audit, regs):
    """V52 research dashboard (GitHub, not the website: owner's rule). Production designation and
    research approval are shown separately."""
    import v47_pro_five as V
    base = Path(root) / V.OUT_NAME
    rep = _read(base / "v52" / "research.json") or {}
    live = (_read(base / "v52" / "status.json") or {}).get("record") or {}
    v51 = _read(base / "v51" / "status.json") or {}
    health = ((v51.get("scan") or {}).get("collection_health")) or {}
    cov = ((v51.get("record") or {}).get("evidence_coverage")) or {}
    capture = (_read(base / "status.json") or {}).get("capture") or {}
    s = rep.get("summary") or {}
    a = s.get("all") or {}
    g = a.get("log_loss_gain_per_game_by_day") or {}
    lines = ["# V52 research dashboard", "",
             f"Updated {audit['generated_at_utc']}. Checking happens here in GitHub; the website shows only "
             "locked predictions and their verified results.", "",
             "## Status", "",
             "| | |", "| --- | --- |",
             "| Production designation | **V52** for every game locking from the deployment, and the double and "
             f"one-game pick from {website_routing_day()} (owner's decision, 13 Dec 2026) |",
             "| Research approval | **Not approved**: prospective V52 picks settled so far: "
             f"{(live.get('five') or {}).get('verified', 0)}; on {(a.get('base') or {}).get('games', 0):,} unseen "
             f"settled games the layer's log-loss gain was {g.get('mean')} nats per game (95% {g.get('low_95')} to "
             f"{g.get('high_95')}), not significant after a Holm correction, and no five-double gain is shown |",
             "| V51 | keeps locking its own picks every day as the shadow comparison |", "",
             "## V52 live record (locked, verified only)", ""]
    for k in ("five", "ten"):
        x = live.get(k) or {}
        lines.append(f"* Exact {k}: {x.get('wins', 0)} won of {x.get('verified', 0)} verified "
                     f"(model expected {x.get('expected_wins', 0)}), {x.get('pending', 0)} pending, "
                     f"{x.get('eliminated_early', 0)} already lost awaiting the second leg, {x.get('void', 0)} void.")
    gm = (live.get("games") or {})
    lines.append(f"* Every game: {gm.get('verified', 0)} verified, exact top score {gm.get('exact_top_score_hits', 0)}, "
                 f"top seven {gm.get('seven_score_hits', 0)}, win/draw/loss {gm.get('win_draw_win_correct', 0)}.")
    arms = live.get("selection_arms") or {}
    if arms:
        lines += ["", "Selection arms on the same verified V52 pairs: " +
                  "; ".join(f"{k} {v['five_wins']}/{v['verified']}" for k, v in sorted(arms.items()))]
    lines += ["", "## Earlier versions (frozen records)", "",
              "See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:", ""]
    for k, v in audit["every_game"].items():
        lines.append(f"* {k}: {v['verified']} verified, exact top score {v['exact_top_score_hits']} "
                     f"(expected {v['expected_top_score_hits']}), win/draw/loss {v['win_draw_loss_correct']} "
                     f"({v['win_draw_loss_accuracy']}).")
    lines += ["", "## Calibration (walk-forward, V52 against its base)", "", "| Outcome | V52 expected / observed (z) |",
              "| --- | --- |"]
    for name, row in (rep.get("calibration") or {}).items():
        if name != "zero_zero_by_band":
            v = row["v52"]
            lines.append(f"| {name} | {v['expected']} / {v['observed']} ({v['z']}) |")
    lines += ["", "## Provider health (V51 collector, last cycle)", ""]
    acct = health.get("api_football_account") or {}
    if acct:
        lines.append(f"* API-Football {acct.get('plan')}: {acct.get('used_today')} of {acct.get('limit_day')} "
                     "requests used today (whole account).")
    for name, prov in (health.get("providers") or {}).items():
        bad = {e: d.get("state") for e, d in (prov.get("endpoints") or {}).items() if d.get("state") != "working"}
        lines.append(f"* {name}: {prov.get('overall')}" + (f"; not working: {bad}" if bad else ""))
    if capture:
        lines.append(f"* V47 live loop: live bucket {capture.get('live_requests_used_today')}/{capture.get('live_limit')}, "
                     f"daily {capture.get('requests_used_today')}/{capture.get('daily_limit')}, status "
                     f"{capture.get('status')}; finals from the daily bucket today: "
                     f"{capture.get('finals_from_daily_bucket', 0)}.")
    lines += ["", "## Missing evidence at V51/V52 locks (share of locked legs)", ""]
    for k, v in cov.items():
        lines.append(f"* {k}: {v}")
    lines += ["", "## Failure explanations (settled, lost frozen doubles)", ""]
    for c, n in audit["failures"]["category_counts"].items():
        lines.append(f"* {c}: {n}")
    lines += ["", "Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.", ""]
    return "\n".join(lines)


def website_routing_day():
    import website_routing
    return website_routing.V52_FROM_DAY


def run(root=None, now=None, write=True):
    import v47_pro_five as V
    root = Path(root or V.ROOT)
    now = now or datetime.now(timezone.utc)
    rows, retro = archive(root)
    prs = (_read(OUT / "pull_requests_snapshot.json") or {}).get("pull_requests") or []
    table = series_table(rows)
    orig = [s for s in table if s["category"] in ("daily", "frozen_research")]
    audit = {"generated_at_utc": now.isoformat(), "series": table,
             "totals": {"verified": sum(s["verified"] for s in orig), "five_hits": sum(s["five_hits"] for s in orig),
                        "expected_five_hits": round(sum(s["expected_five_hits"] for s in orig), 2)},
             "matched_same_fixture_pairs": matched(rows), "every_game": game_records(root, now),
             "retrospective_rows_not_counted": len(retro) if isinstance(retro, list) else None}
    audit["failures"] = failure_analysis(root, rows, now)
    audit["registry"] = registry(root, rows, prs)
    regs = regressions(root, now)
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "version_registry.json").write_text(json.dumps(audit["registry"], indent=1, default=str) + "\n")
        (OUT / "historical_audit.json").write_text(json.dumps({k: v for k, v in audit.items() if k != "registry"},
                                                              indent=1, default=str) + "\n")
        (OUT / "historical_audit.md").write_text(_md(audit) + "\n")
        (OUT / "failure_analysis.json").write_text(json.dumps(audit["failures"], indent=1, default=str) + "\n")
        (OUT / "bug_registry.json").write_text(json.dumps({"generated_at_utc": now.isoformat(), "bugs": BUGS},
                                                          indent=1) + "\n")
        (OUT / "regressions_2026_12_12_13.json").write_text(json.dumps(regs, indent=1, default=str) + "\n")
        (OUT / "regressions_2026_12_12_13.md").write_text(regressions_md(regs) + "\n")
        (OUT / "DASHBOARD.md").write_text(dashboard_md(root, audit, regs) + "\n")
    return audit, regs


def main():
    audit, regs = run()
    print(json.dumps({"series": len(audit["series"]), "totals": audit["totals"],
                      "failures": audit["failures"]["category_counts"],
                      "every_game": audit["every_game"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
