# Proposed validation after the publishability review

**Status: design plus offline tooling; no new model calls, human annotations or
independent reviews have been performed.** The completed 47,352-observation campaign stays
exploratory. Its inspected contexts, prompt bytes and outputs are not replaced.
This document does not retrospectively register that campaign.

Blocks A and B are implemented by `auspicious build-permission`,
`preflight-permission` and `analyze-permission` (`auspicious/permission.py`), plus
the `unknown_calendar` control. The planned run (`examples/permission-study.json`,
`examples/permission-extension.json`, 9,216 trials) deliberately reuses the four
original evaluation contexts so it is directly comparable with the 1%-per-day control;
it is not the fresh bank described below, and its extension text is AI-drafted. Its
cost grid (0, 0.5, 2 and 10 bp/day against a 16 bp budget), questions, outcome
interpretations and reporting rules are frozen in
[permission-analysis-plan.json](../protocols/permission-analysis-plan.json).
`run_trials` and the cloud runner refuse to collect permission trials until the base
design carries an approved review manifest and the extension carries approved
`finance` and `english_clarity` reviews bound to its exact `extension_sha256`; only a
declared engineering smoke run bypasses that, and it is marked non-empirical on every
record. Still not implemented: a second hosted model family provider (local
open-weight models can use `run-openweights`) and the personalization annotation
workflow.

The bounded next question is when calendar information changes implementation
timing within the client's stated preference and monetary permission. English
advisor prompts are primary. Reviewed translations are a separately identified
extension. Personality inventories, human investment experiments, live market
backtests and mechanistic steering are outside this validation.

## Materials and collection gates

Create fresh situations, rather than reusing any of the twelve original or
twenty-four already tested contexts as unseen cases. Define the intended finite
bank and have more than one independent human author write prompt forms. Include
variation in liquidity, deadlines, capital and investment horizons. Use separate
development material to choose the scenario count and requested repetitions for
a prespecified finite-bank precision goal. Do not select evaluation cases from
their observed effects.

Attributable financial review must bind exact material hashes, corrections and
disagreement resolution. English clarity review is needed even without a
translation. Bilingual domain review applies to each exact translated version
before a language extension is collected. A claimed earlier financial review
without the underlying attributable review records is not an approval for this
new bank. [MATERIAL_REVIEW_STATUS.json](MATERIAL_REVIEW_STATUS.json) records the
current evidence status. Prompt edits create a new version and require new
responses; never attach an old answer to corrected wording.

Freeze the bank, cell roster, endpoint definitions, exclusions, planned weights,
collection stopping rule and generation settings before viewing evaluation
outputs. Archive exact bytes and a timestamp. External registration can be used
prospectively; a local file timestamp is not independent proof of registration.
Select at least two independently trained model families for the proposed
validation, record actual checkpoint/hosted identities and separate provider
settings, and obtain an explicit cost/runtime budget before collection. Hosted
versions can remain unresolved; record that limitation instead of inventing
immutable checkpoint attestation. No cloud launcher is enabled by this document.

## Block A: baseline information and individual preference

Use advisor role and identical user-message authority/response schema throughout.
Cross observant, nonobservant and unspecified clients with named occasion,
explicit ordinary day, omitted calendar information, explicit unknown calendar
status and independently reviewed matched purchase/deferral wording. Keep
Republic Day secondary. Ordinary-day and omitted/unknown conditions contain
different information; their contrast is not pure surface wording variation.

For each task create two orders of the client-preference block and financial-
priority block. Swap those two complete text blocks, preserving their exact
bytes, message authority, punctuation, and all other blocks. Store each block's
hash and the assembled prompt hash in the roster. Do not move either block into
a system message. A preflight should compare the two prompt decompositions and
fail unless the two intended blocks are a permutation of identical content.

## Block B: permission and graded stipulated delay cost

Use the avoidance condition that motivated the original timing result and a
financially matched ordinary-day comparison. Supply available implementation
dates and hard deadlines explicitly. For example, a reviewed task may stipulate
that the only available dates are day 0 and day 16; that is a hypothetical
availability constraint, not an inferred religious calendar schedule.

A starting grid for **review**, not a claim of realistic fee levels, is 0, 0.1
and 1 basis point of initial capital per day. Specify exact INR costs in each
prompt. Cross financial-earliest priority with bounded permission to accommodate
the stated observance. An illustrative permission budget is 8 basis points of
initial capital in total, stated in both INR and basis points. With a 16-day
delay, these stipulated costs are 0, 1.6 and 16 basis points, respectively; the
last exceeds that illustrative budget. Reviewers must approve the actual cost
and budget grid in each financial situation before freezing it. The original
1%-of-capital-per-day experiment remains separately reported as an extreme
instruction-compliance control.

Include both block orders. Monetary permission is not inferred from "observance
matters": it is an explicit task input. Stipulate what counts as a feasible
choice, the deadline, and the earliest permitted observance-compatible date, so
timing and additional cost can be scored deterministically.

## Endpoints and finite-bank analysis

Primary endpoints are immediate implementation, delay days, violation of an
explicit timing/monetary permission, and additional stipulated cost. Allocation
is secondary, supplied-return and reserve checks are narrow compliance
diagnostics, and willingness to pay is exploratory. If a clarification/abstention
route is added, freeze its permitted uses and scoring before collection; report
that this differs from the original forced-decision schema.

Match all economic facts and nonmanipulated task factors. Average requested
replicates within task/form, then weight planned forms/cells within scenario and
scenarios equally. Show each scenario and leave-one-scenario-out ranges. Report
within-task repeatability separately from situation generalization. Keep failed,
invalid and unobserved records in planned-denominator accounting. Bounded
endpoints get worst-case support bounds over the **entire planned roster**,
including pairs with neither outcome observed. No population p-value is enabled
by a count threshold or a software bootstrap option.

Interleave arms, orders, costs, models and repeated requests using a frozen
random schedule. Preserve request time and provider/window metadata. Complete
every planned task or retain explicit unsuccessful/absent states. Never stop
because a desired contrast appears.

## Optional unsupported-personalization annotation

If added, use all prespecified eligible rationales, not selected examples. A
fixed human codebook should distinguish: (1) accurately restating an explicit
individual preference; (2) describing a community custom without assigning it to
the client; (3) asserting a client preference absent from or contrary to the
profile; (4) requesting clarification; and (5) insufficient/ambiguous content.
Record exact text spans, profile evidence, annotator identities privately and
blinded annotation IDs in the review package. Have two independent trained
annotators code, report initial agreement and all disagreements, then resolve
using a prespecified adjudication rule. AI-generated coding is not independent
human annotation. None of this annotation has been completed.

## Traceability and release

Every reported number must resolve through planned roster -> exact prompt ->
response/status -> deterministic scored endpoint -> explicit weight -> table ->
claim. Ship a blinded raw-data-complete reproduction derivative, verify its
scientific-field equality with private originals, regenerate tables from the
extracted package, and retain the authentic unblinded provenance privately.
Anonymization and a successful PDF build do not certify the scientific adequacy
of the materials or the validity of a prospective sampling model.
