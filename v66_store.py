"""Append-only PostgreSQL journal, with version recovery and a new-session read check."""

import os
from datetime import datetime
from pathlib import Path
from v66_data import folder, digest, read, VERSION, UTC, save
from v66_live import verify


def records(root):
    base = folder(root)
    for p in sorted(base.rglob("*.json")):
        if not p.is_file():
            continue
        path = p.relative_to(base)
        if path.parts[0] == "storage":
            continue
        doc = read(p)
        if not isinstance(doc, dict):
            raise ValueError("unreadable V66 record")
        key = path.as_posix()
        sha = digest(doc)
        if path.parts[0] == "history":
            if sha != path.stem:
                raise ValueError("recovery hash mismatch")
            key = Path(*path.parts[1:-1]).as_posix() + ".json"
        kind = key.split("/")[0]
        if kind in ("decisions", "market_locks", "market_previews", "previews"):
            verify(doc)
        yield (kind, key, sha), doc


def mirror(root, url):
    import psycopg
    from psycopg.types.json import Jsonb

    expected = set()
    added = 0
    options = dict(
        connect_timeout=6, options="-c statement_timeout=15000 -c lock_timeout=4000"
    )
    with psycopg.connect(url, **options) as db:
        db.execute("SELECT pg_advisory_xact_lock(661012)")
        db.execute("""CREATE TABLE IF NOT EXISTS ziczac_v66_journal_v1 (
            category text NOT NULL, name text NOT NULL, sha text NOT NULL, version text NOT NULL,
            received timestamptz NOT NULL DEFAULT now(), body jsonb NOT NULL,
            PRIMARY KEY(category,name,sha))""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS ziczac_v66_lock_v1
            ON ziczac_v66_journal_v1(name) WHERE category='decisions'""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS ziczac_v66_market_lock_v1
            ON ziczac_v66_journal_v1(name) WHERE category='market_locks'""")
        db.execute("ALTER TABLE ziczac_v66_journal_v1 ENABLE ROW LEVEL SECURITY")
        existing = set(
            db.execute("SELECT category,name,sha FROM ziczac_v66_journal_v1")
        )
        for ident, doc in records(root):
            if ident in expected:
                continue
            expected.add(ident)
            if ident in existing:
                continue
            db.execute(
                "INSERT INTO ziczac_v66_journal_v1(category,name,sha,version,body) VALUES(%s,%s,%s,%s,%s)",
                (*ident, doc.get("version", VERSION), Jsonb(doc)),
            )
            added += 1
        if not expected:
            raise ValueError("no V66 data")
    # A second connection proves the transaction survived commit. Compare
    # identities and read back full locked forecasts including their seals.
    with psycopg.connect(url, **options) as db:
        rows = set(db.execute("SELECT category,name,sha FROM ziczac_v66_journal_v1"))
        if not expected.issubset(rows):
            raise ValueError("incomplete PostgreSQL readback")
        locks = 0
        for body, sha in db.execute(
            "SELECT body,sha FROM ziczac_v66_journal_v1 WHERE category IN ('decisions','market_locks')"
        ):
            verify(body)
            if digest(body) != sha:
                raise ValueError("database lock changed")
            locks += 1
    return dict(
        inserted=added,
        total=len(rows),
        confirmed=len(expected),
        locks=locks,
        manifest=digest(sorted(expected)),
    )


def checkpoint(root=None, url=None):
    root = Path(root) if root else Path(__file__).parent / "data"
    url = (
        url or os.environ.get("DATABASE_URL") or os.environ.get("FORECAST_DATABASE_URL")
    )
    if not folder(root).exists():
        return {"state": "no data"}
    receipt = dict(at=datetime.now(UTC).isoformat(), state="not configured")
    if url:
        try:
            receipt.update(mirror(root, url), state="confirmed")
        except Exception as exc:
            receipt.update(state="retry pending", fault=type(exc).__name__)
    print("V66 PostgreSQL", receipt)
    return receipt


def recovery_check(root):
    """Prove the full Git journal restores into an empty PostgreSQL cluster.
    The local cluster is disposable and is never counted as an external mirror.
    """
    from tempfile import TemporaryDirectory
    import subprocess
    from psycopg.conninfo import make_conninfo

    candidates = list(Path("/usr/lib/postgresql").glob("*/bin/initdb"))
    if not candidates:
        raise RuntimeError("PostgreSQL binaries unavailable")
    bins = max(candidates, key=lambda x: int(x.parent.parent.name)).parent
    with TemporaryDirectory(prefix="zz66-") as d:

        def run(*cmd):
            subprocess.run(
                [str(bins / cmd[0]), *cmd[1:]],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                check=True,
                timeout=30,
                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            )

        data = str(Path(d) / "pg")
        run(
            "initdb",
            "-D",
            data,
            "--encoding=UTF8",
            "--auth-local=trust",
            "--auth-host=reject",
            "--username=v66_restore",
        )
        run(
            "pg_ctl",
            "-D",
            data,
            "-l",
            str(Path(d) / "log"),
            "-o",
            f"-k {d} -c listen_addresses='' -c unix_socket_permissions=0700",
            "-w",
            "start",
        )
        try:
            url = make_conninfo(host=d, dbname="postgres", user="v66_restore")
            first = mirror(root, url)
            again = mirror(root, url)
            if again["inserted"] or first["manifest"] != again["manifest"]:
                raise ValueError("restore did not reproduce")
            return first
        finally:
            run("pg_ctl", "-D", data, "-m", "fast", "-w", "stop")


def test_backup(root):
    base = folder(root)
    if not base.is_dir():
        return
    path = base / "storage" / "recovery.json"
    now = datetime.now(UTC)
    last = read(path, {})
    if (
        last.get("at")
        and (now - datetime.fromisoformat(last["at"])).total_seconds() < 3600
    ):
        return
    receipt = dict(
        at=now.isoformat(),
        state="unverified",
        scope="isolated PostgreSQL recovery from repository",
    )
    try:
        receipt.update(recovery_check(root), state="restored")
    except Exception as exc:
        receipt.update(fault=type(exc).__name__)
    save(path, receipt)
    print("V66 backup check", receipt)
