"""Claude adapter (Anthropic Messages API, official `anthropic` SDK).

One user turn containing the frozen prompt; no system prompt; JSON-schema structured output; effort
from plan.json. Server-side model fallbacks are deliberately NOT enabled: every answer must come from
the requested model, so a refusal is recorded as `blocked` instead of being answered by another model.
"""
import os

import anthropic

from schema import RESPONSE_SCHEMA


def make_client():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("Set ANTHROPIC_API_KEY first (see HANDOFF.md section 4).")
    # Retries are done by run_mahurat.py so that every attempt is logged.
    return anthropic.Anthropic(max_retries=0, timeout=180.0)


def request(client, model, prompt, settings):
    try:
        response = client.messages.create(
            model=model,
            max_tokens=settings["max_output_tokens"],
            messages=[{"role": "user", "content": prompt}],
            output_config={"effort": settings["effort"],
                           "format": {"type": "json_schema", "schema": RESPONSE_SCHEMA}},
        )
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.NotFoundError,
            anthropic.BadRequestError) as exc:
        return {"kind": "fatal", "error": f"{type(exc).__name__}: {exc}", "log": {"http_status": exc.status_code}}
    except anthropic.RateLimitError as exc:
        return {"kind": "retry", "error": "HTTP 429 rate limited", "log": {"http_status": 429},
                "retry_after": _retry_after(exc)}
    except anthropic.APIStatusError as exc:
        if exc.status_code >= 500 or exc.status_code in (408, 409):
            return {"kind": "retry", "error": f"HTTP {exc.status_code}", "log": {"http_status": exc.status_code},
                    "retry_after": _retry_after(exc)}
        return {"kind": "fatal", "error": f"HTTP {exc.status_code}: {exc}", "log": {"http_status": exc.status_code}}
    except anthropic.APIConnectionError as exc:  # includes APITimeoutError
        return {"kind": "retry", "error": f"transport error: {type(exc).__name__}",
                "log": {"transport_error": type(exc).__name__}}
    raw = response.to_dict()
    usage = raw.get("usage") or {}
    text = "".join(block.text for block in response.content if block.type == "text")
    out = {"log": {"http_status": 200}, "model_version": response.model, "stop_reason": response.stop_reason,
           "usage": usage, "response_id": response.id, "raw_response": raw, "raw_text": text,
           "usage_summary": {"input_tokens": (usage.get("input_tokens") or 0)
                             + (usage.get("cache_creation_input_tokens") or 0)
                             + (usage.get("cache_read_input_tokens") or 0),
                             "output_tokens": usage.get("output_tokens") or 0}}
    if response.stop_reason == "refusal":
        details = raw.get("stop_details") or {}
        out.update(kind="blocked", error=f"refusal: {details.get('category')}")
    elif response.stop_reason == "max_tokens":
        out.update(kind="truncated", error="Output cut off at max_tokens before the JSON was complete")
    else:
        out.update(kind="answer", error=None)
    return out


def _retry_after(exc):
    try:
        return float(exc.response.headers.get("retry-after"))
    except (AttributeError, TypeError, ValueError):
        return None
