# Historical research materials

These files preserve how the completed study was prepared and reviewed. They
are historical records; the final findings are in [the paper](../paper/Mahurat_Paper.pdf)
and [final tables](../tables/final/).

| Material | Location | Interpretation |
|---|---|---|
| Original implementation/design critique | [RESEARCH_REVIEW.md](../../RESEARCH_REVIEW.md) | Review of the earlier source revision named in that file |
| Follow-up implementation critique | [RESEARCH_REVIEW_UPDATE.md](../../RESEARCH_REVIEW_UPDATE.md) | Review of `569c7f7`; numerical fixtures are synthetic, not study results |
| Full-study preparation | [full-study-preparation/](full-study-preparation/) | Nine original files: run specifications/templates, build receipt, costs, design summary, trial roster and roster review |
| Preparation byte-preservation manifest | [PRESERVATION.json](full-study-preparation/PRESERVATION.json) | Original/stored filenames, sizes and SHA256 values |
| Pinned collection source archives | [collector-sources/](../collector-sources/) | Exact five collector commits and image identities |
| All earlier worktrees, deliverables and working journals | [Workspace release](../publication/README.md) | Exact file paths and checksums, including material outside the current worktree |

The original `full-trials.jsonl` is 233,987,544 bytes and is stored losslessly as
`full-trials.jsonl.gz`. To recover its exact original bytes:

```python
import gzip
import shutil
from pathlib import Path

folder = Path("research/history/full-study-preparation")
with gzip.open(folder / "full-trials.jsonl.gz", "rb") as source:
    with (folder / "full-trials.jsonl").open("wb") as output:
        shutil.copyfileobj(source, output)
```

Check the restored SHA256 against `PRESERVATION.json`. The completed scientific
roster and retained responses are also independently preserved under
`research/evidence/`; historical preparation is not an additional dataset.
