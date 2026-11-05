# V2 outputs — 5 November 2026

Current data replay and artifact regeneration for teammate revision
`7ffc1c125ea4e96090f09dd6f7e5e6777d32a6d6`. Read `../V2 results/README.md` for
the distinction between completed findings and the uncollected permission study.

| Location | Contents |
|---|---|
| `Manuscript.pdf`, `Supplement.pdf` | Regenerated named-author paper and supplement: Arnav Panda and Amrit Lahari |
| `Research_Figures.pdf` | All sixteen native research figures with captions |
| `paper/` | Named paper PDFs, editable LaTeX/BibTeX, official ACL files and checked generated numeric tables |
| `anonymous-paper/` | Regenerated anonymous review PDFs and editable sources |
| `figures/` | Sixteen original research figures, each as vector PDF/SVG and PNG preview; editable TikZ/PGFPlots sources for the four explanations |
| `permission-study-design/` | New native vector diagram of planned block ordering and graded costs; explicitly **design only**, with no observed responses |
| `generated/` | Fresh 1,057-value numeric trace, macros, tables and the rule-selected raw examples |
| `quality-report/` | Rerendered evidence assessment with the original rubric/rating preserved; no new independent quality judgment |
| `page-previews/` | Rendered main/supplement pages and contact sheets for actual inspection |
| `verification/` | Exact commands, full offline test log, raw-reanalysis/audit logs, source preservation, numeric/PDF/vector checks and final visual review |
| `source-snapshot/` | Exact analysis, permission-tooling, test, prompt-material and protocol source plus V2 wrapper code |
| `FILES.json`, `SHA256SUMS.txt` | Per-file inventory and checksums |

All figures are produced by **Matplotlib/SciencePlots/Seaborn** or compiled
**TikZ/PGFPlots**. There are no HTML/browser-rendered research diagrams or
generated AI raster illustrations. Plot data selections are bound to the fresh
analysis and unchanged CSV values. The original anonymous and named-author
editions remain available under `research/` and in their fixed releases.

## Reproduce

The delivered V2 directories already contain a completed pipeline state. To
repeat the entire replay, use a separate fresh clone on a Windows/WSL workstation
with the recorded dependencies, preserve its delivered folders first, and select
a fresh staging path. From that clone's repository root:

```powershell
Rename-Item -LiteralPath 'V2 results' -NewName 'V2 results retained' -ErrorAction Stop
Rename-Item -LiteralPath 'V2 outputs' -NewName 'V2 outputs retained' -ErrorAction Stop
python -B scripts/regenerate_v2.py --stage runs/v2-independent-replay/source
python -B scripts/verify_v2_delivery.py --compile
```

The pipeline requires a fresh staging directory for a fresh source snapshot.
Use `--resume` only for the same captured source revision after interruption;
`--skip-analysis` reuses an already completed analysis within that snapshot.
It verifies all input rosters and hashes, executes the analysis with POSIX Python,
and renders with native pdfLaTeX/BibTeX. `--wsl-python` and `--wsl-distro` select the
local analysis environment. Full logs and commands are retained. A rerun with
different scientific code must use a new snapshot, rather than continuing an old
collection directory.
An already delivered `PIPELINE_STATE.json` is not an interrupted run in a new
clone; its original workstation staging tree is not included in Git. The two
rename commands preserve that complete delivered edition before rebuilding.

For PDF-only edits, the exported sources are portable. From `paper/` or
`anonymous-paper/`, run pdfLaTeX on `manuscript.tex` with job name
`Mahurat_Manuscript`, run BibTeX on that job, and run pdfLaTeX twice more. Repeat
with `supplement.tex` / `Mahurat_Supplement`. The relative numeric and figure
paths are included. The final verification actually performs these builds.

The source snapshot preserves exact code/material identities; the scientific
raw evidence is already retained in `research/evidence/` and is referenced by
SHA256 rather than duplicated as new observations. `regenerate_v2.py` builds in
an isolated copy and writes V2 files, leaving prior scientific deliveries intact.
The paths in this guide assume the repository root. The copies beside
`auspicious-research/` in the original workspace have identical file hashes;
their original raw inputs are under `../auspicious-research/research/evidence/`.
See [the teammate update report](verification/SOURCE_UPDATE.md) for the replay
scope and [final validation](verification/FINAL_VALIDATION.json) for the checks.

The new study's planned delay rates are 0, 0.5, 2 and 10 basis points of capital
per day, with a 16 bp total permission budget and day 0/day 16 choices before
day 20. These are **planned inputs**, not estimates. The paper still reports
only the completed campaign; new ordering/cost findings require actual approved
collection. No approvals, model-family replication or external registration are
manufactured by this regeneration.
