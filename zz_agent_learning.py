"""Local, per-agent anomaly detection. One-sided robust scores choose read-only follow-ups.

Each check learns its own rolling baseline. An outlier can request a second opinion only.
Hard integrity and spending limits apply from the first run and are never learned.
"""
from statistics import median
import math

# measurement, direction of concern, minimum change on its native scale, independent follow-up
SIGNALS = {
    "zz-data.freshness": ("ages_minutes.evidence", 1, 15, "zz-update", "integrity", "Evidence age"),
    "zz-scores.compare_models": ("models.live.log_loss", 1, .015, "zz-pairs", "study", "Score prediction loss"),
    "zz-pairs.daily_pick": ("next.estimate", -1, .015, "zz-data", "freshness", "Next pair coverage"),
    "zz-audit.accuracy": ("games_pending", 1, 20, "zz-data", "freshness", "Unsettled matches"),
    "zz-news.search": ("failing", 1, 1, "zz-update", "integrity", "AI services that cannot search"),
    "zz-design.website": ("seconds", 1, 4, "zz-update", "integrity", "Website build time"),
    "zz-update.integrity": ("files", -1, 10, "zz-audit", "settlement", "Readable file count"),
    "zz-tactics.scenarios": ("followed", -1, 4, "zz-data", "freshness", "Matches with a scenario"),
    "zz-market.history": ("without_prices", 1, 2, "zz-data", "freshness", "Matches without stored prices"),
    "zz-critic.review": ("spread", 1, .03, "zz-market", "history", "Distance between the sources"),
}


def observe(name, metrics, state, now, ask):
    if name not in SIGNALS:
        return
    path, direction, floor, other, work, label = SIGNALS[name]
    value = metrics
    for part in path.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    if type(value) not in (int, float) or not math.isfinite(value):
        return
    agent = name.split(".")[0]
    memory = state["agents"][agent].setdefault("learning", {})
    samples = memory.get("samples", [])
    centre, abnormal = None, False
    if len(samples) >= 8:
        centre = median(samples)
        spread = 1.4826 * median(abs(x-centre) for x in samples)
        abnormal = (value-centre)*direction > max(3.5*spread, floor)
    requested = False
    if abnormal:
        requested = bool(ask(agent, other, work, f"unusual {label.lower()}"))
    memory.update(samples=(samples+[value])[-48:], signal=label, at=now, value=value, baseline=centre,
                  anomalous=abnormal, follow_up=other if requested else None)
