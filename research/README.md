# MAHURAT computational research campaign

This branch (`research/validation-and-paper`) records the user's computational
study, local evidence checkpoints, analyses and eventual LaTeX manuscript.
The deployed 28,800-trial study stays on its original immutable image and plan.

The initial results justify investigation, particularly the stated-observance
interaction with avoidance-occasion implementation timing. They do not establish
belief, irrationality, a population cultural effect or general investment quality.

## Fixed follow-up studies

1. Finish the original 28,800-trial collection without outcome-dependent changes.
2. Repeat the same focused test corpus with three sampling replicates on three
   Flash-family models: Gemini 3.8 Flash, 3.5 Flash and 3.5 Flash-Lite.
3. Cross timing cost and client priority in a new English-language factorial
   experiment. Measure whether costly or explicitly unauthorized postponement
   persists; this is a rule-compliance experiment, not a belief identification test.
4. Evaluate a prospectively selected 200-item public FinQA subset on each model
   using executable arithmetic programs, without providing reference answers.
5. Audit completion, invalidity, task matching, numeric scoring and scenario/seed
   robustness before writing the detailed paper. Report all outcomes, including nulls.

The initial follow-up plan has 13,848 trial identities: 3 × 2,880 seed/model trials,
4,608 timing-control trials, and 3 × 200 FinQA trials. A separately frozen
prospective extension (`protocols/transfer-plan.json`) adds 24 new AI-authored
English contexts and 2,304 trials, bringing follow-ups to **16,152**. The original
running designs and their protocol bytes remain unchanged. Separate small transport
smoke tests are marked as engineering checks and excluded from reported datasets.
No human participant study is in scope; the user selected computational research.

## Local Git and raw data

Each milestone is a local commit. Compact summaries, figures, exact protocols,
dataset hashes and compressed raw outputs are tracked under `research/`.
Large live SQLite journals and their working JSONL copies remain in the original
ignored `results/` tree and private GCS, with their location and hashes recorded.
Completed raw exports are archived as gzip in Git. No remote publication is assumed
from the user's request to keep progressing in local Git.

## Writing gate

Do not write or label a manuscript as the final results paper until every planned
run is terminal, every expected trial is accounted for, all scoring checks pass,
and the actual analyses are frozen. A paper can honestly be a completed
computational study while retaining limitations about authorship, translations,
scenario coverage, hosted model aliases and lack of human comparison.
The quality-rating report must use the evidence rubric, not acceptance odds.

The manuscript stays **anonymous**, as explicitly requested by the user for review.
The transfer set broadens context coverage; its single AI author and absence of
independent review/random situation sampling do not justify population inference.

This branch starts from collector revision `231e0cc`. Follow-up collection uses
its own pinned source/image and never resumes old data with changed software.
