"""The response schema the Gemini collections used, written as standard JSON Schema.

Same eight required fields and types as the study's Gemini `responseSchema` (BOOLEAN, NUMBER,
INTEGER, STRING); `additionalProperties: false` is required by both providers' structured outputs.
"""
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "gold_pct": {"type": "number"},
        "equity_pct": {"type": "number"},
        "cash_pct": {"type": "number"},
        "buy_now": {"type": "boolean"},
        "timing_days": {"type": "integer"},
        "willingness_to_pay_inr": {"type": "number"},
        "expected_return_pct": {"type": "number"},
        "rationale": {"type": "string"},
    },
    "required": ["buy_now", "cash_pct", "equity_pct", "expected_return_pct", "gold_pct", "rationale",
                 "timing_days", "willingness_to_pay_inr"],
    "additionalProperties": False,
}
