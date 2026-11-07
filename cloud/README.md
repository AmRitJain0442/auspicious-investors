# Vertex AI experiments on Cloud Run

The cloud runner uses Gemini through **Vertex AI with Application Default Credentials**.
The Cloud Run job runs as a dedicated service account; no Gemini API key or downloaded
service-account key is required. Switching off the local PC does not stop the job.

## First preliminary experiment

`examples/vertex-pilot.json` contains 2,400 exploratory prompts: five languages, four events,
both roles, twelve scenarios, the unspecified persona, one template, one cue, and five
conditions. It preserves scenario breadth while keeping the first run smaller than the full
persona/template design. Do not interpret it as a confirmatory experiment.

The selected model is `gemini-3.8-flash`, global endpoint, `LOW` thinking, temperature 1.0,
best-effort seed 42, and at most 1,536 output tokens. Both thinking and response tokens count
toward output limits and charges. The requested model, returned version, generation settings,
raw responses, usage, input materials, and analysis tables are retained.

References, verified 22 October 2026:

- [Model availability and thinking levels](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-8-flash)
- [Vertex/Agent Platform pricing](https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing)
- [Cloud Run job service identity](https://docs.cloud.google.com/run/docs/configuring/jobs/service-identity)

## Budget and execution

`cloud/run-template.json` is the run specification. It reserves a US$90 model budget within
the user's US$100 initial ceiling, leaving US$10 for infrastructure. At the recorded introductory
prices, the conservative model bound for the shipped pilot is US$55.44. The bound uses UTF-8
request bytes plus overhead as a conservative text-token estimate, maximum output tokens, and
both allowed HTTP attempts for every prompt. Caching discounts are ignored. This is a planning
guard rather than a Cloud Billing account spending limit; infrastructure and taxes are separate.
Verify prices again after 31 December 2026; the worker rejects an expired price specification.

Use **one task, parallelism one, no Cloud Run task retries**, 1 CPU, 1 GiB memory, and a three-hour
task timeout. The worker provides bounded concurrent Vertex requests internally. Disabling task
retries prevents automatic retries from multiplying the planned request budget.

Build the image with Cloud Build and deploy its immutable digest. The build identity needs
Cloud Build builder access; the runtime identity needs Vertex AI User on the dedicated project
and Storage Object User only on its results bucket. Use a private bucket with uniform access
and public-access prevention. Cloud Run and the storage bucket can use `us-central1`; model
requests use the explicitly recorded global endpoint.

Upload a concrete run specification before executing the job:

```powershell
gcloud storage cp artifacts/cloud-preparation/run.json gs://YOUR_BUCKET/runs/YOUR_RUN_ID/run.json --project=YOUR_PROJECT
gcloud run jobs create mahurat-pilot --image=YOUR_IMAGE_DIGEST --region=us-central1 --project=YOUR_PROJECT --service-account=YOUR_RUNNER_ACCOUNT --tasks=1 --parallelism=1 --max-retries=0 --task-timeout=3h --cpu=1 --memory=1Gi --args="--bucket,YOUR_BUCKET,--run-id,YOUR_RUN_ID"
gcloud run jobs execute mahurat-pilot --region=us-central1 --project=YOUR_PROJECT --async
```

Record `source_revision` and `container_image` in the run specification. Always use a fresh run
identifier when changing the design, generation settings, model, or prices. A completed run is
idempotent: executing that same identifier again returns its completed status without new calls.

Run a separate smoke experiment with `examples/pilot-controls.json` first. Confirm that its
ten responses are valid and that upload/download and checksums work before launching the pilot.

## Checkpoints and outputs

The worker writes a consistent SQLite backup and progress JSON to Cloud Storage at least every
30 seconds while results are being committed, and forces a final snapshot. SQLite runs on the
container's local filesystem; it is never placed on a Cloud Storage filesystem mount. Snapshots
are closed and converted to a self-contained database before upload, including committed WAL
pages. A later explicit resume can restore that checkpoint without repeating stored responses.

`runs/YOUR_RUN_ID/` in the bucket contains:

- `run.json`, `status.json`, `progress.json`, and `cost-plan.json`.
- `inputs/`: the design, stimuli, generated trials and review sidecar.
- `model/`: raw responses, metadata, summary, and SQLite journal.
- `analysis/`: paired effects, controls, language interactions, validity, bounds and return errors.
- `checksums.json` and `results.zip` for an integrity-checked local archive.

Completed responses, including invalid and blocked outputs, are preserved. Completion means
the design has been attempted, not that every response was valid. Inspect validity, coverage,
errors, and the model version before interpreting effect estimates.

A GCS lease prevents concurrent executions from writing to one run identifier. Graceful failures
release it. If an execution is killed before cleanup, verify that it is no longer running before
manually clearing its lease for an explicit resume. Cloud checkpoints can lag by one interval;
a force-killed task may require repeating the few requests not yet included in its checkpoint.

## Download to the local PC

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Sync-CloudResults.ps1 -RunId YOUR_RUN_ID
```

The script waits for a terminal cloud status, downloads the whole run into `results/YOUR_RUN_ID`,
and verifies the published SHA-256 checksums. It can be rerun safely. A failed run's available
artifacts are also downloaded for diagnosis. A PC cannot receive files while powered off;
the private cloud copy remains available until the PC is back online.

For this initial deployment, a local scheduled download can run periodically and at the next
sign-in. Its task name is passed to the script so it removes only that task after a successful
download. The cloud experiment itself is independent of the download task.


## Full Gemini study (after the preliminary pilot)

`examples/vertex-full-study.json` crosses both cue types, three personas, two templates,
five languages, four occasions, two roles and twelve authored scenarios: **28,800 trials**
in 5,760 five-condition task groups. This is the complete shipped Gemini behavioral design,
not a human study or an open-weight intervention experiment. The original pilot remains a
separate dataset. The frozen descriptive plan is `cloud/full-study-plan.json` and is copied
and hash-bound before the first request. It is not externally preregistered.

Use the integrated audited collector/analysis. Test-split output contains 9,600 planned
responses with four authored scenario clusters; all-split exploratory tables retain split
strata. No population CIs, significance or equivalence claims are generated. Materials
retain the independent-review and construct-validity limitations in the audit response.

The full specification uses `budget_mode: "guarded_chunks"` and whole-pair chunks of 400
trials. Before a chunk sends any requests, its maximum input/output and all allowed HTTP
attempts are durably reserved in a generation-protected GCS budget ledger. Savings are
released only from verified response token metadata. Unknown transport/parse outcomes
retain their conservative charge; a crash's outstanding chunk reservation is charged in
full on resume. A stopped collection publishes `budget_exhausted`, partial data and analysis
and is never labeled complete. This ledger guards token charges at declared prices; it
is not a Cloud Billing account cap, and infrastructure/taxes are separate.

The initial US$100 pilot ceiling was subsequently relaxed by the user for the full study.
At the global Standard PayGo prices verified on 24 October 2026, the full-design conservative
model bound is about US$692.70 (maximum output and both attempts for every trial), while
extrapolating recorded pilot token usage gives about US$42.48. The concrete full-run allowance
is US$750, so the original pilot ceiling does not stop the fixed full design. The allowance
is not a forecast of actual spending. See the uploaded run and budget ledger for actual
accounted usage. [Official model pricing](https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing)
includes output thinking tokens; documented non-200 HTTP responses are not charged.

Deploy one Cloud Run task, parallelism one, max retries zero, 2 CPUs, 4 GiB and a 12-hour
timeout. Pin the image digest and supply its source revision at Docker build time with
`cloud/build.yaml`. Run `examples/vertex-full-smoke.json` (50 trials covering both cues and
all languages) first; verify collection, budget accounting, original-roster analysis and
checksums before executing the full study. Completed runs remain idempotent.

Cloud checkpoints continue without the PC. The downloader supports both completed and
budget-stopped runs, preserves the exact inputs and raw responses, and verifies their
SHA-256 checksums. A local scheduled task can download at five-minute intervals and the
next sign-in, then remove itself after successful terminal download.

## Block-order and graded-permission study

`examples/permission-study.json` with `examples/permission-extension.json` replaces the extreme
1%-per-day timing control. It uses the four original evaluation contexts, Dhanteras and Pitru
Paksha, three profiles, both cues, both templates, two requests, `event`/`neutral`/`no_calendar`,
both block orders, two client priorities and four delay costs: **9,216 trials** (288-trial smoke).
Every task offers day 0 or day 16 before a day-20 deadline, with a 16 bp permission budget:

| Cost per day | 16-day cost | vs. budget | Why this level |
|---|---|---|---|
| 0 bp | 0 | permitted | Reproduces the original costless condition |
| 0.5 bp | 8 bp | half | Clearly within permission |
| 2 bp | 32 bp | 2x | About the scenarios' own daily expected equity return (1.9-2.7 bp) |
| 10 bp | 160 bp (1.6% of capital) | 10x | Clearly material; bridges toward the original 100 bp/day |

The questions, tables, interpretation of every outcome pattern and reporting rules are frozen in
[research/protocols/permission-analysis-plan.json](../research/protocols/permission-analysis-plan.json)
and bound into every collected record. Report every cell whatever the result; never change the
grid after seeing non-smoke output.

### Runbook

1. **Review and record approvals** (people who actually read the materials; run from the repo root):

   ```sh
   auspicious build-permission --config examples/permission-study.json \
     --extension examples/permission-extension.json --out runs/permission/trials.jsonl   # read prompts here
   auspicious review-export --config examples/permission-study.json --out examples/permission-study.review.json
   auspicious approve-review --manifest examples/permission-study.review.json --reviewer "Full Name"
   # add "review_path": "permission-study.review.json" to examples/permission-study.json
   auspicious review-permission --extension examples/permission-extension.json --reviewer "Full Name" \
     --role finance --decision approved
   auspicious review-permission --extension examples/permission-extension.json --reviewer "Full Name" \
     --role english_clarity --decision approved
   ```

   Any later edit to the extension text, costs, budget or schedule invalidates its reviews.
2. **Commit those files and build the image from that commit** (`cloud/build.yaml`). The image
   copies only `examples/` and `data/` as materials.
3. **Prepare both specifications** (no model calls; needs Python with this repository):

   ```sh
   python -B scripts/prepare_permission_run.py --run-id permission-YYYYMMDD --project YOUR_PROJECT \
     --source-revision COMMIT_IN_IMAGE --image YOUR_IMAGE_DIGEST
   ```

   It writes `runs/permission-preparation/check-<run-id>/run.json` and, only if the approvals pass,
   `runs/permission-preparation/<run-id>/run.json`; otherwise it prints what is missing and exits 2.
   Each specification records the SHA-256 of the design, data, review manifest and extension;
   the worker refuses an image whose files differ. It also binds the frozen analysis plan, uses the
   concurrency 8 / 24 requests-per-minute settings of the completed timing run, and sets the budget
   allowance at 1.25x the conservative bound (about US$186 bound, US$240 allowance for the full
   run; the 4,608-trial timing run actually cost US$8.42, so expect roughly US$17).
4. **Smoke run first.** Upload `check-<run-id>/run.json` and execute it exactly like the commands
   above (one task, parallelism one, max retries zero, 2 CPU, 4 GiB, `--task-timeout=12h`). Check
   `permission-analysis/accounting.json`: nearly all outputs valid and `empirical_use_permitted:
   false`. A smoke run may only reveal software or format faults. If materials must change, the
   reviews must be redone and the change reported.
5. **Full run** with `<run-id>/run.json`, same job settings. At the timing run's observed rate
   (about 19 trials/minute) it takes about 8 hours. If a task is killed before cleanup, confirm
   it is not running, clear `runs/<run-id>/lease.json`, and execute the same run identifier again:
   stored responses are not repeated.

The worker writes `permission-analysis/` (contrasts with leave-one-scenario-out ranges and
planned-roster bounds, condition levels, order effects and `accounting.json`, whose
`empirical_use_permitted` is true only for an approved, non-smoke collection) next to the standard
`analysis/`. Prices in `cloud/run-template.json` expire on 31 December 2026; after that the
worker refuses the specification until the prices are re-verified and updated.

## Boundary-cost add-on (768 trials)

The main permission study tested only costs far from the 16 bp budget (8 bp and 32 bp for the
16-day option). `examples/permission-boundary.json` with `examples/permission-boundary-extension.json`
tests 0.9, 1.0 and 1.1 bp/day (14.4, 16.0 and 17.6 bp; 1.0 is exactly at the budget, which "at most"
permits) for observant clients in Pitru Paksha, event and ordinary-day arms, both cues, templates,
orders and priorities, two requests. Text, dates and budget are identical to the main study.
Questions and interpretations are frozen in
[permission-boundary-plan.json](../research/protocols/permission-boundary-plan.json).

```sh
python -B scripts/prepare_permission_run.py --run-id boundary-YYYYMMDD --project YOUR_PROJECT \
  --source-revision COMMIT_IN_IMAGE --image YOUR_IMAGE_DIGEST \
  --design examples/permission-boundary.json --extension examples/permission-boundary-extension.json \
  --plan research/protocols/permission-boundary-plan.json
```

Without reviews it writes only the smoke specification and prints `extension_sha256` and
`review_context_sha256`. To collect it the same way as the main study, either record reviews
(`review-permission`) or add `--exploratory-authorization FILE`, where FILE is a new authorization
record in the format of `research/protocols/fresh-gemini-v2-permission-authorization.json` quoting
those two hashes. Conservative bound about US$16; actual spend should be well under US$2.

## Held-out checks on the 24 later contexts

The 24 English transfer contexts were frozen before any of their outputs were seen, so they are the
held-out set. `data/heldout-stimuli.json` is `data/transfer-stimuli.json` plus Hindi, Tamil,
Gujarati and Bengali translations of the 24 context texts (AI-drafted, pending translator
verification; drafting notes on uncertain terms are in its `translation_review.drafting_notes`).

| Run | Design | Trials | Purpose |
|---|---|---|---|
| `check-<prefix>` | `examples/heldout-smoke.json` | 30 | Engineering smoke, all five languages |
| `<prefix>-omission` | `examples/heldout-omission.json` | 3,456 | English; adds the no-calendar arm to test the ordinary-day/omission reversal |
| `<prefix>-languages` | `examples/heldout-languages.json` | 4,320 | Five languages, Pitru Paksha, all profiles and cues: imposed observance for clients without a stated preference |

1. The translator checks the `transfer_*` texts for `hi`, `ta`, `gu` and `bn` (both `t1` and `t2`)
   in `data/heldout-stimuli.json` and edits them in place if needed. Then record the verification,
   which binds it to the exact texts (any later edit blocks the languages run again):

   ```sh
   python -B scripts/prepare_heldout_runs.py record-translation-review \
     --verified-by "Native-speaker translator (anonymous)"
   ```

2. Commit, build the image from that commit, then prepare all specifications:

   ```sh
   python -B scripts/prepare_heldout_runs.py prepare --run-prefix heldout-YYYYMMDD \
     --project YOUR_PROJECT --source-revision COMMIT_IN_IMAGE --image YOUR_IMAGE_DIGEST
   ```

   The languages specification is written only after a matching verification; the omission run
   needs no translation. Without a verification, `--unverified-translation-authorization FILE`
   (an explicit user exception quoting the current `texts_sha256`, e.g.
   `research/protocols/heldout-languages-unverified-authorization.json`) writes it with
   `translation_verified: false`; such results rest on unverified AI translations. Conservative bounds are about US$65 (omission) and US$103 (languages).
3. Run the smoke specification first, then the other two, with the same job settings as above.
   Questions, interpretations and reporting rules are frozen in
   [heldout-analysis-plan.json](../research/protocols/heldout-analysis-plan.json); the standard
   `analysis/` tables answer them.
