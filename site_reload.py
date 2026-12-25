"""Load a merged update into the running website without a manual reboot.

``.streamlit/config.toml`` switches Streamlit's file watcher off (it fails on the host), so a merged
change used to stay unused until somebody rebooted the app. ``app.py`` calls ``apply()`` at the start
of every run: when a project file that is in use has changed on disk, the project's modules are read
again. The last page, the data copy and the live-score counter are carried over, so visitors see no
gap. If the new code cannot be loaded, the old code keeps running.
"""
import importlib
import logging
import os
from pathlib import Path
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
SETTLE = 3.0        # seconds the files must stay unchanged first: never load half an update
KEEP = {"__main__", "app", "site_reload"}
LOG = logging.getLogger(__name__)
_LOCK = threading.Lock()
_USED = {"stamp": None, "next": None, "since": 0.0}


def _stamp():
    with os.scandir(HERE) as files:
        return {f.name: (f.stat().st_mtime_ns, f.stat().st_size) for f in files if f.name.endswith(".py")}


def _started():
    """When this process started (Unix time), or None where the system does not say."""
    try:
        ticks = int(Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()[19])
        boot = next(int(x.split()[1]) for x in Path("/proc/stat").read_text().splitlines() if x.startswith("btime"))
        return boot + ticks / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError, StopIteration):
        return None


def _loaded():
    out = {}
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and name not in KEEP and Path(path).parent == HERE:
            out[name] = module
    return out


def apply(clock=time.monotonic):
    """True when newer code was loaded. Never raises: the website must open either way."""
    if not _LOCK.acquire(blocking=False):
        return False
    try:
        return _apply(clock())
    except Exception:  # noqa: BLE001
        LOG.exception("The website update could not be loaded")
        return False
    finally:
        _LOCK.release()


def _apply(now):
    stamp, before, loaded = _stamp(), _USED["stamp"], _loaded()
    if stamp == before:
        _USED["next"] = None
        return False
    site = loaded.get("matchday_site")
    if site is None:                         # a fresh start: everything is about to be read from disk
        _USED.update(stamp=stamp, next=None)
        return False
    used = {Path(m.__file__).name for m in loaded.values()}
    if before is None:
        # Loaded before this file was first used: stale only if a file arrived after the process started
        # (two seconds of margin, because the start time is not exact).
        born = _started()
        if born is None or not any(name in stamp and stamp[name][0] / 1e9 > born + 2 for name in used):
            _USED.update(stamp=stamp, next=None)
            return False
    else:
        if not any(stamp.get(name) != before.get(name) for name in used):
            _USED.update(stamp=stamp, next=None)
            return False
        if _USED["next"] != stamp:
            _USED.update(next=stamp, since=now)
            return False
        if now - _USED["since"] < SETTLE:
            return False
    with site._LOCK:
        if site._STATE.get("busy"):
            return False                     # let the running refresh finish; the next run tries again
        site._STATE["busy"] = True
    try:
        for name in loaded:
            sys.modules.pop(name, None)
        importlib.invalidate_caches()
        fresh = importlib.import_module("matchday_site")
        _carry(loaded, fresh)
    except Exception:
        for name in _loaded():
            sys.modules.pop(name, None)
        sys.modules.update(loaded)
        with site._LOCK:
            site._STATE["busy"] = False
        _USED.update(stamp=stamp, next=None)  # do not try the same broken files on every run
        raise
    _USED.update(stamp=stamp, next=None)
    return True


def _carry(old, fresh):
    """Hand the running state to the new modules. Nothing here is a prediction or a result."""
    site = old["matchday_site"]
    with site._LOCK:
        kept = {k: site._STATE[k] for k in ("payload", "sync_enabled") if k in site._STATE}
    with fresh._LOCK:
        fresh._STATE.update(kept, built=0.0, busy=False)
    if "website_data_sync" in old:
        importlib.import_module("website_data_sync")._MIRROR = old["website_data_sync"]._MIRROR
    if "live_board" in old:
        board, was = importlib.import_module("live_board"), old["live_board"]
        with was._LOCK:
            kept = {k: v for k, v in was._STATE.items() if k in board._STATE}
        with board._LOCK:
            board._STATE.update(kept)
        board.set_key(was._KEY["value"])
