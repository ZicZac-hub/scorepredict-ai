"""Checks shared by every writer and reader of an official exact-five decision.

* ``fixture_problem``: does the newest fixture list still agree with this match?
* ``check_leg``: can one leg of a record be reproduced from the evidence stored with it?
* ``sources_problem``: are the accepted prices really the ones in the archive?
* ``record_once``: write-once with a verdict. A second, different winner is a conflict, never a replacement.
* ``state``: what a decision file really is. A file that exists is not yet a lock.

Read-only apart from ``record_once``. Prospective: records made before ``INPUTS_FILE`` was registered
keep the rules they were made under.
"""
from datetime import timedelta
import hashlib
from pathlib import Path
from statistics import median
import subprocess

import numpy as np

import v62_prices as prices
from zz_agent_tools import BIG_FIVE_DIR, DIR, read

VERSION = "v62-official-inputs-1"
INPUTS_FILE = "official_inputs_registration.json"
RULES = {"version": VERSION, "prices": prices.VERSION, "min_books": prices.MIN_BOOKS,
         "max_provider_minutes": 360, "max_receipt_minutes": 90, "max_gap": .25,
         "price_time_of_a_list": "its oldest price", "grid_inputs": "accepted lists only"}
MAX_GAP = .25
# Both grids are stored with six decimals, so equal ones differ by at most half a unit in the sixth.
# An adjusted grid is worked out again from the rounded base: its cells may move by a few such units.
ROUNDING, ADJUSTED_ROUNDING = 1e-6, 2e-5
MARKET_ROUNDING = 1e-9                              # the price grid is stored with twelve decimals
MOVED = timedelta(minutes=5)                       # the price rules' own kickoff tolerance
ACTIVE = (None, "NS", "TBD")
OFF = ("PST", "CANC", "ABD", "AWD", "WO")

# What a decision is. ``REQUESTED`` to ``WAITING_FOR_DATA`` come before a record exists.
REQUESTED, ELIGIBLE, WAITING_FOR_DATA, EXPIRED = "REQUESTED", "ELIGIBLE", "WAITING_FOR_DATA", "EXPIRED"
LOCALLY_SAVED, OFFICIALLY_LOCKED, SKIPPED = "LOCALLY_SAVED", "OFFICIALLY_LOCKED", "SKIPPED"
INVALID, CONFLICT = "INVALID", "CONFLICT"
LOCKED = (LOCALLY_SAVED, OFFICIALLY_LOCKED)


def _base():
    import v56_double
    return v56_double


def _utc(value):
    return _base().V.utc(value)


# ------------------------------------------------------------------ the fixture as it is now

def newest_rows(root):
    """{fixture id: (row, list receipt)} from the stored fixture lists. A match that moved to another
    date is in two of them: the list received last is the one that counts, not the later date."""
    out = {}
    for path in (Path(root) / "v47_pro_five" / "fixtures").glob("*.json"):
        rec = read(path) or {}
        try:
            at = _utc(rec["fetched_at_utc"])
        except (KeyError, *_base().BAD):
            continue
        for row in rec.get("fixtures") or []:
            fid = str(row.get("fixture_id"))
            if fid not in out or at > out[fid][1]:
                out[fid] = (row, at)
    return out


def fixture_problem(root, fixture, now, rows=None):
    """Why this match may no longer be picked, or None. An older forecast never outvotes the newest
    list. A match that is in no stored list (some small leagues) is only checked for a void record."""
    import v47_worldwide as W
    fid = str(fixture["fixture_id"])
    if W.is_void(root, fid, as_of=now, kickoff=fixture["kickoff_utc"]):
        return "the match is postponed or called off"
    row = (newest_rows(root) if rows is None else rows).get(fid)
    if row is None:
        return None
    row = row[0]
    if row.get("status") in OFF:
        return "the match is postponed or called off"
    if row.get("status") not in ACTIVE:
        return "the match has already started"
    if any(str(row.get(k)) != str(fixture.get(k)) for k in ("home_team_id", "away_team_id")):
        return "the fixture list names other teams for this match"
    if abs(_utc(row["kickoff_utc"]) - _utc(fixture["kickoff_utc"])) > MOVED:
        return "the kick-off has changed since the forecast"
    return None


# ------------------------------------------------------------------ registration of the input rules

def registration(folder, start=None):
    base, path = _base(), Path(folder) / INPUTS_FILE
    if start is not None:
        base.V._once(path, base.seal({**RULES, "started": start.isoformat()}))
    saved = read(path)
    if saved is None and not path.exists():
        return None
    if not base.slate.intact(saved) or any(saved.get(k) != v for k, v in RULES.items()):
        raise ValueError("The official input rules' registration failed validation")
    return saved


# ------------------------------------------------------------------ one leg, reproduced

def book_problem(books, cutoff):
    """The bookmaker rules on the lists named in a record. A list without a name is nobody's list."""
    market = _base().market
    keys = [market.book_key(b.get("bookmaker")) for b in books]
    if None in keys:
        return "a price list without a bookmaker"
    if len(set(keys)) != len(keys) or len(keys) < prices.MIN_BOOKS:
        return "fewer than three different bookmakers"
    for b in books:
        updated, seen = _utc(b["provider_update_utc"]), _utc(b["receipt_utc"])
        if not (cutoff - prices.PROVIDER_LIMIT <= updated <= seen <= cutoff and seen >= cutoff - prices.RECEIPT_LIMIT):
            return "a price list outside the time limits"
    return None


def disagreement(q, m):
    """Total variation between two win/draw/loss distributions, on a zero-to-one scale."""
    shape = _base().shape
    return .5*sum(abs(float(q[mask].sum()-m[mask].sum()))
                  for mask in (shape.H > shape.A, shape.H == shape.A, shape.H < shape.A))


def engine_problem(game):
    """A V58 match forecast must say so and replay from its own frozen inputs."""
    base = _base()
    trace = game.get("v58") or {}
    if game.get("prediction_engine") != "V58" or trace.get("engine") != "V58":
        return "the match forecast is not V58's"
    if _utc(trace["cutoff_utc"]) != _utc(game["cutoff_utc"]):
        return "the V58 trace belongs to another moment"
    if game.get("xg_totals"):
        return "the goal adjustment would be applied twice"
    stored = base.shape.grid(game["v52_grid"])
    if trace.get("adjusted") is True:
        q, _ = base.base_grid({"v52_grid": trace["base_grid"], "xg_totals": trace["xg_totals"]})
        if not np.allclose(q, stored, rtol=0, atol=ADJUSTED_ROUNDING):
            return "the V58 forecast does not replay"
    elif trace.get("xg_totals"):
        return "an unadjusted V58 forecast that carries an adjustment"
    elif "base_grid" in trace and not np.allclose(base.shape.grid(trace["base_grid"]), stored, rtol=0, atol=ROUNDING):
        # Until 26 Dec 2026 an unadjusted forecast was not compared with its own base at all.
        return "the V58 forecast differs from its unadjusted base"
    elif "base_grid" not in trace and game.get("support"):
        return "the V58 trace has no base grid"
    return None


def check_leg(leg, game, cutoff, weight=0.):
    """Why this leg cannot be reproduced from its own evidence, or None."""
    try:
        return _leg_problem(leg, game, cutoff, weight)
    except _base().BAD:
        return "incomplete or unreadable evidence"


def _leg_problem(leg, game, cutoff, weight):
    base = _base()
    shape = base.shape
    why = book_problem(leg["books"], cutoff) or engine_problem(game)
    if why:
        return why
    q, m = base.base_grid(game)[0], shape.grid(leg["market_grid"])
    gap = disagreement(q, m)
    if gap > MAX_GAP or abs(gap - float(leg["gap"])) > 1e-4:
        return "the model and the prices disagree too much, or the recorded gap is wrong"
    if type(leg["lineup"]) is not bool or leg["lineup"] != (leg["lineup_at"] is not None) or (
            leg["lineup"] and _utc(leg["lineup_at"]) > cutoff):
        return "a line-up that was not known at the lock"
    q = (1-weight)*q + weight*m
    if leg["player_adjustment"] is True:
        inputs = leg.get("player_inputs")
        if not leg["lineup"] or not inputs or inputs.get("lineup_source") != "api_football":
            return "a player adjustment without a confirmed line-up and its inputs"
        if "player_impact" in game["evidence"].get("sources_with_weight", []):
            return "a player adjustment on a forecast that already has one"
        q = base.tilt(q, inputs)
    elif leg["player_adjustment"] is not False or leg.get("player_inputs"):
        return "an unclear player adjustment"
    if not np.allclose(shape.grid(leg["grid"]), shape.grid(q), atol=1e-6):
        return "the score grid does not follow from the match forecast"
    age = median((cutoff - _utc(b["provider_update_utc"])).total_seconds()/60 for b in leg["books"])
    if abs(base.reliability(age, gap, leg["injury_feed"], leg["lineup"]) - float(leg["reliability"])) > 1e-3:
        return "the reliability figure does not follow from its inputs"
    return None


def sources_problem(root, leg, cutoff):
    """Why the accepted prices are not the archive's own, or None: every list the leg names must be there,
    price for price. For the writer and the audit; the website validates the record's content only."""
    ev = prices.recorded(root, leg["fixture"], cutoff, leg["books"])
    if not ev["ok"] or prices.digest(ev) != leg.get("prices_sha256"):
        return "the recorded prices differ from the price archive"
    base = _base()
    try:
        again = base.shape.grid(base.model.to_matrix(prices.consensus(ev)["probs"]))
        if not np.allclose(again, base.shape.grid(leg["market_grid"]), rtol=0, atol=MARKET_ROUNDING):
            return "the recorded price grid does not follow from the accepted prices"
    except base.BAD:
        return "the recorded price grid cannot be checked"
    return None


# ------------------------------------------------------------------ write once, and what a file really is

def same_winner(a, b):
    """The same matches in the same order with the same five lines."""
    try:
        return ([str(x["fixture"]["fixture_id"]) for x in a["legs"]] == [str(x["fixture"]["fixture_id"]) for x in b["legs"]]
                and a["lines"] == b["lines"] and a["version"] == b["version"] and a["day"] == b["day"])
    except _base().BAD:
        return False


def record_once(path, lock, valid):
    """"written", "same", "conflict" or "invalid". An existing file is read back, never replaced."""
    if _base().V._once(Path(path), lock):
        return "written" if valid(read(path)) else "invalid"
    saved = read(path)
    if not isinstance(saved, dict) or not valid(saved):
        return "invalid"
    return "same" if same_winner(saved, lock) else "conflict"


def path_of(root, day):
    return Path(root) / DIR / BIG_FIVE_DIR / "decisions" / (str(day) + ".json")


def published(path):
    """True when this exact file is in the checked-out commit, so it came from GitHub or was sent
    there. False when it was written here and not sent. None when git cannot say."""
    path = Path(path).resolve()
    try:
        kept = subprocess.run(["git", "rev-parse", "HEAD:./" + path.name], cwd=path.parent, capture_output=True, text=True, timeout=10)
        own = path.read_bytes()
    except (OSError, subprocess.SubprocessError):
        return None
    if kept.returncode:
        inside = subprocess.run(["git", "rev-parse", "HEAD"], cwd=path.parent, capture_output=True, timeout=10)
        return None if inside.returncode else False
    return kept.stdout.strip() == hashlib.sha1(b"blob %d\0" % len(own) + own).hexdigest()


def state(root, day, now):
    """{"state", "present", "reason"} of one day's decision file, or None without a file.

    Any file, whatever its state, blocks a new decision: a damaged or skipped one is kept for
    investigation and never silently replaced."""
    import v57_big_five as five
    path = path_of(root, day)
    if not path.exists():
        return None
    rec = read(path)
    try:
        ok = isinstance(rec, dict) and five.validate(root, rec, str(day), read(five.folder(root) / "registration.json"), now)
    except _base().BAD:
        ok = False
    if not ok:
        return {"state": INVALID, "present": True, "reason": "The saved decision failed its checks. It is kept and not replaced"}
    if rec["status"] == "skipped":
        return {"state": SKIPPED, "present": True, "reason": "The day was closed without a pick"}
    sent = published(path)
    return {"state": LOCALLY_SAVED if sent is False else OFFICIALLY_LOCKED, "present": True, "published": sent,
            "reason": "Decision recorded" + (", not sent to GitHub yet" if sent is False else "")}
