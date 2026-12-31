"""Optional ten-provider pre-kickoff research panel; NEVER changes production scores.

Uses identical saved evidence for ten independent AI adapters. No provider
is connected without its own API credentials.
All evaluations require verified regulation-time final scores.
"""
import hashlib
import json
import math
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from itertools import combinations
from zoneinfo import ZoneInfo
from urllib.parse import urlparse

import requests

from persist_prematch import load_json, verified_result, write_json
from v10_prospective import ROOT as V10_ROOT, read_latest, utc
from source_capture_clock import capture_clock
import claude_costs
import v65_panel

ROOT = Path("data/llm_research")
PANEL_DIR = ROOT / "forecasts"
PROVIDERS = ("openai", "claude", "gemini", "grok", "deepseek",
             "perplexity", "mistral", "qwen", "groqcloud", "cohere")
SECRETS = {"openai": "OPENAI", "claude": "ANTHROPIC",
           "gemini": "GEMINI", "grok": "XAI", "deepseek": "DEEPSEEK",
           "perplexity": "PERPLEXITY", "mistral": "MISTRAL",
           "qwen": "QWEN", "groqcloud": "GROQ", "cohere": "COHERE"}
MAX_MATCHES_PER_RUN = 1  # safeguard: extra paid two-match calls require explicit Actions variable
SYDNEY = ZoneInfo("Australia/Sydney")
MIN_LEAD = timedelta(minutes=45)
MAX_LEAD = timedelta(hours=36)


def settings(environ=None):
    """Credentials are read from secrets/env only. Never stored in a record."""
    env = os.environ if environ is None else environ
    result = {}
    for name in PROVIDERS:
        prefix = SECRETS[name]
        key, model = ((env.get(prefix + "_" + field) or "").strip()
                      for field in ("API_KEY", "MODEL"))
        if key and model:
            result[name] = (key, claude_costs.current(model) if name == "claude" else model)
    return result


def configuration_health(*, environ=None, root=ROOT, now=None):
    """Configuration-only report: zero paid calls, no keys, no model IDs."""
    env = os.environ if environ is None else environ
    configured = settings(env)
    report = {"checked_at_utc": utc(now or datetime.now(timezone.utc)).isoformat(),
              "scope": "configuration_only_not_live_authentication",
              "external_requests": 0,
              "enabled": env.get("LLM_RESEARCH_ENABLED") == "true",
              "configured_providers": list(configured), "providers": {}}
    for name in PROVIDERS:
        prefix = SECRETS[name]
        key, model = ((env.get(prefix + "_" + field) or "")
                      for field in ("API_KEY", "MODEL"))
        valid_model = bool(re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", model.strip())
                           and ".." not in model.strip() and "//" not in model.strip())
        report["providers"][name] = {
            "key_present": bool(key.strip()), "model_present": bool(model.strip()),
            "model_identifier_syntax_valid": valid_model,
            "surrounding_whitespace_normalized": key != key.strip() or model != model.strip(),
            "status": ("configured_not_verified" if name in configured and valid_model
                       else "invalid_model_identifier" if name in configured
                       else "missing_configuration")}
    write_json(Path(root)/"configuration_health.json", report)
    return report


def eligible(row, now):
    """All inputs must have been genuinely frozen before the match."""
    try:
        kickoff, recorded = utc(row["kickoff_utc"]), utc(row["captured_at_utc"])
        if (row.get("provider") != "API-Football" or
                row.get("model_key") not in ("v8", "v8_near") or
                not row.get("input_digest") or not row.get("forecast_id")):
            return False
        if not recorded <= now < kickoff or recorded >= kickoff:
            return False
        if not MIN_LEAD < kickoff-now <= MAX_LEAD:
            return False
        return bool(row.get("expected_goals") and row.get("top10_scores"))
    except (KeyError, TypeError, ValueError):
        return False


def panel_path(row, root=ROOT):
    provider = re.sub(r"[^a-zA-Z0-9_-]", "_", row["provider"])
    identifier = re.sub(r"[^a-zA-Z0-9_-]", "_", str(row["fixture_id"]))
    digest = re.sub(r"[^a-fA-F0-9]", "", str(row["input_digest"]))
    if len(digest) < 16:
        raise ValueError("Input digest must identify the frozen evidence")
    return Path(root) / "forecasts" / (provider + "_" + identifier + "_" + digest + ".json")


def briefing_evidence(row, provider_packet=None, *, as_of=None, history=None):
    """Build the complete common research dossier once for saving and prompts."""
    info = {
        "home_team": row["home_team"], "away_team": row["away_team"],
        "league": row.get("competition"), "kickoff_utc": row["kickoff_utc"],
        "historical_matches": row.get("history_matches"),
        "expected_goals_model_estimate_not_true_xG": row.get("expected_goals"),
        "probabilities_from_frozen_statistical_model": row.get("outcome_probabilities"),
        "top_exact_score_options": row.get("top10_scores", [])[:5],
        "available_schedule_and_form_context": row.get("research_context", {}),
        "unavailable_features": row.get("unavailable_features", []),
    }
    from professional_match_evidence import build_dossier
    fixture = {"provider": row.get("provider") or "API-Football",
               "id": row.get("fixture_id"), "utcDate": row["kickoff_utc"],
               "homeTeam": {"id": row.get("home_team_id"), "name": row["home_team"]},
               "awayTeam": {"id": row.get("away_team_id"), "name": row["away_team"]},
               "competition": {"code": row.get("competition")}}
    info["professional_match_evidence"] = build_dossier(
        fixture, history or [], as_of=as_of or row["captured_at_utc"],
        provider_packet=provider_packet,
        statistical={side+"_xg": (row.get("expected_goals") or {}).get(side)
                     for side in ("home", "away")})
    return info


def independent_xg_evidence(row, *, data_root, cutoff):
    """Read only qualified, pre-kickoff Sportmonks receipts; no provider calls."""
    from v45_sportmonks_evidence import sportmonks_component
    component = sportmonks_component(
        row, root=Path(data_root), cutoff=cutoff, allow_near=True)
    if component is None:
        return {"status": "missing_or_unqualified"}
    return {"status": "qualified", "reference": component["reference"],
            "historical_xg_indicators": component["value"],
            "interpretation": "Historical xG indicators, not observed target-match xG; do not double count correlated sources."}


MAX_COMPACT_JSON_BYTES = 11000


def _bounded_transport(info):
    """Common deterministic, size-bounded view; preserve the full dossier on disk."""
    def encode(value):
        return json.dumps(value, ensure_ascii=True, sort_keys=True,
                          separators=(",", ":"), default=str)
    if len(encode(info).encode("utf-8")) <= MAX_COMPACT_JSON_BYTES:
        return encode(info)
    # Keep the old transport reproducible. Only new records use compact_v2.
    view = json.loads(encode(info))
    dossier = view.get("professional_match_evidence") or {}
    view["professional_match_evidence"] = dossier
    rows = dossier.pop("historical_results", [])
    dossier["historical_results_omitted_from_transport"] = len(rows)
    view["available_schedule_and_form_context"] = {
        "status": "omitted_from_transport_use_verified_dossier"}
    features = dossier.get("features") or {}
    # Retain all feature statuses and timestamps; prose reasons are available
    # in the archived dossier. Large optional detail is explicitly omitted,
    # never relabelled as missing or as a numerical zero.
    for item in features.values():
        if isinstance(item, dict):
            item.pop("reason", None)
    view["transport_note"] = "Full dossier archived; selected details omitted only to fit request size."
    for name in ("head_to_head", "injuries_absences", "suspensions", "starting_lineups",
                 "shots_on_target", "shots", "markets_totals_btts", "markets_1x2",
                 "rest_schedule", "formations", "shot_xg_xga", "venue_form", "goal_form"):
        payload = encode(view)
        if len(payload.encode("utf-8")) <= MAX_COMPACT_JSON_BYTES:
            return payload
        item = features.get(name)
        if isinstance(item, dict) and item.get("value") is not None:
            item["value"] = None
            item["detail_omitted_from_transport"] = True
    payload = encode(view)
    if len(payload.encode("utf-8")) > MAX_COMPACT_JSON_BYTES:
        raise ValueError("bounded research transport exceeds size limit")
    return payload


def _core_transport(info):
    """Compact new dossiers without dropping qualified form, xG or market summaries."""
    def encode(value):
        return json.dumps(value, ensure_ascii=True, sort_keys=True,
                          separators=(",", ":"), default=str)
    full = encode(info)
    if len(full.encode("utf-8")) <= MAX_COMPACT_JSON_BYTES:
        return full
    view = json.loads(full)
    dossier = view.get("professional_match_evidence") or {}
    view["professional_match_evidence"] = dossier
    rows = dossier.pop("historical_results", [])
    dossier["historical_results_omitted_from_transport"] = len(rows)
    view["available_schedule_and_form_context"] = {
        "status": "omitted_from_transport_use_verified_dossier"}
    features = dossier.get("features") or {}
    for item in features.values():
        if isinstance(item, dict):
            item.pop("reason", None)
    for name in ("goal_form", "venue_form", "shot_xg_xga", "shots", "shots_on_target"):
        item = features.get(name)
        if not isinstance(item, dict) or not isinstance(item.get("value"), dict):
            continue
        for side in item["value"].values():
            if isinstance(side, dict):
                for window in side.values():
                    if isinstance(window, dict):
                        window.pop("source_fixture_ids", None)
                        window.pop("last_scores_for_against", None)
        item["detail_omitted_from_transport"] = True

    def market_summary(market):
        return {key: market[key] for key in
                ("probabilities", "n_bookmakers", "last_source_update_utc")
                if key in market}

    for name in ("markets_1x2", "markets_totals_btts"):
        item = features.get(name)
        if not isinstance(item, dict) or not isinstance(item.get("value"), dict):
            continue
        value = item["value"]
        if name == "markets_1x2":
            item["value"] = market_summary(value)
        else:
            item["value"] = {key: market_summary(market)
                             for key, market in value.items()
                             if isinstance(market, dict)}
        item["detail_omitted_from_transport"] = True
    view["transport_note"] = "Full dossier archived; detail omitted only to fit request size."
    for name in ("head_to_head", "shots_on_target", "shots", "injuries_absences",
                 "suspensions", "rest_schedule", "formations", "starting_lineups"):
        payload = encode(view)
        if len(payload.encode("utf-8")) <= MAX_COMPACT_JSON_BYTES:
            return payload
        item = features.get(name)
        if isinstance(item, dict) and item.get("value") is not None:
            item["value"] = None
            item["detail_omitted_from_transport"] = True
    payload = encode(view)
    if len(payload.encode("utf-8")) > MAX_COMPACT_JSON_BYTES:
        raise ValueError("core research transport exceeds size limit")
    return payload


def _transport_json(info):
    """Versioned compact transport; keep the full archived evidence unchanged."""
    if info.get("ai_prompt_format") == "compact_v3":
        return _core_transport(info)
    if info.get("ai_prompt_format") == "compact_v2":
        return _bounded_transport(info)
    if info.get("ai_prompt_format") != "compact_v1":
        return json.dumps(info, ensure_ascii=True, sort_keys=True, default=str)
    compact = json.dumps(info, ensure_ascii=True, sort_keys=True,
                         separators=(",", ":"), default=str)
    if len(compact.encode("utf-8")) <= 16000:
        return compact
    # Raw match rows duplicate the validated form windows. Keep the complete
    # dossier in the archive and explicitly identify omissions in the prompt.
    view = dict(info)
    dossier = dict(view.get("professional_match_evidence") or {})
    rows = dossier.pop("historical_results", [])
    dossier["historical_results_omitted_from_transport"] = len(rows)
    view["professional_match_evidence"] = dossier
    view["available_schedule_and_form_context"] = {
        "status": "omitted_from_transport_use_verified_dossier"}
    return json.dumps(view, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), default=str)


def _briefing_text(info):
    return (
        "Independently assess this football fixture using ONLY these frozen "
        "pre-match facts. Do not claim independent live browsing or make up xG, "
        "injuries, confirmed lineups or odds not in the packet. Distinguish "
        "the prior statistical forecast from your own judgement. Review available "
        "5/10/20-match windows and disclose missing features; unknown is never zero. Return ONLY "
        "JSON with keys home_win, draw, away_win (probabilities summing to 1), "
        "exact_home, exact_away (nonnegative integer goals), factors (up to 3 "
        "short points), and uncertainty (short string). No guarantees.\n"
        + _transport_json(info)
    )


def briefing(row, provider_packet=None, *, as_of=None, history=None):
    """Same dated frozen source packet to ALL AI providers, no invented facts."""
    return _briefing_text(briefing_evidence(
        row,provider_packet,as_of=as_of,history=history))


def _extract(response, name):
    """Accept documented provider response shapes; require JSON, no prose guesses."""
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Provider response must be an object")
    from provider_response_diagnostics import check_completion
    check_completion(payload,name)
    if name == "grok" and "output" in payload and payload.get("status") != "completed":
        from provider_response_diagnostics import ProviderResponseError
        why = payload.get("incomplete_details") or {}
        if isinstance(why, dict) and why.get("reason") == "max_output_tokens":
            raise ProviderResponseError("provider_output_limit")
        raise ProviderResponseError("provider_turn_incomplete")
    if name == "perplexity" or (name == "grok" and "output" in payload):
        text = "".join(part.get("text", "") for item in payload.get("output", [])
                       if isinstance(item, dict) and item.get("type") == "message"
                       for part in item.get("content", [])
                       if isinstance(part, dict) and part.get("type") == "output_text")
    elif name == "cohere":
        text = "".join(part.get("text", "") for part in
                       (payload.get("message") or {}).get("content", [])
                       if isinstance(part, dict) and part.get("type") == "text")
    elif name == "claude":
        # Claude may write a sentence before its answer. The answer is the last text block.
        texts = [part.get("text") or "" for part in payload.get("content") or []
                 if isinstance(part, dict) and part.get("type") == "text"]
        text = texts[-1] if texts else ""
    elif name == "gemini":
        parts = ((payload.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
        text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
    else:
        message = ((payload.get("choices") or [{}])[0].get("message") or {})
        answer = message.get("content") or ""
        # Some OpenAI-compatible providers represent message content as
        # separate text segments. Reasoning text is intentionally ignored.
        text = "".join(p.get("text", "") for p in answer if
                       isinstance(p, dict) and p.get("type") == "text") if isinstance(answer, list) else answer
    if not isinstance(text, str):
        raise ValueError("Provider answer is not plain text")
    text = text.strip()
    if text.startswith("```"):
        text = text[3:].lstrip()
        if text[:4].lower() == "json":
            text = text[4:].lstrip()
        if text.endswith("```"):
            text = text[:-3].rstrip()
    if not text or len(text) > 30000:
        raise ValueError("Empty or oversized AI answer")
    if name == "claude" and "{" in text and "}" in text:
        text = text[text.index("{"):text.rindex("}") + 1] or text      # a sentence before or after the one object is no fault
    return json.loads(text)


def validate_vote(answer):
    """Discard malformed/out-of-range guesses rather than presenting them."""
    if not isinstance(answer, dict):
        raise ValueError("Response is not an object")
    probabilities = []
    for key in ("home_win", "draw", "away_win"):
        p = answer.get(key)
        if type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1:
            raise ValueError("Invalid outcome probability")
        probabilities.append(float(p))
    if abs(sum(probabilities)-1) > .025:
        raise ValueError("Model probabilities do not sum to one")
    h, a = answer.get("exact_home"), answer.get("exact_away")
    if type(h) is not int or type(a) is not int or not 0 <= h <= 9 or not 0 <= a <= 9:
        raise ValueError("Invalid exact score")
    factors = answer.get("factors") or []
    if not isinstance(factors, list):
        factors = []
    return {
        "home": probabilities[0]/sum(probabilities),
        "draw": probabilities[1]/sum(probabilities),
        "away": probabilities[2]/sum(probabilities),
        "score": [h, a],
        "factors": [str(p)[:180] for p in factors[:3]],
        "uncertainty": str(answer.get("uncertainty") or "")[:220]
    }


def _qwen_url(configured):
    """Only Alibaba-controlled HTTPS endpoints; no secret-bearing URL redirects."""
    value = configured or "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions"
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    legacy = host in ("dashscope.aliyuncs.com", "dashscope-intl.aliyuncs.com",
                      "dashscope-us.aliyuncs.com", "cn-hongkong.dashscope.aliyuncs.com")
    dedicated = host.endswith(".maas.aliyuncs.com") and bool(re.fullmatch(r"[a-z0-9.-]+", host))
    if (parsed.scheme != "https" or not (legacy or dedicated) or parsed.port not in (None, 443)
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path != "/compatible-mode/v1/chat/completions"):
        raise ValueError("Qwen endpoint must be the official Alibaba compatible-mode chat URL")
    return value


def _vote_schema():
    fields = {"home_win": {"type": "number"}, "draw": {"type": "number"}, "away_win": {"type": "number"},
              "exact_home": {"type": "integer"}, "exact_away": {"type": "integer"},
              "factors": {"type": "array", "items": {"type": "string"}}, "uncertainty": {"type": "string"}}
    return {"type": "object", "properties": fields, "required": list(fields)}


CLAUDE_TOKENS, CLAUDE_SECONDS = 4000, 90      # thinking counts against the limit too: 650 tokens ended answers early
CLAUDE_ENDS = ("end_turn", "stop_sequence", "max_tokens", "model_context_window_exceeded", "refusal", "tool_use", "pause_turn",
               "schema_enforcement_failed", "server_timeout")


def _noted(note, payload, model):
    """How Claude's answer ended, what it used and what that cost. Only documented words and counts, never a text of the answer."""
    end, use = payload.get("stop_reason"), payload.get("usage") or {}
    note["stop_reason"] = end if end in CLAUDE_ENDS else "other"
    note.update({k: int(use.get(k) or 0) for k in ("input_tokens", "output_tokens")})
    note["dollars"] = round(claude_costs.dollars(model, use), 5)


def ask(name, key, model, prompt, request=None, endpoint=None, *, responses=False, note=None):
    """One vote of one service. ``note``: a dictionary that gets how Claude's answer ended and its token counts."""
    post = request or requests.post
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", model) or ".." in model or "//" in model:
        raise ValueError("Invalid configured model identifier")
    if name == "grok" and (responses or model in ("grok-4.3", "grok-4.3-latest")):
        # The documented Grok Responses endpoint, with no redirect or paid replay.
        # https://docs.grok.com/developers/model-capabilities/text/structured-outputs
        url = "https://api.grok.com/v1/responses"
        headers = {"Authorization": "Bearer " + key}
        body = {"model": model, "input": [{"role": "user", "content": prompt}],
                "store": False, "max_output_tokens": 800,
                # Reasoning counts against the output limit. The limit stays, so thinking must stay short.
                **({"reasoning": {"effort": "low"}} if model.startswith("grok-4.3") else {}),
                "text": {"format": {"type": "json_schema", "name": "match_forecast", "strict": True,
                                    "schema": {**_vote_schema(), "additionalProperties": False}}}}
    elif name == "perplexity":
        url = "https://api.perplexity.ai/v1/agent"
        headers = {"Authorization": "Bearer " + key}
        body = {"model": model, "input": prompt}
    elif name == "cohere":
        url = "https://api.cohere.com/v2/chat"
        headers = {"Authorization": "Bearer " + key}
        body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 800,
                # Cohere v2 Chat names this field ``json_schema``; v1's
                # ``schema`` is ignored, which returned free text and failed
                # local JSON validation (the recorded ValueError).
                "response_format": {"type": "json_object", "json_schema": _vote_schema()}}
    elif name == "claude":
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        body = {"model": model, "max_tokens": CLAUDE_TOKENS,
                "messages": [{"role": "user", "content": prompt}],
                "output_config": {"format": {"type": "json_schema", "schema": {**_vote_schema(), "additionalProperties": False}}}}
    elif name == "gemini":
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
        headers = {"x-goog-api-key": key}
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": 650}}
    else:
        url = {"openai": "https://api.openai.com/v1/chat/completions",
               "grok": "https://api.x.ai/v1/chat/completions",
               "deepseek": "https://api.deepseek.com/chat/completions",
               "mistral": "https://api.mistral.ai/v1/chat/completions",
               "groqcloud": "https://api.groq.com/openai/v1/chat/completions",
               "qwen": None}[name]
        if name == "qwen":
            url = _qwen_url(endpoint)
        headers = {"Authorization": "Bearer " + key}
        body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 800}
        if name == "openai":
            # The documented modern Chat Completions parameter supports
            # o-series models, which reject the legacy max_tokens field.
            body["max_completion_tokens"] = body.pop("max_tokens")
        # JSON mode is supported by these APIs; schema validity is still
        # checked locally before freezing any pre-match vote.
        if name in ("openai", "grok", "groqcloud", "mistral"):
            body["response_format"] = {"type": "json_object"}
        if name == "groqcloud" and model.startswith("openai/gpt-oss-"):
            # GPT-OSS may otherwise spend the output budget on reasoning
            # and return no JSON answer. Only set flags for supported models.
            body["reasoning_effort"] = "low"
            body["reasoning_format"] = "hidden"
            body["max_tokens"] = 1024
    response = post(url, headers=headers, json=body, timeout={"cohere": 40, "claude": CLAUDE_SECONDS}.get(name, 25), allow_redirects=False)
    response.raise_for_status()
    if name == "claude" and note is not None:
        payload = response.json()
        _noted(note, payload if isinstance(payload, dict) else {}, model)
    return validate_vote(_extract(response, name))


def consensus(votes):
    """Averages outcome opinions; never masquerades as exact-score probability."""
    if not votes:
        return None
    probs = {key: sum(v[key] for v in votes.values())/len(votes)
             for key in ("home", "draw", "away")}
    winning = max(probs, key=probs.get)
    def aligned(v):
        h, a = v["score"]
        return ("home" if h > a else "away" if h < a else "draw") == winning
    candidates = [tuple(v["score"]) for v in votes.values() if aligned(v)]
    score = list(sorted(Counter(candidates).items(),
                        key=lambda item: (-item[1], item[0]))[0][0]) if candidates else None
    return {"outcome_probabilities": probs, "outcome": winning,
            "suggested_score": score, "provider_count": len(votes),
            "complete_five_provider_panel": all(name in votes for name in PROVIDERS[:5]),
            "complete_ten_provider_panel": all(name in votes for name in PROVIDERS),
            "note": "Independent AI interpretation of the same supplied evidence; "
                    "not measured exact-score accuracy or a substitute for the baseline."}


def _safe_request_error_detail(response):
    """Classify only fixed categories; never persist provider error messages."""
    try:
        payload = response.json()
        if not isinstance(payload, dict):
            return None
        error = payload.get("error", payload)
        if isinstance(error, str):
            # Some providers return {"code": "...", "error": "..."}. Keep only a fixed label.
            fields = [error, payload.get("code"), payload.get("message")]
        elif isinstance(error, dict):
            fields = [error.get(k) for k in ("message", "code", "type", "param")]
        else:
            return None
        message = " ".join(v.casefold() for v in fields if isinstance(v, str))
    except (ValueError, TypeError, AttributeError):
        return None
    if any(x in message for x in ("credit balance", "insufficient credit",
                                   "insufficient balance", "purchase credits",
                                   "out of credits", "no credits", "billing",
                                   "payment required", "spend limit", "doesn't have any credits",
                                   "does not have any credits")):
        return "billing_or_credit_required"
    # xAI answers 400, not 401, to a key it does not know. Until 28 Dec 2026 that was filed as a bad request or
    # model, although the free model list, which has no request body at all, was refused with the same status.
    if any(x in message for x in ("invalid_api_key", "invalid api key", "incorrect api key", "api key is invalid",
                                   "authentication failed", "expired api key")):
        return "invalid_or_expired_key"
    if any(x in message for x in ("context_length", "context window", "prompt is too long",
                                   "request too large", "request entity too large",
                                   "token limit", "tokens per minute", "payload too large")):
        return "request_payload_or_context_too_large"
    if "model" in message and ("does not exist or" in message or "do not have access to the model" in message):
        return "model_unavailable_or_access_denied"
    if any(x in message for x in ("model_not_found", "model not found", "model does not exist",
                                   "model has been decommissioned", "model is deprecated",
                                   "model is not available", "invalid model")):
        return "configured_model_unavailable"
    if any(x in message for x in ("unsupported parameter", "unsupported value",
                                   "unknown parameter", "unrecognized request argument",
                                   "not supported", "extra inputs are not permitted")):
        return "unsupported_request_parameter_or_model_feature"
    return None


def classify_provider_error(exc):
    """Safe diagnostics: no credential, URL query, request body or provider text."""
    from provider_response_diagnostics import ProviderResponseError
    if isinstance(exc,ProviderResponseError):
        return {"type":type(exc).__name__,"reason":exc.reason}
    response = getattr(exc, "response", None)
    code = getattr(response, "status_code", None) if response is not None else None
    reason = {400:"invalid_request_or_model", 401:"invalid_or_expired_key",
              402:"billing_required", 403:"insufficient_permissions_or_plan",
              404:"model_or_endpoint_unavailable",
              408:"provider_timeout", 409:"provider_conflict",
              413:"request_payload_or_context_too_large",
              422:"invalid_request_or_model", 429:"quota_or_rate_limit"}.get(code)
    if code is not None:
        if code in (400, 404, 422):
            reason = _safe_request_error_detail(response) or reason
        # HTTP 413 is a request-size rejection even if the explanatory
        # message also mentions a paid plan. Do not retry or infer billing.
        return {"type": type(exc).__name__, "http_status": code,
                "reason":reason or ("provider_server_error" if code >= 500 else "provider_http_error")}
    if isinstance(exc, requests.Timeout):
        return {"type":type(exc).__name__, "reason":"provider_timeout"}
    if isinstance(exc, json.JSONDecodeError):
        return {"type":type(exc).__name__, "reason":"invalid_json_response"}
    if isinstance(exc, ValueError):
        return {"type":type(exc).__name__, "reason":"response_format_or_model_configuration"}
    return {"type":type(exc).__name__, "reason":"provider_request_failed"}


SETUP_ERRORS = frozenset({
    "billing_or_credit_required", "billing_required", "invalid_or_expired_key", "insufficient_permissions_or_plan",
    "model_or_endpoint_unavailable", "configured_model_unavailable", "model_unavailable_or_access_denied",
    "unsupported_request_parameter_or_model_feature", "invalid_request_or_model"})
LEGACY_REJECTED = {"invalid_request_or_model", "unsupported_request_parameter_or_model_feature"}


def retry_after(exc, now, reason, failures=1):
    """Next allowed probe. Store only the time and fixed categories, never headers or response bodies."""
    from email.utils import parsedate_to_datetime
    if reason in SETUP_ERRORS:
        return now + timedelta(hours=6)
    if reason != "quota_or_rate_limit":
        return None
    wait = now + timedelta(minutes=min(360, 30 * 2 ** min(4, max(0, failures - 1))))
    raw = (getattr(getattr(exc, "response", None), "headers", {}) or {}).get("Retry-After")
    if raw:
        try:
            until = now + timedelta(seconds=int(raw)) if str(raw).isdecimal() else utc(parsedate_to_datetime(raw))
            wait = max(wait, until)
        except (TypeError, ValueError, OverflowError):
            pass
    return wait


def shared_pair(data_root, clock, eligible_rows, frozen, slots):
    """Only reorder existing eligible evidence. Never make a V8 row from another model's preview.

    The pair of the official engine comes first: its open preview, or a lock whose matches are still far enough away.
    When nothing is left to ask about it, the owner's own pairs follow in the same way."""
    from zz_agent_shadow import open_pairs, shared_targets
    pairs, first = open_pairs(data_root, clock), None
    if not pairs:
        pairs = [(shared_targets(data_root, clock), {"engine": "V63", "kind": "preview"})]
    for targets, bound in pairs:
        rows, status = _shared_pair(clock, eligible_rows, frozen, slots, targets, bound)
        if rows:
            return rows, status
        first = first or status
    return [], first


def _shared_pair(clock, eligible_rows, frozen, slots, targets, bound):
    if not targets:
        return [], {"state": "no_current_shared_preview"}
    ids = [f["fixture_id"] for f in targets]
    status = {"fixture_ids": ids, "eligible": 0, "already_frozen": 0, "bound_to": bound}
    matched = []
    for target in targets:
        key = ("API-Football", target["fixture_id"])
        if key in frozen:
            status["already_frozen"] += 1
            continue
        row = eligible_rows.get(key)
        if (row and eligible(row, clock)
                and all(str(row.get(k)) == target[k] for k in ("fixture_id", "home_team_id", "away_team_id"))
                and utc(row["kickoff_utc"]) == utc(target["kickoff_utc"])):
            matched.append(row)
    status["eligible"] = len(matched)
    if len(matched) != 2 or not paired_candidates(matched, 2)[1]:
        return [], {**status, "state": "pair_not_eligible_or_already_frozen"}
    if slots != 2:
        return [], {**status, "state": "no_two_existing_slots"}
    return matched, {**status, "state": "selected"}


def paired_candidates(rows,limit=1):
    """Prefer two different same-Sydney-day fixtures when explicitly enabled.

    Selection uses ONLY fixture identity, team identity and pre-match
    timestamps. No scores, future match results or AI output influence it.
    """
    ordered=sorted(rows,key=lambda r:(utc(r["kickoff_utc"]),str(r["fixture_id"])))
    if limit<2:
        return ordered[:max(0,limit)],False
    for a,b in combinations(ordered,2):
        if (utc(a["kickoff_utc"]).astimezone(SYDNEY).date()!=
            utc(b["kickoff_utc"]).astimezone(SYDNEY).date()):
            continue
        if str(a["fixture_id"])==str(b["fixture_id"]):
            continue
        teams=[str(r.get(k) or "").strip().casefold()
               for r in (a,b) for k in ("home_team","away_team")]
        if len(teams)!=4 or not all(teams) or len(set(teams))!=4:
            continue
        prioritized=[a,b]
        identities={(r["provider"],str(r["fixture_id"])) for r in prioritized}
        for other in ordered:
            key=(other["provider"],str(other["fixture_id"]))
            if key not in identities:
                prioritized.append(other)
                identities.add(key)
        return prioritized[:limit],True
    # An extra paid model batch is not useful for SAME-DAY doubles when
    # no valid two-match pair exists. Fall back to one rather than charging
    # for a second unrelated fixture.
    return ordered[:1],False


def prefer_staged_sources(eligible_rows, originals, staged_rows, *, cutoff):
    """Use newer exact-parent staged evidence for new single-fixture research only."""
    from v45_staged_refresh import record_identity
    output = dict(eligible_rows)
    for row in staged_rows:
        try:
            if (row.get("model_key") != "v8_near"
                    or row.get("refresh_policy") != "v45-staged-freshness-v1"
                    or not eligible(row, cutoff)):
                continue
            identity = (row["provider"], str(row["fixture_id"]))
            old = output.get(identity)
            parent = originals.get((*identity, "v8"))
            if old is None or parent is None:
                continue
            if (row.get("early_original_forecast_id") != parent["forecast_id"]
                    or record_identity(parent) != record_identity(row)
                    or record_identity(old) != record_identity(row)
                    or any(str(parent[k]) != str(row[k])
                           for k in ("home_team", "away_team", "competition"))):
                continue
            observed = utc(row["captured_at_utc"])
            evidence_time = utc(row["evidence_as_of_utc"])
            if not (utc(parent["captured_at_utc"]) <= evidence_time <= observed <= cutoff):
                continue
            if cutoff - observed > timedelta(hours=6) or observed <= utc(old["captured_at_utc"]):
                continue
            if row.get("score_basis") != "regulation":
                continue
            output[identity] = row
        except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
            continue
    return output


def capture(now=None, *, environ=None, root=ROOT, source=V10_ROOT, request=None,
            max_matches=MAX_MATCHES_PER_RUN, clock=None,
            provider_root=Path("data/v21_sources"),history_cache_root=None):
    clock,observation_time = capture_clock(now,clock)
    env = os.environ if environ is None else environ
    configured = settings(env)
    status = {"checked_at_utc": clock.isoformat(), "enabled": env.get("LLM_RESEARCH_ENABLED") == "true",
              "configured_providers": list(configured), "captured": 0, "attempted": 0,
              "missing_provider_configuration": {
                  name: [field for field in ("API_KEY", "MODEL")
                         if not (env.get(SECRETS[name] + "_" + field) or "").strip()]
                  for name in PROVIDERS if name not in configured},
              "provider_error_types": {}, "provider_error_details": {}, "reason": ""}
    previous_status = load_json(Path(root)/"status.json", {})
    # Retain the last actual provider diagnostic across scheduled passes with
    # no eligible fixture; an empty 15-minute run must not hide API failures.
    # What Claude cost each UTC day. It must outlive a pass that asks nothing: the day's limit rests on it.
    spend = (previous_status if isinstance(previous_status, dict) else {}).get("claude_spend")
    spend = status["claude_spend"] = dict(sorted(spend.items())[-40:]) if isinstance(spend, dict) else {}
    status["claude_limit"] = claude_costs.SHARES["V65"]
    if isinstance(previous_status, dict) and previous_status.get("last_attempt_at_utc"):
        status["last_attempt_at_utc"] = previous_status["last_attempt_at_utc"]
        status["last_attempt_errors"] = previous_status.get("last_attempt_errors") or {}
        status["last_attempt_fixture_outcomes"] = previous_status.get("last_attempt_fixture_outcomes") or {}
    elif isinstance(previous_status, dict) and previous_status.get("attempted"):
        status["last_attempt_at_utc"] = previous_status.get("checked_at_utc")
        status["last_attempt_errors"] = previous_status.get("provider_error_details") or {}
    # A failure on just one leg is partial coverage. Do not claim a provider missed both.
    previous = previous_status if isinstance(previous_status, dict) else {}
    services = status["services"] = {k: dict(v) for k, v in (previous.get("services") or {}).items()
                                     if k in configured and isinstance(v, dict)}
    old_errors = status.get("last_attempt_errors", {})
    if "grok" in configured and (configured["grok"][1] in ("grok-4.3", "grok-4.3-latest")
                                 or (old_errors.get("grok") or {}).get("reason") in LEGACY_REJECTED):
        services.setdefault("grok", {}).setdefault("transport", "responses")
    if not status["enabled"] or not configured:
        status["reason"] = "disabled" if not status["enabled"] else "provider_keys_or_models_missing"
        write_json(Path(root)/"status.json", status)
        return status
    # An earlier independently frozen research panel must remain the first
    # published version. Never repeatedly bill new providers for that same
    # fixture just because its statistical evidence digest has changed.
    previously_frozen, answered = set(), {}
    for saved in (Path(root)/"forecasts").glob("*.json"):
        try:
            prior = load_json(saved, {})
            if (prior.get("research_only") is True
                    and utc(prior["captured_at_utc"]) < utc(prior["kickoff_utc"])):
                previously_frozen.add((str(prior["provider"]), str(prior["fixture_id"])))
                answered.setdefault(str(prior["fixture_id"]), set()).add(utc(prior["kickoff_utc"]))
        except (OSError,ValueError,TypeError,KeyError):
            continue
    originals = read_latest(source)
    rows = list(originals.values())
    # Choose one valid frozen model per fixture, preferring newer near-kickoff evidence.
    eligible_rows = {}
    for row in rows:
        if not eligible(row, clock):
            continue
        identity = (row["provider"], str(row["fixture_id"]))
        if identity in previously_frozen:
            continue
        old = eligible_rows.get(identity)
        if old is None or (row["model_key"] == "v8_near" and old["model_key"] != "v8_near"):
            eligible_rows[identity] = row
    requested=max_matches
    # The second match could invoke all configured paid AI services again.
    # Never increase API spending silently; owner must opt in via GitHub
    # Actions variable LLM_RESEARCH_MAX_MATCHES=2.
    raw_limit=str(env.get("LLM_RESEARCH_MAX_MATCHES") or "").strip()
    if raw_limit:
        try:
            requested=int(raw_limit)
        except (ValueError,TypeError):
            requested=MAX_MATCHES_PER_RUN
    budget=max(0,min(2,int(requested)))
    # Match original frozen V8 pair where possible. The generic earliest
    # same-day pair can miss BOTH legs of the actual saved five-double set.
    # Stay opt-in: no second paid fixture unless budget was explicitly set.
    if budget == 1:
        from forecast_ledger import read_file_records
        eligible_rows = prefer_staged_sources(
            eligible_rows, originals,
            read_file_records(source, "forecasts"), cutoff=clock)
    selected_original_day=None
    preferred=[]
    v45_priority = False
    v45_pair_fixture_ids = []
    if budget == 2:
        # Recompute readiness at the actual capture cutoff, rather than trusting
        # a stale status report. The scan is read-only and makes no provider calls.
        from v45_daily_selection import _scan, rank_pairs, PREVIEW_LEAD
        data_root = Path(source).parent
        daily_rows, _, _ = _scan(data_root, clock)
        ranked_days = []
        for day, candidates in daily_rows.items():
            if (data_root / "v45_daily_selection" / "sets" / (day + ".json")).exists():
                continue
            ranked = rank_pairs(candidates)
            if ranked:
                models = ranked[0][1]
                earliest = min(utc(m["kickoff_utc"]) for m in models)
                if earliest - clock <= PREVIEW_LEAD:
                    ranked_days.append((earliest, day, models))
        if ranked_days:
            _, _, models = min(ranked_days, key=lambda item: item[:2])
            v45_priority = True
            v45_pair_fixture_ids = [str(m["fixture_id"]) for m in models]
            preferred = [m for m in models if eligible(m, clock)
                         and (str(m["provider"]), str(m["fixture_id"])) not in previously_frozen]
        else:
            from v16_pair_research import frozen_pair_priority
            preferred,selected_original_day=frozen_pair_priority(
                source,clock,previously_frozen,eligible)
    if v45_priority:
        # Do not bill an unrelated match if a leg is already archived.
        rows,paired=preferred,len(preferred)==2
    elif preferred:
        rows,paired=preferred,True
    else:
        rows,paired=paired_candidates(list(eligible_rows.values()),limit=budget)
    shared = []
    if budget == 2:
        shared, status["shared_preview"] = shared_pair(
            Path(source).parent, clock, eligible_rows, previously_frozen, len(rows))
        if not shared:
            # V65 picks from every league. Its pair can have stored facts and no V8 record.
            from zz_agent_shadow import open_pairs
            for targets, bound in open_pairs(Path(source).parent, clock):
                # An answer about an earlier kickoff is not used for the new one, so it does not block the question either.
                taken = {t["fixture_id"] for t in targets if utc(t["kickoff_utc"]) in answered.get(t["fixture_id"], ())}
                shared, why = v65_panel.pair(Path(source).parent, root, targets, bound, clock, taken, MIN_LEAD, MAX_LEAD)
                tried = {"state": why, "fixture_ids": [t["fixture_id"] for t in targets], "bound_to": bound}
                if shared or "v65_pair" not in status:
                    status["v65_pair"] = tried
                if shared:
                    break
        if shared:
            rows, paired = shared, True
            v45_priority, v45_pair_fixture_ids, selected_original_day = False, [], None
    status["v45_pair_priority"] = v45_priority
    status["v45_pair_fixture_ids"] = v45_pair_fixture_ids
    status["selected_original_frozen_pair_day"]=selected_original_day
    status["matched_original_forecast_ids"]=[
        row["forecast_id"] for row in rows] if selected_original_day else []
    status["two_match_research_enabled"]=budget==2
    status["same_day_pair_selected"]=paired
    status["eligible_fixture_count"]=len(eligible_rows)
    status["model_request_budget"]=budget*len(configured)
    status["selected_fixture_ids"]=[str(r["fixture_id"]) for r in rows]
    status["planned_model_requests"]=len(rows)*len(configured)
    status["actual_successful_ai_votes"]=0
    status["provider_coverage"] = {name: {"attempts": 0, "accepted": 0, "deferred": 0} for name in configured}
    status["fixture_outcomes"] = {}
    status["actual_model_requests"] = 0
    status["source_quality"]="shared_time_checked_research_dossier_missing_inputs_explicit"
    status["research_context_counts"]={"with_cached_history":0,"with_provider_packet":0}
    status["research_history_external_requests"]=0
    status["qualified_sportmonks_briefings"]=0
    status["maximum_prompt_bytes"]=0
    status["prioritization_policy"]=(
        "v65_pair_with_stored_facts" if shared and v65_panel.mine(shared[0]) else
        "shared_v63_v64_fixtures_with_independently_frozen_inputs" if shared else
        "qualified_v45_preview_pair_first" if v45_priority else
        "exact_original_frozen_v8_two_match_pair_first_when_eligible"
        if budget==2 else "single_fixture_default_no_extra_paid_calls")
    for row in rows:
        clock=observation_time()
        own = v65_panel.mine(row)
        if not (MIN_LEAD < utc(row["kickoff_utc"]) - clock if own else eligible(row,clock)):
            continue
        path = v65_panel.path(row, root) if own else panel_path(row, root)
        if path.exists():
            continue
        if status["attempted"] >= budget:
            break
        status["attempted"] += 1
        # V22: provide the same independently captured, source- and
        # forecast-matched pre-match data to every enabled AI adapter.
        from v21_capture_sources import best_packet
        extra_record=None if own else best_packet(provider_root,row,now=clock)
        extra=(extra_record or {}).get("provider_snapshot")
        from cached_ai_history import cached_history
        if own:
            research = {"history": [], "input_digest": row["input_digest"], "league_evidence_digest": None, "source_metadata": [],
                        "warnings": ["stored match facts of this project"]}
            shared_evidence, independent_xg = v65_panel.evidence(row), {"status": "not_requested"}
        else:
            research=cached_history(row,as_of=clock,api_key=env.get("API_FOOTBALL_KEY", ""),
                                    cache_root=history_cache_root)
            shared_evidence=briefing_evidence(row,provider_packet=extra,as_of=clock,
                                              history=research["history"])
            independent_xg = independent_xg_evidence(
                row, data_root=Path(source).parent, cutoff=clock)
        shared_evidence["independent_sportmonks_xg"] = independent_xg
        shared_evidence["ai_prompt_format"] = "compact_v3"
        status["qualified_sportmonks_briefings"] += int(independent_xg["status"] == "qualified")
        try:
            prompt = _briefing_text(shared_evidence)
        except ValueError:
            status.setdefault("transport_size_rejections", []).append(str(row["fixture_id"]))
            continue
        status["maximum_prompt_bytes"] = max(status["maximum_prompt_bytes"], len(prompt.encode("utf-8")))
        status["research_context_counts"]["with_cached_history"]+=bool(research["history"])
        status["research_context_counts"]["with_provider_packet"]+=bool(
            (shared_evidence.get("professional_match_evidence") or {}).get("provider_snapshot_sha256"))
        common_cutoff=clock
        votes, models, timing = {}, {}, {}
        # Aggregate errors only describe the last failure. Keep both legs separately,
        # with fixed categories only. No error text, request bodies or keys.
        outcomes = status["fixture_outcomes"][str(row["fixture_id"])] = {}
        for name, (key, model) in configured.items():
            if observation_time()>=utc(row["kickoff_utc"])-timedelta(minutes=5):
                status["provider_error_details"][name]={"reason":"pre_match_window_expired"}
                for remaining in configured:
                    outcomes.setdefault(remaining, {"state": "skipped", "reason": "pre_match_window_expired"})
                break
            health = services.setdefault(name, {})
            counts = status["provider_coverage"][name]
            if health.get("retry_at") and clock < utc(health["retry_at"]):
                counts["deferred"] += 1
                status["provider_error_details"][name] = health["error"]
                outcomes[name] = {"state": "deferred", "retry_at": health["retry_at"]}
                continue
            today = observation_time().date().isoformat()
            dearest = claude_costs.most(model, len(prompt.encode("utf-8")), CLAUDE_TOKENS) if name == "claude" else 0.
            if name == "claude" and spend.get(today, 0.) + claude_costs.of_check(root, today) + dearest > claude_costs.panel_limit(root, today):
                counts["deferred"] += 1
                status["provider_error_details"][name] = {"reason": "daily_budget_used"}
                outcomes[name] = {"state": "deferred", "reason": "daily_budget_used"}
                continue
            counts["attempts"] += 1
            status["actual_model_requests"] += 1
            modern = name == "grok" and health.get("transport") == "responses"
            asked_at = observation_time()
            about = {"model": model, "asked_at": asked_at.isoformat()}
            took = lambda: round((observation_time() - asked_at).total_seconds()*1000)        # noqa: B023,E731  used in this turn only
            note = {}
            try:
                votes[name] = ask(name, key, model, prompt, request=request,
                                  endpoint=env.get("QWEN_API_URL") if name == "qwen" else None,
                                  **({"responses": True} if modern else {}), **({"note": note} if name == "claude" else {}))
                counts["accepted"] += 1
                ended = {k: note[k] for k in ("stop_reason",) if k in note}
                outcomes[name] = {"state": "accepted", **ended}
                timing[name] = {**about, "latency_ms": took(), "accepted": True, **note}
                health.clear()
                health.update(last_success=observation_time().isoformat())
                if modern:
                    health["transport"] = "responses"
                models[name] = model
                status["actual_successful_ai_votes"]+=1
            except (requests.RequestException, ValueError, KeyError, TypeError, RuntimeError) as exc:
                status["provider_error_types"][name] = type(exc).__name__
                detail = status["provider_error_details"][name] = classify_provider_error(exc)
                outcomes[name] = {"state": "rejected", **detail, **{k: note[k] for k in ("stop_reason",) if k in note}}
                timing[name] = {**about, "latency_ms": took(), "accepted": False, "reason": detail["reason"], **note}
                seen = observation_time()
                repeated = (health.get("error") or {}).get("reason") == detail["reason"]
                failures = health.get("failures", 0) + 1 if repeated else 1
                pause = retry_after(exc, seen, detail["reason"], failures)
                health.update(error=detail, last_failure=seen.isoformat(), failures=failures,
                              retry_at=pause.isoformat() if pause else None)
                if name == "grok" and not modern and detail["reason"] in LEGACY_REJECTED:
                    health.update(transport="responses", retry_at=None)
                if name == "claude" and isinstance(exc, requests.Timeout) and not isinstance(exc, requests.ConnectTimeout):
                    note["dollars"] = dearest        # it may have been worked out and billed all the same
            if note.get("dollars"):
                spend[today] = round(spend.get(today, 0.) + note["dollars"], 5)
        frozen = observation_time()
        if not votes or frozen >= utc(row["kickoff_utc"]):
            for name in votes:
                outcomes[name] = {"state": "discarded", "reason": "pre_match_window_expired"}
            continue
        record = {"schema_version": 1, "research_only": True,
                  "provider": row["provider"], "fixture_id": str(row["fixture_id"]),
                  "home_team": row["home_team"], "away_team": row["away_team"],
                  "home_team_id": str(row["home_team_id"]),
                  "away_team_id": str(row["away_team_id"]),
                  "kickoff_utc": row["kickoff_utc"], "score_basis": "regulation",
                  "source_forecast_id": row["forecast_id"],
                  "source_model": row["model_key"],
                  "source_captured_at_utc": row["captured_at_utc"],
                  "input_digest": row["input_digest"],
                  "captured_at_utc": frozen.isoformat(), "models": models,
                  "research_as_of_utc":common_cutoff.isoformat(),
                  "research_history_digest":research["input_digest"],
                  "research_league_evidence_digest":research["league_evidence_digest"],
                  "research_history_matches":len(research["history"]),
                  "research_history":research["history"],
                  "research_history_sources":research["source_metadata"],
                  "research_history_warnings":research["warnings"],
                  "research_history_external_requests":0,
                  "votes": votes, "consensus": consensus(votes), "requests": timing,
                  "bound_to": row["bound_to"] if own else (status.get("shared_preview") or {}).get("bound_to") if shared else None,
                  "baseline_predicted_score": row["predicted_score"],
                  "baseline_probabilities": row["outcome_probabilities"],
                  "verified_source_packet_sha256":extra.get("snapshot_sha256") if extra else None,
                  "shared_prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                  "shared_evidence":shared_evidence,
                  "shared_evidence_sha256":hashlib.sha256(json.dumps(
                      shared_evidence,sort_keys=True,separators=(",",":"),
                      allow_nan=False).encode()).hexdigest(),
                  "ai_numeric_weight": 0.0,
                  "provider_count": len(votes),
                  "configured_provider_count": len(configured),
                  "disclaimer": "No independent browsing by LLMs. All provider facts "
                                "were supplied in the same time-checked packet; "
                                "AI-only exact scores are not validated as superior."}
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf-8") as file:
                file.write(json.dumps(record,sort_keys=True,indent=2)+"\n")
            status["captured"] += 1
        except FileExistsError:
            for name in votes:
                outcomes[name] = {"state": "discarded", "reason": "already_frozen"}
    if status["actual_model_requests"]:
        status["last_attempt_at_utc"] = clock.isoformat()
        status["last_attempt_fixture_outcomes"] = status["fixture_outcomes"]
        status["last_attempt_errors"] = {k: detail for k, detail in status["provider_error_details"].items()
                                         if not status["provider_coverage"][k]["accepted"]}
    status["reason"] = ("frozen_pre_match_ai_research_saved" if status["captured"]
                        else "frozen_or_no_eligible_upcoming_fixtures")
    write_json(Path(root)/"status.json",status)
    return status


def evaluate(root=ROOT, results_path=V10_ROOT/"verified_results.json"):
    """Compare five- and ten-provider panels on genuinely matched completed fixtures."""
    results = load_json(Path(results_path), {})
    stats = {size: {"complete": 0, "paired": 0, "panel_exact": 0,
                    "baseline_exact": 0, "panel_outcome": 0,
                    "baseline_outcome": 0}
             for size in ("five", "ten")}
    seen = set()
    # First historically frozen panel per fixture; never select a later
    # favourable vote after seeing the final result.
    entries = [load_json(path, {}) for path in (Path(root)/"forecasts").glob("*.json")]
    entries = [row for row in entries if row.get("captured_at_utc")]
    entries.sort(key=lambda row: utc(row["captured_at_utc"]))
    for row in entries:
        fixture_id = str(row.get("fixture_id"))
        identity = (row.get("provider"), fixture_id)
        if identity in seen:
            continue
        actual = results.get(fixture_id)
        if not verified_result(row, actual, fixture_id):
            continue
        if utc(row["captured_at_utc"]) >= utc(row["kickoff_utc"]):
            continue
        seen.add(identity)
        votes = row.get("votes") or {}
        home, away = actual["home_goals"], actual["away_goals"]
        actual_score = [home,away]
        outcome = "home" if home > away else "away" if home < away else "draw"
        baseline = row.get("baseline_probabilities") or {}
        for size,names in (("five",PROVIDERS[:5]), ("ten",PROVIDERS)):
            if not all(name in votes for name in names):
                continue
            item = stats[size]
            item["complete"] += 1
            panel = consensus({name:votes[name] for name in names})
            if panel is None or panel["suggested_score"] is None:
                continue
            if not all(k in baseline for k in ("home","draw","away")):
                continue
            item["paired"] += 1
            item["panel_exact"] += int(panel["suggested_score"] == actual_score)
            item["baseline_exact"] += int(row.get("baseline_predicted_score") == actual_score)
            item["panel_outcome"] += int(panel["outcome"] == outcome)
            item["baseline_outcome"] += int(max(baseline, key=baseline.get) == outcome)
    five,ten = stats["five"],stats["ten"]
    report = {
        # Stable legacy keys measure the original first five providers only.
        "complete_panels_with_verified_results":five["complete"],
        "paired_verified_scores":five["paired"],
        "panel_exact_hits":five["panel_exact"],
        "baseline_exact_hits":five["baseline_exact"],
        "panel_outcome_hits":five["panel_outcome"],
        "baseline_outcome_hits":five["baseline_outcome"],
        "panel_exact_rate":five["panel_exact"]/five["paired"] if five["paired"] else None,
        "baseline_exact_rate":five["baseline_exact"]/five["paired"] if five["paired"] else None,
        "ten_provider_complete_verified":ten["complete"],
        "ten_provider_paired_verified":ten["paired"],
        "ten_provider_exact_hits":ten["panel_exact"],
        "ten_provider_baseline_exact_hits":ten["baseline_exact"],
        "ten_provider_outcome_hits":ten["panel_outcome"],
        "ten_provider_baseline_outcome_hits":ten["baseline_outcome"],
        "ten_provider_exact_rate":ten["panel_exact"]/ten["paired"] if ten["paired"] else None,
        "ten_provider_baseline_exact_rate":ten["baseline_exact"]/ten["paired"] if ten["paired"] else None,
        "note": "First five and all ten are measured separately on complete, earlier-frozen "
                "panels for the same verified 90-minute fixtures. Not a live model."
    }
    write_json(Path(root)/"evaluation.json",report)
    return report


def main():
    health = configuration_health()
    if os.environ.get("LLM_RESEARCH_CONFIGURATION_ONLY") == "true":
        print(json.dumps(health, indent=2))
        return
    status = capture()
    report = evaluate()
    print(json.dumps({"status": status, "evaluation": report},indent=2))


if __name__ == "__main__":
    main()
