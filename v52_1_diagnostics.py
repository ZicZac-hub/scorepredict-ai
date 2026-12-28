"""V52.1 provider diagnostics: AI providers and Sportmonks, without paid model calls.

Run by ``.github/workflows/v52-1-diagnostics.yml`` (where the existing secrets live). For
each configured AI provider it calls only free account endpoints: the provider's model list
(is the key accepted? does the configured model exist?) and, where one exists, the balance
endpoint (DeepSeek). For Sportmonks it reads the free "My Sportmonks" endpoints (which leagues,
resources and enrichments the token's subscription includes, and today's usage) to see why
expected-goals requests are refused. Nothing is bought, no prompt is sent, and no key, token
or raw error message is written; only HTTP status classes, counts and public model/feature
names.

It also reads the panel's last recorded live-call errors (``data/llm_research/status.json``)
so one report says, per provider, what is wrong and what would fix it.

Output: ``data/diagnostics/v52_1_providers.json``.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path

ROOT = Path("data")
OUT = ROOT / "diagnostics" / "v52_1_providers.json"

AI = {  # provider: (key env, model env, list-models URL, auth style)
    "openai": ("OPENAI_API_KEY", "OPENAI_MODEL", "https://api.openai.com/v1/models", "bearer"),
    "claude": ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL", "https://api.anthropic.com/v1/models?limit=1000", "anthropic"),
    "gemini": ("GEMINI_API_KEY", "GEMINI_MODEL", "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
               "google"),
    "grok": ("XAI_API_KEY", "XAI_MODEL", "https://api.x.ai/v1/models", "bearer"),
    "deepseek": ("DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "https://api.deepseek.com/models", "bearer"),
    "mistral": ("MISTRAL_API_KEY", "MISTRAL_MODEL", "https://api.mistral.ai/v1/models", "bearer"),
    "groqcloud": ("GROQ_API_KEY", "GROQ_MODEL", "https://api.groq.com/openai/v1/models", "bearer"),
    "cohere": ("COHERE_API_KEY", "COHERE_MODEL", "https://api.cohere.com/v1/models?page_size=1000", "bearer"),
    "perplexity": ("PERPLEXITY_API_KEY", "PERPLEXITY_MODEL", None, "bearer"),
    "qwen": ("QWEN_API_KEY", "QWEN_MODEL", None, "bearer"),
}
BALANCE = {"deepseek": "https://api.deepseek.com/user/balance"}
SPORTMONKS = ("https://api.sportmonks.com/v3/my/leagues", "https://api.sportmonks.com/v3/my/resources",
              "https://api.sportmonks.com/v3/my/enrichments", "https://api.sportmonks.com/v3/my/usage")
XG_WORDS = ("expected", "xg", "xgfixture", "expectedlineup")

FIX = {
    "invalid_or_expired_key": "replace the API key secret (the provider refuses it)",
    "billing_or_credit_required": "add credit or billing at the provider (account has no usable balance)",
    "billing_required": "add billing at the provider (402 Payment Required)",
    "invalid_request_or_model": "set the model variable to a model the key can use (see listed models)",
    "model_not_listed": "set the model variable to one of the listed models",
    "not_configured": "add both the key secret and the model variable, or leave the provider off",
}


def _status_class(code):
    if code is None:
        return "no_response"
    if code == 200:
        return "ok"
    return {400: "bad_request", 401: "invalid_or_expired_key", 402: "billing_required", 403: "forbidden_or_plan",
            404: "not_found", 429: "rate_limited"}.get(code, f"http_{code}")


def _headers(style, key):
    if style == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    if style == "google":
        return {"x-goog-api-key": key}
    return {"Authorization": "Bearer " + key}


def _model_ids(name, body):
    if not isinstance(body, dict):
        return []
    rows = body.get("data") or body.get("models") or []
    out = []
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict):
            mid = r.get("id") or r.get("name") or ""
            out.append(str(mid).replace("models/", ""))
    return out


def ai_report(environ=None, get=None):
    import requests
    env = os.environ if environ is None else environ
    get = get or requests.get
    recorded = {}
    try:
        recorded = (json.loads((ROOT / "llm_research" / "status.json").read_text()).get("provider_error_details")) or {}
    except (OSError, ValueError):
        pass
    out = {}
    for name, (kenv, menv, url, style) in AI.items():
        key, model = (env.get(kenv) or "").strip(), (env.get(menv) or "").strip()
        row = {"key_present": bool(key), "model_present": bool(model), "configured_model": model or None,
               "last_live_call_error": recorded.get(name)}
        if not key or not model:
            row.update({"state": "not_configured", "fix": FIX["not_configured"]})
            out[name] = row
            continue
        if url:
            try:
                r = get(url, headers=_headers(style, key), timeout=20)
                row["list_models"] = _status_class(r.status_code)
                if r.status_code == 400:
                    # The list has no request body, so a refusal is about the key. Only a fixed label is kept.
                    from llm_research_panel import _safe_request_error_detail
                    row["list_models_reason"] = _safe_request_error_detail(r)
                if r.status_code == 200:
                    ids = _model_ids(name, r.json())
                    row["models_listed"] = len(ids)
                    row["configured_model_listed"] = model in ids or any(i.endswith("/" + model) for i in ids)
                    row["similar_models"] = sorted(i for i in ids if i.split("-")[0] == model.split("-")[0])[:12]
            except Exception as exc:  # noqa: BLE001  never log messages (they can echo keys)
                row["list_models"] = "request_failed:" + type(exc).__name__
        if name in BALANCE:
            try:
                r = get(BALANCE[name], headers=_headers(style, key), timeout=20)
                row["balance_endpoint"] = _status_class(r.status_code)
                if r.status_code == 200:
                    b = r.json()
                    row["is_available"] = b.get("is_available")
            except Exception as exc:  # noqa: BLE001
                row["balance_endpoint"] = "request_failed:" + type(exc).__name__
        row["state"], row["fix"] = _diagnose(row)
        out[name] = row
    return out


def _diagnose(row):
    last = (row.get("last_live_call_error") or {}).get("reason")
    lm = row.get("list_models")
    if lm == "invalid_or_expired_key" or row.get("list_models_reason") == "invalid_or_expired_key":
        return "key_rejected", FIX["invalid_or_expired_key"]
    if row.get("is_available") is False:
        return "no_balance", FIX["billing_or_credit_required"]
    if lm == "ok" and row.get("configured_model_listed") is False:
        return "model_not_listed", FIX["model_not_listed"]
    if last in FIX:
        return ("key_ok_" + last) if lm == "ok" else last, FIX[last]
    if lm == "ok":
        return "working_or_untested", "none needed if live calls succeed"
    return lm or "unknown", "check the provider dashboard"


def sportmonks_report(environ=None, get=None):
    import requests
    env = os.environ if environ is None else environ
    get = get or requests.get
    token = (env.get("SPORTMONKS_API_TOKEN") or "").strip()
    out = {"token_present": bool(token)}
    if not token:
        return out
    for url in SPORTMONKS:
        part = url.rsplit("/", 1)[1]
        try:
            r = get(url, headers={"Authorization": token}, timeout=25)
            row = {"status": _status_class(r.status_code)}
            if r.status_code == 200:
                data = (r.json() or {}).get("data")
                rows = data if isinstance(data, list) else [data] if data else []
                names = [str((x or {}).get("name") or (x or {}).get("resource") or (x or {}).get("entity") or "")
                         for x in rows if isinstance(x, dict)]
                row["count"] = len(rows)
                row["names"] = sorted(n for n in names if n)[:60]
                row["mentions_expected_goals"] = any(w in n.lower().replace(" ", "") for n in names for w in XG_WORDS)
            out[part] = row
        except Exception as exc:  # noqa: BLE001
            out[part] = {"status": "request_failed:" + type(exc).__name__}
    leagues = out.get("leagues") or {}
    enr = out.get("enrichments") or {}
    out["reading"] = (
        "token refused" if leagues.get("status") == "invalid_or_expired_key" else
        "subscription lists no expected-goals enrichment: xG requests are refused by plan, not by code"
        if enr.get("status") == "ok" and not enr.get("mentions_expected_goals") else
        "expected goals appear in the subscription: refusals come from matching or request shape"
        if enr.get("mentions_expected_goals") else "see statuses")
    return out


def run(environ=None, get=None, write=True):
    rep = {"checked_at_utc": datetime.now(timezone.utc).isoformat(),
           "paid_model_calls": 0, "keys_or_messages_written": False,
           "ai_providers": ai_report(environ, get), "sportmonks": sportmonks_report(environ, get)}
    working = [n for n, r in rep["ai_providers"].items() if r["state"] == "working_or_untested"]
    rep["summary"] = {"ai_working_or_untested": working,
                      "ai_needing_owner_action": {n: r["fix"] for n, r in rep["ai_providers"].items()
                                                  if r["state"] not in ("working_or_untested",)}}
    if write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
    return rep


if __name__ == "__main__":
    print(json.dumps(run()["summary"], indent=1))
