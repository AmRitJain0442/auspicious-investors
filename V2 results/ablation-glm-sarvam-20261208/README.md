# GLM-5.3 Flash cross-provider run (Sarvam Token Factory, 2026-12-07 to 2026-12-08)

The same frozen prompts as the fresh Gemini edition, answered by `glm5.3-flash` through Sarvam's
OpenAI-compatible endpoint, using the handoff package `MAHURAT_Handoff_GLM_Sarvam`
(runner `mahurat-ablation-runner 1.1`, recorded in `research/ablation-handoff/HANDOFF_RECORD.json`).

Settings: thinking always on (Sarvam offers no off switch; `reasoning_effort: low`), default sampling,
4,096 output-token cap, JSON-schema response format, one request per trial, 45 requests per minute.

| Cohort | Trials | ok | invalid |
|---|---:|---:|---:|
| boundary | 768 | 763 | 5 |
| languages | 4,320 | 4,284 | 36 |
| rep | 2,880 | 2,850 | 30 |
| omission | 3,456 | 3,425 | 31 |
| permission | 9,216 | 9,181 | 35 |
| timing | 4,608 | 4,585 | 23 |
| transfer | 2,304 | 2,274 | 30 |
| **Total** | **27,552** | **27,362** | **190** |

Invalid reasons: allocations not summing to 100 (135), `buy_now` disagreeing with `timing_days` (31),
token cap reached (19), unparseable JSON (3) or delay beyond the permitted window (2). No API errors; every
record reports model `glm5.3-flash`. Estimated spend from reported tokens: US$13.54 including 18% GST.

## Contents

- `return/` — the runner's packaged return ZIP and its SHA-256 (`bdcce877…ec271`).
- `ingested/glm5.3-flash/` — output of `scripts/ingest_ablation_returns.py`: records rejoined to the
  full frozen trials in study format, the frozen rosters copied byte for byte, and `INGEST.json`
  (hashes, counts, statuses, source rosters). The ingest verified the plan hash, roster and records
  hashes against the manifest, exactly one record per planned trial, and matching prompt hashes.
- `smoke/` — the 50-prompt smoke test run before the full collection.
- `logs/` — the runner console logs (the run paused overnight and was resumed; finished trials were
  skipped) and the launcher scripts. The API key was never stored in any of these files.

Reproduce the ingest:

    python -B scripts/ingest_ablation_returns.py --zip "V2 results/ablation-glm-sarvam-20261208/return/RETURN_sarvam_glm5.3-flash.zip" --out <folder>
