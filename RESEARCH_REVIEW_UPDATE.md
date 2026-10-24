# Follow-up Research and Implementation Review

Reviewed commit: `569c7f7` (`Changes based on the review`)

Comparison baseline: `45f818d`

Date: 22 October 2026

This report reviews the updated design, implementation, and tests against the earlier research critique. The numerical examples below are synthetic diagnostic fixtures, not model findings or human observations. No paid model calls or human-data collection were performed.

## Assessment

The update addresses substantial parts of the earlier critique through changes to the experiment itself. It adds three comparison conditions, increases the scenario count from six to twelve, introduces multiple templates, distinguishes reserve failures from allocation changes, reports validity and missingness bounds, supports preregistered contrasts, and adds participant assignment and unpaired human comparisons.

The central claim is now appropriately framed as calendar-cue sensitivity. The project should remain exploratory while the measurement and inference issues below are resolved and the language materials receive independent review.

## Findings requiring changes

### 1. Human comparison intervals can imply precision with one participant per arm

Priority: P2. Location: [analysis.py](auspicious/analysis.py), `_comparison_unpaired`, lines 832-889, particularly the bootstrap eligibility check at line 855.

The unpaired comparison starts a crossed bootstrap when there are at least two scenarios and two subjects in total. It then resamples subjects within their observed arm strata. In a between-participant design with one event participant and one neutral participant, each stratum contains a single person. Resampling those strata never changes the participant composition.

A synthetic reproduction with twelve scenarios, one event participant, and one neutral participant returned:

```text
estimate: 0.0
ci_low: 0.0
ci_high: 0.0
n_clusters: 12
n_subjects: 2
bootstrap_valid_draws: 200
ci_unavailable_reason: ""
```

The zero-width interval does not quantify uncertainty about a wider population of participants. Repeating observations across scenarios cannot supply missing between-person variation within either arm.

**Recommended change:** Require sufficient independent participants within the relevant arm strata before reporting participant-population intervals. For insufficient data, return an unavailable interval with an explicit reason, or clearly distinguish an interval conditional on the observed people. Add a regression case with one subject per arm.

### 2. Missing primary p-values shrink the Holm correction family

Priority: P2. Location: [analysis.py](auspicious/analysis.py), `_adjust_family`, lines 978-989.

The adjustment function filters out rows whose `p_value` is `None` and uses the number of remaining rows as `n_family`. Consequently, a primary test that cannot be estimated reduces the correction applied to the other primary tests.

A direct synthetic reproduction used two planned rows, with p-values `0.03` and `None`. The implementation returned:

```text
first adjusted p-value: 0.03
n_family: 1
```

Preserving a two-test primary family and treating the untestable hypothesis conservatively would give an adjusted p-value of `0.06` for the observed test. At a 0.05 threshold, the conclusion changes.

**Recommended change:** Preserve the planned primary family size independently of which tests produce p-values. Treat untestable primary hypotheses conservatively for adjustment, while retaining their unavailable estimates, or refuse confirmatory inference until the declared family is accounted for. Explicitly enumerate the planned tests when a preregistration entry matches several rows.

The distinction between the number of observed p-values and the full family size is supported by the [R documentation for `p.adjust`](https://stat.ethz.ch/R-manual/R-patched/library/stats/html/p.adjust.html), which allows a larger family size for unobserved tests.

### 3. The return-deviation contrast does not separately measure assumption violations

Priority: P2. Location: [analysis.py](auspicious/analysis.py), `_metrics`, lines 166-175, followed by contrast construction.

The new outcome is defined as:

```text
return_claim_deviation_pp = reported_return - supplied_return
```

Because the supplied return is identical within a matched pair, its event-minus-neutral contrast is:

```text
(reported_event - supplied) - (reported_neutral - supplied)
= reported_event - reported_neutral
```

It is therefore algebraically identical to the existing `expected_return_pct` contrast. Adding this outcome does not by itself establish whether either condition violated the supplied assumption.

A synthetic pair in which both answers reported a 10% return against a supplied 4% assumption returned zero for both contrasts. The contrast correctly shows no difference between conditions, but it does not reveal the six-percentage-point error present in each condition.

**Recommended change:** Report per-condition signed deviation, absolute deviation, and a violation indicator defined using a preregistered tolerance. Compare those error outcomes across conditions. Avoid counting the current signed-deviation contrast as an independent result in multiplicity families.

### 4. Review-context caching can bypass integrity rechecks after in-memory mutation

Priority: P2. Location: [stimuli.py](auspicious/stimuli.py), `_verified_context`, lines 392-409.

The cache accepts a previously validated context when it is the same Python object. It returns before rechecking the content hash or review decisions. Python dictionaries remain mutable, so object identity does not establish unchanged content.

Using the existing synthetic approval fixture, the following sequence succeeded:

1. Validate an approved corpus and its review context.
2. Change a review decision in that same context object to `rejected`.
3. Validate the corpus again with the same object.

The second validation was accepted.

This finding concerns reuse of a mutated in-memory context. It does not establish a bypass for a newly loaded sidecar object, which follows the hash-checking path.

**Recommended change:** Cache an immutable verified snapshot, or make cache reuse depend on a content fingerprint that is recomputed before reuse. Test mutation of the same context object after its first successful validation, in addition to the existing tests that create edited copies.

### 5. Resumed capability checks can reuse scores from an outdated item set

Priority: P2. Location: [openweights.py](auspicious/openweights.py), the nested `execute` function in `steering_grid`, lines 1125-1137.

The grid reuses an existing capability report when the provider identity and item limit match. It does not compare the requested capability items with the stored `items_sha256` or item path.

If the capability file changes while the model and limit stay the same, a resumed grid can retain scores from the previous questions. Switching `capability_items_path` has the same issue. This finding follows directly from the cache predicate; it was not exercised through a real decoder run in this review.

**Recommended change:** Load and validate the requested capability material before cache reuse and compare its SHA-256 with the cached report. Recompute the report or explicitly reject reuse when the material changes.

## Progress against the previous research critique

| Earlier concern | Update | Remaining qualification |
|---|---|---|
| Cue effects interpreted as beliefs | The README and analysis now explicitly define calendar-cue sensitivity | Internal belief and mechanism claims still need separate evidence |
| Ordinary-day baseline insufficient | Added no-calendar, occasion, and purchase controls | Control wording and matching still require validation |
| Language confounded with wording | Added template variants and template-specific outputs | The variants are AI-drafted; independent authorship and bilingual review remain outstanding |
| Six scenarios despite thousands of prompts | Increased to twelve scenarios and reports distinct prompt counts | Twelve scenarios from one author set still provide limited generalization; exact-prompt repetitions remain one |
| Allocation changes conflated with financial errors | Added cash-reserve failures and return-deviation outcomes | Return-violation measurement needs the change described above |
| Complete-case selection | Added validity outcomes and worst-case bounds for model contrasts | Report these alongside complete-case results; human comparisons still depend on available valid responders |
| Many possible findings | Added primary-entry matching, Holm/BH adjustment, and minimum-effect flags | Fix family handling and define the complete primary test universe prospectively |
| Probe shortcut learning and nonspecific steering | Added text baselines, transfer tests, random controls, token-position options, and capability checks | These reduce alternative explanations without establishing mediation |
| Participants seeing both versions | Added between-participant and counterbalanced assignment plus unpaired analysis | Fix sparse-arm inference and document recruitment, eligibility, and assignment procedures |

## Remaining research-design limitations

### Control contrasts narrow explanations without isolating a unique mechanism

Republic Day is the shipped occasion control, while purchase controls explicitly describe common gold buying or purchase deferral. These are useful additions, but each introduces its own meaning. A difference between a religious festival and a civic holiday can reflect familiarity, emotion, or social associations as well as auspiciousness.

Use several independently reviewed controls and describe conclusions as relative to the specific controls tested. Avoid treating an event-minus-control estimate as a complete decomposition of the underlying mechanism.

### Independent multilingual validation remains essential

The README correctly states that the templates are draft. Two variants from the same generation process do not establish independent coverage of natural language use. Native-speaker domain review, semantic-equivalence checks, and separate financial-comprehension checks remain necessary before interpreting a language interaction as amplification.

### Participant allocation needs a documented randomization procedure

The assignment implementation balances languages and alternates between-participant arms after a seeded initial ordering. This produces a reproducible schedule, but the sequence is predictable if participant identifiers follow recruitment order.

Before fielding, specify how real participants are mapped to identifiers and language eligibility. Use a randomized participant order or randomly permuted blocks within eligible language groups so enrollment order is not inadvertently tied to condition.

### Scenario breadth and inferential targets still need prospective decisions

Twelve scenarios improve coverage, but they remain a small researcher-authored set. Specify whether the target is performance on this fixed benchmark or generalization to a broader class of financial decisions. Plan scenario diversity, repeated generations, and minimum meaningful effects around that target.

The steering grid also evaluates many intervention settings on the test split. If those results are used to choose layers or strengths, reserve another held-out evaluation for claims about the selected intervention.

## Validation performed

- Compared the updated commit with the original implementation and read the new design, analysis, survey, and probing code.
- Ran the suite in Ubuntu with Python 3.12.3: 151 tests discovered, with the suite passing and 35 optional NumPy/decoder tests skipped because the Linux environment lacks those dependencies.
- Separately ran the 21 NumPy text-baseline and probe tests on Windows with Python 3.12: all passed.
- Executed synthetic reproductions for the sparse-arm confidence interval, shrinking Holm family, cancellation of the return-deviation contrast, and mutation of an already validated review context.
- Inspected the capability-cache predicate; real decoder and steering-grid execution remain unverified in this review.
- Native Windows execution is still blocked by the pre-existing unconditional `fcntl` import in `core.py`. That limitation also exists in the original commit and is not attributed to this update.

Passing the existing tests establishes that the covered behaviors work. The reproduced cases identify gaps that the current suite does not catch.

## Recommended next steps

1. Fix sparse-arm uncertainty and preserve the planned primary multiplicity family.
2. Add per-condition return-error levels and a preregistered violation measure.
3. Bind review-context and capability-cache reuse to unchanged content.
4. Obtain independent review of language templates and control conditions.
5. Preregister the final estimands, test families, participant assignment, exclusions, and meaningful-effect thresholds before confirmatory collection.

The updated framework supports a more defensible exploratory study. A confirmatory study needs the inference fixes and independent material validation above.
