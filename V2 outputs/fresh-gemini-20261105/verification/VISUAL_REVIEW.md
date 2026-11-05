# Visual review record: fresh-collection paper and figures (6 November 2026)

Recorded by the AI agent (Claude) that built the edition. This is an actual
page-by-page inspection of the rendered previews in `../previews/` (110 dpi) and
of each figure PNG (300 dpi) in `../figures/`; it is **not** an independent human
review, scientific review or venue check. The human authors should re-inspect.

## What was inspected

- `MAHURAT_Fresh_Manuscript.pdf`: all 8 pages (main text ends on page 7; page 8 is
  the end of the references).
- `MAHURAT_Fresh_Supplement.pdf`: all 8 pages.
- Figures fig01–fig05 and figS1–figS5 as standalone 300 dpi PNGs and as placed in
  the PDFs.

## Problems found and fixed during inspection

| Item | Problem seen | Fix |
|---|---|---|
| fig01 design | Event/Comparison boxes overlapped; page not cropped; a `\texttt` glyph produced a Type 3 bitmap font | Box geometry, `standalone` class, plain text; Type 3 check now enforced in the build |
| fig03, figS2 | Panel title ran into the next panel; rotated occasion labels | Shorter titles; horizontal two-line labels |
| fig04 permission | Heatmap labels collided with panel b; budget annotations overlapped; coincident block-order lines hid each other; legend covered data | Reordered panels (heatmap last, right-side labels); short annotations; small horizontal offset between orders (disclosed in caption); legend moved |
| fig05 | Clipped "−13.5" label; crowded panel-c tick labels | Axis margins; two-line short labels |
| figS1 | Model replications drawn in the grey reserved for "prior" | Triangle markers in ink |
| figS3, figS4, figS5 | "transfer" prefix on every label; clipped value labels; large legend gaps | Prefix removed; wider x-range; tighter legends |
| All plots | ASCII hyphen used as minus | Typographic minus |
| Manuscript | Degenerate "[−0.05, −0.05]" gold bound; reversed pair range; table subheading inconsistent with caption | Text states that all 1,920 pairs are complete so bounds equal the estimate; corrected range and subheading |
| Supplement | Paths and verbatim block overflowed into the second column and over the references; "/uXXXX" escaping; truncated error reasons; column figures blown up to full width; justified gaps in a table | Full-width artifact float with a shared root; correct LaTeX escaping; full reasons; column-width figures; ragged-right cells. Build now fails on any overfull line ≥10 pt |

## Final state observed

No clipped or overlapping text, no content crossing the column gutter, all
panels lettered, values legible at print size (smallest figure text ≈5.6 pt in
the fig04 heatmap), consistent palette (validated: blue #1A6AA6, ochre #C2621F,
teal #12876B; grey reserved for prior values). The supplement has unavoidable
float whitespace on pages 2 and 7. Automated checks in `BUILD_VALIDATION.json`
(A4, references resolved, no Type 3 fonts, no text outside the page, no overfull
line ≥10 pt, main text ≤8 pages, every `\val` traced) passed on the final build.
