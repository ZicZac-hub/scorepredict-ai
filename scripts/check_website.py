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

from playwright.sync_api import expect, sync_playwright

PORT = 8599
OUT = Path(os.environ.get("SHOTS", "website-shots"))
# A pull request's page soon builds itself from main's own copy, which can still have the earlier seven agents.
AGENT_CARDS = (10,) if os.environ.get("GITHUB_REF", "") == "refs/heads/main" else (7, 10)
HIDDEN = re.compile(r"\bV(?:8|9|[1-5]\d)\b|Studio|Unlock|Upgrade|Traceback|Error", re.I)
SCREENS = (("home", None, "Pick your"), ("highlights", '#main button:has-text("All prediction highlights")', "Prediction highlights"), ("matches", "#nav button:nth-child(2)", "Matches"),
           ("one-game", "#nav button:nth-child(3)", "1 game"),
           ("score-previous-date", '#main button[aria-label="Previous date"]', "Top exact score"),
           ("one-game-results", '#main button:has-text("Finished matches")', "Top exact score"),
           ("daily-results", '#main button:has-text("Daily pick")', "Daily pick · 7 scores"),
           ("five-doubles", ".modes button:nth-child(2)", "Exact 5 doubles"),
           ("win-draw-lose", ".modes button:nth-child(3)", "Win, draw or lose"),
           ("wdl-previous-date", '#main button[aria-label="Previous date"]', "Full time"),
           ("win-draw-results", '#main button:has-text("Finished matches")', "Finished matches"),
           ("agents-home", "#nav button:nth-child(1)", "Real results so far"),
           ("agents", '#main button:has-text("Agents")', "Football data"),
           ("archive-home", "#nav button:nth-child(1)", "Pick your"),
           ("archive", '#main button:has-text("All prediction records")', "All prediction records"))


def check_code_status(browser):
    """A saved code check can predate the running site. Equality cannot tell which is newer."""
    page = browser.new_page(offline=True)
    page.goto(Path("matchday_web/index.html").resolve().as_uri())
    value = page.locator("#main .reviewrow").filter(has_text="Website code").locator("b")
    agents = {"available": True, "agents": [], "issues": [], "messages": [], "improvements": []}
    for match, label in ((False, "Differs from last check"), (True, "Matches last check"), (None, "Not checked")):
        data = {"days": [], "games": [], "doubles": [], "agents": {**agents, "newest_code": match}}
        page.evaluate("args => window.postMessage({type: 'streamlit:render', args}, '*')",
                      {"data": data, "view": "agents"})
        expect(value).to_have_text(label)
    page.close()


def check_double_dates(frame, device, problems):
    """An edge selection must not pin the date strip when browsing other days."""
    days = frame.locator('#main .days button[aria-pressed]')
    earlier = frame.locator('#main button[aria-label="Earlier days"]')
    later = frame.locator('#main button[aria-label="Later days"]')
    if not earlier.count() or not later.count():
        problems.append(f"{device}: missing doubles date arrows for the saved history")
        return
    steps = [("Earlier days", earlier, days.last), ("Later days", later, days.first)]
    if earlier.is_disabled():
        steps.reverse()
    for label, arrow, edge in steps:
        edge.click()
        if not arrow.count() or arrow.is_disabled():
            problems.append(f"{device}: {label} unavailable after selecting the edge date")
            return
        before = days.all_text_contents()
        arrow.click()
        if days.all_text_contents() == before:
            problems.append(f"{device}: {label} did not move the doubles dates")


def archive_winner(frame, device, problems):
    """The historical win moves down the archive as new matches finish."""
    pages = 0
    while True:
        winning = frame.locator("section.card").filter(has_text="2026-12-10").filter(has_text="Gateshead")
        if winning.count():
            if winning.count() != 1 or not all(term in winning.inner_text() for term in
                                                ("Halifax", "Southampton", "Burnley", "1-1", "Win")):
                problems.append(f"{device}: archived strong-team result missing or ambiguous")
                return
            winning.locator("summary").click()
            if "1-1 & 1-1 ✓" not in winning.inner_text():
                problems.append(f"{device}: archived winning line missing")
            return
        more = frame.locator("#main .pager button").last
        if not more.count() or more.is_disabled() or pages >= 50:
            problems.append(f"{device}: archived strong-team win not found after {pages+1} pages")
            return
        more.click()
        pages += 1


def check_outcome_highlight(browser):
    """A narrower lead than the displayed precision must survive on both screens."""
    page = browser.new_page(offline=True, reduced_motion="reduce")
    page.goto(Path("matchday_web/index.html").resolve().as_uri())
    game = {"id": "1", "day": "2026-12-20", "ko": "2026-12-19T15:00:00Z",
            "home": "North", "away": "South", "top": [["1-1", 12]], "hda": [37, 26, 37],
            "locked": True, "outcome_pick": "loss", "state": "done", "final": "3-4", "won": False}
    data = {"days": [game["day"]], "focus": game["day"], "games": [game], "doubles": []}
    page.evaluate("args => window.postMessage({type: 'streamlit:render', args}, '*')",
                  {"data": data, "view": "score"})
    expect(page.locator("#main .split .y")).to_have_text("Away 37%")
    page.get_by_role("button", name="Win/draw", exact=True).click()
    expect(page.locator("#main .wrow .three .y em")).to_have_text("South")
    page.close()


def check_finished_matches(browser):
    """One fixture can miss the top score but hit both the daily seven and the away pick."""
    page = browser.new_page(offline=True, reduced_motion="reduce", viewport={"width": 390, "height": 844})
    page.goto(Path("matchday_web/index.html").resolve().as_uri())
    scores = [[s, 10] for s in ("1-1", "0-1", "1-2", "1-0", "0-0", "2-1", "2-0")]
    game = dict(id="a", day="2026-12-20", ko="2026-12-19T15:00:00Z", league="League A",
                home="North", away="South", top=scores, hda=[37, 26, 37], locked=True,
                outcome_pick="loss", state="done", final="0-1", won=False)
    earlier = dict(game, id="b", day="2026-12-19", ko="2026-12-18T15:00:00Z", league="League B",
                   home="East", final="1-1", won=True, corrected_from="1-0")
    live = dict(game, id="c", state="live", final=None, won=None, live={"finished": True, "score": "1-1"})
    rows = [live, game, earlier, dict(game, id="d", state="void", final="void"), dict(game, id="e", locked=False)]
    data = dict(days=["2026-12-27"], focus="2026-12-27", games=[], highlight_games=rows, doubles=[],
                results=[dict(game, status="verified", won=True)], outcome_results=[["a", "loss", True], ["b", "draw", False]])
    page.evaluate("args => window.postMessage({type: 'streamlit:render', args}, '*')",
                  {"data": data, "view": "score"})
    def tap(name):
        page.get_by_role("button", name=name, exact=True).click(timeout=5000)

    cards = page.locator("#main .result-card")
    day = page.get_by_label("Choose date", exact=True)
    tap("Previous date")
    expect(day).to_have_value(game["day"])
    # The daily seven and the best exact prediction can grade differently for one fixture.
    expect(cards).to_have_count(2)
    expect(cards.first).to_contain_text("HIT")
    expect(cards.first.locator(".gold")).to_have_text("0–1")
    expect(cards.last).to_contain_text("MISS")
    expect(cards.last).to_contain_text("Predicted 1–1")
    cards.first.click()
    expect(page.locator(".fulltime")).to_contain_text("Daily pick · 7 scores · HIT")
    page.locator(".back-results").click()
    cards.last.click()
    expect(page.locator(".fulltime")).to_contain_text("Exact score · MISS")
    expect(page.locator(".grid8 [data-score]")).to_have_count(7)
    page.locator(".back-results").click()
    day.select_option(earlier["day"])
    expect(cards).to_have_count(1)
    expect(cards).to_contain_text("Corrected from 1–0")
    updated = dict(data, today=data["focus"], days=[data["focus"], "2026-12-28"])
    page.evaluate("args => window.postMessage({type: 'streamlit:render', args}, '*')",
                  {"data": updated, "view": "score", "date": game["day"]})
    expect(day).to_have_value(earlier["day"])
    tap("Finished matches")
    expect(cards).to_have_count(1)
    expect(cards).to_contain_text("East v South")
    tap("Predictions")
    tap("Next date")
    expect(day).to_have_value(game["day"])
    tap("Today")
    expect(day).to_have_value(data["focus"])
    tap("Finished matches")
    expect(cards).to_have_count(2)
    expect(cards.first).to_contain_text("MISS")
    expect(cards.first).to_contain_text("Predicted 1–1")
    expect(cards.first.locator(".chip")).to_have_text("0–1")
    page.get_by_label("All dates").select_option("2026-12-19")
    expect(cards).to_have_count(1)
    expect(cards).to_contain_text("Corrected from 1–0")
    tap("Daily pick · 7 scores")
    expect(cards).to_have_count(1)
    expect(cards).to_contain_text("HIT")
    expect(cards.locator(".tag")).to_have_count(7)
    expect(cards.locator(".gold")).to_have_text("0–1")
    tap("Predictions")
    tap("Win/draw")
    # No past date is in the fixture calendar. The arrows must use the saved
    # outcomes, including when a new data snapshot arrives on an open page.
    tap("Previous date")
    expect(day).to_have_value(game["day"])
    expect(page.locator(".wrow .note")).to_contain_text("Full time 0–1 · Predicted South · Result South · HIT")
    expect(page.locator(".wrow .three .y em")).to_have_text("South")
    tap("Previous date")
    expect(day).to_have_value(earlier["day"])
    expect(page.locator(".wrow .note")).to_contain_text("MISS · Corrected from 1–0")
    expect(page.get_by_role("button", name="Previous date")).to_be_disabled()
    page.evaluate("args => window.postMessage({type: 'streamlit:render', args}, '*')",
                  {"data": updated, "view": "wdl", "date": game["day"]})
    expect(day).to_have_value(earlier["day"])
    tap("Next date")
    expect(day).to_have_value(game["day"])
    day.select_option(earlier["day"])
    tap("Finished matches")
    expect(cards).to_have_count(1)
    expect(cards).to_contain_text("East v South")
    tap("Predictions")
    tap("Today")
    expect(day).to_have_value(data["focus"])
    tap("Finished matches")
    expect(cards).to_have_count(2)
    expect(cards.first).to_contain_text("HIT")
    expect(cards.first).to_contain_text("Predicted South · Result South")
    page.get_by_label("All leagues").select_option("League B")
    expect(cards).to_have_count(1)
    expect(cards).to_contain_text("MISS")
    expect(cards).to_contain_text("Predicted South · Result Draw")
    tap("Predictions")
    expect(page.locator("#main h1")).to_have_text("Win, draw or lose")
    tap("5 doubles")
    expect(page.locator("#main .history-link")).to_have_count(0)
    page.reload()
    page.evaluate("args => window.postMessage({type: 'streamlit:render', args}, '*')",
                  {"data": updated, "view": "score", "date": earlier["day"]})
    expect(day).to_have_value(earlier["day"])
    expect(cards).to_have_count(1)
    expect(cards).to_contain_text("East v South")
    page.reload()
    page.evaluate("args => window.postMessage({type: 'streamlit:render', args}, '*')",
                  {"data": updated, "view": "wdl", "date": game["day"]})
    expect(day).to_have_value(game["day"])
    expect(page.locator(".wrow .note")).to_contain_text("Full time 0–1")
    page.close()


def locked_and_running():
    """The day of an official double that is locked and not settled yet, from the saved records."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from datetime import datetime, timedelta, timezone
    import matchday_site
    after = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    return next((d["day"] for d in matchday_site.build(history=False)["doubles"]
                 if d["locked"] and d["status"] in ("locked", "pending") and d["ko"] > after), None)


V68_SCREENS = {"Double 5": ("V68 Double 5", "Official V65 prediction", "next seven days"), "Matches": ("Match", "research"), "Models": ("V63 to V68 model comparison", "Model experiment centre"), "Record": ("Accuracy", "Can V68 replace V65?", "Historical results", "Backtesting"),
               "System": ("AI agent live status", "API health", "Database health", "System monitoring", "Telegram notifications")}


def check_v68(browser, problems):
    """The V68 testing engine's page: every part opens, fits the screen, and says that V65 stays the official pick."""
    for device, width, height in (("phone", 390, 844), ("laptop", 1440, 900)):
        page = browser.new_page(viewport={"width": width, "height": height})
        page.on("pageerror", lambda e: problems.append(f"V68 script error: {e}"))
        page.on("response", lambda r: r.status >= 400 and "ziczac_v68" in r.url and problems.append(f"V68: missing page file: {r.url}"))
        page.goto(f"http://localhost:{PORT}/?view=v68", wait_until="domcontentloaded")
        handle = page.wait_for_selector('iframe[title*="ziczac_v68"]', timeout=120000)
        frame = handle.content_frame()
        frame.wait_for_selector("#main h1", timeout=90000)
        box = handle.bounding_box()
        if not box or box["x"] or box["y"] or abs(box["width"] - width) > 1 or abs(box["height"] - height) > 1:
            problems.append(f"{device}: the V68 page does not fill the screen: {box}")
        for name, words in V68_SCREENS.items():
            frame.locator("#nav button", has_text=name).click()
            page.wait_for_timeout(500)
            text = frame.inner_text("#main")
            page.screenshot(path=OUT / f"{device}-v68-{name.split()[0].lower()}.png")
            missing = [w for w in (*words, "V65, which stays the official pick", "1800 858 858") if w not in text]
            if missing:
                problems.append(f"{device} V68 {name}: missing {missing}")
            if re.search(r"undefined|NaN|\[object|Traceback", text):
                problems.append(f"{device} V68 {name}: shows an unfinished value")
            if frame.evaluate("document.documentElement.scrollWidth - innerWidth") > 1:
                problems.append(f"{device} V68 {name}: too wide")
        days = frame.locator("#nav button", has_text="Double 5")
        days.click()
        other = frame.locator('.days button[aria-pressed="false"]').first
        if other.count():
            want = other.inner_text().split("\n")[0]
            other.click()
            frame.locator('.days button[aria-pressed="true"]', has_text=want).wait_for(timeout=30000)
        print(device, "V68 page opened, all five parts")
        page.close()


V69_WORDS = ("V69 Testing Engine", "Testing engine. V65 is the official pick.", "Today's card", "Tomorrow's", "V69's live record", "Beside V65 and V68", "Days without a card", "Replays, not live results",
             "1,334 of 8,469", "53 of 320", "43 of 297", "7 won, stated 11.4%, needed 13.4% to break even", "Most cards lose.", "Gambling Help: 1800 858 858.")


def check_v69(browser, problems):
    """The V69 testing engine's page: it opens, fits the screen, and keeps the replay numbers and the warning in sight."""
    for device, width, height in (("phone", 390, 844), ("laptop", 1440, 900)):
        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto(f"http://localhost:{PORT}/?view=v69", wait_until="domcontentloaded")
        page.wait_for_selector("text=How it works", timeout=120000)
        page.wait_for_timeout(1000)
        main = page.locator('[data-testid="stMain"]')
        text = main.inner_text()
        page.screenshot(path=OUT / f"{device}-v69.png")
        missing = [w for w in V69_WORDS if w not in text]
        if missing:
            problems.append(f"{device} V69: missing {missing}")
        if re.search(r"undefined|\bnan\b|\bNone\b|Traceback|Error", text):
            problems.append(f"{device} V69: shows an unfinished value or an error")
        if main.evaluate("e => e.scrollWidth - e.clientWidth") > 1 or page.evaluate("document.documentElement.scrollWidth - innerWidth") > 1:
            problems.append(f"{device} V69: too wide")
        print(device, "V69 page opened")
        page.close()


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
            browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None)
            check_outcome_highlight(browser)
            check_finished_matches(browser)
            check_v68(browser, problems)
            check_v69(browser, problems)
            for device, width, height in (("phone", 390, 844), ("laptop", 1440, 900)):
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2 if width < 500 else 1)
                page.on("pageerror", lambda e: problems.append(f"script error: {e}"))
                page.on("response", lambda r: r.status >= 400 and "ziczac_matchday" in r.url and problems.append(f"missing page file: {r.url}"))
                page.on("request", lambda r: re.match(r"https?://(?!localhost)", r.url) and "ziczac_matchday" in (r.frame.url if r.frame else "") and
                        problems.append(f"the page asked another website for {r.url}"))
                page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
                handle = page.wait_for_selector('iframe[title*="ziczac_matchday"]', timeout=90000)
                frame = handle.content_frame()
                frame.wait_for_selector("#main .tiles, #main .empty", timeout=60000)
                box = handle.bounding_box()
                print(device, "site area", box)
                if not box or box["x"] or box["y"] or abs(box["width"] - width) > 1 or abs(box["height"] - height) > 1:
                    problems.append(f"{device}: the site does not fill the screen: {box}")
                frame.wait_for_selector("#splash", state="detached", timeout=15000)   # the opening screen always leaves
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
                    if name == "agents" and frame.locator(".agent").count() not in AGENT_CARDS:
                        problems.append(f"{device}: expected ten independent agent cards")
                    if name in ("score-previous-date", "wdl-previous-date"):
                        selected = frame.locator(".prediction-days button[aria-pressed=true]")
                        expect(selected).to_be_in_viewport()
                        if name == "score-previous-date":
                            result = frame.locator(".match-grid .result-card").first
                            expect(result).to_contain_text(re.compile("HIT|MISS"))
                            expect(result.locator(".chip")).to_have_text(re.compile(r"\d+–\d+"))
                        else:
                            expect(frame.locator(".wrow .note").first).to_contain_text(re.compile(r"Full time .+ (HIT|MISS)"))
                        print(device, name, frame.locator(".prediction-calendar select").input_value())
                    if name.endswith("-results") and not frame.locator("#main .result-card .chip").count():
                        problems.append(f"{device} {name}: no verified scores in the saved history")
                    if name in ("agents", "five-doubles") and Path("data/zz_agents/exact_five/registration.json").exists():
                        if frame.locator(".five-study").count() != 1 or "Double 5 research" not in text:
                            problems.append(f"{device} {name} missing the five-line study")
                        else:
                            print(device, name, "five-line study is visible")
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
                        archive_winner(frame, device, problems)
                    if name == "five-doubles":
                        running = locked_and_running()
                        if running and "Locked" not in frame.locator("#main .dbl .tag").first.inner_text():
                            problems.append(f"{device}: the doubles page does not open on the locked pick of {running}")
                        # The engine's name belongs in this one panel (owner, 18 Dec 2026) and nowhere else.
                        panel = frame.locator(".pickstatus")
                        if panel.count():
                            shown = panel.first.inner_text()
                            if "Prediction engine" not in shown or "Last update" not in shown:
                                problems.append(f"{device}: the pick details are incomplete")
                            text = text.replace(shown, "")
                        check_double_dates(frame, device, problems)
                    if name != "archive" and HIDDEN.search(text):
                        problems.append(f"{device} {name}: shows '{HIDDEN.search(text).group()}'")
                    if wide > 1:
                        problems.append(f"{device} {name}: {wide}px too wide")
                outside = page.inner_text("body")
                if re.search(r"Studio|Unlock|Upgrade|Traceback|Error", outside, re.I):
                    problems.append(f"{device}: page around the site shows '{HIDDEN.search(outside).group()}'")
                page.close()
            check_code_status(browser)
            browser.close()
    finally:
        server.terminate()
    print("\n".join(problems) or "Website check passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
