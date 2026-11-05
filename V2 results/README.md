# V2 results — 5 November 2026

This edition reruns the retained scientific observations using teammate revision
`7ffc1c125ea4e96090f09dd6f7e5e6777d32a6d6`. The update adds block-order and
graded-permission tooling. It contains no new empirical permission-study data.
The exact source snapshot, commands and logs are under `../V2 outputs/`.

| Location | Contents |
|---|---|
| `completed-study/` | All 27 freshly regenerated CSV result tables and the new analysis manifest |
| `evidence-traces/` | Rescored observations, weighted pairs, cohort settings, matching/roster accounting, repeatability and scenario sensitivity |
| `audits/` | Fresh checks of all FinQA predictions against the retained evaluator and exact recovery of original responses |
| `permission-study/full/` | New full-study planned roster and context sidecars, compressed without modifying prompt bytes |
| `permission-study/engineering-smoke/` | Planned engineering-smoke roster, explicitly excluded from empirical findings |
| `permission-study/planned_cells.csv` | Requested factorial cells and planned counts, with zero observed responses |
| `permission-study/materials/` | Exact draft design, extension, stimuli and analysis plan supplied by the teammate |
| `permission-study/COLLECTION_STATUS.json` | Collection readiness, pending review requirements and zero collected responses |
| `V2_SUMMARY.json` | Source revision, rerun accounting, test count, changed code fingerprints and uncollected-study status |
| `FILES.json`, `SHA256SUMS.txt` | Exact output file sizes and hashes |

The completed corpus still has **47,352 planned observations**: 47,321 valid,
18 invalid and 13 errors. This latest-code rerun reproduces all **27 prior CSVs
byte-for-byte**. Source fingerprints for `analysis.py` and `core.py` change to
identify the newly executed code; the frozen result estimates do not change.

The new permission study plans **9,216 full-study trials** and **288 smoke
trials**. Its latest checked-in extension is `pending_review` with no approval
records. The implementation requires a reviewed base design and attributable
finance and English-clarity approvals before scientific collection. V2 builds
and validates both complete rosters, verifies the same-authority block swaps,
and reports their readiness. It does not report uncollected outcomes as zeros,
create artificial model answers or treat software tests as scientific data.

The original raw campaign remains at `../research/evidence/`, with exact input
hashes and trial identities in the new manifests. Prior tables, papers, figures,
delivery receipts and release assets stay preserved. Neither model collection
nor a paid engineering-smoke run is required to reproduce the existing results.

The generated paper, supplement, all native vector diagrams/plots and PNG/SVG
images are in **`../V2 outputs/`**. Original authorship remains **Arnav Panda and
Amrit Lahari**.
