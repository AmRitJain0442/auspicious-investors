"""Sarvam Token Factory adapter (OpenAI-compatible Chat Completions, official `openai` SDK).

One user message containing the frozen prompt; no system message; JSON-schema structured output;
reasoning effort from plan.json (GLM-5.3 Flash always thinks: "low" is its lowest setting).
Base URL https://api.sarvam.ai/v2; the key is sent as a Bearer token, which the endpoint accepts.
"""
import os

import openai

from schema import RESPONSE_SCHEMA

BASE_URL = os.environ.get("SARVAM_BASE_URL", "https://api.sarvam.ai/v2")
FATAL_429 = {"seat_budget_exhausted_error"}


def make_client():
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise SystemExit("Set SARVAM_API_KEY first (see HANDOFF.md section 4).")
    # Retries are done by run_mahurat.py so that every attempt is logged.
    return openai.OpenAI(api_key=key, base_url=BASE_URL, max_retries=0, timeout=300.0)


def request(client, model, prompt, settings):
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=settings["max_output_tokens"],
            reasoning_effort=settings["effort"],
            response_format={"type": "json_schema",
                             "json_schema": {"name": "mahurat_decision", "strict": True, "schema": RESPONSE_SCHEMA}},
            n=1,
        )
    except openai.RateLimitError as exc:
        code = _code(exc)
        if code in FATAL_429:
            return {"kind": "fatal", "error": f"{code}: the spend budget is used up", "log": {"http_status": 429}}
        return {"kind": "retry", "error": f"HTTP 429 {code or 'rate limited'}", "log": {"http_status": 429},
                "retry_after": _retry_after(exc)}
    except (openai.AuthenticationError, openai.PermissionDeniedError, openai.NotFoundError,
            openai.BadRequestError, openai.UnprocessableEntityError) as exc:
        return {"kind": "fatal", "error": f"{type(exc).__name__}: {exc}", "log": {"http_status": exc.status_code}}
    except openai.APIStatusError as exc:
        if exc.status_code == 402:
            return {"kind": "fatal", "error": "insufficient_quota_error: no credits left on the Sarvam account",
                    "log": {"http_status": 402}}
        if exc.status_code >= 500 or exc.status_code in (408, 409):
            return {"kind": "retry", "error": f"HTTP {exc.status_code}", "log": {"http_status": exc.status_code},
                    "retry_after": _retry_after(exc)}
        return {"kind": "fatal", "error": f"HTTP {exc.status_code}: {exc}", "log": {"http_status": exc.status_code}}
    except openai.APIConnectionError as exc:  # includes APITimeoutError
        return {"kind": "retry", "error": f"transport error: {type(exc).__name__}",
                "log": {"transport_error": type(exc).__name__}}
    raw = response.model_dump(mode="json")
    usage = raw.get("usage") or {}
    if not response.choices:
        return {"kind": "retry", "error": "response had no choices", "log": {"http_status": 200}}
    choice = response.choices[0]
    message = choice.message
    finish = choice.finish_reason
    out = {"log": {"http_status": 200}, "model_version": response.model, "stop_reason": finish,
           "usage": usage, "response_id": response.id, "raw_response": raw,
           "raw_text": message.content or "",
           "usage_summary": {"input_tokens": usage.get("prompt_tokens") or 0,
                             "output_tokens": usage.get("completion_tokens") or 0}}
    refusal = getattr(message, "refusal", None)
    if refusal:
        out.update(kind="blocked", error=f"refusal: {str(refusal)[:200]}")
    elif finish == "content_filter":
        out.update(kind="blocked", error="finish_reason: content_filter")
    elif finish == "length":
        out.update(kind="truncated", error="finish_reason: length (token limit reached, reasoning included)")
    else:
        out.update(kind="answer", error=None)
    return out


def _code(exc):
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        inner = body.get("error") if isinstance(body.get("error"), dict) else body
        return inner.get("code")
    return getattr(exc, "code", None)


def _retry_after(exc):
    try:
        return float(exc.response.headers.get("retry-after"))
    except (AttributeError, TypeError, ValueError):
        return None
