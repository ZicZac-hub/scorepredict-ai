"""The V67 page in a real Streamlit run, on every section, and the texts it may show."""
from datetime import timedelta
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import v67_config as C
import v67_select as S
import v67_site
import v67_worker as W
from test_v67_worker import LOCK, locked, named, scores_for
from v67_world import DAY, MIDNIGHT, NAMING, REPO, finish


def page(root, at, section="pick"):
    return AppTest.from_string(f"""
import datetime, pathlib
import streamlit as st
import v67_site
class Clock(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime.datetime.fromisoformat({at.isoformat()!r}).astimezone(tz)
v67_site.datetime = Clock
st.query_params["section"] = {section!r}
v67_site.render(st, pathlib.Path({str(root)!r}))
""", default_timeout=30).run()


def text(at):
    return " ".join(str(x.value) for kind in ("markdown", "caption", "title", "info", "warning", "subheader") for x in getattr(at, kind))


def test_one_card_with_five_lines_after_the_lock(tmp_path):
    _, rec = locked(tmp_path)
    W.run(tmp_path, lambda: LOCK + timedelta(minutes=1), {}, only=["zz-critic"])
    at = page(tmp_path, LOCK + timedelta(minutes=2))
    assert not at.exception
    cards = [m.value for m in at.markdown if 'class="v67"' in m.value]
    assert len(cards) == 1 and cards[0].count("<tr") == 6 and "Raw estimate" in cards[0] and "Sydney" in cards[0]
    assert all(cards[0].count(f'">{x}</td>') for line in rec["lines"] for x in line)
    assert "The official pick is on the match centre" in text(at)
    assert [e.label for e in at.expander][:3] == ["Why these two matches", *(f"Research: {f['home_team']} v {f['away_team']}" for f in rec["fixtures"])]
    private = C.read(tmp_path / "v67/comparisons" / DAY / "lock.json")
    shown = {tuple(x) for x in rec["lines"]}
    others = {tuple(x) for r in private["rules"].values() for x in r["lines"]} - shown
    assert all(f'<td class="s">{a}</td><td class="s">{b}</td>' not in cards[0] for a, b in others)       # no second set anywhere


def test_a_naming_shows_no_score(tmp_path):
    named(tmp_path)
    at = page(tmp_path, NAMING + timedelta(minutes=5))
    card = next(m.value for m in at.markdown if 'class="v67"' in m.value)
    assert not at.exception and "Two matches chosen" in card and "<table" not in card and "The five scores lock" in card


@pytest.mark.parametrize("line, colour, word", [(0, "#1f9d55", "Won"), (None, "#d64545", "Lost")])
def test_a_verified_result_is_green_or_red(tmp_path, line, colour, word):
    rows, rec = locked(tmp_path)
    after = C.utc(rec["fixtures"][1]["kickoff_utc"]) + timedelta(hours=3)
    finish(tmp_path, rows, scores_for(rec, *(rec["lines"][line] if line is not None else ("7-6", "6-7"))), after - timedelta(minutes=5))
    W.run(tmp_path, lambda: after, {}, only=["zz-audit"])
    card = next(m.value for m in page(tmp_path, after).markdown if 'class="v67"' in m.value)
    assert colour in card and f">{word}<" in card and card.count("class=hit") == int(line is not None)


@pytest.mark.parametrize("section, want", [("accuracy", "Beside the other engines"), ("agents", "From each worker's own last report"), ("replay", "Replays of finished matches"), ("about", "It cannot change the official pick")])
def test_every_section_opens(tmp_path, section, want):
    locked(tmp_path)
    W.run(tmp_path, lambda: LOCK, {})
    at = page(tmp_path, LOCK, section)
    assert not at.exception and want in text(at)


@pytest.mark.parametrize("section", list(v67_site.SECTIONS))
def test_an_empty_store_is_no_error(tmp_path, section):
    from v67_world import settings
    settings(tmp_path)
    assert not page(tmp_path, MIDNIGHT, section).exception


def test_names_from_outside_cannot_add_markup(tmp_path):
    _, rec = locked(tmp_path)
    card = v67_site.card(tmp_path, DAY, LOCK)
    card["matches"][0]["home"] = "<script>alert(1)</script>"
    assert "<script>" not in v67_site.card_html(card)


def test_the_match_centre_leads_here_and_the_page_is_behind_the_same_gate():
    script = (REPO / "matchday_web/app.js").read_text(encoding="utf-8")
    assert "?view=v67" in script and "V67 Testing Engine" in script
    source = (REPO / "matchday_site.py").read_text(encoding="utf-8")
    assert 'get("view") == "v67"' in source
    app = (REPO / "app.py").read_text(encoding="utf-8")
    assert app.index("require_access(st)") < app.index("matchday_site.render(st)")


def test_phones_get_no_wide_layout():
    assert "@media(max-width:480px)" in v67_site.CSS and "max-width:760px" in v67_site.CSS


def test_the_workflow_is_v67s_own():
    flow = (REPO / ".github/workflows/v67-testing.yml").read_text(encoding="utf-8")
    assert "vars.V67_ENGINE != 'off'" in flow and "group: v67-testing" in flow and "workflow_dispatch" in flow and "schedule" in flow
    assert "GEMINI" not in flow and "OPENAI" not in flow and "ANTHROPIC" not in flow       # no paid AI request
    assert "v67_worker.py --watch" in flow and "v67_worker.py --check" in flow


def test_the_archive_keeps_v67(tmp_path):
    from archive_tools import integrity
    for name in ("decisions/2026-12-31.json", "nominations/2026-12-31.json", "combined/2026-12-31.json", "selections/2026-12-31.json", "comparisons/2026-12-31/lock.json", "comparisons/2026-12-31/T-60.json"):
        assert integrity.LOCKED.match("data/v67/" + name), name
    assert not integrity.LOCKED.match("data/v67/agents/zz-data.json") and not integrity.LOCKED.match("data/v67/results/2026-12-31.json")
    assert S.VERSION and Path(REPO / "archive_tools/history.py").read_text(encoding="utf-8").count("shadow/V67") == 1


def test_a_correction_is_shown_only_with_enough_of_its_own_evidence():
    import v67_results as R
    few = R.calibration({"settled": 12, "won": 1, "expected": 1.1, "range": None, "history": [{"day": f"2027-01-{n:02d}"} for n in range(1, 13)]})
    assert few["available"] is False and few["factor"] is None and "12 of 60 finished doubles on 12 of 28 days" in few["why"]
    crowd = R.calibration({"settled": 90, "won": 9, "expected": 7., "range": [.05, .18], "history": [{"day": "2027-01-01"}]*90})
    assert crowd["available"] is False                                                     # many doubles of one day are no evidence
    enough = R.calibration({"settled": 80, "won": 3, "expected": 8., "range": [.01, .1], "history": [{"day": C.later("2027-01-01", n)} for n in range(80)]})
    assert enough["available"] and enough["factor"] == round(13/18, 4)                    # pulled halfway back to what was stated


def test_the_card_says_why_there_is_no_correction_and_what_comes_next(tmp_path):
    import v67_agents as A
    from test_v67_worker import locked
    from v67_world import DAY, MIDNIGHT
    locked(tmp_path)
    W.run(tmp_path, lambda: MIDNIGHT + timedelta(minutes=4), {}, only=["zz-audit", "zz-pairs"])
    card = v67_site.card(tmp_path, DAY, MIDNIGHT + timedelta(minutes=5))
    page = v67_site.card_html(card)
    assert card["calibrated"] is None and "0 of 60 finished doubles" in page and "shadow, not official" in page
    assert v67_site.next_step(tmp_path, MIDNIGHT + timedelta(minutes=5)).startswith("Next: ")
