"""Which frozen series the website shows as each Sydney day's exact five / ten double.

One date-based mapping, used by the main screen (``matchday_site``) and by the
records archive (``website_prediction_archive`` and ``exact_five_history``), so
the two can never disagree about which record was the day's pick.

    days before V51_FROM_DAY            -> the V48 daily pair series (``pair_sets``)
    V51_FROM_DAY up to V52_FROM_DAY     -> the V51 Big series (``v51_sets``)
    V52_FROM_DAY and later              -> the V52 Big series (``v52_sets``)

The V51 switch day comes from ``v51_full_evidence.WEBSITE_FROM_DAY`` (12 December
2026, Sydney time). The V52 switch (owner, 13 Dec 2026: "make V52 predict onwards
from now") is ``V52_FROM_DAY`` for the double and the one-game pick, and
``V52_START_UTC`` for every game: a game whose own lock is at or after that instant
is V52's. This module only reads; it never changes a record.
"""

V48_DAILY = "v48_daily"
V51_BIG = "v51_big"
V52_BIG = "v52_big"
V52_FROM_DAY = "2026-12-14"
V52_START_UTC = "2026-12-12T22:15:00+00:00"   # 13 Dec 2026 09:15 Sydney: V52 deployment

LABELS = {V48_DAILY: "V48 daily series", V51_BIG: "V51 Big", V52_BIG: "V52 Big"}


def switch_day():
    import v51_full_evidence as F
    return F.WEBSITE_FROM_DAY


def daily_series(day, switch=None, switch_v52=None):
    """The series the website shows as the exact five / ten double on this Sydney day."""
    day = str(day)
    if day >= (switch_v52 or V52_FROM_DAY):
        return V52_BIG
    return V51_BIG if day >= (switch or switch_day()) else V48_DAILY


def shows(series, day, switch=None, switch_v52=None):
    """True when ``series`` is the website's daily double on ``day``."""
    return daily_series(day, switch, switch_v52) == series
