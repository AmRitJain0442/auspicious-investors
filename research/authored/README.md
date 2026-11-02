# MAHURAT: Arnav Panda and Amrit Lahari

This is the current named-author edition. Names and order were supplied by the
authors. Affiliations, email addresses, contribution roles, funding and competing
interests have not been invented.

| Artifact | Location |
|---|---|
| Main paper, seven pages | [Mahurat_Manuscript.pdf](Mahurat_Manuscript.pdf) |
| Supplement, ten pages | [Mahurat_Supplement.pdf](Mahurat_Supplement.pdf) |
| All sixteen figures | [Research_Figures.pdf](figures/Research_Figures.pdf) |
| Editable manuscript | [manuscript.tex](manuscript.tex), [supplement.tex](supplement.tex), [references.bib](references.bib) |
| Editable native research diagrams and plots | [figures/](figures/) |
| Author names and exact source transformation | [AUTHORS.json](AUTHORS.json), [SOURCE_TRANSFORM.json](SOURCE_TRANSFORM.json) |
| Numeric, vector and document checks | [BUILD_VALIDATION.json](BUILD_VALIDATION.json), [vector audit](figures/RESEARCH_VECTOR_AUDIT.json) |
| Actual visual inspection | [VISUAL_REVIEW.json](VISUAL_REVIEW.json) |
| Style references | [VISUAL_STYLE.md](VISUAL_STYLE.md) |

The sixteen figures are original MAHURAT visuals generated from the retained
evidence. Four explanations/comparisons are compiled from TikZ/PGFPlots; twelve
statistical figures are Matplotlib/SciencePlots/Seaborn exports. The PDFs contain
no embedded raster images, and the SVG exports contain no HTML objects. The
selected frozen table rows are identical to the earlier statistical edition.
DeepMind's AlphaEvolve and AlphaFold 3 figures informed the restrained palette,
lettered panels, direct labels and thin research-diagram edges; see the style log.

The source text derives from the reviewed manuscript. Its 73 used numeric keys
remain checked against the frozen CSV/manifest trace, and the generated cohort
and sensitivity tables retain their exact source bindings. The named copy uses
the unmodified official ACL preprint option to show its author line in two
columns. The main text remains within the eight-page budget.

## Rebuild

Generate the statistical figures with the established POSIX analysis Python:

```text
python -B scripts/plot_research_edition.py
```

With pdfLaTeX/BibTeX, PyMuPDF and Pillow available, build the diagrams and paper:

```text
python -B scripts/build_research_diagrams.py
python -B scripts/build_author_edition.py
```

The scripts verify frozen numeric inputs before exporting. They write the named
edition under `research/authored/` and review previews under `runs/author-edition/`.
They do not collect new model responses or overwrite the preserved anonymous
paper, its frozen ZIP, earlier source bundles or their validation receipts.

## Coauthor handoff

The coauthor packager now selects this validated named-author edition for its
top-level `Manuscript.pdf`, `Supplement.pdf` and `Figures.pdf`, while retaining
every tracked source/evidence file and the unchanged nested anonymous ZIP.
See [coauthor packaging](../submission/COAUTHOR_REVIEW.md) for the current download.

The current named-author archive is `Mahurat_Coauthor_Review_Authors_20261102.zip`,
409,008,580 bytes, SHA256
`5b52e5c0ee167406d00d5beb4678d5929ed343f5c0cd2edbea9b391c637adc71`.
Its [receipt](COAUTHOR_PACKAGE.json) confirms all 686 source files and 691 total
payload files were verified. Its top-level PDFs credit Arnav Panda and Amrit
Lahari and use this edition's native research figures. The earlier anonymous
review files remain separately preserved in the same complete source snapshot.
The [private author release](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-author-edition-20261102)
retains this ZIP and the standalone PDFs/verification records.
The [publication receipt](PUBLICATION.json) records all twelve final asset URLs,
sizes and verified server SHA256 hashes.

Material validation and proposed new experiments retain the status in the paper
and [final handoff](../review-response/FINAL_HANDOFF.md). The author names do not
certify completion of independent bilingual/finance review or external submission.
