"""Single source of truth: which model is in production, which are challengers, and what each flag means.

Why this exists (audit, 12 Dec 2026)
====================================
From 12 Dec 2026 the website shows V51's exact five / ten double (owner's
decision of 11 Dec, ``website_routing``), yet every V51 record up to version v4
was written with ``"official": false`` and the V51 status said
``"official": false``. The flag was set when V51 was created as a side-by-side
challenger (10-11 Dec) and was never updated when the owner moved the website
to it. The website was right; the record flag was stale.

Frozen records are never rewritten, so the old flag stays in the old files. This
module states the meaning in one place, and V51 v5 records carry an explicit
``model_identity`` block and an ``official`` flag that agrees with the website.

Terms
=====
* **production**: the series the website shows as the day's double
  (``website_routing.daily_series``).
* **research_approved**: settled-game research has shown the model beats the
  market-only baseline on unseen days (both the paired test gain and the
  walk-forward daily gain have a 95% range above zero). Production by the
  owner's decision is NOT the same as research approval.
* **provisional**: a preview, not yet locked; it can still change.
* **official_frozen**: locked write-once before kickoff (hashed); never changed.
* **settlement**: verified, pending or void (``v51_settle``).
"""
from pathlib import Path
import json

import website_routing

PRODUCTION_DECISION = "owner, 11 Dec 2026: V51 for every prediction on the website from 12 Dec 2026"
SERIES_MODEL = {website_routing.V51_BIG: "V51 full evidence (big games)",
                website_routing.V48_DAILY: "V48 daily pair"}
CHALLENGERS = (
    {"id": "v51_world", "folder": "v51_world_sets", "role": "comparison",
     "note": "same V51 model on every priced league; tracked, never the website's double"},
    {"id": "v51_shadow_arms", "folder": "v51_late_sets, v51_shadow_outcomes", "role": "registered_shadow",
     "note": "pre-registered shadow tests, results sealed until their review date"},
    {"id": "v49", "folder": "v49_sets", "role": "earlier_challenger", "note": "kept for comparison"},
)


def is_production(universe, day):
    """True when a record of this universe and Sydney day is the website's daily double."""
    return universe == "big" and website_routing.shows(website_routing.V51_BIG, day)


def research_approval(root):
    """Whether settled-game research supports V51 over the market alone (read from research.json)."""
    path = Path(root) / "v47_pro_five" / "v51" / "research.json"
    try:
        test = (json.loads(path.read_text()) or {}).get("test") or {}
    except (OSError, ValueError):
        return {"approved": False, "reason": "no research record"}
    gain, walk = test.get("test_gain_vs_market") or {}, test.get("walk_forward") or {}
    low_gain, low_walk = gain.get("low_95"), walk.get("low_95")
    approved = isinstance(low_gain, (int, float)) and isinstance(low_walk, (int, float)) \
        and low_gain > 0 and low_walk > 0
    return {"approved": bool(approved),
            "test_gain_vs_market": {k: gain.get(k) for k in ("n", "mean", "low_95", "high_95")} if gain else None,
            "walk_forward_daily_gain": {k: walk.get(k) for k in ("days", "mean_daily_gain", "low_95", "high_95")}
            if walk else None,
            "reason": "both 95% ranges above zero" if approved else
                      "not shown to beat the market-only baseline on unseen days (95% ranges include zero)"}


def record_identity(universe, day, version):
    """The identity block written into a new V51 record."""
    production = is_production(universe, day)
    return {"production": production, "series": website_routing.V51_BIG if universe == "big" else "v51_" + universe,
            "role": "website_daily" if production else ("comparison" if universe == "world" else "challenger"),
            "prediction_version": version, "official_frozen": True, "provisional": False,
            "production_decision": PRODUCTION_DECISION if production else None,
            "note": "production is the owner's decision; research approval is reported separately"}


def identity(root, day, version):
    """Status block: the production model on ``day`` and what supports it."""
    series = website_routing.daily_series(day)
    return {"sydney_day": day, "production_series": series, "production_model": SERIES_MODEL.get(series, series),
            "production_version": version if series == website_routing.V51_BIG else None,
            "production_since": website_routing.switch_day(), "production_decision": PRODUCTION_DECISION,
            "research_approval": research_approval(root), "challengers": list(CHALLENGERS),
            "stored_flag_note": "V51 records before v5 say official=false: written when V51 was a challenger; "
                                "the website (website_routing) has shown V51 since 12 Dec 2026. Records are "
                                "never rewritten; v5 records carry model_identity."}
