"""The permanent, organised copy of everything the project has collected.

    python -m archive_tools.history --archive DIR            add what is new since the last run
    python -m archive_tools.history --archive DIR --verify   check every stored file against its SHA-256

The raw files on main stay the original evidence. This module reads them and keeps one tidy record per match,
team, line-up, prediction and research finding, in monthly files that only ever grow:

    finished-matches/matches/2026/2026-12.jsonl
    prediction-history/doubles/V63/2026/2026-12.jsonl

Rules
* A record is added when it is new. When a value changes, the new version is added below the old one with the next
  ``rev`` number. Nothing already written is edited or removed.
* The same record from ten files is stored once.
* A value no source reported stays empty. Nothing is worked out or filled in.
* Each prediction engine has its own folder. V63, V64 and V65 never share a file.
* DIR is the checkout of the ``history-archive`` branch. The run and its bookmark are published in one commit, so a
  run that is interrupted leaves nothing behind and the next one starts from the same place.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .versions import REPO, git

SCHEMA = 1
PROVIDER = "API-Football"
OPEN_LIMIT = 20 * 1024 * 1024        # a monthly file this large is closed and compressed; GitHub refuses 100 MB
YEARLY_BEFORE = 2024                 # older matches are few: one file a year
SKIP = {"src", "seen", "rev", "k", "names", "engine_file"}       # not part of "has this record changed?"


# ------------------------------------------------------------------ small helpers

def when(value):
    try:
        t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def iso(value):
    t = when(value)
    return t.isoformat(timespec="seconds") if t else None


def digest(record):
    body = {k: v for k, v in record.items() if k not in SKIP}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:20]


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def whole(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 99 else None


def text_id(value):
    """Provider ids are stored as text. Anything that is not a plain number is not a provider id."""
    s = str(value) if value is not None and not isinstance(value, bool) else ""
    return s if s.isdigit() else None


# ------------------------------------------------------------------ the store

class Store:
    """Append-only monthly files. Reads a dataset's keys the first time it is needed."""

    def __init__(self, folder, now):
        self.root, self.now = Path(folder), now
        self.known, self.pending = {}, defaultdict(list)
        self.added = Counter()

    def files(self, dataset):
        base = self.root / dataset
        return sorted([*base.rglob("*.jsonl"), *base.rglob("*.jsonl.gz")]) if base.is_dir() else []

    def rows(self, dataset):
        for path in self.files(dataset):
            with (gzip.open(path, "rt", encoding="utf-8") if path.suffix == ".gz" else open(path, encoding="utf-8")) as f:
                for line in f:
                    if line.strip():
                        yield json.loads(line)

    def latest(self, dataset):
        """{key: newest record}, from what is on disk plus this run."""
        if dataset not in self.known:
            self.known[dataset] = {}
            for row in self.rows(dataset):
                old = self.known[dataset].get(row["k"])
                if old is None or row.get("rev", 1) >= old.get("rev", 1):
                    self.known[dataset][row["k"]] = row
        return self.known[dataset]

    def add(self, dataset, key, part, record):
        """True when the record was new or different. ``part`` is a date: it picks the monthly file."""
        have = self.latest(dataset)
        old = have.get(key)
        if old is not None and digest(old) == digest(record):
            return False
        row = {"k": key, "rev": (old.get("rev", 1) + 1) if old else 1, **record}
        have[key] = row
        self.pending[(dataset, self.month(part))].append(row)
        self.added[dataset] += 1
        return True

    @staticmethod
    def month(part):
        t = when(part)
        if t is None:
            return "undated/undated"
        return f"{t.year}/{t.year}" if t.year < YEARLY_BEFORE else f"{t.year}/{t.year}-{t.month:02d}"

    def flush(self):
        """Append this run's records, then close files that are full."""
        for (dataset, month), rows in sorted(self.pending.items()):
            path = self.root / dataset / f"{month}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8", newline="\n") as f:
                for row in rows:
                    f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                    if f.tell() >= OPEN_LIMIT:
                        f.close()
                        self.close(path)
                        f = open(path, "a", encoding="utf-8", newline="\n")      # noqa: SIM115
                f.close()
            if path.exists() and path.stat().st_size == 0:
                path.unlink()
        self.pending.clear()

    def close(self, path):
        """Turn a finished monthly file into a compressed part that is never opened for writing again."""
        n = 1
        while (part := path.with_name(f"{path.stem}.{n:03d}.jsonl.gz")).exists():
            n += 1
        body = path.read_bytes()
        temp = part.with_suffix(".part")
        with open(temp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as z:
            z.write(body)
        if gzip.decompress(temp.read_bytes()) != body:
            raise RuntimeError(f"compression check failed: {path}")
        os.replace(temp, part)
        path.unlink()
        return part

    def close_old_months(self, days=45):
        """Compress monthly files of months that ended a while ago. A late correction starts a new part."""
        closed = []
        for path in sorted(self.root.rglob("*.jsonl")):
            got = re.fullmatch(r"(\d{4})(?:-(\d{2}))?", path.stem)
            if not got or "integrity" in path.parts[-4:-1] and path.stat().st_size == 0:
                continue
            year, month = int(got.group(1)), int(got.group(2) or 12)
            end = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=timezone.utc)
            if (self.now - end).days >= days and path.stat().st_size > 256 * 1024:
                closed.append(self.close(path))
        return closed


# ------------------------------------------------------------------ reading the project's files

class Collector:
    """Turns raw files into records. One method per kind of file, chosen by its path."""

    def __init__(self, store, root):
        self.store, self.root = store, Path(root)
        self.results = defaultdict(list)          # match id -> candidate results of this run
        self.teams = {}                           # team id -> {"names": {name: first seen}, "leagues": set}
        self.unread, self.ignored = [], Counter()
        self.kickoffs = None
        self.rules = [(re.compile(pattern), handler) for pattern, handler in (
            (r"data/(?:prematch|v10_prospective)/(?:verified|legacy)_results\.json$", self.verified_map),
            (r"data/v47_pro_five/results/\d+\.json$", self.verified_one),
            (r"data/prospective_ledger/settlements/[0-9a-f]+\.json$", self.verified_one),
            (r"data/v47_pro_five/v51/cache_(?:live|research)/(?:team|league|h2h)_[\d_]+\.json$", self.game_list),
            (r"data/v47_pro_five/v51/cache_(?:live|research)/stats_\d+\.json$", self.stats),
            (r"data/v47_pro_five/v51/cache_(?:live|research)/lineup_\d+\.json$", self.lineup),
            (r"data/v47_pro_five/v51/evidence(?:_research)?/\d+/lineups_\w+\.json$", self.lineup_evidence),
            (r"data/v47_pro_five/v51/evidence(?:_research)?/\d+/injuries_\w+\.json$", self.injuries),
            (r"data/v47_pro_five/v51/evidence/\d+/events_\w+\.json$", self.events),
            (r"data/v47_pro_five/v51/evidence/\d+/prediction_\w+\.json$", self.outside_forecast),
            (r"data/zz_agents/player_games/\d+\.json$", self.events),
            (r"data/v47_pro_five/fixture_lists/.+\.json$", self.fixture_list),
            (r"data/v47_pro_five/fixtures/.+\.json$", self.fixture_list),
            (r"data/v44_early_history/blobs/[0-9a-f]+\.json$", self.provider_games),
            (r"data/v47_pro_five/odds/\d+/.+\.json$", self.odds),
            (r"data/v24_market_catalog/fixtures/\d+/.+\.json$", self.odds),
            (r"data/v47_pro_five/v5[12]_game_sets/.+\.json$", self.match_forecast),
            (r"data/v47_pro_five/v50_match_sets/\d+\.json$", self.match_forecast_v50),
            (r"data/prospective_ledger/forecasts/.+\.json$", self.match_forecast_ledger),
            (r"data/v10_prospective/forecasts/.+\.json$", self.match_forecast_ledger),
            (r"data/prematch/snapshots/\d+/.+\.json$", self.match_forecast_snapshot),
            (r"data/prematch/rescores/records/.+\.json$", self.match_forecast_revision),
            (r"data/v64/(?:locks|matched|forecasts)/.+\.json$", self.v64),
            (r"data/v65_1/(?:selection|grids|forecasts|reviews|midnight)/.+\.json$", self.v65_1),
            (r"data/v67/(?:decisions|nominations|selections|combined|skips|results|reviews|comparisons|tracks|track_results|candidates)/.+\.json$", self.v67),
            (r"data/v67/bookmakers/odds/\d+/.+\.json$", self.odds),
            (r"data/v68/(?:decisions|slates|skips|stages|results|reviews|comparisons|candidates|dossiers|ai)/.+\.json$", self.v68),
            (r"data/v68/bookmakers/odds/\d+/.+\.json$", self.odds),
            (r"data/v68/lineups/\d+/lineups_\w+\.json$", self.lineup_evidence),
            (r"data/v68/injuries/\d+/injuries_\w+\.json$", self.injuries),
            (r"data/v69/(?:decisions|skips|results)/.+\.json$", self.v69),
            (r"data/v70/(?:decisions|skips|results|forecasts|comparisons|scores)/.+\.json$", self.v70),
            (r"data/zz_agents/v65/register/[\d-]+\.jsonl$", self.v65_register),
            (r"data/zz_agents/v65/(?:reviews/\w+|skips|critic|views|pairs|nominations|weekly|market|tactics)/[^/]+\.json$", self.v65_study),
            (r"data/zz_agents/findings/log/[\d-]+\.jsonl$", self.agent_reports),
            (r"data/zz_agents/news/\d+\.json$", self.news),
            (r"data/llm_research/(?:forecasts|v65)/.+\.json$", self.panel),
            (r"data/zz_agents/runs/[\d-]+\.jsonl$", self.agent_runs),
        )]

    def handler(self, path):
        for pattern, function in self.rules:
            if pattern.search(path):
                return function
        return None

    def read(self, path):
        function = self.handler(path)
        if function is None:
            return False
        try:
            body = (self.root / path).read_text(encoding="utf-8")
            function(path, body.splitlines() if path.endswith(".jsonl") else json.loads(body))
        except FileNotFoundError:
            return False
        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as problem:
            self.unread.append({"path": path, "problem": f"{type(problem).__name__}: {problem}"[:160]})
        return True

    # ---- teams

    def team(self, team_id, name, league=None, seen=None):
        team_id = text_id(team_id)
        if not team_id:
            return None
        row = self.teams.setdefault(team_id, {"names": {}, "leagues": set()})
        if isinstance(name, str) and name.strip() and (name not in row["names"] or (seen or "") > row["names"][name]):
            row["names"][name] = seen or ""
        if league is not None and str(league).isdigit():
            row["leagues"].add(int(league))
        return team_id

    # ---- finished matches

    def result(self, match_id, kickoff, home, away, score, *, verified, src, seen, league=None, season=None, half=None,
               status=None, names=None):
        match_id, start = text_id(match_id), iso(kickoff)
        if not match_id or not start or not home or not away or None in score or home == away:
            return
        known = when(seen) or self.store.now
        if when(start) > known:                       # a "final score" for a match that had not started: kept apart, never counted
            self.store.add("finished-matches/impossible", match_id, start, {"match": match_id, "kickoff": start, "home": home, "away": away,
                           "score": list(score), "why": "scored before its kickoff", "seen": iso(seen), "src": src})
            return
        self.results[match_id].append({
            "kickoff": start, "league": int(league) if str(league).isdigit() else None, "season": season if isinstance(season, int) else None,
            "home": home, "away": away, "score": list(score), "half": half, "verified": bool(verified), "status": status,
            "names": names, "seen": iso(seen), "src": src})

    def verified_one(self, path, x):
        if x.get("provider") != PROVIDER or x.get("score_basis") != "regulation":
            self.ignored["result from another provider or not a 90-minute score"] += 1
            return
        seen, league = x.get("verified_at_utc"), x.get("league_id")
        home = self.team(x.get("home_team_id"), x.get("home_team"), league, seen)
        away = self.team(x.get("away_team_id"), x.get("away_team"), league, seen)
        self.result(x.get("fixture_id"), x.get("kickoff_utc"), home, away, (whole(x.get("home_goals")), whole(x.get("away_goals"))),
                    verified=True, src=path, seen=seen, league=league, status=x.get("status"), names=[x.get("home_team"), x.get("away_team")])

    def verified_map(self, path, x):
        for row in x.values():
            if isinstance(row, dict):
                self.verified_one(path, row)

    def game_list(self, path, x):
        """[id, kickoff, home id, away id, goals, goals, league]: 90-minute scores (``v51_sources`` rejects others)."""
        names, half, seen, times = x.get("names") or {}, x.get("halftime") or {}, x.get("fetched_at_utc"), x.get("seen") or {}
        season = (x.get("params") or {}).get("season")
        for match_id, kickoff, home, away, hg, ag, league in x.get("games") or []:
            first = times.get(str(match_id)) or seen
            h = self.team(home, names.get(str(home)), league, first)
            a = self.team(away, names.get(str(away)), league, first)
            ht = half.get(str(match_id))
            ht = ht if isinstance(ht, list) and len(ht) == 2 and None not in map(whole, ht) else None
            self.result(match_id, kickoff, h, a, (whole(hg), whole(ag)), verified=False, src=path, seen=first, league=league,
                        season=season, half=ht, names=[names.get(str(home)), names.get(str(away))])

    def provider_games(self, path, x):
        for g in x if isinstance(x, list) else []:
            if g.get("provider") != PROVIDER or g.get("score_basis") != "regulation" or g.get("status") != "FINISHED":
                continue
            comp, score = g.get("competition") or {}, (g.get("score") or {}).get("fullTime") or {}
            h, a = g.get("homeTeam") or {}, g.get("awayTeam") or {}
            self.result(g.get("id"), g.get("utcDate"), self.team(h.get("id"), h.get("name"), comp.get("id")),
                        self.team(a.get("id"), a.get("name"), comp.get("id")), (whole(score.get("home")), whole(score.get("away"))),
                        verified=False, src=path, seen=None, league=comp.get("id"), season=g.get("season"), names=[h.get("name"), a.get("name")])

    def settle_results(self):
        """One record per match. A checked result beats a listed one, a later check beats an earlier one."""
        have = self.store.latest("finished-matches/matches")
        for match_id, rows in self.results.items():
            old = have.get(match_id)
            rows.sort(key=lambda r: (r["verified"], r["seen"] or ""))
            best = dict(rows[-1])
            if old and old["verified"] and not best["verified"]:
                best.update({k: old[k] for k in ("score", "verified", "status", "kickoff", "home", "away")})
            if best["verified"]:                          # a list that disagrees with a checked result is kept beside it
                for r in rows:
                    if not r["verified"] and r["score"] != best["score"]:
                        self.store.add("finished-matches/disagreements", f"{match_id}:{r['score'][0]}-{r['score'][1]}", best["kickoff"],
                                       {"match": match_id, "checked": best["score"], "listed": r["score"], "seen": r["seen"], "src": r["src"]})
            same = [r for r in rows if r["score"] == best["score"]] + ([old] if old and old["score"] == best["score"] else [])
            for field in ("league", "season"):                            # the first source to say it is kept, so sources cannot take turns
                if old and old.get(field) is not None:
                    best[field] = old[field]
            for field in ("half", "league", "season", "status"):          # keep what any agreeing source knew
                if best.get(field) is None:
                    best[field] = next((r[field] for r in reversed(same) if r.get(field) is not None), None)
            if old and old["score"] == best["score"] and old.get("half") is not None:
                best["half"] = old["half"]
            if best["half"] and (best["half"][0] > best["score"][0] or best["half"][1] > best["score"][1]):
                best["half"] = None                                       # impossible, so it belongs to another score
            self.store.add("finished-matches/matches", match_id, best["kickoff"], best)
        self.results.clear()

    def settle_teams(self):
        have = self.store.latest("team-history/teams")
        for team_id, row in self.teams.items():
            old = have.get(team_id) or {}
            names = {n: t for n, t in (old.get("seen_names") or {}).items()}
            for name, seen in row["names"].items():
                names.setdefault(name, seen)
            record = {"known_as": sorted(names), "leagues": sorted(set(old.get("leagues") or ()) | row["leagues"]), "seen_names": names}
            if old and record["known_as"] == old["known_as"] and record["leagues"] == old["leagues"]:
                continue
            self.store.add("team-history/teams", team_id, None, record)

    # ---- fixtures

    def fixture_list(self, path, x):
        seen = x.get("fetched_at_utc")
        for f in x.get("fixtures") or []:
            match_id, kickoff = text_id(f.get("fixture_id")), iso(f.get("kickoff_utc"))
            home = self.team(f.get("home_team_id"), f.get("home_team"), f.get("league_id"), seen)
            away = self.team(f.get("away_team_id"), f.get("away_team"), f.get("league_id"), seen)
            if not (match_id and kickoff and home and away):
                continue
            self.store.add("football-data/fixtures", match_id, kickoff,
                           {"kickoff": kickoff, "league": f.get("league_id"), "league_name": f.get("league"), "country": f.get("country"),
                            "season": f.get("season"), "home": home, "away": away, "names": [f.get("home_team"), f.get("away_team")],
                            "seen": iso(seen), "src": path})
            score = f.get("regulation_score") or {}
            if f.get("status") in ("FT", "AET", "PEN"):
                self.result(match_id, kickoff, home, away, (whole(score.get("home")), whole(score.get("away"))), verified=False, src=path,
                            seen=seen, league=f.get("league_id"), season=f.get("season"), status=f.get("status"),
                            names=[f.get("home_team"), f.get("away_team")])

    def kickoff(self, match_id, fallback=None):
        """The match's kickoff, so all records of one match share a month. Falls back to when it was collected."""
        for dataset in ("finished-matches/matches", "football-data/fixtures"):
            row = self.store.latest(dataset).get(str(match_id))
            if row:
                return row["kickoff"]
        rows = self.results.get(str(match_id))
        return rows[0]["kickoff"] if rows else fallback

    # ---- match detail

    def stats(self, path, x):
        match_id = x["key"].split("_")[1]
        teams = {s: {k: v for k, v in t.items() if v is not None} for s, t in (x.get("teams") or {}).items() if t}
        seen = iso(x.get("fetched_at_utc"))
        if any(teams.values()):
            self.store.add("football-data/match-stats", match_id, self.kickoff(match_id, seen), {"teams": teams, "seen": seen, "src": path})
        else:
            self.ignored["match statistics the provider did not have"] += 1
        players = {t: rows for t, rows in (x.get("players") or {}).items() if rows}
        if players:                                   # [player id, name, position, minutes, goals, assists]
            self.store.add("football-data/player-games", match_id, self.kickoff(match_id, seen), {"players": players, "seen": seen, "src": path})

    def _lineup(self, path, match_id, teams, seen, by):
        out = {t: {"formation": v.get("formation"), "ids": v.get("ids") or [], "names": v.get("names") or []}
               for t, v in (teams or {}).items() if isinstance(v, dict) and (v.get("ids") or v.get("names"))}
        if not out:
            self.ignored["line-ups not published or not covered"] += 1
            return
        # The same eleven from two files is one record: only teams, shape and players are compared.
        self.store.add("football-data/lineups", f"{match_id}:{by}", self.kickoff(match_id, seen),
                       {"match": match_id, "keyed_by": by, "teams": out, "seen": seen, "src": path})

    def lineup(self, path, x):
        self._lineup(path, x["key"].split("_")[1], x.get("teams"), iso(x.get("fetched_at_utc")), "team")

    def lineup_evidence(self, path, x):
        self._lineup(path, x["fixture_id"], x.get("teams"), iso(x.get("seen_at_utc")), "side")

    def injuries(self, path, x):
        teams = {s: [[p.get("id"), p.get("name"), p.get("type"), p.get("reason")] for p in rows or []] for s, rows in (x.get("teams") or {}).items()}
        if not any(teams.values()):
            self.ignored["injury lists with nobody on them"] += 1
            return
        seen = iso(x.get("seen_at_utc"))
        self.store.add("football-data/injuries", str(x["fixture_id"]), self.kickoff(x["fixture_id"], seen),
                       {"out": teams, "seen": seen, "src": path})

    def events(self, path, x):
        rows = [[e.get("minute"), str(e.get("team") or ""), e.get("type"), e.get("detail"), e.get("player"), e.get("assist")] for e in x.get("events") or []]
        if rows:
            seen = iso(x.get("seen_at") or x.get("seen_at_utc") or _stamp(path))
            self.store.add("football-data/events", str(x["fixture_id"]), self.kickoff(x["fixture_id"], x.get("kickoff") or seen),
                           {"events": rows, "seen": seen, "src": path})

    def outside_forecast(self, path, x):
        body = x.get("prediction")
        if body:
            seen = iso(x.get("seen_at_utc"))
            self.store.add("football-data/provider-forecasts", str(x["fixture_id"]), self.kickoff(x["fixture_id"], seen),
                           {"forecast": {k: body.get(k) for k in ("advice", "outcome", "comparison", "goals", "under_over")}, "seen": seen, "src": path})

    def odds(self, path, x):
        """Where each price list is and what it covers. The prices themselves stay in the raw file it points to."""
        seen = iso(x.get("observed_at_utc") or x.get("captured_at_utc"))
        quotes = x.get("correct_score_market_quotes") or []
        books = sorted({q.get("bookmaker") for q in quotes if q.get("bookmaker")} | set(x.get("other_markets") or {}))
        kick = next((q.get("kickoff_utc") for q in quotes), None)
        self.store.add("football-data/odds-index", path, kick or seen,
                       {"match": str(x["fixture_id"]), "observed": seen, "kickoff": iso(kick), "phase": x.get("phase"), "bookmakers": books,
                        "score_prices": len(quotes), "sha256": file_sha(self.root / path), "raw": path})

    # ---- predictions for single matches

    def forecast(self, engine, path, *, match, kickoff, made, role, probabilities=None, scores=None, goals=None, version=None, locked=None,
                 extra=None):
        match = text_id(match)
        if not match or not made:
            return
        p = probabilities or {}
        pick = lambda *names: next((round(p[n], 6) for n in names if isinstance(p.get(n), (int, float))), None)      # noqa: E731
        record = {"match": match, "kickoff": iso(kickoff), "version": version, "role": role, "made": iso(made), "locked": iso(locked),
                  "home": pick("home", "home_win"), "draw": pick("draw"), "away": pick("away", "away_win"), "scores": scores, "goals": goals,
                  **(extra or {}), "sha256": file_sha(self.root / path), "raw": path}
        self.store.add(f"prediction-history/matches/{engine}", f"{path}", kickoff or made, record)

    @staticmethod
    def top(grid, n=10):
        cells = [(p, h, a) for h, row in enumerate(grid or []) for a, p in enumerate(row) if isinstance(p, (int, float))]
        return [[f"{h}-{a}", round(p, 6)] for p, h, a in sorted(cells, key=lambda c: (-c[0], c[1], c[2]))[:n]]

    def match_forecast(self, path, x):
        v52 = "v52_game_sets" in path
        engine = x.get("prediction_engine") or ("V52" if v52 else "V51")
        fixture = x.get("fixture") or (x.get("fixtures") or [{}])[0]
        grid = (x.get("v58") or {}).get("grid") or x.get("v52_grid") or x.get("v51_grid") or x.get("grid") if v52 else x.get("v51_grid") or x.get("grid")
        said = x.get("v52_prediction") if v52 else x.get("v51_prediction")
        self.forecast(engine, path, match=fixture.get("fixture_id"), kickoff=fixture.get("kickoff_utc"), made=x.get("predicted_at_utc"),
                      role="website, every game", probabilities=said, scores=self.top(grid), goals=(said or {}).get("expected_goals"),
                      version=x.get("version"), locked=x.get("cutoff_utc"),
                      extra={"evidence": ((x.get("evidence") or {}).get("evidence_quality") or {}).get("label")})

    def match_forecast_v50(self, path, x):
        for f in x.get("fixtures") or []:
            said, top = f.get("v50_prediction") or {}, f.get("top_scores") or []
            self.forecast("V50", path, match=f.get("fixture_id"), kickoff=f.get("kickoff_utc"), made=x.get("predicted_at_utc"),
                          role="tracked", probabilities=said, scores=[[t.get("score"), _r(t.get("probability"))] for t in top[:10]] or None,
                          version=x.get("version"), locked=x.get("cutoff_utc"))

    def match_forecast_ledger(self, path, x):
        key = str(x.get("model_key") or "unlabelled")
        engine = engine_of(key, x.get("model_version"))
        self.forecast(engine, path, match=x.get("fixture_id"), kickoff=x.get("kickoff_utc"), made=x.get("captured_at_utc"),
                      role="research", probabilities=x.get("outcome_probabilities"), goals=_pair(x.get("expected_goals")),
                      scores=[["{}-{}".format(*x["predicted_score"][:2]), None]] if x.get("predicted_score") else None,
                      version=x.get("model_version"), extra={"model": key, "horizon": x.get("horizon")})

    def match_forecast_snapshot(self, path, x):
        self.forecast(engine_of(None, x.get("forecast_model")), path, match=x.get("fixture_id"), kickoff=x.get("kickoff_utc"),
                      made=x.get("captured_at_utc"), role="original", probabilities=x.get("predicted_outcome_probabilities"),
                      goals=_pair(x.get("expected_goals")), version=x.get("forecast_model"),
                      scores=[["{}-{}".format(*x["predicted_score"][:2]), x.get("predicted_score_probability")]] if x.get("predicted_score") else None)

    def match_forecast_revision(self, path, x):
        """An hourly recalculation. Kept when the numbers moved, so an unchanged repeat is counted but not stored again."""
        engine, match = engine_of(None, x.get("updated_model")), text_id(x.get("fixture_id"))
        p, score = x.get("updated_outcome_probabilities") or {}, x.get("updated_score")
        if not match or not score:
            return
        made = iso(x.get("rescored_at_utc"))
        self.store.add(f"prediction-history/recalculations/{engine}", match, x.get("kickoff_utc") or made,
                       {"match": match, "kickoff": iso(x.get("kickoff_utc")), "version": x.get("updated_model"), "role": x.get("mode"),
                        "home": _r(p.get("home")), "draw": _r(p.get("draw")), "away": _r(p.get("away")), "score": "{}-{}".format(*score[:2]),
                        "chance": _r(x.get("updated_score_probability")), "seen": made, "src": path})

    def v64(self, path, x):
        """V64's own records, whole: a small private study whose format may still change."""
        day = x.get("day") or Path(path).stem
        self.store.add("prediction-history/shadow/V64", path, x.get("issued") or x.get("made") or day,
                       {"day": day, "official": False, "record": x, "sha256": file_sha(self.root / path), "raw": path})

    def v65_1(self, path, x):
        """V65.1's private records, whole: selections, grids of every worked-out match, frozen stages and reviews."""
        day, kind = x.get("day") or Path(path).stem[:10], path.split("data/v65_1/", 1)[1].split("/", 1)[0]
        self.store.add("prediction-history/shadow/V65.1", path, x.get("made") or x.get("written_at") or day,
                       {"day": day, "kind": kind, "official": False, "record": x, "sha256": file_sha(self.root / path), "raw": path})

    def v67(self, path, x):
        """The V67 testing engine's records, whole: namings, grids, the one decision a day, private comparisons, grades."""
        kind = path.split("data/v67/", 1)[1].split("/", 1)[0]
        day = x.get("day") or Path(path).stem[:10]
        self.store.add("prediction-history/shadow/V67", path, x.get("issued") or x.get("made") or x.get("at") or day,
                       {"day": day, "kind": kind, "official": False, "record": x, "sha256": file_sha(self.root / path), "raw": path})

    def v68(self, path, x):
        """The V68 consensus engine's records, whole: the one decision a day, its later moments, grades, reviews and research.

        The three engines' full answers stay on main under ``data/v68/engines`` and go into the database from there."""
        kind = path.split("data/v68/", 1)[1].split("/", 1)[0]
        day = x.get("day") or next(p for p in Path(path).with_suffix("").parts[::-1] if p[:2] == "20")[:10]
        self.store.add("prediction-history/shadow/V68", path, x.get("issued") or x.get("received") or x.get("made") or x.get("at") or x.get("noted") or day,
                       {"day": day, "kind": kind, "official": False, "record": x, "sha256": file_sha(self.root / path), "raw": path})

    def v69(self, path, x):
        """The V69 testing engine's records, whole: the one card a day, the days without one, and the grades."""
        day = x.get("day") or Path(path).stem[:10]
        self.store.add("prediction-history/shadow/V69", path, x.get("issued") or x.get("at") or day,
                       {"day": day, "kind": path.split("data/v69/", 1)[1].split("/", 1)[0], "official": False, "record": x, "sha256": file_sha(self.root / path), "raw": path})

    def v70(self, path, x):
        """The V70 testing engine's records, whole: the one card a day, the days without one, the grades, and each night's match forecasts with their scores."""
        day = x.get("day") or Path(path).stem[:10]
        self.store.add("prediction-history/shadow/V70", path, x.get("issued") or x.get("at") or day,
                       {"day": day, "kind": path.split("data/v70/", 1)[1].split("/", 1)[0], "official": False, "record": x, "sha256": file_sha(self.root / path), "raw": path})

    def v65_register(self, path, lines):
        """V65's and V64's grids of every registered match, one line per match, written before its kickoff."""
        for line in lines:
            if not line.strip():
                continue
            r = json.loads(line)
            for engine, q in (("V65", r["v65"]), ("V64", r.get("v64"))):
                if q is None:
                    continue
                grid = [q[11*i:11*i + 11] for i in range(11)]
                side = lambda test: round(sum(p for h, row in enumerate(grid) for a, p in enumerate(row) if test(h, a)), 6)      # noqa: B023,E731
                self.store.add(f"prediction-history/register/{engine}", f"{r['day']}|{r['fixture']}", r["kickoff"], {
                    "match": r["fixture"], "day": r["day"], "kickoff": iso(r["kickoff"]), "cutoff": iso(r["cutoff"]), "made": iso(r["made"]), "official": False,
                    "role": "prospective comparison, every match", "state": r["state"], "home": side(lambda h, a: h > a), "draw": side(lambda h, a: h == a),
                    "away": side(lambda h, a: h < a), "scores": self.top(grid), "grid": grid, "weights_sha256": r["weights_sha256"], "row_sha256": r["sha256"], "raw": path})

    def v65_study(self, path, x):
        """Reviews, skipped days, the critic, the agents' views, price stories and match scenarios: each file whole."""
        kind = Path(path).parent.name if "/reviews/" not in path else "reviews"
        agent = {"reviews": "zz-audit", "skips": "zz-audit", "critic": "zz-critic", "views": "zz-critic", "pairs": "zz-pairs", "nominations": "zz-pairs", "weekly": "zz-pairs", "market": "zz-market", "tactics": "zz-tactics"}[kind]
        when_ = x.get("written_at") or x.get("at") or x.get("asked") or x.get("made_at") or x.get("issued") or x.get("closed") or self.store.now
        self.store.add(f"ai-agent-research/{agent}/{kind}", path, x.get("kickoff") or x.get("day") or when_,
                       {"day": x.get("day"), "kind": kind, "at": iso(when_), "official_result": False, "record": x, "sha256": file_sha(self.root / path), "raw": path})

    def agent_reports(self, path, lines):
        """The structured record of each agent's job, kept whenever it said something new."""
        for line in lines:
            if line.strip():
                r = json.loads(line)
                self.store.add(f"ai-agent-research/{r['agent']}/reports", f"{r['completed'][:10]}|{r['task']}|{r['job']}|{r['attempt']}", r["completed"], {**r, "raw": path})

    # ---- agents

    def news(self, path, x):
        match = str(x["fixture_id"])
        self.store.add("ai-agent-research/zz-news/findings", match, x.get("kickoff"),
                       {"match": match, "home": x.get("home"), "away": x.get("away"), "found": x.get("found"), "notes": x.get("notes"),
                        "last": {s: {k: v.get(k) for k in ("named", "problem", "searched")} for s, v in (x.get("last") or {}).items()},
                        "seen": max((v.get("at") or "" for v in (x.get("last") or {}).values()), default=None), "src": path})

    def panel(self, path, x):
        """The outside AI services asked about a match: what they were, and what they answered."""
        self.store.add("ai-agent-research/outside-ai-panel/forecasts", path, x.get("kickoff_utc"),
                       {"match": str(x.get("fixture_id")), "home": x.get("home_team"), "away": x.get("away_team"), "made": iso(x.get("captured_at_utc")),
                        "models": x.get("models"), "answers": x.get("votes"),
                        "consensus": x.get("consensus"), "errors": x.get("provider_errors") or x.get("errors") or None,
                        "weight_in_prediction": x.get("ai_numeric_weight"), "sha256": file_sha(self.root / path), "raw": path})

    def agent_runs(self, path, lines):
        """Totals per agent, task and day from the daily run logs. The logs themselves stay on main."""
        days = defaultdict(lambda: {"done": 0, "failed": 0, "other": 0, "seconds": 0.0, "errors": Counter()})
        for line in lines:
            if not line.strip():
                continue
            r = json.loads(line)
            row = days[(r.get("agent") or "unknown", r.get("kind") or r.get("task") or "all")]
            row["done" if r.get("outcome") == "done" else "failed" if r.get("outcome") == "failed" else "other"] += 1
            row["seconds"] += r.get("seconds") or 0
            if r.get("error"):
                row["errors"][str(r["error"])[:160]] += 1
        day = Path(path).stem
        for (agent, task), row in days.items():
            self.store.add(f"ai-agent-research/{agent}/daily-runs", f"{day}:{task}", day,
                           {"day": day, "task": task, "done": row["done"], "failed": row["failed"], "other": row["other"],
                            "seconds": round(row["seconds"]), "errors": dict(row["errors"].most_common(12)), "src": path})


def _stamp(path):
    got = re.search(r"_(\d{8})T(\d{6})Z", path)
    return datetime.strptime("".join(got.groups()), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).isoformat() if got else None


def _pair(goals):
    return [_r(goals.get("home")), _r(goals.get("away"))] if isinstance(goals, dict) else goals


def _r(value):
    return round(value, 6) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def engine_of(key, version):
    """The V-number a model names itself by. A model with its own name keeps it: the v1 in ``fixed-always-1-1-v1`` is not V1."""
    got = re.search(r"(?:^|[^a-z0-9])v(\d{1,2})(?![0-9.])", str(key or version or ""), re.I)
    if got:
        return f"V{int(got.group(1))}"
    return "other-" + re.sub(r"[^a-z0-9]+", "-", str(key or version or "unlabelled").lower()).strip("-")[:40]


# ------------------------------------------------------------------ doubles, agents' findings, settings

ROLE = {"website_daily": "official", "earlier_daily_series": "daily pick, not shown that day", "comparison": "comparison",
        "research": "research", "private": "private manual pick"}


def doubles(store, root, now):
    """Every frozen five or ten double with its lines, reasons and graded result, through the project's own history module."""
    sys.path.insert(0, str(REPO))
    try:
        import exact_five_history as history
        import method_registry
        rows, _, _ = history.collect(root, now)
    finally:
        sys.path.pop(0)
    series = {s: m["id"] for m in method_registry.METHODS for s in m["series"]}
    for row in rows:
        s, unselected = row["settlement"], row["category"] == "unselected"
        engine = doubles_engine(row, series)
        chosen = {"official": False, "role": "rejected candidate"} if unselected else \
            {"official": row["role"] == "website_daily", "role": ROLE.get(row["role"], row["role"])}
        store.add(f"prediction-history/doubles/{engine}", f"{row['series']}|{row['path']}|{hashlib.sha1(json.dumps(row['lines']).encode()).hexdigest()[:8] if unselected else ''}", row.get("day"), {
            "day": row.get("day"), "method": row["method"], "version": row.get("version"), **chosen, "category": row["category"],
            "matches": [{"id": l.get("fixture_id"), "home": l.get("home_team"), "away": l.get("away_team"), "home_id": l.get("home_team_id"),
                         "away_id": l.get("away_team_id"), "kickoff": iso(l.get("kickoff_utc"))} for l in row["legs"]],
            "lines": [f"{a} & {b}" for a, b in row["lines"]], "chance_of_five": _r(row.get("coverage5")), "chance_of_ten": _r(row.get("coverage10")),
            "predicted": iso(row.get("predicted_at")), "locked": iso(row.get("cutoff")), "flags": row["original_flags"],
            "result": s["status"], "finals": s["finals"], "five_hit": s["five_hit"], "winning_line": s["five_rank"],
            "ten_hit": s["ten_hit"], "problems": row["validation"]["errors"], "warnings": row["validation"]["warnings"],
            "record_sha256": row.get("record_sha256"), "raw": "data/" + row["path"]})
    return len(rows)


def doubles_engine(row, series):
    text = str(row.get("method") or "")
    got = re.search(r"\bV(\d{1,2})\b", text)
    if got:
        return f"V{int(got.group(1))}"
    name = series.get(row["series"], "")
    got = re.match(r"V(\d{1,2})\b", name)
    if got:
        return f"V{int(got.group(1))}"
    return "other-" + re.sub(r"[^a-z]+", "-", (text or row["series"]).split("·")[0].lower()).strip("-")


def unofficial(store, root):
    """The owner's own, unofficial pairs, one or two a day: their own folders, never counted with the official pick."""
    for folder, kind, mark in (("unofficial_pairs", "unofficial", ""), ("unofficial_pairs_2", "unofficial_2", " second")):
        for path in sorted((Path(root) / "zz_agents" / folder / "decisions").glob("*.json")):
            x, rel = json.loads(path.read_text(encoding="utf-8")), f"data/zz_agents/{folder}/decisions/{path.name}"
            graded = Path(root) / "zz_agents/hit_miss" / kind / path.name
            g = json.loads(graded.read_text(encoding="utf-8")) if graded.exists() else {}
            store.add("prediction-history/unofficial-pair", x["day"] + mark, x["day"], {
                "day": x["day"], "official": False, "role": "unofficial", "engine": x.get("prediction_engine") or "V63", "version": x.get("version"), "status": x.get("status", "frozen"), "lines": x.get("lines"),
                "chance_of_five": _r(x.get("coverage")), "locked": iso(x.get("issued")), "result": g.get("result"), "winning_line": g.get("winning_line"),
                "matches": [{k: m.get(k) for k in ("fixture_id", "home", "away", "kickoff", "score")} for m in g.get("matches") or []],
                "record_sha256": x.get("record_sha256"), "raw": rel})


def abstentions(store, root):
    """Days on which the official engine made no pick, with its recorded reason."""
    for path in sorted((Path(root) / "zz_agents/exact_five_big/decisions").glob("*.json")):
        x = json.loads(path.read_text(encoding="utf-8"))
        if x.get("status") == "skipped":
            store.add("prediction-history/no-pick-days", x["day"], x["day"],
                      {"day": x["day"], "version": x.get("version"), "reason": x.get("reason"), "raw": f"data/zz_agents/exact_five_big/decisions/{path.name}"})


FINDINGS = "data/zz_agents/results.json"


def findings(store, repo, since):
    """What each agent reported, taken from every published copy of the file the agents overwrite.

    ``results.json`` holds only the newest report per task, so earlier findings exist only in git history. The
    figures tick over every few minutes, so one line is kept each time an agent said something new that day."""
    span = f"{since}..HEAD" if since else "HEAD"
    commits = git("log", "--reverse", "--format=%H", span, "--", FINDINGS, cwd=repo).split()
    for commit in commits:
        try:
            reports = json.loads(git("show", f"{commit}:{FINDINGS}", cwd=repo))
        except (RuntimeError, ValueError):
            continue
        for task, r in reports.items():
            if not isinstance(r, dict) or not r.get("at"):
                continue
            agent, _, kind = task.partition(".")
            words = re.sub(r"\d+(?:[.,]\d+)*", "#", str(r.get("summary")))        # "Checked 3 matches" and "Checked 4 matches" say the same
            key = f"{kind}:{str(r['at'])[:10]}:{hashlib.sha1(words.encode()).hexdigest()[:10]}"
            dataset = f"ai-agent-research/{agent}/findings"
            if key not in store.latest(dataset):
                store.add(dataset, key, r["at"], {"task": kind, "at": iso(r["at"]), "summary": r.get("summary"), "metrics": r.get("metrics"),
                                                  "published_in": commit[:12]})
    return len(commits)


def settings(store, repo, since):
    """Every version of the fitted weights, calibrations and registrations, with their content."""
    want = re.compile(r"^data/(?!prematch/|v21_sources/).*(?:weights|registration|calibration|model_params|exact_rules|switch|protocol)[^/]*\.json$")
    span = f"{since}..HEAD" if since else "HEAD"
    log = git("log", "--reverse", "--no-renames", "--diff-filter=AM", "--name-only", "--format=%x01%H %cI", span, "--", "data", cwd=repo)
    n = 0
    for block in log.split("\x01")[1:]:
        head, *names = [x for x in block.split("\n") if x.strip()]
        commit, at = head.split()
        for name in names:
            if want.match(name):
                body = git("show", f"{commit}:{name}", cwd=repo, binary=True)
                if len(body) > 400_000:
                    continue
                try:
                    content = json.loads(body)
                except ValueError:
                    continue
                n += store.add("training-data/settings", f"{name}@{hashlib.sha256(body).hexdigest()[:16]}", at,
                               {"file": name, "saved": iso(at), "sha256": hashlib.sha256(body).hexdigest(), "content": content, "commit": commit[:12]})
    return n


def agents(store, now):
    """Who the agents are, and which AI service and model each one was set to use. A new line when that changes."""
    sys.path.insert(0, str(REPO))
    try:
        from zz_agent_tools import AGENTS
    finally:
        sys.path.pop(0)
    def model(name):                                                     # the workflow passes the repository's settings
        return os.environ.get(name) or "not known to this run"
    ai = {"zz-news": [{"provider": "Google Gemini", "model": model("GEMINI_MODEL")}, {"provider": "OpenAI", "model": model("OPENAI_MODEL")}],
          "zz-design": [{"provider": "Anthropic Claude", "model": model("ANTHROPIC_MODEL"), "use": "website repair advice only"}]}
    for name, does in AGENTS.items():
        store.add("ai-agent-research/agents", name, now.isoformat(), {"agent": name, "does": does, "engine": "Python program", "ai_services": ai.get(name, [])})


GUIDE = """# ZicZac Predict AI: history archive

The permanent, organised copy of what the project has collected and predicted. The workflow "History archive" on
main adds to it every three hours. Do not edit it by hand. The original files stay on main under `data/`.

| Folder | What is in it |
| --- | --- |
| `finished-matches` | One line per finished match: 90-minute score, half-time score when reported, and whether the result was checked |
| `football-data` | Fixtures, match statistics and expected goals, player statistics, line-ups and formations, injuries, events, price lists |
| `team-history` | Every team by its provider id, with the names it was seen under, and a record per season |
| `prediction-history` | Doubles and match forecasts, one folder per engine, never shared. Official days: V63 to 28 December 2026, V65 from 29 December. V64 is a private comparison |
| `ai-agent-research` | What each agent found, and its daily totals of finished and failed tasks |
| `training-data` | Every version of the fitted weights, calibrations and registrations |
| `historical-archive` | The SHA-256 of every data file on main, and alerts about locked records that changed |

* Files are lines of JSON, one file a month (a year before 2024). Full or old months are compressed (`.jsonl.gz`).
* `k` is the record's key and `rev` its version. A correction is a new line with a higher `rev`. The old line stays.
* `src` or `raw` is the file on main it came from. An empty value means no source reported it.
* Season records are worked out from the stored matches, which can be fewer than were played. They are not official tables.
* `checksums.json` has the SHA-256 of every file here. `state.json` says how far the archive goes.

Football data comes from API-Football and other providers under their own terms. Do not resell it.
"""


# ------------------------------------------------------------------ tables worked out from the matches

def tables(store, folder):
    """Team records per season. Written again on each run: they follow from the matches, so nothing can be lost."""
    seasons, names = defaultdict(lambda: Counter()), store.latest("team-history/teams")
    for m in store.latest("finished-matches/matches").values():
        t = when(m["kickoff"])
        season = m["season"] or t.year
        (hg, ag), league = m["score"], m["league"] or 0
        for team, goals, against, side in ((m["home"], hg, ag, "home"), (m["away"], ag, hg, "away")):
            c = seasons[(season, league, team)]
            c["played"] += 1
            c[side] += 1
            c["won" if goals > against else "lost" if goals < against else "drawn"] += 1
            c["scored"] += goals
            c["conceded"] += against
            c["clean_sheets"] += against == 0
            c["checked"] += m["verified"]
    by = defaultdict(list)
    for (season, league, team), c in seasons.items():
        by[season].append([league, team, (names.get(team) or {}).get("known_as", [""])[0], *(c[k] for k in (
            "played", "home", "away", "won", "drawn", "lost", "scored", "conceded", "clean_sheets")), 3 * c["won"] + c["drawn"], c["checked"]])
    out = Path(folder) / "team-history/season-records"
    out.mkdir(parents=True, exist_ok=True)
    head = ["league_id", "team_id", "team", "played", "home", "away", "won", "drawn", "lost", "scored", "conceded", "clean_sheets",
            "points_from_stored_matches", "checked_results"]
    for season, rows in by.items():
        body = io.StringIO()
        w = csv.writer(body, lineterminator="\n")
        w.writerow(head)
        w.writerows(sorted(rows, key=lambda r: (r[0], -r[12], r[1])))
        _write(out / f"{season}.csv", body.getvalue())
    return len(seasons)


def _write(path, text):
    path = Path(path)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8", newline="\n")
    os.replace(part, path)
    return True


# ------------------------------------------------------------------ one run

def changed_files(repo, since):
    """Data files added or changed since the last run (all of them the first time)."""
    if since:
        names = git("diff", "--name-only", "--no-renames", "--diff-filter=AM", "-z", since, "HEAD", "--", "data", cwd=repo)
    else:
        names = git("ls-tree", "-r", "-z", "--name-only", "HEAD", "--", "data", cwd=repo)
    return [n for n in names.split("\0") if n and not n.startswith("data/archive/")]       # not the archive's own report


def bookmark(folder):
    path = Path(folder) / "state.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def run(repo, folder, now=None, log=print):
    from . import integrity
    now = now or datetime.now(timezone.utc)
    repo, folder = Path(repo), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    state, head = bookmark(folder), git("rev-parse", "HEAD", cwd=repo)
    since = state.get("source_commit")
    if since and git("cat-file", "-t", since, cwd=repo, check=False) != "commit":
        raise RuntimeError(f"The last archived commit {since[:12]} is not in this copy. Fetch the full history first.")
    if since and git("merge-base", since, head, cwd=repo, check=False) != since:
        raise RuntimeError("main no longer contains the last archived commit. Someone rewrote its history: look before archiving on top.")
    store = Store(folder, now)
    collector = Collector(store, repo)
    files = changed_files(repo, since)
    log(f"{len(files)} data files to look at since {since[:12] if since else 'the beginning'}")
    # Results and fixtures first: the other records are filed under their match's month.
    first = re.compile(r"/results/|verified_results|legacy_results|settlements/|/(?:team|league|h2h)_|fixture_lists/|/fixtures/[\d-]+\.json|early_history/blobs")
    early, late = [], []
    for f in files:
        (early if first.search(f) else late).append(f)
    read = sum(collector.read(f) for f in early)
    collector.settle_results()
    collector.settle_teams()
    log(f"{read} result and fixture files read")
    read += sum(collector.read(f) for f in late)
    collector.settle_results()
    collector.settle_teams()
    log(f"{read} files read in all")
    graded = doubles(store, repo / "data", now)
    unofficial(store, repo / "data")
    abstentions(store, repo / "data")
    published = findings(store, repo, since)
    settings(store, repo, since)
    agents(store, now)
    log(f"{graded} doubles, {published} agent publications")
    ledger = integrity.record(store, repo, since, files, now)
    store.flush()
    closed = store.close_old_months()
    tables(store, folder)
    _write(folder / "README.md", GUIDE)
    runs = state.get("runs", 0) + 1
    summary = {"schema": SCHEMA, "source_commit": head, "previous_commit": since, "finished_at": now.isoformat(timespec="seconds"), "runs": runs,
               "files_looked_at": len(files), "files_read": read, "added": dict(sorted(store.added.items())),
               "not_stored": dict(collector.ignored), "could_not_read": collector.unread[:50], "could_not_read_total": len(collector.unread),
               "integrity": ledger, "closed": [p.name for p in closed]}
    _write(folder / "state.json", json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    integrity.seal(folder)
    return summary, store


def main(argv=None):
    parser = argparse.ArgumentParser(description="Add new project data to the permanent archive.")
    parser.add_argument("--archive", required=True, help="folder with the history-archive branch")
    parser.add_argument("--repo", default=str(REPO))
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--status", help="also write the status file for the website here")
    args = parser.parse_args(argv)
    from . import integrity, status
    if args.verify:
        problems = integrity.verify(args.archive)
        print("\n".join(problems) or "Every stored file matches its SHA-256")
        return 1 if problems else 0
    summary, store = run(args.repo, args.archive)
    print(json.dumps({k: summary[k] for k in ("source_commit", "files_looked_at", "files_read", "added", "not_stored", "could_not_read_total")}, indent=1))
    if args.status:
        _write(args.status, json.dumps(status.build(args.repo, args.archive, summary, store), indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
