"""V67's made-up football world with the reviewed settings of V65 and V68 beside it, so all three engines answer."""
from datetime import timedelta
import shutil

import pytest

import v68_config as C
from v67_world import DAY, MIDNIGHT, REPO, feed, finish, prices, world

LOCK = MIDNIGHT + timedelta(seconds=20)


def world68(root, *, at=MIDNIGHT - timedelta(minutes=1), **kw):
    """Everything all three engines need to answer at midnight Sydney of ``DAY``. Returns the fixture rows."""
    rows = world(root, at=at, **kw)
    shutil.copytree(REPO/"data"/"v65", root/"v65")
    (root/"v68").mkdir(exist_ok=True)
    for name in ("weights", "switch", "protocol"):
        shutil.copy(REPO/"data"/"v68"/f"{name}.json", root/"v68"/f"{name}.json")
    return rows


@pytest.fixture(autouse=True)
def first_day(monkeypatch):
    """The made-up day lies before V68's real start. Imported by every test file that runs workers."""
    monkeypatch.setattr(C, "FIRST_DAY", DAY)


def ticking(start, step=1.):
    """A clock that moves on a little with every look, as a real one does."""
    state = {"n": -1}

    def clock():
        state["n"] += 1
        return start + timedelta(seconds=step*state["n"])
    return clock


def decided(root, **kw):
    """(rows, the sealed decision) of a day locked at midnight."""
    import v68_select as S
    rows = world68(root, **kw)
    assert S.decide(root, DAY, "midnight", ticking(LOCK), C.settings(root)) == ("decided", None)
    return rows, S.decision(root, DAY)


def reseal(rec, **changes):
    return C.seal({**{k: v for k, v in rec.items() if k != "sha256"}, **changes})


__all__ = ["DAY", "LOCK", "MIDNIGHT", "REPO", "decided", "feed", "finish", "first_day", "prices", "reseal", "ticking", "world68"]
