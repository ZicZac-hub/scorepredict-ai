"""Read-only, redacted central ledger connectivity check."""
from datetime import datetime, timezone
import os

TABLES = ("forecast_ledger_forecasts", "forecast_ledger_settlements",
          "forecast_archive_snapshots")


def probe(*, environ=None, connect=None, now=None):
    env = os.environ if environ is None else environ
    report = {"checked_at_utc": (now or datetime.now(timezone.utc)).isoformat(),
              "state": "not_configured", "read_only": True}
    url = env.get("DATABASE_URL") or env.get("FORECAST_DATABASE_URL")
    if not url:
        return report
    try:
        if connect is None:
            import psycopg
            connect = psycopg.connect
        with connect(url, connect_timeout=10,
                     options="-c default_transaction_read_only=on -c statement_timeout=5000") as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT current_setting('transaction_read_only'), 1")
                if cursor.fetchone() != ("on", 1):
                    report["state"] = "read_only_not_confirmed"
                    return report
                present = {}
                for table in TABLES:
                    cursor.execute("SELECT to_regclass(%s) IS NOT NULL", (table,))
                    present[table] = cursor.fetchone()[0] is True
                report.update(state="connected", schema_tables_present=present)
    except Exception as exc:
        # Exception messages, URLs, hosts and credentials are not public evidence.
        report["state"] = "unavailable"
        report["error_category"] = ("driver_unavailable" if isinstance(exc, ImportError)
                                    else "connection_or_read_check_failed")
    return report
