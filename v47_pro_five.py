"""V47 Pro five exact-score doubles: bookmaker-calibrated, live and self-settling.

What changed versus V8/V45 and why (measured on 233 settled fixtures with
archived pre-kickoff correct-score prices, see ``V47_PRO_FIVE_DOUBLES.md``):

* The bookmakers' own correct-score prices were collected but never used as
  probabilities. De-margined with the power method and combined as the median
  across bookmakers, they beat the V8 grid on score log loss in a
  chronological hold-out (2.927 vs 2.988) and on simulated five-double hits.
* V8 under-predicts draws and 1-1 (live Dixon-Coles correction is off).
  A fixed draw lift is applied before blending.
* The broad V24 odds catalog stopped matching the fixtures this app forecasts
  (0 of 247 in the 4 Dec status). V47 requests odds by league and date for
  exactly the forecast fixtures, then refreshes the chosen pair after
  lineups are normally published, so the prices already include team news.
* The pair is chosen purely by calibrated five-cell coverage; no unvalidated
  evidence-score multiplier.

Frozen sets are write-once and graded only against independently verified
regulation-time finals. This raises the realistic hit rate; it does NOT make
70% possible for five exact-score combinations on two matches.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time as dt_time, timedelta, timezone
from itertools import combinations
import heapq
import json
import math
import os
from pathlib import Path
import statistics

from five_double_accuracy import SYDNEY, _final, _result_index, wilson
from source_capture_clock import capture_clock
from v44_early_history import _once, digest

VERSION = "v47-market-calibrated-five-v6"
ROOT = Path("data")
OUT_NAME = "v47_pro_five"
MODEL_KEYS = ("v8", "v8_near")

# Fixed before the hold-out check; see the validation report for the grid.
MARKET_WEIGHT = 0.85
MODEL_DRAW_LIFT = 1.2
MARKET_DRAW_LIFT = 1.1
# Exact scores use no market draw lift. On 1,889 league games (19 Nov - 6 Dec 2026)
# the lift predicted 26.7% draws against 25.0% real, and pairs ranked without it
# won more often in both halves (top 100 pairs a day: 9.3% vs 8.8%, 10.6% vs 9.2%).
# The Result Five Double keeps the lift: there it matched reality (76.2% vs 76.1%).
EXACT_MARKET_DRAW_LIFT = 1.0
# Exact scores skip the sharpening for games whose most likely score is already
# priced at 13% or more. Those games were overconfident (top score 16%+: five
# most likely scores predicted 64.1%, real 53.3%) and won the daily ranking too
# often. On 1,846 league games, the top 30 pairs a day won 11.8% / 14.0% (first /
# second half) against 9.7% / 12.0%; better on 7 days, worse on 3. Evidence is
# promising, not proven, so it is checked side by side on every new day from
# 7 Dec 2026 and switched off automatically if it does worse (exact_rules.json).
EXACT_TEMPER_AT = 0.13
EXACT_RULES = "exact_rules.json"
# Multi-market blend for exact scores. A Poisson goals model is fitted to the
# match-winner, over/under 2.5 / 3.5 and both-teams-to-score prices (larger,
# lower-margin markets) and blended in geometrically at 25%. Tested 6 Dec 2026
# on 1,041 league games with both kinds of prices set >= 20 min before kickoff:
# log loss 2.9317 -> about 2.927 (w 0.2: -0.0043, se 0.0009; w 0.3: -0.0054,
# se 0.0013; better in both halves), top 10 pairs a day won 21-24 times vs 17
# (better on 6 days, worse on 1). On trial like the concentration rule.
MULTI_MARKET_WEIGHT = 0.25
OTHER_MARKETS = ("1x2", "over_2_5", "over_3_5", "btts_yes")
# V47.2: bookmaker correct-score lists are slightly under-confident on their
# likeliest scorelines (top coverage quintile: 7.3% estimated, 9.4% won).
# p**1.1 improved hold-out log loss 2.920 -> 2.911 without hurting the tuning half.
MARKET_SHARPEN = 1.1
MIN_SCORE_PRICES = 12          # a bookmaker must list at least 12 scorelines
MAX_QUOTE_AGE = timedelta(hours=48)
MAX_FORECAST_AGE = timedelta(hours=96)
MAX_GOALS = 10
# Strong day: the estimated chance that one of the five wins is at least this.
# 6 Dec research (1,210 settled matches, 56,934 same-day pairs): pairs estimated
# 10-11% won 7.5% (703 pairs), pairs estimated 11%+ won 14.8% (318 pairs).
DEFAULT_STRONG_COVERAGE = 0.11

# Lineups are normally published about 60 minutes before kickoff. Refresh the
# chosen pair's prices after that and freeze shortly afterwards.
# V47.3: prices are sharpest just before kickoff, so refresh after lineups
# (about 60 min out) and again about 20-40 min out, then lock 20 min before.
REFRESH_WINDOW = (timedelta(minutes=21), timedelta(minutes=62))
DECISION_LEAD = timedelta(minutes=20)
MIN_LEAD = timedelta(minutes=10)
# Owner, 8 Dec 2026: the daily picks (official pair, V49 double, V49 Seven) lock at
# 12am Sydney on their day, or 20 minutes before their first match if that is earlier.
# None turns the 12am lock off (lock 20 minutes before the first match only).
DAILY_LOCK_SYDNEY = dt_time(0, 0)
EARLY_CAPTURE_HORIZON = timedelta(hours=30)
EARLY_RECAPTURE_AFTER = timedelta(hours=8)
LATE_RECAPTURE_AFTER = timedelta(minutes=18)
# Owner, 29 Dec 2026: prices of the leagues in ``LEAGUE_IDS`` are looked at more often. The provider renews them about every
# four hours and the locks accept six. Own daily share of the early bucket, after everything that was there before.
TOP_RECAPTURE_AFTER = timedelta(hours=3)
TOP_PER_DAY = 160
# An answer whose prices are older than the ones of an answer that was received this recently is not stored: the provider's
# pages can disagree. Later it is, because an older valid list is better than none (a receipt counts for 90 minutes).
NEWER_KEPT = timedelta(minutes=75)
DEFAULT_DAILY_REQUESTS = 600     # early pricing, fixture lists and research (paid plan: 7,500/day)
AHEAD_RESERVE = 150              # of these: never used for a day whose pair is only being named
DEFAULT_LIVE_REQUESTS = 60       # separate bucket: post-lineup re-pricing and finals
# V52 fix (13 Dec 2026): on 12 Dec the live bucket was spent by 16:02 UTC (re-pricing and
# finals of V51's every-game locks), so no final could be fetched for the rest of the UTC day
# while the daily bucket still had 265 requests left (Cagliari v Venezia, full time ~15:55,
# stayed pending until another workflow stored it at 20:13). Finals may now fall back to the
# daily bucket, at most FINALS_FALLBACK requests a day (20 fixtures each); pricing never can.
FINALS_FALLBACK = 60
RESULT_RETRY = timedelta(minutes=60)
MAX_DAILY_REQUESTS = 3000
LEAGUE_IDS = {"PL": 39, "PD": 140, "BL1": 78, "SA": 135, "FL1": 61, "CL": 2, "EL": 3,
              "DED": 88, "PPL": 94, "BSA": 71, "ELC": 40, "EL1": 41, "CIT": 137, "LMX": 262}
CALENDAR_YEAR_LEAGUES = {"BSA"}
BAD = (ValueError, TypeError, KeyError, OSError, AttributeError, ArithmeticError)


def utc(value):
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(
        str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timezone_required")
    return parsed.astimezone(timezone.utc)


def strong_threshold(environ=None):
    env = os.environ if environ is None else environ
    try:
        value = float(env.get("V47_MIN_COVERAGE") or DEFAULT_STRONG_COVERAGE)
    except (TypeError, ValueError):
        value = DEFAULT_STRONG_COVERAGE
    return min(max(value, 0.0), 1.0)


def sydney_day(value):
    return utc(value).astimezone(SYDNEY).date().isoformat()


def lock_at(day, first_kickoff):
    """When a daily pick for this Sydney day locks (UTC)."""
    by_kickoff = utc(first_kickoff) - DECISION_LEAD
    if DAILY_LOCK_SYDNEY is None:
        return by_kickoff
    daily = datetime.combine(date.fromisoformat(day), DAILY_LOCK_SYDNEY, tzinfo=SYDNEY)
    return min(by_kickoff, daily.astimezone(timezone.utc))


def lock_reason(cutoff, first_kickoff):
    """'sydney_daily_lock' when the 12am lock, not the first kickoff, triggered the lock."""
    return "own_first_kickoff" if utc(cutoff) >= utc(first_kickoff) - DECISION_LEAD else "sydney_daily_lock"


# ----------------------------------------------------------------- probability

def devig_power(implied):
    """Remove bookmaker margin with the power method (sum p**k == 1).

    Proportional scaling hands too much probability to long-shot scorelines
    (favourite-longshot bias); the power method keeps more on likely scores.
    """
    values = {k: float(v) for k, v in implied.items() if v > 0}
    if not values or sum(values.values()) < 1:
        return None
    lo, hi = 1.0, 4.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if sum(v ** mid for v in values.values()) > 1:
            lo = mid
        else:
            hi = mid
    out = {k: v ** hi for k, v in values.items()}
    total = sum(out.values())
    return {k: v / total for k, v in out.items()}


def _score_key(score):
    h, a = (int(x) for x in score)
    if h < 0 or a < 0:
        raise ValueError("negative_score")
    return h, a


def market_distribution(quotes, *, cutoff, kickoff=None, publication_only=False, coherent=None):
    """Median de-margined correct-score distribution across bookmakers.

    Decisions from ``v53_market.COHERENT_FROM_UTC`` read one coherent list per bookmaker
    (``v53_market``); the code below stays for earlier decisions, so that a replay of an old
    lock selects exactly the prices that lock selected. ``coherent`` overrides the date."""
    import v53_market
    cutoff = utc(cutoff)
    if v53_market.active(cutoff) if coherent is None else coherent:
        return v53_market.distribution(quotes, cutoff=cutoff, kickoff=kickoff, publication_only=publication_only)
    latest = defaultdict(dict)
    newest = None
    for q in quotes or []:
        try:
            if q.get("market") != "correct_score_90min":
                continue
            updated = utc(q["updated_at_utc"])
            observed = updated if publication_only else utc(q["observed_at_utc"])
            ko = utc(q["kickoff_utc"])
            if kickoff is not None and abs((ko - utc(kickoff)).total_seconds()) > 300:
                continue
            if not (updated <= observed <= cutoff < ko
                    and cutoff - observed <= MAX_QUOTE_AGE):
                continue
            price = float(q["decimal_odds"])
            if not math.isfinite(price) or price <= 1:
                continue
            key = _score_key(q["score"])
            book = str(q["bookmaker"]).strip()
            previous = latest[book].get(key)
            if previous is None or observed > previous[0]:
                latest[book][key] = (observed, price)
        except BAD:
            continue
    per_book, books = [], []
    for book, prices in sorted(latest.items()):
        # Use one consistent price list per bookmaker: its newest capture. Mixing
        # in an older price for a scoreline the bookmaker has since withdrawn
        # happened in 112 of 9,650 lists (no measurable accuracy effect, but wrong).
        newest_capture = max(o for o, _ in prices.values())
        snapshot = {k: x for k, x in prices.items() if x[0] == newest_capture}
        if len(snapshot) >= MIN_SCORE_PRICES:
            prices = snapshot
        if len(prices) < MIN_SCORE_PRICES:
            continue
        fair = devig_power({k: 1 / p for k, (_, p) in prices.items()})
        if fair is None:  # incomplete list (no margin) cannot be normalized honestly
            continue
        per_book.append(fair)
        books.append(book)
        stamp = max(o for o, _ in prices.values())
        newest = stamp if newest is None or stamp > newest else newest
    if not per_book:
        return None
    keys = set().union(*per_book)
    med = {k: statistics.median([d.get(k, 0.0) for d in per_book]) for k in keys}
    total = sum(med.values())
    return {"probs": {k: v / total for k, v in med.items() if v > 0},
            "bookmakers": books,
            ("newest_publication_utc" if publication_only else "newest_observed_utc"): newest.isoformat()}


def grid_probs(matrix):
    probs = {}
    for h, row in enumerate(matrix):
        for a, p in enumerate(row):
            p = float(p)
            if not math.isfinite(p) or p < 0:
                raise ValueError("invalid_grid")
            if p > 0:
                probs[(h, a)] = p
    total = sum(probs.values())
    if not total > 0:
        raise ValueError("empty_grid")
    return {k: v / total for k, v in probs.items()}


def draw_lift(probs, lift):
    out = {k: v * (lift if k[0] == k[1] else 1.0) for k, v in probs.items()}
    total = sum(out.values())
    return {k: v / total for k, v in out.items()}


def sharpen(probs, power=MARKET_SHARPEN):
    out = {k: v ** power for k, v in probs.items()}
    total = sum(out.values())
    return {k: v / total for k, v in out.items()}


def calibrated(model_probs, market_probs, *, market_draw_lift=MARKET_DRAW_LIFT, temper_at=None):
    """Market-led blend. ``model_probs`` is None for market-only (worldwide) legs.

    Exact-score picks use ``exact_calibrated``; the Result Five Double uses the
    defaults. With ``temper_at`` set, a market whose top score is already that
    likely is not sharpened.
    """
    if market_probs is None:
        if model_probs is None:
            raise ValueError("no_probabilities")
        return draw_lift(model_probs, MODEL_DRAW_LIFT)
    concentrated = temper_at is not None and max(market_probs.values()) >= temper_at
    market = draw_lift(sharpen(market_probs, 1.0 if concentrated else MARKET_SHARPEN), market_draw_lift)
    if model_probs is None:
        return market
    model = draw_lift(model_probs, MODEL_DRAW_LIFT)
    keys = set(model) | set(market)
    out = {k: MARKET_WEIGHT * market.get(k, 0.0) + (1 - MARKET_WEIGHT) * model.get(k, 0.0)
           for k in keys}
    total = sum(out.values())
    return {k: v / total for k, v in out.items() if v > 0}


def to_grid(probs, size=MAX_GOALS + 1):
    grid = [[0.0] * size for _ in range(size)]
    for (h, a), p in probs.items():
        grid[min(h, size - 1)][min(a, size - 1)] += p
    return grid


def _switched_off(root, name, as_of=None):
    """Whether the daily check had switched a rule off, now or at ``as_of``.

    A replay of an earlier lock must use the rule that lock used. The concentration rule was
    switched off on 22 Dec 2026 at 02:20 UTC; until this check knew the date, every replay of an
    older pick silently used today's rule and no longer reproduced the frozen record."""
    rules = _rules(root)
    if not rules.get(name):
        return False
    try:
        return as_of is None or utc(as_of) >= utc(rules["decisions"][name]["decided_at_utc"])
    except (KeyError, *BAD):
        return True


def exact_temper(root=ROOT, as_of=None):
    """The active concentration rule: 13%, unless the daily check switched it off."""
    return None if _switched_off(root, "temper_off", as_of) else EXACT_TEMPER_AT


def _rules(root):
    try:
        return json.loads((Path(root) / OUT_NAME / EXACT_RULES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def multi_market_on(root=ROOT, as_of=None):
    return not _switched_off(root, "multi_market_off", as_of)


def _fair(prices):
    inv = {k: 1 / x for k, x in prices.items() if x and x > 1}
    total = sum(inv.values())
    return {k: x / total for k, x in inv.items()} if total > 0 else None


def other_market_quotes(record_markets, observed):
    """Turn stored raw prices ({book: {kind: {update_utc, prices}}}) into fair quotes."""
    out = []
    for book, kinds in (record_markets or {}).items():
        for kind, entry in (kinds or {}).items():
            prices = {str(k).casefold(): x for k, x in (entry.get("prices") or {}).items()}
            groups = {}
            if kind == "1x2":
                groups["1x2"] = {"home": prices.get("home"), "draw": prices.get("draw"), "away": prices.get("away")}
            elif kind == "over_under":
                for line in ("2.5", "3.5"):
                    groups[f"over_{line.replace('.', '_')}"] = {"yes": prices.get(f"over {line}"),
                                                                "no": prices.get(f"under {line}")}
            elif kind == "btts":
                groups["btts_yes"] = {"yes": prices.get("yes"), "no": prices.get("no")}
            for market, raw in groups.items():
                if any(x is None for x in raw.values()):
                    continue
                fair = _fair(raw)
                if fair:
                    out.append({"bookmaker": book, "market": market, "fair": fair,
                                "observed_at_utc": observed,
                                "updated_at_utc": entry.get("update_utc")})
    return out


def load_other_markets(root, fixture_id):
    """Match-winner, over/under and both-teams-to-score quotes for one fixture."""
    fid = str(fixture_id)
    quotes = []
    for path in sorted((Path(root) / "v24_market_catalog" / "fixtures" / fid).glob("*.json")):
        try:
            snap = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for market in OTHER_MARKETS:
            for q in ((snap.get("market_types") or {}).get(market) or {}).get("quotes") or []:
                if isinstance(q, dict) and isinstance(q.get("fair"), dict):
                    quotes.append(dict(q, market=market))
    for path in sorted((Path(root) / OUT_NAME / "odds" / fid).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        quotes += other_market_quotes(rec.get("other_markets"), rec.get("observed_at_utc"))
    return quotes


def other_market_consensus(quotes, *, cutoff, kickoff, publication_only=False):
    """Median fair probabilities per market from >= 3 bookmakers, pre-lock only."""
    cutoff, kickoff = utc(cutoff), utc(kickoff)
    latest = {m: {} for m in OTHER_MARKETS}
    for q in quotes:
        try:
            updated = utc(q["updated_at_utc"])
            observed = updated if publication_only else utc(q["observed_at_utc"])
        except (KeyError, *BAD):
            continue
        if q.get("market") not in latest or not (updated <= observed <= cutoff < kickoff
                                                  and cutoff - observed <= MAX_QUOTE_AGE):
            continue
        prev = latest[q["market"]].get(q["bookmaker"])
        if prev is None or observed > prev[0]:
            latest[q["market"]][q["bookmaker"]] = (observed, q["fair"])
    out = {}
    for market, books in latest.items():
        if len(books) < 3:
            continue
        keys = set().union(*(fair.keys() for _, fair in books.values()))
        med = {k: statistics.median(fair.get(k, 0.0) for _, fair in books.values()) for k in keys}
        total = sum(med.values())
        if total > 0:
            out[market] = {k: x / total for k, x in med.items()}
    return out if "1x2" in out and "over_2_5" in out else None


_LAMBDAS = None


def poisson_fit(consensus):
    """Independent Poisson goals fitted to the other markets (least squares)."""
    import numpy as np
    global _LAMBDAS
    if _LAMBDAS is None:
        lam = np.arange(0.2, 3.6, 0.05)
        goals = np.arange(11)
        fact = np.array([math.factorial(int(g)) for g in goals], dtype=float)
        pmf = np.exp(-lam)[:, None] * lam[:, None] ** goals[None, :] / fact[None, :]
        h, a = np.meshgrid(goals, goals, indexing="ij")
        groups = {"1x2": {"home": h > a, "draw": h == a, "away": h < a},
                  "over_2_5": {"yes": h + a > 2.5, "no": h + a <= 2.5},
                  "over_3_5": {"yes": h + a > 3.5, "no": h + a <= 3.5},
                  "btts_yes": {"yes": (h > 0) & (a > 0), "no": (h == 0) | (a == 0)}}
        sums = {m: {g: np.einsum("xi,yj,ij->xy", pmf, pmf, mask.astype(float)) for g, mask in gs.items()}
                for m, gs in groups.items()}
        _LAMBDAS = (pmf, sums)
    pmf, sums = _LAMBDAS
    err = 0
    for market, target in consensus.items():
        for group, table in sums[market].items():
            err = err + (table - target.get(group, 0.0)) ** 2
    x, y = np.unravel_index(int(np.argmin(err)), err.shape)
    return {(i, j): float(pmf[x, i] * pmf[y, j]) for i in range(11) for j in range(11)}


def multi_market(probs, consensus, weight=MULTI_MARKET_WEIGHT):
    """Geometric blend of the exact-score probabilities with the fitted goals model."""
    model = poisson_fit(consensus)
    out = {k: (p ** (1 - weight)) * (max(model.get(k, 1e-9), 1e-9) ** weight) for k, p in probs.items()}
    total = sum(out.values())
    return {k: x / total for k, x in out.items()}


def exact_calibrated(model_probs, market_probs, root=ROOT, *, temper_at="active"):
    """Exact-score probabilities: no market draw lift, concentration rule applied."""
    return calibrated(model_probs, market_probs, market_draw_lift=EXACT_MARKET_DRAW_LIFT,
                      temper_at=exact_temper(root) if temper_at == "active" else temper_at)


def optimal_five(first, second, k=5):
    """Exact top-k joint scorelines under independence (top-k of each leg suffices)."""
    a = heapq.nlargest(k, first.items(), key=lambda x: (x[1], -x[0][0], -x[0][1]))
    b = heapq.nlargest(k, second.items(), key=lambda x: (x[1], -x[0][0], -x[0][1]))
    joint = sorted(((pa * pb, sa, sb, pa, pb) for sa, pa in a for sb, pb in b),
                   key=lambda r: (-r[0], r[1], r[2]))[:k]
    rows = [{"score1": f"{sa[0]}-{sa[1]}", "score2": f"{sb[0]}-{sb[1]}",
             "first_probability": pa, "second_probability": pb, "joint_probability": p}
            for p, sa, sb, pa, pb in joint]
    return rows, sum(r["joint_probability"] for r in rows)


# --------------------------------------------------------------- data access

def _walk_quotes(obj, sink):
    if isinstance(obj, dict):
        quotes = obj.get("correct_score_market_quotes")
        if isinstance(quotes, list):
            sink.extend(q for q in quotes if isinstance(q, dict))
        for value in obj.values():
            if isinstance(value, (dict, list)):
                _walk_quotes(value, sink)
    elif isinstance(obj, list):
        for value in obj:
            if isinstance(value, (dict, list)):
                _walk_quotes(value, sink)


def load_quotes(root, fixture_id):
    """All archived correct-score quotes for one API-Football fixture."""
    root, fid = Path(root), str(fixture_id)
    paths = list((root / "v24_market_catalog" / "fixtures" / fid).glob("*.json"))
    paths += list((root / "v21_sources").glob(f"API-Football_{fid}_*.json"))
    paths += list((root / "v21_sources" / "versions").glob(f"API-Football_{fid}_*.json"))
    paths += list((root / OUT_NAME / "odds" / fid).glob("*.json"))
    quotes = []
    for path in paths:
        try:
            _walk_quotes(json.loads(path.read_text(encoding="utf-8")), quotes)
        except BAD:
            continue
    return [q for q in quotes if str(q.get("fixture_id")) == fid]


def _team_key(name):
    return " ".join(str(name).casefold().split())


def latest_forecasts(root, cutoff, *, horizon=timedelta(hours=30)):
    """Newest V8-family forecast per upcoming fixture, created before ``cutoff``."""
    cutoff = utc(cutoff)
    best = {}
    for path in (Path(root) / "v10_prospective" / "forecasts").glob("API-Football/*/*.json"):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            if row.get("model_key") not in MODEL_KEYS or row.get("score_basis", "regulation") != "regulation":
                continue
            kickoff, captured = utc(row["kickoff_utc"]), utc(row["captured_at_utc"])
            if not (captured <= cutoff and cutoff - captured <= MAX_FORECAST_AGE
                    and cutoff < kickoff <= cutoff + horizon):
                continue
            fid = str(row["fixture_id"])
            if path.parent.name != fid:
                continue
            if fid not in best or captured > utc(best[fid]["captured_at_utc"]):
                best[fid] = row
        except BAD:
            continue
    return best


STORED = object()


def candidate(root, forecast, cutoff, *, market=STORED, support=None):
    """One priced candidate. ``market``: a consensus already worked out by the caller (the official
    lock passes the accepted lists only, ``v62_prices.consensus``); otherwise the stored quotes.
    ``support``: the accepted win/draw/win, totals and both-teams-to-score lists (``v63_inputs.gather``).
    Without it those come from the 48-hour archive window, as in every earlier record."""
    model = grid_probs(forecast["score_matrix"]) if forecast.get("score_matrix") else None
    if market is STORED:
        market = market_distribution(load_quotes(root, forecast["fixture_id"]), cutoff=cutoff,
                                     kickoff=forecast["kickoff_utc"])
    if model is None and (market is None or len(market["bookmakers"]) < _world().MIN_BOOKS_WORLD):
        return None  # a market-only leg needs real, reasonably deep prices
    prices = market["probs"] if market else None
    probs = exact_calibrated(model, prices, root, temper_at=exact_temper(root, cutoff))
    others = None
    if multi_market_on(root, cutoff):
        if support is None:
            offered = load_other_markets(root, forecast["fixture_id"])
        else:
            import v63_inputs
            offered = v63_inputs.quotes(support)
        others = other_market_consensus(offered, cutoff=cutoff, kickoff=forecast["kickoff_utc"])
        if others:
            probs = multi_market(probs, others)
    # Sportmonks only changes probabilities after passing the side-by-side test.
    from v47_sportmonks_shadow import apply_promoted
    probs, method = apply_promoted(root, str(forecast["fixture_id"]), utc(cutoff), utc(forecast["kickoff_utc"]),
                                   probs) if support is None else (probs, None)
    return {"forecast": forecast, "market": market, "probs": probs,
            "result_basis": calibrated(model, prices), "sportmonks_method": method,
            "other_markets": bool(others), "exact_pool": _world().exact_score_pool(forecast)}


def _world():
    import v47_worldwide
    return v47_worldwide


def worldwide_enabled(environ=None):
    env = os.environ if environ is None else environ
    return str(env.get("V47_WORLDWIDE", "")).lower() != "false"


def candidate_rows(root, cutoff, *, horizon=timedelta(hours=30), worldwide=None, rejected=None):
    """Modelled fixtures (V8 + market) plus, optionally, priced worldwide fixtures."""
    forecasts = dict(latest_forecasts(root, cutoff, horizon=horizon))
    if worldwide_enabled() if worldwide is None else worldwide:
        forecasts.update(_world().world_forecasts(root, cutoff, set(forecasts), horizon=horizon))
    rows = []
    for fc in forecasts.values():
        try:
            row = candidate(root, fc, cutoff)
        except BAD:
            if rejected is not None:
                rejected["invalid_forecast"] += 1
            continue
        if row is not None:
            rows.append(row)
    return rows


def _distinct(a, b):
    fa, fb = a["forecast"], b["forecast"]
    ids = {str(fa["home_team_id"]), str(fa["away_team_id"]),
           str(fb["home_team_id"]), str(fb["away_team_id"])}
    names = {_team_key(fa["home_team"]), _team_key(fa["away_team"]),
             _team_key(fb["home_team"]), _team_key(fb["away_team"])}
    return str(fa["fixture_id"]) != str(fb["fixture_id"]) and len(ids) == 4 and len(names) == 4


def rank_pairs(rows):
    """Both legs must have real bookmaker prices; rank by calibrated coverage."""
    ranked = []
    for a, b in combinations(rows, 2):
        if not (a["market"] and b["market"] and _distinct(a, b)):
            continue
        if not (a.get("exact_pool", True) and b.get("exact_pool", True)):
            continue  # cups, friendlies, youth/reserve and women's games
        if sydney_day(a["forecast"]["kickoff_utc"]) != sydney_day(b["forecast"]["kickoff_utc"]):
            continue
        first, second = sorted((a, b), key=lambda r: (utc(r["forecast"]["kickoff_utc"]),
                                                      str(r["forecast"]["fixture_id"])))
        five, coverage = optimal_five(first["probs"], second["probs"])
        ranked.append((coverage, first, second, five))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"]),
                               str(r[2]["forecast"]["fixture_id"])))
    return ranked


def _leg(row):
    f, m = row["forecast"], row["market"]
    probs = row["probs"]
    top = sorted(probs.items(), key=lambda x: -x[1])[:6]
    return {"provider": "API-Football", "fixture_id": str(f["fixture_id"]),
            "forecast_id": f.get("forecast_id"), "input_digest": f.get("input_digest"),
            "model_key": f["model_key"], "forecast_captured_at_utc": f["captured_at_utc"],
            "home_team": f["home_team"], "away_team": f["away_team"],
            "home_team_id": str(f["home_team_id"]), "away_team_id": str(f["away_team_id"]),
            "competition": f.get("competition"), "league_id": f.get("league_id"),
            "kickoff_utc": utc(f["kickoff_utc"]).isoformat(),
            "bookmakers": m["bookmakers"] if m else [],
            "prices_observed_utc": m["newest_observed_utc"] if m else None,
            **({"market_quality": m["quality"]} if m and m.get("quality") else {}),
            "top_scores": [{"score": f"{h}-{a}", "probability": p} for (h, a), p in top],
            "other_markets_blended": bool(row.get("other_markets")),
            "calibrated_grid": to_grid(probs)}


# ----------------------------------------------------------------- odds capture

def _season(code, kickoff):
    ko = utc(kickoff)
    if code in CALENDAR_YEAR_LEAGUES:
        return ko.year
    return ko.year if ko.month >= 7 else ko.year - 1


def _daily_budget(environ, name="V47_DAILY_ODDS_REQUESTS", default=DEFAULT_DAILY_REQUESTS):
    try:
        value = int(environ.get(name) or default)
    except (TypeError, ValueError):
        value = default
    return max(0, min(MAX_DAILY_REQUESTS, value))


class _Budget:
    """Per-UTC-day request ledger with a separate bucket for live work.

    The live bucket (re-pricing the chosen pair after lineups and fetching
    finals) can never be used up by early pricing or research.
    """

    def __init__(self, out, now, limit, live_limit=DEFAULT_LIVE_REQUESTS):
        self.path = out / "requests" / (utc(now).date().isoformat() + ".json")
        try:
            saved = json.loads(self.path.read_text())
        except BAD:
            saved = {}
        self.used = int(saved.get("requests", 0))
        self.research = int(saved.get("research_requests", 0))
        self.live = int(saved.get("live_requests", 0))
        self.kinds = Counter(saved.get("by_kind") or {})
        self.limit, self.live_limit = limit, live_limit

    def take(self, kind="early"):
        if kind == "live":
            if self.live >= self.live_limit:
                return False
            self.live += 1
        elif kind == "finals":
            if self.used >= self.limit or self.kinds.get("finals", 0) >= FINALS_FALLBACK:
                return False
            self.used += 1
        else:
            if self.used >= self.limit:
                return False
            self.used += 1
            self.research += kind == "research"
        self.kinds[kind] += 1
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"requests": self.used, "limit": self.limit,
                                         "research_requests": self.research,
                                         "live_requests": self.live, "live_limit": self.live_limit,
                                         "by_kind": dict(self.kinds)}, sort_keys=True) + "\n")
        return True


class _Attempts:
    """Remembers every request target, so empty or failed answers are not
    re-requested every few minutes (this drained the whole daily budget)."""

    def __init__(self, out, now):
        self.path = out / "attempts.json"
        self.now = utc(now)
        try:
            raw = json.loads(self.path.read_text())
        except BAD:
            raw = {}
        self.rows = {}
        for key, row in (raw.items() if isinstance(raw, dict) else []):
            try:
                stamp, count = row
                if self.now - utc(stamp) <= timedelta(days=4):
                    self.rows[key] = (stamp, int(count))
            except BAD:
                continue

    def recent(self, key, within):
        row = self.rows.get(key)
        return row is not None and self.now - utc(row[0]) < within

    def count(self, key):
        return self.rows.get(key, (None, 0))[1]

    def mark(self, key):
        self.rows[key] = (self.now.isoformat(), self.count(key) + 1)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.rows, sort_keys=True, separators=(",", ":")) + "\n")
        tmp.replace(self.path)


def _query_key(params):
    return "odds:" + json.dumps(params, sort_keys=True, separators=(",", ":"))


def _fixture_identity(forecast):
    return {"id": str(forecast["fixture_id"]), "utcDate": utc(forecast["kickoff_utc"]).isoformat(),
            "provider": "API-Football",
            "homeTeam": {"id": str(forecast["home_team_id"])},
            "awayTeam": {"id": str(forecast["away_team_id"])}}


def _older_than_stored(out, forecast, quotes, observed):
    """True when a recent answer about this very match already holds newer bookmaker prices.

    On 29 Dec 2026 Hull City v Leeds had prices of 11:01 Sydney time, and thirteen minutes later another page of the
    provider brought back the ones of 07:02, which every reader then took as the newest."""
    kickoff, observed = utc(forecast["kickoff_utc"]), utc(observed)
    newest = lambda rows: max((utc(q["updated_at_utc"]) for q in rows if utc(q["kickoff_utc"]) == kickoff), default=None)  # noqa: E731
    try:
        mine = newest(quotes)
    except BAD:
        return False
    for path in (out / "odds" / str(forecast["fixture_id"])).glob("*.json") if mine else ():
        try:
            named = datetime.strptime(path.name[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            if not -LATE_RECAPTURE_AFTER <= observed - named <= NEWER_KEPT + LATE_RECAPTURE_AFTER:
                continue                          # its name says when it was received: nothing to open
            saved = json.loads(path.read_text())
            if timedelta(0) <= observed - utc(saved["observed_at_utc"]) <= NEWER_KEPT and (newest(saved["correct_score_market_quotes"]) or mine) > mine:
                return True
        except BAD:
            continue
    return False


def _identity(forecast, item):
    """Which match an answer is about: what the collector asked for and what the provider says. Read by V70's evidence check."""
    fixture, league = (x if isinstance(x, dict) else {} for x in (item.get("fixture"), item.get("league")))
    try:
        kickoff = utc(fixture["date"]).isoformat()
    except (KeyError, *BAD):
        kickoff = None
    return {"kickoff_utc": utc(forecast["kickoff_utc"]).isoformat(), "home_team_id": str(forecast["home_team_id"]),
            "away_team_id": str(forecast["away_team_id"]), "provider_kickoff_utc": kickoff,
            "provider_league_id": league.get("id"), "provider_season": league.get("season")}


def _note_withdrawn(out, forecast, raw, observed, phase, query):
    """An answer about this match without any exact-score price, when earlier ones had some. Once per withdrawal, in a folder of
    its own: no reader of prices sees it, and V70 learns from it that the older list does not stand any more."""
    fid = str(forecast["fixture_id"])
    item = next((x for x in raw if isinstance(x, dict) and str((x.get("fixture") or {}).get("id")) == fid), None) if isinstance(raw, list) else None
    prices = max((p.name[:16] for p in (out / "odds" / fid).glob("2*.json")), default=None)
    if item is None or not prices:
        return
    stamp = utc(observed).strftime("%Y%m%dT%H%M%SZ")
    if stamp <= prices or max((p.name[:16] for p in (out / "odds_gaps" / fid).glob("2*.json")), default="") > prices:
        return
    from v47_archive import compact_markets, market_status
    record = {"version": VERSION, "phase": phase, "query": query, "fixture_id": fid, "observed_at_utc": utc(observed).isoformat(),
              "correct_score_market_quotes": [], "other_markets": compact_markets(item), "market_status": market_status(item),
              "match_identity": _identity(forecast, item), "why": "no exact-score price in this answer"}
    record["record_sha256"] = digest(record)
    _once(out / "odds_gaps" / fid / f"{stamp}_{phase}.json", record)


def _save_quotes(out, forecast, raw, observed, fetched_at, phase, query):
    from correct_score_market import parse_correct_score_quotes
    if fetched_at:                   # an answer read from the cache keeps the time it was downloaded
        observed = min(utc(observed), utc(fetched_at))
    parsed = parse_correct_score_quotes(raw, _fixture_identity(forecast), observed_at=observed,
                                        verified_provider_fetched_at=fetched_at, max_age_hours=48)
    if not parsed.get("ready"):
        _note_withdrawn(out, forecast, raw, observed, phase, query)
        return 0
    if _older_than_stored(out, forecast, parsed["quotes"], observed):
        return 0
    record = {"version": VERSION, "phase": phase, "query": query,
              "fixture_id": str(forecast["fixture_id"]), "observed_at_utc": utc(observed).isoformat(),
              "correct_score_market_quotes": parsed["quotes"]}
    # Match-winner, over/under and both-teams-to-score prices from the same answer
    # (no extra request), kept for research on combining markets.
    from v47_archive import compact_handicaps, compact_markets, market_status
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict) and str((item.get("fixture") or {}).get("id")) == str(forecast["fixture_id"]):
            markets = compact_markets(item)
            if markets:
                record["other_markets"] = markets
            handicaps = compact_handicaps(item)
            if handicaps:                      # its own field: nothing that reads ``other_markets`` sees it
                record["handicap_markets"] = handicaps
            record["match_identity"] = _identity(forecast, item)
            status = market_status(item)
            if status:                         # only when a market is not open. Its own field too
                record["market_status"] = status
            break
    record["record_sha256"] = digest(record)
    stamp = utc(observed).strftime("%Y%m%dT%H%M%SZ")
    _once(out / "odds" / str(forecast["fixture_id"]) / f"{stamp}_{phase}.json", record)
    return len({q["bookmaker"] for q in parsed["quotes"]})


def _last_capture(out, fid):
    stamps = []
    for path in (out / "odds" / str(fid)).glob("*.json"):
        try:
            stamps.append(utc(json.loads(path.read_text())["observed_at_utc"]))
        except BAD:
            continue
    return max(stamps) if stamps else None


def _priced_recently(out, fixture, cutoff):
    last = _last_capture(out, fixture["fixture_id"])
    # One capture when first in range, one more within 10h of kickoff. A capture from before the match was in
    # range (V65 naming a pair, up to 48h ahead) does not take the place of the first.
    ko = utc(fixture["kickoff_utc"])
    return last is not None and (cutoff - last < EARLY_RECAPTURE_AFTER
                                 or ko - cutoff > timedelta(hours=10) and ko - last <= EARLY_CAPTURE_HORIZON)


def capture_odds(*, root=ROOT, now=None, api_key=None, environ=None, request=None):
    """Post-lineup re-pricing, finals for frozen legs, then early odds and research.

    Live work (re-pricing the two best pairs 21-62 min before kickoff and the
    finals of frozen legs) has its own request bucket. Every request target is
    remembered, so an empty answer is retried only after a cool-down.
    """
    env = os.environ if environ is None else environ
    key = api_key if api_key is not None else env.get("API_FOOTBALL_KEY")
    root = Path(root)
    out = root / OUT_NAME
    world = _world()
    worldwide = worldwide_enabled(env)
    cutoff, observed = capture_clock(now)
    report = {"checked_at_utc": cutoff.isoformat(), "requests": 0, "early_fixtures_priced": 0,
              "late_fixtures_priced": 0, "ahead_fixtures_priced": 0, "top_fixtures_priced": 0, "world_fixture_lists": 0, "results_stored": 0,
              "void_legs": 0, "skipped_recent_attempts": 0, "worldwide": worldwide, "errors": []}
    if str(env.get("V47_ENABLED", "")).lower() == "false":
        report["status"] = "disabled"
        return report
    if not key:
        report["status"] = "no_api_key"
        return report
    if request is None:
        from api_football import _request as request
    import v65_early
    budget = _Budget(out, cutoff, _daily_budget(env),
                     _daily_budget(env, "V47_LIVE_REQUESTS", DEFAULT_LIVE_REQUESTS))
    attempts = _Attempts(out, cutoff)

    def raw_call(endpoint, params, kind="early"):
        if not budget.take(kind):
            report["status"] = f"{'live' if kind == 'live' else 'daily'}_request_budget_used"
            raise StopIteration
        report["requests"] += 1
        try:
            envelope = request(key, endpoint, params, with_metadata=True, max_cache_age_seconds=0 if endpoint == "/fixtures" and "ids" in params else 600)
            if endpoint == "/odds" and (envelope["metadata"] or {}).get("stale"):
                raise RuntimeError("the provider failed and only an older download is left")
            return envelope["data"], envelope["metadata"]
        except Exception as exc:  # provider faults are reported, never fatal
            report["errors"].append({"endpoint": endpoint, "params": dict(params),
                                     "type": type(exc).__name__})
            return None, None

    def fetch(params, phase, targets, kind="early", cooldown=EARLY_RECAPTURE_AFTER):
        """Odds call (up to three pages). False once that bucket is used up."""
        qkey = _query_key(params)
        if attempts.recent(qkey, cooldown):
            report["skipped_recent_attempts"] += 1
            return True
        try:
            for page in (1, 2, 3):
                query = dict(params, **({"page": page} if page > 1 else {}))
                attempts.mark(qkey)
                raw, meta = raw_call("/odds", query, kind)
                if raw is None:
                    return True
                when = observed()
                for fc in targets:
                    if _save_quotes(out, fc, raw, when, meta.get("fetched_at_utc"), phase, query):
                        report[phase + "_fixtures_priced"] += 1
                if "fixture" in params or len(raw) < 10:
                    return True
            return True
        except StopIteration:
            return False

    def settle(group, kind):
        try:
            raw, _ = raw_call("/fixtures", {"ids": "-".join(group)}, kind)
        except StopIteration:
            if kind != "live":
                raise
            # Live bucket spent: finals only, from the daily bucket (own daily cap).
            raw, _ = raw_call("/fixtures", {"ids": "-".join(group)}, "finals")
            report["finals_from_daily_bucket"] = report.get("finals_from_daily_bucket", 0) + 1
        for item in raw or []:
            # An incomplete provider response for one fixture must not discard
            # the other verified finals in this batch or abort the lock cycle.
            try:
                fid = str((item.get("fixture") or {}).get("id"))
                if fid not in group:
                    continue
                if world.accept_void(root, item, group[fid], observed()):
                    report["void_legs"] += 1
                elif world.accept_result(root, item, group[fid], observed()):
                    report["results_stored"] += 1
                else:
                    world.note_wait(root, item, observed())
            except (KeyError, AttributeError, ValueError, TypeError, OverflowError) as exc:
                report["errors"].append({"endpoint": "/fixtures", "type": type(exc).__name__,
                                         "step": "read_final"})

    try:
        # 0) Final scores first, before prediction/odds work can delay or exhaust requests.
        known = _results(root)
        live, research = world.due_results(root, cutoff, known)
        live = [(fid, leg) for fid, leg in live if not attempts.recent(
            "result:" + fid, (timedelta(minutes=5) if leg.get("store_moved_kickoff") else timedelta(minutes=15))
            if cutoff - utc(leg["kickoff_utc"]) < timedelta(hours=4)
            else RESULT_RETRY)]
        for offset in range(0, len(live), 20):
            group = dict(live[offset:offset + 20])
            try:
                settle(group, "live")
            except StopIteration:
                break
            # Do not start a retry cooldown for fixtures we had no budget to request.
            for fid in group:
                attempts.mark("result:" + fid)

        # 1) Live: re-price the two best pairs after lineups (own bucket).
        rows = candidate_rows(root, cutoff, horizon=EARLY_CAPTURE_HORIZON, worldwide=worldwide)
        by_day = defaultdict(list)
        for row in rows:
            by_day[sydney_day(row["forecast"]["kickoff_utc"])].append(row)
        dossier_pairs = []
        for day, day_rows in sorted(by_day.items()):
            if all((out / d / f"{day}.json").exists() for d in ("sets", "result_sets", "exact70_sets",
                                                                 "pair_sets")):
                continue
            ranked = [] if (out / "sets" / f"{day}.json").exists() else rank_pairs([r for r in day_rows
                                 if utc(r["forecast"]["kickoff_utc"]) - cutoff > MIN_LEAD])
            legs = {}
            pairs = list(ranked[:2])
            if not (out / "result_sets" / f"{day}.json").exists():
                from v47_result_five import rank_pairs as rank_result_pairs
                pairs += rank_result_pairs([r for r in day_rows
                                            if utc(r["forecast"]["kickoff_utc"]) - cutoff > MIN_LEAD])[:1]
            if not (out / "exact70_sets" / f"{day}.json").exists():
                from v47_exact70 import rank_pairs as rank_exact70_pairs
                pairs += [(c, f, s2, None) for c, f, s2, _ in rank_exact70_pairs(
                    [r for r in day_rows if utc(r["forecast"]["kickoff_utc"]) - cutoff > MIN_LEAD])[:1]]
            try:
                custom = json.loads((out / "custom_sets" / f"{day}.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                custom = None
            if custom and custom.get("fixtures"):
                # The owner's own locked pair for the day still gets the research dossier.
                dossier_pairs.append(custom["fixtures"])
            elif not (out / "pair_sets" / f"{day}.json").exists():
                # V48 daily pair: the owner's one pair a day (Five + next Ten).
                from v48_daily_pair import official_ranking
                daily = official_ranking(root, [r for r in day_rows
                                                if utc(r["forecast"]["kickoff_utc"]) - cutoff > MIN_LEAD],
                                         day, cutoff)[0][:1]
                pairs += daily
                dossier_pairs += [[first["forecast"], second["forecast"]] for _, first, second, _ in daily]
            if not (out / "v50_cl_pro_sets" / f"{day}.json").exists():
                # V50 Champions League Pro pair: API form, head-to-head and injuries before it locks.
                try:
                    import v50_big_games
                    dossier_pairs += v50_big_games.cl_pro_pair(
                        root, [r for r in day_rows if utc(r["forecast"]["kickoff_utc"]) - cutoff > MIN_LEAD],
                        day, cutoff)
                except Exception:  # noqa: BLE001  research must never stop pricing
                    pass
            for _, first, second, _ in pairs:
                if not REFRESH_WINDOW[0] <= utc(first["forecast"]["kickoff_utc"]) - cutoff <= REFRESH_WINDOW[1]:
                    continue
                for leg in (first, second):
                    legs.setdefault(str(leg["forecast"]["fixture_id"]), leg["forecast"])
            for fid, fc in legs.items():
                last = _last_capture(out, fid)
                if last is not None and cutoff - last < LATE_RECAPTURE_AFTER:
                    continue
                if not fetch({"fixture": int(fid)}, "late", [fc], "live", LATE_RECAPTURE_AFTER):
                    break

        # 2a) Re-check recently verified finals; a different score confirmed twice replaces
        #     the stored one everywhere results are read (result_recheck, at most 3 requests).
        try:
            import result_recheck
            left = result_recheck.DAILY_REQUESTS - budget.kinds.get("recheck", 0)
            if left > 0:   # daily bucket, own kind and cap: never the live bucket that fetches finals
                result_recheck.run(root, known, cutoff, lambda params: raw_call("/fixtures", params, "recheck")[0],
                                   report, max_groups=min(result_recheck.MAX_GROUPS, left))
        except StopIteration:
            raise
        except Exception as exc:  # noqa: BLE001  a re-check must never stop pricing
            report["errors"].append({"endpoint": "result_recheck", "type": type(exc).__name__})

        # 2b) Research dossier for the Daily Ten pair: team form, head-to-head and
        #     injuries (at most 4 requests per leg, within 8 hours of kickoff).
        if str(env.get("V48_DOSSIER", "")).lower() != "false" and dossier_pairs:
            import v48_dossier
            try:
                v48_dossier.collect(root, cutoff, lambda endpoint, params: raw_call(endpoint, params)[0],
                                    dossier_pairs, attempts, report)
            except StopIteration:
                raise
            except Exception as exc:  # noqa: BLE001  research must never stop pricing
                report["errors"].append({"endpoint": "dossier", "type": type(exc).__name__})

        if worldwide:
            # 3) Fixture lists for names, team IDs and seasons.
            keep = set(world.ranked_leagues(root)) | {str(x) for x in LEAGUE_IDS.values()}
            report["world_fixture_lists"] = world.refresh_fixture_lists(
                root, cutoff, lambda params: raw_call("/fixtures", params)[0], keep, clock=observed,
                horizon=v65_early.list_horizon(root, cutoff))

        # 4a) Early league/date pages for modelled fixtures still unpriced.
        groups = defaultdict(list)
        for fc in latest_forecasts(root, cutoff, horizon=EARLY_CAPTURE_HORIZON).values():
            code = fc.get("competition")
            code = code.get("code") if isinstance(code, dict) else code
            if code not in LEAGUE_IDS or _priced_recently(out, fc, cutoff):
                continue
            groups[(code, utc(fc["kickoff_utc"]).date().isoformat())].append(fc)
        for (code, day), targets in sorted(groups.items(), key=lambda g: min(
                utc(f["kickoff_utc"]) for f in g[1])):
            params = {"league": LEAGUE_IDS[code], "season": _season(code, targets[0]["kickoff_utc"]),
                      "date": day}
            fresh = not attempts.recent(_query_key(params), EARLY_RECAPTURE_AFTER)
            before = report["early_fixtures_priced"]
            if not fetch(params, "early", targets):
                return _finish(report, budget)
            if fresh and report["early_fixtures_priced"] == before and len(targets) <= 2:
                for fc in targets:  # season label mismatch or page gap
                    if not fetch({"fixture": int(fc["fixture_id"])}, "early", [fc]):
                        return _finish(report, budget)

        # 4b) The most predictable worldwide leagues playing in the next 30h.
        if worldwide:
            for (league, season, day), targets in world.odds_targets(
                    root, cutoff, lambda fid, rec: _priced_recently(out, rec, cutoff)):
                if season is None:
                    continue
                if not fetch({"league": league, "season": season, "date": day}, "early", targets):
                    return _finish(report, budget)

        # 4c) The day whose pair V65 names now, 24 to 48 hours ahead: own daily cap, and what the finals and
        #     the pricing above may still need today stays free.
        if worldwide:
            try:
                report["ahead"] = v65_early.collect(
                    root, cutoff, lambda params, rows: fetch(params, "ahead", rows, "ahead"),
                    lambda params: attempts.recent(_query_key(params), EARLY_RECAPTURE_AFTER),
                    min(v65_early.PER_DAY - budget.kinds.get("ahead", 0), budget.limit - budget.used - AHEAD_RESERVE))
            except Exception as exc:  # noqa: BLE001  naming a day ahead must never stop the live work
                report["errors"].append({"endpoint": "ahead", "type": type(exc).__name__})

        # 4d) The top leagues again while their newest prices are more than three hours old.
        groups = defaultdict(list)
        for fc in latest_forecasts(root, cutoff, horizon=EARLY_CAPTURE_HORIZON).values():
            code = fc.get("competition")
            code = code.get("code") if isinstance(code, dict) else code
            if code in LEAGUE_IDS and utc(fc["kickoff_utc"]) - cutoff > MIN_LEAD:
                last = _last_capture(out, fc["fixture_id"])
                if last is not None and cutoff - last >= TOP_RECAPTURE_AFTER:       # a first capture belongs to 4a
                    groups[(utc(fc["kickoff_utc"]).date().isoformat(), code)].append(fc)
        for (day, code), targets in sorted(groups.items(), key=lambda g: min(utc(f["kickoff_utc"]) for f in g[1])):
            if budget.kinds.get("top", 0) >= TOP_PER_DAY or budget.limit - budget.used <= AHEAD_RESERVE:
                break
            fetch({"league": LEAGUE_IDS[code], "season": _season(code, targets[0]["kickoff_utc"]), "date": day}, "top", targets, "top", TOP_RECAPTURE_AFTER)

        # 5) Research finals for archived priced fixtures (daily cap, live reserve).
        research = [(fid, rec) for fid, rec in research
                    if attempts.count("research:" + fid) < 3
                    and not attempts.recent("research:" + fid, timedelta(hours=24))]
        calls = 0
        for offset in range(0, len(research), 20):
            if (calls >= world.RESEARCH_MAX_PER_RUN or budget.research >= world.RESEARCH_DAILY_MAX
                    or budget.limit - budget.used <= world.RESEARCH_RESERVE):
                break
            group = dict(research[offset:offset + 20])
            for fid in group:
                attempts.mark("research:" + fid)
            calls += 1
            settle(group, "research")

        # 6) Archive: previous games' exact-score prices and finals, research only
        #    (own daily cap, always leaves a reserve for pricing upcoming games).
        if worldwide and str(env.get("V47_ARCHIVE", "")).lower() != "false":
            import v47_archive
            def archive_call(endpoint, params):
                data, metadata = raw_call(endpoint, params, "archive")
                return None if data is None or not isinstance(metadata, dict) or metadata.get("stale") else {
                    "data": data, "metadata": metadata}
            v47_archive.collect(root, cutoff, archive_call, budget, report, attempts)
    except StopIteration:
        pass
    return _finish(report, budget)


def _finish(report, budget):
    report.setdefault("status", "ok")
    report["requests_used_today"] = budget.used
    report["daily_limit"] = budget.limit
    report["live_requests_used_today"] = budget.live
    report["live_limit"] = budget.live_limit
    return report


# ------------------------------------------------------------- freeze & grade

def freeze(*, root=ROOT, now=None, publish=True, worldwide=None):
    """Freeze at most one set per Sydney day; ``publish=False`` is read-only."""
    root = Path(root)
    out = root / OUT_NAME
    cutoff, observed = capture_clock(now)
    rejected = Counter()
    rows = candidate_rows(root, cutoff, worldwide=worldwide, rejected=rejected)
    by_day = defaultdict(list)
    for row in rows:
        by_day[sydney_day(row["forecast"]["kickoff_utc"])].append(row)
    days = {}
    for day, day_rows in sorted(by_day.items()):
        summary = {"fixtures": len(day_rows),
                   "fixtures_with_bookmaker_prices": sum(bool(r["market"]) for r in day_rows)}
        days[day] = summary
        path = out / "sets" / f"{day}.json"
        if path.exists():
            summary["status"] = "already_frozen"
            continue
        live = [r for r in day_rows if utc(r["forecast"]["kickoff_utc"]) - cutoff > MIN_LEAD]
        ranked = rank_pairs(live)
        summary["eligible_pairs"] = len(ranked)
        if not ranked:
            summary["status"] = ("waiting_for_bookmaker_prices"
                                 if summary["fixtures_with_bookmaker_prices"] < 2 else "no_valid_pair")
            continue
        coverage, first, second, five = ranked[0]
        decision = utc(first["forecast"]["kickoff_utc"]) - DECISION_LEAD
        threshold = strong_threshold()
        body = {"version": VERSION, "sydney_date": day, "fixtures": [_leg(first), _leg(second)],
                "five_doubles": five, "estimated_coverage": coverage,
                "strong_day": coverage >= threshold, "strong_threshold": threshold,
                "eligible_pairs": len(ranked), "method": {
                    "market_weight": MARKET_WEIGHT, "model_draw_lift": MODEL_DRAW_LIFT,
                    "market_sharpen": MARKET_SHARPEN, "worldwide_pool": any(
                        r["forecast"]["model_key"] == "market_only" for r in (first, second)),
                    "market_draw_lift": MARKET_DRAW_LIFT, "devig": "power", "bookmaker_combine": "median"}}
        # Joint daily lock (owner request): both sets are final before the first
        # picked match of the day starts, so they can be placed together.
        sibling = any((out / d / f"{day}.json").exists() for d in ("result_sets", "exact70_sets", "pair_sets"))
        if (cutoff < decision and not sibling) or not publish:
            preview = {**body, "status": "provisional_preview", "official_frozen": False,
                       "observed_at_utc": cutoff.isoformat(),
                       "freezes_at_utc": decision.isoformat()}
            summary["status"] = "preview"
            summary["preview"] = preview
            continue
        predicted = observed()
        if any(utc(leg["forecast"]["kickoff_utc"]) - predicted <= MIN_LEAD for leg in (first, second)):
            summary["status"] = "decision_expired_retry"
            continue
        from v47_sportmonks_shadow import frozen_shadow
        try:
            shadow = frozen_shadow(root, first, second, cutoff)
        except BAD:
            shadow = {"available": {}, "five_doubles": {}, "error": "unavailable"}
        record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
                  "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
                  "locked_by": "joint_daily_lock" if sibling and cutoff < decision else "own_first_kickoff",
                  "sportmonks_shadow": shadow,
                  "sportmonks_used": [r.get("sportmonks_method") for r in (first, second)]}
        record["record_sha256"] = digest(record)
        summary["status"] = "frozen" if _once(path, record) else "already_frozen"
        summary["frozen"] = record
    return {"checked_at_utc": cutoff.isoformat(), "days": days, "rejected": dict(rejected)}


def _first_receipt(saved, other):
    """The same final confirmed twice was known from the first confirmation.

    A slower workflow stores a match again days later with its own time. Read alone, that time
    hid the original receipt (Espanyol v Celta Vigo: confirmed 14 Dec 22:07 UTC, shown as 18 Dec
    13:05), so as-of training and replays treated a known result as unknown. Only an identical
    regulation final moves the time, only to a receipt really stored, never for a correction."""
    try:
        same = (saved["provider"] == other["provider"]
                and saved["score_basis"] == other["score_basis"] == "regulation"
                and saved["status"] in (*_world().FINISHED, "FINISHED")
                and other["status"] in (*_world().FINISHED, "FINISHED")
                and all(str(saved[k]) == str(other[k]) for k in ("fixture_id", "home_team_id", "away_team_id",
                                                                 "home_goals", "away_goals"))
                and utc(saved["kickoff_utc"]) == utc(other["kickoff_utc"])
                and not saved.get("corrected_at_utc") and not other.get("corrected_at_utc"))
        if same and utc(other["kickoff_utc"]) < utc(other["verified_at_utc"]) < utc(saved["verified_at_utc"]):
            return dict(saved, verified_at_utc=other["verified_at_utc"])
    except BAD:
        pass
    return saved


def _disputes(saved, other):
    """Two stored regulation finals of one match that cannot both be true. The first stays as stored
    and carries the mark: ``v51_settle`` counts neither until a confirmed correction settles it."""
    try:
        same = (all(str(saved[k]) == str(other[k]) for k in ("home_team_id", "away_team_id", "home_goals", "away_goals")))
        if same or saved["score_basis"] != "regulation" or other["score_basis"] != "regulation" or \
                not utc(other["kickoff_utc"]) < utc(other["verified_at_utc"]):
            return saved
        told = {"at": other["verified_at_utc"], "score": f"{other['home_goals']}-{other['away_goals']}"}
        return dict(saved, disputed_by=[*(saved.get("disputed_by") or ()), told])
    except BAD:
        return saved


def _results(root):
    finals, conflicts, _ = _result_index(root / "v10_prospective", root / "prematch")
    for key, row in _world().result_records(root).items():
        if key not in finals and key not in conflicts:
            finals[key] = row
        elif key in finals:
            finals[key] = _disputes(_first_receipt(finals[key], row), row)
    for path in (root / "prospective_ledger" / "settlements").glob("*.json"):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            key = (str(row["provider"]), str(row["fixture_id"]))
            if key not in finals and key not in conflicts:
                finals[key] = row
            elif key in finals:
                finals[key] = _disputes(_first_receipt(finals[key], row), row)
        except BAD:
            continue
    # Provider corrections confirmed by a re-check replace the stored score everywhere
    # results are read (the stored files stay as history; result_recheck).
    import result_recheck
    return _world().apply_receipts(root, result_recheck.apply(root, finals))


def evaluate(*, root=ROOT, now=None):
    root = Path(root)
    cutoff = utc(now or datetime.now(timezone.utc))
    finals = _results(root)
    rows, invalid = [], 0
    for path in sorted((root / OUT_NAME / "sets").glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            body = {k: v for k, v in rec.items() if k != "record_sha256"}
            if digest(body) != rec["record_sha256"] or rec["sydney_date"] != path.stem:
                raise ValueError("record_integrity")
            if not utc(rec["predicted_at_utc"]) < min(utc(f["kickoff_utc"]) for f in rec["fixtures"]):
                raise ValueError("not_pre_kickoff")
            scores = []
            for leg in rec["fixtures"]:
                goals = _final(leg, finals.get(("API-Football", leg["fixture_id"])), cutoff)
                scores.append(f"{goals[0]}-{goals[1]}" if goals else None)
            void = any(_world().is_void(root, leg["fixture_id"]) for leg in rec["fixtures"])
            hit = (any([p["score1"], p["score2"]] == scores for p in rec["five_doubles"])
                   if None not in scores and not void else None)
            rows.append({"day": path.stem, "fixtures": [{k: f[k] for k in (
                "fixture_id", "home_team", "away_team", "kickoff_utc", "bookmakers")} for f in rec["fixtures"]],
                "five_doubles": rec["five_doubles"], "estimated_coverage": rec["estimated_coverage"],
                "predicted_at_utc": rec["predicted_at_utc"], "actual_scores": scores, "hit": hit,
                "strong_day": rec.get("strong_day"),
                "status": "void" if void else ("verified" if hit is not None else "pending")})
        except BAD:
            invalid += 1
    verified = [r for r in rows if r["hit"] is not None]
    hits = sum(r["hit"] for r in verified)
    expected = sum(r["estimated_coverage"] for r in verified)
    strong = [r for r in verified if r.get("strong_day")]
    strong_hits = sum(r["hit"] for r in strong)
    return {"version": VERSION, "rows": rows, "verified_sets": len(verified), "hits": hits,
            "pending_sets": sum(r["status"] == "pending" for r in rows),
            "void_sets": sum(r["status"] == "void" for r in rows), "invalid_records": invalid,
            "hit_rate": hits / len(verified) if verified else None,
            "expected_hits_from_model": expected, "wilson_95": wilson(hits, len(verified)),
            "strong_days": {"verified_sets": len(strong), "hits": strong_hits,
                            "hit_rate": strong_hits / len(strong) if strong else None,
                            "wilson_95": wilson(strong_hits, len(strong))},
            "target_70_percent_possible": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--capture", action="store_true", help="request bookmaker odds")
    parser.add_argument("--freeze", action="store_true", help="freeze today's set when due")
    args = parser.parse_args()
    out = ROOT / OUT_NAME
    status = {"version": VERSION}
    if args.capture:
        status["capture"] = capture_odds()
    import v47_result_five as result_five
    import v47_exact70 as exact70
    import v48_daily_pair as daily_pair
    import v49_dc_challenger as v49
    import v49_single_seven as v49_seven
    import v50_big_games as v50

    def pair(fn):
        # The V48 daily pair must never stop the V47 sets from locking or grading.
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            return {"error": type(exc).__name__, "days": {}, "rows": []}

    if args.freeze:
        status["pair_scan"] = pair(daily_pair.freeze)
        status["scan"] = freeze()
        status["result_scan"] = result_five.freeze()
        status["exact70_scan"] = exact70.freeze()
        # Joint daily lock: whichever set locked first, lock the others in the same cycle.
        status["pair_scan"] = pair(daily_pair.freeze)
        status["scan"] = freeze()
        status["result_scan"] = result_five.freeze()
        status["exact70_scan"] = exact70.freeze()
        # V49 challenger: locks with the official pair; never changes any official set.
        status["v49_scan"] = pair(v49.freeze)
        # V49 Seven: one match, its seven most likely scores; tracked, never official.
        status["v49_seven_scan"] = pair(v49_seven.freeze)
        # V50: Champions League board, big-game double, strong-team double; tracked, never official.
        status["v50_scan"] = pair(v50.freeze)
    status["record"] = evaluate()
    status["result_record"] = result_five.evaluate()
    status["exact70_record"] = exact70.evaluate()
    status["pair_record"] = pair(daily_pair.evaluate)
    status["v49_record"] = pair(v49.evaluate)
    status["v49_seven_record"] = pair(v49_seven.evaluate)
    status["v50_record"] = pair(v50.evaluate)
    try:
        status["backtest"] = json.loads((out / "backtest.json").read_text())["summary"]
    except BAD:
        status["backtest"] = None
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "status.json.tmp"
    tmp.write_text(json.dumps(status, indent=1, sort_keys=True, allow_nan=False) + "\n")
    os.replace(tmp, out / "status.json")
    print(json.dumps({k: v for k, v in status.items() if k not in ("scan", "result_scan", "exact70_scan",
                                                                   "pair_scan")},
                     indent=1)[:4000])


if __name__ == "__main__":
    main()
