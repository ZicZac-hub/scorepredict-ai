"""A merged update must reach the running website without a reboot (owner, 26 Dec 2026)."""
import subprocess
import sys
from pathlib import Path

CODE = """
import os, sys, time
sys.path.insert(0, os.getcwd())
import site_reload, matchday_site, v59_owner_pair, website_data_sync
clock = [0.0]
apply = lambda: site_reload.apply(clock=lambda: clock[0])
assert apply() is False and sys.modules["matchday_site"] is matchday_site      # files older than the process: nothing to do
matchday_site._STATE.update(payload={"games": ["last page"]}, sync_enabled=True)
website_data_sync._MIRROR = "the copy"

def write(name, text):
    with open(name, "w") as f:
        f.write(text)
    os.utime(name, (time.time() + 5, time.time() + 5))

write("v59_owner_pair.py", "PAIR = 'today'")
assert apply() is False                                    # wait until the files are complete
clock[0] = 4
matchday_site._STATE["busy"] = True
assert apply() is False                                    # never under a running refresh
matchday_site._STATE["busy"] = False
assert apply() is True
import matchday_site as new, v59_owner_pair as pair, website_data_sync as sync
assert new is not matchday_site and pair.PAIR == "today"
assert new._STATE["payload"] == {"games": ["last page"]} and new._STATE["sync_enabled"] and sync._MIRROR == "the copy"
assert apply() is False

write("matchday_site.py", "this is not python")
apply(); clock[0] = 8
assert apply() is False and sys.modules["matchday_site"] is new and new._STATE["busy"] is False   # broken: the old one stays
print("fine")
"""

STALE = """
import os, sys, time
sys.path.insert(0, os.getcwd())
import matchday_site, v59_owner_pair                       # the website as it runs before this file exists
with open("v59_owner_pair.py", "w") as f:
    f.write("PAIR = 'today'")
os.utime("v59_owner_pair.py", (time.time() + 5, time.time() + 5))
import site_reload
assert site_reload.apply() is True
import v59_owner_pair as pair
assert pair.PAIR == "today"
print("fine")
"""


def _run(tmp_path, code):
    repo = Path(__file__).parents[1]
    for name in ("site_reload.py", "matchday_site.py", "website_routing.py", "website_data_sync.py", "live_board.py", "v59_owner_pair.py"):
        (tmp_path / name).write_text((repo / name).read_text(encoding="utf-8"), encoding="utf-8")
    import os
    for f in tmp_path.iterdir():
        os.utime(f, (1, 1))
    done = subprocess.run([sys.executable, "-B", "-c", code], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert done.stdout.strip() == "fine", done.stderr[-1500:]


def test_a_changed_file_is_loaded_once_complete_and_a_broken_one_never(tmp_path):
    _run(tmp_path, CODE)


def test_the_first_visit_after_this_update_replaces_what_was_loaded_before(tmp_path):
    _run(tmp_path, STALE)
