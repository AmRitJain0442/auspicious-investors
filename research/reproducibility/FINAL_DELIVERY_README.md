# MAHURAT: two-column paper and revised figures

Open `Mahurat_Paper.pdf`: the anonymous manuscript now has 15 pages, including
references and appendices, in two columns. All sixteen visuals are retained.
The main result figures appear with their discussion; supporting displays are
in the appendix. The previous 31-page publication delivery is preserved in
the adjacent `publication-edition` directory.

`Research_Figures.pdf` collects the sixteen vector figures with titles and
captions. `Graphical_Abstract.pdf`, `.svg` and `.png` provide the overview alone.
`Research_Quality_Report.pdf` and `.md` are unchanged: this presentation update
does not change the research assessment, measurements or conclusions.

`Mahurat_Two_Column_Source.zip` is an editable rendering bundle. Its `repository/`
directory contains the LaTeX and generated numeric macros, PDF/SVG/PNG figures,
TikZ/PGFPlots/Graphviz sources, plotting/build scripts, required Python modules,
the 27 frozen CSV tables, data/claim traces and validation records. It includes
every input needed to redraw these figures and recompile this manuscript.
`SHA256SUMS.json` inside the ZIP covers every other member; the adjacent
delivery receipt records the archive's own hash and size.

The source bundle does not duplicate raw responses or collector archives. The
preserved `publication-edition/Mahurat_Publication_Edition_20261024.zip` remains
the full 47,352-observation research archive. Full raw-data validation needs
that archive or the existing research worktree. Figure regeneration and the
numeric claim checker use only the included tables; they make no model calls.

To compile the included paper without redrawing figures, open a shell in
`repository/research/paper/` and run twice:

```text
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Paper paper.tex
```

To redraw figures, install `repository/research/reproducibility/requirements-analysis.txt`
in Python 3.12 on Linux/macOS or WSL. Follow `REPRODUCE.md` for the plotting,
diagram compilation and finalization sequence. Graphviz, Cairo and a TeX
distribution with TikZ/PGFPlots, mathptmx, microtype and booktabs are required.
The Windows helpers discover the extracted repository path; pass `-WslPython`
and `-WslDistro` if your Python environment differs from the recorded workstation.

`inspect_publication_layout.py` renders current pages and checks page bounds,
nearly empty pages and actual body-column geometry. It creates previews under
`runs/two-column-review/`; inspect these before recording a new visual review.
`FINAL_VALIDATION.json` refers to the delivered bytes, so rebuilding PDFs can
require refreshed validation even when numeric results remain identical.

The completed study remains descriptive. Repeated seeds and model variants do
not create independent situations. Translations and AI-authored contexts lack
independent material review; no human comparison or population inference is
claimed. Presentation changes do not supply new scientific evidence.
