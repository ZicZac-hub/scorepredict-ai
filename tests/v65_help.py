"""A V65 release in a temporary data folder, with V64 replaced by a fixed answer. No real picks and no network."""
import json

import numpy as np
import pytest

import v47_pro_five as V
import v64_model as M
import v65_adapters as adapters
import v65_double as v65

WEIGHTS = {"version": v65.WEIGHTS, "mode": "combined", "form": "linear", "weights": {"v63": .65, "v64": .35},
           "training": {"from_day": "2026-12-13", "through_day": "2026-12-27", "matches": 1275},
           "decision": {"tried": [{"form": "linear", "passes": True, "gain_on_v63": {"matches": 1039, "days": 9, "gain": .00088, "low": .00036, "high": .00163}}]}, "superiority_proven": False}


def put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def sealed(body):
    return {**body, "record_sha256": V.digest(body)}


def release(root, monkeypatch, day, *, weights=None, mode="official"):
    """Switch V65 on for ``day``. The registration itself is written by the worker, as in production."""
    monkeypatch.setattr(v65, "FIRST", day)
    monkeypatch.setitem(v65.RULES, "from_day", day)
    monkeypatch.delenv("V65_ENGINE", raising=False)
    put(root / "v65/switch.json", {"mode": mode, "approved_by_owner": "2026-12-28"})
    put(root / "v65/weights.json", sealed({**WEIGHTS, **(weights or {})}))
    return second(monkeypatch)


def second(monkeypatch, rates=(1.9, .8)):
    """V64's answer: a proper goal grid. ``state["why"]`` makes it fail, ``state["raise"]`` makes it break."""
    state = {"rates": rates, "why": None, "raise": None, "asked": [], "late": None}

    class History:
        matches = 1000

        def __init__(self, root, cutoff, settings):
            self.cutoff = cutoff

    def leg(root, fixture, cutoff, settings, past):
        state["asked"].append((str(fixture["fixture_id"]), cutoff, fixture.get("league_id")))
        if state["raise"]:
            raise state["raise"]
        if state["why"]:
            return None, state["why"]
        q = M.goal_grid(*state["rates"], {"size": 43.7, "rho": -.035})
        at = (state["late"] or cutoff).isoformat()
        return {"fixture": {k: fixture.get(k) for k in ("fixture_id", "home_team_id", "away_team_id", "home_team", "away_team", "kickoff_utc")},
                "grid": [[round(float(p), 12) for p in row] for row in q], "sources": {"scores": q, "market": q, "strength": None}, "goal_rates": {"market": list(state["rates"])},
                "team_matches": [40, 41], "prices": {"newest_update": at, "newest_receipt": at, "exact_books": ["alpha", "beta", "gamma"], "exact_sha256": "0"*64},
                "evidence": {"have": ["exact-score prices", "goal prices"], "missing": ["injury list"], "label": "low"}}, None
    monkeypatch.setattr(adapters.v64, "History", History)
    monkeypatch.setattr(adapters.v64, "leg", leg)
    monkeypatch.setattr(adapters.v64, "weights", lambda root: {"version": "v64-unofficial-1", "record_sha256": "f"*64})
    monkeypatch.setattr(adapters.v64_config, "switch", lambda root: ("shadow", {}))
    return state


def close(a, b, tol=1e-9):
    return np.allclose(np.asarray(a), np.asarray(b), rtol=0, atol=tol)


__all__ = ["adapters", "close", "put", "pytest", "release", "sealed", "second", "v65"]
