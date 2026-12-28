"""Which frozen series the website shows as each Sydney day's exact five / ten double.

One date-based mapping, used by the main screen (``matchday_site``) and by the
records archive (``website_prediction_archive`` and ``exact_five_history``), so
the two can never disagree about which record was the day's pick.

    days before V51_FROM_DAY            -> the V48 daily pair series (``pair_sets``)
    V51_FROM_DAY up to V52_FROM_DAY     -> the V51 Big series (``v51_sets``)
    V52_FROM_DAY up to V56_FROM_DAY     -> the V52 Big series (``v52_sets``)
    V56_FROM_DAY and later              -> the five-line decisions: V57 big leagues
                                           (``zz_agents/exact_five_big/decisions``)

The V51 switch day comes from ``v51_full_evidence.WEBSITE_FROM_DAY`` (12 December
2026, Sydney time). The V52 switch (owner, 13 Dec 2026: "make V52 predict onwards
from now") is ``V52_FROM_DAY`` for the double and the one-game pick, and
``V52_START_UTC`` for every game: a game whose own lock is at or after that instant
is V52's. The V56 switch (owner, 21 Dec 2026: "make V56 primary", no fallback) is
``V56_FROM_DAY`` for the double only: on a day V56 records no pick there is no
official double, and V52 keeps locking its own double beside it as a challenger.
The one-game pick and the per-game scores stay V52's.
V63 (24 Dec 2026) and V65 (owner, 28 Dec 2026, from 29 Dec) issue the double in the same
folder. The engine of a day is always read from its own record, never from the date. The same evening the owner moved
the engine to big leagues only ("start predicting big league"): the decisions on these days
are V57's (``v57_big_five``), under the same series key. This module only reads; it never
changes a record.
"""

V48_DAILY = "v48_daily"
V51_BIG = "v51_big"
V52_BIG = "v52_big"
V56_BIG = "v56_five"
V52_FROM_DAY = "2026-12-14"
V52_START_UTC = "2026-12-12T22:15:00+00:00"   # 13 Dec 2026 09:15 Sydney: V52 deployment
V56_FROM_DAY = "2026-12-22"
# First partial slate starts only at V58_START_UTC.
# The official five-only series keeps its path and older immutable decisions.
V58_FROM_DAY = "2026-12-22"
V58_START_UTC = "2026-12-22T11:23:00+00:00"


def v58(day):
    return str(day) >= V58_FROM_DAY


def five_engine(day, record=None):
    if isinstance(record, dict) and record.get("prediction_engine") in ("V63", "V65"):
        return record["prediction_engine"]
    return "V58" if v58(day) else "V57"


def five_label(day, record=None):
    if five_engine(day, record) in ("V63", "V65"):
        return five_engine(day, record) + " Exact Five Double"
    return "V58 worldwide five" if v58(day) else "V57 big-league five"


LABELS = {V48_DAILY: "V48 daily series", V51_BIG: "V51 Big", V52_BIG: "V52 Big", V56_BIG: "V57 big-league five"}


def switch_day():
    import v51_full_evidence as F
    return F.WEBSITE_FROM_DAY


def daily_series(day, switch=None, switch_v52=None, switch_v56=None):
    """The series the website shows as the exact five / ten double on this Sydney day."""
    day = str(day)
    if day >= (switch_v56 or V56_FROM_DAY):
        return V56_BIG
    if day >= (switch_v52 or V52_FROM_DAY):
        return V52_BIG
    return V51_BIG if day >= (switch or switch_day()) else V48_DAILY


def shows(series, day, switch=None, switch_v52=None, switch_v56=None):
    """True when ``series`` is the website's daily double on ``day``."""
    return daily_series(day, switch, switch_v52, switch_v56) == series
