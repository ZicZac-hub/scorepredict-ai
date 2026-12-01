"""UI must use the current registered prospective cohort, never an old one."""
import v43_ui
import v43_prospective_v2
import v43_prospective


def test_v43_dashboard_loads_only_v2(monkeypatch):
    sentinel = {"version": v43_prospective_v2.VERSION}
    monkeypatch.setattr(v43_prospective_v2, "evaluate", lambda: sentinel)
    def forbidden():
        raise AssertionError("Historical cohort cannot substitute for V2")
    monkeypatch.setattr(v43_prospective, "evaluate", forbidden)
    v43_ui._prospective.cache_clear()
    try:
        assert v43_ui._prospective(123) is sentinel
    finally:
        v43_ui._prospective.cache_clear()
