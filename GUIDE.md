# MAHURAT: repository roadmap for new agents

This is the handoff guide for the completed computational study of calendar
wording, stated client observance, and Gemini financial recommendations. Read
this before changing the analysis or manuscript. Paths below are relative to
this repository unless marked as workspace or cloud paths.

## 1. Start here

The current research worktree is:

```text
C:\Users\amrit\research-papers\mahurat\auspicious-research
Branch: research/validation-and-paper
```

The computational experiment is complete. All 47,352 planned scientific
observations are accounted for, including unsuccessful outputs. The latest
delivered edition has a **15-page anonymous two-column paper**, a **three-page research
quality assessment**, and a **16-page figure book**. There is no remaining
generation job to launch for this completed campaign.

Read these files in order:

1. [Latest delivery receipt](research/DELIVERY.json): exact delivered revision,
   local destination, source-bundle hash, and preservation of the previous full archive.
2. [Research paper](research/paper/Mahurat_Paper.pdf): methods, findings, caveats,
   references, and figures. [LaTeX source](research/paper/paper.tex).
3. [Quality assessment](research/paper/Research_Quality_Report.md): evidence-based
   strengths, weaknesses, and the explicit subjective rating rubric.
4. [Campaign roster](research/campaign.json) and
   [analysis manifest](research/tables/final/ANALYSIS_MANIFEST.json): which runs
   count and which exact data/code/table bytes produced the results.
5. [Reproduction guide](research/reproducibility/REPRODUCE.md): offline commands
   and document/figure build dependencies.

The root [README](README.md) describes the general framework and CLI, including
example models/configurations. The completed study's actual model names and
settings come from the campaign, frozen run specifications, and retained records.

## 2. Workspace, worktrees, and delivered files

The parent workspace is `C:\Users\amrit\research-papers\mahurat`.

| Workspace directory | Purpose |
|---|---|
| `auspicious-research/` | Current analysis, raw evidence in Git, figures, paper, reports, and this guide |
| `auspicious-full-study/` | Original full-study collector at `231e0cc14c719cb860b8f7b1f01a7eca11fef9fe`; preserve its historical source identity |
| `auspicious-investors/` | Earlier cloud integration worktree; its ignored `results/` contains large downloaded run folders and working journals |
| `auspicious-audit/` | Earlier audit-fix worktree |
| `research-deliverables/two-column-edition/` | Current two-column paper, revised vector figures, source bundle, and local receipt |
| `research-deliverables/publication-edition/` | Preserved previous 31-page paper and full research archive |
| `research-deliverables/final-computational-study/` | Previous completed computational delivery, before the visual revision |

These are linked Git worktrees. Use native Windows Git for Git operations in
this workspace; WSL Git cannot resolve these worktrees' Windows `.git` paths.
Use `git worktree list` and `git status --short` to establish current state.

The latest standalone deliverables are:

```text
../research-deliverables/two-column-edition/
  Mahurat_Paper.pdf
  Research_Quality_Report.pdf
  Research_Quality_Report.md
  Research_Figures.pdf
  Graphical_Abstract.pdf             # also SVG and PNG
  Mahurat_Two_Column_Source.zip
  SHA256SUMS.json
  READ_ME_FIRST.md
  DELIVERY.json
```

The new source bundle contains LaTeX, vector sources/exports, plotting code and
frozen CSV rendering inputs. It does not duplicate raw observations. The previous
full publication ZIP in `../research-deliverables/publication-edition/` is
185,725,871 bytes and contains 535 members. Its SHA256 is
`761bf390cdb00982bef18be00578c2e7314a412c4eaf655ad364a2bf5c0b6983`.
It contains the retained scientific data, repository snapshot, reports, sources,
and five separately pinned collector source archives. In the ZIP, the repository
is under `repository/` and collector sources are under `collector_sources/`.

The visual-edition artifact commit is `99560ef`; its delivery receipt was committed
at `304e89e`. These identify that delivery, not a requirement that future HEAD
stay there. Subsequent documentation may be newer than the preserved ZIP.

Older files named `Mahurat_Research_Results.zip` or `Mahurat_Research_Report.pdf`
directly under `research-deliverables/` belong to a different, original-study
reporting workflow. Use the two-column-edition directory for the latest paper.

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
| [research/DELIVERY.json](research/DELIVERY.json) | Latest delivery receipt, exact hashes, private cloud object generations |
| [research/deliveries/](research/deliveries/) | Preserved original and publication-edition delivery receipts |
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
| `runs/`, `results/`, `artifacts/` | Ignored working/cache/build locations; not substitutes for tracked scientific evidence |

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

Other tables expose factor margins (`subgroups.csv`, `language_festival.csv`),
within-scenario estimates (`scenarios.csv`), condition levels (`levels.csv`),
failed-output details (`failure_audit.csv`, `exclusions.csv`), and benchmark
item/program diagnostics. Filter by dataset, split, contrast, metric, and factor
columns; never pool these rows as if they were independent experiments.

## 6. Check or rebuild without new API calls

Use Python 3.12 in a POSIX environment for analysis; core code imports `fcntl`.
The tested local Python is:

```text
/home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3
```

From PowerShell in the research worktree, these checks launch no experiment:

```powershell
wsl -d Ubuntu -- /home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3 -B scripts/analyze_validation_campaign.py --check-ready
wsl -d Ubuntu -- /home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3 -B scripts/verify_paper_claims.py
```

`--check-ready` checks roster/terminal-archive readiness metadata. It is not a
replacement for all raw-data and scoring audits. The claim checker writes its
validation JSON. The [reproduction guide](research/reproducibility/REPRODUCE.md)
gives the full audit/rebuild sequence; use it rather than launching collectors.
The core suite is `python -m unittest discover -s tests` in the POSIX environment.

Rebuilding tables/figures is an intentional mutation: manifests may gain fresh
timestamps and PDFs may gain different font/build bytes. Numeric CSV identity
is the reproducibility target. If changing the paper or figures, regenerate the
appropriate assets, compile twice, inspect the resulting pages, update the
actual visual-review record, and rerun the final validation before packaging.
Do not assert visual review by merely passing `--record-visual-review`.

TeX uses native MiKTeX in this workspace. Graphviz `dot`, Cairo, the pinned
Python libraries, and TikZ/PGFPlots are needed for the visual build. Details and
commands are in the reproduction guide. Current validation checks 27 table
hashes, 1,057 traced numeric values, 310 referenced result keys, document
anonymity/reference/layout checks, figure/data hashes, and retained audits.

## 7. Cloud locations and handoff rules

| Resource | Location |
|---|---|
| GCP project | `mahurat-research-20261022` |
| Private bucket | `gs://mahurat-research-20261022-results` |
| Original run objects | `gs://mahurat-research-20261022-results/runs/<run_id>/` |
| Latest publication backup | `gs://mahurat-research-20261022-results/research/computational-validation-20261024/publication/99560ef0a870dab15a9b1d02091e72a135073cfb/` |
| Earlier completed backup | Exact object paths are in `research/deliveries/20261024-original-computational-study.json` |

The prior publication backup contains ten verified delivery objects; its receipt
records sizes, local SHA256 values, remote CRC32C checks, and object generations.
The newer two-column presentation is delivered locally; this older cloud backup
does not contain it. Bucket public-access prevention was enforced at that delivery. No credentials are
needed to analyze the tracked evidence; use the existing authenticated GCP
environment only for a task that actually needs cloud access.

Collection previously ran independently of the PC in Cloud Run jobs. The
periodic local task `MahuratResearch-20261024` was retired after completion.
Do not restart `Start-ValidationCampaign.ps1`, cloud workers, or collection/sync
watchers just to inspect results. They are historical operational tools and
some can incur new charges or alter working artifacts.

Preserve these distinctions when taking over:

- Collector source/image identities differ from the newer analysis revision.
  Read the pinned identities; never resume saved scientific data with changed code.
- The original OOM recovery preserved all 14,800 saved records exactly; its proof
  is in `research/validation/ORIGINAL_RECOVERY_AUDIT.json`.
- Scientific archive verification covers every SHA256-listed artifact. Some
  original download receipts explicitly separate that proof from redundant,
  unlisted bulk-prefix transfers. Read their scope before claiming bulk completion.
- `.gitattributes` preserves exact bytes of checksum-bound evidence, CSV tables,
  figures and generated paper assets. Do not normalize them to remove whitespace.
- The user requested an **anonymous manuscript** and gradual **local Git commits**.
  Do not add author identities, publish, submit, or push remotely without a new
  instruction. Supporting private provenance is not publicly anonymized data.
- A visual update does not create new evidence. Keep methodological limitations,
  failures, post-hoc diagnostic labels, and the original protocols visible.
- New scientific work should have its own explicit plan, run IDs and provenance;
  preserve the completed campaign and its delivered archives.

For a documentation-only change, update the guide/links and check them; there
is no need to regenerate the research artifacts or replace a delivered ZIP.
