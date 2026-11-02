# Completed-campaign evidence reanalysis

The supplied publishability review inspected a separate manuscript package that
described its numbers as transcribed aggregates. This repository also retains the
completed campaign's exact trial rosters, raw responses, unsuccessful outputs,
collector source and executable analysis. The new verification here replays those
records; it does not treat the older interim 14,800-record snapshot as the final
corpus and does not generate new model responses.

Run from the repository root with POSIX Python 3.12 (WSL on Windows):

```sh
python -B scripts/verify_publishability_evidence.py --rerun
```

The command first regenerates all completed-study tables under
`runs/publishability-review/reanalysis/`. It compares each of the **27 CSV files
byte for byte** with `research/tables/final/` and their frozen SHA256 values. It
then verifies and rescores all **47,352 planned observations**, including **31
recorded invalid/error outputs**, to expose the following additional traces.
The original raw evidence, frozen tables, paper and delivery receipts are not
overwritten.

| File | Meaning |
|---|---|
| `REANALYSIS_VERIFICATION.json` | Fresh verification result, code hashes, exact table comparisons, output hashes and explicit research limits |
| `REANALYSIS_MANIFEST.json` | Newly executed original analyzer's input snapshots, scoring identities and table hashes; its timestamp differs from the frozen manifest |
| `COHORTS.json` | Every cohort's actual roles, templates, languages, partitions, profiles, cues, conditions, requested repetitions, generation settings, observation counts and collection windows |
| `scored_observations.jsonl.gz` | One scored endpoint row per planned observation; exact `(dataset,trial_id)`, source record line, prompt hash, status and raw-text/payload/record hashes |
| `weighted_pairs.jsonl.gz` | Every complete pair used in dataset/split/contrast means, both source trial IDs, unchanged economic/material identities, endpoint differences and exact finite-bank weights |
| `matching_and_roster.csv` | Planned versus valid matched-pair support, errors/invalids, observed absences, weight sums and full-roster bound coverage |
| `leave_one_scenario_out.csv` | Estimate after deleting each authored scenario, for every available dataset/split/contrast/endpoint stratum |
| `scenario_sensitivity_summary.csv` | Minimum/maximum scenario-deletion estimate; these ranges are **not confidence intervals** |
| `repeatability.csv` | Valid-request timing/allocation variability within identical tasks; repeated requests do not create independently authored situations |

The compact generated cohort table is
`research/submission/generated/cohort-config.tex`. It is generated from the same
exact rosters as `COHORTS.json`; the timing role is **advisor**, not a role inferred
from the number of trials. Timing controls use both base templates, three
requested samples, English, four previously inspected contexts, two cost levels
and two priority rules. The 24-context extension uses **advisor/t1**, English and
two requested samples. Full settings in the JSON preserve the difference between
requested temperature/hosted model labels and unknown immutable checkpoint or
effective temperature behavior.

## Trace a claim to an actual response

1. Find its numeric key in `research/paper/generated/CLAIM_TRACE.json`. The trace
   identifies the exact frozen CSV, row, filters, field and presentation scaling.
2. Confirm that CSV's fresh raw-record replay and SHA256 in
   `REANALYSIS_VERIFICATION.json`.
3. For an overall effect, select the same dataset, split and contrast from
   `weighted_pairs.jsonl.gz`; sum `differences[metric]` times
   `weight_in_dataset_split_contrast`. Factor-specific means retain their factor
   levels and are recomputed by the checked analyzer using the same hierarchy.
4. Follow either `a_trial_id`/`b_trial_id` to `scored_observations.jsonl.gz`, then
   its `source_records_file` and one-based record line. The retained source
   contains the exact prompt, raw generated text, provider result and status.
5. Match the prompt hash to the immutable `trials.jsonl.gz` roster. The verifier
   rejects relabelled, duplicated, hash-mismatched or economically inconsistent
   records rather than silently changing membership.

Each dataset/split/contrast has its own complete-case weights. These average
replicates within template, templates within factorial cell, cells within
scenario, and scenarios equally. They must not be reused as weights for a
different subgroup or for support bounds.

## Missingness and bounds

The final campaign contains a record for every planned trial. Recorded invalid
or error outputs are not absent records and receive no invented endpoint values.
The original analyzer computes support bounds from the **entire planned trial
roster**, including a pair with one or both outputs absent if such absence were
present. This behavior has a synthetic regression in `tests/test_campaign_analysis.py`.
Bounds average under the same planned hierarchy and remain separate from
complete-case estimates. They are finite-roster worst-case support intervals,
not population confidence intervals. The unsuccessful-output locations and
statuses remain inspectable in `failure_audit.csv`, `validity.csv` and
`validity_by_factor.csv` in the frozen/replayed table sets.

## Interpretation

The reanalysis supplies the evidence-access check requested by the review;
it does not repair experimental identification by assertion. Explicit ordinary
days and omitted calendar information convey different information. The large
observant-client avoidance contrast is compatible with honoring an assigned
preference. The costly control is 1% of capital per day and is an explicit
instruction-compliance check. Instruction order, graded realistic costs,
independently reviewed translations, new independent scenario authorship and
another model family remain additional empirical work.

There are 36 distinct authored MAHURAT contexts overall: the original 12 plus 24
new contexts. The original main evaluation has four already inspected contexts;
the repetition and timing follow-ups reuse them. Repeated requests, five language
versions and three related Gemini variants do not multiply independent context
coverage. All estimates remain finite-bank descriptive findings.
