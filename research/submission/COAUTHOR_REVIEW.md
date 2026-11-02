# Complete coauthor ZIP

The current named-author manuscript and native research figures credit
**Arnav Panda and Amrit Lahari**; see [the author edition](../authored/README.md).
The packager selects its validated PDFs automatically. Earlier coauthor archives
and the frozen anonymous submission ZIP remain preserved separately.

## Current named-author download

Use [Mahurat_Coauthor_Review_Authors_20261102.zip](https://github.com/SudoPanda2610/auspicious-investors/releases/download/mahurat-author-edition-20261102/Mahurat_Coauthor_Review_Authors_20261102.zip)
from the private author release. Its [receipt](../authored/COAUTHOR_PACKAGE.json)
records the 409,008,580-byte archive and SHA256. All 686 repository files at its
source commit and 691 payload files are verified. The top-level paper,
supplement and figure book credit **Arnav Panda and Amrit Lahari**, with native
TikZ/PGFPlots and Matplotlib research figures. A copy is also in Downloads on the
original workstation. The earlier archive below remains an historical delivery.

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

## Preserved earlier coauthor download

[Private coauthor release](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-coauthor-review-20261102)
contains `Mahurat_Coauthor_Review_20261102.zip` and its verification receipt/checksum.
The ZIP is 405,478,487 bytes (about 405 MB), SHA256
`8ab2c8dff514fbbe1ee756a2d963c3a852c84a129e962acc287ac1c4bd56b7ae`.
It preserves all 604 tracked files at source commit
`4e72e8e6a1b0f8d568d7ca247e7efaf3f76b2f81`, three convenient PDF copies, the fixed
anonymous submission ZIP and a coauthor start page. All 609 payload files were
read and verified against their SHA256/size and ZIP CRC.

The original workstation also has the ZIP in Downloads and under
`research-deliverables/coauthor-review-20261102/` in the parent workspace. The
[package receipt](COAUTHOR_PACKAGE.json) is recorded after sealing; it is not a
new scientific collection. Git/release publication records added afterward do
not change the captured source snapshot or any original observations.
The [publication receipt](COAUTHOR_PUBLICATION.json) records the three uploaded
assets, final download URLs and verified server SHA256 values.
