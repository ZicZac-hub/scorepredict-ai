"""Claude may cost ``claude_costs.DAILY_USD`` a UTC day. For more the owner is asked, and only his answer allows it.

Owner, 31 December 2026: the limit goes from $2 to $5, "and ask me for more use more than that".

* **When.** A question that is due does not fit into the day's money any more. One question to him at a time, none after a "no" that day.
* **Where.** An issue on GitHub that is assigned to him, so GitHub tells him by mail and in its app. V68's page shows it with its address.
* **His answer** is a comment under it: ``yes`` (the suggested total), a number (his own total for the day in dollars) or ``no``. The
  repository is public, so a comment counts only from the owner's own account. Whatever is not one of these three allows nothing.
* **What it allows.** A higher total for this one UTC day, never above ``claude_costs.MOST_A_DAY``. The next day starts at the usual limit.
* **Without an answer** nothing more is spent. No lock waits for it longer than ``claude_first`` lets it, and no pick depends on it.
* The state is ``data/v68/usage/claude_budget.json``. ``claude_costs.day_limit`` reads the allowed total there. No token is ever written.
"""
import re

import requests

import claude_costs as money
import v68_config as C

STEP = 2.                                    # what "yes" adds
KEPT = 40                                    # days in the file
WORDS = {"line-ups": "Line-ups", "news": "Injuries, suspensions and goalkeepers", "prices": "Prices that API-Football does not have"}
YES = re.compile(r"(yes|yes please|yes do it|ok|okay|allow|approve|approved|sure|go ahead)[.! ]*", re.I)
NO = re.compile(r"(no|no thanks|stop|deny|not today)[.! ]*", re.I)
TOTAL = re.compile(r"(?:(?:yes|ok|okay|allow|approve|up to)[,: ]*){0,2}(?:us)?\$? ?(\d{1,4}(?:\.\d{1,2})?) ?(?:\$|usd|dollars?)?(?: today)?[.! ]*", re.I)
FAULTS = (requests.RequestException, ValueError, KeyError, TypeError, AttributeError, IndexError)


def path_of(root):
    return C.folder(root)/"usage"/"claude_budget.json"


def rows(root):
    got = (C.read(path_of(root)) or {}).get("days")
    return {d: r for d, r in got.items() if isinstance(r, dict)} if isinstance(got, dict) else {}


def keep(root, day, row):
    C.write(path_of(root), {"days": dict(sorted({**rows(root), day: row}.items())[-KEPT:]), "daily_limit": money.DAILY_USD, "most_a_day": money.MOST_A_DAY})


def usd(x):
    return f"${x:.2f}"


def github(env):
    """A function for GitHub's own interface, or None without a repository or a token. A fault carries no token."""
    token, place = str(env.get("GH_TOKEN") or "").strip(), str(env.get("GITHUB_REPOSITORY") or "").strip()
    if not token or not re.fullmatch(r"[\w.-]+/[\w.-]+", place):
        return None

    def call(method, path, body=None):
        got = requests.request(method, f"https://api.github.com/repos/{place}/{path}", json=body, timeout=10, allow_redirects=False,
                               headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
        got.raise_for_status()
        return got.json()
    return call


def owner_of(env):
    return str(env.get("GITHUB_REPOSITORY") or "").split("/")[0]


# ------------------------------------------------------------------ what he said

def meant(text, limit, suggested):
    """("allow", the day's total), ("no", None), or ("unclear", why). Only the first written line counts: a mail quotes the rest below."""
    line = next((x.strip().strip("`*\"' ") for x in str(text or "").splitlines() if x.strip()), "")
    if NO.fullmatch(line):
        return "no", None
    if YES.fullmatch(line):
        return "allow", suggested
    number = TOTAL.fullmatch(line)
    if not number:
        return "unclear", "I only understand `yes`, `no` or a total in dollars, for example `8`"
    total = float(number[1])
    if total <= limit:
        return "unclear", f"{usd(total)} is not above today's limit of {usd(limit)}. Please write the new total for today"
    if total > money.MOST_A_DAY:
        return "unclear", f"{usd(total)} is above {usd(money.MOST_A_DAY)}, the most one day can be allowed here"
    return "allow", total


def from_owner(comment, owner):
    """GitHub itself says who wrote a comment. Anybody can write under an issue of a public repository."""
    return bool(owner) and comment.get("author_association") == "OWNER" and str((comment.get("user") or {}).get("login") or "").casefold() == owner.casefold()


def ends(day):
    """When the UTC day is over, in Sydney's time and words."""
    at = C.utc(f"{day}T00:00:00+00:00") + C.timedelta(days=1)
    local = at.astimezone(C.SYDNEY)
    return f"{local.hour}:{local:%M} on {local.day} {local:%B} (Sydney)"


# ------------------------------------------------------------------ listening

def close(row, call, text, reason):
    """Say what was understood and close the issue. When GitHub does not answer now it is tried again with the next pass."""
    row["closing"] = {"issue": row["issue"], "text": text, "reason": reason}
    finish(row, call)


def finish(row, call):
    end = row.get("closing")
    if not end:
        return
    try:
        if not end.get("said"):
            call("POST", f"issues/{end['issue']}/comments", {"body": end["text"]})
            end["said"] = True
        call("PATCH", f"issues/{end['issue']}", {"state": "closed", "state_reason": end["reason"]})
        row.pop("closing")
    except FAULTS:
        pass


def listen(root, now, env, call=None):
    """Read his answer to an open question, before anything else is asked of Claude. Returns words for the worker's report."""
    call, saved, words = call or github(env), rows(root), []
    today = C.utc(now).date().isoformat()
    if call is None:
        return words
    for day, row in saved.items():
        before = C.digest(row)
        try:
            if row.get("state") == "asked" and row.get("issue"):
                if day < today:
                    row["state"] = "no answer"
                    close(row, call, f"This day is over, so nothing more than {usd(money.day_limit(root, day))} was allowed for it. A new day starts at {usd(money.DAILY_USD)}.", "not_planned")
                else:
                    words += heard(root, day, row, now, env, call)
            elif row.get("closing"):
                finish(row, call)
        except FAULTS as exc:                            # the question stays open, the limit stays as it is
            words.append(f"the owner's answer could not be read ({type(exc).__name__})")
        if C.digest(row) != before:
            keep(root, day, row)
    return words


def heard(root, day, row, now, env, call):
    owner, limit = owner_of(env), money.day_limit(root, day)
    new = [c for c in call("GET", f"issues/{row['issue']}/comments?per_page=100") if c["id"] > row.get("seen", 0) and from_owner(c, owner)]
    for c in sorted(new, key=lambda c: c["id"]):
        row["seen"] = c["id"]
        word, x = meant(c.get("body"), limit, row["suggested"])
        if word == "allow":
            row.update(state="allowed", limit=round(x, 2), allowed_by=owner, allowed_at=C.utc(now).isoformat(), comment=c.get("html_url"))
            close(row, call, f"Thank you. Claude may cost up to {usd(x)} in total until {ends(day)}. After that the limit is {usd(money.DAILY_USD)} again.", "completed")
            return [f"the owner allowed {usd(x)} for today"]
        if word == "no":
            return refused(row, call, limit, day)
        call("POST", f"issues/{row['issue']}/comments", {"body": f"{x}. Until then the limit stays {usd(limit)}."})
    if call("GET", f"issues/{row['issue']}").get("state") == "closed":      # he closed it without a word: that is no permission
        row["state"] = "refused"
        return [f"the owner closed the question: the limit stays {usd(limit)}"]
    return [f"waiting for the owner's answer about more than {usd(limit)}"]


def refused(row, call, limit, day):
    row["state"] = "refused"
    close(row, call, f"Understood. The limit stays {usd(limit)} until {ends(day)}, and you are not asked again before then.", "completed")
    return [f"the owner said no: the limit stays {usd(limit)}"]


# ------------------------------------------------------------------ asking

def letter(owner, day, spent, limit, suggested, waiting):
    """(title, text) of the question."""
    lines = sorted({f"- {WORDS.get(kind, kind)}: {f['home_team']} v {f['away_team']}" for kind, _, f, _ in waiting})
    return f"Claude needs more than {usd(limit)} today ({day} UTC). Allow it?", "\n".join([
        f"@{owner} Claude has cost {usd(spent)} of today's {usd(limit)}, and the next question does not fit any more.", "", "**What is waiting**", "", *lines[:12], "",
        "**Reply here with one of these**", "", f"- `yes`: up to {usd(suggested)} today", f"- a number, for example `{min(suggested + 3, money.MOST_A_DAY):g}`: your own total for today in dollars, at most {money.MOST_A_DAY:g}", f"- `no`: it stays at {usd(limit)}", "",
        f"It counts until {ends(day)}. Without an answer nothing more is spent. The picks lock in any case: what Claude finds has no weight in them."])


def ask(root, now, env, waiting, call=None):
    """Ask him once. ``waiting``: the questions that the day's money no longer covers. Returns words for the worker's report."""
    day = C.utc(now).date().isoformat()
    row, limit = rows(root).get(day) or {}, money.day_limit(root, day)
    if not waiting or row.get("state") in ("asked", "refused") or row.get("closing") or limit >= money.MOST_A_DAY:
        return []
    call = call or github(env)
    if call is None:
        return ["the owner cannot be asked: no access to GitHub"]
    from v68_ai import day_record
    suggested = min(limit + STEP, money.MOST_A_DAY)
    title, text = letter(owner_of(env), day, day_record(root, day)["total"], limit, suggested, waiting)
    try:
        # A pass that broke off after asking left the issue behind. It is taken up again, never asked twice.
        there = next((i for i in call("GET", "issues?state=open&creator=github-actions%5Bbot%5D&per_page=100") if i.get("title") == title and not i.get("pull_request")), None)
        issue = there or call("POST", "issues", {"title": title, "body": text, "assignees": [owner_of(env)]})
        row = {**row, "state": "asked", "issue": int(issue["number"]), "address": str(issue["html_url"]), "asked_at": C.utc(now).isoformat(), "suggested": suggested, "seen": 0}
    except FAULTS as exc:
        return [f"the owner could not be asked ({type(exc).__name__}), again with the next pass"]
    keep(root, day, row)
    return [f"the owner was asked for more than {usd(limit)}"]


__all__ = ["STEP", "ask", "from_owner", "github", "letter", "listen", "meant", "path_of", "rows"]
