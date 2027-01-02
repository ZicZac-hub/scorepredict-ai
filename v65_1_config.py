"""V65.1's switch, places and times. No other engine reads this file.

``data/v65_1/switch.json`` decides, so a change is a commit that can be reviewed and undone:

* ``{"mode": "off"}``: nothing is forecast;
* ``{"mode": "shadow"}``: V65.1 forecasts in private and writes only below ``data/v65_1``.

A missing or damaged file means off. The repository variable ``V65_1_SHADOW=off`` stops the next pass without a commit.
There is no mode that makes V65.1 official: that needs the owner's decision and a separate reviewed release.
Single parts can be switched off in the same file under ``"parts"``: ``intel`` (the football blocks' arm), ``official_track``
(V65's pair with V65.1's grids), ``selection`` (V65.1's own pair), ``collect`` (its few provider requests) and ``midnight`` (V65's pair chosen at midnight,
``v65_1_midnight``).
"""
from datetime import timedelta
import json
import os
from pathlib import Path

VERSION = "v65.1-shadow-1"
DIR = "v65_1"
MODES = ("off", "shadow")
PARTS = ("intel", "official_track", "unofficial_track", "selection", "collect", "midnight")
STAGES = {"1": "Sydney midnight", "2": "60 minutes before the earlier kickoff", "3": "25 minutes before the earlier kickoff"}
BEFORE = {"2": timedelta(minutes=60), "3": timedelta(minutes=25)}
LATEST = timedelta(hours=2)                             # stage 1 may be made this late, always with what had been received by its cutoff
STORE_WAIT = timedelta(minutes=4)                       # data received before a cutoff reaches the archive a little later
AGAIN = timedelta(minutes=6)                            # a stage without enough stored data is looked at again after this
CHOSEN_BY = timedelta(minutes=45)                       # before midnight: later the live loop could not refresh the pair's prices in time
FIRST_AFTER_MIDNIGHT = timedelta(minutes=70)            # an earlier kickoff leaves no stage 1 before it
MAIN = "control"                                        # the arm that counts as V65.1's forecast: no grid idea passed (research/v65_1/REPORT.md)
CHOICE = "wide_coverage"                                # which two matches: every priced match, by the chance of five lines
LEAST, LEAST_MATCHES, MIN_BOOKS = .05, 4, 3             # as in V65
SECONDS = 420.                                          # how long one stage's matches may take together


def folder(root):
    return Path(root) / DIR


def _saved(root):
    try:
        got = json.loads((folder(root) / "switch.json").read_text(encoding="utf-8"))
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def mode(root, env=None):
    env = os.environ if env is None else env
    if str(env.get("V65_1_SHADOW", "")).strip().lower() in ("off", "false", "0"):
        return "off"
    found = _saved(root).get("mode")
    return found if found in MODES else "off"


def part(root, name):
    """May this part run? On unless the switch file says off."""
    if name not in PARTS:
        raise ValueError("unknown part")
    return (_saved(root).get("parts") or {}).get(name, "on") != "off"
