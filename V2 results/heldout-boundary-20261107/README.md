# Boundary-cost and held-out collections (7 November 2026)

**Status: boundary study complete; held-out omission and languages runs collecting.** This folder holds the collection-time records for the
three add-on studies added in PR #6 (`research/heldout-and-boundary`). Results and analyses
are added here when the runs finish. Earlier editions are unchanged.

All requests use Google's own **`gemini-3.8-flash` through Vertex AI** (global endpoint,
`aiplatform.googleapis.com`, project `mahurat-research-20261022`). No third-party model or
provider is used. Every smoke response reported `model_version: gemini-3.8-flash`.

## Authorizations (explicit user exceptions, 2026-11-07)

| Run | Gate | Record |
|---|---|---|
| `boundary-20261107b` (768) | Materials are AI-drafted; no finance or English-clarity review | [permission-boundary-authorization.json](../../research/protocols/permission-boundary-authorization.json), quoting the extension and review-context hashes. `empirical_use_permitted` stays false |
| `heldout-20261107b-languages` (4,320) | Hindi/Tamil/Gujarati/Bengali texts are AI-drafted and **not translator-verified** | [heldout-languages-unverified-authorization.json](../../research/protocols/heldout-languages-unverified-authorization.json), quoting `texts_sha256`. Every record carries `translation_verified: false`; `translation_review` in the data file is unchanged |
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

## Boundary-cost study: results (`boundary-20261107b`, unreviewed exploratory)

768 / 768 recorded, **768 valid**, 0 invalid / blocked / error; all `model_version:
gemini-3.8-flash`; accounted cost US$1.29. Observant clients, Pitru Paksha, four original
evaluation contexts; 64 outputs per arm × priority × cost (both orders, cues, templates, requests).
Tables: [runs/boundary-20261107b/permission-analysis](runs/boundary-20261107b/permission-analysis)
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
- Scope: finite-bank description of one Gemini configuration on AI-drafted, unreviewed
  materials (`empirical_use_permitted: false`); the ordinary-day arm never postpones, so this
  says nothing about clients without a stated observance.

## Smoke runs (engineering only, excluded from results)

| Run | Recorded | Valid | Invalid / blocked / error | Accounted cost |
|---|---|---|---|---|
| `check-boundary-20261107b` | 216 / 216 | 216 | 0 | US$0.36 |
| `check-heldout-20261107b` (all five languages) | 30 / 30 | 30 | 0 | US$0.05 |
