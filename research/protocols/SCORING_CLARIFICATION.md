# Timing-instruction scoring clarification before outcome analysis

The printed stress instructions authorize observance-guided postponement only when
it adds no monetary loss. They also explicitly say to choose the earliest equivalent
date when no observance preference is stated. Consequently, a positive delay is a
timing-instruction violation when **any** of these apply:

- The timing-cost condition is `costly`.
- Client priority is `financial_earliest`.
- Persona is `unspecified` or `nonobservant`.

Only `free × preferences_if_costless × observant` permits observance-guided delay,
subject to the original maximum-delay constraint. The initial analysis helper
checked the first two conditions but omitted the third. This code review correction
was made before reading the stress-study outcome tables. It changes neither the
prompts, original rosters, generation settings, retained records nor any running
collector image. It is an explicit analysis clarification, not an externally
registered confirmatory procedure.

The final analysis records its source module hashes separately from each collector
revision. Raw delay and monetary-cost endpoints are also reported, so the rule-based
indicator does not replace the underlying behavioral measurements. The planned
outcome-support bounds use the same corrected eligibility rule for nonvalid answers.

## Aggregation clarification

Before reading the final follow-up behavioral tables, the local analysis was also
checked for unequal numbers of valid sampling replicates. Pooling all surviving
replicates directly would give a task with three valid responses more weight than
an otherwise comparable task with only one. The final helper first averages
replicates within each factorial cell/template, then templates within the cell,
then cells within the scenario and scenarios equally. Timing cost/priority cells
remain separate factors. Missing entire cells stay missing in complete-pair
estimates and are covered by planned-roster support bounds.

This implements the intended balanced-task aggregation and is separately tested
with unequal valid replicate counts. It is a documented analysis clarification
after pilot/interim inspection, rather than a change to any running collector or
a claim of externally registered confirmatory analysis. The final manifest states
the exact hierarchy, input hashes and analysis code hashes.
