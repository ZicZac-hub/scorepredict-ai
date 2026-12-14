"""Read-only archive replay and immutable research decisions for V52.4."""
from datetime import date, timedelta
from itertools import combinations
import json
from math import fsum
from pathlib import Path
import re

import numpy as np

import v47_pro_five as V
import v51_settle as S
import v52_2_model as C
import v52_live as Live
from v52_3_intelligence import SEALED_END, SEALED_START, day_window, failure_ranks, shared_cutoff, utc

VERSION = "v52.4-replay-v1"
LEAD = timedelta(minutes=60)
EXACT = np.flatnonzero(~C.TAIL.ravel())
TAIL_CELL = C.TAIL.ravel()
FIVE = 5


def _development_day(day):
    if date.fromisoformat(day).isoformat() != day:
        raise ValueError("expected an ISO Sydney date")
    if SEALED_START <= day < SEALED_END:
        raise ValueError("V52.2 holdout is sealed against V52.4 use")


def lock_window(day):
    """First possible lock, inclusive, and end of the Sydney lock day, exclusive."""
    return tuple(t - LEAD for t in day_window(day))


def _distribution(joint, first=None, second=None):
    j = np.asarray(joint, dtype=float)
    if (j.shape != (C.G ** 2, C.G ** 2) or not np.isfinite(j).all()
            or np.any(j < 0) or not np.isclose(j.sum(), 1, rtol=0, atol=1e-10)):
        raise ValueError("invalid joint distribution")
    if first is not None and (
        not np.allclose(j.sum(axis=1), first.ravel(), rtol=0, atol=1e-10)
        or not np.allclose(j.sum(axis=0), second.ravel(), rtol=0, atol=1e-10)
    ):
        raise ValueError("joint distribution does not preserve its intended marginals")
    return j


def select_five(joint):
    """Return five distinct exact outcomes, preserving folded-tail probability mass."""
    j = _distribution(joint)
    exact = j[np.ix_(EXACT, EXACT)].ravel()
    threshold = np.partition(exact, -FIVE)[-FIVE]
    above = np.flatnonzero(exact > threshold).tolist()
    ties = np.flatnonzero(exact == threshold)[:FIVE - len(above)].tolist()
    best = sorted(above + ties, key=lambda i: (-exact[i], i))
    lines = []
    for i in best:
        first, second = divmod(i, len(EXACT))
        lines.append((C.exact_label(divmod(int(EXACT[first]), C.G)),
                      C.exact_label(divmod(int(EXACT[second]), C.G)),
                      float(exact[i])))
    if lines != C.top_five(j):
        raise RuntimeError("exact-five selection disagrees with exhaustive reference")
    return lines


def _fixture(row):
    f = row["forecast"]
    leg = {k: f[k] for k in ("fixture_id", "home_team_id", "away_team_id", "kickoff_utc")}
    leg["league_id"] = f.get("league_id") or V.LEAGUE_IDS.get(f.get("competition"))
    return leg


class CounterfactualV52Slates(Live.F51.Slates):
    """V52 as-of grids across V51's archives before V52's live registration."""

    def model(self, row, at):
        key = (str(row["forecast"]["fixture_id"]), at)
        if key not in self._models:
            self._models[key] = Live.leg_model(self.root, row, at, self.weights(at))
        return self._models[key]


def _archive_instants(root, day):
    """Enumerate archived kickoffs without rounding the discovery clock to 15 minutes."""
    paths = (Path(root) / "v10_prospective" / "forecasts").glob("API-Football/*/*.json")
    instants = set()
    for path in paths:
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            if (row.get("model_key") not in V.MODEL_KEYS or row.get("score_basis", "regulation") != "regulation"
                    or path.parent.name != str(row["fixture_id"])):
                continue
            kickoff = utc(row["kickoff_utc"])
            if V.sydney_day(kickoff) == day and utc(row["captured_at_utc"]) <= kickoff - LEAD:
                instants.add(kickoff - LEAD)
        except (AttributeError, KeyError, *V.BAD):
            continue
    return instants


def window_parity(day):
    """Expose civil-day boundaries alongside the production scheduler boundaries."""
    research_first, research_end = lock_window(day)
    live_first, live_end = Live.E.day_window(day, 60)
    return {"same_first": research_first == live_first,
            "production_end": live_end.isoformat(), "civil_end": research_end.isoformat(),
            "same_window": (research_first, research_end) == (live_first, live_end),
            "production_end_delta_minutes": (live_end - research_end).total_seconds() / 60}


def _archive_rows(source, day, at):
    rows = []
    seen = set()
    for row in source.rows_at(at)["big"].get(day, []):
        f = row["forecast"]
        kickoff = utc(f["kickoff_utc"])
        if kickoff - LEAD < at or V.sydney_day(kickoff) != day:
            continue
        if utc(f["captured_at_utc"]) > at:
            raise ValueError("forecast captured after decision cutoff")
        fid = str(f["fixture_id"])
        if fid in seen:
            raise ValueError("duplicate fixture at decision cutoff")
        seen.add(fid)
        rows.append(row)
    return rows


def replay_day(root, day, now, *, source=None, grid_for=None, expected_at=None, joint_for=None):
    """Walk every recorded lock using the deployed first-due selection rule.

    The source implements production Slates.rows_at/model. A research grid
    function may abstain on a fixture by returning None. An optional joint
    function must preserve both supplied marginals. To verify slate coverage,
    provide independently authenticated expected eligible fixture IDs at every
    lock instant. Production candidate archives alone do not prove coverage.
    """
    _development_day(day)
    now = utc(now)
    first, last = lock_window(day)
    out = {"version": VERSION, "day": day, "cohort": "retrospective_research",
           "operational_issuance_proven": False, "production_window_parity": window_parity(day),
           "completeness": "archive_coverage_unverified", "instants": []}
    if now < last:
        out["status"] = "waiting" if now < first else "incomplete_day"
        return out

    counterfactual = day < Live.from_day()
    out["counterfactual_before_registration"] = counterfactual
    if source is None:
        source = CounterfactualV52Slates(root) if counterfactual else Live.Slates(root, minutes=60)
    expected = None
    if expected_at is not None:
        expected = {}
        for value, ids in expected_at.items():
            at = utc(value)
            ids = [str(fid) for fid in ids]
            if at in expected or not first <= at < last or len(set(ids)) != len(ids):
                raise ValueError("invalid authenticated slate expectation")
            expected[at] = set(ids)
        out["completeness"] = "verified_eligible_slate"
    if isinstance(source, (Live.F51.Slates, Live.Slates)):
        instants = _archive_instants(source.root, day)
    else:
        instants = set(Live.E.lock_instants(source, "big", day, first - timedelta(microseconds=1), last, 60))
    instants.update(expected or {})
    for at in sorted(t for t in instants if first <= t < last):
        candidates, missing_core, missing_grid = [], [], []
        for row in _archive_rows(source, day, at):
            model = source.model(row, at)
            fid = str(row["forecast"]["fixture_id"])
            if not model.get("core_evidence"):
                missing_core.append(fid)
                continue
            grid = model["matrix"] if grid_for is None else grid_for(model, at)
            if grid is None:
                missing_grid.append(fid)
                continue
            candidates.append((row, C.grid(grid)))
        candidates.sort(key=lambda x: (utc(_fixture(x[0])["kickoff_utc"]), str(_fixture(x[0])["fixture_id"])))
        ids = {str(_fixture(row)["fixture_id"]) for row, _ in candidates}
        audit = {"cutoff": at.isoformat(), "eligible_fixtures": sorted(ids),
                 "missing_core": sorted(missing_core), "missing_grid": sorted(missing_grid)}
        out["instants"].append(audit)
        if expected is not None and expected.get(at) != ids:
            out["completeness"] = "eligible_slate_mismatch"
            audit["expected_eligible_fixtures"] = sorted(expected[at]) if at in expected else None

        best = None
        count = 0
        uncertain = []
        for (a, qa), (b, qb) in combinations(candidates, 2):
            if not V._distinct(a, b):
                continue
            count += 1
            j = C.joint(qa, qb) if joint_for is None else _distribution(joint_for(qa, qb), qa, qb)
            lines = select_five(j)
            coverage = min(1.0, fsum(x[2] for x in lines))
            legs = [_fixture(a), _fixture(b)]
            fixture_ids = [str(f["fixture_id"]) for f in legs]
            due = shared_cutoff(*(leg["kickoff_utc"] for leg in legs))
            tail_bound = float(max(j[TAIL_CELL, :].max(), j[:, TAIL_CELL].max()))
            certified = tail_bound == 0 or tail_bound < lines[-1][2]
            if not certified:
                # Five exact outcomes occupy at most five folded categories.
                # Splitting a category cannot increase the probability in it.
                upper = min(1.0, fsum(np.partition(j.ravel(), -FIVE)[-FIVE:]))
                uncertain.append((upper, due))
            key = (-coverage, *fixture_ids)
            if best is not None and key >= best[0]:
                continue
            best = (key, due, {"fixtures": legs, "fixture_ids": fixture_ids, "five": lines,
                          "selected_grids": [qa.tolist(), qb.tolist()],
                          "coverage": coverage, "unselected_mass": 1 - coverage,
                          "folded_outcome_upper_bound": tail_bound,
                          "exact_top_five_certified": certified})
            if joint_for is not None:
                best[2]["joint"] = j.tolist()
        audit["eligible_pairs"] = count
        audit["indeterminate_pairs"] = len(uncertain)
        if best is None:
            continue
        _, due, choice = best
        audit["top_pair_cutoff"] = due.isoformat()
        competing = [lock for upper, lock in uncertain if upper >= choice["coverage"]]
        if competing and (due == at or at in competing):
            out.update(status="indeterminate_folded_tail", cutoff=at.isoformat(), eligible_pairs=count)
            return out
        if due == at:
            out.update(choice, status="ideal_clock_choice", cutoff=at.isoformat(), eligible_pairs=count)
            return out
    out["status"] = "no_eligible_pair"
    return out


def _leg_state(root, leg, at, now, finals):
    key = ("API-Football", str(leg["fixture_id"]))
    state = S.leg_state(root, leg, at, finals, now)
    row = finals.get(key)
    if state["state"] == "verified":
        try:
            if row.get("league_id") is not None and leg.get("league_id") is not None:
                if str(row["league_id"]) != str(leg["league_id"]):
                    return {"state": "pending", "score": None, "reason": "competition_mismatch"}
            if not utc(row["kickoff_utc"]) < utc(row["verified_at_utc"]) <= now:
                raise ValueError("invalid final receipt")
            if row.get("corrected_at_utc") and not utc(row["verified_at_utc"]) <= utc(row["corrected_at_utc"]) <= now:
                return {"state": "pending", "score": None, "reason": "correction_unavailable_at_grade_time"}
        except (AttributeError, KeyError, TypeError, ValueError):
            return {"state": "pending", "score": None, "reason": "result_receipt_unverified"}
    return state


def _exact_joint_rank(joint, first, second):
    if max(*first, *second) >= C.G - 1:
        return None, None
    i = first[0] * C.G + first[1]
    k = second[0] * C.G + second[1]
    p = joint[i, k]
    exact = joint[np.ix_(EXACT, EXACT)]
    before = (EXACT[:, None] < i) | ((EXACT[:, None] == i) & (EXACT[None, :] < k))
    rank = 1 + np.count_nonzero((exact > p) | ((exact == p) & before))
    return int(rank), float(p)


def grade_day(root, decision, now, finals):
    """Settle as of the evaluation time, separately from the frozen decision."""
    _development_day(decision["day"])
    if "record_sha256" in decision and decision["record_sha256"] != _record_digest(decision):
        raise ValueError("research decision digest mismatch")
    if decision["status"] != "ideal_clock_choice":
        return {"status": "not_issued", "hit": None}
    at, now = utc(decision["cutoff"]), utc(now)
    states = [_leg_state(root, leg, at, now, finals) for leg in decision["fixtures"]]
    actual = [s["score"] for s in states]
    state = S.pair_state(states)
    coverage = decision["coverage"]
    report = {"status": state, "states": states, "actual": actual, "coverage": coverage, "hit": None}
    if state != "verified":
        return report
    first, second = (C.parse(s) for s in actual)
    a, b = decision["selected_grids"]
    pairs = [(C.parse(x), C.parse(y)) for x, y, _ in decision["five"]]
    ranks = failure_ranks(a, b, first, second, pairs)
    if "joint" in decision:
        rank, probability = _exact_joint_rank(_distribution(decision["joint"]), first, second)
        ranks.update(joint_rank=rank, actual_joint_probability=probability)
    report.update(ranks)
    report["event_scores"] = C.event_scores(coverage, report["hit"])
    if not report["hit"]:
        report["coverage_failure"] = ("combination_not_selected" if ranks["first_covered"]
                                      and ranks["second_covered"] else "leg_score_not_selected")
    return report


def _record_digest(record):
    return V.digest({k: v for k, v in record.items() if k != "record_sha256"})


def freeze_day(root, decision, *, profile="v52-baseline"):
    """Atomically save one decision per Sydney day and profile in the research namespace."""
    day = decision["day"]
    _development_day(day)
    if not re.fullmatch("[a-z0-9][a-z0-9_-]*", profile):
        raise ValueError("invalid research profile")
    status = decision.get("status")
    if decision.get("version") != VERSION or status not in (
        "ideal_clock_choice", "no_eligible_pair", "indeterminate_folded_tail"
    ):
        raise ValueError("only completed V52.4 research decisions can be frozen")
    if status == "ideal_clock_choice":
        a, b = (C.grid(q) for q in decision["selected_grids"])
        j = _distribution(decision["joint"], a, b) if "joint" in decision else C.joint(*decision["selected_grids"])
        lines = [tuple(line) for line in decision["five"]]
        tail_bound = float(max(j[TAIL_CELL, :].max(), j[:, TAIL_CELL].max()))
        if lines != select_five(j) or (tail_bound > 0 and tail_bound >= lines[-1][2]):
            raise ValueError("research decision has uncertified exact outcomes")
        coverage = min(1.0, fsum(line[2] for line in lines))
        for field, expected in (("coverage", coverage),
                                ("unselected_mass", 1 - coverage),
                                ("folded_outcome_upper_bound", tail_bound)):
            value = decision.get(field)
            if (type(value) not in (int, float)
                    or not np.isclose(value, expected, rtol=0, atol=1e-12)):
                raise ValueError(f"inconsistent research decision {field}")
        if decision.get("exact_top_five_certified") is not True:
            raise ValueError("research decision is missing exact-five certification")
    record = dict(decision, profile=profile)
    record["record_sha256"] = _record_digest(record)
    base = Path(root) / "v52_4_research_runs"
    folder = base / profile
    if base.is_symlink() or folder.is_symlink():
        raise ValueError("research output directory must not be a symlink")
    target = folder / f"{day}.json"
    if not V._once(target, record) and (
        target.is_symlink() or V.digest(json.loads(target.read_text(encoding="utf-8"))) != V.digest(record)
    ):
        raise FileExistsError(f"research decision is already frozen at {target}")
    return target
