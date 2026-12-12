"""V52.1 research data: every settled game with the evidence available one hour before kickoff.

Each game carries what every model needs, all as of its own cutoff (kickoff - 60 minutes,
``v51_research.LOCK_BEFORE``): the bookmaker exact-score probabilities (plain, V47-calibrated
and V51's market base), V51's evidence components and features (so V51's pooled grid can
be rebuilt with the weights fitted on earlier days), the team-history games played before
kickoff (``v51_sources.evidence``: a result counts only once it was received, so nothing
from after the cutoff enters), injuries, player shares and line-up information.

Nothing here makes a prediction or changes a record. The research job builds this in a
few minutes; ``--cache`` keeps a local pickle for repeated runs.
"""
import argparse
from datetime import timedelta
import pickle
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v49_dc_challenger as C
import v51_full_evidence as F
import v51_model as M
import v51_research as R
import v51_sources as S

HISTORY_DAYS = 760          # team-history window kept per game (two seasons and a bit)


def _games(ev, kickoff):
    """Unique finished games before kickoff as tuples (fid, kickoff, home, away, hg, ag, league, age_days)."""
    out, seen = [], set()
    ko = V.utc(kickoff)
    for g in ev.get("games") or ():
        fid = str(g.get("fixture_id"))
        if fid in seen:
            continue
        try:
            t = V.utc(g["kickoff_utc"])
            hg, ag = int(g["hg"]), int(g["ag"])
        except (KeyError, TypeError, ValueError, *V.BAD):
            continue
        age = (ko - t).total_seconds() / 86400.0
        if not 0 < age <= HISTORY_DAYS or hg < 0 or ag < 0:
            continue
        seen.add(fid)
        out.append((fid, t.isoformat(), str(g["home_id"]), str(g["away_id"]), hg, ag, g.get("league_id"), age))
    out.sort(key=lambda x: x[1])
    return out


def build(root=None, *, rows=None, half_life=None):
    root = Path(root or V.ROOT)
    rows = rows if rows is not None else R.settled(root)
    rows = sorted(rows, key=lambda r: (r["day"], r["kickoff_utc"], str(r["fixture_id"])))
    half_life = half_life or F.load_weights(root)["half_life"]
    out, seen = [], set()
    for r in rows:
        if r["fixture_id"] in seen:
            continue
        seen.add(r["fixture_id"])
        kickoff = V.utc(r["kickoff_utc"])
        cutoff = kickoff - R.LOCK_BEFORE
        fixture = R._fixture(r)
        try:
            base = M.to_matrix(C.smooth(r["probs"]))
        except Exception:  # noqa: BLE001
            continue
        item = {"fixture_id": str(r["fixture_id"]), "day": r["day"], "kickoff_utc": kickoff.isoformat(),
                "league_id": r.get("league_id"), "big": bool(r.get("big")), "n_books": int(r.get("n_books") or 0),
                "actual": tuple(int(x) for x in r["actual"]), "home_id": str(r["teams"][0]),
                "away_id": str(r["teams"][1]), "base": base, "probs": r["probs"],
                "plain": M.to_matrix(r["probs_plain"]) if r.get("probs_plain") else None,
                "comps": None, "feats": None, "games": [], "players": None, "injuries": None,
                "lineups_found": False, "formations": None}
        try:
            ev = S.evidence(root, fixture, cutoff, league_id=r.get("league_id"), backfilled=True)
        except Exception:  # noqa: BLE001  no evidence: market-only game
            out.append(item)
            continue
        item["games"] = _games(ev, kickoff)
        item["players"] = ev.get("players") if (ev.get("players") or {}).get("found") else None
        inj = ev.get("injuries") or {}
        item["injuries"] = {k: inj.get(k) for k in ("found", "home", "away", "home_missing", "away_missing")} \
            if inj.get("found") else None
        item["lineups_found"] = bool((ev.get("lineups") or {}).get("found"))
        item["formations"] = ev.get("formations")
        try:
            comps, _info = F.components(root, base, ev, fixture, cutoff, half_life)
            feats = F.feats_of(ev, fixture)
            if any(m is not None for m in comps.values()) or feats["has_injuries"] or feats["has_lineups"]:
                item["comps"], item["feats"] = comps, {k: v for k, v in feats.items() if k != "rest_detail"}
        except Exception:  # noqa: BLE001
            pass
        out.append(item)
    return out


def v51_fold_params(data):
    """V51's own weights for each day, fitted only on earlier days (``v51_replay.fold_params``)."""
    import v51_replay as RP
    rows = [{"fixture_id": g["fixture_id"], "day": g["day"], "market": g["base"], "comps": g["comps"],
             "feats": g["feats"], "actual": g["actual"], "big": g["big"], "league_id": g["league_id"],
             "core": g["comps"].get("history") is not None and g["comps"].get("venue") is not None}
            for g in data if g["comps"] is not None]
    days = sorted({g["day"] for g in data})
    fits, notes = RP.fold_params(rows, days)
    return fits["bugfix"], notes["bugfix"]


def v51_grid(game, params):
    if game["comps"] is None or not params:
        return game["base"]
    return M.combine(game["base"], game["comps"], params, game["feats"], params)


def load(cache=None, root=None):
    if cache and Path(cache).exists():
        return pickle.loads(Path(cache).read_bytes())
    data = build(root)
    if cache:
        Path(cache).write_bytes(pickle.dumps(data))
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=None)
    a = ap.parse_args()
    d = load(a.cache)
    print(len(d), "games;", sum(g["comps"] is not None for g in d), "with V51 evidence;",
          sum(bool(g["games"]) for g in d), "with team history")
