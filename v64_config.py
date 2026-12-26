"""V64's switch, places and times. Nothing here is read by V63.

The switch is the file ``data/v64/switch.json``. Changing it is a commit, so it can be reviewed and undone:

* ``{"mode": "off"}``: no forecasts and nothing on the website;
* ``{"mode": "shadow"}``: V64 predicts the owner's unofficial pair in private. The website does not show it;
* ``{"mode": "live", "approved_by_owner": "2027-02-01"}``: the website shows the V64 Unofficial section.
  Without the date of the owner's approval ``live`` still means shadow.

A missing or damaged file means off. The repository variable ``V64_WORKER=off`` stops the worker at once,
without a commit. ``V64_PRIVATE_PREVIEW=true`` in the website's own settings shows the section, marked
private, to whoever opens that copy.

No mode makes V64 official. V63 keeps the official pick in all of them.
"""
from datetime import date, timedelta
import json
import os
from pathlib import Path

VERSION = "v64-unofficial-1"
DIR = "v64"
MODES = ("off", "shadow", "live")
WINDOWS = {"120": 120, "60": 60, "30": 30}              # minutes before the pair's first kickoff
SAME_AS_V63 = "same_as_v63"                             # and the moment V63's rules locked the same unofficial pair
LOCK_WINDOW = "60"                                      # the pick is the forecast of this window
FALLBACKS = ("30", "120", SAME_AS_V63)                  # if that one had too little evidence
PUBLISH_WAIT = timedelta(minutes=4)                     # data received before a cutoff is stored a little later
LAST_LOCK = timedelta(minutes=20)                       # before the first kickoff: no lock after this


def folder(root):
    return Path(root) / DIR


def switch(root):
    """(mode, the file's content). Anything unclear is off."""
    try:
        saved = json.loads((folder(root) / "switch.json").read_text(encoding="utf-8"))
        mode = saved["mode"]
        if mode not in MODES:
            return "off", saved
        if mode == "live":
            date.fromisoformat(saved["approved_by_owner"])
        return mode, saved
    except (OSError, ValueError, TypeError, AttributeError):
        return "off", {}
    except KeyError:
        return ("shadow" if isinstance(saved, dict) and saved.get("mode") == "live" else "off"), saved


def worker_mode(root, env=None):
    env = os.environ if env is None else env
    return "off" if str(env.get("V64_WORKER", "")).strip().lower() in ("off", "false", "0") else switch(root)[0]


def visible(root, env=None):
    """"live", "private" or None: may this copy of the website show V64?"""
    env, mode = os.environ if env is None else env, switch(root)[0]
    if mode == "live":
        return "live"
    return "private" if mode == "shadow" and str(env.get("V64_PRIVATE_PREVIEW", "")).strip().lower() == "true" else None
