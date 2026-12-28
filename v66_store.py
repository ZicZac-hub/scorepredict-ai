"""Replayable PostgreSQL mirror of the repository journal. No UPDATE or DELETE grants needed."""

import os
from pathlib import Path
from v66_data import folder, digest, read, VERSION
from v66_live import verify


def mirror(root, url):
    import psycopg
    from psycopg.types.json import Jsonb

    base = folder(root)
    added = 0
    with psycopg.connect(
        url,
        connect_timeout=6,
        options="-c statement_timeout=10000 -c lock_timeout=3000",
    ) as db:
        db.execute("SELECT pg_advisory_xact_lock(661012)")
        db.execute("""CREATE TABLE IF NOT EXISTS ziczac_v66_journal_v1 (
            category text NOT NULL, name text NOT NULL, sha text NOT NULL, version text NOT NULL,
            received timestamptz NOT NULL DEFAULT now(), body jsonb NOT NULL,
            PRIMARY KEY(category,name,sha))""")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS ziczac_v66_lock_v1
            ON ziczac_v66_journal_v1(name) WHERE category='decisions'""")
        existing = set(
            db.execute("SELECT category,name,sha FROM ziczac_v66_journal_v1")
        )
        for path in sorted(base.rglob("*.json")):
            key = path.relative_to(base).as_posix()
            kind = key.split("/")[0]
            doc = read(path)
            if doc is None:
                raise ValueError("unreadable record")
            if kind == "decisions":
                verify(doc)
            sha = digest(doc)
            if (kind, key, sha) in existing:
                continue
            # An inconsistent seal raises a unique violation and rolls back the entire transaction.
            db.execute(
                "INSERT INTO ziczac_v66_journal_v1(category,name,sha,version,body) VALUES(%s,%s,%s,%s,%s)",
                (kind, key, sha, doc.get("version", VERSION), Jsonb(doc)),
            )
            added += 1
        count = db.execute("SELECT count(*) FROM ziczac_v66_journal_v1").fetchone()[0]
    return dict(inserted=added, total=count)


def checkpoint():
    root = Path(__file__).parent / "data"
    url = os.environ.get("DATABASE_URL")
    if not url or not folder(root).exists():
        return
    try:
        receipt = mirror(root, url)
        print("V66 PostgreSQL commit", receipt)
    except Exception as exc:
        print(
            "::warning::V66 mirror pending; retry on next capture", type(exc).__name__
        )
