"""Open the real website in a phone-sized browser and check every screen.

Used by .github/workflows/website-check.yml. Starts Streamlit, taps through the
screens, saves a picture of each and fails if a screen is broken, empty, shows
an unexpected version label outside the archive, or shows the old research pages.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

PORT = 8599
OUT = Path(os.environ.get("SHOTS", "website-shots"))
HIDDEN = re.compile(r"\bV(?:8|9|[1-5]\d)\b|Studio|Unlock|Upgrade|Traceback|Error", re.I)
SCREENS = (("home", None, "Pick your"), ("highlights", '#main button:has-text("All prediction highlights")', "Prediction highlights"), ("matches", "#nav button:nth-child(2)", "Matches"),
           ("one-game", "#nav button:nth-child(3)", "1 game"), ("five-doubles", ".modes button:nth-child(2)", "Exact 5 doubles"),
           ("win-draw-lose", ".modes button:nth-child(3)", "Win, draw or lose"),
           ("agents-home", "#nav button:nth-child(1)", "Real results so far"),
           ("agents", '#main button:has-text("Agents")', "Football data"),
           ("archive-home", "#nav button:nth-child(1)", "Pick your"),
           ("archive", '#main button:has-text("All prediction records")', "All prediction records"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    env = {k: val for k, val in os.environ.items() if k not in ("ZICZAC_STUDIO", "ZICZAC_ACCESS_PASSWORD")}
    server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless=true",
                               f"--server.port={PORT}", "--browser.gatherUsageStats=false"], env=env)
    problems = []
    try:
        for _ in range(60):
            try:
                urlopen(f"http://localhost:{PORT}/_stcore/health", timeout=2)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for device, width, height in (("phone", 390, 844), ("laptop", 1440, 900)):
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2 if width < 500 else 1)
                page.on("pageerror", lambda e: problems.append(f"script error: {e}"))
                page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
                handle = page.wait_for_selector('iframe[title*="ziczac_matchday"]', timeout=90000)
                frame = handle.content_frame()
                frame.wait_for_selector("#main .tiles, #main .empty", timeout=60000)
                box = handle.bounding_box()
                print(device, "site area", box)
                if not box or box["x"] or box["y"] or abs(box["width"] - width) > 1 or abs(box["height"] - height) > 1:
                    problems.append(f"{device}: the site does not fill the screen: {box}")
                for name, tap, words in SCREENS:
                    if tap:
                        frame.click(tap, timeout=15000)
                    page.wait_for_timeout(1500)
                    text = frame.inner_text("#app")
                    page.screenshot(path=OUT / f"{device}-{name}.png")
                    wide = frame.evaluate("document.documentElement.scrollWidth - innerWidth")
                    if words not in text:
                        problems.append(f"{device} {name}: '{words}' is missing")
                    if "Gamble responsibly" not in text or "1800 858 858" not in text:
                        problems.append(f"{device} {name}: the responsible gambling note is missing")
                    if name == "archive":
                        if "[object HTML" in text:
                            problems.append(f"{device}: a page section was rendered as text")
                        review = frame.locator(".review")
                        if review.count():
                            review.first.locator("summary").click()
                            if review.first.locator(".reviewrow").count() != 4:
                                problems.append(f"{device}: incomplete eligibility counts")
                            if "Validation sample" not in review.first.inner_text():
                                problems.append(f"{device}: missing validation progress")
                            print(device, "eligibility counts", review.first.locator(".reviewrow").all_inner_texts())
                            page.screenshot(path=OUT / f"{device}-eligibility.png")
                        frame.locator('select[aria-label="Prediction type"]').select_option("Exact five")
                        frame.locator('select[aria-label="Model"]').select_option("V50 Strong Teams")
                        archive_text = frame.inner_text("#main")
                        if not all(term in archive_text for term in ("Gateshead", "Halifax", "Southampton", "Burnley", "1-1")):
                            problems.append(f"{device}: archived strong-team result missing")
                        winning = frame.locator("section.card").filter(has_text="Gateshead")
                        winning.locator("summary").click()
                        if "1-1 & 1-1" not in frame.inner_text("#main"):
                            problems.append(f"{device}: archived winning line missing")
                    if name == "five-doubles":
                        # The engine's name belongs in this one panel (owner, 18 Dec 2026) and nowhere else.
                        panel = frame.locator(".pickstatus")
                        if panel.count():
                            shown = panel.first.inner_text()
                            if "Prediction engine" not in shown or "Last update" not in shown:
                                problems.append(f"{device}: the pick details are incomplete")
                            text = text.replace(shown, "")
                    if name != "archive" and HIDDEN.search(text):
                        problems.append(f"{device} {name}: shows '{HIDDEN.search(text).group()}'")
                    if wide > 1:
                        problems.append(f"{device} {name}: {wide}px too wide")
                outside = page.inner_text("body")
                if re.search(r"Studio|Unlock|Upgrade|Traceback|Error", outside, re.I):
                    problems.append(f"{device}: page around the site shows '{HIDDEN.search(outside).group()}'")
                page.close()
            browser.close()
    finally:
        server.terminate()
    print("\n".join(problems) or "Website check passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
