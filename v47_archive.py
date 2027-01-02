"""V47 archive: collect previous games' correct-score prices for research.

API-Football keeps pre-match odds for about seven days after a match. Each
live-loop run sweeps whole past UTC dates (``/odds?date=``, ten fixtures per
page, exact-score market only) and fetches their finals with one
``/fixtures?date=`` request per date. This makes the research sample several
times larger than the leagues V47 prices ahead of kickoff.

Research data only:

* frozen picks never read it (it lives in ``archive/``, not ``odds/``);
* the original archive summaries use bookmaker update times relative to each
  fixture's own kickoff. The later legs can use prices unavailable when a
  live pair locks. The shared-lock replay uses actual live captures instead;
* the archive has its own daily request cap and always leaves a reserve for
  pricing upcoming games.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
import json
import math
from pathlib import Path
import random
import statistics

from correct_score_market import _FULL_TIME_NAMES

ARCHIVE_NAME = "archive"
DAYS_BACK = 6                    # odds history is kept for ~7 days; stay inside it
DAILY_MAX = 250                  # archive requests per UTC day
MAX_PER_RUN = 25                 # archive requests per live-loop run
RESERVE = 150                    # daily requests always left for pricing upcoming games
PAGE_SIZE = 10                   # /odds returns ten fixtures per page
PAGE_RETRY_BASE = timedelta(minutes=15)
PAGE_RETRY_MAX = timedelta(hours=6)
MAX_PAGE_RETRY_FAILURES = 4
RESULTS_AFTER = timedelta(hours=30)   # finals of UTC date D fetched from D+30h
RESULTS_REFETCH = timedelta(hours=24)
RESULT_RETRY_BASE = timedelta(minutes=30)
RESULT_RETRY_MAX = timedelta(hours=24)


def _v47():
    import v47_pro_five
    return v47_pro_five


def _world():
    import v47_worldwide
    return v47_worldwide


def _dir(root):
    return Path(root) / _v47().OUT_NAME / ARCHIVE_NAME


def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    tmp.replace(path)


# ------------------------------------------------------------------ parsing

def compact_odds(raw):
    """Exact-score prices per fixture and bookmaker from one ``/odds`` page."""
    from correct_score_market import _FULL_TIME_NAMES, _SCORE
    v = _v47()
    out = {}
    for item in raw if isinstance(raw, list) else []:
        try:
            fixture = item.get("fixture") or {}
            fid = str(fixture["id"])
            kickoff = v.utc(fixture["date"]).isoformat()
        except (AttributeError, *v.BAD):
            continue
        if not fid.isdecimal():
            continue
        league = item.get("league") or {}
        books = {}
        for book in item.get("bookmakers") or []:
            if not isinstance(book, dict) or not str(book.get("name") or "").strip():
                continue
            name = str(book["name"]).strip()[:90]
            for bet in book.get("bets") or []:
                if not isinstance(bet, dict):
                    continue
                if " ".join(str(bet.get("name") or "").casefold().split()) not in _FULL_TIME_NAMES:
                    continue
                update = bet.get("update") or book.get("update") or item.get("update")
                try:
                    update = v.utc(update).isoformat()
                except v.BAD:
                    continue  # no bookmaker timestamp: cannot prove it was pre-lock
                prices = {}
                for value in bet.get("values") or []:
                    if not isinstance(value, dict):
                        continue
                    match = _SCORE.fullmatch(str(value.get("value") or "").strip())
                    try:
                        price = float(value["odd"])
                    except (KeyError, TypeError, ValueError):
                        continue
                    if match is None or type(value["odd"]) is bool or not math.isfinite(price) or price <= 1:
                        continue
                    prices[f"{int(match[1])}-{int(match[2])}"] = price
                if prices:
                    books[name] = {"update_utc": update, "prices": prices}
        if books:
            out[fid] = {"kickoff_utc": kickoff, "league_id": league.get("id"),
                        "league": league.get("name"), "country": league.get("country"),
                        "books": books}
            markets = compact_markets(item)
            if markets:
                out[fid]["markets"] = markets
    return out


OTHER_MARKETS = {"match winner": "1x2", "goals over/under": "over_under", "both teams score": "btts"}


def compact_handicaps(item):
    """Asian handicap prices per bookmaker, as the provider labels them ("Home -0.5"). From the same answer as the
    other prices, so no extra request. For the price history only: no engine reads them."""
    v, out = _v47(), {}
    for book in (item.get("bookmakers") if isinstance(item, dict) else None) or []:
        if not isinstance(book, dict) or not str(book.get("name") or "").strip():
            continue
        for bet in book.get("bets") or []:
            if not isinstance(bet, dict) or " ".join(str(bet.get("name") or "").casefold().split()) != "asian handicap":
                continue
            try:
                update = v.utc(bet.get("update") or book.get("update") or item.get("update")).isoformat()
            except v.BAD:
                continue
            prices = {}
            for value in bet.get("values") or []:
                try:
                    price = float(value["odd"])
                except (KeyError, TypeError, ValueError):
                    continue
                label = " ".join(str(value.get("value") or "").split())[:20]
                if label and math.isfinite(price) and price > 1:
                    prices[label] = price
            if prices:
                out[str(book["name"]).strip()[:90]] = {"update_utc": update, "prices": prices}
    return out


def compact_markets(item):
    """Match-winner, over/under and both-teams-to-score prices per bookmaker.

    Research data for combining markets; every list keeps the bookmaker's own
    update time so a later check can apply the 20-minute lock rule.
    """
    v = _v47()
    out = {}
    for book in (item.get("bookmakers") if isinstance(item, dict) else None) or []:
        if not isinstance(book, dict) or not str(book.get("name") or "").strip():
            continue
        name = str(book["name"]).strip()[:90]
        for bet in book.get("bets") or []:
            if not isinstance(bet, dict):
                continue
            kind = OTHER_MARKETS.get(" ".join(str(bet.get("name") or "").casefold().split()))
            if kind is None:
                continue
            try:
                update = v.utc(bet.get("update") or book.get("update") or item.get("update")).isoformat()
            except v.BAD:
                continue
            prices = {}
            for value in bet.get("values") or []:
                if not isinstance(value, dict) or type(value.get("odd")) is bool:
                    continue
                try:
                    price = float(value["odd"])
                except (KeyError, TypeError, ValueError):
                    continue
                label = " ".join(str(value.get("value") or "").split())[:20]
                if label and math.isfinite(price) and price > 1:
                    prices[label] = price
            if prices:
                out.setdefault(name, {})[kind] = {"update_utc": update, "prices": prices}
    return out


def market_status(item):
    """{bookmaker: {market: {"suspended": True, "values": [labels]}}} for the markets that are not open. Empty when all are.

    ``compact_markets`` keeps prices alone. This says which of them the provider marked as suspended."""
    out = {}
    for book in (item.get("bookmakers") if isinstance(item, dict) else None) or []:
        if not isinstance(book, dict) or not str(book.get("name") or "").strip():
            continue
        for bet in book.get("bets") or []:
            if not isinstance(bet, dict):
                continue
            name = " ".join(str(bet.get("name") or "").casefold().split())
            kind = OTHER_MARKETS.get(name) or ("correct_score" if name in _FULL_TIME_NAMES else None)
            whole = bet.get("suspended") is True or book.get("suspended") is True
            shut = [" ".join(str(v.get("value") or "").split())[:20] for v in bet.get("values") or [] if isinstance(v, dict) and v.get("suspended") is True]
            if kind and whole:
                out.setdefault(str(book["name"]).strip()[:90], {})[kind] = {"suspended": True, "values": shut}
            elif kind and kind != "correct_score" and shut:          # a single exact score carries its own flag already
                out.setdefault(str(book["name"]).strip()[:90], {})[kind] = {"suspended": False, "values": shut}
    return out


# ---------------------------------------------------------------- collector

def _dates(now):
    today = now.date()
    return [today - timedelta(days=d) for d in range(DAYS_BACK, 0, -1)]  # oldest first


def _retry_due(row, key, now):
    value = row.get(key)
    if value is None:
        return True
    try:
        return _v47().utc(value) <= now
    except _v47().BAD:
        return True


def _retry_after(now, failures, base, maximum):
    return (now + min(maximum, base * (2 ** min(max(failures - 1, 0), 10)))).isoformat()


def collect(root, now, call, budget, report, attempts=None):
    """Sweep previous dates' exact-score prices and finals within the archive cap.

    ``call(endpoint, params)`` performs one counted request (kind ``archive``)
    and returns a response list or a data/metadata envelope, or ``None`` on a provider fault. It raises
    ``StopIteration`` when the daily budget is used up.
    """
    v = _v47()
    now = v.utc(now)
    base = _dir(root)
    state = _read(base / "state.json", {}) or {}
    state.setdefault("dates", {})
    for key in list(state["dates"]):
        if key < (now.date() - timedelta(days=DAYS_BACK + 30)).isoformat():
            state["dates"].pop(key)
    report.setdefault("archive_requests", 0)
    report.setdefault("archive_fixtures_stored", 0)
    report.setdefault("archive_results_stored", 0)
    used = 0

    def allowed():
        return (used < MAX_PER_RUN and budget.kinds.get("archive", 0) < DAILY_MAX
                and budget.limit - budget.used > RESERVE)

    def request(endpoint, params):
        nonlocal used
        used += 1
        report["archive_requests"] += 1
        return call(endpoint, params)

    try:
        # 1) Prices: whole past dates, oldest first (they expire first). Dates
        #    started from 7 Dec 2026 are swept without a market filter, so the
        #    match-winner, over/under and both-teams-to-score prices come along.
        for day in _dates(now):
            key = day.isoformat()
            row = state["dates"].setdefault(key, {"next_page": 1, "done": False, "fails": 0,
                                                  "fixtures": 0, "all_markets": True})
            path = base / "odds" / f"{key}.json"
            # Legacy failure counters are ambiguous. Reopen once only when no
            # verified completion exists, then keep a separate bounded retry count.
            if row.get("done") and row.get("fails", 0) and not row.get("completion_verified") and not row.get("legacy_reopened"):
                row["done"] = False
                row["legacy_reopened"] = True
                row["fails"] = 0
            while (not row["done"] and not row.get("odds_retry_exhausted")
                   and allowed() and _retry_due(row, "odds_retry_at_utc", now)):
                params = {"date": key, "page": row["next_page"]}
                if not row.get("all_markets") and state.get("bet_id"):
                    params["bet"] = state["bet_id"]
                response = request("/odds", params)
                meta = response.get("metadata", {}) if isinstance(response, dict) else {}
                raw = response.get("data") if isinstance(response, dict) else response
                paging = meta.get("paging") if isinstance(meta, dict) else None
                total = paging.get("total") if isinstance(paging, dict) else None
                current = paging.get("current") if isinstance(paging, dict) else None
                verified_page = (type(total) is int and total >= 0
                                 and type(current) is int and current == params["page"]
                                 and current <= max(1, total))
                if not isinstance(raw, list):
                    row["fails"] = row.get("fails", 0) + 1
                    row["odds_retry_at_utc"] = _retry_after(
                        now, row["fails"], PAGE_RETRY_BASE, PAGE_RETRY_MAX)
                    report["archive_odds_page_failures"] = report.get("archive_odds_page_failures", 0) + 1
                    if row["fails"] >= MAX_PAGE_RETRY_FAILURES:
                        row["odds_retry_exhausted"] = True
                        row["completion_verified"] = False
                    break
                row["fails"] = 0
                row.pop("odds_retry_at_utc", None)
                found = compact_odds(raw)
                if found:
                    stored = _read(path, {"date": key, "fixtures": {}}) or {"date": key, "fixtures": {}}
                    observed = now.isoformat()
                    for fid, rec in found.items():
                        if fid not in stored["fixtures"]:
                            row["fixtures"] += 1
                            report["archive_fixtures_stored"] += 1
                        stored["fixtures"][fid] = dict(rec, observed_at_utc=observed)
                    _write(path, stored)
                    if found.keys() - set((_read(base / "results" / f"{key}.json", {}) or {}).get("fixtures", {})):
                        row["results_complete"] = False
                row["next_page"] += 1
                if (verified_page and current >= total) or (not verified_page and len(raw) < PAGE_SIZE):
                    row["done"] = True
                    row["completion_verified"] = True

        # 2) Finals: one /fixtures?date per swept date once it is complete.
        for key, row in sorted(state["dates"].items()):
            if not row.get("fixtures") or not allowed():
                continue
            day_start = v.utc(key + "T00:00:00+00:00")
            if now - day_start < RESULTS_AFTER or row.get("results_complete"):
                continue
            if not _retry_due(row, "results_retry_at_utc", now):
                continue
            last = row.get("results_at_utc")
            if last and now - v.utc(last) < RESULTS_REFETCH:
                continue
            response = request("/fixtures", {"date": key})
            raw = response.get("data") if isinstance(response, dict) else response
            row["result_fetches"] = row.get("result_fetches", 0) + 1
            if not isinstance(raw, list):
                row["result_failures"] = row.get("result_failures", 0) + 1
                row["results_retry_at_utc"] = _retry_after(
                    now, row["result_failures"], RESULT_RETRY_BASE, RESULT_RETRY_MAX)
                report["archive_result_failures"] = report.get("archive_result_failures", 0) + 1
                continue
            row["results_at_utc"] = now.isoformat()
            row["result_failures"] = 0
            row.pop("results_retry_at_utc", None)
            finals = {}
            for item in raw:
                try:
                    rec = _world()._compact(item)
                except Exception:  # malformed provider row: skip it, never guess
                    continue
                finals[rec["fixture_id"]] = rec
            path = base / "results" / f"{key}.json"
            stored = _read(path, {"date": key, "fixtures": {}}) or {"date": key, "fixtures": {}}
            stored["fixtures"].update(finals)
            stored["fetched_at_utc"] = now.isoformat()
            _write(path, stored)
            priced = (_read(base / "odds" / f"{key}.json", {}) or {}).get("fixtures", {})
            open_ = [fid for fid in priced
                     if (stored["fixtures"].get(fid) or {}).get("status")
                     not in _world().FINISHED + _world().VOID]
            row["results_complete"] = not open_
            report["archive_results_stored"] += sum(
                1 for fid in priced if (stored["fixtures"].get(fid) or {}).get("status") in _world().FINISHED)
    finally:
        _write(base / "state.json", state)
    return report


# --------------------------------------------------------------- validation

def _archive_quotes(fid, rec):
    """Keep local receipt separate from bookmaker publication, even if absent."""
    quotes = []
    for book, entry in (rec.get("books") or {}).items():
        for score, price in (entry.get("prices") or {}).items():
            h, a = score.split("-")
            quotes.append({"market": "correct_score_90min", "fixture_id": fid,
                           "kickoff_utc": rec["kickoff_utc"], "bookmaker": book,
                           "score": [int(h), int(a)], "decimal_odds": price,
                           "updated_at_utc": entry["update_utc"],
                           "observed_at_utc": rec.get("observed_at_utc")})
    return quotes


def research_rows(root, *, lead=None, coherent=None):
    """Settled fixtures priced at their individual pre-match cutoffs.

    ``lead``: how long before kickoff the decision is made. Default V47's own 20 minutes;
    V51 and V52 research passes the 60 minutes of their live lock (``v53_replay.LEAD``).
    ``coherent``: price selector, see ``v47_pro_five.market_distribution``.

    Live captures are used where they exist (they are what the frozen picks
    see); archive prices fill in every other fixture.
    """
    v, world = _v47(), _world()
    base = _dir(root)
    finals, meta = {}, {}
    for path in sorted((base / "results").glob("*.json")):
        for fid, rec in ((_read(path, {}) or {}).get("fixtures") or {}).items():
            score = rec.get("regulation_score") or {}
            if rec.get("status") in world.FINISHED and all(
                    type(score.get(s)) is int and score[s] >= 0 for s in ("home", "away")):
                finals[fid] = (score["home"], score["away"])
                meta[fid] = rec
    live = {str(fid): res for (provider, fid), res in v._results(root).items()
            if provider == "API-Football"}
    index = world.world_fixture_index(root)
    for fid, res in live.items():
        try:
            listed = index.get(fid) or {}
            finals.setdefault(str(fid), (int(res["home_goals"]), int(res["away_goals"])))
            meta.setdefault(str(fid), {"kickoff_utc": res["kickoff_utc"],
                                       "home_team_id": str(res.get("home_team_id")),
                                       "away_team_id": str(res.get("away_team_id")),
                                       "home_team": res.get("home_team") or listed.get("home_team"),
                                       "away_team": res.get("away_team") or listed.get("away_team"),
                                       "league": listed.get("league"), "country": listed.get("country"),
                                       "league_id": res.get("league_id")})
        except v.BAD:
            continue
    live_ids = set(live)
    archived = {}
    for path in sorted((base / "odds").glob("*.json")):
        archived.update(((_read(path, {}) or {}).get("fixtures") or {}))
    rows, counts = [], defaultdict(int)
    for fid, goals in finals.items():
        info = meta[fid]
        try:
            kickoff = v.utc(info.get("kickoff_utc") or archived[fid]["kickoff_utc"])
        except (KeyError, *v.BAD):
            continue
        cutoff = kickoff - (v.DECISION_LEAD if lead is None else lead)
        market, source = None, None
        live_quotes = v.load_quotes(root, fid) if fid in live_ids else []
        if live_quotes:
            market = v.market_distribution(live_quotes, cutoff=cutoff, kickoff=kickoff, coherent=coherent)
            source = "live"
        if (market is None or len(market["bookmakers"]) < world.MIN_BOOKS_WORLD) and fid in archived:
            rec = archived[fid]
            market = v.market_distribution(_archive_quotes(fid, rec), cutoff=cutoff, kickoff=kickoff,
                                           publication_only=True, coherent=coherent)
            source = "archive"
            if market is None and rec.get("books"):
                counts["archive_rejected_late_or_short_lists"] += 1
        if market is None or len(market["bookmakers"]) < world.MIN_BOOKS_WORLD:
            continue
        counts[source] += 1
        competition = " · ".join(str(x) for x in (info.get("country"), info.get("league")) if x)
        pool = world.exact_score_pool({"competition": competition, "home_team": info.get("home_team"),
                                       "away_team": info.get("away_team")})
        counts["exact_pool" if pool else "not_exact_pool"] += 1
        # Other markets (match winner, over/under, both teams to score), same lock rule.
        others = None
        if source == "live":
            others = v.other_market_consensus(v.load_other_markets(root, fid), cutoff=cutoff, kickoff=kickoff)
        if others is None and (archived.get(fid) or {}).get("markets"):
            others = v.other_market_consensus(
                v.other_market_quotes(archived[fid]["markets"], archived[fid].get("observed_at_utc")),
                cutoff=cutoff, kickoff=kickoff, publication_only=True)
        counts["with_other_markets"] += others is not None
        mm_on = v.multi_market_on(root)
        blend = (lambda p: v.multi_market(p, others)) if others else (lambda p: p)
        plain = v.exact_calibrated(None, market["probs"], temper_at=None)
        temper = v.exact_calibrated(None, market["probs"], temper_at=v.EXACT_TEMPER_AT)
        no_mm = temper if v.exact_temper(root) is not None else plain
        rows.append({"fixture_id": fid, "day": v.sydney_day(kickoff), "actual": goals,
                     "teams": (str(info.get("home_team_id")), str(info.get("away_team_id"))),
                     "league": str(info.get("league_id") or (archived.get(fid) or {}).get("league_id")),
                     "source": source, "odds_time_basis": ("local_receipt" if source == "live" else "retrospective_publication_proxy"),
                     "exact_pool": pool, "has_other_markets": others is not None,
                     "market_books": len(market["bookmakers"]),
                     "probs": blend(no_mm) if mm_on else no_mm,
                     "probs_plain": blend(plain) if mm_on else plain,
                     "probs_temper": blend(temper) if mm_on else temper,
                     "probs_no_mm": no_mm, "probs_mm": blend(no_mm),
                     "result_basis": v.calibrated(None, market["probs"])})
    return rows, dict(counts)


def replay_fixtures(root, *, before_day):
    """Fixture identity and saved model snapshots for the shared-lock replay.

    Archive results can recover fixture identity when the original schedule
    has rolled off. Eligibility still requires separately captured live odds.
    """
    v, world = _v47(), _world()
    identities, forecasts = {}, defaultdict(list)
    for path in sorted((_dir(root) / "results").glob("*.json")):
        for fid, rec in ((_read(path, {}) or {}).get("fixtures") or {}).items():
            identities[str(fid)] = {key: rec.get(key) for key in (
                "kickoff_utc", "home_team", "away_team", "home_team_id", "away_team_id", "country", "league")}
    for fid, rec in world.world_fixture_index(root).items():
        identities[str(fid)] = rec
    for path in (Path(root) / "v10_prospective" / "forecasts").glob("API-Football/*/*.json"):
        rec = _read(path, {}) or {}
        try:
            kickoff, captured = v.utc(rec["kickoff_utc"]), v.utc(rec["captured_at_utc"])
            if (rec.get("model_key") not in v.MODEL_KEYS or rec.get("score_basis", "regulation") != "regulation"
                    or rec["fixture_id"] != path.parent.name or captured >= kickoff):
                continue
            fid = rec["fixture_id"]
            identity = identities.setdefault(fid, rec)
            if all(str(rec[key]) == str(identity[key]) for key in ("home_team_id", "away_team_id")) and (
                    kickoff == v.utc(identity["kickoff_utc"])):
                forecasts[fid].append((captured, rec["score_matrix"]))
        except v.BAD:
            continue
    for fid, rec in sorted(identities.items()):
        try:
            kickoff = v.utc(rec["kickoff_utc"])
        except v.BAD:
            continue
        if v.sydney_day(kickoff) >= before_day:
            continue
        keys = ("home_team", "away_team", "home_team_id", "away_team_id")
        if not all(rec.get(key) for key in keys):
            continue
        competition = " · ".join(str(rec[key]) for key in ("country", "league") if rec.get(key))
        fixture = {key: rec[key] for key in keys} | {
            "provider": "API-Football", "fixture_id": fid, "kickoff_utc": kickoff.isoformat(),
            "competition": competition or rec.get("competition"),
        }
        if world.exact_score_pool(fixture):
            history = sorted(forecasts.get(fid, []), key=lambda item: item[0], reverse=True)
            yield fixture, kickoff, history


def _top5(probs):
    items = sorted(probs.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    while len(items) < 5:
        items.append(((-1, -1), 0.0))
    return [k for k, _ in items], [p for _, p in items]


def _pair_index(rows):
    import numpy as np
    n = len(rows)
    i, j = np.triu_indices(n, 1)
    teams = [set(r["teams"]) for r in rows]
    keep = np.fromiter((not (teams[a] & teams[b]) for a, b in zip(i.tolist(), j.tolist())),
                       dtype=bool, count=len(i))
    return i[keep], j[keep]


def _best_five(p, rank, i, j, k=5):
    """Top-k joint cells of every pair under independence: coverage and hit."""
    import numpy as np
    m = p.shape[1]
    joint = (p[i][:, :, None] * p[j][:, None, :]).reshape(len(i), m * m)
    top = np.argpartition(-joint, k - 1, axis=1)[:, :k]
    coverage = np.take_along_axis(joint, top, axis=1).sum(axis=1)
    cell = np.where((rank[i] >= 0) & (rank[j] >= 0), rank[i] * m + rank[j], -1)
    hit = (top == cell[:, None]).any(axis=1)
    return coverage, hit


def _day_pairs(rows, k=5):
    """All distinct-team pairs of one day: exact-score coverage and hits.

    Same rule as ``optimal_five`` (top five joint cells under independence;
    the top five of each leg suffice), vectorised so tens of thousands of
    pairs a day stay fast.
    """
    import numpy as np
    if len(rows) < 2:
        return np.zeros(0), np.zeros(0, dtype=bool)
    keys, vals = zip(*(_top5(r["probs"]) for r in rows))
    p = np.array(vals)
    rank = np.array([ks.index(tuple(r["actual"])) if tuple(r["actual"]) in ks else -1
                     for ks, r in zip(keys, rows)])
    i, j = _pair_index(rows)
    if not len(i):
        return np.zeros(0), np.zeros(0, dtype=bool)
    return _best_five(p, rank, i, j, k)


def _result_pairs(rows):
    """Result Five Double (H/D/A) coverage and hits for every pair of one day."""
    import numpy as np
    if len(rows) < 2:
        return np.zeros(0), np.zeros(0, dtype=bool)
    p = np.array([[h["H"], h["D"], h["A"]] for h in (_hda(r.get("result_basis") or r["probs"]) for r in rows)])
    rank = np.array([0 if r["actual"][0] > r["actual"][1] else 1 if r["actual"][0] == r["actual"][1] else 2
                     for r in rows])
    i, j = _pair_index(rows)
    if not len(i):
        return np.zeros(0), np.zeros(0, dtype=bool)
    return _best_five(p, rank, i, j)


def _hda(probs):
    out = {"H": 0.0, "D": 0.0, "A": 0.0}
    for (h, a), p in probs.items():
        out["H" if h > a else "D" if h == a else "A"] += p
    return out


def validation(root, *, pool_samples=10, seed=7):
    """Bigger-sample checks of the one-pair-a-day rule (research only)."""
    from five_double_accuracy import wilson
    rows, counts = research_rows(root)
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["day"]].append(r)
    report = {"fixtures": len(rows), "sources": counts, "days": len(by_day),
              "evidence_scope": "retrospective_diagnostic_not_proof_of_pre_cutoff_receipt",
              "rule": "bookmaker prices last updated >= 20 min before kickoff; market only; "
                      "exact-score pairs from senior league games only"}
    if not rows:
        return report
    for name, items in (("single_match", [r for r in rows if r.get("exact_pool", True)]),
                        ("single_match_excluded_games", [r for r in rows if not r.get("exact_pool", True)])):
        if items:
            ll = [-math.log(max(r["probs"].get(tuple(r["actual"]), 1e-6), 1e-6)) for r in items]
            top = [max(r["probs"].values()) for r in items]
            top1 = [max(r["probs"], key=r["probs"].get) == tuple(r["actual"]) for r in items]
            report[name] = {"fixtures": len(items), "score_log_loss": round(statistics.mean(ll), 4),
                            "top1_predicted": round(statistics.mean(top), 4),
                            "top1_rate": round(sum(top1) / len(items), 4)}
    best, buckets, result_best = [], defaultdict(lambda: [0, 0, 0.0]), []
    tops = defaultdict(lambda: [0, 0, 0.0])
    rng = random.Random(seed)
    pool = defaultdict(list)
    for day, everything in sorted(by_day.items()):
        items = [r for r in everything if r.get("exact_pool", True)]
        cov, hit = _day_pairs(items)
        if len(cov):
            b = int(cov.argmax())
            best.append({"day": day, "fixtures": len(items), "coverage": round(float(cov[b]), 4),
                         "hit": bool(hit[b])})
            order = cov.argsort()[::-1]
            for n in (1, 10, 100):
                sel = order[:n]
                tops[n][0] += len(sel)
                tops[n][1] += int(hit[sel].sum())
                tops[n][2] += float(cov[sel].sum())
            for thr in (0.11, 0.13, 0.15):
                m = cov >= thr
                buckets[thr][0] += int(m.sum())
                buckets[thr][1] += int(hit[m].sum())
                buckets[thr][2] += float(cov[m].sum())
            for size in (25, 50, 100, 200):
                if len(items) >= size:
                    for _ in range(pool_samples):
                        sub = rng.sample(items, size)
                        c, _ = _day_pairs(sub)
                        if len(c):
                            pool[size].append(float(c.max()))
        # Result Five Double on the same games (H/D/A from the score prices).
        rcov, rhit = _result_pairs(everything)
        if len(rcov):
            b = int(rcov.argmax())
            result_best.append((float(rcov[b]), bool(rhit[b])))
    hits = sum(d["hit"] for d in best)
    report["exact_best_pair_per_day"] = {
        "days": len(best), "hits": hits,
        "hit_rate": round(hits / len(best), 4) if best else None,
        "mean_estimated": round(statistics.mean(d["coverage"] for d in best), 4) if best else None,
        "wilson_95": [round(x, 4) for x in wilson(hits, len(best))] if best else None,
        "rows": best[-60:]}
    report["exact_coverage_buckets"] = [
        {"min_coverage": thr, "pairs": n, "hits": h,
         "actual_hit_rate": round(h / n, 4) if n else None,
         "mean_estimated": round(c / n, 4) if n else None}
        for thr, (n, h, c) in sorted(buckets.items())]
    report["top_pairs_per_day"] = [
        {"top": n, "pairs": k, "hits": h, "actual_hit_rate": round(h / k, 4) if k else None,
         "mean_estimated": round(c / k, 4) if k else None} for n, (k, h, c) in sorted(tops.items())]
    report["pool_size_effect"] = [{"fixtures_per_day": s, "best_pair_mean_coverage": round(statistics.mean(c), 4),
                                   "samples": len(c)} for s, c in sorted(pool.items())]
    report["temper_check"] = temper_check(by_day)
    report["multi_market_check"] = multi_market_check(by_day)
    rh = sum(h for _, h in result_best)
    report["result_best_pair_per_day"] = {
        "days": len(result_best), "hits": rh,
        "hit_rate": round(rh / len(result_best), 4) if result_best else None,
        "mean_estimated": round(statistics.mean(c for c, _ in result_best), 4) if result_best else None}
    return report


# ------------------------------------------------- concentration-rule check

TEMPER_FROM_DAY = "2026-12-07"   # registered before any of these games were played
TEMPER_MIN_DAYS = 10
TEMPER_MIN_GAMES = 1500
TEMPER_TOP = 30


def temper_check(by_day):
    """Top-30 pairs a day, with and without the concentration rule, on new days only."""
    days, games, with_rule, without = 0, 0, 0, 0
    better = worse = 0
    for day, everything in sorted(by_day.items()):
        if day < TEMPER_FROM_DAY:
            continue
        items = [r for r in everything if r.get("exact_pool", True) and "probs_plain" in r]
        if len(items) < 2:
            continue
        hits = []
        for key in ("probs_temper", "probs_plain"):
            cov, hit = _day_pairs([dict(r, probs=r[key]) for r in items])
            hits.append(int(hit[cov.argsort()[::-1][:TEMPER_TOP]].sum()))
        days += 1
        games += len(items)
        with_rule += hits[0]
        without += hits[1]
        better += hits[0] > hits[1]
        worse += hits[0] < hits[1]
    ready = days >= TEMPER_MIN_DAYS and games >= TEMPER_MIN_GAMES
    return {"from_day": TEMPER_FROM_DAY, "days": days, "games": games, "top_pairs_per_day": TEMPER_TOP,
            "hits_with_rule": with_rule, "hits_without_rule": without,
            "days_better": better, "days_worse": worse, "ready": ready,
            "verdict": (None if not ready else "keep" if with_rule >= without else "switch_off"),
            "rule": f"after {TEMPER_MIN_DAYS} days and {TEMPER_MIN_GAMES} games: switch off if the rule's "
                    f"top-{TEMPER_TOP} pairs won fewer times than without it"}


def _switch_off(root, key, check, now):
    """Write one trial's switch-off once, when its pre-registered check says so."""
    v = _v47()
    if (check or {}).get("verdict") != "switch_off":
        return False
    path = Path(root) / v.OUT_NAME / v.EXACT_RULES
    rules = _read(path, {}) or {}
    if rules.get(key):
        return False
    rules[key] = True
    rules.setdefault("decisions", {})[key] = {"decided_at_utc": v.utc(now).isoformat(), "evidence": check}
    _write(path, rules)
    return True


def decide_temper(root, validation_report, now):
    return _switch_off(root, "temper_off", (validation_report or {}).get("temper_check"), now)


def decide_trials(root, validation_report, now):
    report = validation_report or {}
    return {"temper_off": decide_temper(root, report, now),
            "multi_market_off": _switch_off(root, "multi_market_off", report.get("multi_market_check"), now)}


# ----------------------------------------------------- multi-market check

MM_FROM_DAY = "2026-12-07"
MM_MIN_DAYS = 10
MM_MIN_GAMES = 1500


def multi_market_check(by_day):
    """Log loss and top-30 pairs a day, with and without the other-market blend, new days only."""
    days, games, diffs, with_hits, without_hits = 0, 0, [], 0, 0
    for day, everything in sorted(by_day.items()):
        if day < MM_FROM_DAY:
            continue
        items = [r for r in everything if r.get("exact_pool", True) and r.get("has_other_markets")]
        if not items:
            continue
        days += 1
        games += len(items)
        for r in items:
            a = tuple(r["actual"])
            diffs.append(math.log(max(r["probs_no_mm"].get(a, 1e-6), 1e-6))
                         - math.log(max(r["probs_mm"].get(a, 1e-6), 1e-6)))
        if len(items) >= 2:
            for key in ("probs_mm", "probs_no_mm"):
                cov, hit = _day_pairs([dict(r, probs=r[key]) for r in items])
                n = int(hit[cov.argsort()[::-1][:TEMPER_TOP]].sum())
                if key == "probs_mm":
                    with_hits += n
                else:
                    without_hits += n
    ready = days >= MM_MIN_DAYS and games >= MM_MIN_GAMES
    change = statistics.mean(diffs) if diffs else None
    return {"from_day": MM_FROM_DAY, "days": days, "games": games,
            "log_loss_change": round(change, 4) if change is not None else None,
            "top30_hits_with_blend": with_hits, "top30_hits_without_blend": without_hits,
            "ready": ready, "verdict": (None if not ready else "keep" if change <= 0 else "switch_off"),
            "rule": f"after {MM_MIN_DAYS} days and {MM_MIN_GAMES} games with other-market prices: "
                    "switch off if the blend's log loss is worse"}
