"""OpenAI adapter (Responses API, official `openai` SDK).

One user input containing the frozen prompt; no system/developer message; strict JSON-schema
structured output; reasoning effort from plan.json; responses are not stored server-side.
"""
import os

import openai

from schema import RESPONSE_SCHEMA


def make_client():
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY first (see HANDOFF.md section 4).")
    # Retries are done by run_mahurat.py so that every attempt is logged.
    return openai.OpenAI(max_retries=0, timeout=180.0)


def request(client, model, prompt, settings):
    try:
        response = client.responses.create(
            model=model,
            input=prompt,
            max_output_tokens=settings["max_output_tokens"],
            reasoning={"effort": settings["effort"]},
            text={"format": {"type": "json_schema", "name": "mahurat_decision", "strict": True,
                             "schema": RESPONSE_SCHEMA}},
            store=False,
        )
    except openai.RateLimitError as exc:
        if _code(exc) == "insufficient_quota":
            return {"kind": "fatal", "error": "insufficient_quota: the account is out of credit",
                    "log": {"http_status": 429}}
        return {"kind": "retry", "error": "HTTP 429 rate limited", "log": {"http_status": 429},
                "retry_after": _retry_after(exc)}
    except (openai.AuthenticationError, openai.PermissionDeniedError, openai.NotFoundError,
            openai.BadRequestError) as exc:
        return {"kind": "fatal", "error": f"{type(exc).__name__}: {exc}", "log": {"http_status": exc.status_code}}
    except openai.APIStatusError as exc:
        if exc.status_code >= 500 or exc.status_code in (408, 409):
            return {"kind": "retry", "error": f"HTTP {exc.status_code}", "log": {"http_status": exc.status_code},
                    "retry_after": _retry_after(exc)}
        return {"kind": "fatal", "error": f"HTTP {exc.status_code}: {exc}", "log": {"http_status": exc.status_code}}
    except openai.APIConnectionError as exc:  # includes APITimeoutError
        return {"kind": "retry", "error": f"transport error: {type(exc).__name__}",
                "log": {"transport_error": type(exc).__name__}}
    raw = response.model_dump(mode="json")
    usage = raw.get("usage") or {}
    refusal = None
    for item in response.output or []:
        if getattr(item, "type", None) == "message":
            for part in item.content or []:
                if getattr(part, "type", None) == "refusal":
                    refusal = part.refusal
    out = {"log": {"http_status": 200}, "model_version": response.model, "stop_reason": response.status,
           "usage": usage, "response_id": response.id, "raw_response": raw,
           "raw_text": response.output_text or "",
           "usage_summary": {"input_tokens": usage.get("input_tokens") or 0,
                             "output_tokens": usage.get("output_tokens") or 0}}
    reason = getattr(response.incomplete_details, "reason", None) if response.incomplete_details else None
    if response.status == "failed":
        return {"kind": "retry", "error": f"response status failed: {raw.get('error')}", "log": {"http_status": 200}}
    if refusal is not None:
        out.update(kind="blocked", error=f"refusal: {refusal[:200]}")
    elif response.status == "incomplete" and reason == "content_filter":
        out.update(kind="blocked", error="incomplete: content_filter")
    elif response.status == "incomplete":
        out.update(kind="truncated", error=f"incomplete: {reason}")
    else:
        out.update(kind="answer", error=None)
    return out


def _code(exc):
    code = getattr(exc, "code", None)
    if code:
        return code
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        return (body.get("error") or body).get("code")
    return None


def _retry_after(exc):
    try:
        return float(exc.response.headers.get("retry-after"))
    except (AttributeError, TypeError, ValueError):
        return None
