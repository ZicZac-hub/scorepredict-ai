"""One real question to Claude on GitHub, to see that its answer is accepted: the same request the outside panel sends about V65's pair.

    python scripts/claude_answer_check.py            at most once a UTC day, inside V65's share of the one daily limit

It writes ``data/llm_research/claude_check.json``: the accepted vote or the reason why there is none, how the answer ended and what it
cost. Never the text of the answer, the question or a key. The vote has no weight in any forecast.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import claude_costs as money                                                      # noqa: E402
import llm_research_panel as panel                                                # noqa: E402
import v65_panel                                                                  # noqa: E402
from zz_agent_tools import read, utc, write                                       # noqa: E402

FILE = "claude_check.json"


def match_of(root, now):
    """(the fixture, its stored facts) of V65's open pair, or of the pair it has named for today or tomorrow."""
    from zz_agent_shadow import open_pairs
    found = [t for targets, _ in open_pairs(root, now) for t in targets]
    for ahead in (0, 1, 2):
        named = read(root/"zz_agents"/"v65"/"nominations"/f"{(now + timedelta(days=ahead)).astimezone(panel.SYDNEY).date()}.json") or {}
        found += [{k: str(g[k]) for k in ("fixture_id", "home_team_id", "away_team_id", "kickoff_utc")} for g in named.get("games") or ()]
    for f in found:
        facts = v65_panel.facts(root, f, now) if utc(f["kickoff_utc"]) > now else None
        if facts:
            return f, facts
    return None, None


def run(root, now, env, post=None):
    """The saved check, or None when nothing was asked."""
    folder, day = Path(root)/"llm_research", now.date().isoformat()
    configured = panel.settings(env).get("claude")
    if not configured or (read(folder/FILE) or {}).get("day") == day:
        return None
    fixture, facts = match_of(Path(root), now)
    if not fixture:
        return None
    key, model = configured
    prompt = panel._briefing_text({**facts, "ai_prompt_format": "compact_v3"})
    dearest = money.most(model, len(prompt.encode("utf-8")), panel.CLAUDE_TOKENS)
    if money.of_panel(folder, day) + dearest > money.panel_limit(folder, day):
        return None
    note, out = {}, {"day": day, "at": now.isoformat(), "match": f"{facts['home_team']} v {facts['away_team']}", "fixture_id": fixture["fixture_id"], "kickoff_utc": fixture["kickoff_utc"], "model": model, "weight_in_any_forecast": 0}
    try:
        out.update(accepted=True, vote=panel.ask("claude", key, model, prompt, request=post, note=note))
    except (panel.requests.RequestException, ValueError, KeyError, TypeError) as exc:
        out.update(accepted=False, **panel.classify_provider_error(exc))
        if isinstance(exc, panel.requests.ReadTimeout):
            note["dollars"] = dearest
    write(folder/FILE, {**out, "answer": note})
    return read(folder/FILE)


def main():
    got = run(ROOT/"data", datetime.now(timezone.utc), os.environ)
    print(json.dumps(got, indent=1, ensure_ascii=False) if got else "Nothing was asked: no key, no open match, no money left today, or already asked today")


if __name__ == "__main__":
    main()
