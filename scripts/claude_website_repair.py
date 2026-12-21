"""Advisory bridge between saved website checks and the Website Repairs task.

Run after workers exit on main. Only predefined codes cross the network. No
repository tools, logs, source, fixture data or free-form replies are forwarded.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

DAY = timedelta(days=1)
ROOT = Path(__file__).resolve().parents[1] / "data"
SIGNALS = {
    "zz-design.website": {"file", "archive", "lines", "empty", "heavy", "slow"},
    "zz-design.five_display": {"five_display"},
    "zz-audit.accuracy": {"website_differs"},
    "zz-update.deployment": {"site_down"},
    "zz-update.workflows": {"job_failed"},
}
CAUSES = ("asset", "rendering", "stale_cache", "data_availability", "date_boundary",
          "cohort_mismatch", "settlement", "infrastructure", "uncertain")
TESTS = ("rebuild", "mobile_layout", "desktop_layout", "five_distinct_lines",
         "research_separation", "archive_replay", "final_refresh", "wdl_same_dates",
         "asset_presence", "host_status", "payload_size", "ci_step")
PROMPT = (
    "Triage repeated checks in a private Streamlit football website. Choose one hypothesis "
    "and two different diagnostics in priority order. All checks are advisory. "
    "archive means a verified five-line result mismatch, lines means wrong distinct count, "
    "five_display means research display inconsistency, website_differs means like-for-like "
    "totals differ, empty means no matches, heavy means large payload, slow means slow build, "
    "file means missing site asset, job_failed means website CI failure, site_down means "
    "host HTTP failure. Return only JSON with keys cause and tests. cause must be one of "
    + ", ".join(CAUSES) + ". tests must be two different strings from " + ", ".join(TESTS)
    + ". Repeated signals = "
)


def read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (ValueError, OSError):
        return {}


def stamp(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (OverflowError, ValueError):
        return None


def signals(state, results, now):
    """Require two separate observations, still open and recently confirmed."""
    found = set()
    for event in state.get("issues", {}).values():
        source, code = event.get("source"), event.get("code")
        if event.get("status") != "open" or code not in SIGNALS.get(source, ()):
            continue
        first, last = stamp(event.get("first_seen")), stamp(event.get("last_seen"))
        if not first or not last or not first < last <= now or now-last > timedelta(hours=2):
            continue
        if code == "job_failed":
            jobs = results.get(source, {}).get("metrics", {}).get("jobs", {})
            job = jobs.get("website-check.yml", {})
            if (event.get("subject") != "website-check.yml" or job.get("active") != 0
                    or job.get("failed_in_a_row", 0) < 2):
                continue
        found.add(code)
    return sorted(found)


class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(key, model, codes=None):
    body = None
    path = "/models/" + model
    if codes:
        path = "/messages"
        body = json.dumps({"model": model, "max_tokens": 180,
                           "messages": [{"role": "user", "content": PROMPT + ", ".join(codes)}]}).encode()
    req = Request("https://api.anthropic.com/v1" + path, data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with build_opener(DirectOnly()).open(req, timeout=10) as response:
            data = json.loads(response.read(65536))
        if not codes:
            return ("model_resolved" if data.get("type") == "model" and data.get("id")
                    else "unexpected_response"), None
        if data.get("stop_reason") != "end_turn":
            return "incomplete_response", None
        result = json.loads("".join(x["text"] for x in data["content"] if x["type"] == "text"))
        cause, tests = result["cause"], result["tests"]
        if (cause in CAUSES and isinstance(tests, list) and len(tests) == 2
                and all(t in TESTS for t in tests) and tests[0] != tests[1]):
            return "reviewed", {"cause": cause, "tests": tests}
        return "unexpected_response", None
    except HTTPError as exc:
        with exc:
            if exc.code in (400, 402) and any(w in exc.read(8192).lower() for w in (b"credit", b"billing", b"payment")):
                return "billing_or_credit_required", None
        return {401: "authentication_failed", 403: "permission_denied", 404: "model_unavailable",
                429: "rate_limited"}.get(exc.code, "provider_error"), None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return "unavailable", None


def evaluate(root, now, env, call=request):
    base = root / "zz_agents"
    old = read(base / "claude_website.json")
    panel = read(root / "llm_research" / "status.json")
    codes = signals(read(base / "state.json"), read(base / "results.json"), now)
    key, model = (env.get("ANTHROPIC_" + name, "").strip() for name in ("API_KEY", "MODEL"))
    out = {"advisory_only": True, "signals": codes, "connection": "unchecked",
           "last_request": old.get("last_request"), "review": None}
    if env.get("ZZ_CLAUDE_WEBSITE_ENABLED", "").lower() == "false":
        return dict(out, status="disabled")
    if not key or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", model):
        return dict(out, status="configuration_missing")
    # Model discovery is separate from permission or funds to generate messages.
    checked = stamp(old.get("checked_at"))
    if (checked and timedelta(0) <= now-checked < DAY and env.get("GITHUB_EVENT_NAME") != "push"
            and old.get("connection") != "unchecked"):
        out.update(connection=old["connection"], checked_at=old["checked_at"])
    else:
        connection, _ = call(key, model)
        out.update(connection=connection, checked_at=now.isoformat())
    if out["connection"] != "model_resolved":
        return dict(out, status="connection_unconfirmed")
    latest = stamp(panel.get("last_attempt_at_utc"))
    error = (panel.get("last_attempt_errors") or {}).get("claude") or {}
    if error.get("reason") in ("billing_or_credit_required", "billing_required"):
        return dict(out, status="billing_or_credit_required")
    if (error or not panel.get("enabled") or "claude" not in panel.get("configured_providers", [])
            or "last_attempt_errors" not in panel or not latest or not timedelta(0) <= now-latest < DAY):
        return dict(out, status="awaiting_provider_health")
    if not codes:
        return dict(out, status="standby")
    if old.get("signals") == codes and old.get("review") and old.get("status") == "reviewed":
        return dict(out, status="reviewed", review=old["review"])
    last = stamp(old.get("last_request"))
    if last and now-last < DAY:
        return dict(out, status="cooldown")
    status, review = call(key, model, codes)
    return dict(out, last_request=now.isoformat(), status=status, review=review)


def main():
    if os.getenv("GITHUB_REF") != "refs/heads/main" or os.getenv("GITHUB_EVENT_NAME") not in (
            "push", "schedule", "workflow_dispatch"):
        return
    path = ROOT / "zz_agents" / "claude_website.json"
    try:
        report = evaluate(ROOT, datetime.now(timezone.utc), os.environ)
        if report != read(path):
            dest = path.with_suffix(".tmp")
            dest.write_text(json.dumps(report, sort_keys=True) + "\n", encoding="utf-8")
            dest.replace(path)
        print("Claude website advisor", report["connection"], report["status"])
    except Exception:
        # Do not expose key material, response bodies or exception text in Actions.
        print("::warning::Website advisor check incomplete. Other workers are unaffected.")


if __name__ == "__main__":
    main()
