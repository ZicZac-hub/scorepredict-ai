"""What a question to Claude costs, and how much a UTC day may cost for V65 and V68 together. No key, clock or network here.

* **The price of the exact model.** Prices are looked up by the whole model name. "haiku" alone is no price: Haiku 4.5 costs ten
  times as much as Haiku 5.5. A name that is not in the table counts as the dearest model there is.
* **One limit.** ``DAILY_USD`` a UTC day for both engines (owner, 31 December 2026: $5, before that $2). V65's outside panel and V68's
  worker run on different machines and cannot see each other's latest cent, so each has a fixed share and the two shares are the limit.
  V68 also takes off whatever the panel spent beyond its share. The day's record of both is ``usage/claude.json`` in V68's folder (``v68_ai.day_record``).
* **More than that only when the owner says so.** ``v68_budget`` asks him on GitHub and writes his answer to ``usage/claude_budget.json``.
  ``day_limit`` reads it: a higher total for that one UTC day, never above ``MOST_A_DAY``. The addition goes to V68's checks. Without an
  answer, or with a file that says anything else, the limit stays ``DAILY_USD``.
* **The check before the lock** (``claude_first``) may also use what the panel has not spent, so it still runs after a dear day.
  The panel then stops sooner by as much (``panel_limit``). The one limit stays the same.
"""
import json
import math
from pathlib import Path

DAILY_USD = 5.
SHARES = {"V65": .75, "V68": 4.25}
MOST_A_DAY = 20.                             # no answer of the owner lifts a day above this: a typing error must not cost hundreds
# Dollars a million tokens: in, out, written to the cache, read from it. platform.claude.com/docs/en/about-claude/pricing, 31 December 2026
PRICES = {"claude-fable-5-2": (8., 40., 10., .2), "claude-opus-5-6": (4., 20., 5., .2), "claude-sonnet-5-6": (2., 10., 2.5, .1),
          "claude-haiku-5-5": (.1, .5, .125, .01), "claude-haiku-4-5-20251001": (1., 5., 1.25, .1)}
DEAREST = (15., 75., 18.75, 1.5)             # the dearest price on that page, for a name that is not in the table
LONG = {"claude-haiku-5-5": (100_000, 5.)}   # a question of more tokens than this costs this many times as much
SEARCH_USD = .01
MODEL = "claude-sonnet-5-6"
REPLACED = ("claude-haiku-4-5-20251001", "claude-haiku-4-5")      # the owner moved from it on 31 December 2026


def current(model):
    """The model to ask: the configured one, or ``MODEL`` when none or only the old one is set."""
    model = str(model or "").strip()
    return MODEL if not model or model in REPLACED else model


def dollars(model, usage):
    """The price of one answer from the usage the service reports for it."""
    price = PRICES.get(str(model), DEAREST)
    n = {k: float(usage.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}
    asked = n["input_tokens"] + n["cache_creation_input_tokens"] + n["cache_read_input_tokens"]
    edge, times = LONG.get(str(model), (float("inf"), 1.))
    searches = int((usage.get("server_tool_use") or {}).get("web_search_requests") or 0)
    tokens = n["input_tokens"]*price[0] + n["output_tokens"]*price[1] + n["cache_creation_input_tokens"]*price[2] + n["cache_read_input_tokens"]*price[3]
    return (times if asked > edge else 1.)*tokens/1e6 + searches*SEARCH_USD


def most(model, letters, answer_tokens):
    """The most a question without web search can cost: two letters a token are more tokens than any text has."""
    return dollars(model, {"input_tokens": letters/2, "output_tokens": answer_tokens})


def of_check(folder, day):
    """What the daily real check of Claude's answers cost (``scripts/claude_answer_check.py``). It belongs to V65's share."""
    try:
        x = json.loads((Path(folder)/"claude_check.json").read_text(encoding="utf-8"))
        return float(x["answer"].get("dollars") or 0.) if x["day"] == day else 0.
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return 0.


def day_limit(root, day):
    """What Claude may cost that UTC day: ``DAILY_USD``, or the higher total the owner has allowed for this day. ``root``: the data folder."""
    try:
        row = json.loads((Path(root)/"v68"/"usage"/"claude_budget.json").read_text(encoding="utf-8"))["days"][str(day)]
        allowed = row["limit"]
        if isinstance(allowed, bool) or not math.isfinite(allowed) or not DAILY_USD < allowed <= MOST_A_DAY or not row["allowed_by"] or not row["allowed_at"]:
            return DAILY_USD
        return float(allowed)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return DAILY_USD


def extra(root, day):
    """What the owner has allowed that day beyond the daily limit."""
    return day_limit(root, day) - DAILY_USD


def panel_limit(folder, day):
    """What V65's outside panel may spend that UTC day: its share, less whatever V68 has spent beyond its own share. An addition the
    owner has allowed is V68's."""
    root = Path(folder).parent
    try:
        used = float(json.loads((root/"v68"/"usage"/"ai.json").read_text(encoding="utf-8"))["spent"].get(day, 0.))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        used = 0.
    more = extra(root, day)
    return max(0., DAILY_USD + more - max(SHARES["V68"] + more, used))


def of_panel(folder, day):
    """What V65's outside panel and the check have spent on Claude that UTC day. ``folder``: where the panel keeps its status."""
    try:
        spent = float(json.loads((Path(folder)/"status.json").read_text(encoding="utf-8"))["claude_spend"].get(day, 0.))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        spent = 0.
    return spent + of_check(folder, day)
