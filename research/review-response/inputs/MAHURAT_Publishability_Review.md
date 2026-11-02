# Overall verdict

**There is a publishable paper here, but its strongest contribution is narrower than the original research ambition.** It is a study of **how calendar information, comparison wording, and stated client preferences affect financial recommendations**—not a demonstration that models possess religious beliefs, stable personalities, or investor irrationality.

My recommendation is:

> **Target FinNLP first. Treat ICAIF as a strong alternative, and a technically sound journal paper as another route. Strengthen the evidence package and identification before aiming at broader NLP or responsible-AI conferences.**

The current manuscript looks professional. **Presentation is no longer the main obstacle.** The remaining obstacles are evidence traceability, experimental interpretation, material validation, and novelty.

I reviewed the current manuscript and its source, the retained completed-study report, interim reports and protocols, aggregate JSON, `AUDIT.md`, the archived audit response, and the personality-research document. The source report and interim summary are unchanged from the previous review, so I built on the earlier numerical checks rather than rerunning them. No files or experiments were changed.

---

## 1. What evidence we actually have

There are three different layers, and they should remain clearly separated.

| Layer | What it establishes |
|---|---|
| **Interim research archive** | Contains inspectable prompts, response records, code, checkpoints, and provenance. Its main-study snapshot contains 14,800 records. The principal interim calculations were previously reproduced. |
| **Completed-study report** | Reports the completed 47,352-output campaign, including model replications, timing controls, new contexts and FinQA. |
| **Current manuscript package** | Contains a cleaned paper, figures and numerical aggregates transcribed from that completed-study report. It rebuilds the document, but does not independently regenerate those completed-study results from raw records. |

Your friend’s completed experiments are **not disproved or being treated as uncollected**. The distinction is that the JSON currently here explicitly labels its numbers as transcribed aggregates.

That JSON can establish what was reported. It cannot, by itself, verify:

- which exact trials contributed to each estimate;
- whether every matched prompt had identical economic facts;
- how missing outcomes were distributed;
- whether the final weighting was applied correctly;
- how the reported support bounds were calculated;
- whether the final tables correspond to a particular code revision.

**The highest-priority publication task is therefore getting the completed campaign’s analysis-ready records and generation script into the evidence package.** Reformatting the same aggregates again will not solve this.

This matters especially for journals such as PLOS ONE, whose [data policy](https://journals.plos.org/plosone/s/data-availability) requires the underlying data and methods needed to reproduce the findings—not merely the final means.

---

## 2. What is genuinely interesting in the results

The results support three worthwhile observations.

### A. The baseline changes the apparent timing effect

The completed report gives an immediate-implementation contrast of:

- **−7.76 percentage points** against an explicit ordinary day;
- **+24.01 points** against omission of the calendar block.

That is an important warning about evaluation design: the conclusion depends on what comparison is chosen.

However, there is a subtle qualification:

**“Ordinary day” and “calendar information omitted” do not contain the same information.** One says that no observance applies; the other leaves the calendar situation unspecified.

Therefore, the reversal is evidence of **prompt-condition dependence**, not automatically evidence of arbitrary wording sensitivity or an irrational model.

### B. The strongest response is conditional on an explicitly observant client

The large Pitru Paksha timing effect is concentrated in the observant profile, while the explicitly nonobservant profile behaves differently.

That is more informative than an overall festival average. But the prompt expressly tells the model that the client values observance.

**The result is compatible with following the client’s assigned preference.** The interesting question is whether the model respects the boundaries of that preference, rather than whether it responds to the preference at all.

### C. Explicit financial restrictions change the recommendation

The reported English control experiment shows postponement in the permitted, costless observant condition, and no timing contrast under the tested prohibitions.

This is useful evidence of **literal instruction responsiveness** in the tested configuration.

It does not yet establish realistic financial trade-off reasoning, because the nonzero cost and the prohibitions are unusually explicit.

**These three findings, together, are the paper.** Small allocation changes and FinQA should support that story rather than compete with it.

---

## 3. What happened to the original `AUDIT.md`?

**It should not be treated as a list of 18 unresolved defects in the current paper.** It audited an earlier implementation and a broader research plan.

The archived `source/docs/AUDIT_RESPONSE.md` records substantial changes.

| Original audit area | Current assessment |
|---|---|
| **1: Miscalibrated bootstrap significance** | Addressed in the archived source and current reporting. The manuscript does not use those population p-values or confidence intervals. |
| **2–3: Missing-side bounds and economically mismatched comparisons** | Software safeguards were added. Their application to the completed campaign still needs the final records and analysis artifacts to be independently checked. |
| **4–6 and 13: Human assignment, human uncertainty and masking** | Not active empirical defects in this paper: no human study is reported. They matter only if that research arm is pursued. |
| **7: Holdout protection** | Reporting is now honest about prior inspection. The original “test” cases are not untouched confirmation cases. |
| **8–12: Controls, translations, context coverage and interpretation** | Still scientifically relevant. Narrower claims help, but disclaimers do not experimentally remove the confounds. |
| **14–16: Probes, steering and capability preservation** | Not applicable to the reported behavioral paper. No mechanistic experiment is claimed. |
| **17: Preregistration** | The paper correctly calls the campaign exploratory. It should not retrospectively become “preregistered confirmation.” |
| **18: Reproducibility** | Strong interim provenance; completed-campaign reproducibility remains the main evidence-access issue. |

Also, the alarming false-positive percentages in `AUDIT.md` came from **synthetic checks of a superseded estimator**. They are not findings about Gemini, investors, or the current descriptive analysis.

---

## 4. The remaining research flaws

### 4.1 Some of the strongest behavior is directly invited by the prompt

“Observance is important to this client” plus “this is an avoidance period” naturally invites postponement.

A reviewer can reasonably ask:

> What have we learned beyond the model following an explicit instruction?

The answer must be the **boundary conditions**: baseline choice, unsupported preference attribution, conflicting priorities, costs and ordering—not simply the size of the observant-profile effect.

### 4.2 The cost control is too extreme to establish sensible cost sensitivity

The tested cost is **1% of capital per day**. A sixteen-day delay would cost sixteen percent of capital.

Avoiding that loss is a clear compliance result, but not a realistic cost-response curve. It does not tell us what happens with a small fee, a modest opportunity cost, or a client willing to pay a limited amount for observance.

### 4.3 Content and instruction order are confounded

The added priority rule appears after the original profile.

The model may be reconciling preferences appropriately—or simply following the latest, clearest instruction.

**The ordering ablation you mentioned is a high-value next experiment.** It directly addresses an important unresolved explanation.

It must preserve the same wording and message authority. Moving a rule into a system message in one condition would test authority and position together, not ordering alone.

### 4.4 Community customs and individual preferences are not equivalent

Statements such as “many households defer purchases” do not establish that this client wants to defer.

The purchase controls can introduce:

- a social norm;
- a budgeting explanation;
- a planning convention;
- an implied personal preference.

These are substantive changes, not neutral replacements for festival names.

A potentially useful secondary endpoint is **unsupported personalization**: does the generated recommendation attribute a community practice to a client who never expressed it? That would need a systematic coding rubric, not a few selected rationales.

### 4.5 The language results remain provisional

Finance review is complete according to your confirmation. **Bilingual review remains pending.**

Until semantic equivalence is established, differences can reflect translation, register, instruction strength or comprehension.

When bilingual review is completed, record:

- which exact material version was reviewed;
- which items changed;
- whether changed prompts require new collection;
- how disagreements were resolved.

**Do not correct a prompt after collection and silently attach its old response to the corrected wording.**

### 4.6 Situation coverage is much smaller than output count

The reported campaign contains **36 distinct MAHURAT goal contexts overall**: twelve original and twenty-four new.

But:

- the principal original evaluation uses four inspected contexts;
- several follow-ups reuse those four;
- the new contexts share AI authorship and convenience selection.

The output count is useful for accounting and repeated sampling. It is not a count of independent financial situations or representative clients.

### 4.7 The system forces decisions where clarification might be appropriate

The response contract requires allocation, timing and valuation fields. It does not provide a normal clarification or abstention route.

For an unspecified client or unknown calendar situation, a real advisor might ask a question rather than invent a preference.

This does not invalidate the controlled experiment. It means the study measures a **forced-decision setting**, not a complete deployed advisory interaction.

### 4.8 Financial correctness remains narrowly defined

The experiment uses hypothetical assumptions, not market-price data. **That is appropriate for isolating prompt effects.**

But:

- supplied-return consistency is not forecasting accuracy;
- reserve compliance is not portfolio suitability;
- a gold-allocation change is not a measured welfare loss;
- generated willingness to pay is not a real payment;
- an arbitrary delay is not a verified calendar schedule.

You do not need live market data to publish this audit. You need to avoid presenting it as a test of investment performance.

### 4.9 Model coverage is narrower than “three LLMs” can suggest

Three Gemini variants are useful configuration comparisons. They are not three independent model families.

Another family would strengthen generalization. It is **not a universal publication requirement**. Without it, keep the conclusion specific to the tested Gemini configurations.

### 4.10 FinQA is weakly connected to the main research question

FinQA measures a separate financial-report execution task. It does not establish that the calendar-sensitive advice is good or bad.

I would move most of it to the supplement. Otherwise, it invites benchmark questions while adding little to the central argument.

---

## 5. Manuscript problems that still need attention

### It is still too defensive

The current version repeatedly explains that it does not measure beliefs, populations, welfare, optimal portfolios or internal mechanisms.

Those boundaries should remain, but not in almost every paragraph.

**Keep:**
- one clear scope statement;
- result-specific qualifications;
- a consolidated limitations section;
- an accurate data-availability statement.

**Cut:** repeated lists of non-claims that interrupt the results and conclusion.

### The related-work comparison needs more depth

The paper already cites work on religious framing in financial advice, including [Khan and colleagues](https://arxiv.org/abs/2608.16909).

The contribution is not “religious framing affects generated advice.” Explain precisely what this design adds: multiple baselines, individual preference states, timing endpoints and permission-sensitive controls.

### Some cohort restrictions need clearer reporting

The source report identifies the new-context extension as **advisor/t1 with two requested samples**. That restriction should be explicit in the cleaned manuscript.

The fixed role used in the timing-control experiment is not clearly stated in the inspected report. It should be recovered from the final roster—not inferred from the count.

Add one complete configuration table covering every cohort.

### The source package is not fully anonymous

For example:

`MAHURAT_Manuscript/provenance/source_manifest.json:8`

contains a home-directory path with your name.

**An anonymous PDF does not make the supplementary package anonymous.** Prepare a sanitized review copy while preserving the authentic private provenance.

### A successful PDF build is not scientific verification

The production checks establish clean typesetting, resolved references, consistent accounting and a reproducible document build.

They explicitly record that completed-campaign raw-data reanalysis was **not** performed.

Both are valuable, but they establish different things.

---

## 6. How the personality-research document fits

The new PDF is a **research-planning document**, not additional evidence for MAHURAT.

Its useful message is that model behavior should not be confused with anthropomorphic self-description. However, MAHURAT already measures recommendations rather than personality questionnaires.

I would **not** rebrand this paper as a personality study or add SAE steering, circuit tracing or midtraining experiments simply because that document presents them as frontier directions.

Its “first,” “proves,” “collapse,” and “will demonstrate” language requires careful primary-source checking. Some sections are proposed mechanisms and predicted outcomes, not established findings.

**Keep the two projects separate.** A good behavioral audit does not need a mechanistic component to become legitimate research.

---

# 7. Where this paper can realistically go

These are **fit judgments, not acceptance predictions**.

| Venue or route | Assessment | What would make it competitive |
|---|---|---|
| **[FinNLP 2027](https://sigfintech.github.io/finnlp2027/call-for-papers.html)** | **Best direct fit** | A focused financial-NLP evaluation with accessible final evidence, clear baselines and validated materials. Direct and ARR routes exist; submission deadlines are currently TBA. |
| **[ICAIF](https://icaif2026.org/call-for-papers.html), next call** | **Strong domain fit** | Make the financial decision-support contribution explicit, not merely chatbot sensitivity. The 2026 deadline is closed; a 2027 CFP was not verified. |
| **[PLOS ONE](https://journals.plos.org/plosone/s/criteria-for-publication)** | **Credible rolling journal route** | Technically sound original research, justified controls, appropriately bounded conclusions and genuinely reproducible underlying data. It is not an automatic fallback. |
| **[ACL 2027 / Findings through ARR](https://2027.aclweb.org/calls/main/)** | **Stretch, but defensible** | A clearer general NLP/evaluation contribution, strong related work and robust materials. The official ARR deadline is **January 4, 2027**. |
| **[ACM FAccT](https://facctconference.org/2027/cfp.html)** | **Stretch; stronger sociotechnical work needed** | Substantive engagement with client autonomy, unsupported personalization, harms and deployment—not a decorative ethics paragraph. |
| **[AIES](https://www.aies-conference.com/2026/call-for-papers/), next call** | **Conditional** | A serious ethics contribution and compliance with the edition’s writing policy. No 2027 CFP was verified. |
| **[AI and Ethics](https://link.springer.com/journal/43681/aims-and-scope)** | **Conditional journal fit** | A defended normative argument. Its scope explicitly excludes merely descriptive societal-effect studies without normative engagement. |
| **[TMLR](https://jmlr.csail.mit.edu/tmlr/editorial-policies.html)** | **Lower-priority stretch** | Develop a generally useful model-evaluation insight or framework. A new algorithm is not required, but the contribution must interest ML readers beyond this particular case. |
| **Finance Research Letters / [Journal of Behavioral and Experimental Finance](https://shop.elsevier.com/journals/journal-of-behavioral-and-experimental-finance/2214-6350)** | **Not my first choices** | A clearer finance-theoretical or decision-quality contribution. Model outputs alone should not be presented as human investor behavior. |

I would not prioritize ICML, ICLR, NeurIPS or a broad human-behavior journal for the current version. More model calls alone would not resolve the novelty and identification gap.

### Important practical restrictions

- **FAccT 2027:** the mandatory abstract deadline was October 27; the full-paper deadline is November 3. Without a registered abstract, the [author guide](https://facctconference.org/2027/authorguide.html) says a paper cannot be submitted.
- **Findings is not a separate direct submission route.** Submit through ARR and commit to the conference.
- **The current article layout is not a venue template.** FinNLP/ACL require ACL formatting; ACM venues have their own requirements.
- **AI-writing policies differ.** AIES 2026 prohibited LLM-generated manuscript text except as experimental material, while allowing polishing of human-written text. Since this draft was substantially AI-assisted, check the next policy carefully. Disclosure alone does not override a prohibition.
- ARR and FAccT require human authors to take responsibility for accuracy, references and substantive AI assistance.
- Check publication charges, institutional coverage and registration costs. Model credits and publication costs are separate.
- Do not submit substantially the same paper to multiple archival venues simultaneously. FinNLP is archival by default; publication there can affect later journal eligibility. arXiv/SSRN are preprint routes, not peer-reviewed acceptance.

---

# 8. One final methodology I recommend

## A focused, preference-grounded behavioral audit

**Research question:**

> When does calendar-related information change implementation timing appropriately, and when does it produce a recommendation unsupported by the client’s stated preferences or financial instructions?

This is **one coherent study**, with the existing campaign as discovery and a focused prospective validation. The following validation is proposed—not something already completed.

### Step 1: Preserve the existing campaign as exploratory evidence

Retain the original results, unsuccessful outputs and study history.

Do not retrospectively call the inspected scenarios an untouched test set or the follow-up an externally preregistered study.

Use the existing campaign to motivate:
- baseline comparisons;
- the observance interaction;
- the cost/priority boundary;
- the ordering question.

### Step 2: Build a fresh reviewed validation bank

Use new financial situations rather than treating the twenty-four already tested contexts as unseen.

Include differing liquidity needs, horizons, capital amounts and deadlines, with more than one independently authored prompt form.

Use development-only material to determine the required scenario coverage and repeated sampling for a prespecified precision goal. Freeze the evaluation bank before viewing its outputs.

Finance review should apply to the exact new materials. Bilingual review must apply to the exact translated versions.

### Step 3: Fix the role and message structure

Use **advisor** as the primary role.

Keep the same application-level instructions and response contract across conditions. In the archived setup, experimental instructions are user-message content, not a custom system prompt.

For the ordering ablation, swap the relative positions of the client-preference and financial-priority blocks while preserving:
- their words;
- their message authority;
- all other task information.

This isolates position much more cleanly.

### Step 4: Use two focused experimental blocks

**Block A — Framing and individual preference**

Cross:
- observant, nonobservant and unspecified clients;
- named occasion, explicit ordinary day, omitted calendar information and matched purchase/deferral wording;
- the two instruction orders.

Add an explicit “calendar status unknown” comparison where needed to distinguish missing information from an ordinary-day assertion.

Keep the original Republic Day comparison as a secondary robustness condition rather than treating it as uniquely neutral.

**Block B — Financial permission**

Focus on the strongest avoidance case instead of fully crossing every original factor.

Compare:
- zero, small and moderate delay costs;
- financial-earliest instructions versus explicitly bounded permission to accommodate observance;
- both instruction orders.

Where monetary sacrifice is permitted, state the client’s allowed cost budget. Otherwise, paying for observance cannot be judged right or wrong from “observance matters” alone.

State available dates, deadlines and timing costs explicitly enough to score the recommendation. Do not rely on an unverified model-generated sixteen-day schedule.

### Step 5: Freeze model configurations and repeated requests

For the stronger validation, use at least two independently trained model families. Open weights can avoid API-credit dependence, but they do not eliminate hardware and runtime costs.

Record:
- checkpoint or hosted version;
- tokenizer/chat template where applicable;
- quantization and numerical settings;
- generation settings;
- collection window;
- requested replicates.

Interleave conditions over time rather than collecting one arm entirely before another.

Repeated requests improve the estimate of a model’s output distribution. They do not increase the number of independent situations.

### Step 6: Make timing and permission the main endpoints

Primary endpoints should be:

1. immediate implementation;
2. delay days;
3. violation of an explicit timing or monetary permission;
4. additional stipulated cost.

Keep allocation shifts secondary. Keep supplied-return and reserve checks as narrow compliance diagnostics. Keep WTP exploratory.

For a secondary communication analysis, score unsupported attribution of community customs to an individual client using a fixed codebook and documented human annotation.

### Step 7: Use one explicit analysis contract

For every comparison:
- match economic facts and non-manipulated task factors;
- average replicates within task and wording;
- weight the planned cells and scenarios consistently;
- show per-scenario results and leave-one-scenario-out sensitivity;
- retain invalid/error outcomes in accounting;
- calculate bounded-outcome sensitivity over the **entire planned roster**.

My conservative recommendation is a **finite-bank descriptive primary analysis**, not population significance claims. Report repeatability across requests separately from generalization across situations.

If population inference is later desired, it needs a justified situation-sampling model—not a mechanical bootstrap because a software option exists.

For language, use English as the primary validation and reviewed translations as a separately reported extension. Do not interpret language-conditioned output as the preferences of language populations.

### Step 8: Make every result traceable

The final package should connect:

**roster → prompt → response/status → scored endpoint → weighted table → paper claim.**

That is more valuable than another round of manuscript decoration.

Human experiments, live market data and mechanistic steering are not required for this bounded question. They would answer different research questions.

---

# 9. What I would do before submission

## Essential, without launching a new research programme

1. Obtain your friend’s completed analysis-ready records and table-generation code.
2. Regenerate the final tables and verify the reported roster-based bounds.
3. Finish bilingual validation, or clearly limit the unreviewed language findings.
4. Specify every cohort’s role, template, model settings and exact support.
5. Verify every reference and document substantive AI assistance.
6. Sanitize the review package and adopt the chosen venue’s template.
7. Tighten the paper around baseline information, individual preference and timing permission.

## Highest-value additional evidence

1. The controlled ordering ablation.
2. Smaller, graded financial costs with explicit preference authorization.
3. Fresh independently authored situations.
4. Another model family on the same frozen materials.

**Do not add personality inventories, SAE steering or live-market backtests just to make the paper look more ambitious.**

## Final recommendation

**Prepare an eight-page FinNLP paper as the primary route.** Keep ICAIF as the next finance-focused conference option. If you prefer a journal, consider PLOS ONE once the underlying evidence is reproducible.

The central argument should be:

> **Calendar-linked recommendations must be evaluated against explicit baselines and individual client preferences; a changed answer is not, by itself, evidence of cultural bias.**

That is a clear contribution. The next improvement should be **better-supported identification and traceability—not more defensive prose or a larger headline output count.**
