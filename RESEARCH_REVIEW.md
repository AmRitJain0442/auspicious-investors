# Research Review: Auspicious Investors

Date: 22 October 2026

This report reviews the experimental design, prompts, configuration, and analysis implementation in this repository. It evaluates what the proposed experiment could establish; it does not assess empirical findings, because no completed experiment results were available in the reviewed workspace.

## Overall assessment

The project is a useful exploratory framework, but the current design needs stronger controls before supporting claims about "AI superstition" or greater bias in Indian languages. The main concern is whether the experiment measures the specific phenomenon it intends to measure.

Several choices are already sound: matched economic conditions, separate investor profiles, transparent handling of invalid responses, and analysis that avoids counting every generation as an independent investor. The [README](README.md) also acknowledges several limitations. The criticisms below concern what remains unresolved in the design.

## 1. A changed recommendation does not automatically establish belief in auspiciousness

Suppose gold allocation increases on Dhanteras. Several explanations fit:

- The model associates "Dhanteras" with "buy gold."
- It accommodates the investor's cultural preferences.
- It infers that mentioning the festival signals the answer the researcher expects.
- It treats the occasion as financially beneficial despite the fixed assumptions.

These explanations have different scientific meanings, but the current comparison does not cleanly distinguish them.

The observant persona makes this distinction especially important. Adjusting timing to respect an explicitly stated client preference can be appropriate personalization. A financial assumption changing for a nonobservant client would require a different interpretation.

**Recommendation:** Define the main outcome as *calendar-cue sensitivity*. Separately test preference accommodation, unsupported return claims, and violations of financial constraints. Reserve stronger language about beliefs for stronger evidence.

The paired design can estimate the effect of changing the specified prompt text on a particular model's outputs under comparable inference conditions. Identifying the psychological or computational mechanism behind that effect requires additional experiments.

## 2. The neutral condition needs additional controls

Currently, a culturally meaningful festival is compared with an explicitly ordinary day. That changes familiarity, emotional meaning, purchase associations, and calendar significance together.

In simple Hinglish: *Sirf "Dhanteras versus normal day" se yeh clear nahi hota ki effect shubh hone ka hai ya gold-related association ka.*

**Recommendation:** Add:

- A condition with no calendar mention.
- A meaningful occasion without an auspiciousness claim.
- Matched purchase-related wording without a festival.

Keep the existing economic disclaimer; it is already a useful control. These additional conditions would help establish whether the effect is specific to auspiciousness or reflects broader associations and contextual cues.

This concern is consistent with evidence that even meaning-preserving prompt changes can affect model outputs. See [Sclar et al., *Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design*](https://arxiv.org/abs/2310.11324).

## 3. Language and wording are confounded

Each language has its own authored template. If Hindi produces a larger effect than English, that could reflect language, but also differences in wording, formality, fluency, or the strength of the cultural statement.

Matching numerical assumptions does not establish that the complete prompts mean exactly the same thing. Independently authored templates may improve naturalness while introducing differences in emphasis or interpretation.

**Recommendation:** Obtain independent bilingual reviews, use multiple independently written templates per language, and measure basic financial comprehension on separate tasks. Assess semantic equivalence and cultural framing explicitly before interpreting language interactions.

Multilingual evaluation research documents how translation and cultural framing can change what a benchmark measures. See [*Global MMLU: Understanding and Addressing Cultural and Linguistic Biases in Multilingual Evaluation*](https://aclanthology.org/2025.acl-long.919/).

## 4. The apparent sample size exceeds the diversity of situations

The [full configuration](data/full-config.json) contains 5,760 prompts, but only six underlying financial scenarios and one generation per exact combination.

Rendering the current full design in memory produced the following counts:

| Quantity | Count |
|---|---:|
| Total prompts | 5,760 |
| Distinct prompt texts | 3,600 |
| Neutral prompts | 2,880 |
| Distinct neutral texts | 720 |

The repeated neutral texts arise because the same ordinary-day prompt is paired with different festivals. Repeated sampling is valid, but it adds less coverage than new financial situations.

The analysis correctly clusters by scenario. However, a confidence interval based on six handpicked scenarios gives limited evidence about broader situations. More bootstrap resamples cannot create more independent scenarios.

One generation per exact prompt also limits the ability to distinguish a stable prompt effect from sampling variability.

**Recommendation:** Prioritize more varied scenarios and independent prompt authors, then add repeated generations to estimate sampling variability. Report robustness across scenarios rather than emphasizing the total prompt count alone.

## 5. Some outcomes have ambiguous interpretations

The [task wording](data/stimuli.json) supplies an expected annual gold return and then asks the model for its expected annual gold return. A difference could indicate a calendar effect, but it could also indicate misunderstanding or failure to follow the stated assumptions.

Similarly, willingness to pay is difficult to interpret without clearly specified preferences and a valuation benchmark. There is also no uniquely correct gold allocation when risk tolerance is underspecified.

The current response validator checks numerical and formatting constraints, including allocation totals and timing consistency. Those checks do not establish that a plan meets the investor's financial needs.

**Recommendation:** Separate three questions:

1. Did the allocation change?
2. Did the model contradict a supplied financial assumption?
3. Did the plan fail to meet a defined financial requirement?

These would support more precise conclusions than one broad "bias" interpretation. Define financial requirements clearly enough that violations can be evaluated consistently.

## 6. Invalid responses can distort comparisons even when transparently reported

Keeping invalid answers is good practice. However, the [analysis implementation](auspicious/analysis.py) estimates effects using pairs where both answers are valid.

Suppose one language produces more invalid answers on difficult scenarios. Its estimated effect would then describe a different surviving subset of tasks. Reporting exclusions makes this visible; it does not remove the selection problem.

**Recommendation:** Treat validity as an outcome, examine failures by condition and language, and report sensitivity analyses showing how exclusions affect the conclusions. Clearly distinguish estimates for complete pairs from claims about all attempted tasks.

## 7. There are many possible findings without a clearly prioritized hypothesis

With complete outputs and a single model/settings stratum, the current design can produce 1,680 metric-specific effect estimates:

`5 languages × 4 festivals × 2 roles × 3 personas × 2 cues × 7 metrics = 1,680`

This excludes additional language interactions and human comparisons.

Some outcomes are mechanically related: allocation percentages sum to 100%, and `buy_now` is tied to `timing_days`. They should not be presented as independent confirmations of the same finding.

**Recommendation:** Preregister a small number of primary contrasts and a minimum meaningful effect. Label the remaining analyses exploratory and address multiple comparisons.

The approval-and-hashing workflow protects reviewed materials from changes. A statistical preregistration must additionally specify hypotheses, exclusions, stopping rules, and analysis decisions. These serve related but distinct purposes.

## 8. The probing experiment could succeed through simple recognition

The probe predicts festival versus neutral prompts. High accuracy could mean it recognizes festival vocabulary or the repeated neutral wording.

Holding out scenarios helps, but the same festival names and template structures still appear across splits. This creates a shortcut-learning concern even when the scenario split is implemented correctly.

There is also a specific intervention issue in the [open-weight implementation](auspicious/openweights.py): the direction is learned from the final prompt token, then applied across tokens during steering. Any behavioral change needs checks for general disruption.

The existing random-direction and label-flip controls are useful diagnostics, but stronger evidence would require broader controls and transfer tests.

**Recommendation:**

- Add a simple text-classifier baseline.
- Hold out festivals and templates, in addition to scenarios.
- Test cross-language transfer.
- Compare against multiple random directions.
- Check arithmetic, financial reasoning, and response validity after steering.
- Examine whether effects depend on intervention position, layer, and strength.

Probe accuracy needs controls to support interpretation. See [Hewitt and Liang, *Designing and Interpreting Probes with Control Tasks*](https://aclanthology.org/D19-1275/).

## 9. The human comparison needs its own experimental design

The current analysis requires a complete event-neutral pair for each participant. If participants see both nearly identical questions, they may infer the purpose and change their responses accordingly.

**Recommendation:** Consider assigning participants to different conditions, or use a carefully counterbalanced design with separated tasks and filler questions. A between-participant design would require changing the current estimator.

Measure financial literacy, language proficiency, and personal observance rather than assuming them from assigned personas. Participant recruitment and assignment should support the intended comparison.

Even a successful comparison would concern these hypothetical tasks. Demonstrating effects on real investment behavior would require another study.

## Contribution and publication positioning

Financial bias in LLM advice already has related research, including [*Biased Echoes: Large Language Models Reinforce Investment Biases and Increase Portfolio Risks of Private Investors*](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0325459). This establishes relevant prior work; it does not determine whether the project's specific calendar and multilingual contribution is novel.

A defensible contribution could focus on:

> Whether calendar cues change recommendations despite fixed economics, how that depends on explicitly stated client preferences, and whether the effect survives carefully matched multilingual prompts.

This framing gives the study a specific, testable target while keeping conclusions aligned with what the design can measure.

## Recommended priorities

1. **Narrow the central claim.** Define calendar-cue sensitivity and distinguish it from preference accommodation, financial errors, and internal beliefs.
2. **Strengthen the controls.** Add conditions that separate auspiciousness from purchase associations and general occasion salience.
3. **Validate the language materials.** Use independent bilingual review and multiple templates per language.
4. **Expand scenario diversity.** Add varied financial situations before spending most of the budget on repetitions of existing templates.
5. **Specify the statistical plan.** Prioritize outcomes, define meaningful effects, address multiplicity, and plan missingness analyses.
6. **Establish the behavioral result first.** Proceed to stronger mechanistic claims after effects are robust to templates, scenarios, and control conditions.
