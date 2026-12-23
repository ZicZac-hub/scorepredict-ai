"""Exact Five history: every frozen two-match, five-line exact-score double, read-only.

This module rebuilds the history of five-line exact doubles from the frozen
files that already exist. It never writes, renames or regrades a stored record:
every adapter reads a file, copies what it needs into one common row shape and
leaves the file untouched (the tests check the bytes).

Row shape (one per frozen set of lines)
    series / method / version   which method produced the lines, and its stored version
    category                    daily | frozen_research | private_manual | revision |
                                unselected | retrospective
    role                        how the website and archive show it (see ``_role``)
    original_flags              the record's own flags, copied as stored
    legs                        two legs in their ORIGINAL order (scoring uses this order)
    pair_key                    canonical identity of the two fixtures (grouping only)
    lines                       the stored lines, first five = the five-line bet
    validation                  fatal errors (row is quarantined) and visible warnings
    settlement                  per-leg state, pair status, five / ten hit and winning line

Rules
    * A five-line win needs both legs verified (regulation-time final, same
      provider fixture id and team ids) and the actual home-away scores, in the
      record's leg order, on ONE of lines 1-5. Ten-line wins use lines 1-10.
    * Extra time and penalties: the regulation (90-minute) score only.
    * Reschedules and voids follow ``v51_settle`` (30-minute kickoff correction).
    * Conflicting scores or identities across the result stores: quarantined,
      never counted either way. A missing final is pending, never a loss.
    * Records whose evidence was received after the decision cutoff: V51 v4
      and later are rejected; older series keep a visible legacy warning.
    * Replays / re-checks made after the matches are kept in the retrospective
      view and never enter a published hit rate.

Run ``python exact_five_history.py --csv out.csv`` for a CSV with source links.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import website_routing

GITHUB_BLOB = "https://github.com/ZicZac-hub/scorepredict-ai/blob/main/"
SCORE = re.compile(r"^\d{1,2}-\d{1,2}$")

DAILY, RESEARCH, PRIVATE, REVISION, UNSELECTED, RETRO = (
    "daily", "frozen_research", "private_manual", "revision", "unselected", "retrospective")
CATEGORY_LABELS = {DAILY: "Daily picks", RESEARCH: "Frozen research", PRIVATE: "Private manual picks",
                   REVISION: "Revisions", UNSELECTED: "Unselected candidates",
                   RETRO: "Retrospective studies"}
PUBLISHED = (DAILY,)          # only these ever feed a published performance number

# Result stores, highest priority first, in the same order as v47_pro_five._results (the
# website's grader), so the archive and the main screen settle a set at the same moment.
# All are read-only.
RESULT_FILES = (("v10_verified", "v10_prospective/verified_results.json"),
                ("prematch_verified", "prematch/verified_results.json"))
RESULT_DIRS = (("v47_results", "v47_pro_five/results"),)
LEDGER_DIR = "prospective_ledger/settlements"
LEGACY_FILES = (("prematch_legacy", "prematch/legacy_results.json"),)


# ------------------------------------------------------------------ small helpers

def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _utc(value):
    if value in (None, ""):
        return None
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _iso(value):
    t = _utc(value)
    return t.isoformat() if t else None


def _sydney_day(value):
    from five_double_accuracy import SYDNEY
    t = _utc(value)
    return t.astimezone(SYDNEY).date().isoformat() if t else None


def _get(rec, path, default=None):
    node = rec
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _name(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def lines_of(items):
    """Stored lines as [["h-a", "h-a"], ...] in stored order, whatever the old key names."""
    out = []
    for item in items or []:
        if isinstance(item, dict):
            a = item.get("score1", item.get("Score 1"))
            b = item.get("score2", item.get("Score 2"))
        elif isinstance(item, str) and "&" in item:
            a, _, b = (x.strip() for x in item.partition("&"))
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            a, b = item
        else:
            a = b = None
        out.append([None if a is None else str(a), None if b is None else str(b)])
    return out


# ------------------------------------------------------------------ results

class Results:
    """Every stored final, with conflicts kept apart (quarantined, never chosen)."""

    def __init__(self, root):
        self.root = Path(root)
        self.rows, self.sources, self.conflicts = {}, {}, {}
        seen = {}
        for source, name in RESULT_FILES:
            data = _read(self.root / name)
            for row in (data.values() if isinstance(data, dict) else []):
                self._add(seen, source, row)
        # As in the website's grader (v47_pro_five._results): the same final found again in these
        # stores counts from its first stored confirmation.
        for source, folder in RESULT_DIRS:
            for path in sorted((self.root / folder).glob("*.json")):
                self._add(seen, source, _read(path), first_receipt=True)
        for path in sorted((self.root / LEDGER_DIR).glob("*.json")):
            self._add(seen, "ledger_settlement", _read(path), first_receipt=True)
        for source, name in LEGACY_FILES:      # not read by the website's grader: last
            data = _read(self.root / name)
            for row in (data.values() if isinstance(data, dict) else []):
                self._add(seen, source, row)

        # Apply the same confirmed corrections and missing-receipt repairs
        # as the daily page. Conflicts remain quarantined in settle().
        import result_recheck
        import v47_worldwide
        v47_worldwide.apply_receipts(self.root, result_recheck.apply(self.root, self.rows))

    def _add(self, seen, source, row, first_receipt=False):
        if not isinstance(row, dict) or row.get("fixture_id") in (None, ""):
            return
        key = (str(row.get("provider") or "API-Football"), str(row["fixture_id"]))
        if row.get("score_basis") not in (None, "regulation"):
            return
        ids = (str(row.get("home_team_id")), str(row.get("away_team_id")))
        goals = (row.get("home_goals"), row.get("away_goals"))
        self.sources.setdefault(key, []).append(source)
        if key not in seen:
            seen[key] = (ids, goals)
            self.rows[key] = row
            return
        old_ids, old_goals = seen[key]
        if "None" not in old_ids + ids and old_ids != ids:
            self.conflicts[key] = "identity_conflict"
        elif None not in old_goals + goals and tuple(map(str, old_goals)) != tuple(map(str, goals)):
            self.conflicts[key] = "score_conflict"
        elif first_receipt:
            import v47_pro_five
            self.rows[key] = v47_pro_five._first_receipt(self.rows[key], row)

    def get(self, key):
        return self.rows.get(key)


# ------------------------------------------------------------------ legs

def _leg(provider="API-Football", fixture_id=None, home=None, away=None, home_id=None, away_id=None,
         kickoff=None, competition=None, **extra):
    leg = {"provider": str(provider or "API-Football"), "fixture_id": None if fixture_id is None else str(fixture_id),
           "home_team": home, "away_team": away,
           "home_team_id": None if home_id in (None, "") else str(home_id),
           "away_team_id": None if away_id in (None, "") else str(away_id),
           "kickoff_utc": _iso(kickoff), "competition": competition}
    leg.update({k: v for k, v in extra.items() if v is not None})
    return leg


def _leg_from(d):
    """A leg from the usual stored shapes (V47 fixtures, first/second, pro shadow fixtures)."""
    if not isinstance(d, dict):
        return None
    if "homeTeam" in d:
        comp = d.get("competition")
        return _leg(d.get("provider"), d.get("id"), _get(d, "homeTeam.name"), _get(d, "awayTeam.name"),
                    _get(d, "homeTeam.id"), _get(d, "awayTeam.id"), d.get("utcDate"),
                    comp.get("name") if isinstance(comp, dict) else comp)
    comp = d.get("competition")
    prov = {k: d.get(k) for k in ("model_key", "forecast_id", "input_digest", "prices_observed_utc",
                                  "forecast_captured_at_utc", "other_markets_blended", "model_version")
            if d.get(k) is not None}
    if isinstance(d.get("bookmakers"), list):
        prov["bookmaker_count"] = len(d["bookmakers"])
    return _leg(d.get("provider"), d.get("fixture_id"), d.get("home_team"), d.get("away_team"),
                d.get("home_team_id"), d.get("away_team_id"), d.get("kickoff_utc"),
                comp.get("name") if isinstance(comp, dict) else comp, provenance=prov or None)


def _match_names(text):
    home, _, away = str(text or "").partition(" vs ")
    return (home.strip() or None, away.strip() or None)


def _receipts(rec):
    """Leg identities found anywhere in a record's receipt lists (fixture id -> leg)."""
    out = {}

    def walk(node):
        if isinstance(node, dict):
            if node.get("fixture_id") and node.get("home_team_id") and node.get("kickoff_utc"):
                out.setdefault(str(node["fixture_id"]), node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(rec)
    return out


def _legs_from_keys(rec, keys):
    found = _receipts(rec)
    legs = []
    for key in keys or []:
        provider, fid = (key[0], key[1]) if isinstance(key, (list, tuple)) and len(key) == 2 else ("API-Football", key)
        legs.append(_leg_from(found[str(fid)]) if str(fid) in found else _leg(provider, fid, weak="keys_only"))
    return legs


def pair_key(legs):
    """Canonical identity of the two fixtures, independent of leg order (grouping only)."""
    return "|".join(sorted(f"{l['provider']}:{l['fixture_id']}" for l in legs))


def canonical_set(legs, lines):
    """A set of five combinations in canonical leg orientation (order of lines ignored)."""
    keys = [f"{l['provider']}:{l['fixture_id']}" for l in legs]
    flip = len(keys) == 2 and keys[0] > keys[1]
    return tuple(sorted((b, a) if flip else (a, b) for a, b in (tuple(x) for x in lines[:5])))


# ------------------------------------------------------------------ rows

def _row(root, path, *, series, method, version, category, day, legs, lines, predicted_at,
         cutoff=None, ten=False, flags=None, coverage5=None, coverage10=None, rec=None,
         integrity_scheme=None, extra=None):
    try:
        rel = Path(path).relative_to(Path(root))
    except ValueError:
        rel = Path(path)
    row = {"series": series, "method": method, "version": version, "category": category,
           "day": day, "legs": legs, "lines": lines, "ten": bool(ten),
           "predicted_at": _iso(predicted_at), "cutoff": _iso(cutoff),
           "original_flags": dict(flags or {}), "coverage5": coverage5, "coverage10": coverage10,
           "path": str(rel).replace("\\", "/"), "record_sha256": (rec or {}).get("record_sha256"),
           "integrity": "not_recorded", "integrity_scheme": integrity_scheme}
    if rec is not None and rec.get("record_sha256"):
        body = {k: v for k, v in rec.items() if k != "record_sha256"}
        try:
            ok = _digest(body) == rec["record_sha256"]
        except (TypeError, ValueError):
            ok = False
        row["integrity"] = "ok" if ok else ("mismatch" if integrity_scheme == "v47" else "unverified")
    row.update(extra or {})
    return row


def _five_coverage(lines):
    try:
        return float(sum(x.get("joint_probability", x.get("probability", x.get("Joint"))) for x in lines[:5]))
    except (TypeError, AttributeError):
        return None


# ------------------------------------------------------------------ adapters: V47 family

V47_SERIES = (
    # folder, series, method, category, has ten
    ("pair_sets", website_routing.V48_DAILY, "V48 daily", DAILY, True),
    ("v49_sets", "v49", "V49", RESEARCH, True),
    ("v50_big_sets", "v50_big", "V50 Big Games", RESEARCH, True),
    ("v50_strong_sets", "v50_strong", "V50 Strong Teams", RESEARCH, True),
    ("v50_cl_pro_sets", "v50_cl_pro", "V50 Champions League Pro", RESEARCH, True),
    ("v51_sets", website_routing.V51_BIG, "V51 Big", DAILY, True),
    ("v51_world_sets", "v51_world", "V51 Worldwide", RESEARCH, True),
    ("v52_sets", website_routing.V52_BIG, "V52 Big", DAILY, True),
    ("v52_world_sets", "v52_world", "V52 Worldwide", RESEARCH, True),
)


def _flags(rec):
    return {k: rec.get(k) for k in ("official", "official_frozen", "mode", "locked_by", "status")
            if k in rec}


def _v47_family(root):
    base = Path(root) / "v47_pro_five"
    rows = []
    for path in sorted((base / "sets").glob("*.json")):
        rec = _read(path)
        if not isinstance(rec, dict):
            continue
        version = rec.get("version") or "v47"
        sub = re.search(r"-v(\d+)", version)
        rows.append(_row(root, path, series="v47_pro", method=f"V47 Pro v{sub.group(1) if sub else '?'}",
                         version=version, category=RESEARCH, day=rec.get("sydney_date"),
                         legs=[_leg_from(f) for f in rec.get("fixtures") or []],
                         lines=lines_of(rec.get("five_doubles")), predicted_at=rec.get("predicted_at_utc"),
                         cutoff=rec.get("cutoff_utc"), flags=_flags(rec),
                         coverage5=rec.get("estimated_coverage"), rec=rec, integrity_scheme="v47"))
    for folder, series, method, category, ten in V47_SERIES:
        for path in sorted((base / folder).glob("*.json")):
            rec = _read(path)
            if not isinstance(rec, dict):
                continue
            five, tenb = rec.get("five") or {}, rec.get("ten") or {}
            lines = lines_of(tenb.get("lines")) if ten and tenb.get("lines") else lines_of(five.get("lines"))
            extra = {}
            if series in (website_routing.V51_BIG, "v51_world", website_routing.V52_BIG, "v52_world"):
                extra["weights"] = {k: (rec.get("weights") or {}).get(k)
                                    for k in ("file_sha256", "fitted_through_day", "params", "active", "n")}
            issued_by = method
            if series in (website_routing.V52_BIG, "v52_world") and (
                    rec.get("v525_primary") or {}).get("status") == "v525_primary":
                issued_by = method.replace("V52 ", "V52.5 ")
            rows.append(_row(root, path, series=series, method=issued_by, version=rec.get("version"),
                             category=category, day=rec.get("sydney_date"),
                             legs=[_leg_from(f) for f in rec.get("fixtures") or []], lines=lines,
                             predicted_at=rec.get("predicted_at_utc"),
                             cutoff=rec.get("decision_cutoff_utc") or rec.get("cutoff_utc"), ten=bool(tenb.get("lines")),
                             flags=_flags(rec), coverage5=five.get("estimated_coverage"),
                             coverage10=tenb.get("estimated_coverage"), rec=rec, integrity_scheme="v47",
                             extra=extra))
            challenger = rec.get("bookmaker_challenger")
            if folder == "pair_sets" and isinstance(challenger, dict) and challenger.get("lines"):
                rows.append(_row(root, path, series="v48_bookmaker", method="V48 bookmaker lower quartile",
                                 version=challenger.get("method"), category=RESEARCH, day=rec.get("sydney_date"),
                                 legs=[_leg_from(f) for f in rec.get("fixtures") or []],
                                 lines=lines_of(challenger["lines"]), predicted_at=rec.get("predicted_at_utc"),
                                 cutoff=rec.get("cutoff_utc"), flags={"shadow_of": "V48 daily"},
                                 coverage5=challenger.get("estimated_coverage"), rec=rec, integrity_scheme="v47",
                                 extra={"arm": "bookmaker_challenger"}))
    for path in sorted((base / "custom_sets").glob("*.json")):
        rec = _read(path)
        if not isinstance(rec, dict):
            continue
        five = rec.get("five") or {}
        lines = lines_of(five.get("lines")) + lines_of((rec.get("ten_next") or {}).get("lines"))
        rows.append(_row(root, path, series="v47_custom", method="V47 custom (owner request)",
                         version=rec.get("version"), category=PRIVATE, day=rec.get("sydney_date"),
                         legs=[_leg_from(f) for f in rec.get("fixtures") or []], lines=lines,
                         predicted_at=rec.get("predicted_at_utc"), cutoff=rec.get("cutoff_utc"),
                         ten=len(lines) >= 10, flags=_flags(rec), coverage5=five.get("estimated_coverage"),
                         rec=rec, integrity_scheme="v47"))
    return rows


# ------------------------------------------------------------------ adapters: earlier research

def _v56(root):
    """The official five-line decisions: the website's daily exact five from
    ``website_routing.V56_FROM_DAY`` (owner, 21 Dec 2026), research before that. Since the
    owner's "start predicting big league" (21 Dec 2026) they are V57's big-league decisions
    (``zz_agents/exact_five_big/decisions``); V56's every-league study made none.
    Five lines only; skipped days have no lines and are listed by ``website_daily``."""
    import v56_official
    base = Path(root) / "zz_agents" / "exact_five_big" / "decisions"
    rows = []
    for path in sorted(base.glob("*.json")):
        rec = _read(path)
        if not isinstance(rec, dict) or rec.get("status") != "frozen":
            continue
        day = rec.get("day")
        legs = [_leg_from((leg or {}).get("fixture")) for leg in rec.get("legs") or []]
        category = DAILY if website_routing.shows(website_routing.V56_BIG, day or "") else RESEARCH
        rows.append(_row(root, path, series=website_routing.V56_BIG, method=website_routing.five_label(day, rec),
                         version=rec.get("version"), category=category, day=day, legs=legs,
                         lines=lines_of(rec.get("lines")), predicted_at=rec.get("issued"),
                         cutoff=rec.get("cutoff"), ten=False, flags=_flags(rec),
                         coverage5=rec.get("coverage"), rec=rec, integrity_scheme="v47"))
    return rows


def _first_second(rec):
    return [_leg_from(rec.get("first")), _leg_from(rec.get("second"))]


def _arms(rec, spec):
    """(arm name, stored line list) pairs from a spec: "a.b" paths or "dict:path[.sub]"."""
    out = []
    for name, where in spec:
        if where.startswith("dict:"):
            path, _, sub = where[5:].partition("|")
            for key, value in (_get(rec, path) or {}).items():
                items = _get(value, sub) if sub else value
                if isinstance(items, list):
                    out.append((f"{name}{key}", items))
        else:
            items = _get(rec, where)
            if isinstance(items, list):
                out.append((name, items))
    return out


# folder, glob, series prefix, method prefix, leg spec, arms spec, predicted-at keys
EARLIER = (
    ("v10_prospective/doubles", "*.json", "v8_auto", "V8 automatic", "first_second",
     (("", "five_doubles"),), ("captured_at_utc",)),
    ("v10_prospective/robust_doubles", "*.json", "v14_robust", "V14 robust", "first_second",
     (("", "five_doubles"),), ("captured_at_utc",)),
    ("v21_prospective/pairs", "*.json", "v21", "V21 ", "first_second",
     (("", "dict:methods|doubles"),), ("captured_at_utc",)),
    ("v22_prospective/pairs", "*.json", "v22", "V22 ", "first_second",
     (("", "dict:doubles"),), ("captured_at_utc",)),
    ("v23_prospective/pairs", "*.json", "v23", "V23 ", "first_second",
     (("", "dict:doubles"),), ("captured_at_utc",)),
    ("v25_anchored_challenger/sets", "*.json", "v25_anchored", "V25 anchored ", "keys:original_selected_fixture_keys",
     (("anchored", "five_anchored_v25"), ("original V25 robust", "original_v25_robust_five"),
      ("original V8 optimal", "original_v8_optimal_five")), ("frozen_at_utc",)),
    ("v26_temporal_calibration/sets", "*.json", "v26", "V26 ", "first_second",
     (("calibrated", "calibrated_five"), ("original V25 robust", "original_v25_robust_five"),
      ("original V8", "original_v8_five")), ("selected_at_utc",)),
    ("v27_pair_selection/decisions", "*.json", "v27", "V27 ", "keys:selected_pair.fixture_keys",
     (("robust", "selected_pair.five_robust"), ("V8 optimal", "selected_pair.five_v8_optimal")),
     ("v27_decision_at_utc",)),
    ("v28_independent_pair_trial/decisions", "*.json", "v28", "V28 ", "keys:quality_selection.fixture_keys",
     (("quality selection", "quality_selection.five_original_v25_robust_scores"),),
     ("actually_issued_at_utc", "policy_cutoff_utc")),
    ("v28_independent_pair_trial/decisions", "*.json", "v28", "V28 ", "keys:robustness_control.fixture_keys",
     (("robustness control", "robustness_control.five_original_v25_robust_scores"),),
     ("actually_issued_at_utc", "policy_cutoff_utc")),
    ("v29_pair_sensitivity/decisions", "*.json", "v29", "V29 ", "keys:alternative.fixture_keys",
     (("distinct pair", "alternative.five_original_v25_robust_scores"),), ("v29_issued_at_utc",)),
    ("v35_continuous_challengers/sets", "*.json", "v35", "V35 ", "keys:original_selected_fixture_keys",
     (("", "dict:policies|five_joint_scores"),), ("frozen_at_utc",)),
    ("v36_prospective_challengers/sets", "*.json", "v36", "V36 ", "keys:original_selected_fixture_keys",
     (("", "dict:policies|five_joint_scores"),), ("frozen_at_utc",)),
    ("v38_prospective_challengers/sets", "*.json", "v38", "V38 ", "keys:original_selected_fixture_keys",
     (("", "dict:policies|five_joint_scores"),), ("frozen_at_utc",)),
    ("v39_prospective_challengers/sets", "*.json", "v39", "V39 ", "keys:original_selected_fixture_keys",
     (("", "dict:policies|five_joint_scores"),), ("frozen_at_utc",)),
    ("v42_research/trials", "*.json", "v42", "V42 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("professional_double_shadow/sets", "*.json", "professional", "Professional optimizer", "pro",
     (("", "selection.choices"),), ("predicted_at_utc",)),
    ("pro_analyst_shadow/sets", "*.json", "v25_analyst", "V25 analyst ", "first_second",
     (("robust five", "five_doubles"), ("baseline five", "baseline_five")), ("selected_at_utc",)),
    ("v15_ai_double", "*/*.json", "v15", "V15 ", "first_second",
     (("AI assisted", "five_doubles"), ("baseline V8", "baseline_five_doubles")), ("captured_at_utc",)),
    ("v19_intelligence", "*/*.json", "v19", "V19 market", "first_second",
     (("", "five_doubles"),), ("captured_at_utc",)),
    ("v40_poisson_xg_ablation/trials", "*.json", "v40", "V40 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v40_poisson_xg_ablation_v2/trials", "*.json", "v40_v2", "V40 v2 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v41_unified_ensemble/trials", "*.json", "v41", "V41 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v41_unified_ensemble_v2/trials", "*.json", "v41_v2", "V41 v2 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v42_research_v2/trials", "*.json", "v42_v2", "V42 v2 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v42_late_research/trials", "*.json", "v42_late", "V42 late ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v42_late_research_v2/trials", "*.json", "v42_late_v2", "V42 late v2 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v43_prospective/trials", "*.json", "v43", "V43 ", "pairhash:original_pair_sha256",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v43_prospective_v2/trials", "*.json", "v43_v2", "V43 v2 ", "pairhash:original_pair_sha256",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v44_ratings_prospective/trials", "*.json", "v44_ratings", "V44 ratings ", "pairhash:pair_sha256",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v44_fresh_history_study/trials", "*.json", "v44_fresh", "V44 fresh ", "pairhash:pair_sha256",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v44_fresh_history_study_v2/trials", "*.json", "v44_fresh_v2", "V44 v2 fresh ", "pairhash:pair_sha256",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("professional_paired_study/trials", "*.json", "pro_study1", "Professional study 1 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("professional_paired_study_v2/trials", "*.json", "pro_study2", "Professional study 2 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("professional_paired_study_v3/trials", "*.json", "pro_study3", "Professional study 3 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("professional_paired_study_v4/trials", "*.json", "pro_study4", "Professional study 4 ", "refs:source_forecast_refs",
     (("", "dict:arms|five_doubles"),), ("predicted_at_utc",)),
    ("v45_daily_selection/sets", "*.json", "v45_daily", "V45 daily", "fixtures",
     (("", "forecast.five_doubles"),), ("predicted_at_utc",)),
)


def _pair_index(root):
    """record_sha256 of frozen pair records -> their two legs (V43 / V44 point at pairs by hash)."""
    out = {}
    for path in sorted((Path(root) / "professional_double_shadow/sets").glob("*.json")):
        rec = _read(path)
        if isinstance(rec, dict) and rec.get("record_sha256"):
            out[rec["record_sha256"]] = [_leg_from(_get(rec, "selection.first_fixture")),
                                         _leg_from(_get(rec, "selection.second_fixture"))]
    return out


def _pretty(prefix, arm):
    arm = re.sub(r"\bv(\d)", r"V\1", arm.replace("_", " ")).strip()
    prefix = prefix.strip()
    return f"{prefix} · {arm}" if arm and prefix else (prefix or arm)


SKIPPED = []


def _earlier(root):
    rows = []
    by_hash = None
    SKIPPED.clear()
    for folder, pattern, series, method, leg_spec, arm_spec, when in EARLIER:
        for path in sorted((Path(root) / folder).glob(pattern)):
            rec = _read(path)
            if not isinstance(rec, dict):
                continue
            if leg_spec == "first_second":
                legs = _first_second(rec)
            elif leg_spec == "fixtures":
                legs = [_leg_from(f) for f in rec.get("fixtures") or []]
            elif leg_spec == "pro":
                legs = [_leg_from(_get(rec, "selection.first_fixture")), _leg_from(_get(rec, "selection.second_fixture"))]
            elif leg_spec.startswith("refs:"):
                refs = _get(rec, leg_spec[5:]) or {}
                legs = [_leg_from(refs.get("first")), _leg_from(refs.get("second"))]
            elif leg_spec.startswith("pairhash:"):
                by_hash = _pair_index(root) if by_hash is None else by_hash
                legs = by_hash.get(rec.get(leg_spec[9:])) or [None, None]
            else:
                legs = _legs_from_keys(rec, _get(rec, leg_spec[5:]))
            if None in legs or len(legs) != 2:
                abstained = re.search(r"abstain|no_eligible|insufficient|no_pick", json.dumps(
                    {k: rec.get(k) for k in ("decision", "absence_reason", "status", "policy")}), re.I)
                item = {"path": str(path.relative_to(root)), "series": series, "day": path.stem,
                                "reason": "no pick recorded (abstained)" if abstained or not _get(rec, leg_spec.partition(":")[2])
                                else "leg identity not stored in a readable form"}
                if item not in SKIPPED:
                    SKIPPED.append(item)
                continue
            predicted = next((rec[k] for k in when if rec.get(k)), None)
            day = rec.get("sydney_date") or rec.get("sydney_day") or rec.get("day") or path.stem
            for arm, items in _arms(rec, arm_spec):
                label = _pretty(method, arm)
                rows.append(_row(root, path, series=(series + ("_" + arm if arm else "")).replace(" ", "_"),
                                 method=label, version=rec.get("version") or rec.get("policy_id") or rec.get("policy"),
                                 category=RESEARCH, day=day, legs=legs, lines=lines_of(items),
                                 predicted_at=predicted, flags=_flags(rec), coverage5=_five_coverage(items), rec=rec,
                                 integrity_scheme="v47" if series == "v45_daily" else None,
                                 extra={"arm": arm or None, "family": series}))
    return rows


def _legacy(root):
    """Legacy V6 consecutive pairs and Smart Double: fixture ids and match names (weaker identity)."""
    rows = []
    for path in sorted((Path(root) / "prematch/double_pairs").glob("*.json")):
        rec = _read(path)
        if not isinstance(rec, dict):
            continue
        legs = []
        for side in ("first", "second"):
            home, away = _match_names(rec.get(f"{side}_match"))
            legs.append(_leg("API-Football", rec.get(f"{side}_fixture_id"), home, away,
                             kickoff=rec.get(f"{side}_kickoff_utc"), competition=rec.get("league"), weak="names_only"))
        days = sorted({_sydney_day(l["kickoff_utc"]) for l in legs if l["kickoff_utc"]})
        for arm in ("original", "balanced", "diversified"):
            if isinstance(rec.get(arm), list):
                rows.append(_row(root, path, series=f"legacy_v6_{arm}", method=f"Legacy V6 {arm}",
                                 version="legacy-consecutive", category=RESEARCH, day=days[0] if days else None,
                                 legs=legs, lines=lines_of(rec[arm]), predicted_at=rec.get("captured_at_utc"),
                                 coverage5=_five_coverage(rec[arm]), rec=rec,
                                 extra={"day_label": "/".join(d[8:] for d in days) if len(days) > 1 else None,
                                        "legacy": True}))
    for path in sorted((Path(root) / "prematch/smart_double_pairs").glob("*.json")):
        rec = _read(path)
        if not isinstance(rec, dict):
            continue
        legs = []
        for side in ("first", "second"):
            home, away = _match_names(rec.get(f"{side}_match"))
            legs.append(_leg("API-Football", rec.get(f"{side}_fixture_id"), home, away,
                             kickoff=rec.get(f"{side}_kickoff_utc"), weak="names_only"))
        rows.append(_row(root, path, series="smart_double", method="Smart Double", version="smart-v1",
                         category=RESEARCH, day=_sydney_day(legs[0]["kickoff_utc"]), legs=legs,
                         lines=lines_of(rec.get("five_doubles")), predicted_at=rec.get("captured_at_utc"),
                         coverage5=rec.get("estimated_coverage"), rec=rec, extra={"legacy": True}))
    return rows


def _revisions(root):
    """V7 rescored doubles: the FIRST qualifying pre-kickoff update of each pair only."""
    first = {}
    folder = Path(root) / "prematch/double_rescores"
    for path in sorted(folder.glob("revisions/*.json")) + sorted(folder.glob("daily_revisions/*/*.json")):
        rec = _read(path)
        if not isinstance(rec, dict) or rec.get("mode") != "upcoming":
            continue
        kickoffs = [_utc(rec.get("first_kickoff_utc")), _utc(rec.get("second_kickoff_utc"))]
        at = _utc(rec.get("rescored_at_utc"))
        if None in kickoffs or at is None or not at < min(kickoffs):
            continue
        key = (str(rec.get("first_fixture_id")), str(rec.get("second_fixture_id")))
        if key not in first or at < first[key][0]:
            first[key] = (at, path, rec)
    rows = []
    for at, path, rec in first.values():
        legs = []
        for side in ("first", "second"):
            home, away = _match_names(rec.get(f"{side}_match"))
            legs.append(_leg(rec.get(f"{side}_provider"), rec.get(f"{side}_fixture_id"), home, away,
                             kickoff=rec.get(f"{side}_kickoff_utc"), weak="names_only"))
        days = sorted({_sydney_day(l["kickoff_utc"]) for l in legs if l["kickoff_utc"]})
        rows.append(_row(root, path, series="v7_revision", method="V7 revision (first pre-kickoff update)",
                         version="reference-informed-v7", category=REVISION, day=days[0] if days else None, legs=legs,
                         lines=lines_of(rec.get("updated_five_doubles")), predicted_at=at,
                         flags={"excluded_from_original_accuracy": rec.get("excluded_from_original_accuracy")},
                         coverage5=rec.get("estimated_coverage"), rec=rec,
                         extra={"source": rec.get("source"),
                                "day_label": "/".join(d[8:] for d in days) if len(days) > 1 else None}))
    return sorted(rows, key=lambda r: (r["day"] or "", r["path"]))


def _unselected(root):
    """Eligible V28 candidate pairs that were not chosen (V25 robust five each)."""
    rows = []
    for path in sorted((Path(root) / "v28_independent_pair_trial/decisions").glob("*.json")):
        rec = _read(path)
        if not isinstance(rec, dict):
            continue
        chosen = {pair_key(_legs_from_keys(rec, _get(rec, k + ".fixture_keys")))
                  for k in ("quality_selection", "robustness_control")}
        for cand in rec.get("candidate_catalog") or []:
            legs = _legs_from_keys(rec, cand.get("fixture_keys"))
            if len(legs) != 2 or pair_key(legs) in chosen:
                continue
            rows.append(_row(root, path, series="v28_candidate", method="V28 unselected candidate",
                             version=rec.get("version"), category=UNSELECTED, day=rec.get("sydney_day"),
                             legs=legs, lines=lines_of(cand.get("five_original_v25_robust_scores")),
                             predicted_at=rec.get("actually_issued_at_utc"), rec=None))
    return rows


def _retrospective(root):
    """Re-checks made after the matches: shown apart, never in a published rate."""
    rc = _read(Path(root) / "v47_pro_five/v51/recheck.json") or {}
    rows = []
    for group in ("own_double", "pairs"):
        for item in rc.get(group) or []:
            rows.append({"series": "v51_recheck", "method": "V51 re-check after the match", "version": None,
                         "category": RETRO, "day": item.get("day"), "teams": item.get("teams") or [],
                         "finals": item.get("actual") or [], "lines": lines_of(item.get("v51_five")),
                         "five_hit": item.get("five_hit", item.get("v51_five_hit")),
                         "ten_hit": item.get("ten_hit", item.get("v51_ten_hit")),
                         "path": "data/v47_pro_five/v51/recheck.json", "replay": True})
    return rows


# ------------------------------------------------------------------ validation & settlement

def _fill_identity(leg, row):
    """Older legs without team ids: take ids from the stored final only when the names agree."""
    if leg.get("home_team_id") and leg.get("away_team_id"):
        if isinstance(row, dict) and (not leg.get("home_team") or not leg.get("away_team")) and \
                (str(row.get("home_team_id")), str(row.get("away_team_id"))) == (leg["home_team_id"], leg["away_team_id"]):
            leg = dict(leg, home_team=leg.get("home_team") or row.get("home_team"),
                       away_team=leg.get("away_team") or row.get("away_team"))
        return leg, None
    if not isinstance(row, dict):
        return leg, "weak_identity_unresolved"
    names_ok = (not leg.get("home_team") or _name(leg["home_team"]) == _name(row.get("home_team"))) and \
               (not leg.get("away_team") or _name(leg["away_team"]) == _name(row.get("away_team")))
    if not names_ok:
        return leg, "identity_conflict"
    filled = dict(leg, home_team_id=str(row.get("home_team_id")), away_team_id=str(row.get("away_team_id")),
                  home_team=leg.get("home_team") or row.get("home_team"),
                  away_team=leg.get("away_team") or row.get("away_team"),
                  kickoff_utc=leg.get("kickoff_utc") or _iso(row.get("kickoff_utc")))
    return filled, "weak_identity"


def _v51_v4(row):
    """V51 v4 and later (and every V52 record) apply the shared decision cutoff strictly."""
    if str(row.get("version") or "").startswith("v52-"):
        return True
    found = re.search(r"v51-full-evidence-v(\d+)", str(row.get("version") or ""))
    return bool(found) and int(found.group(1)) >= 4


def validate(row):
    """{"errors": [...], "warnings": [...]}: errors quarantine the row, warnings stay visible."""
    errors, warnings = [], []
    legs, lines = row.get("legs") or [], row.get("lines") or []
    if len(legs) != 2 or any(not l or not l.get("fixture_id") for l in legs):
        errors.append("not_two_fixtures")
    elif legs[0]["fixture_id"] == legs[1]["fixture_id"] and legs[0]["provider"] == legs[1]["provider"]:
        errors.append("same_fixture_twice")
    five = lines[:5]
    if len(five) != 5 or any(a is None or b is None or not SCORE.match(a) or not SCORE.match(b) for a, b in five):
        errors.append("not_five_valid_lines")
    elif len({tuple(x) for x in five}) != 5:
        errors.append("duplicate_lines")
    if row.get("ten") and (len(lines) < 10 or len({tuple(x) for x in lines[:10]}) != 10):
        warnings.append("ten_line_set_incomplete")
    predicted = _utc(row.get("predicted_at"))
    kickoffs = [_utc(l.get("kickoff_utc")) for l in legs if l]
    if predicted is None:
        errors.append("no_prediction_time")
    elif kickoffs and None not in kickoffs and not predicted < min(kickoffs):
        errors.append("not_pre_kickoff")
    if row.get("integrity") == "mismatch":
        errors.append("record_integrity")
    elif row.get("integrity") == "unverified":
        warnings.append("hash_scheme_unverified")
    if row.get("path", "").endswith(".json") and row.get("day") and \
            re.fullmatch(r"\d{4}-\d{2}-\d{2}", Path(row["path"]).stem) and Path(row["path"]).stem != row["day"]:
        warnings.append("file_day_differs")
    cutoff = _utc(row.get("cutoff")) or predicted
    if cutoff is not None:
        for leg in legs:
            prov = (leg or {}).get("provenance") or {}
            for key in ("prices_observed_utc", "forecast_captured_at_utc"):
                seen = _utc(prov.get(key))
                if seen is not None and seen > cutoff:
                    if row.get("series") in (website_routing.V51_BIG, "v51_world", website_routing.V52_BIG,
                                             "v52_world") and _v51_v4(row):
                        errors.append("late_evidence")
                    else:
                        warnings.append("legacy_exception:late_evidence")
    if any((l or {}).get("weak") for l in legs):
        warnings.append("legacy_identity:" + ",".join(sorted({l["weak"] for l in legs if l and l.get("weak")})))
    return {"errors": sorted(set(errors)), "warnings": sorted(set(warnings))}


def settle(root, row, results, now):
    """Pair status and five / ten hits from verified regulation finals (v51_settle rules)."""
    import v51_settle
    states, legs = [], []
    for leg in row["legs"]:
        key = (leg["provider"], leg["fixture_id"])
        if key in results.conflicts:
            states.append({"state": "quarantined", "score": None, "reason": results.conflicts[key]})
            legs.append(leg)
            continue
        result = results.get(key)
        leg, note = _fill_identity(leg, result)
        legs.append(leg)
        if note == "identity_conflict":
            states.append({"state": "quarantined", "score": None, "reason": "identity_conflict"})
            continue
        if note == "weak_identity_unresolved":
            states.append({"state": "pending", "score": None, "reason": "awaiting_result"})
            continue
        finals = {key: result} if isinstance(result, dict) else {}
        if isinstance(result, dict) and "provider" not in result:
            finals[key] = dict(result, provider=leg["provider"])
        state = v51_settle.leg_state(Path(root), leg, row["predicted_at"], finals, now)
        if state.get("reason") == "identity_mismatch":
            state = {"state": "quarantined", "score": None, "reason": "identity_conflict"}
        if note:
            state["identity"] = note
        states.append(state)
    if any(s["state"] == "quarantined" for s in states):
        status = "quarantined"
    elif any(s["state"] == "void" for s in states):
        status = "void"
    elif all(s["state"] == "verified" for s in states):
        status = "verified"
    else:
        status = "pending"
    scores = [s["score"] for s in states]
    out = {"status": status, "finals": scores, "leg_states": states,
           "five_hit": None, "five_rank": None, "ten_hit": None, "ten_rank": None}
    if status == "verified":
        lines = [tuple(x) for x in row["lines"]]
        rank = next((i for i, line in enumerate(lines, 1) if line == tuple(scores)), None)
        out["five_hit"] = rank is not None and rank <= 5
        out["five_rank"] = rank if out["five_hit"] else None
        if not out["five_hit"]:
            out["miss_reason"] = miss_reason(lines[:5], scores)
        if row.get("ten") and len(lines) >= 10:
            out["ten_hit"] = rank is not None and rank <= 10
            out["ten_rank"] = rank if out["ten_hit"] else None
    return out, legs


def miss_reason(five, finals):
    """Why five lines missed: which real leg scores never appeared, or the pairing was absent."""
    first = finals[0] in {a for a, _ in five}
    second = finals[1] in {b for _, b in five}
    if not first and not second:
        return "both_scores_missing"
    if not first:
        return "first_leg_score_missing"
    if not second:
        return "second_leg_score_missing"
    return "both_scores_present_not_on_one_line"


MISS_LABELS = {"both_scores_missing": "Neither real score was on any line",
               "first_leg_score_missing": "The first game's real score was on no line",
               "second_leg_score_missing": "The second game's real score was on no line",
               "both_scores_present_not_on_one_line": "Both real scores were picked, but never on the same line"}


def provenance(row):
    """What the record itself says about how it was made (nothing inferred)."""
    cutoff = _utc(row.get("cutoff")) or _utc(row.get("predicted_at"))
    legs = []
    for leg in row["legs"]:
        prov = (leg or {}).get("provenance") or {}
        seen = _utc(prov.get("prices_observed_utc"))
        legs.append({"model": prov.get("model_key") or prov.get("model_version"),
                     "fallback": prov.get("model_key") == "market_only" or None,
                     "bookmakers": prov.get("bookmaker_count"), "forecast_id": prov.get("forecast_id"),
                     "input_digest": prov.get("input_digest"),
                     "evidence_age_minutes": round((cutoff - seen).total_seconds() / 60, 1)
                     if cutoff and seen else None})
    weights = row.get("weights") or {}
    flags = row.get("original_flags") or {}
    return {"model_version": row.get("version"), "selector": flags.get("mode") or flags.get("locked_by"),
            "training_through": weights.get("fitted_through_day"), "weights_sha256": weights.get("file_sha256"),
            "fitted_weights": {k: v for k, v in (weights.get("params") or {}).items() if v} or None,
            "code_hash": "not recorded in the frozen record", "legs": legs}


# ------------------------------------------------------------------ assembling

def _role(row, switch):
    series, day = row["series"], row.get("day") or ""
    if row["category"] == RETRO:
        return "replay"
    if row["category"] == PRIVATE:
        return "private"
    if series in (website_routing.V48_DAILY, website_routing.V51_BIG, website_routing.V52_BIG,
                  website_routing.V56_BIG):
        return "website_daily" if website_routing.shows(series, day, switch) else (
            "research" if series == website_routing.V56_BIG else "earlier_daily_series")
    if series == "v50_strong":
        return "comparison"
    return "research"


ROLE_LABELS = {"website_daily": "Website daily pick", "earlier_daily_series": "Earlier daily series (not shown that day)",
               "comparison": "Comparison", "research": "Research", "private": "Private manual pick",
               "replay": "Re-checked after the match (not counted)"}

_CACHE = {}


def _fingerprint(root):
    parts = []
    for folder in ("v47_pro_five", "v47_pro_five/results", "v47_pro_five/v51_sets", "v47_pro_five/v52_sets",
                   "zz_agents/exact_five/decisions", "zz_agents/exact_five_big/decisions",
                   "v47_pro_five/pair_sets", "v47_pro_five/result_receipts", "v47_pro_five/result_corrections",
                   "v47_pro_five/void", "v10_prospective", "prematch", "prospective_ledger/settlements"):
        try:
            parts.append((folder, (Path(root) / folder).stat().st_mtime_ns))
        except OSError:
            parts.append((folder, None))
    return tuple(parts)


def collect(root, now=None, *, include=("v47", "earlier", "legacy", "revisions", "unselected")):
    """Every row, validated and settled at ``now``. Never writes anything."""
    root = Path(root)
    now = _utc(now) or datetime.now(timezone.utc)
    switch = website_routing.switch_day()
    rows = []
    if "v47" in include:
        rows += _v47_family(root)
        rows += _v56(root)
    if "earlier" in include:
        rows += _earlier(root)
    if "legacy" in include:
        rows += _legacy(root)
    if "revisions" in include:
        rows += _revisions(root)
    if "unselected" in include:
        rows += _unselected(root)
    results = Results(root)
    for row in rows:
        row["pair_key"] = pair_key(row["legs"]) if all(row["legs"]) else None
        row["validation"] = validate(row)
        if row["validation"]["errors"]:
            row["settlement"] = {"status": "quarantined", "finals": [None, None], "leg_states": [],
                                 "five_hit": None, "five_rank": None, "ten_hit": None, "ten_rank": None,
                                 "reason": row["validation"]["errors"]}
        else:
            row["settlement"], row["legs"] = settle(root, row, results, now)
        row["role"] = _role(row, switch)
        row["set_key"] = canonical_set(row["legs"], row["lines"]) if not row["validation"]["errors"] else None
        row["id"] = f"{row['series']}:{row.get('day')}:{row['path'].rsplit('/', 1)[-1]}"
    retro = _retrospective(root)
    for row in retro:
        row["role"] = "replay"
    return rows, retro, results


# ------------------------------------------------------------------ summaries

def tally(rows, field="five"):
    """Hits / settled with misses, pending, voids, quarantined, expected hits and a Wilson interval."""
    from five_double_accuracy import wilson
    settled = [r for r in rows if r["settlement"]["status"] == "verified" and r["settlement"][field + "_hit"] is not None]
    hits = sum(r["settlement"][field + "_hit"] for r in settled)
    cov = [r.get("coverage5" if field == "five" else "coverage10") for r in settled]
    days = sorted({r.get("day") for r in rows if r.get("day")})
    interval = wilson(hits, len(settled))
    return {"hits": hits, "settled": len(settled), "misses": len(settled) - hits,
            "pending": sum(r["settlement"]["status"] == "pending" for r in rows),
            "void": sum(r["settlement"]["status"] == "void" for r in rows),
            "quarantined": sum(r["settlement"]["status"] == "quarantined" for r in rows),
            "expected_hits": round(sum(c for c in cov if isinstance(c, (int, float))), 3) if cov and all(
                isinstance(c, (int, float)) for c in cov) else None,
            "interval_95": [round(100 * x, 1) for x in interval] if interval else None,
            "first_day": days[0] if days else None, "last_day": days[-1] if days else None}


def website_daily(root, rows, now=None, switch=None):
    """The website's daily exact five / ten, one row per Sydney day, from the date mapping."""
    import v51_settle
    switch = switch or website_routing.switch_day()
    by_day = {}
    for row in rows:
        if row["role"] == "website_daily":
            by_day[row["day"]] = row
    days = []
    for series, folder in ((website_routing.V51_BIG, None), (website_routing.V52_BIG, "v52_outcomes")):
        try:
            outcomes = v51_settle.outcomes(root, "big", folder=folder)
        except Exception:  # noqa: BLE001  the outcome folder is optional
            outcomes = {}
        for day, rec in outcomes.items():
            if day >= switch and day not in by_day and website_routing.shows(series, day, switch):
                days.append({"day": day, "series": series, "status": rec.get("status"), "row": None})
    # V56/V57 days (no fallback): a skipped day that passes the engine's own checks has no official
    # double; a skip record that fails them is listed as quarantined, never as a no-pick day.
    try:
        import v56_official
        checked = v56_official.rows(root, _utc(now) or datetime.now(timezone.utc))
    except Exception:  # noqa: BLE001  the decisions folder is optional
        checked = []
    for item in checked:
        day, rec = item["day"], item.get("record") or {}
        if day in by_day or rec.get("status") != "skipped" or not website_routing.shows(
                website_routing.V56_BIG, day, switch):
            continue
        status = "no_eligible_pair" if item["status"] == v56_official.SKIPPED else "quarantined"
        days.append({"day": day, "series": website_routing.V56_BIG, "status": status, "row": None})
    for day, row in by_day.items():
        days.append({"day": day, "series": row["series"], "status": row["settlement"]["status"], "row": row})
    return sorted(days, key=lambda d: d["day"])


def distinct_wins(rows, field="five"):
    """Winning rows grouped by canonical pair: distinct pairs, distinct sets, method appearances."""
    pairs = {}
    for row in rows:
        if row["settlement"].get(field + "_hit") is not True:
            continue
        item = pairs.setdefault(row["pair_key"], {"pair_key": row["pair_key"], "legs": row["legs"],
                                                  "finals": row["settlement"]["finals"], "days": set(),
                                                  "sets": set(), "appearances": []})
        item["days"].add(row.get("day"))
        if row.get("day_label"):
            item.setdefault("day_labels", set()).add(row["day_label"])
        item["sets"].add(row["set_key"])
        item["appearances"].append({"method": row["method"], "series": row["series"], "category": row["category"],
                                    "line": row["settlement"][field + "_rank"], "day": row.get("day"),
                                    "path": row["path"]})
    out = []
    for item in pairs.values():
        out.append({**item, "days": sorted(d for d in item["days"] if d), "distinct_sets": len(item["sets"]),
                    "sets": None, "day_labels": sorted(item.get("day_labels") or [])})
    return sorted(out, key=lambda x: (x["days"][-1] if x["days"] else "", x["pair_key"]), reverse=True)


def summary(rows, field="five", no_picks=()):
    """One line per method: hits / settled, misses, pending, voids, quarantined, no-pick days."""
    groups = {}
    for row in rows:
        groups.setdefault((row["category"], row["method"]), []).append(row)
    out = []
    for (c, m), rs in sorted(groups.items()):
        families = {r.get("family") or r["series"] for r in rs}
        skipped = sorted({x["day"] for x in no_picks if x["series"] in families})
        out.append({"category": c, "method": m, "series": sorted({r["series"] for r in rs}),
                    "version": sorted({str(r.get("version")) for r in rs if r.get("version")}),
                    **tally(rs, field), "no_pick": len(skipped)})
    return out


def counts(rows, field="five"):
    wins = [r for r in rows if r["settlement"].get(field + "_hit") is True]
    return {"distinct_pairs": len({r["pair_key"] for r in wins}),
            "distinct_sets": len({(r["pair_key"], r["set_key"]) for r in wins}),
            "method_appearances": len(wins)}


# ------------------------------------------------------------------ website view & CSV

def _compact_row(row):
    """Small row for long research lists: enough to see the lines, finals and result."""
    s = row["settlement"]
    return {"id": row["id"], "method": row["method"], "category": row["category"], "role": row["role"],
            "day": row.get("day"), "day_label": row.get("day_label") or row.get("day"),
            "teams": [f"{l.get('home_team') or '?'} v {l.get('away_team') or '?'}" for l in row["legs"]],
            "lines": [f"{a} & {b}" for a, b in row["lines"][:10 if row["ten"] else 5]], "finals": s["finals"],
            "status": s["status"], "five_hit": s["five_hit"], "five_rank": s["five_rank"], "ten_hit": s["ten_hit"],
            "ten_rank": s["ten_rank"], "coverage5": _pct(row.get("coverage5")), "path": row["path"],
            "miss_reason": s.get("miss_reason"), "compact": True}


TABLE_COLUMNS = ("method", "pair", "day", "lines", "status", "five_rank", "ten_rank", "coverage5", "path",
                 "category", "five_hit", "ten_hit", "miss_reason", "role")


def table(rows):
    """Many rows in a small shape: repeated methods, pairs, line sets and paths are stored once."""
    index = {"method": {}, "pair": {}, "lines": {}, "path": {}}
    lookups = {"method": [], "pair": [], "lines": [], "path": []}

    def ref(kind, key, value):
        if key not in index[kind]:
            index[kind][key] = len(lookups[kind])
            lookups[kind].append(value)
        return index[kind][key]

    out = []
    for r in sorted(rows, key=lambda r: (r.get("day") or "", r["method"]), reverse=True):
        c = _compact_row(r)
        out.append([ref("method", c["method"], c["method"]),
                    ref("pair", (tuple(c["teams"]), tuple(map(str, c["finals"]))), [c["teams"], c["finals"]]),
                    c["day_label"], ref("lines", tuple(c["lines"]), c["lines"]), c["status"], c["five_rank"],
                    c["ten_rank"], c["coverage5"], ref("path", c["path"], c["path"]), c["category"],
                    c["five_hit"], c["ten_hit"], c["miss_reason"], c["role"]])
    return {"columns": TABLE_COLUMNS, "rows": out, "methods": lookups["method"], "pairs": lookups["pair"],
            "lines": lookups["lines"], "paths": lookups["path"]}


def _public_row(row):
    s = row["settlement"]
    return {"id": row["id"], "series": row["series"], "method": row["method"], "version": row.get("version"),
            "category": row["category"], "role": row["role"], "day": row.get("day"),
            "day_label": row.get("day_label") or row.get("day"),
            "teams": [f"{l.get('home_team') or '?'} v {l.get('away_team') or '?'}" for l in row["legs"]],
            "fixture_ids": [l.get("fixture_id") for l in row["legs"]],
            "kickoffs": [l.get("kickoff_utc") for l in row["legs"]],
            "lines": [f"{a} & {b}" for a, b in row["lines"][:10]], "ten": row["ten"],
            "finals": s["finals"], "status": s["status"], "five_hit": s["five_hit"], "five_rank": s["five_rank"],
            "ten_hit": s["ten_hit"], "ten_rank": s["ten_rank"], "coverage5": _pct(row.get("coverage5")),
            "coverage10": _pct(row.get("coverage10")),
            "reasons": [x.get("reason") for x in s.get("leg_states") or [] if x.get("reason")] or s.get("reason"),
            "warnings": row["validation"]["warnings"], "errors": row["validation"]["errors"],
            "original_flags": row["original_flags"], "predicted_at": row.get("predicted_at"),
            "provenance": provenance(row), "miss_reason": MISS_LABELS.get(s.get("miss_reason")),
            "path": row["path"], "source": GITHUB_BLOB + "data/" + row["path"]}


def _pct(value):
    return round(100 * float(value), 2) if isinstance(value, (int, float)) else None


def build(root, now=None):
    """Everything the archive pages need (no private manual sets in the published summaries)."""
    root = Path(root)
    key = (str(root.resolve()), _fingerprint(root), (_utc(now) or datetime.now(timezone.utc)).strftime("%Y%m%d%H"))
    if key in _CACHE:
        return _CACHE[key]
    rows, retro, results = collect(root, now)
    daily_rows = [r for r in rows if r["role"] == "website_daily"]
    published = [r for r in rows if r["category"] != PRIVATE]
    core = [r for r in rows if r["category"] in (DAILY, RESEARCH)]
    revisions = [r for r in rows if r["category"] == REVISION]
    daily = website_daily(root, rows, now)
    out = {
        "checked_at": (_utc(now) or datetime.now(timezone.utc)).isoformat(),
        "switch_day": website_routing.switch_day(),
        "website": {"five": tally(daily_rows, "five"), "ten": tally([r for r in daily_rows if r["ten"]], "ten"),
                    "days": [{"day": d["day"], "series": website_routing.LABELS.get(d["series"], d["series"]),
                              "status": d["status"], "row": _public_row(d["row"]) if d["row"] else None}
                             for d in daily]},
        "counts": {"original_and_research": counts(core, "five"),
                   "with_first_revision": counts(core + revisions, "five"),
                   "ten": counts(core, "ten")},
        "wins": [{**w, "legs": [{k: l.get(k) for k in ("fixture_id", "home_team", "away_team", "kickoff_utc")}
                                for l in w["legs"]]} for w in distinct_wins(core + revisions, "five")],
        "methods": summary(published, "five", [x for x in SKIPPED if x["reason"].startswith("no pick")]),
        "methods_ten": summary([r for r in published if r["ten"]], "ten"),
        "rows": [_public_row(r) for r in sorted(rows, key=lambda r: (r.get("day") or "", r["method"]), reverse=True)
                 if r["category"] in (DAILY, PRIVATE) or r["settlement"]["five_hit"] or r["settlement"]["ten_hit"]],
        "table": table([r for r in rows if r["category"] in (RESEARCH, REVISION)
                        and not (r["settlement"]["five_hit"] or r["settlement"]["ten_hit"])]),
        "unselected": tally([r for r in rows if r["category"] == UNSELECTED], "five"),
        "retrospective": retro,
        "quarantine": [_public_row(r) for r in rows if r["settlement"]["status"] == "quarantined"],
        "result_conflicts": len(results.conflicts),
        "not_rebuilt": list(SKIPPED),
        "categories": CATEGORY_LABELS, "roles": ROLE_LABELS, "miss_labels": MISS_LABELS,
        "source_base": GITHUB_BLOB + "data/",
    }
    _CACHE.clear()
    _CACHE[key] = out
    return out


CSV_FIELDS = ("day", "category", "role", "method", "version", "teams", "fixture_ids", "lines", "finals",
              "status", "five_hit", "five_rank", "ten_hit", "ten_rank", "coverage5", "coverage10", "warnings",
              "errors", "predicted_at", "published_at", "source")


def to_csv(rows, *, include_private=False):
    """CSV text, one line per frozen set, with a link to its source file. Private manual
    picks are left out unless asked for."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_FIELDS)
    for row in rows:
        if row.get("category") == PRIVATE and not include_private:
            continue
        values = []
        for field in CSV_FIELDS:
            value = row.get(field)
            values.append(" | ".join(map(str, value)) if isinstance(value, list) else ("" if value is None else value))
        writer.writerow(values)
    return buffer.getvalue()


def git_first_seen(repo, root="data"):
    """First commit time of each file under ``root`` in the available git history.

    Returns {} for a shallow clone, where the earliest visible commit is not the
    real publication time."""
    import subprocess
    repo = Path(repo)
    try:
        shallow = subprocess.run(["git", "-C", str(repo), "rev-parse", "--is-shallow-repository"],
                                 capture_output=True, text=True, check=True).stdout.strip()
        if shallow == "true":
            return {}
        out = subprocess.run(["git", "-C", str(repo), "log", "--reverse", "--diff-filter=A", "--name-only",
                              "--format=@%cI", "--", root], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    seen, when = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            when = line[1:]
        elif line.strip():
            seen.setdefault(line.strip()[len(root) + 1:], when)
    return seen


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default="data")
    parser.add_argument("--csv", help="write every frozen set to this CSV file")
    parser.add_argument("--include-private", action="store_true")
    parser.add_argument("--git-times", action="store_true",
                        help="add each file's first commit time (needs full git history)")
    args = parser.parse_args(argv)
    rows, _, _ = collect(args.root)
    public = [_public_row(r) for r in rows]
    if args.git_times:
        first = git_first_seen(Path(args.root).resolve().parent, Path(args.root).name)
        for row in public:
            row["published_at"] = first.get(row["path"]) or "unavailable"
    if args.csv:
        Path(args.csv).write_text(to_csv(public, include_private=args.include_private), encoding="utf-8")
    view = build(args.root)
    print(json.dumps({"website": {k: view["website"][k] for k in ("five", "ten")}, "counts": view["counts"],
                      "rows": len(rows)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
