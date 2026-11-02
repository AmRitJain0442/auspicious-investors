# Review-aligned MAHURAT manuscript

This is the revision responding to the supplied publishability review, not a new
empirical campaign. Read [the point-by-point response](../review-response/RESPONSE.md)
and [completed-data verification](../review-response/evidence/README.md).
Use `main` for current work; the [final handoff](../review-response/FINAL_HANDOFF.md)
links the integration record and immutable release.

| Artifact | Location and purpose |
|---|---|
| Main paper | [Mahurat_Manuscript.pdf](Mahurat_Manuscript.pdf); baseline information, client preference and timing permission |
| Supplement | [Mahurat_Supplement.pdf](Mahurat_Supplement.pdf); all cohorts, exact support, additional endpoints, FinQA and reproduction |
| Editable sources | [manuscript.tex](manuscript.tex), [supplement.tex](supplement.tex), [references.bib](references.bib) |
| Official ACL template | Unmodified `acl.sty` / `acl_natbib.bst`, pinned in [ACL_TEMPLATE_SOURCE.json](ACL_TEMPLATE_SOURCE.json) |
| Generated configuration and sensitivity tables | [generated/](generated/), bound to completed-data verification |
| Numeric/format/layout checks | [BUILD_VALIDATION.json](BUILD_VALIDATION.json) |
| Actual visual inspection | [VISUAL_REVIEW.json](VISUAL_REVIEW.json), bound to the inspected PDFs |
| Anonymous complete-data package receipt | [ANONYMOUS_PACKAGE.json](ANONYMOUS_PACKAGE.json); archive size/hash and transformation proof |
| Anonymous raw replay proof | [ANONYMOUS_REPLAY.json](ANONYMOUS_REPLAY.json); all 27 CSVs must match |
| Decoded identifier scan | [ANONYMOUS_REPLAY_VALIDATION.json](ANONYMOUS_REPLAY_VALIDATION.json); all text, gzip records, PDF metadata and links |
| Rebuild using only ZIP sources | [ANONYMOUS_RENDER.json](../review-response/ANONYMOUS_RENDER.json); both PDFs compile with identical text |
| Final alignment receipt | [FINAL_ALIGNMENT.json](FINAL_ALIGNMENT.json); checks, artifact hashes and uncollected research |

The main paper uses the official ACL anonymous review style, 11 pt text and A4
pages, within FinNLP's eight-page main-text limit excluding references. The
unchanged [15-page report](../paper/Mahurat_Paper.pdf), original two-column source
ZIP, complete historical workspace and previous validation receipts remain
available. New receipts describe this revision only; the earlier quality score
has not been rerated or presented as independent peer review.

## What changed scientifically

The raw-record rerun reproduced all **27 frozen CSVs byte-for-byte**. All **47,352**
planned observations remain: 47,321 valid structured outputs, 18 invalid outputs
and 13 errors. New scored-observation and weighted-pair traces expose the path
from actual task to endpoint and aggregate. Scenario-deletion diagnostics show
that the original timing baseline reversal survives removal of each original
scenario; the small mean gold-allocation contrast can change sign. These ranges
are descriptive sensitivity, not population intervals.

The paper treats ordinary-day and omitted-calendar prompts as different
information states, the observant-profile effect as compatible with an assigned
preference, and the 1%-of-capital-per-day control as a literal restriction.
Timing uses advisor role, both templates and three requested repeats. The new
English contexts use advisor/t1 and two repeats. Allocation is secondary; the
separate FinQA diagnostic is primarily supplementary. Full settings are in
[COHORTS.json](../review-response/evidence/COHORTS.json).

## Reproduce without new generations

From the authentic repository root, using Python 3.12 on Linux/macOS or WSL:

```sh
python -B scripts/verify_publishability_evidence.py --rerun
```

The command writes a fresh analysis under `runs/publishability-review/reanalysis/`
and compares every CSV with the frozen tables. It also regenerates the new
scored/weighted traces and cohort/sensitivity tables. It needs no provider
credentials, model library or API call.

Build the new manuscript with a Python containing PyMuPDF and Pillow, and
pdfLaTeX/BibTeX installed (native Windows is supported for this rendering step):

```sh
python -B scripts/build_submission.py
```

Supply `--tex-bin PATH` if the executables are not on PATH. On the original
workstation the helper also discovers the user MiKTeX installation. The official
review style needs the `lineno` package. The helper compiles both files, resolves
bibliographies, rejects unresolved references/overfull boxes, checks every used
numeric macro against retained data, verifies generated table bindings and the
unmodified ACL files, checks the eight-page budget, and renders every page under
`runs/submission-review/`. Inspect those pages before recording a visual review.

## Anonymous evidence package

The package is a privacy derivative of the **complete scientific campaign**.
It includes original scientific task objects and nontransport result fields,
not only aggregate JSON or editable typesetting. Identifying local paths,
repository accounts, cloud projects and administrative collector identities are
withheld or consistently aliased. Derivative hashes are recomputed. The unchanged
authentic originals stay in `research/evidence/` and the previous private archive.

Build into a new empty output directory, then verify it independently:

```sh
python -B scripts/package_review_submission.py build \
  --destination runs/review-submission-build/package \
  --receipt research/submission/ANONYMOUS_PACKAGE.json
python -B scripts/package_review_submission.py seal-traces \
  --directory runs/review-submission-build/package \
  --archive runs/review-submission-build/Mahurat_Anonymous_Review_Final.zip \
  --receipt research/submission/ANONYMOUS_PACKAGE.json
python -B scripts/package_review_submission.py verify \
  --directory runs/review-submission-build/package --replay \
  --receipt research/submission/ANONYMOUS_REPLAY.json
```

Inside a newly extracted package, run:

```sh
python -B scripts/package_review_submission.py verify --directory . --replay
```

The package's own `REVIEW_README.md` supplies the self-contained environment and
LaTeX instructions. Its checker verifies file hashes, scientific-field digests,
all 27 raw-replayed CSVs, numeric claim provenance and regenerated derivative
traces. The `seal-traces` step first regenerates scored/weighted observation
traces from the anonymous records and includes them at the manuscript's cited
paths before sealing the final ZIP. Build, sealing and replay use POSIX Python.
Original build receipts are not copied into a transformed package as
though their original hashes still applied. The canonical receipt records the
original-to-derivative mapping outside the anonymous package.

The large ZIP is retained as a repository release asset rather than an ordinary
Git blob. The revision's release and hashes are recorded in
[PUBLICATION.json](PUBLICATION.json) and the
[private author release](https://github.com/SudoPanda2610/auspicious-investors/releases/tag/mahurat-review-alignment-20261102).
The final ZIP is 157,978,945 bytes, SHA256
`5cd0d762a433de123b0475ac0b27f5b72ddafe0b9868722a1d31b1c06a6c78e3`.
Distribute the ZIP through the venue's
supplementary mechanism or an anonymous host. The identifying private GitHub
release is an author archive, not an anonymous reviewer URL. No external
submission or public release has been made by preparing these files.

## Research work that remains

The [material status](../review-response/MATERIAL_REVIEW_STATUS.json) records
what attributable, version-bound evidence exists. Independent bilingual approval
has not been invented; language margins remain provisional. Corrected prompts
need new collection and must keep their earlier responses associated with the
old bytes. The [prospective plan](../review-response/PROSPECTIVE_VALIDATION.md)
specifies new contexts, same-authority ordering, graded costs with explicit
permission, another model family and systematic communication coding. It is
uncollected. Authors must finalize their identities, declarations, artifact
distribution terms and venue requirements before submission.
