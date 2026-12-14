"""Read-only historical diagnostics for the disconnected V52.3 components."""

from collections import Counter, defaultdict
import math
from pathlib import Path

import numpy as np
from scipy.stats import poisson

import v47_pro_five as archive
import v51_model as v51
from v52_4_evidence import parse_evidence_json
import v51_sources as sources
import v52_3_intelligence as v523


def identities(game):
    return tuple(str(game.get(k) or "") for k in
                 ("fixture_id", "home_team_id", "away_team_id", "league_id"))


def result_received_at(row):
    """Effective outcome availability when the archive overlays a correction."""
    received = v523.utc(row["verified_at_utc"])
    if row.get("corrected_at_utc") is not None:
        received = max(received, v523.utc(row["corrected_at_utc"]))
    return received


def original_results(root, as_of):
    """Load immutable V47 results with their original local observation time."""
    for path in sorted((Path(root) / archive.OUT_NAME / "results").glob("*.json")):
        try:
            row = parse_evidence_json(path.read_bytes())
            fid, home, away, league = identities(row)
            kickoff, verified = v523.utc(row["kickoff_utc"]), v523.utc(row["verified_at_utc"])
            h, a = row["home_goals"], row["away_goals"]
            if (not all(x.isascii() and x.isdecimal() and int(x) > 0 for x in (fid, home, away, league))
                    or fid != path.stem or home == away or row["provider"] != "API-Football"
                    or not kickoff < verified < as_of or row["evidence_version"] != 2
                    or row["status"] not in ("FT", "AET", "PEN") or row["score_basis"] != "regulation"
                    or not all(type(x) is int and x >= 0 for x in (h, a))):
                continue
        except (OSError, KeyError, ValueError, TypeError, AttributeError):
            continue
        yield {"fixture_id": fid, "kickoff": kickoff, "verified_at": verified,
               "home": home, "away": away, "league_id": league, "home_goals": h, "away_goals": a,
               "provider": "API-Football", "status": "FINISHED", "score_basis": "regulation",
               "evidence_class": "immutable_v47_regulation_result"}


def _merge_at(history, frozen, cutoff, conflicts):
    """Combine visible observations, dropping fixtures with contradictory evidence."""
    keys = ("kickoff", "home", "away", "league_id", "home_goals", "away_goals")
    rows = {}
    for collection in (history, frozen):
        for row in collection:
            fid = row["fixture_id"]
            if fid in conflicts or row["verified_at"] >= cutoff:
                continue
            previous = rows.get(fid)
            if previous and any(previous[key] != row[key] for key in keys):
                conflicts.add(fid)
                rows.pop(fid)
            elif previous is None or row["verified_at"] < previous["verified_at"]:
                rows[fid] = row
    return rows.values()


def archive_market(root, fixture, cutoff, prior):
    """Evaluate legacy derived prices as diagnostics, with no strict evidence promotion."""
    fid, _, _, league = identities(fixture)
    eligible = {}
    seen = set()
    for path in sorted((Path(root) / archive.OUT_NAME / "odds" / fid).glob("*.json")):
        try:
            rec = parse_evidence_json(path.read_bytes())
            digest = rec.pop("record_sha256")
            quotes = rec["correct_score_market_quotes"]
            observed = v523.utc(rec["observed_at_utc"])
            if (digest in seen or archive.digest(rec) != digest or rec["fixture_id"] != fid
                    or observed > cutoff or str(rec["query"].get("league")) != league
                    or not quotes or any(
                        q.get("provider") != "API-Football" or q["fixture_id"] != fid
                        or v523.utc(q["kickoff_utc"]) != v523.utc(fixture["kickoff_utc"])
                        for q in quotes)):
                continue
            seen.add(digest)
            for book, available in rec.get("other_markets", {}).items():
                for kind, target, labels in [
                    ("btts", None, ("Yes", "No")),
                    ("1x2", None, ("Home", "Draw", "Away")),
                    *[("over_under", n + .5, (f"Over {n + .5}", f"Under {n + .5}")) for n in range(5)],
                ]:
                    market = available.get(kind) or {}
                    prices = market.get("prices") or {}
                    if kind in {"1x2", "btts"} and set(prices) != set(labels):
                        continue
                    if not all(type(prices.get(label)) in (float, int) and
                               math.isfinite(prices[label]) and prices[label] > 1 for label in labels):
                        continue
                    published = v523.utc(market["update_utc"])
                    if published > observed:
                        continue
                    key = book, kind, target
                    if key not in eligible or (published, observed) > eligible[key][:2]:
                        eligible[key] = published, observed, [prices[label] for label in labels]
        except (OSError, KeyError, ValueError, TypeError, AttributeError):
            continue
    if not eligible:
        return {"status": "no_complete_timestamped_legacy_market"}
    output = {"status": "legacy_archive_diagnostic", "complete_book_markets": len(eligible)}
    for method in ("proportional", "power"):
        # Pool equal-weight, same-market targets after de-vigging each complete book.
        pooled = defaultdict(list)
        wdl_targets = []
        for (_, kind, line), (_, _, odds) in eligible.items():
            fair = v523.devig(odds, method)
            if kind == "1x2":
                wdl_targets.append(fair)
            else:
                pooled[("over" if kind == "over_under" else kind, line)].append(fair[0])
        constraints = [(kind, line, float(np.mean(probs)), 1.0)
                       for (kind, line), probs in sorted(pooled.items())]
        q, residuals = v523.reconstruct(prior, constraints)
        output[method] = {"normalization": float(q.sum()), "overflow_mass": float(
            q[-1, :].sum() + q[:-1, -1].sum()),
            "residuals": [{"market": kind, "line": line, "target": target, "residual": residual}
                          for (kind, line, target, _), residual in zip(constraints, residuals)]}
        if wdl_targets:
            targets = np.mean(wdl_targets, axis=0)
            output[method]["wdl_residual_bounds"] = {
                side: {"target": float(target), "minimum_residual": lower - target,
                       "maximum_residual": upper - target}
                for (side, (lower, upper)), target in zip(wdl_bounds(q).items(), targets)
            }
    return output


def wdl_bounds(grid):
    """Withhold double-overflow orientation unless an explicit model supplies it."""
    q = v523.grid(grid)
    bound = float(q[-1, -1])
    known = {"home": float(np.tril(q, -1).sum()),
             "draw": float(np.trace(q[:-1, :-1])),
             "away": float(np.triu(q, 1).sum())}
    return {outcome: (p, min(1., p + bound)) for outcome, p in known.items()}


def _profile(games, team, cutoff, model):
    windows = (5, 10, 20)
    rows = [[r["fixture_id"], r["kickoff"].isoformat(), r["home"], r["away"],
             r["home_goals"], r["away_goals"], None] for r in games]
    profile = sources.team_profile(rows, team, cutoff, windows=windows)
    own = sorted((r for r in games if team in (r["home"], r["away"])),
                 key=lambda r: r["kickoff"], reverse=True)
    for n in windows:
        entry = profile.get(f"last_{n}")
        if not entry:
            continue
        opponents = [r["away"] if r["home"] == team else r["home"] for r in own[:n]]
        entry["opponents_mean_log_attack_at_cutoff"] = float(
            np.mean([model["attack"][opp] for opp in opponents]))
        entry["opponents_mean_log_defence_weakness_at_cutoff"] = float(
            np.mean([model["defence_weakness"][opp] for opp in opponents]))
        entry["failure_to_score"] = entry["scored_share"]["0"]
    return profile


def _baseline_rates(rows, cutoff):
    weights = [2 ** (-(cutoff - g["kickoff"]).total_seconds() / (180 * 86400)) for g in rows]
    return [float(np.average([g[f"{side}_goals"] for g in rows], weights=weights))
            for side in ("home", "away")]


def folded_poisson(home, away, rho=0):
    """Exact probabilities below ten and survival mass for each overflow axis."""
    home, away = max(home, .02), max(away, .02)
    def marginal(rate):
        return np.r_[poisson.pmf(np.arange(10), rate), poisson.sf(9, rate)]

    grid = np.outer(marginal(home), marginal(away))
    corrections = np.array([[1 - home * away * rho, 1 + home * rho],
                            [1 + away * rho, 1 - rho]])
    if (corrections < 0).any():
        raise ValueError("Dixon–Coles correction gives negative probability")
    grid[:2, :2] *= corrections
    return v523.grid(grid)


class OpponentChallenger:
    """V52.3 rates with the verified immutable history available at each lock."""

    def __init__(self, history, frozen):
        self.history = history
        self.frozen = tuple(frozen)
        self.cutoff = None
        self.games = defaultdict(list)
        self.models = {}

    def fit(self, league, cutoff):
        if cutoff != self.cutoff:
            self.cutoff = cutoff
            self.games.clear()
            self.models.clear()
            observed, conflicts = self.history.snapshot_at(cutoff)
            for match in _merge_at(observed, self.frozen, cutoff, conflicts):
                self.games[match["league_id"]].append(match)
        games = self.games.get(league, [])
        if not games:
            return None, games
        if league not in self.models:
            self.models[league] = v523.opponent_adjusted(games, cutoff)
        return self.models[league], games

    def replay_grid(self, model, cutoff):
        fixture = model["row"]["forecast"]
        _, home, away, league = identities(fixture)
        league = league or str(archive.LEAGUE_IDS.get(fixture.get("competition")) or "")
        fit, _ = self.fit(league, cutoff)
        if not fit or not {home, away} <= fit["attack"].keys():
            return None
        return folded_poisson(*v523.rates(fit, home, away))


def evaluate(root, now, records, finals, *, challenger):
    """Fixed challenger versus league-only rates on matched historical fixtures.

    This is a development diagnostic over the observed frozen-game cohort.
    Inputs and results are as-of checked separately for each example.
    """
    counts = Counter()
    forecasts = []
    market_examples = []
    for rec in sorted(records, key=lambda row: row["fixture"]["kickoff_utc"]):
        fixture = rec["fixture"]
        fid, home, away, league = identities(fixture)
        ko = v523.utc(fixture["kickoff_utc"])
        cutoff = v523.shared_cutoff(ko, ko)
        if cutoff >= now or str(rec["sydney_date"]) >= v523.SEALED_START:
            continue
        final = finals.get(("API-Football", fid)) or {}
        if not final or identities(final) != (fid, home, away, league):
            counts["missing_or_mismatched_result_identity"] += 1
            continue
        try:
            verified = result_received_at(final)
            actual = final["home_goals"], final["away_goals"]
            if (v523.utc(final["kickoff_utc"]) != ko or not ko < verified <= now
                    or final["provider"] != "API-Football"
                    or final["score_basis"] != "regulation" or final["status"] not in ("FT", "AET", "PEN")
                    or not all(type(x) is int and x >= 0 for x in actual)):
                raise ValueError("unverified result")
        except (KeyError, TypeError, ValueError, AttributeError):
            counts["missing_or_mismatched_result_identity"] += 1
            continue
        counts["verified_fixtures"] += 1
        # Market residuals are independent of actual scores. Each residual example
        # uses the stored market prior only when its own cutoff met registration.
        try:
            market_cutoff = v523.utc(rec["cutoff_utc"])
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            market_cutoff = None
            counts["invalid_frozen_market_cutoff"] += 1
        if market_cutoff is not None and market_cutoff <= cutoff:
            try:
                prior = np.array(rec["market_grid"], dtype=float)
            except (KeyError, TypeError, ValueError, OverflowError):
                prior = np.empty(0)
            if (prior.shape != (11, 11) or not np.isfinite(prior).all()
                    or (prior < 0).any() or abs(prior.sum() - 1) > .000061):
                counts["invalid_frozen_market_prior"] += 1
            else:
                prior /= prior.sum()  # legacy frozen grids were rounded on disk
                market = archive_market(root, fixture, cutoff, prior)
                counts[market["status"]] += 1
                if market["status"] == "legacy_archive_diagnostic":
                    market_examples.append({"fixture_id": fid, "cutoff_utc": cutoff.isoformat(), **market})
        model, games = challenger.fit(league, cutoff)
        if not model:
            counts["no_league_results_before_cutoff"] += 1
            continue
        if not {home, away} <= model["attack"].keys():
            counts["unseen_team"] += 1
            continue
        expected = v523.rates(model, home, away)
        plain = tuple(max(rate, 1e-6) for rate in _baseline_rates(games, cutoff))
        grids = {
            "league_poisson": folded_poisson(*plain),
            "league_dixon_coles": folded_poisson(*plain, rho=v51.DEFAULT_RHO),
            "opponent_poisson": folded_poisson(*expected),
        }
        forecasts.append({
            "fixture_id": fid, "day": rec["sydney_date"], "league": league,
            "cutoff_utc": cutoff.isoformat(), "training_games": model["games"],
            "training_evidence": dict(Counter(g["evidence_class"] for g in games)),
            "home": {"attack": model["attack"][home], "defence_weakness": model["defence_weakness"][home],
                     "windows": _profile(games, home, cutoff, model)},
            "away": {"attack": model["attack"][away], "defence_weakness": model["defence_weakness"][away],
                     "windows": _profile(games, away, cutoff, model)},
            "estimated_goal_rates": list(expected), "actual": actual,
            "folded_score_loss": {name: -math.log(max(1e-15, float(q[tuple(min(x, 10) for x in actual)])))
                                  for name, q in grids.items()},
            "score_family_probabilities": {name: {f"{h}-{a}": float(q[h, a])
                                            for h, a in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 2),
                                                         (2, 0), (3, 0), (3, 1), (4, 0), (4, 1))}
                                           for name, q in grids.items()},
        })
    means = {name: float(np.mean([row["folded_score_loss"][name] for row in forecasts]))
             for name in forecasts[0]["folded_score_loss"]} if forecasts else {}
    score_families = {}
    if forecasts:
        for method in means:
            score_families[method] = {
                score: {"expected": math.fsum(row["score_family_probabilities"][method][score]
                                              for row in forecasts),
                        "observed": sum("-".join(map(str, row["actual"])) == score for row in forecasts)}
                for score in forecasts[0]["score_family_probabilities"][method]
            }
    return {"status": "development_diagnostic", "counts": dict(counts), "fixtures": forecasts,
            "score_family_calibration_counts": score_families,
            "matched_games": len(forecasts), "matched_days": sorted({r["day"] for r in forecasts}),
            "mean_folded_log_loss": means, "market_examples": market_examples}
