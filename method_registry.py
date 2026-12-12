"""Versioned registry of every ZicZac prediction method, read-only.

Each entry says what a version does, which stage it belongs to, where its code
and notes live, whether it produced its own five-line exact doubles, and how
AI was used. ``registry(root)`` adds evidence checks against the files that
exist in this checkout; nothing here changes a model or a record.

Stages
    collection   fetches or stores inputs (odds, results, forecasts)
    forecast     produces score probabilities
    ranking      orders score lines or pairs
    selection    chooses the fixtures or the five lines that were frozen
    calibration  adjusts probabilities after a forecast
    evaluation   grades or audits frozen predictions
    settlement   decides which finals count

AI use
    none         no AI anywhere in the method
    commentary   AI text shown beside numbers, zero numerical weight
    numerical    AI output can change a probability or a ranking (bounded)
    unverified   adapters are configured; actual responses must be checked per record

A method's presence in code shows what it CAN do. Only a dated frozen record
(see ``exact_five_history``) shows what produced a particular pick.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SECTIONS = ("Early engines and the first five doubles", "AI, market and source evidence",
            "Pair selection, ranking and probability tests", "Bookmaker-led and full-evidence releases",
            "Other implemented methods", "Branch-only experiments")


def _m(id, section, stages, summary, sources, *, ai="none", five=False, series=(), prefixes=(), confirmed=True,
       notes=None):
    return {"id": id, "section": section, "stages": list(stages), "summary": summary, "sources": list(sources),
            "ai": ai, "own_five_lines": five, "series": list(series), "series_prefixes": list(prefixes),
            "confirmed": confirmed, "notes": notes}


S1, S2, S3, S4, S5 = SECTIONS[:5]

METHODS = [
    _m("V1", S1, ("forecast", "selection"),
       "Unnumbered first engine: recent scoring and conceding rates, home and away splits, league "
       "averages, independent Poisson goals; selected-fixture and manual two-match doubles.",
       ("engine.py", "app.py"), confirmed=False,
       notes="No V1 label in the code; identified from the git history before V2."),
    _m("V2", S1, ("forecast",), "Ten-match venue form; 55% multiplicative strength and 45% arithmetic "
       "attack/defence; head-to-head shown as context only.", ("engine.py",)),
    _m("V3", S1, ("forecast",), "Pulls short team histories toward league averages; original kept as baseline.",
       ("engine.py",)),
    _m("V4", S1, ("forecast",), "Weights results by elapsed days so stale samples count less.", ("engine.py",)),
    _m("V5", S1, ("forecast",), "Caps extreme scores and measures the effective sample after weighting.",
       ("engine.py",)),
    _m("V6", S1, ("forecast",), "Competition-matched venue form with calendar decay; experimental variants "
       "(regularized, strength, opponent-adjusted, Dixon-Coles, temperature).",
       ("engine.py", "all_methods_tournament.py"), five=True,
       series=("legacy_v6_original", "legacy_v6_balanced", "legacy_v6_diversified")),
    _m("V7", S1, ("forecast", "calibration"), "Regularized time-weighted Poisson attack/defence by opponent, fitted "
       "home/away effects and Dixon-Coles low-score dependence; falls back to V6.",
       ("reference_model.py", "forecast_model.py"), five=True, series=("v7_revision",),
       notes="V7 revisions are kept apart: they are excluded from original accuracy by their own records."),
    _m("V8", S1, ("forecast", "selection"), "Evidence ensemble: 45% V6, 35% fitted opponent model, 20% Elo when all "
       "qualify; ranks distinct score pairs by the product of leg probabilities.",
       ("research_ensemble_v8.py", "smart_double_v8.py", "RESEARCH_V8.md"), five=True,
       series=("v8_auto", "smart_double")),
    _m("V9", S1, ("forecast", "calibration"), "Removes bookmaker margin from 1X2 and over/under 2.5 and blends "
       "55% original with 45% market-adjusted probabilities.", ("market_score_v9.py", "MARKET_MODEL_V9.md")),
    _m("V10", S1, ("collection", "forecast", "evaluation"), "Median of at least three de-margined books; stores "
       "timestamped grids, controls and daily sets separately.", ("multi_market_v10.py", "v10_prospective.py")),
    _m("V11", S1, ("collection", "selection"), "Freezes a fresher V8 forecast (v8_near) and prefers it for new "
       "selections while keeping the earlier record.", ("V11_FRESH_SCORES_AND_DOUBLES.md",)),
    _m("V12", S1, ("calibration",), "League score-frequency adjustment of V8 with an 80-game minimum, 120-game "
       "prior and bounded multipliers.", ("score_calibration_v12.py",)),
    _m("V13", S1, ("forecast", "ranking"), "V8/V7/V6/V12 hybrid (60/20/15/5); highest joint, balanced and "
       "diversified line choices.", ("hybrid_five_v13.py", "V13_HYBRID_FIVE_DOUBLES.md")),
    _m("V14", S1, ("ranking", "selection"), "Scores each line by the smaller of its V7 and V8 joint "
       "probabilities and keeps the five highest; no guaranteed lower bound.", ("robust_double_v14.py",),
       five=True, series=("v14_robust",)),
    _m("V15", S2, ("forecast", "ranking"), "AI shadow test: two genuine pre-match provider votes per leg may "
       "nudge close statistical rankings within a cap; providers share the same inputs.",
       ("research_double_v15.py", "v15_real_source_audit.py"), ai="numerical", five=True,
       series=("v15_AI_assisted", "v15_baseline_V8")),
    _m("V16", S2, ("evaluation",), "Matches AI responses to the exact frozen forecasts, dates and input digests.",
       ("v16_pair_research.py", "V16_PAIRED_AI_EVIDENCE.md"), ai="commentary"),
    _m("V17", S2, ("forecast",), "Single and paired double chance (e.g. home or draw); a different product, "
       "never counted as exact score.", ("v17_confidence.py",)),
    _m("V18", S2, ("evaluation",), "Source and result identity checks, Wilson intervals and Brier error for "
       "broad outcomes; recalibration tested on earlier results only.", ("v18_accuracy_audit.py",)),
    _m("V19", S2, ("forecast", "ranking"), "Common market model applied to both original V8 legs; five highest "
       "products.", ("v19_match_intelligence.py",), five=True, series=("v19",)),
    _m("V20", S2, ("forecast",), "65% original grid with 35% matchup goal form; recent and head-to-head context.",
       ("goal_research_v20.py",)),
    _m("V21", S2, ("forecast", "selection"), "V8 against independent Poisson, negative binomial (r=3) and "
       "bivariate Poisson (shared 0.12); pairs ranked by the lowest coverage across models.",
       ("v21_goal_model_comparison.py", "v21_prospective.py", "v21_pair_selector.py"), five=True,
       series=("v21_baseline_v8", "v21_poisson_marginal", "v21_negative_binomial_r3", "v21_bivariate_poisson_c012")),
    _m("V22", S2, ("forecast", "calibration"), "Needs verified historical xG and qualifying market evidence; "
       "goal-grid blend, bounded market adjustment, temperature and a separate AI quality check.",
       ("v22_shadow.py", "v22_calibration.py", "v22_ai_gate.py"), ai="commentary", five=True,
       series=("v22_baseline_v8", "v22_v22_research")),
    _m("V23", S2, ("forecast",), "Adjusts V8 with winner and goal-total prices, optional 20% xG; venue form is "
       "context with zero direct weight.", ("v23_market_form.py", "v23_prospective.py"), five=True,
       series=("v23_baseline_v8", "v23_v23_market_form")),
    _m("V24", S2, ("collection",), "Captures bookmaker markets by date before fixture selection.",
       ("v24_bulk_market_capture.py",)),
    _m("V25", S2, ("ranking", "selection", "forecast"), "Robust selector: each line scored by its smallest joint "
       "probability across four distributions; separate anchored model blends 75% V8 with 25% alternatives.",
       ("professional_analyst_shadow_v25.py", "v25_upcoming.py", "v25_anchored_challenger.py"), five=True,
       series=("v25_analyst_robust_five", "v25_analyst_baseline_five", "v25_anchored_anchored",
               "v25_anchored_original_V25_robust", "v25_anchored_original_V8_optimal")),
    _m("V26", S2, ("calibration",), "Total-goal band calibration from at least 30 prior verified results with "
       "an 80-game prior and capped factors.", ("v26_temporal_score.py",), five=True,
       series=("v26_calibrated", "v26_original_V25_robust", "v26_original_V8")),
    _m("V27", S3, ("selection",), "Ranks pairs by 60% V8 optimal coverage plus 40% V25 robust coverage, "
       "discounted for source age.", ("v27_pair_selection.py",), five=True, series=("v27_robust", "v27_V8_optimal")),
    _m("V28", S3, ("selection",), "Freezes the full eligible slate and compares quality against robust pair "
       "choice at one cutoff.", ("v28_independent_pair_trial.py",), five=True,
       series=("v28_quality_selection", "v28_robustness_control", "v28_candidate")),
    _m("V29", S3, ("selection",), "Tests the best alternative using a different fixture pair.",
       ("v29_pair_sensitivity.py",), five=True, series=("v29_distinct_pair",)),
    _m("V30", S3, ("evaluation",), "Grades full original V28 rankings; candidate hits are dependent.",
       ("v30_full_slate_audit.py",)),
    _m("V31", S3, ("settlement",), "Collects missing finals for original slate fixtures.",
       ("v31_slate_settlement.py",)),
    _m("V32", S3, ("evaluation",), "Do top-ranked pairs beat lower-ranked pairs on settled slates?",
       ("v32_rank_discrimination.py",)),
    _m("V33", S3, ("evaluation",), "Early-settling top and bottom groups of 1, 5 and 10 pairs.",
       ("v33_early_rank_checkpoints.py",)),
    _m("V34", S3, ("evaluation",), "Splits score errors, probability on the actual result and goal totals.",
       ("v34_score_error_research.py",)),
    _m("V35", S3, ("forecast", "calibration"), "Six fixed variants on the V28 pair: V8, anchored, temperature "
       "1.15 / 0.85, goal tilts +/-0.15.", ("v35_continuous_double_trials.py",), five=True,
       series=tuple(f"v35_{x}" for x in ("v8_original", "v25_anchored_75_25", "temperature_flatten_1_15",
                                         "temperature_sharpen_0_85", "high_goal_tilt_0_15", "low_goal_tilt_0_15"))),
    _m("V36", S3, ("calibration",), "Baseline, temperature 1.10 and +0.10 goal tilt capped at eight goals.",
       ("v36_tail_calibration_research.py", "v36_prospective_double_trials.py"), five=True,
       series=("v36_baseline", "v36_tail_temperature_1_10", "v36_tail_shift_0_10")),
    _m("V37", S3, ("forecast",), "Single-fixture sparse-history experiment for European club competitions.",
       ("v37_sparse_history_research.py",)),
    _m("V38", S3, ("calibration",), "Raises wins by three or more goals by 25% inside each total-goal group.",
       ("v38_margin_calibration.py",), five=True, series=("v38_baseline", "v38_conditional_margin_125")),
    _m("V39", S3, ("forecast",), "V8, V38 and independent Poisson marginals from the same grid.",
       ("v39_poisson_marginal.py",), five=True,
       series=("v39_baseline", "v39_conditional_margin_125", "v39_poisson_marginal")),
    _m("V40", S3, ("forecast",), "Five fixed variants: V8, conditional margin, Poisson, xG only, Poisson plus xG.",
       ("v40_poisson_xg_ablation.py", "v40_poisson_xg_ablation_v2.py"), five=True, prefixes=('v40_',)),
    _m("V41", S3, ("forecast",), "Grouped ensemble (V8 40%, anchor 20%, four 10% shapes) with paired xG or "
       "market updates only when both legs qualify.", ("v41_unified_ensemble.py", "v41_unified_trial_v2.py"),
       five=True, prefixes=('v41_',)),
    _m("V42", S3, ("forecast",), "Shape and timing tests around V41 (low, high, wide margin, upset, blend) at "
       "ordinary and late cutoffs.", ("v42_research_engine.py", "v42_research_trial_v2.py",
                                       "v42_cutoff_comparison_v2.py"), five=True, prefixes=('v42_',)),
    _m("V43", S3, ("forecast",), "90% V41 control plus 2.5% per V42 change; AI and line-ups zero weight.",
       ("v43_prediction.py", "v43_daily_same_pair.py"), five=True, series=("v43_V43", "v43_V8_original")),
    _m("V44", S3, ("forecast", "calibration"), "V8, score-driven opponent ratings and a 25% ratings blend; offline "
       "pooling, shrinkage, joint tilts, tempo and rest studies.",
       ("v44_ratings_prospective.py", "v44_fresh_history_study.py", "v44_family_pool_research.py",
        "v44_joint_rate_tilt.py"), five=True, prefixes=('v44_',)),
    _m("V45", S3, ("selection",), "V43 coverage times the weaker leg's evidence score; at least 55/100 per leg and "
       "4% modeled coverage.", ("v45_daily_selection.py", "v45_market_trial.py", "v45_independent_leg_trial_v3.py",
                                "v45_v13_selection_trial.py", "v45_common_pair_comparison.py"), five=True,
       series=("v45_daily",)),
    _m("V46", S3, ("evaluation",), "Archived grid against Poisson, Gamma mixtures and a shared match pace.",
       ("v46_shared_match_pace_research.py",)),
    _m("V47", S4, ("forecast", "selection"), "Pro Five: power-method de-margined correct-score prices, median "
       "across books, sharpening, draw lift; five largest joint probabilities.",
       ("v47_pro_five.py", "V47_PRO_FIVE_DOUBLES.md"), five=True, series=("v47_pro",),
       notes="v4 and v6 share the parent name but use different rules; their records are counted separately."),
    _m("V47.2", S4, ("forecast",), "Price sharpening 1.1 and worldwide market-only fixtures.",
       ("v47_worldwide.py", "V47_PRO_FIVE_DOUBLES.md")),
    _m("V47.3-4", S4, ("selection", "settlement"), "Lock moved from 35 to 20 minutes before kickoff, strong-day "
       "labels, postponement and void handling.", ("V47_PRO_FIVE_DOUBLES.md",)),
    _m("V47.6+", S4, ("forecast", "calibration"), "Larger league pool; later exact-score rules (no draw boost, "
       "sharpening threshold, 25% multi-market Poisson). Each record stores its own settings.",
       ("v47_pro_five.py", "V47_PRO_FIVE_DOUBLES.md"), notes="No separate V47.5 label was located."),
    _m("V47 Sportmonks", S4, ("forecast",), "Same-pair shadow with 10-20% historical xG and Sportmonks probabilities.",
       ("v47_sportmonks_shadow.py",)),
    _m("V47-R / V47-X", S4, ("forecast",), "Result Five (home/draw/away pairs) and Exact70 (variable line count); "
       "different products, kept out of the five-line record.", ("v47_result_five.py", "v47_exact70.py")),
    _m("V48", S4, ("selection",), "Daily pair with maximum five-line coverage and at least three books per leg; "
       "Bet 1 five lines, Bet 2 the same five plus five more.",
       ("v48_daily_pair.py", "v48_money.py", "v48_dossier.py", "v48_score_diagnostics.py"), five=True,
       series=("v48_daily", "v47_custom")),
    _m("V48 bookmaker agreement", S4, ("ranking",), "Reweights each score by lower-quartile over median bookmaker "
       "probability, then picks five lines on the same fixtures.", ("v48_bookmaker_challenger.py",), five=True,
       series=("v48_bookmaker",)),
    _m("V49", S4, ("forecast", "selection"), "Dixon-Coles challenger: four books, skips legs led by 2-0 / 0-2, "
       "50% incoming grid with 50% fitted Dixon-Coles, pairs ranked by ten-line coverage.",
       ("v49_dc_challenger.py", "v49_single_seven.py", "V49_NEW_METHOD_TEST.md"), five=True, series=("v49",)),
    _m("V50", S4, ("selection",), "Big-game, strong-team (favourite >= 60% each leg) and Champions League Pro "
       "selectors under V49 rules.", ("v50_big_games.py", "v50_research.py"), five=True,
       series=("v50_big", "v50_strong", "v50_cl_pro")),
    _m("V50 official policy", S4, ("selection",), "From 11 Dec (Sydney) the daily pair may come from researched "
       "big games with fallbacks; the record's policy field names the rule.",
       ("v48_daily_pair.py", "v50_big_games.py", "V49_NEW_METHOD_TEST.md")),
    _m("V51 v1", S4, ("forecast",), "Full-evidence model: V49-smoothed probabilities pooled with history, "
       "head-to-head, xG, outside forecasts, injuries and line-ups using fitted weights.",
       ("v51_model.py", "v51_full_evidence.py", "V51_FULL_EVIDENCE.md"), ai="unverified",
       notes="Frozen V51 picks carry their own version in the v51_sets records."),
    _m("V51 v2", S4, ("forecast",), "Adds venue-specific form, longer meeting history and a draw correction.",
       ("V51_FULL_EVIDENCE.md", "v51_model.py")),
    _m("V51 v3", S4, ("forecast", "selection"), "Adds form, Elo, missing players, rest and congestion, "
       "temperature, minimum evidence, worldwide picks and miss analysis; website switches to V51 on 12 Dec.",
       ("v51_model.py", "v51_full_evidence.py", "matchday_site.py"), five=True, series=("v51_big", "v51_world")),
    _m("V51 v4", S4, ("selection", "settlement"), "One shared cutoff for both legs (normally 60 minutes before the "
       "first kickoff), late evidence excluded, missed locks recorded; model maths unchanged.",
       ("V51_AUDIT.md", "v51_full_evidence.py", "v51_settle.py", "v51_replay.py")),
    _m("V52", S4, ("forecast", "selection", "settlement"), "V51's evidence grid pooled with a Dixon-Coles grid "
       "(weight fitted on earlier settled days, used only when it lowered unseen days' log loss), low/high-goal "
       "engines, five most likely joint lines with arms A-G frozen beside them, early elimination; website from "
       "13-14 Dec 2026 (owner's decision; not research-approved).",
       ("v52_model.py", "v52_live.py", "v52_research.py", "V52_UPGRADE.md"), five=True,
       series=("v52_big", "v52_world")),
    _m("V52.1 challengers", S4, ("forecast",), "Research only: hierarchical Bayesian, Kalman state-space, "
       "venue-split, change-point, conditional low/high-goal calibration, player impact, line-up scenarios and "
       "stacking, each tested alone against V52 on unseen days; none passed the activation rule (13 Dec 2026).",
       ("v52_1_models.py", "v52_1_research.py", "V52_1_UPGRADE.md")),
    _m("Five-model consensus", S5, ("forecast", "selection"), "Equal weights across five football models; an "
       "outcome-aware selector also uses win/draw/loss confidence.",
       ("five_model_consensus.py", "outcome_double_challenger.py")),
    _m("Deep Research / Studio", S5, ("forecast",), "Opponent-aware five-variant ensemble with manual statistical "
       "and AI-assisted lines; many AI adapters are configured.",
       ("deep_research_ai.py", "ai_five_double_engine.py", "llm_research_panel.py", "v43_research.py"),
       ai="unverified"),
    _m("Professional optimizer", S5, ("ranking", "selection", "calibration"), "Highest five products across "
       "complete grids, auto-selection by coverage and a calibration gate; matched studies v1-v4.",
       ("professional_double_optimizer.py", "professional_double_shadow.py", "professional_paired_study_v4.py"),
       five=True, series=("professional",), prefixes=("pro_study",)),
    _m("Ranking and recalibration", S5, ("ranking", "calibration"), "Diversity, mixtures, venue contrast, league "
       "and home/away adjustments, temperature and low-score dependence.",
       ("double_score_selection.py", "ensemble_ranking.py", "hybrid_calibration.py", "league_calibration.py",
        "home_away_calibration.py", "calibration_backtest.py", "exact_score_audit.py")),
    _m("Goal-model tournaments", S5, ("forecast", "evaluation"), "Time-weighted strength, regularized and dynamic "
       "Dixon-Coles, bivariate Poisson, negative binomial, boosting and competition-aware weights.",
       ("target70_benchmark.py", "model_comparison_research.py", "dynamic_dixon_coles.py",
        "competition_adaptive_audit.py", "cross_competition_strength.py")),
    _m("Independent evidence", S5, ("forecast",), "Opponent-adjusted verified xG, historical Sportmonks xG and "
       "outside probabilities.", ("verified_xg_challenger.py", "sportmonks_xg_shadow.py",
                                   "sportmonks_probability_research.py")),
    _m("V51 shadow: all-league pair", S4, ("selection",), "V51's own worldwide pick (the 12 most concentrated "
       "priced games of the day in every league) compared day by day with the big-game pick.",
       ("v51_full_evidence.py", "v51_shadow_arms.py", "research/v51_shadow_arms_protocol.json"), five=True,
       series=("v51_world",), notes="Pre-registered comparison; the verdict stays sealed until the review day."),
    _m("V51 shadow: 40-minute lock", S4, ("forecast", "selection"), "The same V51 Big pair re-priced 40 minutes "
       "before its first kickoff with odds, evidence (line-ups included) and weights as of that instant.",
       ("v51_shadow_arms.py", "research/v51_shadow_arms_protocol.json"), five=True, series=("v51_late40",),
       notes="Write-once in v51_late_sets; results sealed until the review day; never official."),
    _m("V51 shadow: calibrated line order", S4, ("ranking",), "The same pair's lines ranked on the V47-calibrated "
       "grid instead of the smoothed one, stored inside each V51 v4 pick.",
       ("v51_full_evidence.py", "v51_shadow_arms.py"), five=True,
       notes="Stored by V51 v4 (shadow_challengers); results sealed until the review day."),
    _m("V51 evidence capture", S4, ("collection",), "Line-ups of big games after V51 has locked them, missing "
       "injuries and predictions for big games, fresh odds before the 40-minute lock, and a first share of "
       "research requests for xG match statistics, with an xG research test on settled games.",
       ("v51_shadow_arms.py", "v51_research.py"),
       notes="Own request ledger (150 a day by default); stops whenever V51 is paused."),
    _m("Adaptive strengths (shadow)", S5, ("forecast",), "Pre-registered shadow challenger: team attack and "
       "defence that adapt at different rates, league shrinkage, blended with V51 on earlier date folds.",
       ("adaptive_shadow.py", "research/adaptive_shadow_protocol.json"), five=True,
       series=("adaptive_shadow",),
       notes="Shadow only, off until ADAPTIVE_SHADOW_ENABLED is set. Results stay sealed until the protocol's "
             "review day. Never promoted automatically."),
]

EXPERIMENT_WORDS = re.compile(r"exact|model|calib|dixon|poisson|research|challenger|select|five|double|score|"
                              r"strength|market|v\d+", re.I)
NOT_EXPERIMENT = re.compile(r"^(data|diagnostic|archive|dependabot)/|deploy|docs?|readme|ci\b", re.I)


def branch_experiments(names, main_files=()):
    """Classify remote branch names: experiments that may hold methods not on main.

    Branch-only methods have no frozen record on main, so they are listed as
    "not reviewed" and never enter a hit rate."""
    out = []
    for name in sorted(set(names)):
        if name == "main" or NOT_EXPERIMENT.search(name):
            continue
        if EXPERIMENT_WORDS.search(name):
            out.append({"branch": name, "status": "branch only, not reviewed", "frozen_records_on_main": False})
    return out


def registry(root="."):
    """The catalogue with evidence checks: which source files exist and which series have records."""
    root = Path(root)
    snapshot = root / "research" / "branch_experiments.json"
    try:
        branches = json.loads(snapshot.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        branches = {"branches": [], "captured_at_utc": None}
    out = []
    for item in METHODS:
        present = [p for p in item["sources"] if (root / p).exists()]
        missing = [p for p in item["sources"] if p not in present]
        evidence = []
        if not present:
            evidence.append("source files missing in this checkout")
        elif missing:
            evidence.append("some source files missing: " + ", ".join(missing))
        if not item["confirmed"]:
            evidence.append("version label not found in code")
        if item["own_five_lines"] and not (item["series"] or item["series_prefixes"]):
            evidence.append("frozen five-line records counted inside study rows")
        out.append({**item, "sources_present": present, "sources_missing": missing, "evidence_notes": evidence})
    return {"sections": list(SECTIONS), "methods": out,
            "branches": branches.get("branches", []), "branches_captured_at": branches.get("captured_at_utc")}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print the method registry, or classify branch names.")
    parser.add_argument("--branches-from", help="file with one branch name per line (e.g. git ls-remote output)")
    args = parser.parse_args(argv)
    if args.branches_from:
        names = [line.split("refs/heads/")[-1].strip() for line in Path(args.branches_from).read_text().splitlines()
                 if line.strip()]
        print(json.dumps(branch_experiments(names), indent=2))
        return 0
    print(json.dumps(registry(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
