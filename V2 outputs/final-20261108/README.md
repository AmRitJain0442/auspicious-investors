# MAHURAT final edition (8 November 2026)

**Status: final author version, exploratory.** Authors: **Arnav Panda and Amrit Lahari** (no
affiliations or roles inferred). This adds the 7 November follow-ups to the 5 November paper. It is not
independent review, external preregistration or venue acceptance. Earlier editions, including
[the 5 November edition](<../fresh-gemini-20261105/README.md>), are preserved unchanged.

Data: [fresh collection](<../../V2 results/fresh-gemini-20261105/README.md>) and
[follow-ups](<../../V2 results/heldout-boundary-20261107/README.md>).

## Deliverables

| Path | Contents |
|---|---|
| [paper/MAHURAT_Final_Manuscript.pdf](paper/MAHURAT_Final_Manuscript.pdf) | Two-column ACL-preprint main paper; main text ends on page 8 of 9 |
| [paper/MAHURAT_Final_Supplement.pdf](paper/MAHURAT_Final_Supplement.pdf) | Methods and evidence: accounting, provenance, bounds, LOSO, every planned cell, FinQA, reproduction |
| `paper/manuscript.tex`, `supplement.tex`, `references.bib` | Editable sources (unchanged official `acl.sty`/`acl_natbib.bst`) |
| `paper/generated/` | Every displayed number as a traced macro (`numbers.tex`, `CLAIM_TRACE.json`) and generated tables |
| [figures/](figures/) | Fresh-edition figures copied unchanged (`fig01_design` rebuilt with an updated footer) plus `fig06_followups` and `figS6_language_scenarios` (PDF, SVG, 300 dpi PNG); `FIGURE_MANIFEST.json`, `PLOT_DATA_TRACE.json` |
| `previews/`, `verification/` | Page renders, build validation, visual review record, offline test output |
| `coauthor-package/` | Receipt, manifest and `SHA256SUMS` for the coauthor ZIP |

## Accounting

65,112 planned scientific observations: **65,092 valid, 19 invalid, 1 transport error**, all retained.
56,568 from 5 November plus 8,544 follow-ups (8,540 valid, 4 invalid; US$13.33 accounted model cost).
Engineering smoke runs are excluded. All follow-up requests went to Google's `gemini-3.8-flash` on Vertex AI.

## What the follow-ups add

- **Boundary.** Observant Pitru Paksha clients, event arm, bounded permission: day-16 choice 100% / 100% /
  0% at 14.4 / exactly 16 / 17.6 bp against a 16 bp budget, in both block orders, no rule violations.
- **24 later contexts, English.** Event − ordinary −8.4 pp, +1.06 days; event − omission +14.8 pp (smaller
  than +23.7 on the inspected contexts; 20 of 24 scenarios share the sign). Observant Pitru Paksha −100 pp.
- **24 later contexts, languages.** Clients with no stated preference, community-practice sentence: English
  −2.1, Hindi −58.3, Tamil −33.3, Gujarati −58.3, Bengali −50.0 pp. Festival name alone: 0 everywhere.

## Limitations the paper states

The authors reviewed the permission and boundary materials and all translations, including the
community-practice sentence ([author-materials-review.json](../../research/protocols/author-materials-review.json));
no text edits were needed, so the collected texts are the reviewed texts. The design cannot separate language
from sentence wording. One provider family; the later contexts share AI authorship and their event − ordinary
contrast had already been reported on 5 November.

## Rebuild

From the repository root, with POSIX Python (for example WSL) for analysis and plots:

```sh
python -B scripts/analyze_heldout_runs.py
python -B scripts/plot_final_figures.py --out 'V2 outputs/final-20261108/figures'
python -B scripts/build_final_design_figure.py --out 'V2 outputs/final-20261108/figures'  # needs pdfLaTeX + poppler
python -B scripts/build_final_paper_assets.py --out 'V2 outputs/final-20261108/paper/generated'
python -B scripts/build_fresh_paper.py --paper 'V2 outputs/final-20261108/paper' \
  --figures 'V2 outputs/final-20261108/figures' --root 'V2 outputs/final-20261108' --job-prefix MAHURAT_Final
```
