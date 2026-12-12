"""V51 provider diagnostics: why GOAL API answers 403, and whether API-Football carries xG.

Run by ``.github/workflows/v51-provider-diagnostics.yml`` (manual, or on a push
that changes this file). Read-only and bounded: at most 5 GOAL API requests and
2 API-Football requests per run. Prints HTTP status codes, response shapes and
the NAMES of error fields only; never a key, a header or a vendor error text.

Questions it answers
====================
* GOAL API: the live loop records HTTP 403 under "fixtures" while the
  manual connection check passes. Run 1 (12 Dec 2026) showed the date lists
  answer 200 for limit 5/50/100, offset 0, yesterday, today and tomorrow. Run 2
  probes the per-fixture endpoints the loop also calls (predictions,
  line-ups, detail, head-to-head stats) and the day's total fixture count.
* API-Football: does ``/fixtures?ids=a-b`` (up to 20 fixtures per request)
  return each match's statistics with ``expected_goals``, so finished games'
  xG can be collected 20 per request instead of one?
"""
from datetime import datetime, timedelta, timezone
import json
import os
import sys

import requests

GOAL = "https://api.goal-api.com/v1"
AF = "https://v3.football.api-sports.io"
SAMPLE_FIXTURES = ("1552847", "1570486")   # Auxerre v Toulouse, Elche v Sevilla (finished 11 Dec 2026)
# A GOAL fixture the live loop matched (Ipswich v Newcastle, 12 Dec 2026), for the per-fixture endpoints.
GOAL_SAMPLE = {"fixture": "cmu74k4a2p9gequ07ky42sh30", "home": "cmr7huvom3t6vrx06c9cpxs1a",
               "away": "cmr7fpx0g2ybhrx06qvp1kldr"}


def _shape(body):
    if isinstance(body, dict):
        out = {"keys": sorted(str(k) for k in body)[:15]}
        data = body.get("data")
        if isinstance(data, list):
            out["data_entries"] = len(data)
        if "success" in body:
            out["success"] = body["success"]
        if isinstance(body.get("error"), dict):
            out["error_fields"] = sorted(body["error"])[:8]
        if isinstance(body.get("pagination"), dict):
            pg = body["pagination"]
            out["pagination"] = {k: pg.get(k) for k in ("total", "limit", "offset", "hasMore")}
        return out
    return {"type": type(body).__name__}


def goal_probes(key):
    today = datetime.now(timezone.utc).date()
    fid = GOAL_SAMPLE["fixture"]
    probes = [
        ("today_limit100_offset300", f"/fixtures/date/{today}", {"limit": 100, "offset": 300}),
        ("fixture_predictions", f"/fixtures/{fid}/predictions", {}),
        ("fixture_lineups", f"/fixtures/{fid}/lineups", {}),
        ("fixture_detail", f"/fixtures/{fid}", {}),
        ("h2h_stats", f"/h2h/{GOAL_SAMPLE['home']}/{GOAL_SAMPLE['away']}/stats", {}),
    ]
    out = []
    for label, path, params in probes:
        try:
            r = requests.get(GOAL + path, params=params, timeout=20,
                             headers={"Authorization": "Bearer " + key, "Accept": "application/json"})
            try:
                body = r.json()
            except ValueError:
                body = None
            out.append({"probe": label, "status": r.status_code, "shape": _shape(body),
                        "server": r.headers.get("server"), "cf_ray": bool(r.headers.get("cf-ray"))})
        except requests.RequestException as exc:
            out.append({"probe": label, "error": type(exc).__name__})
    return out


def _stat_names(item):
    names = set()
    for team in item.get("statistics") or []:
        for st in team.get("statistics") or []:
            names.add(str(st.get("type")))
    return sorted(names)


def api_football_probes(key):
    out = []
    headers = {"x-apisports-key": key}
    try:
        r = requests.get(AF + "/fixtures", params={"ids": "-".join(SAMPLE_FIXTURES)}, headers=headers, timeout=25)
        body = r.json()
        items = body.get("response") or []
        out.append({"probe": "fixtures_ids_batch", "status": r.status_code, "fixtures_returned": len(items),
                    "error_fields": sorted(body.get("errors") or {})[:5] if isinstance(body.get("errors"), dict) else [],
                    "per_fixture": [{"id": (i.get("fixture") or {}).get("id"),
                                     "has_statistics": bool(i.get("statistics")),
                                     "has_lineups": bool(i.get("lineups")),
                                     "formations": [x.get("formation") for x in i.get("lineups") or []],
                                     "has_players": bool(i.get("players")),
                                     "statistic_types": _stat_names(i)} for i in items]})
    except (requests.RequestException, ValueError) as exc:
        out.append({"probe": "fixtures_ids_batch", "error": type(exc).__name__})
    try:
        r = requests.get(AF + "/fixtures/statistics", params={"fixture": SAMPLE_FIXTURES[0]}, headers=headers,
                         timeout=25)
        body = r.json()
        items = body.get("response") or []
        out.append({"probe": "fixtures_statistics_single", "status": r.status_code, "teams": len(items),
                    "statistic_types": _stat_names({"statistics": items})})
    except (requests.RequestException, ValueError) as exc:
        out.append({"probe": "fixtures_statistics_single", "error": type(exc).__name__})
    return out


def main():
    report = {"at_utc": datetime.now(timezone.utc).isoformat()}
    goal_key = (os.environ.get("GOAL_API_KEY") or "").strip()
    af_key = (os.environ.get("API_FOOTBALL_KEY") or "").strip()
    report["goal_api"] = goal_probes(goal_key) if goal_key else "no key"
    report["api_football"] = api_football_probes(af_key) if af_key else "no key"
    text = json.dumps(report, indent=1, default=str)
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("```json\n" + text + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
