"""Offline V52.5 results-only development. No production or archive writes.

Archive publication does not authenticate a complete eligible slate. This replay
uses a retrospectively observed fixture cohort and one fixed reference pair per
Sydney day. It does not estimate official daily pair-selection performance.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from scipy.special import gammaln, logsumexp
from scipy.stats import poisson

from v52_5_shadow import actual_joint, coverage, top_five
from v52_5_strength import CONFIGS, StrengthFixture, StrengthResult, replay

SYDNEY = ZoneInfo("Australia/Sydney")
DEVELOPMENT_END = date(2027, 1, 15)
LEAD = timedelta(minutes=60)
MIN_INNER_DAYS = 5
MIN_INNER_GAMES = 200
STRONG_FAVOURITE = 0.60
BLOCK_DAYS = 7
BOOTSTRAPS = 4_000
SEED = 525
DISPERSION_TRIALS = {"overdispersed_cmp": 0.80, "poisson": 1.00, "underdispersed_cmp": 1.25}
CMP_SUPPORT = np.arange(81)
CMP_LOG_FACTORIAL = gammaln(CMP_SUPPORT + 1)
SCORE_LABELS = ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (0, 2), (3, 0),
                (0, 3), (4, 0), (0, 4), (2, 1), (1, 2), (3, 1), (1, 3),
                (4, 1), (1, 4), (3, 2), (2, 3))


@dataclass(frozen=True)
class Target:
    fixture: StrengthFixture
    actual: tuple[int, int]
    result_received: datetime
    evidence_class: str

    @property
    def day(self):
        return self.fixture.kickoff.astimezone(SYDNEY).date()


def utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")
    return value.astimezone(timezone.utc)


def fixture_id(value):
    value = str(value)
    if not value.isascii() or not value.isdecimal() or int(value) <= 0:
        raise ValueError("Positive API-Football identifier required")
    return value


def make_fixture(fid, kickoff, home, away, league):
    fixture = StrengthFixture(fixture_id(fid), utc(kickoff), fixture_id(home),
                              fixture_id(away), fixture_id(league))
    if fixture.home_id == fixture.away_id:
        raise ValueError("Duplicate team")
    return fixture


def score(home, away):
    if not all(type(value) is int and value >= 0 for value in (home, away)):
        raise ValueError("Invalid regulation score")
    return home, away


def read_json(path):
    return json.loads(path.read_bytes())


def archive_targets(root, as_of):
    """Read the repository's original and compact API-Football regulation finals."""
    import v47_pro_five as v47
    import v47_worldwide as world

    base = Path(root) / v47.OUT_NAME
    audit = Counter()
    docs = []
    live_index = world.world_fixture_index(root)
    archive_results = (base / "archive" / "results").glob("*.json")
    live_results = (base / "results").glob("*.json")
    for path in sorted([*archive_results, *live_results]):
        try:
            doc = read_json(path)
            if path.parent.parent.name == "archive":
                docs.extend((fid, row, doc["fetched_at_utc"], False)
                            for fid, row in doc["fixtures"].items())
            else:
                docs.append((path.stem, doc, doc["verified_at_utc"], True))
        except (OSError, KeyError, TypeError, ValueError, AttributeError):
            audit["invalid_result_files"] += 1
    rows, conflicts = {}, set()
    for fid, row, receipt, frozen in docs:
        try:
            if (row["status"] not in {"FT", "AET", "PEN"}
                    or str(row.get("fixture_id", fid)) != fid):
                continue
            fixture = make_fixture(fid, row["kickoff_utc"], row["home_team_id"],
                                   row["away_team_id"], row["league_id"])
            if frozen:
                if (row.get("evidence_version") != 2 or row.get("provider") != "API-Football"
                        or row.get("score_basis") != "regulation"):
                    continue
                actual = score(row["home_goals"], row["away_goals"])
                identity = live_index.get(fid) or {}
            else:
                actual = score(row["regulation_score"]["home"], row["regulation_score"]["away"])
                identity = row
            received = utc(receipt)
            if row.get("corrected_at_utc") is not None:
                received = max(received, utc(row["corrected_at_utc"]))
            target = Target(fixture, actual, received,
                            "immutable_local_result" if frozen else "compact_result_sweep")
            if (not fixture.kickoff < received <= as_of or target.day >= DEVELOPMENT_END
                    or target.day >= as_of.astimezone(SYDNEY).date()):
                continue
            info = {"home_team": row.get("home_team") or identity.get("home_team"),
                    "away_team": row.get("away_team") or identity.get("away_team"),
                    "competition": " · ".join(str(identity[k]) for k in ("country", "league")
                                             if identity.get(k))}
            # Preserve conflicting result detection even when only one source
            # has the competition metadata needed for the cohort's filter.
            eligible = bool(info["home_team"] and info["away_team"] and info["competition"]
                            and world.exact_score_pool(info))
            previous = rows.get(fid)
            if previous is not None:
                old, old_eligible = previous
                if (fixture, actual) != (old.fixture, old.actual):
                    conflicts.add(fid)
                target = min((target, old), key=lambda x: x.result_received)
                eligible = eligible or old_eligible
            rows[fid] = target, eligible
        except (KeyError, TypeError, ValueError, AttributeError):
            audit["invalid_result_rows"] += 1
    audit["conflicting_result_fixtures"] = len(conflicts)
    outcome_map = {fid: target for fid, (target, _) in rows.items() if fid not in conflicts}
    targets = {fid: target for fid, (target, eligible) in rows.items() if eligible and fid not in conflicts}
    audit["eligible_results_by_evidence_class"] = dict(Counter(x.evidence_class for x in targets.values()))
    return targets, outcome_map, audit


def strength_history(root, known_results, as_of):
    """Read completed regulation-result caches for explicitly results-only replay."""
    import v47_pro_five as v47

    caches = Path(root) / v47.OUT_NAME / "v51"
    historical = {fid: StrengthResult(t.fixture, *t.actual) for fid, t in known_results.items()}
    conflicts = set()
    audit = Counter()
    for directory in ("cache_live", "cache_research"):
        for pattern in ("league_*.json", "team_*.json"):
            for path in sorted((caches / directory).glob(pattern)):
                try:
                    doc = read_json(path)
                    received = utc(doc["fetched_at_utc"])
                    if received > as_of:
                        continue
                    games = doc["games"]
                    audit["cache_files"] += 1
                except (OSError, TypeError, KeyError, ValueError):
                    audit["invalid_cache_files"] += 1
                    continue
                for game in games:
                    try:
                        fid, ko, home, away, hg, ag, league = game[:7]
                        fixture = make_fixture(fid, ko, home, away, league)
                        if (fixture.kickoff >= received
                                or fixture.kickoff.astimezone(SYDNEY).date() >= DEVELOPMENT_END):
                            continue
                        result = StrengthResult(fixture, *score(hg, ag))
                        prior = historical.setdefault(fixture.fixture_id, result)
                        if result != prior:
                            conflicts.add(fixture.fixture_id)
                    except (TypeError, ValueError):
                        audit["invalid_cache_rows"] += 1
    audit["conflicting_history_fixtures"] = len(conflicts)
    return tuple(x for fid, x in historical.items() if fid not in conflicts), audit


def explicit_grid(forecast):
    """Return true exact score masses, leaving any residual tail unallocated."""
    h, a = forecast.home_rate, forecast.away_rate
    maximum = max(16, int(poisson.isf(1e-12, max(h, a))))
    scores = np.arange(maximum + 1)
    return np.outer(poisson.pmf(scores, h), poisson.pmf(scores, a))


def cmp_marginal(mean, nu):
    """Mean-matched Conway–Maxwell–Poisson for the strength engine's rate range."""
    if not .05 <= mean <= 15 or not .80 <= nu <= 1.25:
        raise ValueError("Mean or dispersion outside the registered comparison range")
    log_lambda = nu * math.log(mean)
    for _ in range(20):
        logits = CMP_SUPPORT * log_lambda - nu * CMP_LOG_FACTORIAL
        probs = np.exp(logits - logsumexp(logits))
        error = float(probs @ CMP_SUPPORT) - mean
        if abs(error) <= 1e-10:
            # The successive-mass ratio decreases after this support boundary.
            ratio = math.exp(log_lambda - nu * math.log(len(probs)))
            if ratio < 1 and probs[-1] * ratio / (1 - ratio) <= 1e-12:
                return probs
            break
        variance = float(probs @ (CMP_SUPPORT - mean - error) ** 2)
        log_lambda -= error / variance
    raise ValueError("Mean or omitted mass did not converge")


def dispersion_trial(observed, examples, pairs, single_forecasts, pair_forecasts):
    """Fixed mean-matched distribution sensitivity, separate from nested selection."""
    output = {}
    for name, nu in DISPERSION_TRIALS.items():
        def grid(t, forecasts):
            f = forecasts[t.fixture.fixture_id]
            return np.outer(cmp_marginal(f.home_rate, nu), cmp_marginal(f.away_rate, nu))

        log_losses, expected_high = [], 0.
        for _, target in examples:
            q = grid(target, single_forecasts)
            h, a = target.actual
            p = q[h, a] if h < len(q) and a < len(q) else 0.
            log_losses.append(-math.log(max(1e-300, p)))
            expected_high += float(1 - q[:4, :4][np.indices((4, 4)).sum(axis=0) < 4].sum())
        hits, expected_hits = 0, 0.
        for day in observed:
            first, second = pairs[day]
            lines = top_five(grid(first, pair_forecasts), grid(second, pair_forecasts))
            hits += any((a, b) == (first.actual, second.actual) for a, b, _ in lines)
            expected_hits += coverage(lines)
        output[name] = {"nu": nu, "days": len(observed), "five_double_hits": hits,
                        "expected_hits": expected_hits, "matches": len(examples),
                        "match_log_loss": float(np.mean(log_losses)) if log_losses else None,
                        "expected_total_4_plus": expected_high}
    return {"status": "exploratory_fixed_ablation", "shared_rate_engine": "medium",
            "observed_total_4_plus": sum(sum(t.actual) >= 4 for _, t in examples), "models": output}


def _direction(h, a):
    return int(h > a) - int(h < a)


def _families(grid, actual, favourite):
    h, a = np.indices(grid.shape)
    total = h + a
    margin = (h - a) * favourite
    ah, aa = actual
    actual_margin = (ah - aa) * favourite
    categories = {
        "total_4_plus": (total >= 4, ah + aa >= 4),
        "both_zero_or_one": ((h <= 1) & (a <= 1), ah <= 1 and aa <= 1),
        "favourite_win_by_1": (margin == 1, actual_margin == 1),
        "favourite_win_by_2": (margin == 2, actual_margin == 2),
        "favourite_win_by_3": (margin == 3, actual_margin == 3),
        "favourite_win_by_4_plus": (margin >= 4, actual_margin >= 4),
        "favourite_fails_to_win": (margin <= 0, actual_margin <= 0),
        "favourite_clean_sheet": ((a if favourite == 1 else h) == 0, (aa if favourite == 1 else ah) == 0),
        "favourite_concedes": ((a if favourite == 1 else h) > 0, (aa if favourite == 1 else ah) > 0),
    }
    return {key: [float(grid[mask].sum()), int(event)] for key, (mask, event) in categories.items()}


def game_metrics(target, forecast, reference):
    grid = explicit_grid(forecast)
    actual = target.actual
    p_actual = forecast.probability(actual)
    p_reference = explicit_grid(reference)
    home_win, away_win = np.tril(p_reference, -1).sum(), np.triu(p_reference, 1).sum()
    favourite = 1 if home_win >= away_win else -1
    top = tuple(int(x) for x in np.unravel_index(grid.argmax(), grid.shape))
    outcomes = [np.triu(grid, 1).sum(), np.trace(grid), np.tril(grid, -1).sum()]
    return {
        "fixture_id": target.fixture.fixture_id,
        "actual": actual,
        "top": top,
        "p": p_actual,
        "rank": int((grid > p_actual * (1 + 1e-12)).sum()) + 1,
        "loss": -math.log(max(1e-300, p_actual)),
        "brier": float(np.square(grid).sum() - 2 * p_actual + 1),
        "wdl_hit": int(np.argmax(outcomes) - 1 == _direction(*actual)),
        "strong_favourite": bool(max(home_win, away_win) >= STRONG_FAVOURITE),
        "family": _families(grid, actual, favourite),
        "score_probabilities": {s: float(grid[s]) for s in SCORE_LABELS},
        "rates": [forecast.home_rate, forecast.away_rate],
    }


def matched_pairs(grouped):
    """Pick one reproducible reference pair per date, independent of score labels."""
    for day, targets in sorted(grouped.items()):
        ordered = sorted(targets, key=lambda t: hashlib.sha256(
            f"{SEED}/{day}/{t.fixture.fixture_id}".encode()).digest())
        pair = next(((a, b) for a, b in combinations(ordered, 2) if not (
            {a.fixture.home_id, a.fixture.away_id} & {b.fixture.home_id, b.fixture.away_id})), None)
        if pair is not None:
            yield day, pair


def cutoff(targets):
    return min(t.fixture.kickoff for t in targets) - LEAD


def pair_metrics(targets, forecasts):
    left, right = forecasts
    ga, gb = explicit_grid(left), explicit_grid(right)
    lines = top_five(ga, gb)
    actual_a, actual_b = (t.actual for t in targets)
    ranks = actual_joint(ga, gb, actual_a, actual_b)
    p_actual = left.probability(actual_a) * right.probability(actual_b)
    hit = any((a, b) == (actual_a, actual_b) for a, b, _ in lines)
    return {
        "fixtures": [t.fixture.fixture_id for t in targets],
        "cutoff": cutoff(targets).isoformat(),
        "actual": [t.actual for t in targets],
        "marginals": [
            {"rates": [f.home_rate, f.away_rate], "probability": f.probability(t.actual),
             "rank": leg["rank"], "league_rates": [f.league_home_rate, f.league_away_rate],
             "home_strength": asdict(f.home_strength), "away_strength": asdict(f.away_strength),
             "results_used": f.results_used, "backfilled_results_used": f.backfilled_results_used}
            for t, f, leg in zip(targets, forecasts, ranks["legs"])
        ],
        "lines": lines,
        "coverage": coverage(lines),
        "hit": int(hit),
        "actual_probability": p_actual,
        "actual_rank": ranks["rank"],
    }


def interval(values):
    """Paired moving calendar-block 95% interval, retaining date gaps."""
    if len(values) < 2 * BLOCK_DAYS:
        return None
    length = (max(values) - min(values)).days + 1
    dates = [min(values) + timedelta(days=i) for i in range(length)]
    arr = np.array([values.get(d, np.nan) for d in dates])
    rng = np.random.default_rng(SEED)
    indices = rng.integers(0, length, (BOOTSTRAPS, math.ceil(length / BLOCK_DAYS), 1))
    indices = ((indices + np.arange(BLOCK_DAYS)) % length).reshape(BOOTSTRAPS, -1)[:, :length]
    draws = arr[indices]
    counts = np.isfinite(draws).sum(axis=1)
    averages = np.nansum(draws, axis=1)[counts > 0] / counts[counts > 0]
    return [float(q) for q in np.quantile(averages, [0.025, 0.975])]


def summarise_matches(rows):
    def subset(examples):
        score_counts = {}
        for scoreline in SCORE_LABELS:
            score_counts[f"{scoreline[0]}-{scoreline[1]}"] = {
                "modal_predictions": sum(x["top"] == scoreline for x in examples),
                "expected": sum(x["score_probabilities"][scoreline] for x in examples),
                "observed": sum(x["actual"] == scoreline for x in examples),
            }
        family = {}
        for row in examples:
            for key, (p, y) in row["family"].items():
                table = family.setdefault(key, {"expected": 0., "observed": 0, "brier_sum": 0.})
                table["expected"] += p
                table["observed"] += y
                table["brier_sum"] += (p - y) ** 2
        for table in family.values():
            table["brier"] = table.pop("brier_sum") / len(examples)
        return {"matches": len(examples), "score_counts": score_counts, "calibration_counts": family,
                "single_hits": sum(x["top"] == x["actual"] for x in examples),
                "wdl_hits": sum(x["wdl_hit"] for x in examples),
                "log_loss": sum(x["loss"] for x in examples) / len(examples) if examples else None,
                "brier": sum(x["brier"] for x in examples) / len(examples) if examples else None}

    return {"all": subset(rows), "strong_favourite": subset([x for x in rows if x["strong_favourite"]])}


def evaluate(targets, history, baseline, alternatives):
    """Train scores prequentially; choose each outer day's config on earlier inner days."""
    groups = defaultdict(list)
    for target in targets.values():
        groups[target.day].append(target)
    pairs = dict(matched_pairs(groups))
    names, configs = zip(*[("league_only", baseline), *alternatives.items()])
    pair_requests = [(t.fixture, cutoff(pair)) for pair in pairs.values() for t in pair]
    single_requests = [(t.fixture, cutoff((t,))) for t in targets.values()]
    singles, paired = [], []
    medium_pair_forecasts = None
    for name, config in zip(names, configs):
        match_forecasts = replay(fixtures=single_requests, results=history, config=config, results_only=True)
        pair_forecasts = replay(fixtures=pair_requests, results=history, config=config, results_only=True)
        if name == "medium":
            medium_pair_forecasts = pair_forecasts
        singles.append(match_forecasts)
        paired.append({d: pair_metrics(pair, [pair_forecasts[t.fixture.fixture_id] for t in pair])
                       for d, pair in pairs.items()})

    observed = []
    diagnostics, out_baseline, out_dynamic = {}, [], []
    reference_index = names.index("medium") if "medium" in names else 0
    dated_examples = []
    for day, fixtures in sorted(groups.items()):
        outer_cutoff = cutoff(fixtures)
        inner_pairs = [d for d in pairs if d < day and all(t.result_received < outer_cutoff for t in pairs[d])]
        inner_games = [t for d in groups if d < day for t in groups[d] if t.result_received < outer_cutoff]
        ready = len(inner_pairs) >= MIN_INNER_DAYS and len(inner_games) >= MIN_INNER_GAMES
        if ready and day in pairs:
            def inner_score(i):
                def loss(t):
                    p = singles[i][t.fixture.fixture_id].probability(t.actual)
                    return -math.log(max(p, 1e-300))

                return (-sum(paired[i][d]["hit"] for d in inner_pairs),
                        sum(loss(t) for t in inner_games) / len(inner_games), i)

            selected = min(range(len(configs)), key=inner_score)
            diagnostics[day.isoformat()] = {
                "inner_completed_reference_pairs": len(inner_pairs), "inner_verified_games": len(inner_games),
                "config_name": names[selected], "config": asdict(configs[selected]),
                "training_cutoff": outer_cutoff.isoformat(),
                "baseline": paired[0][day], "candidate": paired[selected][day],
            }
            for t in fixtures:
                baseline_grid = singles[0][t.fixture.fixture_id]
                candidate_grid = singles[selected][t.fixture.fixture_id]
                ref = singles[reference_index][t.fixture.fixture_id]
                out_baseline.append(game_metrics(t, baseline_grid, ref))
                out_dynamic.append(game_metrics(t, candidate_grid, ref))
                dated_examples.append((day, t))
            observed.append(day)

    comparison = {}
    for arm in ("baseline", "candidate"):
        records = [diagnostics[day.isoformat()][arm] for day in observed]
        n = len(records)
        comparison[arm] = {
            "days": n, "hits": sum(x["hit"] for x in records),
            "hit_rate": sum(x["hit"] for x in records) / n if n else None,
            "expected_hits": sum(x["coverage"] for x in records),
            "brier": sum((x["coverage"] - x["hit"]) ** 2 for x in records) / n if n else None,
            "hit_rate_interval_95": interval(dict(zip(observed, [x["hit"] for x in records]))),
        }

    fixed = {}
    for name, forecasts, pair_scores in zip(names, singles, paired):
        match_loss = [-math.log(max(1e-300, forecasts[t.fixture.fixture_id].probability(t.actual)))
                      for _, t in dated_examples]
        fixed[name] = {"matched_dates": len(observed),
                       "five_double_hits": sum(pair_scores[day]["hit"] for day in observed),
                       "expected_hits": sum(pair_scores[day]["coverage"] for day in observed),
                       "match_log_loss": float(np.mean(match_loss)) if match_loss else None}
    return {"cohort": "results_only_observed_reference_pairs",
            "slate_authentication": "unavailable",
            "source_result_substitution": "completed-cache results-only replay with kickoff plus four-hour proxy",
            "sydney_date_range": [min(groups).isoformat(), max(groups).isoformat()] if groups else [],
            "available_days": len(groups), "available_reference_pairs": len(pairs),
            "available_fixtures": len(targets), "excluded_from_outer_pairs": len(pairs) - len(observed),
            "full_daily_pair_selection_evaluable_days": 0, "prospective_v52_5_settled_days": 0,
            "strong_favourite_definition": {"common_forecast": names[reference_index],
                                            "minimum_side_win_probability": STRONG_FAVOURITE},
            "fixed_configurations_descriptive": fixed,
            "dispersion_trials_descriptive": dispersion_trial(
                observed, dated_examples, pairs, singles[reference_index], medium_pair_forecasts
            ) if medium_pair_forecasts is not None else None,
            "policy": {"pair_selection": "deterministic hash of fixture and date, no score labels",
                       "inner_selection": "most exact-five reference hits, then match log loss, then fixed order",
                       "matches_minimum": MIN_INNER_GAMES, "days_minimum": MIN_INNER_DAYS,
                       "block_calendar_days": BLOCK_DAYS, "bootstrap_draws": BOOTSTRAPS,
                       "configurations": {name: asdict(c) for name, c in zip(names, configs)}},
            "strength_history_matches": len(history), "reference_pair_summary": comparison,
            "daily_hit_gain_interval_95": interval({d: diagnostics[d.isoformat()]["candidate"]["hit"] -
                                                   diagnostics[d.isoformat()]["baseline"]["hit"] for d in observed}),
            "match_comparison": {"baseline": summarise_matches(out_baseline),
                                 "candidate": summarise_matches(out_dynamic)},
            "per_reference_pair": diagnostics}


def main():
    from v52_5_strength import LEAGUE_ONLY

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent / "data")
    parser.add_argument("--as-of", required=True, type=utc)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    targets, known, result_audit = archive_targets(args.root, args.as_of)
    history, history_audit = strength_history(args.root, known, args.as_of)
    report = evaluate(targets, history, LEAGUE_ONLY, CONFIGS)
    history_digest = hashlib.sha256()
    for result in sorted(history, key=lambda row: row.fixture.fixture_id):
        f = result.fixture
        row = [f.fixture_id, f.kickoff.isoformat(), f.home_id, f.away_id, f.league_id,
               result.home_goals, result.away_goals]
        history_digest.update((json.dumps(row, separators=(",", ":")) + "\n").encode())
    report.update(as_of_utc=args.as_of.isoformat(), version="v52.5-results-only-v1",
                  result_audit=dict(result_audit), history_audit=dict(history_audit),
                  normalized_results_sha256=history_digest.hexdigest(),
                  development_end_sydney_exclusive=DEVELOPMENT_END.isoformat())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
