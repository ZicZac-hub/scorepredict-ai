"""Which RapidAPI football APIs the key is really subscribed to. Looks, writes ``data/rapidapi/subscriptions.json``, changes nothing else.

First an address that no API has is asked of every catalogue host. RapidAPI itself answers that: "You are not subscribed" or
"Endpoint does not exist". The second means subscribed. Then ``--samples`` asks the subscribed ones the catalogue's sample questions,
one after another, within the client's limits, and keeps only the shape of each answer: field names, counts and the allowance.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import time

import rapidapi_client as R

NOWHERE = "/zz-subscription-check"
VERSION = "rapidapi-probe-1"


def shape(x, depth=7):
    """Field names and kinds of an answer, never its values: {"a": "int", "b": [3, {...}]}."""
    if isinstance(x, dict):
        if depth <= 0:
            return "{…}"
        keys = list(x)
        if len(keys) > 12 and sum(str(k).lstrip("-").isdigit() for k in keys) > len(keys)/2:
            return {f"<{len(keys)} numbered>": shape(x[keys[0]], depth - 1)}
        return {str(k)[:60]: shape(x[k], depth - 1) for k in keys[:70]}
    if isinstance(x, list):
        return [len(x), shape(x[0], depth - 1)] if x else [0]
    return type(x).__name__


def fill(value, now):
    day = now.astimezone(timezone.utc)
    for name, at in (("{today}", day), ("{yesterday}", day - timedelta(days=1)), ("{tomorrow}", day + timedelta(days=1))):
        value = str(value).replace(name.replace("}", "_plain}"), at.strftime("%Y%m%d")).replace(name, at.date().isoformat())
    return value


def look(client, samples=False, only=None, pause=.35):
    out, now = {}, client.now()
    for host, entry in client.known.items():
        if only and host not in only:
            continue
        row = {"name": entry.get("name"), "upstream": entry.get("upstream")}
        try:
            got = client.get(host, NOWHERE, ask_plan=True)
            row.update(state=got["state"], status=got["status"], checked=got["received"], allowances=got.get("allowances") or {})
            if got["state"] not in ("subscribed", "not subscribed"):
                row["said"] = client.hide(got["body"])[:160]
        except R.Closed as exc:
            row.update(state="not asked", why=client.hide(exc))
        if samples and row["state"] in ("subscribed", "unclear", "failed"):
            row["samples"] = []
            for s in entry.get("samples") or ():
                time.sleep(pause)
                path, params = fill(s["path"], now), {k: fill(v, now) for k, v in (s.get("params") or {}).items()}
                try:
                    got = client.get(host, path, params, ask_plan=not row["samples"])
                except R.Closed as exc:
                    row["samples"].append({"path": path, "why_not": client.hide(exc)})
                    continue
                said = {"path": path, "params": params, "status": got["status"], "state": got["state"], "allowances": got.get("allowances"), "shape": shape(got["body"])}
                if got["status"] != 200:
                    said["said"] = client.hide(got["body"])[:200]
                elif row["state"] != "subscribed":
                    row["state"] = "subscribed"
                row["samples"].append(said)
        out[host] = row
        time.sleep(pause)
        if row["state"] == "key refused":
            break
    return out


def control(client, send=None):
    """How RapidAPI answers a made-up key, so that "not subscribed" can be told from "this key does not exist". Never the real key."""
    host = next((h for h in client.known if h.startswith("api-football-v1")), next(iter(client.known)))
    out = {}
    for name, key in (("made-up key of the usual form", "0123456789msh0123456789abcdep123456jsn0123456789ab"), ("a word", "not-a-key")):
        status, _, body = (send or client.send)(f"https://{host}{NOWHERE}", {"x-rapidapi-key": key, "x-rapidapi-host": host}, {})
        out[name] = {"status": status, "said": str(body)[:160]}
    return {"answers_to_false_keys": out, "our_key_has_the_usual_form": client.usual_form()}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--root", default="data")
    p.add_argument("--samples", action="store_true")
    p.add_argument("--only", nargs="*")
    a = p.parse_args(argv)
    client = R.Rapid(a.root)
    if not client.has_key():
        print("::error::RAPIDAPI_KEY is not set for this workflow")
        return 2
    test = control(client)
    print(test)
    rows = look(client, a.samples, set(a.only or ()) or None)
    path = Path(a.root)/R.DIR/"subscriptions.json"
    old = R.read(path) or {}
    R.write(path, {"version": VERSION, "checked_at_utc": datetime.now(timezone.utc).isoformat(), "key_test": test, "apis": {**(old.get("apis") or {}), **rows}})
    print(dict(Counter(r["state"] for r in rows.values())))
    for host, r in rows.items():
        if r["state"] not in ("not subscribed", "no such API"):
            print(f"{r['state']:<14} {host} {r.get('allowances') or ''} {r.get('why') or r.get('said') or ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
