"""One read-only view of the stored data for V68's three engines at a common cutoff.

The official engines read the shared price archive. V67 and V68 keep the answers they asked for in their own folders, so that
no official engine ever sees them. V68 has to compare three engines on the *same* evidence, so it gives all three one view: a
temporary folder of links in which every genuine answer about a match lies side by side: prices, line-ups, absences. Nothing is copied into another
engine's folder and nothing is changed. Every answer keeps its own receipt, and each engine's own rules still decide what counts.
"""
import os
from pathlib import Path
import shutil
import tempfile

V47, V51 = "v47_pro_five", "v47_pro_five/v51"
# {place in the view: the folders whose files lie there side by side, one folder per match}
MERGED = {f"{V47}/odds": (f"{V47}/odds", "v67/bookmakers/odds", "v68/bookmakers/odds"),
          f"{V51}/evidence": (f"{V51}/evidence", "v67/lineups", "v67/injuries", "v68/lineups", "v68/injuries")}
HIDDEN = {"v67": ("bookmakers", "lineups", "injuries"), "v68": None}      # V67 would read its own answers twice. No record of V68 is evidence


def _links(source, target, but=()):
    target.mkdir()
    for path in source.iterdir() if source.is_dir() else ():
        if path.name not in but:
            os.symlink(path.resolve(), target/path.name)


def _merged(real, target, places):
    """One folder per match with links to the files of every place. A match that only the first place knows is one link."""
    extra = {}
    for place in places[1:]:
        for folder in (real/place).iterdir() if (real/place).is_dir() else ():
            extra.setdefault(folder.name, []).append(folder)
    _links(real/places[0], target, tuple(extra))
    for fid, folders in extra.items():
        (target/fid).mkdir()
        for folder in (real/places[0]/fid, *folders):
            for path in folder.glob("*.json") if folder.is_dir() else ():
                if not (target/fid/path.name).exists():
                    os.symlink(path.resolve(), target/fid/path.name)


class View:
    """``with View(root) as v: engine(v.root, ...)``. The folder disappears afterwards.

    One process always gets the same address, so the engines' own memories of files that never change stay useful."""
    _open = 0

    def __init__(self, root):
        self.real, self._home = Path(root).resolve(), None

    def __enter__(self):
        self._home = Path(tempfile.gettempdir())/f"v68-view-{os.getpid()}-{View._open}"
        View._open += 1
        shutil.rmtree(self._home, ignore_errors=True)
        self._home.mkdir(mode=0o700)
        self.root = self._home/"data"
        _links(self.real, self.root, (V47, *HIDDEN))
        _links(self.real/V47, self.root/V47, ("odds", "v51"))
        _links(self.real/V51, self.root/V51, ("evidence",))
        for name, but in HIDDEN.items():
            if but is not None and (self.real/name).is_dir():
                _links(self.real/name, self.root/name, but)
        for place, places in MERGED.items():
            _merged(self.real, self.root/place, places)
        return self

    def __exit__(self, *_):
        View._open -= 1
        shutil.rmtree(self._home, ignore_errors=True)       # links only: the files they point at stay
