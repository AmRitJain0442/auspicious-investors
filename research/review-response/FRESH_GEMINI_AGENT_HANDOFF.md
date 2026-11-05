# Prompt for the next MAHURAT analysis and manuscript agent

Take over the MAHURAT project and finish the fresh Gemini data analysis, figures,
research paper, supplement and coauthor review package. Execute the work, verify
it and publish focused commits. Read the repository's `GUIDE.md` first. This
prompt and the frozen protocols govern the new edition; older handoff documents
describe previous editions and can contain superseded collection status.

## Workspace and authoritative locations

Repository, on `main`:
`C:\Users\amrit\research-papers\mahurat\auspicious-research`

GitHub: `https://github.com/SudoPanda2610/auspicious-investors.git`

**Canonical fresh results:**
`C:\Users\amrit\research-papers\mahurat\auspicious-research\V2 results\fresh-gemini-20261105`

**Canonical fresh outputs:**
`C:\Users\amrit\research-papers\mahurat\auspicious-research\V2 outputs\fresh-gemini-20261105`

Workspace-root mirrors, which can lag during downloads:
`C:\Users\amrit\research-papers\mahurat\V2 results\fresh-gemini-20261105`
and
`C:\Users\amrit\research-papers\mahurat\V2 outputs\fresh-gemini-20261105`.

Use the repository copies as authoritative. In the results directory:

- `CAMPAIGN.json`: all scientific and smoke run IDs, exact specifications,
  planned counts, models, collector revisions and immutable images.
- `COLLECTION_PLAN.json`, `ANALYSIS_CAMPAIGN.json`: collection rules and fresh-ID
  mapping for the 47,352-observation recollection analysis.
- `evidence/<run_id>/records.jsonl.gz`, `trials.jsonl.gz`, `snapshot.json`:
  archived responses, full rosters, counts, hashes and completeness. An existing
  directory may still contain a partial checkpoint; verify it individually.
- `per-run-analysis/<run_id>/`: downloaded cloud analyses.
- `per-run-analysis/v2-permission-20261105/permission-analysis/`: permission
  `levels.csv`, `contrasts.csv`, `order_effects.csv`, `accounting.json`, available
  after that run finishes and downloads.
- `tables/ANALYSIS_MANIFEST.json` and the CSVs: complete recollection analysis,
  produced only after the collection/download gates pass.

In the outputs directory, read `latest-status-batch.json`, `status/`,
`deployments/`, build/context receipts, `offline-tests.log`,
`SCIENTIFIC_JOB_SUBMISSIONS.json`, `FIRST_FRESH_RESPONSE_PROOF.json`,
`FIRST_PERMISSION_RESPONSE_PROOF.json` and the local sync task receipts.

Complete original cloud exports, SQLite journals and ZIPs are retained at
`gs://mahurat-research-20261022-results/runs/<run_id>/` and downloaded into the
ignored `runs/fresh-gemini-20261105/collected/` cache. GCP project:
`mahurat-research-20261022`; Cloud Run region: `us-central1`. Explicitly select
this project; the workstation's default gcloud project can be different.

## Collection status and safeguards

There are **56,568 planned scientific observations**: all **47,352** prior
observations recollected using the updated code, plus **9,216** new permission /
block-order trials. Exclude **all 444 engineering-smoke observations**.

Last cloud check: **6 November 2026, 00:15 IST**
(`2026-11-05T18:45:37Z`): 54,777 recorded. The ten recollection cohorts had
finished; permission collection was at 7,425/9,216. The main 28,800-trial run
had one error and two invalid outputs. These are retained, not repaired.
This is a timestamped snapshot: refresh it before making any status claim.
The complete fresh analysis manifest did not yet exist at that check.

All scientific runs use collector commit
`07b1f558c6b686db5d11c41f3dda775995a113ec` and image digest
`sha256:443e4f03105b5cc4ccc708b76356cad1dd89f1308a82c6ec93116ef9098b336c`.
Some earlier engineering checks use a preceding image; the campaign records
the difference. Actual new responses and their collector identity were verified.

The user explicitly authorized **"Collect as unreviewed exploratory data"**.
Read `research/protocols/fresh-gemini-v2-permission-authorization.json`,
`fresh-gemini-v2-20261105.json` and `permission-analysis-plan.json`.
The exception is bound to the exact materials. Analyze/report these data as
exploratory while preserving draft status, absent independent reviews and the
independent-review rule's `empirical_use_permitted: false`. It is not smoke data
and is not expert approval, independent validation or external preregistration.

**Do not start the whole collection again.** Existing cloud jobs are active or
completed. Do not regenerate invalid/error responses selectively, alter the
frozen design, or duplicate completed requests. Any infrastructure recovery must
preserve saved responses, specifications, budget limits and provenance.

## First actions

From the repository root:

```powershell
python -B scripts/fresh_gemini_status.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Sync-FreshGeminiCampaign.ps1 -Publish
```

The per-user task `MahuratV2Fresh-20261105` performs verified downloads,
archiving, workspace mirroring and progress commits every ten minutes and at
logon. It removes itself after complete collection and successful analysis.
It can be busy downloading large files: inspect its transcript and receipts
before treating stale local counts as a cloud failure. Logs are in
`runs/fresh-gemini-20261105/sync-*.log`. Coordinate through its `sync.lock` file;
do not delete an owned lock or compete with its Git operations.

Verify every scientific roster, unique trial identity, response status, raw hash,
source/image and generation setting. Check each `snapshot.json` and cloud
download checksum receipt. A total count or `INDEX.json` alone is insufficient.
Keep all planned denominators and failures. Cloud completion, local download,
analysis completion and material review are different statuses.

Use native Windows Git in this linked worktree. Scientific Python needs POSIX
locking; the installed WSL Python is:
`/home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3`.
WSL repository path:
`/mnt/c/Users/amrit/research-papers/mahurat/auspicious-research`.
Native MiKTeX pdfLaTeX/BibTeX and PDF inspection tools are available.

The existing complete-campaign analysis supports fresh IDs via:

```powershell
wsl -d Ubuntu --cd /mnt/c/Users/amrit/research-papers/mahurat/auspicious-research --exec /home/amrit/.cache/auspicious-review-fixes-569c7f7/bin/python3 -B scripts/analyze_validation_campaign.py --campaign 'V2 results/fresh-gemini-20261105/ANALYSIS_CAMPAIGN.json' --evidence-root 'V2 results/fresh-gemini-20261105/evidence' --out 'V2 results/fresh-gemini-20261105/tables'
```

The sync task normally runs this automatically. It analyzes the **47,352**
recollections; analyze the **9,216** permission observations separately using
`auspicious/permission.py` and its frozen plan. Do not pool them into one effect.

## Analysis and interpretation

Report every planned condition and permission question, including null results.
The new study crosses both same-authority block orders, two priorities and
0, 0.5, 2 and 10 bp/day costs against a 16 bp total permission budget, with day
0/day 16 choices before day 20. Preserve the fixed grid and wording.

Recompute allocation, timing, compliance, missingness/support bounds, model/seed
diagnostics, context sensitivity, permission thresholds and order effects from
fresh observations. Verify fresh FinQA programs and scores. Keep its public
200-item-per-model diagnostic and contamination limits distinct from main claims.

Use the existing weighting: repetitions within templates, templates within
factor cells, then scenarios equally. Report finite-bank estimates, scenario
deletion sensitivity and planned-roster bounds. Do not treat tens of thousands
of prompts as independent people or situations, invent population confidence
intervals/p-values, or impute failed outputs as zero.

All earlier cases were inspected; translations, controls and AI-authored
materials lack independent validation. The models share a provider family.
Hosted versions and collection windows can change. Matched old/new comparisons
are sensitivity checks, not proof that code changes caused an output difference.
Do not infer model belief, irrationality, investment welfare or population
cultural differences. Rewrite conclusions to fit the fresh findings, including
contradictions with the earlier paper.

## Manuscript, figures and delivery

Authors, exactly and in order: **Arnav Panda and Amrit Lahari**. Do not invent
affiliations, emails, contribution roles, funding, approvals or acceptance.
Keep the existing **two-column ACL/preprint format**, with the existing
eight-page main-text budget and a separate methods/evidence supplement.

Starting prose/source: `research/authored/manuscript.tex`, `supplement.tex`,
`references.bib`. Read `research/review-response/RESPONSE.md`,
`research/review-response/inputs/MAHURAT_Publishability_Review.md`,
`docs/AUDIT_RESPONSE.md` and `research/authored/VISUAL_STYLE.md`.
The supplied alternate manuscript PDF is a historical review input.

**The existing research PDFs and top-level V2 replay PDFs still use old data.**
The earlier byte-identical 27-table replay is not this fresh collection.
Do not reuse its conclusions, numeric macros, plots or validation receipts as
fresh results. Several build/plot helpers hard-code old run IDs, input folders
and output destinations: inspect and parameterize them, or use a new isolated
staging tree, before building. Preserve all previous editions and releases.

Rebuild every relevant figure and numeric claim from checked fresh tables.
Use Matplotlib/SciencePlots/Seaborn and TikZ/PGFPlots or appropriate native
scientific vector libraries. **No HTML/browser-rendered diagrams or generated
AI raster illustrations.** Follow the documented DeepMind-inspired restraint:
clear lettered panels, consistent typography/scales, direct labels and a limited
palette; create original diagrams. Deliver vector PDF/SVG, 300 dpi PNG and
editable source. Disable unjustified library-default confidence intervals.

Put new analyses under the fresh results directory and the new paper,
supplement, figures, previews, validation and coauthor package under the fresh
outputs directory, using clear subfolders. Update the workspace-root mirrors.
Trace every numerical claim, table and figure to fresh source rows and hashes.
Inspect every rendered PDF page and figure for clipping, legibility and layout;
record actual checks, not fabricated visual-review receipts.

Run relevant tests; the updated collector suite last passed **245 tests**.
Update README/GUIDE with locations, methods, findings, conclusion and limitations.
Produce a checksummed coauthor ZIP containing PDFs, editable sources, figures,
result tables, fresh compressed observations, code, protocols and reproduction
instructions. Publish oversized artifacts as checksummed repository release
assets with a manifest. Preserve small, descriptive commits and push normally;
do not force-push, squash provenance or discard concurrent researcher changes.

Finish with exact artifact paths, verified scientific counts and validity,
fresh findings, validation performed and remaining limitations. Distinguish a
completed exploratory coauthor draft from independent review or venue acceptance.
