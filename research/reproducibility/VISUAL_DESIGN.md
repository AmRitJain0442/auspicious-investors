# Two-column publication presentation

This revision changes presentation of the completed study. The analysis manifest
remains `8b1858ad01b072c2ecd0465d41bd4b363cc465cabce3b29670298037801339aa`.
The 27 final CSV tables, response records, scoring, findings and limitations are
unchanged. No model calls or new observations were needed.

The anonymous manuscript is 15 pages, including references and appendices, down
from 31 pages. It uses 10 pt Times, A4, 0.63-inch margins and a 0.24-inch gutter.
The title and abstract span the page; narrative text uses two columns. Wide
tables and figures span both columns when their labels need the space. Two
compact tables and two statistical figures use a single column. Central result
figures are placed with the results; supporting displays remain in the appendix.

| Library | Output |
|---|---|
| Matplotlib / SciencePlots | Twelve statistical figures, vector PDF/SVG and 300 dpi PNG |
| Seaborn | Annotated diverging heatmaps |
| svgwrite / CairoSVG | Editable graphical abstract and vector conversion |
| TikZ | Four aligned experimental-design stages |
| PGFPlots | Baseline contrasts from verified numeric data |
| Graphviz | Compact artifact and verification flow |
| PyMuPDF / Pillow | Captioned vector figure book, PDF geometry audit and page previews |

Plots are drawn at 7 inches across the page or 3.35 inches for one column, using
7–8 pt DejaVu Sans labels. Large banners and duplicated paragraphs inside charts
are removed. The palette uses restrained blue, ochre and green, quiet gray grids
and explicit zero references. Model variants also have distinct marker shapes.
Mean diamonds and open scenario circles distinguish the two descriptive levels;
sampling replicates use unconnected points on a shared vertical scale.

Original and transfer timing heatmaps use the same ±100 percentage-point and
±20 day color limits. The cost/priority panels use those limits too. Every cell
has a numeric annotation, including observed zeros. Language gold and timing
panels have different stated units/scales; color is not an effect-size comparison
across those endpoints. No confidence intervals or inferential error bars are
invented. Transfer context names align across both outcome panels. FinQA bars
retain all 200 planned questions and distinguish reference matches, executable
nonmatches and nonexecutable programs. Compliance counts use a ruled table
instead of decorative boxes or an uninformative zero-height chart.

The graphical abstract has three compact panels separated by hairlines. Study
design and workflow schematics use plain rectangular nodes and thin arrows.
All underlying numeric lookups remain bound to the frozen tables.

`PLOT_DATA_TRACE.json`, `VISUAL_DATA_TRACE.json` and both figure manifests bind
source code and exports to the unchanged analysis. `LAYOUT_AUDIT.json` checks
statistical labels against their canvases. `inspect_publication_layout.py`
renders every manuscript page and checks page bounds, near-empty pages and
actual body-column geometry, allowing microtype optical-margin protrusion.
`VISUAL_REVIEW.json` records the actual inspected artifacts and pages; automated
geometry checks alone do not establish visual quality. The unchanged quality
report retains its previously inspected artifact and score.

The previous complete publication archive, PDFs and delivery receipt remain
preserved separately. The new local source bundle supplies rendering inputs;
it does not replace the archived raw study or claim a new cloud backup.
