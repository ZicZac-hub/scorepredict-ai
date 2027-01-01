"""The night-match look of the website: its files are there, the name is right, and nothing decorative is needed to read a score."""
from pathlib import Path
import re

WEB = Path(__file__).resolve().parents[1] / "matchday_web"


def read(name):
    return (WEB / name).read_text(encoding="utf-8")


def test_every_local_file_the_page_names_exists():
    missing = []
    for name in ("index.html", "app.css", "motion.js", "ball.js", "stadium.js"):
        for found in re.findall(r"""(?:src=|url\(|load\(|import\(|from )["']?(?:\./)?((?:img|fonts|vendor)/[\w./-]+|ball\.js)""", read(name)):
            missing += [] if (WEB / found).is_file() else [(name, found)]
    missing += [n for c, sizes in (("wide", (1440, 2560)), ("tall", (780, 1170))) for n in
                (*(f"img/stadium-{c}-{w}.webp" for w in sizes), f"img/led-{c}.webp", "img/led-name.webp") if not (WEB / n).is_file()]
    assert not missing


def test_the_pictures_stay_light():
    assert sum(p.stat().st_size for p in (WEB / "img").glob("*.webp")) < 1_350_000
    assert (WEB / "img/stadium-tall-1170.webp").stat().st_size < 150_000       # what a phone loads first


def test_movement_can_be_paused_and_is_off_when_the_device_asks():
    motion, css = read("motion.js"), read("app.css")
    assert "prefers-reduced-motion: reduce" in motion and "zz-calm" in motion and "prefers-reduced-motion:reduce" in css
    assert "Pause motion" in read("app.js") and "webglcontextlost" in read("ball.js") and "webglcontextlost" in read("stadium.js")
    assert "mix-blend-mode" not in css         # Safari's engine painted the ribbon black with it


def test_data_is_never_kept_waiting_for_the_opening_screen():
    motion = read("motion.js")
    assert "lift(); settled(page);" in motion and "data-count" not in read("app.js")      # no delay, no counting up


def test_the_testing_pages_get_colours_only():
    import night_style
    assert night_style.CSS.startswith("<style>") and "<script" not in night_style.CSS and "content:" not in night_style.CSS.replace("justify-content:", "")
