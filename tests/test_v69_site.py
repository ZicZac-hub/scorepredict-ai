"""V69's page in a real Streamlit run: one card, V65 marked as the official pick, no score of a damaged record, no promise."""
from datetime import timedelta
import json
import re

import pytest
from streamlit.testing.v1 import AppTest

import v69_config as C
import v69_site as P
import v69_worker as W
from v69_world import DAY, finish, go, locked, low_limit, scores_of, world  # noqa: F401  low_limit works by being here

NIGHT = C.midnight(DAY)
HOUR, S20 = timedelta(hours=1), timedelta(seconds=20)


def page(root, moment):
    at = AppTest.from_string(f"""
import datetime, pathlib
import streamlit as st
import v69_site
class Clock(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime.datetime.fromisoformat({moment.isoformat()!r}).astimezone(tz)
v69_site.datetime = Clock
v69_site.render(st, pathlib.Path({str(root)!r}))
""", default_timeout=30).run()
    assert not at.exception
    return at


def text(at):
    return " ".join(re.sub(r"<style>.*?</style>", "", str(x.value), flags=re.S) for kind in ("title", "subheader", "markdown", "caption", "info", "warning", "error") for x in getattr(at, kind))


def always(words):
    for x in (P.TOP, P.NOTE, "1,334 of 8,469", "(15.8%)", "53 of 320", "(16.6%)", "43 of 297", "(14.5%)", "Card on 41 of 43 days, 7 won, stated 11.4%, needed 13.4% to break even", "Expect about 12 to 14 winning cards in 100", "69 of them won (14.0%)", "76 of 613 won (12.4%)", "41 of 579 won in 2025 and 2026 (7.1%)", "$72 to $88", "about 1,000 days", "3 of 39 cards won (7.7%)"):
        assert x in words, x
    assert not re.search(r"undefined|\bnan\b|\bNone\b|guarantee|sure win", words)


def test_the_locked_card(tmp_path):
    _, rec = locked(tmp_path)
    words = text(page(tmp_path, NIGHT + HOUR))
    always(words)
    assert words.count("<td>5</td>") == 1 and ">Locked</span>" in words and "Locked Sat 09 Jan, 00:00 Sydney" in words and f"Bookmaker: {rec['bookmaker']}" in words
    for f in rec["fixtures"]:
        assert f"{f['home_team']} v {f['away_team']}" in words and P.sydney(f["kickoff_utc"]) in words
    for line, c, o in zip(rec["lines"], rec["chances"], rec["odds"]):
        assert f'<td class="n">{100*c:.2f}%</td><td class="n">{o:.2f}</td>' in words and line[0] in words
    for label, value in (("Stated chance", f"{100*rec['coverage']:.1f}%"), ("Win rate needed to break even", f"{100*rec['needed_to_break_even']:.1f}%"), ("Expected return per $100", f"${rec['expected_back_per_100']:.0f}")):
        assert f"<b>{value}</b><small>{label}</small>" in words
    assert "Check first that your own account shows both matches" in words and "1 well-known leagues of Testland" in words
    assert "It begins with the first locked card" not in words and "0 of 0" in words             # the live record has no replay in it


def test_the_preview_is_clearly_not_locked(tmp_path):
    world(tmp_path)
    go(tmp_path, C.opens(DAY) + S20)
    at = page(tmp_path, C.opens(DAY) + HOUR)
    words = text(at)
    always(words)
    assert "Tomorrow's preview, not locked" in [x.value for x in at.subheader] and "Not locked, can change" in words and "It is not a card until it is locked" in words and ">Locked</span>" not in words
    assert f"V69 starts with the matches of {P.day_name(DAY)}" in words


def test_a_card_that_was_sealed_at_11_pm_is_not_called_a_preview(tmp_path):
    world(tmp_path, hours=0)
    go(tmp_path, C.early(DAY) + S20)
    at = page(tmp_path, C.early(DAY) + 10*S20)
    assert "Tomorrow's card" in [x.value for x in at.subheader] and ">Locked</span>" in text(at)


def test_during_the_night_it_says_that_it_tries_again(tmp_path):
    world(tmp_path, priced=lambda rows: [])
    go(tmp_path, NIGHT + S20)
    words = text(page(tmp_path, NIGHT + 2*S20))
    assert "Tried again every ten minutes until 4 am" in words and "has all five lines at Bet365" in words and "research only, not a card" in words


def test_a_day_without_a_card_says_why(tmp_path):
    world(tmp_path, priced=lambda rows: [])
    for moment in (NIGHT + S20, C.ends(DAY) + S20):
        go(tmp_path, moment)
    words = text(page(tmp_path, C.ends(DAY) + HOUR))
    always(words)
    assert words.count("No pair of two matches") == 1 and "no pair of two matches" in words and ">No card</span>" in words


def test_a_day_below_the_limit_says_so(tmp_path, monkeypatch):
    world(tmp_path)
    monkeypatch.setattr(C, "LEAST_CHANCE", .10)
    go(tmp_path, C.opens(DAY) + S20)
    words = text(page(tmp_path, C.opens(DAY) + HOUR))
    always(words)
    assert "has a stated chance of 8." in words and "At least 10% is needed" in words and "When the five lines have less than 10% together, there is no card that day" in words


@pytest.mark.parametrize("line, word", [(1, "won"), (None, "lost")])
def test_the_result_and_the_record(tmp_path, line, word):
    rows, rec = locked(tmp_path)
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][line] if line is not None else ["7-6", "6-7"]), NIGHT + 12*HOUR)
    go(tmp_path, NIGHT + 13*HOUR)
    words = text(page(tmp_path, NIGHT + 13*HOUR))
    always(words)
    assert f'<span class="state {word}">{word.capitalize()}</span>' in words and words.count("class=hit") == int(line is not None) and f"<b>{int(line is not None)} of 1</b>" in words


def test_the_comparison_says_who_won_on_the_same_days(tmp_path):
    from test_v69_results import MISS, others
    rows, rec = locked(tmp_path)
    others(tmp_path, rec, v65=MISS)
    finish(tmp_path, DAY, rows, scores_of(rec, rec["lines"][0]), NIGHT + 12*HOUR)
    go(tmp_path, NIGHT + 13*HOUR)
    words = text(page(tmp_path, NIGHT + 13*HOUR))
    assert '<tr><td>V65</td><td class=n>1</td><td class=n>1</td><td class=n>0</td><td class=n>1</td><td class=n>0</td></tr>' in words and "V69 against V65: between" in words and "exact paired test 1.00" in words and "V69 against V68" not in words


@pytest.mark.parametrize("name", ["decisions", "previews"])
def test_a_damaged_record_shows_no_scores(tmp_path, name):
    world(tmp_path)
    moment = NIGHT + S20 if name == "decisions" else C.opens(DAY) + S20
    go(tmp_path, moment)
    path = tmp_path/"v69"/name/f"{DAY}.json"
    rec = json.loads(path.read_text())
    lines = [["9-8", "8-9"]]*5
    path.write_text(json.dumps({**rec, "lines": lines} if name == "decisions" else {**rec, "card": {**rec["card"], "lines": lines}}))
    words = text(page(tmp_path, moment + S20))
    assert "9-8" not in words and "Line</th>" not in words and ("its scores are withheld" in words or name == "previews")


def test_damaged_settings_and_an_empty_store_are_no_crash(tmp_path):
    always(text(page(tmp_path, NIGHT)))
    world(tmp_path)
    (tmp_path/"v69/settings.json").write_text("{")
    assert "settings failed their check" in text(page(tmp_path, NIGHT))


def test_switched_off_the_saved_card_stays_readable(tmp_path):
    _, rec = locked(tmp_path)
    C.write(tmp_path, tmp_path/"v69/switch.json", {"mode": "off"})
    words = text(page(tmp_path, NIGHT + HOUR))
    assert "V69 is switched off. Saved records" in words and ">Locked</span>" in words and "V69 is switched off, so no card is made" in words and "The first preview comes" not in words


def test_a_changed_live_record_is_not_shown(tmp_path):
    locked(tmp_path)
    path = tmp_path/"v69/scoreboard.json"
    for text_ in (json.dumps({**json.loads(path.read_text()), "won": 57, "settled": 320}), '{"version": "v69-testing-1"}', "[]", "{"):
        path.write_text(text_)
        words = text(page(tmp_path, NIGHT + HOUR))
        assert "57 of 320" not in words and "It begins with the first locked card" in words


def test_a_name_cannot_put_code_on_the_page(tmp_path):
    _, rec = locked(tmp_path)
    bad = {**rec, "fixtures": [{**rec["fixtures"][0], "home_team": "<script>x</script>"}, rec["fixtures"][1]]}
    out = P.card_html({"day": DAY, "state": "locked", "card": bad, "why": ["<b>y</b>"], "grade": {}, "research_only": None, "issued": rec["issued"]})
    assert "<script>" not in out and "&lt;script&gt;" in out and "&lt;b&gt;y" in out


def test_the_door_and_the_link():
    from v67_world import REPO
    door, app = (REPO/"matchday_site.py").read_text(encoding="utf-8"), (REPO/"matchday_web/app.js").read_text(encoding="utf-8")
    assert 'st.query_params.get("view") == "v69"' in door and app.count("?view=v69") == 1 and "'V69 Testing Engine'" in app
    assert W.PLACE == "data/v69"
