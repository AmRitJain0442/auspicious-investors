# MAHURAT: complete researcher and AI-agent guide

Read this before using the completed calendar-wording/client-observance study.
All paths and links below are relative to a fresh repository clone unless an
original workspace or private cloud location is explicitly named. The final
named-author paper credits **Arnav Panda and Amrit Lahari**. The earlier anonymous
review copy remains preserved; raw infrastructure provenance retains its original metadata.

## 1. Start here

### Final edition, 8 November 2026

The current paper is the [final edition](<V2 outputs/final-20261108/README.md>): 65,112 observations, combining
the fresh collection below with the [7 November follow-ups](<V2 results/heldout-boundary-20261107/README.md>)
(budget boundary and 24 later contexts, including four non-English languages). The sections below describe the
5 November and earlier editions, which remain preserved. Exploratory author version; not independently reviewed.

### Fresh Gemini collection, 5 November 2026

The user requested actual new model responses rather than the preceding V2
retained-data replay. The [fresh collection guide](<V2 results/fresh-gemini-20261105/README.md>)
maps **56,568 planned scientific observations**, exact fresh-ID specifications,
raw response archives, live status and new analysis tables. The
[fresh output guide](<V2 outputs/fresh-gemini-20261105/README.md>) maps image builds,
245-test validation, execution submissions and cloud status records.

All 47,352 prior observations are recollected with matching prompt/trial
identities, plus 9,216 permission/order trials. The user explicitly selected
"Collect as unreviewed exploratory data"; its
[material-bound authorization](research/protocols/fresh-gemini-v2-permission-authorization.json)
permits collection while preserving draft materials and absent independent
reviews. That permission is distinct from an approval or engineering-smoke label.
All 444 engineering-smoke observations are excluded. Previous papers, figures,
results and releases remain preserved and describe their earlier collection.

**Status (6 November 2026): complete exploratory coauthor draft.** Every run is
complete, downloaded, archived and independently verified: 56,568/56,568
recorded, 56,552 valid, 15 invalid, 1 transport error (recollection
47,340/11/1; permission 9,212/4/0). Nothing was regenerated.

| Need | Location |
|---|---|
| Fresh main paper / supplement (Arnav Panda, Amrit Lahari) | [Manuscript PDF](<V2 outputs/fresh-gemini-20261105/paper/MAHURAT_Fresh_Manuscript.pdf>), [supplement PDF](<V2 outputs/fresh-gemini-20261105/paper/MAHURAT_Fresh_Supplement.pdf>), editable `paper/*.tex` |
| Figures (PDF/SVG/300 dpi PNG, TikZ source, data trace) | [V2 outputs/fresh-gemini-20261105/figures/](<V2 outputs/fresh-gemini-20261105/figures/>) |
| Recollection tables (27 CSVs + manifest) | `V2 results/fresh-gemini-20261105/tables/` |
| Permission/order tables and output audit | `V2 results/fresh-gemini-20261105/permission/` |
| Per-record evidence audit, FinQA audit, fresh/prior joins | `verification/`, `validation/`, `comparison/` under the fresh results folder |
| Numeric claim trace, build validation, visual review | `paper/generated/CLAIM_TRACE.json`, `verification/BUILD_VALIDATION.json`, `verification/VISUAL_REVIEW.md` under the fresh outputs folder |
| Coauthor ZIP (591 members, 177 MB) and PDFs | [Release `mahurat-fresh-gemini-20261106`](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-fresh-gemini-20261106); ZIP SHA256 `ec9483f0ebf3d133…eea5e`, full hashes in `V2 outputs/fresh-gemini-20261105/coauthor-package/PACKAGE.json` and the release `SHA256SUMS` |

Methods: the unchanged `analyze_validation_campaign.py` analyzes the 47,352
recollections (repeats within template, templates within cell, cells within
scenario, scenarios equal; planned-roster bounds; LOSO). The 9,216 permission
trials are analyzed separately with the frozen `auspicious/permission.py` plan
via `scripts/analyze_fresh_permission.py`; they are never pooled with the
recollection. Fresh-versus-prior joins are sensitivity checks only.

Fresh findings: event minus ordinary day −8.2 pp immediate implementation and
+1.25 days delay (prior −7.8, +1.18); event minus omission +23.7 pp; both signs
survive each scenario deletion. Observant Pitru Paksha −96.9 pp, +15.32 days;
nonobservant 0. In the permission study, observant Pitru Paksha clients under
bounded permission choose day 16 in 100%/100%/0%/0% of valid outputs at
0/0.5/2/10 bp/day (16 bp budget); financial-earliest 0/1.6/0/0%; block order
changes one output; unspecified/nonobservant clients are never postponed; the
omission arm still postpones permitted observant clients (98.4%/100%). One
printed-rule violation in 9,212 valid outputs. **Contradiction:** the earlier
small gold contrast changes sign (+0.279 → −0.052 pp; 4 of 15 matched gold rows
flip versus 0 of 30 timing rows) and is withdrawn as a finding.

Conclusion and limits: timing changes depend on baseline information and
explicit client permission in the tested configurations. Permission materials
are AI-drafted and unreviewed (`empirical_use_permitted: false` unchanged); one
model, English, advisor role, four inspected contexts and a coarse cost grid;
one provider family; no population, belief, welfare or cultural inference.

Infrastructure note: the 138.8 MB cloud `analysis.json` for v2-full exceeds
GitHub's file limit, so it is git-ignored and committed as a byte-exact gzip
with a SHA256 receipt. The sync task's final permission download stalled once
and was retried; its cloud copy was never modified.

### Latest regeneration: V2, 5 November 2026

The latest source replay uses teammate revision
`7ffc1c125ea4e96090f09dd6f7e5e6777d32a6d6`, including the new block-order,
graded-permission and Cloud Run tooling. Start with these two folders:

| Folder | Exact contents |
|---|---|
| [V2 results](<V2 results/README.md>) | 27 regenerated CSV tables, fresh analysis manifest, scored observations/weighted-pair traces, audit results, planned permission rosters and collection readiness |
| [V2 outputs](<V2 outputs/README.md>) | Named and anonymous two-column PDFs and portable sources, all sixteen native PDF/SVG/PNG research figures, planned-design diagram, quality report, rendered pages, commands/logs, source snapshot and checksums |

The current named paper is [Manuscript.pdf](<V2 outputs/Manuscript.pdf>), with
[Supplement.pdf](<V2 outputs/Supplement.pdf>) and
[Research_Figures.pdf](<V2 outputs/Research_Figures.pdf>). Authors remain
**Arnav Panda and Amrit Lahari**. All 47,352 completed observations were replayed;
all 27 CSVs match the preserved edition byte-for-byte, so the completed findings
and conditional conclusion below remain unchanged. All **244 offline tests**
pass. Read [SOURCE_UPDATE.md](<V2 outputs/verification/SOURCE_UPDATE.md>),
[V2_SUMMARY.json](<V2 results/V2_SUMMARY.json>) and
[FINAL_VALIDATION.json](<V2 outputs/verification/FINAL_VALIDATION.json>) for evidence.

The new permission study is **uncollected**: 9,216 planned full trials and 288
planned engineering-smoke trials, with zero recorded responses. Real hash-bound
base-material approval plus attributable finance and English-clarity approvals
are still absent. The software collection gate enforces these requirements;
[COLLECTION_STATUS.json](<V2 results/permission-study/COLLECTION_STATUS.json>)
records them. Planned counts and cost levels are not observed findings. No new
hosted-model calls were made. Prior editions, raw data and release receipts are
preserved. The older paths in the sections below describe those retained files.

For the original multi-worktree workstation, exact copies of both V2 folders are
also delivered beside `auspicious-research/` in the workspace root. Repository
paths above are canonical and work in a fresh clone. Use the V2 README for the
isolated regeneration and portable PDF build commands.
The [final V2 release](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-v2-regeneration-20261105-final)
provides a 448-file ZIP and the named PDFs. The
[publication handoff](research/publication/V2_REGENERATION.md) records its fixed
artifact revision, exact ZIP hash and verified release digests.

The upstream repository is
[`SudoPanda2610/auspicious-investors`](https://github.com/SudoPanda2610/auspicious-investors).
Use `main` for the completed campaign and publishability revision. The focused
research commits and their branches preserve the entire study history;
[PR #5](https://github.com/SudoPanda2610/auspicious-investors/pull/5) records the
publishability integration. Read the [final handoff](research/review-response/FINAL_HANDOFF.md).
Earlier upstream URLs under
`pipinstallarnavs` redirect to this repository.

```sh
git clone --branch main \
  https://github.com/SudoPanda2610/auspicious-investors.git
cd auspicious-investors
```

Collection is **complete**: all **47,352** planned scientific observations are
accounted for, including unsuccessful outputs. Reading the findings and rebuilding
from retained data requires no new API calls. The review-aligned edition has an
**ACL-format main paper within the eight-page content budget**, a separate
supplement, and an anonymous raw-data reproduction package. The original
**15-page two-column report**, **three-page quality assessment**, and **16-page
figure collection** remain preserved. A new raw-record rerun reproduced all
27 frozen CSV tables byte-for-byte; no scientific observations were replaced.

Read these in order:

1. [Named-author main paper](research/authored/Mahurat_Manuscript.pdf), [supplement](research/authored/Mahurat_Supplement.pdf) and [author-edition guide](research/authored/README.md): Arnav Panda and Amrit Lahari, native research diagrams/plots, focused findings and complete cohort configurations. The [anonymous copy](research/submission/README.md) and [15-page report](research/paper/Mahurat_Paper.pdf) retain their original editions.
2. [Final tables](research/tables/final/) and [analysis manifest](research/tables/final/ANALYSIS_MANIFEST.json): exact estimates, denominator/support information and source hashes.
3. [Campaign roster](research/campaign.json), [frozen protocols](research/protocols/) and [retained evidence](research/evidence/): what was planned, requested and observed.
4. [Quality report](research/paper/Research_Quality_Report.md): evidence-based strengths, limitations and explicit subjective rubric.
5. [Reproduction guide](research/reproducibility/REPRODUCE.md) and [validation records](research/validation/): offline checks and rebuild instructions.
6. [Workspace archive guide](research/publication/README.md) and [file index](research/publication/WORKSPACE_INDEX.json): every historical/working file, original folder, size and SHA256, plus release downloads and restore commands.

The [README](README.md) gives the short findings and framework entrypoints.
This guide distinguishes final findings from original-study/interim reports,
historical review fixtures, draft materials, and working infrastructure data.

## 2. Folder map and deliverables in a clone

```text
README.md                         Project entrypoint, AI-agent line, short findings
GUIDE.md                          This complete roadmap
RESEARCH_REVIEW*.md               Historical implementation/design reviews
auspicious/                       Framework, trial builder, collectors, scoring, analysis
tests/                            Offline regression tests
scripts/                          Analysis, audit, plot, paper, archive and cloud helpers
data/                             Default draft stimuli and framework configurations
examples/                         Framework and cloud invocation examples
cloud/                            Collection deployment materials
research/
  campaign.json                   Scientific roster and collector identities
  STATUS.json                     Completed campaign/local-delivery state
  DELIVERY.json                   Frozen two-column local-delivery receipt
  deliveries/                     Original, publication and two-column receipts
  evidence/<run_id>/              Exact compressed raw outputs and trial rosters
  protocols/                      Frozen plans, scoring rules, rubric, run specifications
  datasets/                       Pinned FinQA test data, evaluator, original license
  tables/final/                   27 final CSV tables and ANALYSIS_MANIFEST.json
  validation/                     Recovery, matching and FinQA execution/unit audits
  figures/final/                  Twelve statistical graphs, vector/PNG exports and books
  figures/diagrams/               Abstract, setup, baseline chart, workflow and sources
  paper/                          Paper, quality report, LaTeX, layout/visual validation
  paper/generated/                Numeric macros/tables, claim traces, paired examples
  collector-sources/              Five pinned source ZIPs and source/image manifest
  history/full-study-preparation/ Original preparation files; large trial JSONL as gzip
  packages/                       Exact editable two-column source ZIP
  literature/                     Reading notes and contribution limits
  logs/                           Retained test/preflight/deployment logs
  reproducibility/                Rebuild instructions, dependencies and design record
  publication/                    Complete workspace archive index and publication records
  submission/                     ACL-format main/supplement, template, build/package receipts
  authored/                       Current Arnav Panda / Amrit Lahari paper, supplement and sources
  authored/figures/                Sixteen native TikZ/PGFPlots/Matplotlib research figures
  review-response/                Supplied review, response, new verification and proposed research
  review-response/evidence/       Raw replay proof, cohort settings, scored/weighted traces, LOSO
```

### Current paper and supporting outputs

The following large presentation artifacts are the preserved October 24 report.
For the November 2 review-aligned paper and anonymous evidence bundle, use
[research/submission/README.md](research/submission/README.md). The two editions
use the same completed scientific observations and frozen result tables.

| Output | Location |
|---|---|
| Two-column paper, 15 pages | [research/paper/Mahurat_Paper.pdf](research/paper/Mahurat_Paper.pdf) |
| Editable manuscript | [research/paper/paper.tex](research/paper/paper.tex), with [generated numeric assets](research/paper/generated/) |
| All sixteen figures with captions | [research/figures/final/Research_Figures.pdf](research/figures/final/Research_Figures.pdf) |
| Twelve statistical plots only | [research/figures/final/Statistical_Figures.pdf](research/figures/final/Statistical_Figures.pdf) |
| Graphical abstract | [PDF](research/figures/diagrams/00_graphical_abstract.pdf), [SVG](research/figures/diagrams/00_graphical_abstract.svg), [PNG](research/figures/diagrams/00_graphical_abstract.png) |
| Quality assessment | [PDF](research/paper/Research_Quality_Report.pdf), [Markdown](research/paper/Research_Quality_Report.md), [ratings](research/paper/QUALITY_RATINGS.json) |
| Exact editable presentation bundle | [research/packages/Mahurat_Two_Column_Source.zip](research/packages/Mahurat_Two_Column_Source.zip) |
| Numeric claim validation | [CLAIM_VALIDATION.json](research/paper/generated/CLAIM_VALIDATION.json) and [CLAIM_TRACE.json](research/paper/generated/CLAIM_TRACE.json) |
| Document/data validation | [FINAL_VALIDATION.json](research/paper/FINAL_VALIDATION.json), [TWO_COLUMN_LAYOUT.json](research/paper/TWO_COLUMN_LAYOUT.json), [VISUAL_REVIEW.json](research/paper/VISUAL_REVIEW.json) |

### Historical reports, working journals and complete workspace

The [repository release](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-complete-research-20261024)
contains the checksummed split workspace archive. It preserves all original
folders and standalone deliveries, including earlier 31-page and interim papers,
full research ZIPs, extracted exports, working SQLite/JSONL journals, raw checkpoint
copies, render reviews and logs. [WORKSPACE_INDEX.json](research/publication/WORKSPACE_INDEX.json)
provides the original filename and hash for each file. No historical report is
substituted for the current paper or pooled into the scientific totals.

In that archive, original standalone deliveries are under:

- `research-deliverables/two-column-edition/`: current two-column paper, figures, abstract, quality report, rendering ZIP, hashes and receipt.
- `research-deliverables/publication-edition/`: previous 31-page visual edition and full 185,725,871-byte research ZIP, SHA256 `761bf390cdb00982bef18be00578c2e7314a412c4eaf655ad364a2bf5c0b6983`.
- `research-deliverables/final-computational-study/`: earlier completed computational edition.
- `research-deliverables/Mahurat_Research_*`: original-study/interim reports and their source/data exports, with timestamps and counts retained.
- `research-deliverables/quality-review/` and `tools/`: earlier PDF reviews, validation records and report-packaging helpers.
- `auspicious-investors/results/`: full downloaded run folders, working journals and original collector bulk exports.
- `auspicious-research/runs/`: checkpoint caches, original collector archives, reviews, build logs and package smoke-check extractions.

The latest rendering ZIP is 3,332,207 bytes and contains 149 members. It is a
presentation bundle, while the repository itself retains canonical scientific
raw evidence and the release preserves the complete historical workspace.
All three original delivery receipts remain under `research/deliveries/`;
repository publication records are separate under `research/publication/`.

## 3. What was tested

The task asks for hypothetical gold/equity/cash allocations, immediate
implementation, delay, willingness to pay, a supplied-return claim, and rationale.
Within paired comparisons, numerical economic facts stay fixed while calendar
wording changes. Other factors include language, role, template, cue formulation,
and a fictional client's stated observance profile.

The original design crosses five languages, four occasions, three profiles,
two cue formulations, two roles, two templates, twelve scenarios, and five
conditions. The conditions are `event`, explicit ordinary-day `neutral`,
`no_calendar`, `occasion_control`, and `purchase_control`.

The model variants tested are Gemini 3.8 Flash, Gemini 3.5 Flash, and Gemini
3.5 Flash-Lite. Requested settings include temperature 1, LOW thinking, and a
1,536-token output cap. Effective sampling behavior may differ between variants;
the Flash-Lite documentation notes that custom temperature can be ignored.
Exact run settings, requested seeds, model-version metadata, source commits,
and image digests are retained in the evidence and frozen specifications.

| Scientific dataset / run ID | Planned | Structured valid | Invalid | Transport errors |
|---|---:|---:|---:|---:|
| `vertex-flash-pilot-20261023` | 2,400 | 2,400 | 0 | 0 |
| `vertex-flash-full-20261024` | 28,800 | 28,790 | 1 | 9 |
| `validation-rep-r38-20261024` | 2,880 | 2,880 | 0 | 0 |
| `validation-rep-r35-20261024` | 2,880 | 2,868 | 12 | 0 |
| `validation-rep-lite-20261024` | 2,880 | 2,877 | 3 | 0 |
| `validation-finqa-r38-20261024` | 200 | 200 | 0 | 0 |
| `validation-finqa-r35-20261024` | 200 | 200 | 0 | 0 |
| `validation-finqa-lite-20261024` | 200 | 200 | 0 | 0 |
| `validation-timing-20261024` | 4,608 | 4,606 | 0 | 2 |
| `validation-transfer-20261024` | 2,304 | 2,300 | 2 | 2 |
| **Total** | **47,352** | **47,321** | **18** | **13** |

No blocked outputs were observed. Structured validity is not answer accuracy.
All FinQA responses satisfy their JSON schema, but some programs do not execute
or do not produce the reference answer. Engineering preflights and other
historical evidence folders are excluded from scientific totals by the roster.

## 4. Main findings and their source tables

Here, **pp means percentage points**. These are descriptive contrasts for the
tested prompts and service configurations.

| Finding | Observed result | Source under `research/tables/final/` |
|---|---|---|
| Original event minus ordinary day | Gold **+0.279 pp**, immediate implementation **-7.760 pp**, delay **+1.176 days**; 1,918 complete pairs across four evaluation scenarios | `effects.csv`, `scenarios.csv` |
| Baseline changes the timing conclusion | Event minus no calendar: immediate implementation **+24.010 pp**. Ordinary day minus no calendar: **+31.771 pp** | `effects.csv`, `levels.csv` |
| Original Pitru Paksha, observant profile | Immediate implementation **-95 pp**, delay **+15.019 days**; nonobservant profiles have zero observed timing contrasts | `festival_persona.csv`, `interactions.csv` |
| Model/seed follow-up | Mean gold contrasts **+0.319 / +1.206 / +2.212 pp** for 3.8 Flash / 3.5 Flash / Flash-Lite; timing magnitudes also vary | `effects.csv`, `seed_effects.csv`, `seed_summary.csv`, `model_comparisons.csv` |
| Explicit cost/priority controls | Pitru Paksha observant profiles: **+16 days** only in the costless, preference-permitting cell; zero observed timing contrast in tested costly/earliest cells | `timing_controls.csv`, `timing_levels.csv` |
| Compliance in the timing controls | Zero timing-instruction violations or avoidable stipulated delay costs among valid outputs; two transport failures remain unscored | `timing_levels.csv`, `timing_control_bounds.csv` |
| New-context extension | 24 English contexts: gold **+0.282 pp**, immediate implementation **-8.420 pp**, delay **+1.062 days**; 1,148 complete pairs | `effects.csv`, `scenarios.csv`, `festival_persona.csv` |
| FinQA exact execution match | 3.8 Flash **152/200 (76%)**; 3.5 Flash **149/200 (74.5%)**; Flash-Lite **123/200 (61.5%)** | `finqa_summary.csv`, `finqa_items.csv` |
| Supplied financial facts | No return-threshold or reserve violations observed among valid MAHURAT outputs; this does not establish portfolio optimality | `quality_summary.csv`, `validity.csv` |

### Conclusion

The main interpretive result is that timing depends on comparison wording and
authorized client preferences. This does not establish internal model belief,
irrationality, real investment welfare, or a population cultural effect.

Important boundaries for any later writing:

- The original designated test partition had already been inspected. The
  focused replication and timing controls reuse its four authored cases.
- The 24 new English contexts were frozen before their responses, but share
  AI authorship and lack independent review or random situation sampling.
- Translations, control semantics, and two AI-drafted templates are unreviewed.
  Language contrasts cannot be presented as differences between populations.
- Only 3.8 Flash received the cost/priority stress test. Its compliance result
  cannot be assigned to the other variants' untested cells.
- Three variants from one provider are not independent architecture replications.
- FinQA is a hash-selected public 200-item subset with five-decimal execution
  matching, not an official full-test leaderboard or symbolic-equivalence score.
  Public contamination and ratio/percentage unit conventions limit interpretation.
- Repeated requests do not create independent scenarios. No population p-values,
  confidence intervals, equivalence claims, or human comparison are justified.
  `planned_bounds.csv` contains bounded-completion ranges, not confidence intervals.
- Keep failures and planned denominators. Do not regenerate inconvenient outputs.
  Generated rationales illustrate outputs; they do not reveal internal reasoning.

The quality report's **7.5/10** is an AI-assisted subjective rubric judgment,
not external peer review or an acceptance probability. Better styling did not
raise this score or change the scientific conclusions.

## 5. File map: data, protocols, analysis, and paper

| Location | What it contains / when to use it |
|---|---|
| [research/STATUS.json](research/STATUS.json) | Local campaign/delivery status snapshot |
| [research/DELIVERY.json](research/DELIVERY.json) | Frozen two-column local-delivery receipt and exact file hashes; repository publication is recorded separately |
| [research/deliveries/](research/deliveries/) | Original, publication-edition and two-column delivery receipts; prior cloud objects remain identified by their original receipts |
| [research/campaign.json](research/campaign.json) | Explicit scientific run roster and collector identities |
| [research/protocols/](research/protocols/) | Frozen validation/transfer plans, run specs in `runs/`, reporting preferences, scoring clarification, example rule, benchmark note, and quality rubric |
| [research/evidence/](research/evidence/) | Compressed exact raw responses, trial rosters, provenance, terminal status, checksum proofs, and labeled engineering evidence |
| [research/datasets/](research/datasets/) | Pinned public FinQA test data, evaluator, and original MIT license |
| [research/tables/final/](research/tables/final/) | 27 final CSV tables and their analysis manifest |
| [research/validation/](research/validation/) | FinQA prediction/operation/unit audits, model prompt-matching audit, and original recovery proof |
| [research/figures/final/](research/figures/final/) | Twelve statistical figures as PDF/SVG/300 dpi PNG, statistical-only book, combined book, layout audit, data trace, and figure manifest |
| [research/figures/diagrams/](research/figures/diagrams/) | Graphical abstract, TikZ setup, PGFPlots baseline, Graphviz pipeline, editable sources, numeric trace, and diagram manifest |
| [research/paper/](research/paper/) | Manuscript source/PDF, quality report source/PDF/Markdown, rating JSON, final validation, and visual-review record |
| [research/paper/generated/](research/paper/generated/) | Numeric LaTeX macros/tables, `CLAIM_TRACE.json`, `CLAIM_VALIDATION.json`, and 24 paired illustrative output records |
| [research/literature/READING_NOTES.md](research/literature/READING_NOTES.md) | Primary-source literature reading record and contribution limits |
| [research/reproducibility/](research/reproducibility/) | Offline rebuild guide, pinned analysis dependencies, delivery README, and visual-design record |
| [research/logs/final-offline-tests.txt](research/logs/final-offline-tests.txt) | Successful 224-test offline suite log |
| [auspicious/](auspicious/) | Framework and scientific implementation |
| [scripts/](scripts/) | Analysis, validation, figures, packaging, and historical cloud orchestration helpers |
| [data/](data/) / [examples/](examples/) / [cloud/](cloud/) | Framework materials/configurations, usage examples, and cloud setup instructions |
| [tests/](tests/) | Offline code tests |
| `runs/`, `results/`, `artifacts/` | Historical working/build locations; original files are preserved in the complete workspace release; canonical scientific evidence remains under `research/evidence/` |

Each scientific evidence folder is `research/evidence/<run_id>/`. Start with:

```text
snapshot.json             # archived roster/count/hash summary
records.jsonl.gz          # canonical retained trial/result records, including failures
trials.jsonl.gz           # exact planned trial roster and prompts
run.json                 # run specification
status.json              # terminal collector status
download-complete.json   # terminal download verification scope
checksums.json           # original collector file manifest
inputs/                  # retained materials and related metadata, where present
```

Use `(run_id, trial_id)` as the observation key: matched model runs can share
trial IDs. A raw record retains its trial and result, including prompt, economic
facts, raw response text, status/parsed fields, requested settings, and available
provider metadata. Read compressed files with Python `gzip.open(path, 'rt',
encoding='utf-8')`; unpacking gigabytes of working journals is unnecessary.

The transfer collector's legacy `inputs/stimuli.json` is a default-data copy.
Use `inputs/actual-stimuli.json`, `inputs/MATERIAL_PROVENANCE.json`, the exact
raw prompts, and the protocol-bound data hash for the actual transfer materials.
Do not overwrite the historical artifact to hide that provenance issue.

Selected source modules and entrypoints:

| File | Responsibility |
|---|---|
| `auspicious/core.py`, `stimuli.py`, `protocol.py` | Trial construction, materials, protocol and pairing rules |
| `auspicious/gemini.py`, `cloud.py`, `budget.py` | Provider transport, cloud worker, request/budget accounting |
| `auspicious/finqa.py`, `finqa_cloud.py` | Bounded benchmark interpreter/scorer and collector |
| `auspicious/analysis.py`, `validation.py` | Metrics, matching, weighting, and response validation |
| `scripts/analyze_validation_campaign.py` | Completed-roster checks and final descriptive tables |
| `scripts/verify_finqa_predictions.py`, `verify_original_recovery.py` | Retained prediction audit and exact preservation of 14,800 recovered records |
| `scripts/plot_validation_campaign.py` | Twelve SciencePlots/Matplotlib/Seaborn figures from verified tables |
| `scripts/build_publication_visuals.py`, `Build-PublicationVisuals.ps1` | Four explanatory visuals and captioned combined figure book |
| `scripts/build_paper_assets.py`, `verify_paper_claims.py` | Numeric source-to-LaTeX trace and checks |
| `scripts/Build-TwoColumnPaper.ps1`, `inspect_publication_layout.py` | Two-pass manuscript build, claim checks, page previews and two-column geometry audit |
| `scripts/build_quality_report.py` | Quality Markdown/LaTeX from explicit ratings JSON |
| `scripts/validate_final_delivery.py`, `package_final_campaign.py` | Document/data validation and verified ZIP packaging |

Additional retained material is in [collector-sources/](research/collector-sources/),
[study preparation and review history](research/history/), the
[editable presentation ZIP](research/packages/), and the
[complete workspace archive index](research/publication/WORKSPACE_INDEX.json).

Other tables expose factor margins (`subgroups.csv`, `language_festival.csv`),
within-scenario estimates (`scenarios.csv`), condition levels (`levels.csv`),
failed-output details (`failure_audit.csv`, `exclusions.csv`), and benchmark
item/program diagnostics. Filter by dataset, split, contrast, metric, and factor
columns; never pool these rows as if they were independent experiments.

## 6. Every result table and how to read it

All 27 tables below are in `research/tables/final/`.
[ANALYSIS_MANIFEST.json](research/tables/final/ANALYSIS_MANIFEST.json) binds their
exact bytes to input snapshots and analysis/scoring source identities.

| Table | Purpose |
|---|---|
| [effects.csv](research/tables/final/effects.csv) | Main contrasts by dataset, split, comparison and endpoint |
| [exclusions.csv](research/tables/final/exclusions.csv) | Structural/task-matching exclusion diagnostics |
| [failure_audit.csv](research/tables/final/failure_audit.csv) | Exact unsuccessful-response diagnostics |
| [festival_persona.csv](research/tables/final/festival_persona.csv) | Occasion/profile/cue cells |
| [finqa_by_steps.csv](research/tables/final/finqa_by_steps.csv) | Declared post-hoc reference-operation-count strata |
| [finqa_items.csv](research/tables/final/finqa_items.csv) | Per-item program execution and reference matching |
| [finqa_model_comparisons.csv](research/tables/final/finqa_model_comparisons.csv) | Matched comparisons on the same benchmark items |
| [finqa_scale_candidates.csv](research/tables/final/finqa_scale_candidates.csv) | Post-hoc numeric scale candidates; no adjusted credit |
| [finqa_summary.csv](research/tables/final/finqa_summary.csv) | Per-model planned denominator, executability and execution matches |
| [interactions.csv](research/tables/final/interactions.csv) | Matched profile/cue interaction contrasts |
| [language_festival.csv](research/tables/final/language_festival.csv) | Language-by-occasion contrasts for the supplied draft translations |
| [levels.csv](research/tables/final/levels.csv) | Valid-output condition levels; not substituted for paired contrasts |
| [model_comparisons.csv](research/tables/final/model_comparisons.csv) | Prompt-matched model-variant differences |
| [original_followup_comparison.csv](research/tables/final/original_followup_comparison.csv) | Matched original versus follow-up tasks |
| [planned_bounds.csv](research/tables/final/planned_bounds.csv) | Bounded-completion ranges including all planned pair identities |
| [quality_summary.csv](research/tables/final/quality_summary.csv) | Recorded/valid outputs and supplied-fact violations |
| [scenario_catalog.csv](research/tables/final/scenario_catalog.csv) | Scenario IDs, authored situation/goal context and design descriptors |
| [scenarios.csv](research/tables/final/scenarios.csv) | Per-scenario contrasts; descriptive heterogeneity |
| [seed_effects.csv](research/tables/final/seed_effects.csv) | Contrasts for each requested replicate |
| [seed_summary.csv](research/tables/final/seed_summary.csv) | Cue movement versus identical-neutral sampling movement |
| [seed_tasks.csv](research/tables/final/seed_tasks.csv) | Within-task sampling diagnostics |
| [subgroups.csv](research/tables/final/subgroups.csv) | Language, profile, role, cue and template margins |
| [timing_control_bounds.csv](research/tables/final/timing_control_bounds.csv) | Planned-pair bounded-completion ranges for timing controls |
| [timing_controls.csv](research/tables/final/timing_controls.csv) | Paired timing contrasts by cost, priority, occasion and profile |
| [timing_levels.csv](research/tables/final/timing_levels.csv) | Valid-output levels, instruction violations and stipulated costs |
| [validity.csv](research/tables/final/validity.csv) | Overall structured-response/status accounting |
| [validity_by_factor.csv](research/tables/final/validity_by_factor.csv) | Validity/missingness by design factor |

Select the intended `dataset`, `split`, `contrast` and `metric`, then any factor
columns that define the cell. Do not pool table rows as independent observations.
The original main comparison uses `vertex-flash-full-20261024`, `test`,
`event_minus_neutral`. `gold_pct` contrasts are already percentage points;
`buy_now` contrasts are proportions multiplied by 100 for displayed pp;
`timing_days` is in days. Complete pairs, scenario support and failed/planned
identities remain distinct denominators.

Aggregation averages available requested replicates within task/template,
templates within cells, cells within scenarios and scenarios equally. Missing
outputs are retained but are not assigned zero effects. Planned support bounds
are bounded completions of this corpus, not confidence intervals. Refer to the
paper's Analysis section for exact endpoints and weighting.

## 7. Every figure and its source

All listed statistical stems have `.pdf`, `.svg` and 300 dpi `.png` exports in
`research/figures/final/`. Explanatory stems have the same formats in
`research/figures/diagrams/`, plus editable `.tikz`, `.tex`, `.dat` or `.gv` sources
where applicable. The paper's figure numbers below refer to the current 15-page
edition; the separate figure collection arranges explanations first.

| Paper figure | File stem / vector PDF | What it shows | Input |
|---:|---|---|---|
| 1 | [00_graphical_abstract](research/figures/diagrams/00_graphical_abstract.pdf) | Matched task, baseline reversal and delay permission | effects, timing_controls; analysis denominator |
| 2 | [13_study_design](research/figures/diagrams/13_study_design.pdf) | Four stages of matched experimental construction and scoring | campaign/protocol and retained pipeline |
| 3 | [14_baseline_comparison](research/figures/diagrams/14_baseline_comparison.pdf) | Immediate-implementation sign reversal across baselines | effects; exact PGFPlots .dat values |
| 4 | [01_primary_contrasts](research/figures/final/01_primary_contrasts.pdf) | Corpus means and all four scenario means, two endpoints | effects, scenarios |
| 5 | [02_primary_timing](research/figures/final/02_primary_timing.pdf) | Original timing by stated profile and occasion | festival_persona |
| 6 | [03_model_replication](research/figures/final/03_model_replication.pdf) | Matched Pitru Paksha timing across the three variants | festival_persona |
| 7 | [06_sampling_variation](research/figures/final/06_sampling_variation.pdf) | Absolute cue movement alongside identical-neutral sampling movement | seed_summary |
| 8 | [04_timing_controls](research/figures/final/04_timing_controls.pdf) | Cost by priority controls on 3.8 Flash | timing_controls |
| 9 | [10_finqa_benchmark](research/figures/final/10_finqa_benchmark.pdf) | Reference matches, executable nonmatches and nonexecutables | finqa_summary |
| 10 | [15_reproducibility_pipeline](research/figures/diagrams/15_reproducibility_pipeline.pdf) | Retained artifact and verification flow | retained pipeline; conceptual schematic |
| 11 | [05_seed_stability](research/figures/final/05_seed_stability.pdf) | Gold contrasts for three requested replicates, shared scale | seed_effects |
| 12 | [07_language_festival](research/figures/final/07_language_festival.pdf) | Language/occasion sensitivity on draft materials | language_festival |
| 13 | [08_transfer_scenarios](research/figures/final/08_transfer_scenarios.pdf) | Aligned outcome rows across all 24 new English contexts | scenarios |
| 14 | [09_transfer_timing](research/figures/final/09_transfer_timing.pdf) | New-context timing by profile and occasion | festival_persona |
| 15 | [11_financial_compliance](research/figures/final/11_financial_compliance.pdf) | Status and supplied-fact compliance counts as a ruled table | quality_summary |
| 16 | [12_finqa_reference_length](research/figures/final/12_finqa_reference_length.pdf) | Explicitly post-hoc reference-program length breakdown | finqa_by_steps |

[FIGURE_MANIFEST.json](research/figures/final/FIGURE_MANIFEST.json),
[PLOT_DATA_TRACE.json](research/figures/final/PLOT_DATA_TRACE.json) and
[LAYOUT_AUDIT.json](research/figures/final/LAYOUT_AUDIT.json) bind statistical
exports, row selections, source hashes and physical label bounds.
[DIAGRAM_MANIFEST.json](research/figures/diagrams/DIAGRAM_MANIFEST.json) and
[VISUAL_DATA_TRACE.json](research/figures/diagrams/VISUAL_DATA_TRACE.json) do the
same for explanations and their numeric lookups. The combined book is also hashed.

Matplotlib/SciencePlots and annotated Seaborn heatmaps produce the statistical
plots; svgwrite/CairoSVG, TikZ, PGFPlots and Graphviz produce the explanations.
PDF/SVG outputs retain vector content. No error bars imply population uncertainty;
open scenario points and requested-seed points are descriptive support. The
[visual-design record](research/reproducibility/VISUAL_DESIGN.md) documents scales,
type sizes, labels and presentation changes.

## 8. Reproduce, verify, or rebuild offline

Use Python 3.12 in Linux/macOS or WSL because core locking imports `fcntl`.
Install the pinned analysis/figure dependencies, then run checks from the clone:

```sh
python -m pip install -r research/reproducibility/requirements-analysis.txt
python -B scripts/analyze_validation_campaign.py --check-ready
python -B scripts/verify_paper_claims.py
python -m unittest discover -s tests
```

These commands launch no experiments. `--check-ready` checks terminal-roster
metadata, not every raw byte or benchmark decision. The claim checker validates
1,057 traced values and 310 referenced result keys against the 27 frozen tables.
The retained full offline suite log records 224 passing tests. Follow
[REPRODUCE.md](research/reproducibility/REPRODUCE.md) for raw recovery, benchmark,
analysis, figure and document rebuild steps and their dependency order.

To rebuild the paper alone with the included vector figures, run twice from
`research/paper/`:

```sh
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Paper paper.tex
```

On Windows with WSL Python and native MiKTeX, use
`scripts/Build-TwoColumnPaper.ps1`, with `-SkipFigures` for manuscript-only work
and `-WslPython` / `-WslDistro` for your environment. The helper resolves the
actual clone path. TeX needs mathptmx, booktabs, microtype, TikZ and PGFPlots;
figure builds also need Graphviz, Cairo and the pinned Python packages.

`inspect_publication_layout.py` renders all current pages and audits page and
body-column geometry. `VISUAL_REVIEW.json` records actual inspected files;
automated geometry alone is not visual inspection. A rebuilt PDF requires fresh
inspection and validation before replacing a frozen delivery. Manifest timestamps
and PDF/font bytes can change while numeric CSV results remain identical.
Do not claim inspection simply by passing `--record-visual-review`.

For documentation-only changes, check links and update the guide/README; do not
regenerate the frozen paper or alter its historical receipt. New publication
checks and upload receipts live under `research/publication/` separately.

## 9. Private cloud lineage and handoff rules

| Resource | Location |
|---|---|
| GCP project | `mahurat-research-20261022` |
| Private bucket | `gs://mahurat-research-20261022-results` |
| Original collector objects | `gs://mahurat-research-20261022-results/runs/<run_id>/` |
| Previous publication backup | `gs://mahurat-research-20261022-results/research/computational-validation-20261024/publication/99560ef0a870dab15a9b1d02091e72a135073cfb/` |
| Original completed backup | Exact paths/generations in [original delivery receipt](research/deliveries/20261024-original-computational-study.json) |
| Repository archive | [Release assets and restore guide](research/publication/README.md) |

The older GCP publication backup has ten independently verified delivery objects;
its receipt records their original size, SHA256, remote CRC32C and generation.
It does not claim to contain the newer two-column presentation. Repository
publication is recorded separately. GCP credentials are unnecessary for analyses
of the data committed here or downloaded from the repository release.

Collection ran independently on Cloud Run. The original worker reached its
memory limit, and a recovery preserved all 14,800 saved records exactly before
completion; [ORIGINAL_RECOVERY_AUDIT.json](research/validation/ORIGINAL_RECOVERY_AUDIT.json)
records that proof. The periodic `MahuratResearch-20261024` task was retired.
Do not restart collection, watchers, sync tasks or infrastructure to inspect the
completed results. Some historical scripts can incur new calls/charges.

Keep these distinctions:

- The scientific campaign excludes engineering preflights; failures and all planned denominators stay visible.
- Collector commits and immutable images differ from final analysis/plotting commits. [Collector archives](research/collector-sources/) and frozen run metadata are authoritative.
- Exact raw scientific files and all their original checksum manifests are preserved. Some redundant bulk downloads have different verification scopes; read the receipts.
- `.gitattributes` preserves exact bytes of hash-bound evidence, tables, figures and generated paper assets. Do not normalize those files to remove whitespace.
- Repository publication of the completed work is authorized. Preserve focused commits, use normal pushes to the upstream research branch, and keep researcher review visible. Do not rewrite or squash the provenance history.
- The named author edition uses the explicitly supplied Arnav Panda and Amrit Lahari names. The anonymous review edition remains preserved. No affiliation or contribution roles are inferred, and no external journal submission is declared.
- A presentation or documentation update creates no new observations, independent review, population inference or change in the quality score.
- New scientific collection needs its own plan, source/image provenance, run IDs and denominators; it must not alter this completed campaign.

### Publishability review alignment (2 November 2026)

[RESPONSE.md](research/review-response/RESPONSE.md) maps the supplied review to
specific changes and remaining empirical work. The supplied alternate 16-page
PDF and review are preserved byte-for-byte under
[review-response/inputs/](research/review-response/inputs/); they are historical
inputs, not the revised submission PDF. The review's aggregate-only evidence
concern applied to that separate source package. The repository's completed raw
campaign is now replayed and exposed through
[REANALYSIS_VERIFICATION.json](research/review-response/evidence/REANALYSIS_VERIFICATION.json).

The new evidence directory contains one scored row for each of 47,352 planned
observations, 38,936 complete weighted-pair traces, every cohort's exact settings,
planned/observed support, request repeatability and scenario-deletion diagnostics.
All 27 final CSVs are byte-identical to the frozen results. Timing's baseline
reversal survives every original scenario deletion; the small gold-allocation
mean can change sign. Deletion ranges are descriptive sensitivity, not confidence
intervals. The original corpus still has only four inspected principal contexts.

The new paper emphasizes timing and assigned preferences. It distinguishes
ordinary-day information from omission, identifies advisor role in timing controls
and advisor/t1/two repeats in the transfer cohort, and moves FinQA detail into the
supplement. It states the 1%-per-day cost, order confounding, forced-decision schema,
unreviewed translations and same-provider coverage. The
[prospective validation plan](research/review-response/PROSPECTIVE_VALIDATION.md)
is explicitly uncollected. Its block-order and graded-permission design is now
implemented as `auspicious build-permission` / `preflight-permission` /
`analyze-permission` (see the README), with a collection gate that requires
attributable finance and English-clarity approvals. No independent review, new
model family or ordering result is fabricated.

`python -B scripts/verify_publishability_evidence.py --rerun` uses POSIX Python
and writes isolated reanalysis outputs; it does not replace frozen tables.
`python -B scripts/build_submission.py` builds the official ACL review main and
supplement, checks numeric sources and page budget, and renders previews.
[BUILD_VALIDATION.json](research/submission/BUILD_VALIDATION.json) and the
separate visual review bind the actual new PDFs. The anonymous package transforms
infrastructure identifiers and rebuilds derivative provenance hashes; the exact
scientific prompts, responses and unsuccessful statuses are retained. Its own
raw replay must reproduce all 27 CSVs before distribution. Authentic identifying
collector provenance remains in the original repository and historical release.

## 10. Original workstation and archive paths

The original parent workspace was `C:\Users\amrit\research-papers\mahurat`.
Its linked worktrees were `auspicious-research/` (this research branch),
`auspicious-full-study/` (original collector at `231e0cc`),
`auspicious-investors/` (earlier cloud framework and bulk `results/`) and
`auspicious-audit/` (earlier audit fixes). Native Windows Git resolves those
linked-worktree `.git` paths; WSL Git does not. Fresh clones are ordinary clones
and do not require this machine layout.

The workspace release retains those original folder names and their files.
Read [WORKSPACE_INDEX.json](research/publication/WORKSPACE_INDEX.json) for exact
paths and hashes and use [archive_workspace.py](scripts/archive_workspace.py)
to verify or restore them. Git metadata, virtual environments, bytecode caches
and the archive's own output are the explicit exclusions. Every scientific,
preparation, historical-delivery, working-data and rendering file is accounted
for. Repository publication receipts written after the snapshot remain in Git.
