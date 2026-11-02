# Reproduce the computational study

For the November 2 review-aligned edition, start with
[the submission guide](../submission/README.md). Its anonymous package contains
the complete scientific raw evidence and supports offline replay of all 27 tables.
`python -B scripts/verify_publishability_evidence.py --rerun` regenerates the
completed analysis into an isolated directory and exposes additional trace and
scenario-sensitivity artifacts. `python -B scripts/build_submission.py` builds
the new ACL-format main/supplement. Both leave the frozen October 24 edition
below intact. New experiments in the prospective validation plan are uncollected.

The preserved October 24 presentation is the **15-page two-column edition**. It retains the
completed analysis and all sixteen figures; the previous 31-page delivery remains
preserved in `research-deliverables/publication-edition/` in the parent workspace.
The current standalone delivery is `research-deliverables/two-column-edition/`.
Its source ZIP contains rendering code, LaTeX, figures and frozen numeric tables;
the earlier full research archive retains the raw responses and collector sources.

On this Windows/WSL workstation, rebuild figures and compile the paper twice with:

```powershell
./scripts/Build-TwoColumnPaper.ps1
```

Use `-SkipFigures` when only the manuscript changes. This helper checks numeric
claims and rejects unresolved references, missing glyphs and overfull boxes.
It does not claim a visual review. After compiling, render and audit all pages:

```text
python -B scripts/inspect_publication_layout.py
```

The resulting `runs/two-column-review/` contains full page previews, contact
sheets and `LAYOUT_REPORT.json`. The audit checks actual 10 pt body text against
the column gutter, with 2.5 pt tolerance for microtype's optical margins, as well
as page boundaries and nearly empty pages. Read the rendered pages separately.

Collection runs are finite, frozen datasets. The scripts below make no model
calls and require no GCP credentials. Do not rerun cloud launchers to reproduce
tables: that would incur new charges and sample new hosted-model responses.

Use Python 3.12 on Linux/macOS, or WSL Ubuntu on Windows, with the recorded
plotting/PDF versions in `requirements-analysis.txt`. The core imports POSIX
`fcntl` file locking, so these analysis commands require a POSIX environment;
native Windows Python is not the tested execution path. At the repository root:

```text
python -m pip install -r research/reproducibility/requirements-analysis.txt
python -B scripts/analyze_validation_campaign.py --check-ready
python -B scripts/verify_finqa_predictions.py
python -B scripts/verify_original_recovery.py
python -B scripts/analyze_validation_campaign.py
python -B scripts/plot_validation_campaign.py
python -B scripts/build_publication_visuals.py
python -B scripts/build_paper_assets.py
python -B scripts/export_paired_examples.py
python -B scripts/verify_paper_claims.py
python -B scripts/build_quality_report.py
```

Final analysis refuses incomplete rosters, absent verified terminal downloads,
changed compressed/raw hashes, duplicate trial IDs, changed prompts, structural
exclusions, ambiguous task matches, or mixed model-version strata. The pilot
golden check is separately available:

```text
python -B scripts/analyze_validation_campaign.py --pilot-check
```

Read `research/campaign.json`, each run specification and the two frozen
protocols to distinguish the original study, the post-interim follow-up and the
prospective scenario extension. Engineering preflights are archived for audit
but excluded by the explicit analysis roster. The designated original test
partition had already been inspected; its name does not imply fresh held-out
confirmation. Repeated seeds, prompt variants and model versions do not create
additional independent scenarios.

Each evidence folder contains deterministic gzip JSONL files with the exact raw
responses and exact trial roster. Python's `gzip.open(..., 'rt', encoding='utf-8')`
reads them directly. Trial prompts and result fields retain unsuccessful outputs.
The tuple `(run_id, trial_id)` identifies an observation: matched models can
intentionally share a trial ID. The final tables retain planned denominators,
complete-pair counts and support bounds rather than discarding failures silently.

The main collection source and each follow-up collector have separate pinned Git
commits and image digests. The final analysis source can be newer; its module
hashes are recorded in `ANALYSIS_MANIFEST.json`. This separation is intentional.
The transfer collector's legacy `inputs/stimuli.json` is a default-data copy;
`inputs/actual-stimuli.json` and `MATERIAL_PROVENANCE.json` preserve the correct
protocol-bound source without replacing the original artifact. The exact raw
prompts, review-context sidecars and canonical data hash are authoritative.

The archive includes the public FinQA data and its original MIT license. Our
score is execution-answer matching on the deterministic 200-item subset, with
all errors/invalid programs incorrect. It is not symbolic program equivalence
or an official full-test leaderboard score. `verify_finqa_predictions.py` also
compares each retained prediction with four reviewed pure functions from the
pinned upstream evaluator. No upstream command-line code is executed.

The anonymous manuscript was written after all planned data, scoring checks and
analyses were complete. Its source is `research/paper/paper.tex`; the quality
report is rendered from `QUALITY_RATINGS.json`. With a TeX distribution installed,
run each command twice from `research/paper/` to resolve references:

```text
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Paper paper.tex
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Research_Quality_Report Research_Quality_Report.tex
```

MiKTeX 26.2 with package installation disabled produced the delivered PDFs.
The two-column edition uses Matplotlib/SciencePlots with 7–8 pt sans-serif plot
type at actual publication size, annotated Seaborn heatmaps, an svgwrite abstract,
a TikZ setup diagram, a PGFPlots baseline plot and a compact Graphviz pipeline.
Wide figures are 7 inches; column figures are 3.35 inches. Plot titles and caveats
are in the manuscript captions; the separate figure book also supplies captions.
The manuscript uses 10 pt Times, two columns, a full-width title/abstract and
booktabs tables. All figures are editable vector sources with PNG previews.
Outcome values, limitations, analysis inputs and quality scores are unchanged.

After the Python visual preparation above, compile these two files from
`research/paper/`, writing their PDFs into `runs/publication-diagrams/`:

```text
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=../../runs/publication-diagrams ../figures/diagrams/13_study_design.tex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=../../runs/publication-diagrams ../figures/diagrams/14_baseline_comparison.tex
```

Create that output directory first. Back at the repository root, run
`python -B scripts/build_publication_visuals.py --finalize` to crop the compiled
diagrams, export their SVG/PNG previews, and assemble `Research_Figures.pdf`:
four explanations followed by twelve statistical figures. Windows/WSL users
can use `scripts/Build-PublicationVisuals.ps1` for this complete visual build.
Other environments need the Graphviz `dot` executable, Cairo, Liberation fonts,
and a TeX distribution containing TikZ, PGFPlots and microtype. Version and source
hashes are in the numeric and diagram manifests. Compile the manuscript after
finishing this visual build.

`FINAL_VALIDATION.json` records the checked artifact hashes, PDF checks, numeric
claim trace, offline tests and AI-assisted visual inspection. It applies to the
delivered files; regenerate the validation after changing or rebuilding them.
After checking the figures and the representative PDF pages yourself, use
`python -B scripts/validate_final_delivery.py --record-visual-review` to verify
the checked data, source, numeric, figure and document hashes offline. The flag
records an inspection that has actually taken place; it is not an automated
semantic review or an independent human review.
The current `VISUAL_REVIEW.json` records the exact reviewed PDF/PNG hashes and
page list. A rebuilt edition requires its own actual inspection and review file.
Model/cloud libraries are unnecessary for the descriptive tables and figures.

Byte-for-byte output identity is expected for derived numeric tables given the
same Python environment. Manifests contain fresh timestamps, and PDF rendering
can vary by TeX/font installation. Every delivered artifact is separately hashed.
These artifacts are a private research delivery; no public data release, human
study, independent material validation or external preregistration is implied.
