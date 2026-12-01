from contextlib import contextmanager
from database_health_probe import probe, TABLES


def test_unconfigured_does_not_connect():
    def forbidden(*a, **k):
        raise AssertionError("no credentials")
    assert probe(environ={}, connect=forbidden)["state"] == "not_configured"


def test_read_only_connection_and_table_presence():
    class Cursor:
        def execute(self, sql, params=None):
            assert sql.startswith("SELECT ")
            self.value = ("on", 1) if params is None else (params[0] == TABLES[0],)
        def fetchone(self):
            return self.value
    class Conn:
        @contextmanager
        def cursor(self):
            yield Cursor()
    @contextmanager
    def connect(url, **kwargs):
        assert url == "synthetic-dsn"
        assert "default_transaction_read_only=on" in kwargs["options"]
        yield Conn()
    report = probe(environ={"DATABASE_URL":"synthetic-dsn"}, connect=connect)
    assert report["state"] == "connected"
    assert report["schema_tables_present"] == {t: t == TABLES[0] for t in TABLES}
    assert "synthetic-dsn" not in str(report)


def test_error_does_not_leak_credentials():
    def failed(*a, **k):
        raise RuntimeError("secret-password and private-host")
    report = probe(environ={"FORECAST_DATABASE_URL":"private-host"}, connect=failed)
    assert report["state"] == "unavailable"
    assert "secret-password" not in str(report)
    assert "private-host" not in str(report)
