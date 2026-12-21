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
PRODUCTION_DECISION_V52 = ("owner, 13 Dec 2026 (Sydney): merge V52 and make it live; V52 predicts every game "
                           "locking from the deployment on, and the double and one-game pick from 14 Dec 2026")
PRODUCTION_DECISION_V56 = ("owner, 21 Dec 2026 (Sydney): make V56 primary with no fallback; the website's daily "
                           "exact five is the V56 five-line decision from 22 Dec 2026, and a day V56 skips has "
                           "no official double")
PRODUCTION_DECISION_V57 = ("owner, 21 Dec 2026 20:16 (Sydney): start predicting big leagues; the daily exact "
                           "five is V57's decision from 22 Dec 2026 - V56's five-line rules on Champions League, "
                           "Europa League, Conference League and top-five league matches only, no fallback")
SERIES_MODEL = {website_routing.V56_BIG: "V57 big-league five (UEFA and top-five leagues, decided 20-45 min before kickoff)",
                website_routing.V52_BIG: "V52 calibrated ensemble (big games)",
                website_routing.V51_BIG: "V51 full evidence (big games)",
                website_routing.V48_DAILY: "V48 daily pair"}
SERIES_DECISION = {website_routing.V56_BIG: PRODUCTION_DECISION_V57, website_routing.V52_BIG: PRODUCTION_DECISION_V52,
                   website_routing.V51_BIG: PRODUCTION_DECISION}
CHALLENGERS = (
    {"id": "v52_big_shadow", "folder": "v52_sets", "role": "challenger_from_2026-12-22",
     "note": "V52 keeps locking its own double every day beside V57 for the side-by-side record"},
    {"id": "v51_big_shadow", "folder": "v51_sets", "role": "shadow_from_2026-12-14",
     "note": "V51 keeps locking its own double every day beside V52 for the side-by-side record"},
    {"id": "v52_world", "folder": "v52_world_sets", "role": "comparison",
     "note": "same V52 model on every priced league; tracked, never the website's double"},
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
    """Status block: the production model on ``day`` and what supports it (``version`` is
    V51's: from V52_FROM_DAY the production version is V52's, and V51 is a shadow)."""
    series = website_routing.daily_series(day)
    since = {website_routing.V52_BIG: website_routing.V52_FROM_DAY,
             website_routing.V56_BIG: website_routing.V56_FROM_DAY}.get(series, website_routing.switch_day())
    prod_version = version if series == website_routing.V51_BIG else None
    if series == website_routing.V52_BIG:
        import v52_live
        prod_version = v52_live.VERSION
    if series == website_routing.V56_BIG:
        import v57_big_five
        prod_version = v57_big_five.VERSION
    return {"sydney_day": day, "production_series": series, "production_model": SERIES_MODEL.get(series, series),
            "production_version": prod_version,
            "production_since": since, "production_decision": SERIES_DECISION.get(series, PRODUCTION_DECISION),
            "research_approval": research_approval(root), "challengers": list(CHALLENGERS),
            "stored_flag_note": "V51 records before v5 say official=false: written when V51 was a challenger; "
                                "the website (website_routing) has shown V51 since 12 Dec 2026. Records are "
                                "never rewritten; v5 records carry model_identity."}
