"""Which frozen series the website shows as each Sydney day's exact five / ten double.

One date-based mapping, used by the main screen (``matchday_site``) and by the
records archive (``website_prediction_archive`` and ``exact_five_history``), so
the two can never disagree about which record was the day's pick.

    days before V51_FROM_DAY  -> the V48 daily pair series (``pair_sets``)
    V51_FROM_DAY and later    -> the V51 Big series (``v51_sets``)

The switch day comes from ``v51_full_evidence.WEBSITE_FROM_DAY`` (12 December
2026, Sydney time). This module only reads; it never changes a record.
"""

V48_DAILY = "v48_daily"
V51_BIG = "v51_big"

LABELS = {V48_DAILY: "V48 daily series", V51_BIG: "V51 Big"}


def switch_day():
    import v51_full_evidence as F
    return F.WEBSITE_FROM_DAY


def daily_series(day, switch=None):
    """The series the website shows as the exact five / ten double on this Sydney day."""
    return V51_BIG if str(day) >= (switch or switch_day()) else V48_DAILY


def shows(series, day, switch=None):
    """True when ``series`` is the website's daily double on ``day``."""
    return daily_series(day, switch) == series
