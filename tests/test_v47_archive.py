from collections import Counter
from datetime import datetime, timedelta, timezone
from itertools import combinations
import json
import random

import v47_archive as arc
import v47_pro_five as v47

NOW = datetime(2032, 7, 3, 6, tzinfo=timezone.utc)


def odds_item(fid, kickoff, update, scores=None, books=3):
    scores = scores or {"1:0": 6.5, "0:0": 7.5, "1:1": 6.0, "0:1": 9.0, "2:0": 9.5, "2:1": 9.0,
                        "1:2": 13.0, "0:2": 15.0, "2:2": 15.0, "3:0": 17.0, "3:1": 19.0, "0:3": 34.0,
                        "1:3": 41.0, "3:2": 34.0, "2:3": 51.0}
    return {"fixture": {"id": fid, "date": kickoff.isoformat()},
            "league": {"id": 887, "name": "Low League", "country": "Testland"},
            "update": update.isoformat() if update else None,
            "bookmakers": [{"name": f"Book{b}", "bets": [
                {"name": "Exact Score", "values": [{"value": k, "odd": str(o)} for k, o in scores.items()]},
                {"name": "Match Winner", "values": [{"value": "Home", "odd": "2.0"}]}]}
                for b in range(books)]}


def final_item(fid, kickoff, home, away, ft, status="FT"):
    return {"fixture": {"id": fid, "date": kickoff.isoformat(), "status": {"short": status}},
            "league": {"id": 887, "season": 2032, "name": "Low League", "country": "Testland"},
            "teams": {"home": {"id": home, "name": f"T{home}"}, "away": {"id": away, "name": f"T{away}"}},
            "goals": {"home": ft[0], "away": ft[1]},
            "score": {"fulltime": {"home": ft[0], "away": ft[1]}}}


def runner(tmp_path, fake, limit=1000, used=0, archive_used=0):
    budget = v47._Budget(tmp_path / v47.OUT_NAME, NOW, limit)
    budget.used = used
    budget.kinds["archive"] = archive_used
    calls = []

    def call(endpoint, params):
        if not budget.take("archive"):
            raise StopIteration
        calls.append((endpoint, dict(params)))
        return fake(endpoint, params)
    return budget, calls, call


def test_collect_sweeps_oldest_dates_first_then_fetches_finals(tmp_path):
    oldest = "2032-06-27"
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)

    def fake(endpoint, params):
        if endpoint == "/odds/bets":
            return [{"id": 31, "name": "Correct Score - First Half"}, {"id": 10, "name": "Exact Score"}]
        if endpoint == "/odds" and params["date"] == oldest:
            if params["page"] == 1:
                return [odds_item(1000 + i, ko, ko - timedelta(hours=3)) for i in range(10)]
            return [odds_item(2000, ko, ko - timedelta(hours=3))]
        if endpoint == "/fixtures":
            return [final_item(1000, ko, 1, 2, (1, 0)), final_item(2000, ko, 3, 4, (0, 0))]
        return []

    budget, calls, call = runner(tmp_path, fake)
    report = arc.collect(tmp_path, NOW, call, budget, {})
    odds_calls = [p for e, p in calls if e == "/odds"]
    assert odds_calls[0] == {"date": oldest, "page": 1}   # all markets, so 1X2 and over/under come along
    assert odds_calls[1] == {"date": oldest, "page": 2}
    assert [p["date"] for p in odds_calls[2:]] == ["2032-06-28", "2032-06-29", "2032-06-30",
                                                   "2032-07-01", "2032-07-02"]
    assert ("/fixtures", {"date": oldest}) in calls
    assert report["archive_fixtures_stored"] == 11
    stored = json.loads((tmp_path / v47.OUT_NAME / "archive" / "odds" / f"{oldest}.json").read_text())
    rec = stored["fixtures"]["1000"]
    assert set(rec["books"]) == {"Book0", "Book1", "Book2"}
    assert rec["books"]["Book0"]["prices"]["1-0"] == 6.5 and "Home" not in rec["books"]["Book0"]["prices"]
    assert rec["markets"]["Book0"]["1x2"]["prices"] == {"Home": 2.0}
    assert not (tmp_path / v47.OUT_NAME / "odds").exists()  # live picks never read archive prices
    assert budget.kinds["archive"] == len(calls)

    # Second run: every date is done and the finals are complete for the priced games... except
    # the nine fixtures without a final, which are retried only after 24 hours.
    budget2, calls2, call2 = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW + timedelta(hours=1), call2, budget2, {})
    assert calls2 == []


def test_archive_respects_its_caps_and_the_pricing_reserve(tmp_path):
    def endless(endpoint, params):
        ko = datetime(2032, 6, 30, 15, tzinfo=timezone.utc)
        return [odds_item(10 * params.get("page", 1) + i, ko, ko - timedelta(hours=2)) for i in range(10)] \
            if endpoint == "/odds" else []

    budget, calls, call = runner(tmp_path, endless)
    arc.collect(tmp_path, NOW, call, budget, {})
    assert len(calls) == arc.MAX_PER_RUN

    budget, calls, call = runner(tmp_path / "b", endless, limit=600, used=600 - arc.RESERVE)
    arc.collect(tmp_path / "b", NOW, call, budget, {})
    assert calls == []

    budget, calls, call = runner(tmp_path / "c", endless, archive_used=arc.DAILY_MAX)
    arc.collect(tmp_path / "c", NOW, call, budget, {})
    assert calls == []


def test_prices_without_a_bookmaker_timestamp_are_not_archived():
    ko = datetime(2032, 6, 30, 15, tzinfo=timezone.utc)
    item = odds_item(5, ko, None)
    assert arc.compact_odds([item]) == {}


def write_archive(root, day, fixtures, finals):
    base = root / v47.OUT_NAME / "archive"
    (base / "odds").mkdir(parents=True, exist_ok=True)
    (base / "results").mkdir(parents=True, exist_ok=True)
    (base / "odds" / f"{day}.json").write_text(json.dumps({"date": day, "fixtures": fixtures}))
    (base / "results" / f"{day}.json").write_text(json.dumps({"date": day, "fixtures": finals}))


def test_validation_only_uses_prices_updated_before_the_lock(tmp_path):
    ko = datetime(2032, 6, 30, 9, tzinfo=timezone.utc)
    fixtures, finals = {}, {}
    for n, fid in enumerate(range(301, 306)):
        late = fid == 305  # this bookmaker list changed 10 minutes before kickoff
        update = ko - timedelta(minutes=10) if late else ko - timedelta(hours=4)
        fixtures.update(arc.compact_odds([odds_item(fid, ko, update)]))
        finals[str(fid)] = __import__("v47_worldwide")._compact(final_item(fid, ko, 2 * n + 1, 2 * n + 2, (1, 1)))
    write_archive(tmp_path, "2032-06-30", fixtures, finals)
    rows, counts = arc.research_rows(tmp_path)
    assert sorted(r["fixture_id"] for r in rows) == ["301", "302", "303", "304"]
    assert counts["archive_rejected_late_or_short_lists"] == 1
    report = arc.validation(tmp_path, pool_samples=1)
    assert report["fixtures"] == 4 and report["days"] == 1
    best = report["exact_best_pair_per_day"]
    assert best["days"] == 1 and best["hits"] == 1  # every game finished 1-1, the top score
    assert report["result_best_pair_per_day"]["hits"] == 1


def test_vectorised_pairs_match_optimal_five():
    rng = random.Random(3)
    rows = []
    for f in range(8):
        raw = {(h, a): rng.random() ** 3 for h in range(5) for a in range(5)}
        total = sum(raw.values())
        probs = {k: x / total for k, x in raw.items()}
        actual = rng.choice(sorted(probs, key=probs.get)[-6:])
        rows.append({"probs": probs, "actual": actual, "teams": (str(2 * f), str(2 * f + 1))})
    cov, hit = arc._day_pairs(rows)
    expected = []
    for a, b in combinations(rows, 2):
        five, c = v47.optimal_five(a["probs"], b["probs"])
        target = [f"{a['actual'][0]}-{a['actual'][1]}", f"{b['actual'][0]}-{b['actual'][1]}"]
        expected.append((round(c, 10), any([p["score1"], p["score2"]] == target for p in five)))
    assert [(round(float(c), 10), bool(h)) for c, h in zip(cov, hit)] == expected


def test_capture_runs_the_archive_last_with_its_own_counter(tmp_path):
    def fake(key, endpoint, params, with_metadata=False, **_):
        return {"data": [], "metadata": {"fetched_at_utc": NOW.isoformat()}}

    v47.capture_odds(root=tmp_path, now=NOW, api_key="k", environ={}, request=fake)
    used = json.loads((tmp_path / v47.OUT_NAME / "requests" / "2032-07-03.json").read_text())
    assert used["by_kind"]["archive"] >= 1
    off = tmp_path / "off"
    v47.capture_odds(root=off, now=NOW, api_key="k", environ={"V47_ARCHIVE": "false"}, request=fake)
    used = json.loads((off / v47.OUT_NAME / "requests" / "2032-07-03.json").read_text())
    assert "archive" not in used["by_kind"]


def test_concentration_rule_check_switches_off_only_on_new_evidence(tmp_path):
    from collections import defaultdict
    by_day = defaultdict(list)
    rng = random.Random(5)
    for d in range(12):
        day = f"2026-12-{7 + d:02d}"
        for f in range(14):
            raw = {(h, a): rng.random() ** 3 for h in range(4) for a in range(4)}
            t = sum(raw.values())
            plain = {k: x / t for k, x in raw.items()}
            temper = dict(sorted(plain.items(), key=lambda kv: kv[1]))  # same numbers, used to fake a worse rule
            worst = min(plain, key=plain.get)
            temper = {k: (0.9 if k == worst else x * 0.1) for k, x in plain.items()}
            row = {"probs": plain, "probs_plain": plain, "probs_temper": temper, "exact_pool": True,
                   "actual": max(plain, key=plain.get), "teams": (f"{d}-{f}h", f"{d}-{f}a")}
            by_day[day].append(row)
    by_day["2026-12-01"] = list(by_day["2026-12-07"])  # before registration: ignored
    check = arc.temper_check(by_day)
    assert check["days"] == 12 and check["games"] == 168
    assert check["hits_without_rule"] > check["hits_with_rule"]
    assert not check["ready"]  # fewer than 1,500 games
    check = dict(check, ready=True, verdict="switch_off")
    assert v47.exact_temper(tmp_path) == v47.EXACT_TEMPER_AT
    assert arc.decide_temper(tmp_path, {"temper_check": check}, NOW)
    assert v47.exact_temper(tmp_path) is None
    assert not arc.decide_temper(tmp_path, {"temper_check": check}, NOW)  # written once


def test_failed_second_odds_page_is_retried_without_marking_date_complete(tmp_path):
    oldest = "2032-06-27"
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)
    fail = True

    def fake(endpoint, params):
        if endpoint != "/odds" or params["date"] != oldest:
            return []
        if params["page"] == 1:
            return [odds_item(1000 + i, ko, ko - timedelta(hours=3)) for i in range(10)]
        if fail:
            return None
        return [odds_item(2000, ko, ko - timedelta(hours=3))]

    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW, call, budget, {})
    state = tmp_path / v47.OUT_NAME / "archive" / "state.json"
    row = json.loads(state.read_text())["dates"][oldest]
    assert row["next_page"] == 2 and not row["done"]
    assert row["fails"] == 1
    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW + timedelta(minutes=1), call, budget, {})
    assert ("/odds", {"date": oldest, "page": 2}) not in calls
    fail = False
    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW + timedelta(minutes=16), call, budget, {})
    row = json.loads(state.read_text())["dates"][oldest]
    assert ("/odds", {"date": oldest, "page": 2}) in calls
    assert row["done"] and row["completion_verified"] and row["fails"] == 0
    assert row["fixtures"] == 11


def test_legacy_failed_date_and_exhausted_result_counter_are_recoverable(tmp_path):
    day = "2032-06-27"
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)
    base = tmp_path / v47.OUT_NAME / "archive"
    fixtures = arc.compact_odds([odds_item(42, ko, ko - timedelta(hours=3))])
    write_archive(tmp_path, day, fixtures, {})
    (base / "state.json").write_text(json.dumps({"dates": {day: {
        "next_page": 2, "done": True, "fails": 3, "fixtures": 1,
        "result_fetches": 3, "results_complete": False,
        "results_at_utc": (NOW - timedelta(days=1)).isoformat()
    }}}))

    def fake(endpoint, params):
        if endpoint == "/fixtures" and params["date"] == day:
            return [final_item(42, ko, 1, 2, (2, 0))]
        return []

    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW, call, budget, {})
    row = json.loads((base / "state.json").read_text())["dates"][day]
    assert ("/odds", {"date": day, "page": 2}) in calls
    assert ("/fixtures", {"date": day}) in calls
    assert row["result_fetches"] == 4 and row["results_complete"]
    assert row["completion_verified"]


def test_result_request_failure_does_not_advance_success_timestamp(tmp_path):
    day = "2032-06-27"
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)

    def fake(endpoint, params):
        if endpoint == "/odds" and params["date"] == day:
            return [odds_item(42, ko, ko - timedelta(hours=3))]
        if endpoint == "/fixtures":
            return None
        return []

    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW, call, budget, {})
    state = tmp_path / v47.OUT_NAME / "archive" / "state.json"
    row = json.loads(state.read_text())["dates"][day]
    assert row["result_failures"] == 1
    assert "results_at_utc" not in row
    assert not row.get("results_complete")
    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW + timedelta(minutes=1), call, budget, {})
    assert ("/fixtures", {"date": day}) not in calls
    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW + timedelta(minutes=31), call, budget, {})
    assert ("/fixtures", {"date": day}) in calls
    row = json.loads(state.read_text())["dates"][day]
    assert row["result_failures"] == 2
    assert v47.utc(row["results_retry_at_utc"]) == NOW + timedelta(minutes=91)


def test_paging_metadata_finishes_full_last_page_without_probing_next(tmp_path):
    day = "2032-06-27"
    ko = datetime(2032, 6, 27, 15, tzinfo=timezone.utc)
    def fake(endpoint, params):
        if endpoint == "/odds" and params["date"] == day:
            assert params["page"] == 1
            return {"data": [odds_item(1000 + i, ko, ko - timedelta(hours=3)) for i in range(10)],
                    "metadata": {"paging": {"current": 1, "total": 1}}}
        return []
    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW, call, budget, {})
    row = json.loads((tmp_path / v47.OUT_NAME / "archive" / "state.json").read_text())["dates"][day]
    assert row["done"] and row["completion_verified"]
    assert ("/odds", {"date": day, "page": 2}) not in calls


def test_ambiguous_page_errors_stop_without_claiming_completion(tmp_path):
    day = "2032-06-27"
    base = tmp_path / v47.OUT_NAME / "archive"
    base.mkdir(parents=True)
    (base / "state.json").write_text(json.dumps({"dates": {day: {
        "next_page": 2, "done": False, "fails": arc.MAX_PAGE_RETRY_FAILURES - 1, "fixtures": 0
    }}}))
    def fake(endpoint, params):
        return None if endpoint == "/odds" and params["date"] == day else []
    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW, call, budget, {})
    row = json.loads((base / "state.json").read_text())["dates"][day]
    assert row["odds_retry_exhausted"]
    assert not row["done"] and not row["completion_verified"]
    budget, calls, call = runner(tmp_path, fake)
    arc.collect(tmp_path, NOW + timedelta(hours=7), call, budget, {})
    assert ("/odds", {"date": day, "page": 2}) not in calls
