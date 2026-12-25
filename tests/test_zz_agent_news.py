"""The news agent: only sourced names, a capped number of paid searches, and never near a score."""
from datetime import timedelta
from pathlib import Path

import pytest
import requests

import zz_agent_news as N
import zz_agent_worker as worker
import zz_agents as Z
from zz_agent_tools import Unavailable, read, utc, write

NOW = utc("2026-12-25T06:00:00Z")
KO = utc("2026-12-25T13:00:00Z")
F = {"fixture_id": "7", "home_team": "CA Bizertin", "away_team": "Progrès Sakiet Eddaïer", "kickoff_utc": KO.isoformat(), "league": "Ligue 1"}
ENV = {"GEMINI_API_KEY": "g", "GEMINI_MODEL": "gemini-x", "OPENAI_API_KEY": "o", "OPENAI_MODEL": "gpt-x"}
LINE = "OUT | CA Bizertin | Omar Faty | hamstring injury | 2026-12-24"
URL = "https://example.org/news"


class Reply:
    def __init__(self, body, code=200):
        self.body, self.status_code = body, code

    def json(self):
        return self.body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("refused", response=self)


def gemini(text, cited=None):
    ground = {"webSearchQueries": ["q"], "groundingChunks": [{"web": {"uri": URL, "title": "example.org"}}],
              "groundingSupports": [{"segment": {"text": cited}, "groundingChunkIndices": [0]}] if cited else []}
    return Reply({"candidates": [{"content": {"parts": [{"text": text}]}, "groundingMetadata": ground}]})


def openai(text, at=None):
    notes = [{"type": "url_citation", "start_index": at, "end_index": at + 3, "url": URL, "title": "Example"}] if at is not None else []
    return Reply({"output": [{"type": "web_search_call"}, {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": notes}]}]})


@pytest.fixture
def run(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(N, "targets", lambda root, now: [F])

    def go(now=NOW, env=ENV, answers=None):
        answers = answers or {"google": gemini(LINE, LINE), "openai": openai(LINE + " ([Example](" + URL + "))", len(LINE) + 2)}

        def post(url, **k):
            sent.append((url, k))
            return next(v for name, v in answers.items() if name in url)
        ctx = Z.Context(Z.Orchestrator(tmp_path, now=now, env=env), "zz-news", {"kind": "search"})
        return N.search(ctx, post=post), ctx
    return go, sent, tmp_path


def test_both_services_are_asked_and_a_sourced_name_is_kept_once(run):
    go, sent, root = run
    out, _ = go()
    assert out["metrics"]["services"] == {"gemini": "working", "openai": "working"} and len(sent) == 2
    assert sent[0][1]["json"].get("tools") and sent[1][1]["json"].get("tools")
    card = N.of(root, "7")
    assert [(x["player"], x["why"], x["services"], x["sources"][0][1]) for x in card["home"]] == [
        ("Omar Faty", "hamstring injury", ["gemini", "openai"], URL)] and card["away"] == []


@pytest.mark.parametrize("line, cited", [
    (LINE, None),                                                              # no page of its own
    (LINE, "Stade Tunisien won 1-0"),                                          # a page for something else
    ("Omar Faty is injured", "Omar Faty is injured"),                          # not the asked form
    ("OUT | Real Madrid | Omar Faty | knee | 2026-12-24",) * 2,                # another team
    ("OUT | CA Bizertin | Omar Faty | knee | 2026-08-01",) * 2,                # months old
    ("OUT | CA Bizertin | Omar Faty | knee | 2026-12-26",) * 2,                # reported in the future
])
def test_anything_without_its_own_recent_source_is_dropped(run, line, cited):
    go, _, root = run
    go(env={k: v for k, v in ENV.items() if "GEMINI" in k}, answers={"google": gemini(line, cited)})
    card = N.of(root, "7")
    assert card["home"] == card["away"] == []


def test_markup_and_links_never_reach_the_page():
    line = "OUT | CA Bizertin | <b>Omar Faty</b> | knee [x](javascript:alert(1)) | 2026-12-24"
    got = N.reports(line, [(line, "t", URL), (line, "bad", "javascript:alert(1)"), (line, "bad", "http://plain.example")], F, NOW)
    assert got[0]["sources"] == [["t", URL]] and "<" not in got[0]["player"] and "javascript" not in got[0]["why"]


def test_searches_are_spaced_and_capped(run, monkeypatch):
    go, sent, root = run
    go(); go(NOW + timedelta(minutes=10))
    assert len(sent) == 2                                   # seven hours before kick-off: every three hours
    go(KO - timedelta(minutes=100)); go(KO - timedelta(minutes=60))
    assert len(sent) == 6                                   # the last two hours: every half hour
    write(N.folder(root) / "usage.json", {"day": "2026-12-25", "searches": N.DAY_LIMIT})
    out, _ = go(KO - timedelta(minutes=20))
    assert len(sent) == 6 and out["metrics"]["searches_today"] == N.DAY_LIMIT


def test_a_billing_problem_is_named_and_not_repeated_every_time(run):
    go, sent, root = run
    broke = {"google": Reply({"error": {"message": "billing"}}, 402), "openai": Reply({"error": {"code": "invalid_api_key"}}, 401)}
    out, ctx = go(answers=broke)
    assert out["metrics"]["services"] == {"gemini": "billing_required", "openai": "invalid_or_expired_key"}
    assert [i["code"] for i in ctx.found] == ["news_search"] and N.of(root, "7") is None
    go(NOW + timedelta(hours=5, minutes=30), answers=broke)
    assert len(sent) == 2
    assert "hint" not in (N.folder(root) / "7.json").read_text() and '"g"' not in (N.folder(root) / "7.json").read_text()


def test_an_answer_without_a_search_is_not_a_search(run):
    go, _, root = run
    out, _ = go(answers={"google": Reply({"candidates": [{"content": {"parts": [{"text": LINE}]}}]}), "openai": Reply({"output": []})})
    assert set(out["metrics"]["services"].values()) == {"answered_without_searching"} and N.of(root, "7") is None


def test_without_a_key_it_says_it_could_not_run(run):
    with pytest.raises(Unavailable):
        run[0](env={})


def test_only_this_task_gets_the_ai_keys():
    env = {**ENV, "PATH": "x", "ANTHROPIC_API_KEY": "a", "API_FOOTBALL_KEY": "f"}
    assert set(ENV) <= set(worker.worker_env("zz-news", "search", env))
    assert not {"ANTHROPIC_API_KEY", "API_FOOTBALL_KEY"} & set(worker.worker_env("zz-news", "search", env))
    for agent, kind, *_ in Z.SCHEDULE:
        if agent != "zz-news":
            assert not set(ENV) & set(worker.worker_env(agent, kind, env))


def test_no_model_price_or_lock_reads_the_news():
    root = Path(N.__file__).parent
    readers = {p.name for p in root.glob("*.py") if "zz_agent_news" in p.read_text(encoding="utf-8")}
    assert readers == {"zz_agent_matches.py", "zz_agent_tasks.py"}
    assert read(root / "data" / "zz_agents" / "news" / "nothing.json") is None


@pytest.mark.parametrize("minutes", [0, 3, 30, 600])
def test_the_agents_page_can_show_every_agent_after_it_has_run(tmp_path, minutes):
    """25 Dec 2026: the page's status check knew only agents with a five-line task and failed on this one."""
    tasks = tuple({a: (a, k, m, o, t) for a, k, m, o, t in Z.SCHEDULE}.values())
    done = {(a, k): lambda ctx: {"summary": "done"} for a, k, *_ in tasks}
    o = Z.Orchestrator(tmp_path, now=NOW, env={}, handlers=done, schedule=tasks)
    assert o.tick(force=True)["ran"] == len(Z.AGENTS)
    seen = Z.control_centre(tmp_path, NOW + timedelta(minutes=minutes))["agents"]
    assert [a["id"] for a in seen] == list(Z.AGENTS) and all(a["status"] for a in seen)


def test_a_code_fault_is_shown_as_failed_but_in_plain_words(tmp_path):
    def broken(ctx):
        raise KeyError("zz-news")
    o = Z.Orchestrator(tmp_path, now=NOW, env={}, handlers={("zz-news", "search"): broken}, schedule=(("zz-news", "search", 5, 0, 75),))
    for minutes in (0, 5, 25):
        o.now = NOW + timedelta(minutes=minutes)
        o.fixed = True
        o.tick(force=True)
    card = next(a for a in Z.control_centre(tmp_path, o.now)["agents"] if a["id"] == "zz-news")
    assert card["status"] == "failed" and card["problem"] and "Error" not in card["problem"]
    assert "KeyError" in str(o.state["agents"]["zz-news"])                      # the record keeps the exact fault
    assert Z.in_words("no AI service is connected") == "no AI service is connected" and Z.in_words(None) is None
    assert Z.in_words("RuntimeError: worker stopped with exit code 1") == "worker stopped with exit code 1"
