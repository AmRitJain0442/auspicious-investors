# Fresh Gemini collection outputs (5–6 November 2026)

**Status: completed exploratory coauthor draft.** Collection, download, analysis,
figures, manuscript and supplement are complete and checked. This is **not**
independent review, external preregistration or venue acceptance. Authors:
**Arnav Panda and Amrit Lahari** (no affiliations or roles inferred).

Data and analyses live in [the fresh results folder](<../../V2 results/fresh-gemini-20261105/README.md>).
Earlier editions (October collection, 2 November author edition, V2 replay PDFs
in the parent folder) are preserved unchanged and describe their own data.

## Deliverables

| Path | Contents |
|---|---|
| [paper/MAHURAT_Fresh_Manuscript.pdf](paper/MAHURAT_Fresh_Manuscript.pdf) | Two-column ACL-preprint main paper; main text ends on page 7 of 8 |
| [paper/MAHURAT_Fresh_Supplement.pdf](paper/MAHURAT_Fresh_Supplement.pdf) | Methods/evidence supplement: accounting, provenance, bounds, LOSO, fresh-vs-prior, full permission/order and timing tables, FinQA, reproduction |
| `paper/manuscript.tex`, `supplement.tex`, `references.bib` | Editable sources (unchanged official `acl.sty`/`acl_natbib.bst`) |
| `paper/generated/numbers.tex`, `CLAIM_TRACE.json`, `*.tex` | Every displayed number as a traced macro (source file, SHA256, row, field, rounding) and generated supplement tables |
| [figures/](figures/) | Ten figures as vector PDF, SVG and 300 dpi PNG; `source/fig01_design.tex` (TikZ); `FIGURE_MANIFEST.json`, `PLOT_DATA_TRACE.json` |
| `previews/` | 110 dpi renders of every page, used for the recorded inspection |
| `verification/BUILD_VALIDATION.json`, `build.log` | Automated build checks (A4, references, no Type 3 fonts, no off-page text, no overfull line ≥10 pt, ≤8 main pages, all values traced) |
| [verification/VISUAL_REVIEW.md](verification/VISUAL_REVIEW.md) | What was actually inspected, problems found and fixes |
| `coauthor-package/` | Receipt (`PACKAGE.json`), member manifest and `SHA256SUMS` for the coauthor ZIP, published with both PDFs as [release `mahurat-fresh-gemini-20261106`](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-fresh-gemini-20261106) (ZIP SHA256 `ec9483f0ebf3d1337c9d89c1a87f22485bf777e318d39249af644065619eea5e`) |
| `status/`, `deployments/`, `latest-status-batch.json`, build/context receipts, `offline-tests.log` | Collection-time records (unchanged) |

Figures use Matplotlib/SciencePlots/Seaborn and TikZ only: no HTML/browser
rendering, no AI raster illustration, no confidence intervals or library-default
estimators. The categorical palette (#1A6AA6, #C2621F, #12876B) passed a
lightness/chroma/colour-vision-deficiency validator; grey is reserved for prior values.

## Verified counts

56,568 of 56,568 planned scientific observations recorded: **56,552 valid, 15
invalid, 1 transport error**, all retained. Recollection 47,352 (47,340 / 11 / 1);
permission/order 9,216 (9,212 / 4 / 0). 444 engineering-smoke outputs excluded.

## Fresh findings (finite-bank descriptions; Gemini configurations as tested)

- **Baseline dependence replicates.** Original evaluation partition, event minus
  ordinary day: immediate implementation −8.2 pp (prior −7.8), delay +1.25 days
  (prior +1.18). Event minus omission +23.7 pp (prior +24.0). Both signs survive
  every single-scenario deletion.
- **Observance concentration replicates.** Observant Pitru Paksha: −96.9 pp,
  +15.32 days (prior −95.0, +15.02); nonobservant 0.0.
- **Permission study (unreviewed exploratory).** Observant Pitru Paksha clients,
  event arm, bounded permission: day-16 choice 100% / 100% / 0% / 0% at 0 / 0.5 /
  2 / 10 bp/day (budget 16 bp total). Financial-earliest: 0 / 1.6 / 0 / 0%.
  Block order: one discordant output. Unspecified and nonobservant clients: no
  violations. Omission arm still postpones permitted observant clients (98.4% /
  100%); explicit ordinary day 0%. One printed-rule violation in 9,212 valid outputs.
- **Configurations and contexts replicate.** 3.8 Flash / 3.5 Flash / Flash-Lite:
  −9.4 / −12.3 / −13.5 pp; 24 transfer contexts −8.4 pp, +1.06 days; 1%/day
  control: postponement only in the free, preference-permitting, observant cell.
- **Contradiction with the earlier paper.** The small original gold-allocation
  contrast changes sign (+0.279 → −0.052 pp); 4 of 15 matched gold rows change
  sign versus 0 of 30 timing rows. It should not be reported as a calendar effect.
- FinQA diagnostic: 154 / 148 / 127 of 200 (prior 152 / 149 / 123); official
  evaluator agrees on all 600 programs.

## Limitations

Permission materials are AI-drafted with no finance or English-clarity review
(`empirical_use_permitted: false` is unchanged). Four previously inspected
contexts, one model for the permission study, English advisor role, coarse cost
grid. Translations and templates are unreviewed. One provider family; hosted
versions and collection windows can change. Fresh/prior agreement is a
sensitivity check, not evidence that collector code changes caused differences.
No population inference, model belief, investment welfare or cultural claim.

## Rebuild

From the repository root (POSIX Python, e.g. WSL, for analysis/plots):

```sh
python -B scripts/plot_fresh_campaign.py --out 'V2 outputs/fresh-gemini-20261105/figures'
python -B scripts/build_fresh_paper_assets.py --out 'V2 outputs/fresh-gemini-20261105/paper/generated'
python -B scripts/build_fresh_paper.py      # native pdfLaTeX/BibTeX
```

The TikZ diagram compiles with `pdflatex figures/source/fig01_design.tex`
(SVG: `pdftocairo -svg`; PNG: `pdftoppm -r 300 -png`).

## Collection-time records (unchanged)

`BUILD_CONTEXT.json` / `BUILD.json` (initial smoke image),
`AUTHORIZED_BUILD_CONTEXT.json` / `AUTHORIZED_BUILD.json` (final image),
`offline-tests.log`, `deployments/`, `status/` and `preparation-history/` retain
the collection provenance. The permission collection carries the user's exact
material-bound authorization "Collect as unreviewed exploratory data".
