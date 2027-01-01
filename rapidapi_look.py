"""One look at the real answers of the subscribed APIs, to see what they hold before anything is built on them.

Keeps a cut-down copy in ``data/rapidapi/look.json``. About ten included requests. Run by hand from the workflow, never on a timer."""
from datetime import timedelta
from pathlib import Path

import rapidapi_client as R

FREE, TIPS = "free-api-live-football-data.p.rapidapi.com", "football-prediction-api.p.rapidapi.com"
BIG = (47, 87, 54, 55, 53, 42, 73, 48, 108, 57, 61)      # the source's own league numbers, the largest first


def cut(x, depth=9):
    """Values kept, long lists cut to three entries with their real length beside them."""
    if depth <= 0:
        return "…"
    if isinstance(x, dict):
        return {str(k): cut(v, depth - 1) for k, v in list(x.items())[:60]}
    if isinstance(x, list):
        return [cut(v, depth - 1) for v in x[:3]] + ([f"… {len(x)} in all"] if len(x) > 3 else [])
    return x[:200] if isinstance(x, str) else x


def main(root="data"):
    client, out = R.Rapid(root), []

    def ask(host, path, params=None, first=False, keep=True):
        try:
            got = client.get(host, path, params, ask_plan=first)
        except R.Closed as exc:
            out.append({"path": path, "params": params, "not_asked": client.hide(exc)})
            return None
        out.append({"host": host, "path": path, "params": params, "status": got["status"], "state": got["state"], "allowances": got.get("allowances"), "answer": cut(got["body"]) if keep else None})
        return got["body"] if got["status"] == 200 and isinstance(got["body"], dict) else None

    def matches(day):
        body = ask(FREE, "/football-get-matches-by-date", {"date": day.strftime("%Y%m%d")}) or {}
        rows = (body.get("response") or {}).get("matches") if isinstance(body.get("response"), dict) else None
        rows = [m for m in rows or () if isinstance(m, dict)]
        rank = {n: i for i, n in enumerate(BIG)}
        out[-1]["leagues"] = sorted({m.get("leagueId") for m in rows}, key=str)
        out[-1]["named"] = [f"{m.get('leagueId')}: {(m.get('home') or {}).get('name')} v {(m.get('away') or {}).get('name')} {m.get('time')} {m.get('statusId')}" for m in rows]
        return sorted(rows, key=lambda m: rank.get(m.get("leagueId"), 99))

    now = client.now()
    squad = ask(FREE, "/football-get-list-player", {"teamid": "36"}, keep=False) or {}
    out[-1]["squad"] = squad.get("response")
    day = ask(FREE, "/football-get-matches-by-date", {"date": "20270102"}, keep=False) or {}
    rows = (day.get("response") or {}).get("matches") or []
    arsenal = next((m for m in rows if "Arsenal" in str(m.get("home"))), None)
    out[-1]["match"] = arsenal
    if arsenal:
        ask(FREE, "/football-event-odds", {"eventid": arsenal["id"], "countrycode": "GB"})
        ask(FREE, "/football-get-match-detail", {"eventid": arsenal["id"]})
    stats = ask(FREE, "/football-get-match-all-stats", {"eventid": "4739248"}, keep=False) or {}
    out[-1]["stats"] = [[x.get("competitorId"), x.get("name"), x.get("value")] for x in (stats.get("response") or {}).get("stats") or []]
    R.write(Path(root)/R.DIR/"look.json", {"at": now.isoformat(), "answers": out})
    for row in out:
        print(row["path"], row.get("status"), row.get("not_asked") or "")


if __name__ == "__main__":
    main()
