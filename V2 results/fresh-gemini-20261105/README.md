# Fresh Gemini collection, 5 November 2026

This is a new collection of **56,568 scientific observations** using the updated
collector. It is separate from the preceding retained-data V2 replay.

- **47,352 recollections:** pilot 2,400; full design 28,800; three 2,880-trial
  seed/model replications; timing controls 4,608; new-context cohort 2,304; three
  200-item FinQA controls. Complete prompt and trial identities were checked
  against each earlier roster before launch. No saved responses are reused.
- **9,216 additional permission/order trials:** explicitly user-authorized
  **unreviewed exploratory** collection, with the exact authorization in the
  frozen specification. Materials remain draft, reviews remain absent and the
  independent-review rule's `empirical_use_permitted` remains false. This is
  separate from engineering smoke and is not confirmatory evidence.
- **444 engineering-smoke observations:** 156 model/transport checks and the
  288-trial permission smoke. All are excluded from scientific result totals.

| Location | Contents |
|---|---|
| `CAMPAIGN.json` | Every fresh run ID, immutable image, source commit, exact specification hash, cohort size, operational settings and model allowance |
| `COLLECTION_PLAN.json` | Recollection scope, fixed rosters, stopping/accounting rules and separate permission authorization |
| `final-preparation/` | Current-source specifications for the ten recollected cohorts |
| `permission-preparation/` | New full and engineering-smoke permission specifications |
| `specifications/` | Earlier engineering-smoke/preparation specifications, retained as history |
| `ANALYSIS_CAMPAIGN.json` | Fresh-ID mapping for the 47,352-observation descriptive analysis |
| `COLLECTION_STATUS.json` | Latest known scientific counts and per-run states; missing progress is not an observed zero |
| `evidence/<run_id>/` | Deterministic compressed raw responses and exact rosters, snapshots, input materials, original checksums, source/model/runtime provenance and download receipts, as runs finish |
| `per-run-analysis/<run_id>/` | Exact cloud-generated analysis tables, including the new permission cost/order tables. The v2-full `analysis.json` (138.8 MB, over GitHub's limit) is committed as a byte-exact `.gz` with a SHA256 receipt |
| `tables/` | Complete 27-table recollection analysis and `ANALYSIS_MANIFEST.json` (47,352 observations); an independent rerun reproduced every CSV byte-for-byte |
| `permission/` | Permission/order tables reproduced locally from raw evidence (byte-identical to the cloud copy) and `PERMISSION_AUDIT.json` listing every invalid output and the single rule violation |
| `verification/FRESH_EVIDENCE_AUDIT.json` | Independent per-record audit of all 56,568 observations: rosters, prior-roster identity, prompt hashes, raw/compressed hashes, statuses, collector, image, generation settings, download receipts |
| `validation/` | All 600 fresh FinQA programs re-executed with the pinned official evaluator functions (zero credit disagreements) |
| `comparison/` | Matched fresh-versus-prior joins of nine tables (sensitivity only) |

## Completion (verified 6 November 2026)

All eleven scientific runs are complete, downloaded, archived and verified:
**56,568 / 56,568 recorded; 56,552 valid, 15 invalid, 1 transport error**
(recollection 47,340 / 11 / 1; permission 9,212 / 4 / 0). The automatic sync
task's final download needed one retry after a stalled transfer; nothing was
regenerated or repaired. The paper, figures and coauthor package are in
[the fresh outputs folder](<../../V2 outputs/fresh-gemini-20261105/README.md>).

Reproduce the analyses offline (POSIX Python):

```sh
python -B scripts/verify_fresh_evidence.py
python -B scripts/analyze_validation_campaign.py --campaign 'V2 results/fresh-gemini-20261105/ANALYSIS_CAMPAIGN.json' --evidence-root 'V2 results/fresh-gemini-20261105/evidence' --out <new folder>
python -B scripts/analyze_fresh_permission.py --out <new folder>
python -B scripts/verify_finqa_predictions.py --campaign 'V2 results/fresh-gemini-20261105/CAMPAIGN.json' --evidence-root 'V2 results/fresh-gemini-20261105/evidence' --out <new folder>
python -B scripts/compare_fresh_prior.py --out <new folder>
```

The active collector is commit `07b1f558c6b686db5d11c41f3dda775995a113ec`,
image `sha256:443e4f03105b5cc4ccc708b76356cad1dd89f1308a82c6ec93116ef9098b336c`.
Earlier model smoke runs used the preceding source/image, recorded individually.
Requested models, temperatures, seeds, thinking levels and output limits are
preserved. Concurrency/RPM and durable budget reservations are operational
controls. Hosted versions and collection-window differences remain disclosed.

The model allowances sum to US$3,160 in conservative reservations at declared
gross rates before promotional credits, maximum output and both HTTP attempts.
This is a guard, not expected spending or a Cloud Billing cap; infrastructure
and tax are separate. Actual token accounting is retained in each budget ledger.
No trial is stopped or extended because of its observed result. Invalid, blocked
and error outputs remain in the planned denominators.

Cloud Run saves checkpoints and outputs independently of this workstation under
`gs://mahurat-research-20261022-results/runs/<run_id>/`. The local sync helper
downloads terminal artifacts, verifies every published checksum, archives raw
records, mirrors the fresh folders at the workspace root and publishes focused
progress commits. The original complete cloud exports, including SQLite
journals and result ZIPs, remain in that private bucket and the local ignored
working cache; the committed evidence preserves every response and roster.

Use `scripts/Sync-FreshGeminiCampaign.ps1 -Publish` from the repository to refresh
the local delivery. Completion, validity and independent review are separate
statuses. Earlier paper PDFs still describe the previous collection; they do
not imply completion or findings for this fresh campaign.
