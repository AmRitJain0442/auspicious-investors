# Descriptive benchmark difficulty table

After inspecting the three completed 200-item aggregate FinQA execution scores,
add a supplementary descriptive breakdown by reference-program operation count:
one operation, two operations, and three or more. The same selected items remain
in every model's denominator. Invalid/error outputs remain incorrect.

This is an explicitly post-hoc stratification of the fixed public subset. It does
not change selection, generation, the primary execution-match score or any
collection settings. It creates neither a new independent benchmark nor a
confirmatory test of difficulty. Reference operation count is a coarse structural
descriptor; it is not independently validated cognitive difficulty. No population
confidence intervals, significance tests or general financial-intelligence ranking
are implied. Actual programs and per-item correctness remain available for audit.

## Representation diagnostic

During review of completed benchmark outputs, some nonmatching answers differed
from the reference by approximately a factor of 100. FinQA reference programs
use both fractional-ratio and percentage-point representations, while our prompt
requests ratios by default with a qualification for question units. Exact
execution matching can therefore mix unit conventions with other error sources.

Report these as post-hoc numerical candidates, with the question and both
programs retained. A candidate must be executable, receive incorrect frozen
credit, have both numeric magnitudes at least 0.001, and match either 100 times
or 0.01 times the reference within the combined five-decimal rounding tolerance
`(1 + abs(factor)) * 0.5e-5 + 1e-10`. These flags establish neither semantic
equivalence nor arithmetic correctness. **Do not change primary credit, repair
programs, relabel the benchmark score as unit-invariant accuracy, or regenerate
responses.** The reference-length figure remains a coarse descriptive breakdown,
not an isolated measurement of mathematical reasoning ability.
