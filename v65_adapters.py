"""The two engines as V65 sees them: one complete, checked score grid per match, with its version and evidence.

An adapter calls an engine's own code and changes nothing in it. V63's grid comes from the leg its own rules
made and checked. V64's comes from ``v64_worker.leg`` at the same cutoff, from the shared archive, without a
provider request. Both answers name the same fixture, home side first, 90 minutes with stoppage time, 11 by 11
cells with the "10 or more" row and column. Anything else is refused here, before the two are combined.

``overlap`` lists the bookmaker lists both engines used. Their agreement rests on the same prices, so it is
reported as shared evidence and never counted twice.
"""
import hashlib
from pathlib import Path
import threading
import time

import v47_pro_five as V
import v63_double as v63
import v64_config
import v64_worker as v64
import v65_model as X

VERSION = "v65-adapters-1"
LATE = "V64 took too long"
IDENTITY = ("fixture_id", "home_team_id", "away_team_id", "home_team", "away_team")
HERE = Path(__file__).resolve().parent
CODE = {"v63": ("v63_double.py", "v63_inputs.py", "v56_double.py"), "v64": v64.SOURCE_FILES}


def code_mark(name):
    """Fingerprint of the engine's own files, so a record says which code made its grid."""
    out = hashlib.sha256()
    for path in CODE[name]:
        out.update(path.encode() + b"\0" + (HERE / path).read_bytes())
    return out.hexdigest()[:16]


def same_match(a, b):
    """The same fixture, teams, order and kickoff instant in both engines' answers."""
    return all(str(a[k]) == str(b[k]) for k in IDENTITY) and V.utc(a["kickoff_utc"]) == V.utc(b["kickoff_utc"])


class Late(RuntimeError):
    """The second engine did not answer inside its time. The lock never waits for it."""


class Second:
    """V64 at one cutoff. The long history is learned once and used for every match asked about.

    ``seconds``: how long all of this may take. A lock has about five minutes, so a slow machine must fall
    back to the documented baseline and not miss the deadline. The work runs in its own thread: the caller waits
    until the deadline and no longer, and an answer that is finished after it is refused. (Until 28 December 2026
    the time was looked at once, before a match was worked out, so a slow match or a hanging read was waited for.)"""

    def __init__(self, root, cutoff, seconds=45., clock=time.monotonic):
        self.root, self.cutoff, self.clock = Path(root), V.utc(cutoff), clock
        self.end, self.past, self.settings, self.done = clock() + seconds, None, None, {}

    def grid(self, fixture, cutoff=None):
        """(what V65 keeps of V64's answer, None) or (None, why there is no answer).

        ``cutoff``: the match's own later moment, for the register. The history then ends at the earlier one."""
        at = self.cutoff if cutoff is None else V.utc(cutoff)
        if at < self.cutoff:
            return None, "the history was learned after this cutoff"
        key = str(fixture["fixture_id"]), at
        if key not in self.done:
            self.done[key] = self._in_time(fixture, at)
        return self.done[key]

    def _in_time(self, fixture, at):
        """``_ask``, but never later than the deadline. Nothing is started once the time is up."""
        left = self.end - self.clock()
        if left <= 0:
            return None, LATE
        box = {}
        worker = threading.Thread(target=lambda: box.update(answer=self._ask(fixture, at)), daemon=True, name="V64 for V65")
        worker.start()
        worker.join(left)
        return box["answer"] if "answer" in box and self.clock() <= self.end else (None, LATE)

    def _ask(self, fixture, at):
        try:
            if v64_config.switch(self.root)[0] == "off":
                return None, "V64 is switched off"
            if self.past is None:
                self.settings = v64.weights(self.root)
                self.past = v64.History(self.root, self.cutoff, self.settings)
            if self.clock() > self.end:
                raise Late(LATE)
            got, why = v64.leg(self.root, fixture, at, self.settings, self.past)
            if why:
                return None, "V64: " + why
            if not same_match(got["fixture"], fixture):
                return None, "V64 answered for another fixture"
            for seen in (got["prices"]["newest_update"], got["prices"]["newest_receipt"]):
                if seen is not None and V.utc(seen) > at:
                    return None, "V64 used something received after the cutoff"
            X.grid(got["grid"])
            return {"engine": "V64", "version": self.settings["version"], "code": code_mark("v64"), "weights_sha256": self.settings["record_sha256"],
                    "cutoff": at.isoformat(), "fixture": {k: got["fixture"][k] for k in (*IDENTITY, "kickoff_utc")},
                    "grid": got["grid"], "goal_rates": got["goal_rates"], "team_matches": got["team_matches"],
                    "sources": [k for k, q in got["sources"].items() if q is not None], "prices": got["prices"],
                    "evidence": got["evidence"], "history_matches": self.past.matches}, None
        except Late as exc:
            return None, str(exc)
        except Exception as exc:  # noqa: BLE001  an optional engine may fail in any way and must not stop the lock
            return None, f"V64 could not answer: {type(exc).__name__}"


def first(leg):
    """V63's side of the same match: its blended grid as its own rules made it."""
    X.grid(leg["grid"])
    return {"engine": "V63", "version": v63.VERSION, "code": code_mark("v63"), "grid": leg["grid"]}


def overlap(leg, second):
    """Bookmakers whose exact-score lists both engines read, by name. Correlated evidence, not two opinions."""
    a = {str(b["bookmaker"]) for b in leg.get("books") or ()}
    b = set((second or {}).get("prices", {}).get("exact_books") or ())
    return {"shared_bookmakers": sorted(a & b), "only_v63": sorted(a - b), "only_v64": sorted(b - a),
            "same_exact_score_lists": bool(second) and leg.get("prices_sha256") == second["prices"].get("exact_sha256")}
