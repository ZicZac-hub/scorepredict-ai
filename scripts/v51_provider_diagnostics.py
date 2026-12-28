"""One-off, read-only: how many days ahead does API-Football offer exact-score prices? At most 220 requests.

Prints counts per UTC date and league only. Never a key, a header or a vendor error text. Not for merging."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
import os
import time

import requests

AF = "https://v3.football.api-sports.io"
KEY = {"x-apisports-key": os.environ["API_FOOTBALL_KEY"]}
used, LIMIT = 0, 220
known = set(json.load(open("data/v47_pro_five/league_profile.json"))["leagues"])


def get(path, params):
    global used
    if used >= LIMIT:
        return None
    used += 1
    time.sleep(.3)
    r = requests.get(AF + path, params=params, headers=KEY, timeout=25)
    body = r.json() if r.status_code == 200 else {}
    if body.get("errors"):
        print("  error fields", sorted(body["errors"]) if isinstance(body["errors"], dict) else "list", path)
        return None
    return body


now = datetime.now(timezone.utc)
for n in range(1, 9):
    day = (now + timedelta(days=n)).date().isoformat()
    listed = get("/fixtures", {"date": day}) or {}
    rows = {str(x["fixture"]["id"]): (str(x["league"]["id"]), x["league"]["country"] + " " + x["league"]["name"]) for x in listed.get("response") or [] if x["fixture"]["status"]["short"] in ("NS", "TBD")}
    books, ages, page, pages = {}, [], 1, 1
    while page <= pages:
        got = get("/odds", {"date": day, "bet": 10, "page": page})
        if not got:
            break
        pages = int((got.get("paging") or {}).get("total") or 1)
        for x in got.get("response") or []:
            fid = str(x["fixture"]["id"])
            books[fid] = sum(any(len(b.get("values") or []) >= 8 for b in k.get("bets") or []) for k in x.get("bookmakers") or [])
            ages.append((now - datetime.fromisoformat(x["update"])).total_seconds()/3600)
        page += 1
    good = {f for f, c in books.items() if c >= 3}
    mine = {f for f in rows if rows[f][0] in known}
    ages.sort()
    print(json.dumps({"date": day, "days_ahead": n, "listed": len(rows), "listed_in_known_leagues": len(mine), "pages": pages, "read": page - 1, "with_exact_prices": len(books),
                      "three_books": len(good), "three_books_known": len(good & mine), "books": dict(sorted(Counter(books.values()).items())),
                      "median_age_h": round(ages[len(ages)//2], 1) if ages else None, "within_6h": sum(a <= 6 for a in ages)}))
    top = Counter(rows[f][1] for f in good & mine)
    print("   ", dict(top.most_common(14)))
print("requests", used)
