# Complete coauthor ZIP

The coauthor package is a snapshot of every tracked repository file at its
recorded source commit, plus the exact verified anonymous submission ZIP. It
includes editable sources, raw scientific data, every final table, all figures,
supplied reviews, protocols, earlier reports and verification records. Main paper,
supplement and figure-book convenience copies sit at the top level with
`README_START_HERE.md` and a per-file SHA256 manifest.

This is an author handoff with authentic private provenance. Use the unchanged
nested anonymous package for blinded review. The coauthor snapshot excludes Git's
administrative database, installed environments, caches, temporary builds and
duplicate historical workspace copies. The complete historical workspace archive
and its file index remain available separately, as mapped in the repository guide.

Build from a clean committed repository without any model calls:

```text
python scripts/package_coauthor_review.py build \
  --anonymous PATH_TO_Mahurat_Anonymous_Review_Final.zip \
  --out PATH_TO_NEW_COAUTHOR_ZIP
```

The helper scans for credential material, includes all tracked files, checks for
input changes, reads every archived member and verifies sizes/SHA256/CRC. It
writes the final `.json` verification receipt and `.sha256` beside the archive.
The archive cannot contain its own final checksum; its embedded manifest instead
binds every enclosed file. No existing scientific evidence or receipt is edited.

After extracting, Python's standard library can verify the original ZIP:

```text
python repository/scripts/package_coauthor_review.py verify --archive PATH_TO_ZIP
```

Scientific reanalysis and document builds remain separate; see the submission
and reproduction guides. Author declarations and independent material validation
retain the status documented in the manuscript and final handoff.
