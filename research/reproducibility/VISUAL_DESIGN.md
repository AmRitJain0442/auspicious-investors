# Publication visual edition

The visual revision changes presentation and explanation of the completed
computational study. Its analysis manifest remains
`8b1858ad01b072c2ecd0465d41bd4b363cc465cabce3b29670298037801339aa`.
No model calls, rescoring, selective regeneration, or new experiments are involved.

| Tool | Role in this edition |
|---|---|
| SciencePlots | Base scientific styling, with explicit font, spacing and tick overrides |
| Matplotlib | Twelve statistical figures, direct labels, panel labels, vector and 300 dpi PNG exports |
| Seaborn | Centered diverging heatmaps with numeric cell labels |
| svgwrite | Editable graphical abstract explaining the paired comparisons and permission controls |
| TikZ | Experimental setup with fixed facts, prompt context, matched prompts, generation and scoring |
| PGFPlots | Main-text baseline comparison rendered in LaTeX from exact CSV-derived data |
| Graphviz | Artifact and verification pipeline with retained failures and a separate FinQA audit input |

The statistical figures use STIX serif text, consistent blue/teal/vermillion
colors, quiet grids, explicit units and text labels. The main manuscript retains
its standard scientific typeface and adds microtypography and consistent captions.
All explanations are vector graphics with source files; the numerical content is
derived from the archived tables. The SVG graphical abstract is a designed
explanation of the actual study, with explicit limits on interpretation.

The transfer figure now aligns each named context across both outcome panels.
The FinQA plot divides each planned 200-item denominator into reference matches,
executable but nonmatching programs, and nonexecutable programs. These are
alternative displays of existing measurements. Color and marker positions do
not supply population uncertainty; scenario points and sampling replicates
remain descriptive.

`PLOT_DATA_TRACE.json` records statistical-plot row selections, while
`VISUAL_DATA_TRACE.json` records the graphical abstract and PGFPlots lookups.
The two figure manifests bind their source scripts, exact exports and the
combined sixteen-page figure book. `VISUAL_REVIEW.json` records actual
AI-assisted inspection of specific PDF pages and all sixteen figure previews;
it is not external human review. Original deliveries remain preserved separately.

Primary tool references: [SciencePlots](https://github.com/garrettj403/SciencePlots),
[Matplotlib](https://matplotlib.org/stable/users/index.html),
[Seaborn heatmaps](https://seaborn.pydata.org/generated/seaborn.heatmap.html),
[PGFPlots](https://pgfplots.sourceforge.net/),
[TikZ/PGF](https://tikz.dev/), [Graphviz](https://graphviz.org/), and
[svgwrite](https://svgwrite.readthedocs.io/).
