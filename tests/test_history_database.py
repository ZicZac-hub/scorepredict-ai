"""The history archive in PostgreSQL (supabase/migrations), run against a pretend GitHub in a throwaway database."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
import uuid

import pytest

psycopg = pytest.importorskip("psycopg")
HERE = Path(__file__).resolve().parents[1] / "supabase"
API, RAW = "https://api.github.com/repos/ZicZac-hub/scorepredict-ai/git/", "https://raw.githubusercontent.com/ZicZac-hub/scorepredict-ai/"

# GitHub's answers come from a table. A file with zero bytes travels as hex, because a text value cannot hold them.
STUB = """
create schema extensions; create extension pgcrypto with schema extensions;
do $$ declare r text; begin foreach r in array array['anon','authenticated','service_role'] loop
  if not exists (select from pg_roles where rolname = r) then execute 'create role ' || r; end if; end loop; end $$;
create table extensions.fake (url text primary key, status int not null, body bytea);
create function extensions.http_get(u varchar) returns table (status int, content varchar) language sql as $$
  select coalesce(f.status, 404), case when position('\\x00'::bytea in f.body) > 0 then 'hex:' || encode(f.body, 'hex') else convert_from(f.body, 'UTF8') end
  from (select 1) x left join extensions.fake f on f.url = u $$;
create function extensions.text_to_bytea(t text) returns bytea language sql immutable as $$ select case when t like 'hex:%' then decode(substr(t, 5), 'hex') else convert_to(t, 'UTF8') end $$;
create schema cron; create table cron.job (jobname text primary key, schedule text, command text);
create function cron.schedule(a text, b text, c text) returns int language sql as $$ insert into cron.job values (a, b, c); select 1 $$;
"""


def blob(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


class Hub:
    """Both branches as GitHub would list and serve them."""

    def __init__(self, url):
        self.url, self.files, self.n = url, {"history": {}, "agents": {}}, 0
        with psycopg.connect(url, autocommit=True) as db:
            db.execute(STUB)
            db.execute((HERE / "baseline/v66_private.sql").read_text(encoding="utf-8"))
            for part in sorted((HERE / "migrations").glob("*.sql")):
                db.execute(part.read_text(encoding="utf-8"))
        for i in range(12):
            self.files["history"][f"team-history/season-records/{i}.csv"] = b"league,team\n%d,1\n" % i
            self.files["agents"][f"v65/reviews/{i}.json"] = json.dumps({"n": i}).encode()

    def answer(self, url, body, status=200):
        with psycopg.connect(self.url) as db:
            db.execute("insert into extensions.fake values (%s,%s,%s) on conflict (url) do update set status = excluded.status, body = excluded.body", (url, status, body))

    def publish(self, source, broken=()):
        self.n += 1
        head = f"{self.n:040x}"
        branch, folder = ("history-archive", "") if source == "history" else ("main", "data/zz_agents/")
        self.answer(API + "ref/heads/" + branch, json.dumps({"object": {"sha": head}}).encode())
        tree = [{"path": p, "type": "blob", "mode": "100644", "sha": blob(b), "size": len(b)} for p, b in self.files[source].items()]
        self.answer(API + f"trees/{head}{':data/zz_agents' if folder else ''}?recursive=1", json.dumps({"sha": head, "truncated": False, "tree": tree}).encode())
        for p, b in self.files[source].items():
            self.answer(RAW + f"{head}/{folder}{p}", b"cut off" if p in broken else b)
        return head

    def call(self, sql, *args):
        """Every call is a new session, as each scheduled run is."""
        with psycopg.connect(self.url) as db:
            return db.execute(sql, args).fetchone()[0]

    def pull(self, source="history"):
        return self.call("select ziczac_archive.pull(%s)", source)

    def content(self, source, path, version=None):
        return self.call("select ziczac_archive.content(%s,%s,%s)", source, path, version)


@pytest.fixture
def hub():
    base = os.environ.get("TEST_DATABASE_URL")
    if not base:
        pytest.skip("An isolated TEST_DATABASE_URL is required for PostgreSQL integration")
    from psycopg.conninfo import make_conninfo
    name = "archive_" + uuid.uuid4().hex[:12]
    with psycopg.connect(base, autocommit=True) as db:
        if not db.execute("select rolsuper from pg_roles where rolname = current_user").fetchone()[0]:
            pytest.skip("creating roles and extensions needs the test server's own administrator")
        db.execute(f"create database {name}")
    try:
        yield Hub(make_conninfo(base, dbname=name))
    finally:
        with psycopg.connect(base, autocommit=True) as db:
            db.execute(f"drop database {name} with (force)")


MATCHES = "finished-matches/matches/2026/2026-12.jsonl"


def test_growing_files_store_only_their_new_end_and_every_version_can_be_rebuilt(hub):
    rows = [json.dumps({"k": str(i), "rev": 1, "names": ["Café", "São Paulo"], "score": [i, 0]}, ensure_ascii=False).encode() + b"\n" for i in range(300)]
    packed = gzip.compress(b"\0" * 50 + os.urandom(500), mtime=0)
    hub.files["history"][MATCHES] = b"".join(rows[:100])
    hub.files["history"]["historical-archive/integrity/files/2026/2026-12.001.jsonl.gz"] = packed
    hub.publish("history")
    first = hub.pull()
    assert first["added"] == first["listed"] == 14 and first["missing"] == 0 and first["problems"] == {}
    again = hub.pull()                                   # a second run, a new session: nothing is written twice
    assert again["added"] == 0 and hub.call("select count(*) from ziczac_archive.versions") == 14
    seen = [hub.files["history"][MATCHES]]
    for upto in (180, 300):
        hub.files["history"][MATCHES] = b"".join(rows[:upto])
        hub.publish("history")
        out = hub.pull()
        assert out["added"] == 1 and out["bytes"] == len(b"".join(rows[:upto])) - len(seen[-1])
        seen.append(hub.files["history"][MATCHES])
    assert [hub.content("history", MATCHES, blob(b)) for b in seen] == seen
    assert hub.content("history", MATCHES) == seen[-1]
    assert hub.content("history", "historical-archive/integrity/files/2026/2026-12.001.jsonl.gz") == packed
    # A rewritten file is not a longer one: it is kept whole, beside every earlier version.
    hub.files["history"][MATCHES] = b"".join(rows[50:])
    hub.publish("history")
    hub.pull()
    assert hub.content("history", MATCHES) == b"".join(rows[50:]) and hub.content("history", MATCHES, blob(seen[0])) == seen[0]
    assert hub.call("select ziczac_archive.verify()") == {"versions": 17, "bad": []}


def test_a_damaged_download_is_refused_and_repaired_by_the_next_run(hub):
    hub.files["history"][MATCHES] = b'{"k":"1"}\n'
    hub.publish("history", broken=(MATCHES,))
    out = hub.pull()
    assert out["added"] == 12 and out["missing"] == 1 and "fingerprint" in out["problems"][MATCHES]
    assert hub.content("history", MATCHES) is None
    head = hub.publish("history")
    hub.answer(API + "ref/heads/history-archive", b"", status=503)         # GitHub is away
    with pytest.raises(psycopg.Error, match="HTTP 503"):
        hub.pull()
    hub.answer(API + "ref/heads/history-archive", json.dumps({"object": {"sha": head}}).encode())
    assert hub.pull()["added"] == 1 and hub.content("history", MATCHES) == b'{"k":"1"}\n'


def test_nothing_stored_can_be_changed_and_tampering_is_found(hub):
    hub.publish("history")
    hub.pull()
    for statement in ("update ziczac_archive.chunks set bytes = ''", "delete from ziczac_archive.versions", "truncate ziczac_archive.runs", "delete from ziczac_archive.checks"):
        with psycopg.connect(hub.url) as db, pytest.raises(psycopg.Error, match="append-only"):
            db.execute(statement)
    with psycopg.connect(hub.url) as db:                  # an administrator switching the protection off
        db.execute("set session_replication_role = replica")
        db.execute("update ziczac_archive.chunks set bytes = 'x' where path = 'team-history/season-records/3.csv'")
    assert hub.call("select ziczac_archive.verify()")["bad"] == ["history:team-history/season-records/3.csv"]
    with psycopg.connect(hub.url) as db:                  # a lost middle part of a growing file
        db.execute("set session_replication_role = replica")
        db.execute("update ziczac_archive.versions set size_bytes = 1 where path = 'team-history/season-records/4.csv'")
    assert len(hub.call("select ziczac_archive.verify()")["bad"]) == 2
    for role in ("anon", "authenticated", "service_role"):
        with psycopg.connect(hub.url) as db, pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute(f"set role {role}")
            db.execute("select * from ziczac_archive.health")


def test_agent_records_logs_and_working_reports(hub):
    log = [json.dumps({"agent": "zz-audit", "at": f"2026-12-28T0{i}:00:00+00:00", "outcome": o, "task": "settlement"}).encode() + b"\n"
           for i, o in enumerate(("done", "retry", "done", "failed"))]
    pick = {"day": "2026-12-29", "prediction_engine": "V65", "status": "frozen", "cutoff": "2026-12-28T13:00:04+00:00", "issued": "2026-12-28T13:00:11+00:00",
            "lines": [["0-0", "1-0"]] * 5, "coverage": .112, "v65": {"weights": {"v63": .65, "v64": .35}}}
    mine = hub.files["agents"]
    mine.update({"runs/2026-12-28.jsonl": b"".join(log[:2]), "results.json": b'{"n":1}', "v66/decisions/2026-12-29.json": b"{}", "queue.json": b"{}",
                 "exact_five_big/decisions/2026-12-29.json": json.dumps(pick).encode()})
    hub.publish("agents")
    assert hub.pull("agents")["added"] == 15               # V66 has its own archive, the queue is not a record
    mine.update({"runs/2026-12-28.jsonl": b"".join(log), "results.json": b'{"n":2}', "exact_five_big/decisions/2026-12-30.json": json.dumps({**pick, "day": "2026-12-30"}).encode()})
    hub.publish("agents")
    out = hub.pull("agents")
    assert (out["added"], out["held_back"], out["missing"]) == (2, 1, 0)      # the working report waits six hours, the log and the pick never do
    with psycopg.connect(hub.url) as db:
        assert db.execute("select agent, tasks, done, failed, retried from ziczac_archive.agent_work").fetchall() == [("zz-audit", 4, 2, 1, 1)]
        got = db.execute("select day, engine, status, five_lines, track from ziczac_archive.official_picks order by day").fetchall()
        assert got == [(d, "V65", "frozen", pick["lines"], "exact_five_big") for d in ("2026-12-29", "2026-12-30")]
        assert db.execute("select source, missing, delayed from ziczac_archive.health").fetchall() == [("agents", 0, False)]


def test_v66_keeps_every_lock_and_only_two_copies_a_day_of_a_provisional_preview(hub):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("Australia/Sydney")).date()
    day = lambda n: (today + timedelta(days=n)).isoformat()  # noqa: E731
    lock = {"sha": "a" * 64, "issued": "2026-12-28T13:00:00+00:00", "games": [{"ko": 1798470000}], "pair": {"lines": [["0-0", "0-0", .1]] * 5}}
    files = {f"agents/{i}.json": b'{"n":1}' for i in range(10)}
    files |= {f"decisions/{day(0)}.json": json.dumps(lock).encode(), f"previews/{day(1)}-preview.json": b'{"v":1}', f"previews/{day(6)}-preview.json": b'{"v":1}'}

    def publish(n):
        head, listed = f"{n:040x}", [{"path": p, "type": "blob", "mode": "100644", "sha": blob(b), "size": len(b)} for p, b in files.items()]
        hub.answer(API + "ref/heads/main", json.dumps({"object": {"sha": head}}).encode())
        hub.answer(API + f"trees/{head}:data/zz_agents/v66?recursive=1", json.dumps({"sha": head, "truncated": False, "tree": listed}).encode())
        for p, b in files.items():
            hub.answer(RAW + f"{head}/data/zz_agents/v66/{p}", b)
        return hub.call("select v66_private.sync(60, true)")

    first = publish(1)
    assert (first["inserted"], first["pending"], first["held_back"], first["problems"]) == (12, 0, 1, {})     # six days ahead waits
    files |= {f"previews/{day(1)}-preview.json": b'{"v":2}', "agents/0.json": b'{"n":2}', f"history/previews/{day(1)}-preview/{hashlib.sha256(b'{}').hexdigest()}.json": b"{}"}
    again = publish(2)
    assert (again["inserted"], again["pending"], again["held_back"], again["problems"]) == (1, 0, 3, {})      # the worker's new report alone
    with psycopg.connect(hub.url) as db:
        assert db.execute("select missing, held_back, frozen, agent_count, delayed from v66_private.health").fetchone() == (0, 3, 1, 10, False)
        assert {r[0] for r in db.execute("select jobname from cron.job")} == {"ziczac-agents", "ziczac-history", "ziczac-v68", "ziczac-verify"}


def _server():
    found = sorted(Path("/usr/lib/postgresql").glob("*/bin/initdb"), key=lambda p: int(p.parent.parent.name))
    if not found or os.geteuid() == 0:                    # PostgreSQL refuses to run as root
        pytest.skip("needs PostgreSQL's programs and an ordinary user")
    return found[-1].parent


def test_a_killed_server_keeps_every_saved_record_and_a_backup_restores_them(tmp_path):
    """The power goes off during a save; then the whole archive is rebuilt from a backup in an empty server."""
    bins, made = _server(), []
    env = {"PATH": f"{bins}:/usr/bin:/bin", "LC_ALL": "C"}

    def run(*cmd):
        subprocess.run([str(bins / cmd[0]), *map(str, cmd[1:])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60, env=env)

    def start(name):
        home = Path("/tmp") / ("zzpg-" + uuid.uuid4().hex[:8])      # a socket path must stay short
        home.mkdir()
        made.append(home)
        run("initdb", "-D", home / "data", "--encoding=UTF8", "--auth=trust", "--username=owner")
        return home

    def up(home):
        run("pg_ctl", "-D", home / "data", "-l", home / "log", "-o", f"-k {home} -c listen_addresses=''", "-w", "start")
        return f"host={home} dbname=postgres user=owner"

    try:
        one = start("one")
        hub = Hub(up(one))
        hub.files["history"][MATCHES] = b'{"k":"1"}\n' * 5000
        hub.publish("history")
        assert hub.pull()["missing"] == 0
        before = hub.call("select json_agg(v order by path) from (select path, sha256 from ziczac_archive.versions) v")
        hub.files["history"][MATCHES] += b'{"k":"2"}\n' * 5000
        hub.publish("history")
        unsaved = psycopg.connect(hub.url)
        unsaved.execute("select ziczac_archive.pull('history')")             # saved nothing yet: no commit
        main = (one / "data/postmaster.pid").read_text().split()[0]          # the power goes: every process at once
        for pid in (main, *subprocess.run(["pgrep", "-P", main], capture_output=True, text=True).stdout.split()):
            os.kill(int(pid), signal.SIGKILL)
        with pytest.raises(psycopg.Error):
            unsaved.execute("select 1")
        for _ in range(100):
            if not Path("/proc", main).exists():
                break
            time.sleep(.1)
        up(one)
        assert hub.call("select json_agg(v order by path) from (select path, sha256 from ziczac_archive.versions) v") == before
        assert hub.call("select ziczac_archive.verify()")["bad"] == []
        assert hub.pull()["added"] == 1                                       # the interrupted save is simply done again
        assert hub.content("history", MATCHES) == hub.files["history"][MATCHES]
        want = hub.call("select json_agg(v order by path, blob) from (select path, blob, sha256 from ziczac_archive.versions) v")
        run("pg_dump", "-h", one, "-U", "owner", "-Fc", "-f", tmp_path / "backup", "postgres")
        two = start("two")
        other = up(two)
        with psycopg.connect(other, autocommit=True) as db:
            for role in ("anon", "authenticated", "service_role"):
                db.execute("create role " + role)
        run("pg_restore", "-h", two, "-U", "owner", "-d", "postgres", tmp_path / "backup")
        copy = Hub.__new__(Hub)
        copy.url = other
        assert copy.call("select json_agg(v order by path, blob) from (select path, blob, sha256 from ziczac_archive.versions) v") == want
        assert copy.call("select ziczac_archive.verify()")["bad"] == [] and copy.content("history", MATCHES) == hub.files["history"][MATCHES]
        with psycopg.connect(other) as db, pytest.raises(psycopg.Error, match="append-only"):
            db.execute("delete from ziczac_archive.chunks")
    finally:
        for home in made:
            subprocess.run([str(bins / "pg_ctl"), "-D", str(home / "data"), "-m", "immediate", "stop"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            shutil.rmtree(home, ignore_errors=True)
