# Complete repository publication and workspace archive

The current paper, figures, 27 result tables, all 47,352 planned observations and
retained failures, protocols, analysis/scoring code, validation records, collector
sources and editable presentation bundle are ordinary files in this repository.
The [root guide](../../GUIDE.md) maps them for a fresh clone.

The [complete workspace release](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-complete-research-20261024)
also preserves every historical deliverable, original working-data journal,
preparation folder, historical worktree, build log and rendered review page.
This includes the contents of all these original workspace locations:

| Original path | Contents |
|---|---|
| `auspicious-research/` | Current research tree, ignored runs, working checkpoints, figure/PDF reviews and package smoke checks |
| `auspicious-investors/` | Earlier framework tree and complete downloaded `results/`, including SQLite journals, JSONL, collector exports and retained backups |
| `auspicious-full-study/` | Original full-study worktree |
| `auspicious-audit/` | Earlier audit worktree |
| `full-study-preparation/` | Exact original nine preparation files |
| `research-deliverables/` | Original, interim, completed, publication and two-column deliveries, ZIPs, extracted reports/sources, quality review and packaging tools |
| Workspace-root Markdown | Original entrypoint and earlier PR description |

[WORKSPACE_INDEX.json](WORKSPACE_INDEX.json) lists **every archived file** with
its original path, byte count, SHA256 and original modification time, plus exact
part sizes/hashes and per-folder totals. Identical content appears once in the
tar stream with links for repeated paths; every original path remains in the
index and can be restored independently. Canonical observations remain counted
once by the scientific campaign roster.

## Download, verify and restore

Download every `Mahurat_Complete_Workspace.tar.gz.partNNN` asset from the release
into one directory. The parts form one gzip-compressed tar stream; preserve their
names and order. With GitHub CLI and access to this repository:

```sh
gh release download mahurat-complete-research-20261024 \
  --repo SudoPanda2610/auspicious-investors \
  --pattern 'Mahurat_Complete_Workspace.tar.gz.part*' --dir workspace-parts
python scripts/archive_workspace.py verify --parts-dir workspace-parts
python scripts/archive_workspace.py restore --parts-dir workspace-parts \
  --destination ../mahurat-workspace-restored
```

The standard-library verifier first checks every part's size/SHA256, then every
stored file and linked original path. Restore requires an empty destination,
rejects paths outside it, expands content links into separate files, and restores
timestamps. No cloud credentials or model calls are used. The index is both in
Git and attached to the release.

Git administrative databases, installed virtual environments and Python
bytecode caches are excluded; the index lists those exclusions explicitly.
The archive output and index cannot contain themselves. Publication verification
receipts created after the snapshot remain in Git. All scientific outputs,
original delivery archives and working data are retained.

GitHub blocks ordinary Git files larger than 100 MiB; its release mechanism
supports larger binary assets. The workspace stream uses 256 MiB parts so each
can be downloaded and verified independently. See GitHub's
[large-file documentation](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
and [release documentation](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

This archive records the state before the final publication receipts. The current
repository, paper/figure manifests, campaign roster and delivery receipts remain
authoritative for the latest working edition. Archived interim reports and
earlier reviews retain their original limitations and are not substitute final
findings.
