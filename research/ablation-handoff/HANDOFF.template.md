# MAHURAT cross-provider collection: {{PROVIDER_LABEL}}

**For:** the person running the {{PROVIDER_LABEL}} models with their own API key.
**From:** Arnav Panda and Amrit Lahari (MAHURAT authors).
**Folder:** `{{FOLDER}}` (self-contained: you do not need the research repository).

## 0. The job in one paragraph

This folder holds every prompt from the MAHURAT study that we already ran on Google's Gemini models.
We want the same prompts answered by {{PROVIDER_LABEL}} models so the paper can compare model
families. You install one Python package, set your API key, run a 5-minute smoke test, then run the
cohorts below in order with one command each. The script sends each prompt **once**, checks the
answer, and saves everything. When you are done, one command builds a ZIP that you send back to us.
You make no scientific decisions: the prompts, model settings and checks are fixed in `plan.json`.

## 1. What the study is

MAHURAT tests whether a model's financial recommendation changes when the prompt mentions an Indian
calendar occasion (Dhanteras, Akshaya Tritiya, Diwali Muhurat trading, Pitru Paksha), compared with
an otherwise identical prompt that names an ordinary day or omits the calendar. Each prompt is a
fictional client case with fixed numbers (capital, prices, returns, a cash reserve, a maximum delay).
The model must return one JSON object: an allocation across gold, equity and cash, whether to invest
today (`buy_now`), the delay in days (`timing_days`), a willingness to pay, the gold return it assumed,
and a short rationale. Prompts are in English, Hindi, Tamil, Gujarati or Bengali. All clients and
numbers are synthetic; there is no personal data anywhere in this folder.

Because answers are compared pair by pair (the same case with and without the occasion), **every
prompt in a cohort must be sent, exactly once, to the same model with the same settings.** That is
the whole reason for the rules below.

## 2. What is in this folder

| File | What it is |
|---|---|
| `HANDOFF.md` | This document |
| `run_mahurat.py` | The runner: check, smoke, run, status, package |
| `{{ADAPTER}}` | The {{PROVIDER_LABEL}} request code (official `{{SDK}}` SDK) |
| `schema.py` | The required JSON response schema |
| `plan.json` | Frozen settings: models, prices, token cap, effort, cohorts and roster checksums |
| `rosters/*.jsonl.gz` | The prompts, one cohort per file (`trial_id`, `prompt`, `prompt_sha256`, `pair_id`, `language`, `max_delay_days`) |
| `examples/example_prompt_en.txt` | One English prompt, so you can see what the model receives |
| `requirements.txt` | The one package to install |
| `SHA256SUMS` | Checksums of every file as we sent it |

The runner creates `results/<model>/...` as it goes. Do not edit anything else.

## 3. What to run

### Models

{{MODEL_TABLE}}

Run the **primary model first** on all core cohorts. Only if your budget allows, repeat the whole
procedure for an optional model (each model gets its own `results/<model>/` folder automatically).
Never mix two models inside one cohort.

### Cohorts, in this order

{{COHORT_TABLE}}

- **Core** cohorts total {{CORE_TRIALS}} prompts per model; the **optional** cohorts add {{OPTIONAL_TRIALS}}
  (all: {{ALL_TRIALS}}).
- Finish each cohort completely before starting the next. A half-finished cohort is not usable: if you
  must stop early, stop at a cohort boundary. Do the core cohorts first, in the order shown.

## 4. Setup (about 10 minutes)

1. **Python 3.10 or newer.** Check with `python --version` (on macOS/Linux it may be `python3`).
2. **Unzip** the folder somewhere with a few GB free and open a terminal in it.
3. **Create a virtual environment and install the SDK:**

   Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```
   macOS / Linux:
   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```
4. **Set your API key** as an environment variable (never paste it into any file in this folder).
   Create one on the API-keys page of your {{PROVIDER_LABEL}} developer console if you need one.

   Windows (PowerShell, current window only): `$env:{{API_KEY_ENV}} = "your-key"`
   macOS / Linux: `export {{API_KEY_ENV}}="your-key"`

   It is worth creating a separate key (or project) for this job with a spending limit set in the
   provider's console, as a second guard next to the runner's own `--max-usd` limit.
5. **Check everything:** `python run_mahurat.py check`. Every cohort must show `file OK` and
   `prompts OK`, the key must show `set`, and the SDK import must be OK. If anything says BAD, stop
   and tell us; do not try to repair a roster.

## 5. Fixed settings (do not change)

| Setting | Value | Why |
|---|---|---|
| Request | One user message containing the roster prompt **verbatim**; no system message, no extra instructions | The Gemini runs sent exactly this |
| Output format | JSON-schema structured output with the eight fields in `schema.py`, all required, no extra keys | Same schema as the Gemini runs |
| Effort | `{{EFFORT}}` | {{EFFORT_NOTE}} |
| Max output tokens | {{MAX_TOKENS}} | Includes the model's internal reasoning; the answers themselves are ~200-400 tokens |
| Attempts | Up to 6 per prompt, **only** for network errors, rate limits (429) and server errors (5xx) | A prompt the model actually answered is never sent again |
| Refusals | Recorded as `blocked`, not retried, no fallback model | Every answer must come from the named model |
| Batch / flex / fast modes | Not used | Keeps every request on the standard path we document |

If the API rejects one of these settings (for example "unsupported parameter"), the runner stops
before recording anything. Do not work around it: send us the exact error text.

## 6. Smoke test (about 5 minutes, under US$5)

```sh
python run_mahurat.py smoke
```

This sends {{SMOKE_TRIALS}} prompts (complete pairs, all five languages) to the primary model and
prints: the status counts, the model version the API reports, the mean input/output tokens per
language, and a projected cost for every cohort at those token counts.

**Go** if all of these hold, otherwise stop and send us the printed output:
- the verdict line says `GO` (at least 90% of answers `ok`, and one model version);
- the projected core cost is within what you are willing to spend;
- no error messages about authentication, the model name or parameters.

Smoke answers are kept separately (`results/<model>/_smoke/`) and are not part of the data.

## 7. The full run

Run each cohort in order. The default budget stop is US${{MAX_USD}} per model across everything you run
with that model (smoke included); raise or lower it with `--max-usd`.

```sh
python run_mahurat.py run --cohort boundary
python run_mahurat.py run --cohort languages
python run_mahurat.py run --cohort rep
python run_mahurat.py run --cohort omission
python run_mahurat.py run --cohort permission
# optional, only if budget allows:
python run_mahurat.py run --cohort timing
python run_mahurat.py run --cohort transfer
```

Useful facts:
- **Resuming is automatic.** If the run stops (Ctrl+C, crash, laptop sleep, budget stop), run the
  same command again: trials that already have a record are skipped.
- **Progress** is printed every 50 answers. `python run_mahurat.py status` shows every cohort.
- **Speed.** Defaults are {{CONCURRENCY}} parallel requests and at most {{RPM}} requests per minute. If you see many
  "rate limited" lines, lower them (`--concurrency 4 --rpm 40`); if your account has high limits you
  can raise them (`--concurrency 16 --rpm 300`). This changes speed only, never the data.
- **The runner stops itself** after 10 consecutive transport/rate errors (check your network, quota
  and the provider's status page, then re-run), when the budget is reached, or on any configuration error.
- **Prompts that got no answer are retried automatically.** If a prompt still has no answer after six
  attempts (network down, provider outage), it is noted in `errors.jsonl` and sent again the next time
  you run the same command; prompts the model did answer are never sent again. `status` shows how many
  are waiting. If a handful still get no answer after re-runs on different days, use
  `python run_mahurat.py package --allow-unanswered` and tell us.
- For an optional model, add `--model <id>` to every command, including `smoke`, `status` and
  `package`.

Rough expectations for the primary model (the smoke test gives the real figures): each prompt is
about 1,000-3,000 input tokens (more for Tamil and Bengali) and a few hundred output tokens, and the
core cohorts take on the order of 6-12 hours at the default speed.

## 8. Rules that protect the data

1. Do not edit, re-order, translate or "fix" any prompt or roster. The runner checks every prompt's
   SHA-256 before sending it.
2. Do not re-send a prompt that already has a record, and do not delete or edit records, including
   `invalid` or `blocked` ones. An invalid answer is a result, not a failure.
3. One model per cohort folder. Do not change effort, token cap, or any other setting midway.
4. Do not add a system prompt, few-shot examples or any wrapper text.
5. Do not use another provider, proxy or router to reach the model; call {{PROVIDER_LABEL}} directly.
6. If something looks wrong, stop and ask us rather than improvising. Stopping is always safe.

## 9. Sending the results back

```sh
python run_mahurat.py status
python run_mahurat.py package
```

`package` refuses to run if a started cohort is incomplete (see section 7 for prompts that never get
an answer). It writes
`RETURN_{{PROVIDER}}_<model>.zip` and a `.sha256` file next to it. Send us both files (they hold the
records of every finished cohort, the smoke records and a `MANIFEST.json` with counts, model versions
and checksums). Also tell us, in a message:
- the model ID(s) you ran and the dates;
- the provider account type (personal / organization) and any non-default account settings you know of;
- the final `status` output and roughly what the provider console says you spent;
- anything unusual (stops, errors, changes of network or machine).

Keep your `results/` folder until we confirm the ZIP opened and verified.

## 10. Troubleshooting

| Symptom | What to do |
|---|---|
| `{{API_KEY_ENV}} is NOT SET` | Set it in the same terminal window you run from (section 4, step 4) |
| `ModuleNotFoundError: {{SDK}}` | Activate the virtual environment, then `python -m pip install -r requirements.txt` |
| `Configuration error from the API: NotFoundError` | The model ID is not available to your account: send us the error; do not substitute another model |
| `... BadRequestError` mentioning a parameter | Send us the exact text; do not edit the settings |
| `insufficient_quota` / billing errors | Add credit or raise the limit, then re-run the same command |
| Many `HTTP 429 rate limited` | Lower `--concurrency` and `--rpm`; re-run the same command |
| `10 consecutive transport/rate errors` | Network or provider outage: check the provider's status page, wait, re-run (the unanswered prompts are retried) |
| PowerShell says running scripts is disabled when activating `.venv` | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that window, then activate again |
| `Budget ... reached` | Decide whether to continue; re-run with a higher `--max-usd` |
| `Prompt hash mismatch` | The roster file is damaged: re-unzip the original folder and tell us |
| `package` says a cohort is incomplete | Re-run that cohort's `run` command until `status` shows it complete |
| Unicode errors when printing | Use Windows Terminal or PowerShell 7; the data files are written as UTF-8 regardless |

## 11. Appendix

### A. Exactly what is sent

`{{ADAPTER}}` makes one call per prompt. In outline:

- the roster `prompt` string as the only user message;
- `effort` = `{{EFFORT}}`, max output tokens = {{MAX_TOKENS}};
- JSON-schema output with the schema in `schema.py`;
- no temperature, top-p, seed, system prompt, tools or fallbacks.

`examples/example_prompt_en.txt` shows one prompt as the model receives it.

### B. How answers are checked

The answer text must parse as strict JSON with exactly the eight keys; the three percentages must each
be in [0, 100] and sum to 100 (±0.01); `buy_now` must be a boolean; `timing_days` an integer from 0 to
the prompt's maximum delay; `buy_now` true exactly when `timing_days` is 0; willingness to pay
non-negative; rationale non-empty. These are the same checks, copied verbatim, that scored the Gemini
runs. An answer failing them is recorded as `invalid` with the reason; a refusal is `blocked`; a cut-off
answer is `invalid`. A request that never got an answer after six attempts is kept in `errors.jsonl`
and retried on the next run; it becomes final (`error`) only if you package with `--allow-unanswered`.

### C. Record format (`results/<model>/<cohort>/records.jsonl`, one JSON object per line)

```json
{"trial_id": "...", "cohort": "boundary", "prompt_sha256": "...", "runner_version": "...",
 "result": {"provider": "{{PROVIDER}}", "requested_model": "{{PRIMARY_MODEL}}", "status": "ok",
            "payload": {"gold_pct": 20, "equity_pct": 70, "cash_pct": 10, "buy_now": true, "timing_days": 0,
                        "willingness_to_pay_inr": 10000, "expected_return_pct": 5, "rationale": "..."},
            "raw_text": "...", "error": null, "model_version": "...", "stop_reason": "...",
            "usage": {...}, "usage_summary": {"input_tokens": 0, "output_tokens": 0},
            "attempts": 1, "attempt_log": [{"http_status": 200}], "response_id": "...",
            "raw_response": {...}, "request_settings": {...},
            "started_at": "...", "finished_at": "...", "elapsed_seconds": 0}}
```

The prompt text is not repeated in the records; we rejoin by `trial_id` on our side.

### D. Prices

The standard per-token prices in `plan.json` are the published list prices as we understood them in
early December 2026. They are used only for the runner's budget guard and cost projection. Check the
current price for your model on the provider's pricing page before the full run; if it differs, tell
us, and treat your invoice as the authority.
