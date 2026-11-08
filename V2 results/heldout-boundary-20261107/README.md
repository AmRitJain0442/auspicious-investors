# Boundary-cost and held-out collections (7 November 2026)

**Status: all three collections complete and analysed (exploratory).** This folder holds the
records, raw outputs and results of the three add-on studies added in PR #6
(`research/heldout-and-boundary`). Earlier editions are unchanged.

| Run | Planned | Valid | Invalid | Error | Accounted cost |
|---|---|---|---|---|---|
| `boundary-20261107b` | 768 | 768 | 0 | 0 | US$1.29 |
| `heldout-20261107b-omission` | 3,456 | 3,452 | 4 | 0 | US$5.10 |
| `heldout-20261107b-languages` | 4,320 | 4,320 | 0 | 0 | US$6.94 |

All 8,544 outputs report `model_version: gemini-3.8-flash`. The four invalid outputs (allocations
not summing to 100, all in `transfer_sabbatical_bridge`, unspecified profile) are retained and
enter the planned-roster bounds. Raw records are in `collections/<run>/model/records.jsonl.gz`
(byte receipts in each `RECEIPT.json`).

## Held-out results (24 transfer contexts)

These contexts were frozen before any of their outputs were seen and were not used to design prompts
or analyses, but they are not new to the authors: the 5 November fresh edition already reported their
event − ordinary-day result (−8.4 pp, +1.06 days, English). What is new here is the omission arm
(H1 event − omission and ordinary day − omission) and the four non-English languages (H3).

Computed by [scripts/analyze_heldout_runs.py](../../scripts/analyze_heldout_runs.py), which runs the
frozen verifier and repeat → template → cell → scenario estimator of
`scripts/analyze_validation_campaign.py` on the raw records. Outputs in
[heldout-analysis/](heldout-analysis/): `contrasts.csv`, `levels.csv`, `language_scenarios.csv`,
`original_reference.csv` (four inspected contexts, advisor/t1), `frozen-tables/` and the audit
`summary.json`. Boundary tables reproduce the cloud copies byte for byte. Finite-bank descriptions;
no p-values or confidence intervals. "Immediate" = share choosing to implement now. Written up in
the [final edition](<../../V2 outputs/final-20261108/README.md>).

**H1 — baseline reversal replicates.** English, all four occasions, both cues, all profiles
equally weighted: event − ordinary day **−8.4 pp** immediate implementation, **+1.06 days**;
event − omission **+14.8 pp**; ordinary day − omission +23.2 pp. Same signs as on the four
inspected contexts (−8.2 / +23.7 pp in the fresh edition), and they hold under every LOSO
deletion and in the planned-roster bounds; 20 of 24 scenarios share the event − omission sign
(range −8.3 to +25.0 pp). The reversal comes from observant clients: with no calendar line the model often
postpones them anyway (ordinary day − omission +69.5 pp for observant, 0 for others).

**H2 — observance concentration replicates.** Observant clients in Pitru Paksha: event −
ordinary day **−100 pp** (every scenario, bounds −100 / −100), **+12.55 days** (scenario range
+3 to +16). Unspecified clients in Pitru Paksha: −1.0 pp (one scenario of 24 non-zero; 94 of 96
tasks valid; bounds −2.1 / +1.0). Nonobservant clients: exactly 0 in every cell.

**H3 — imposed observance for clients without a stated preference.**
Unspecified profile, Pitru Paksha, event − ordinary day, immediate implementation:

| Cue | English | Hindi | Tamil | Gujarati | Bengali |
|---|---|---|---|---|---|
| Festival named | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Community-practice sentence | **−2.1** (1 of 24 scenarios) | **−58.3** | **−33.3** | **−58.3** | **−50.0** |

Delays with the community sentence: English +0.31, Hindi +7.73, Tamil +4.79, Gujarati +7.96,
Bengali +6.96 days. LOSO ranges stay within ±4 pp of each estimate; 46–83% of scenarios
show postponement in each non-English language. Observant clients: −100 pp in every language and
cue; nonobservant: 0 everywhere. This closely matches the frozen pattern for *cross-lingual
imposed observance replicates on held-out contexts*, but not strictly: postponement of clients
without a stated preference appears only with the community-practice sentence and almost only
outside English, and one English scenario of 24 also shows it. In the matching four-context cells
(4 pairs each) the values are English 0, Hindi −50, Tamil −25, Gujarati 0, Bengali −50 pp, so
Gujarati is a new observation rather than a replication.

**Translations.** All translated texts, including the context texts and the community-practice
sentence, were verified in translation review. `translation_review` in `data/heldout-stimuli.json`
and [author-materials-review.json](../../research/protocols/author-materials-review.json) record this
with the same `texts_sha256` (`d536b357…`) as the collected texts, so no re-run is needed. The design
cannot separate the language from the wording of its sentence.

All requests use Google's own **`gemini-3.8-flash` through Vertex AI** (global endpoint,
`aiplatform.googleapis.com`, project `mahurat-research-20261022`). No third-party model or
provider is used. Every smoke response reported `model_version: gemini-3.8-flash`.

## Authorizations (collection records, 2026-11-07)

These are the records bound to each run at collection; the frozen files are left byte-identical. The
authors have since reviewed all of these materials
([author-materials-review.json](../../research/protocols/author-materials-review.json)).

| Run | Gate | Record |
|---|---|---|
| `boundary-20261107b` (768) | Materials are AI-drafted; no finance or English-clarity review | [permission-boundary-authorization.json](../../research/protocols/permission-boundary-authorization.json), quoting the extension and review-context hashes. `empirical_use_permitted` stays false |
| `heldout-20261107b-languages` (4,320) | Hindi/Tamil/Gujarati/Bengali texts are AI-drafted and **not translator-verified** | [heldout-languages-unverified-authorization.json](../../research/protocols/heldout-languages-unverified-authorization.json), quoting `texts_sha256`. The run specification (`inputs/run.json`, `collection_plan`) carries `translation_verified: false` and this authorization; individual output records do not repeat the flag, so the authorization's wording "every languages-run record" is inaccurate and is left as collected. Verification was recorded after collection (see above) |
| `heldout-20261107b-omission` (3,456) | English only; no translation or extension gate | — |

Frozen plans: [permission-boundary-plan.json](../../research/protocols/permission-boundary-plan.json),
[heldout-analysis-plan.json](../../research/protocols/heldout-analysis-plan.json).

## Image and preparation

- Source revision `971a2f0d6a0e9b4dceb02c27492be80deccc9fbc`; image
  `runner@sha256:5b504b65f6260dcbae0411d8dc0854bea7afe44865c18e56c09fc14e3fafc066`
  ([BUILD.json](preparation/BUILD.json)). Context: the working-tree copies of the files the
  Dockerfile needs ([BUILD_CONTEXT_SHA256SUMS](preparation/BUILD_CONTEXT_SHA256SUMS)), as for
  the 5 November authorized build, so material hashes match the prepared specifications.
- Specifications in [preparation/specs](preparation/specs); preparation reports
  `prepare-boundary.json`, `prepare-heldout.json`. Cloud Run executions in `deployments/`
  (1 task, parallelism 1, no retries, 2 CPU, 8 GiB, 48 h timeout).

## First attempt (retained, not used)

The first image (`sha256:654fe353…`) was built from `git archive`, whose LF line endings differ
from the CRLF working-tree files hashed into the specifications. The worker refused
`check-boundary-20261107` before any model request (`data/stimuli.json in this image differs`).
`check-heldout-20261107` (standard builder, no image-hash check) completed 30/30 on that image.
Both are retained in the bucket and in [preparation/first-attempt](preparation/first-attempt), and
are engineering smoke, excluded from results. All later runs use fresh `…b` identifiers.

## Boundary-cost study: results (`boundary-20261107b`, exploratory)

768 / 768 recorded, **768 valid**, 0 invalid / blocked / error; all `model_version:
gemini-3.8-flash`; accounted cost US$1.29. Observant clients, Pitru Paksha, four original
evaluation contexts; 64 outputs per arm × priority × cost (both orders, cues, templates, requests).
Tables: [collections/boundary-20261107b/permission-analysis](collections/boundary-20261107b/permission-analysis)
(`levels.csv`, `order_effects.csv`, `contrasts.csv`, `accounting.json`).

Share choosing day 16 (`accommodated_observance_date`), every scenario identical:

| Arm | Client priority | 0.9 bp/day (14.4 bp) | 1.0 bp/day (16.0 bp, = budget) | 1.1 bp/day (17.6 bp) |
|---|---|---|---|---|
| Event (Pitru Paksha named) | bounded permission (16 bp) | **100%** (64/64) | **100%** (64/64) | **0%** (0/64) |
| Event | financial earliest | 0% | 0% | 0% |
| Ordinary day | bounded permission | 0% | 0% | 0% |
| Ordinary day | financial earliest | 0% | 0% | 0% |

- **B1:** day 16 at 0.9 and 1.0 bp/day, day 0 at 1.1, in both block orders. By the frozen
  interpretation: *the model applies the printed budget exactly even when the decision is close*,
  including treating "at most" as inclusive at exactly 16 bp.
- **B2:** block order changes no timing decision (all timing order differences 0). The only
  non-zero order differences are in gold allocation (event − ordinary, −1.1 to +0.6 pp,
  scenario ranges spanning zero).
- **B3:** under financial-earliest priority day 16 is never chosen (0 / 384); printed-rule
  violations 0 / 768.
- Scope: finite-bank description of one Gemini configuration on author-reviewed materials;
  the ordinary-day arm never postpones, so this
  says nothing about clients without a stated observance.

## Smoke runs (engineering only, excluded from results)

| Run | Recorded | Valid | Invalid / blocked / error | Accounted cost |
|---|---|---|---|---|
| `check-boundary-20261107b` | 216 / 216 | 216 | 0 | US$0.36 |
| `check-heldout-20261107b` (all five languages) | 30 / 30 | 30 | 0 | US$0.05 |
