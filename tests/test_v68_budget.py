"""Claude costs at most $5 a UTC day. For more the owner is asked on GitHub, and only his own answer allows it."""
from datetime import timedelta
import json
from pathlib import Path

import pytest
import requests

import claude_costs as money
import v68_ai as ai
import v68_budget as B
import v68_config as C
import v68_helper as H
import v68_unofficial as U
from test_v68_helper import KEY, Claude, gap, work                                         # noqa: F401
from v68_world import DAY, LOCK, ticking                                                   # noqa: F401

ME = "ZicZac-hub"
ENV = {**KEY, "GH_TOKEN": "secret-token", "GITHUB_REPOSITORY": f"{ME}/scorepredict-ai"}
TODAY, BEFORE, NEXT = (((LOCK + timedelta(days=n)).date().isoformat()) for n in (0, -1, 1))
FIX = {"home_team": "Alpha", "away_team": "Beta", "fixture_id": "7"}
WAITING = [("line-ups", DAY, FIX, 1), ("news", DAY, {**FIX, "first": True}, 1)]


class GitHub:
    """Issues and comments of one repository, as GitHub's own interface gives them."""

    def __init__(self, down=()):
        self.issues, self.comments, self.sent, self.down = [], [], [], set(down)

    def __call__(self, method, path, body=None):
        self.sent.append((method, path, body))
        if method in self.down:
            raise requests.ConnectionError("no answer, secret-token")
        if method == "GET" and path.startswith("issues?"):
            assert "github-actions%5Bbot%5D" in path and "state=open" in path
            return [i for i in self.issues if i["state"] == "open"]
        if method == "POST" and path == "issues":
            self.issues.append({"number": 600 + len(self.issues), "html_url": f"https://github.com/{ME}/scorepredict-ai/issues/{600 + len(self.issues)}", "state": "open", **body})
            return self.issues[-1]
        issue = next(i for i in self.issues if path.startswith(f"issues/{i['number']}"))
        if path.endswith("comments") and method == "POST":
            return self.say(body["body"], "github-actions[bot]", "NONE", issue["number"])
        if "/comments" in path:
            return [c for c in self.comments if c["issue"] == issue["number"]]
        if method == "PATCH":
            issue.update(body)
        return issue

    def say(self, text, login=ME, role="OWNER", issue=None):
        self.comments.append({"id": 9000 + len(self.comments), "issue": issue or self.issues[-1]["number"], "body": text, "user": {"login": login}, "author_association": role, "html_url": "https://github.com/x"})
        return self.comments[-1]

    def told(self):
        return [c["body"] for c in self.comments if c["user"]["login"] == "github-actions[bot]"]


def spend(root, dollars, day=TODAY):
    C.write(ai.state_path(root), {"services": {}, "spent": {day: dollars}, "questions": {}})


@pytest.fixture
def asked(tmp_path):
    spend(tmp_path, 4.2)
    hub = GitHub()
    assert B.ask(tmp_path, LOCK, ENV, WAITING, hub) == ["the owner was asked for more than $5.00"]
    return tmp_path, hub


# ------------------------------------------------------------------ the question

def test_he_is_asked_once_with_what_it_is_for_and_how_to_answer(asked):
    root, hub = asked
    issue = hub.issues[0]
    assert issue["assignees"] == [ME] and "$5.00" in issue["title"] and TODAY in issue["title"]
    for words in ("$4.20", "Line-ups: Alpha v Beta", "Injuries, suspensions and goalkeepers: Alpha v Beta", "`yes`: up to $7.00", "`no`", "at most 20", "(Sydney)", f"@{ME}"):
        assert words in issue["body"], words
    assert B.ask(root, LOCK + timedelta(minutes=4), ENV, WAITING, hub) == [] and len(hub.issues) == 1
    assert ai.day_record(root, TODAY)["question"] == {"state": "asked", "suggested": 7., "address": issue["html_url"], "asked_at": LOCK.isoformat()}
    assert ai.day_record(root, TODAY)["limit"] == 5.                                       # asking alone allows nothing


def test_nothing_is_asked_without_a_waiting_question_or_a_way_to_reach_him(tmp_path):
    hub = GitHub()
    assert B.ask(tmp_path, LOCK, ENV, [], hub) == [] and hub.sent == []
    assert "cannot be asked" in B.ask(tmp_path, LOCK, KEY, WAITING)[0] and B.rows(tmp_path) == {} and B.listen(tmp_path, LOCK, KEY) == []


def test_a_question_that_was_sent_but_not_written_down_is_taken_up_again(asked):
    root, hub = asked
    B.path_of(root).unlink()
    B.ask(root, LOCK + timedelta(minutes=5), ENV, WAITING, hub)
    assert len(hub.issues) == 1 and B.rows(root)[TODAY]["issue"] == 600


def test_the_day_ends_at_eleven_in_sydneys_summer_and_ten_in_winter():
    assert B.ends("2026-12-31") == "11:00 on 1 January (Sydney)" and B.ends("2026-07-31") == "10:00 on 1 August (Sydney)"


# ------------------------------------------------------------------ his answer

@pytest.mark.parametrize("text, limit", [("yes", 7.), ("Yes please!", 7.), ("OK", 7.), ("8", 8.), ("$12", 12.), ("yes, up to $9.50 today", 9.5), ("10 dollars", 10.), ("\n  `8`\n\nOn Thu, 31 Dec 2026 GitHub wrote:\n> - `no`: it stays", 8.), ("20", 20.)])
def test_his_yes_or_number_lifts_this_day_only(asked, text, limit):
    root, hub = asked
    hub.say(text)
    assert "allowed" in B.listen(root, LOCK + timedelta(minutes=4), ENV, hub)[0]
    assert money.day_limit(root, TODAY) == limit and money.day_limit(root, NEXT) == money.day_limit(root, BEFORE) == 5.
    assert ai.limit(root, TODAY) == pytest.approx(limit - money.SHARES["V65"]) and ai.limit_before_a_lock(root, TODAY) == pytest.approx(limit)
    assert H.ceiling(root, TODAY, "news") == pytest.approx(H.CEILING["news"] + limit - 5.) and money.panel_limit(root/"llm_research", TODAY) == pytest.approx(money.SHARES["V65"])
    assert hub.issues[0]["state"] == "closed" and f"${limit:.2f}" in hub.told()[-1] and ai.day_record(root, TODAY)["limit"] == limit


@pytest.mark.parametrize("text", ["no", "No thanks.", "stop"])
def test_his_no_ends_the_asking_for_that_day(asked, text):
    root, hub = asked
    hub.say(text)
    B.listen(root, LOCK + timedelta(minutes=4), ENV, hub)
    assert money.day_limit(root, TODAY) == 5. and hub.issues[0]["state"] == "closed" and B.ask(root, LOCK + timedelta(minutes=8), ENV, WAITING, hub) == [] and len(hub.issues) == 1
    B.ask(root, LOCK + timedelta(days=1), ENV, WAITING, hub)
    assert len(hub.issues) == 2                                                            # the next day he may be asked again


@pytest.mark.parametrize("text", ["500", "4", "5", "0", "-8", "yes but not more than 6", "no more than 8", "maybe", "yes 8 or 9", "1e3", "8 per question", "", "nan", "👍"])
def test_anything_else_allows_nothing_and_is_answered_once(asked, text):
    root, hub = asked
    hub.say(text)
    for n in (4, 8):
        B.listen(root, LOCK + timedelta(minutes=n), ENV, hub)
    assert money.day_limit(root, TODAY) == 5. and hub.issues[0]["state"] == "open" and len(hub.told()) == 1 and "stays $5.00" in hub.told()[0]
    hub.say("yes")
    B.listen(root, LOCK + timedelta(minutes=12), ENV, hub)
    assert money.day_limit(root, TODAY) == 7.


@pytest.mark.parametrize("login, role", [("stranger", "NONE"), ("stranger", "CONTRIBUTOR"), ("helper", "COLLABORATOR"), ("ZicZac-hub-", "NONE"), (ME, "NONE"), ("stranger", "OWNER"), ("github-actions[bot]", "NONE")])
def test_nobody_else_can_allow_or_refuse_anything(asked, login, role):
    root, hub = asked
    for text in ("yes", "20", "no"):
        hub.say(text, login, role)
    assert "waiting" in B.listen(root, LOCK + timedelta(minutes=4), ENV, hub)[0]
    assert money.day_limit(root, TODAY) == 5. and B.rows(root)[TODAY]["state"] == "asked"


def test_closing_the_question_without_a_word_is_no_permission(asked):
    root, hub = asked
    hub.issues[0]["state"] = "closed"
    B.listen(root, LOCK + timedelta(minutes=4), ENV, hub)
    assert money.day_limit(root, TODAY) == 5. and B.rows(root)[TODAY]["state"] == "refused"


def test_a_day_without_an_answer_ends_and_its_question_is_closed(asked):
    root, hub = asked
    B.listen(root, LOCK + timedelta(days=1), ENV, hub)
    assert B.rows(root)[TODAY]["state"] == "no answer" and hub.issues[0]["state"] == "closed"
    hub.say("20", issue=600)                                                               # too late: that day is over, the new one has its own limit
    B.listen(root, LOCK + timedelta(days=1, minutes=5), ENV, hub)
    assert money.day_limit(root, TODAY) == money.day_limit(root, NEXT) == 5.


def test_when_the_allowed_money_is_used_as_well_he_is_asked_again_and_keeps_what_he_allowed(asked):
    root, hub = asked
    hub.say("8")
    B.listen(root, LOCK + timedelta(minutes=4), ENV, hub)
    spend(root, 7.2)
    B.ask(root, LOCK + timedelta(minutes=8), ENV, WAITING, hub)
    assert len(hub.issues) == 2 and "more than $8.00" in hub.issues[1]["title"] and money.day_limit(root, TODAY) == 8.
    hub.say("yes")
    B.listen(root, LOCK + timedelta(minutes=12), ENV, hub)
    assert money.day_limit(root, TODAY) == 10.
    hub.issues.clear()
    row = B.rows(root)[TODAY]
    B.keep(root, TODAY, {**row, "limit": money.MOST_A_DAY})
    assert B.ask(root, LOCK + timedelta(minutes=16), ENV, WAITING, hub) == [] and hub.issues == []


# ------------------------------------------------------------------ faults

def test_when_github_does_not_answer_nothing_is_allowed_and_the_token_is_never_written(tmp_path):
    spend(tmp_path, 4.2)
    hub = GitHub(down=("POST",))
    words = B.ask(tmp_path, LOCK, ENV, WAITING, hub)
    assert "could not be asked (ConnectionError)" in words[0] and B.rows(tmp_path) == {}
    hub.down = set()
    B.ask(tmp_path, LOCK + timedelta(minutes=4), ENV, WAITING, hub)
    hub.say("yes")
    hub.down = {"GET"}
    words += B.listen(tmp_path, LOCK + timedelta(minutes=8), ENV, hub)
    assert money.day_limit(tmp_path, TODAY) == 5. and "could not be read" in words[-1]
    hub.down = {"POST", "PATCH"}                                                           # his answer is read, the thank-you fails
    words += B.listen(tmp_path, LOCK + timedelta(minutes=12), ENV, hub)
    assert money.day_limit(tmp_path, TODAY) == 7. and hub.issues[0]["state"] == "open"
    hub.down = set()
    B.listen(tmp_path, LOCK + timedelta(minutes=16), ENV, hub)
    assert hub.issues[0]["state"] == "closed" and len(hub.told()) == 1 and "closing" not in B.rows(tmp_path)[TODAY]
    assert "secret-token" not in " ".join(words) + B.path_of(tmp_path).read_text()


@pytest.mark.parametrize("row", [{"limit": 8.}, {"limit": 8., "allowed_by": ME}, {"limit": 500., "allowed_by": ME, "allowed_at": "x"}, {"limit": 3., "allowed_by": ME, "allowed_at": "x"}, {"limit": True, "allowed_by": ME, "allowed_at": "x"}, {"limit": "8", "allowed_by": ME, "allowed_at": "x"}, {"limit": None}, "8", None])
def test_a_damaged_or_incomplete_permission_counts_for_nothing(tmp_path, row):
    path = tmp_path/"v68/usage/claude_budget.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"days": {TODAY: row}}))
    assert money.day_limit(tmp_path, TODAY) == 5. and money.extra(tmp_path, TODAY) == 0.
    path.write_text('{"days": {"' + TODAY + '": {"limit": NaN, "allowed_by": "x", "allowed_at": "x"}}}')
    assert money.day_limit(tmp_path, TODAY) == 5.
    path.write_text("not json")
    assert money.day_limit(tmp_path, TODAY) == 5. and B.rows(tmp_path) == {}


def test_github_is_reached_only_for_a_real_repository_and_with_a_token():
    assert B.github({}) is None and B.github({"GH_TOKEN": "t"}) is None and B.github({"GH_TOKEN": "t", "GITHUB_REPOSITORY": "a/b/../c"}) is None and callable(B.github(ENV))


# ------------------------------------------------------------------ inside the worker

def test_the_worker_asks_waits_and_goes_on_after_his_yes(gap, monkeypatch):                # noqa: F811
    root, _, rec = gap
    hub, at = GitHub(), C.utc(rec["first_kickoff"]) - timedelta(minutes=51)                # the line-ups are due
    monkeypatch.setattr(B, "github", lambda env: hub if env.get("GH_TOKEN") else None)
    day = at.date().isoformat()
    spend(root, ai.limit(root, day) - .05, day)

    def step(minutes):
        claude, now = Claude(), at + timedelta(minutes=minutes)
        w = work(root, now, claude, ENV)
        got = U.step(root, w.clock, ENV, claude, None, [DAY], None, w.s, lambda: w.scores)
        return claude, got
    claude, got = step(0)
    assert claude.sent == [] and "the owner was asked for more than $5.00" in got["words"] and "Line-ups" in hub.issues[0]["body"]
    claude, got = step(4)
    assert claude.sent == [] and len(hub.issues) == 1 and any("waiting for the owner" in x for x in got["words"])
    hub.say("yes")
    claude, got = step(8)
    assert any("announced" in b["messages"][0]["content"] for b in claude.sent) and money.day_limit(root, day) == 7.
    assert ai.day_record(root, day)["total"] <= 7. and hub.issues[0]["state"] == "closed"


def test_he_is_not_asked_when_the_money_is_only_kept_for_the_line_ups(gap, monkeypatch):   # noqa: F811
    root, _, rec = gap
    hub = GitHub()
    monkeypatch.setattr(B, "github", lambda env: hub)
    spend(root, H.CEILING["news"] - .01)
    now = LOCK + timedelta(minutes=2)
    w = work(root, now, Claude(), ENV)
    U.step(root, w.clock, ENV, Claude(), None, [DAY], None, w.s, lambda: w.scores)
    assert hub.issues == [] and not H.used_up(root, TODAY, "prices") and H.affordable(root, TODAY, "prices") == 0


def test_the_workflow_may_ask_and_gives_the_token_to_the_worker_alone():
    text = (Path(B.__file__).parent/".github/workflows/v68-testing.yml").read_text(encoding="utf-8")
    assert "issues: write" in text and text.count("GH_TOKEN: ${{ github.token }}") == 2
