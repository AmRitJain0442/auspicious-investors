# Pinned collection source

The five ZIP files preserve the exact source revisions used for collection.
[COLLECTOR_SOURCES.json](COLLECTOR_SOURCES.json) records each revision, archive
SHA256 and immutable container image. These are distinct from the newer final
analysis, plotting and manuscript source in the current repository.

| Revision prefix | Role |
|---|---|
| `f2fc886` | Earlier Vertex/cloud collector and pilot lineage |
| `231e0cc` | Original full-study collector |
| `f9eebd3` | Initial validation collector |
| `fb77442` | FinQA transport correction and follow-up collector |
| `ebc87d3` | Prospective transfer materials and collector lineage |

For authoritative run-to-source/image assignments, read
[campaign.json](../campaign.json), each frozen [run specification](../protocols/runs/)
and the retained [evidence metadata](../evidence/). A later Git HEAD is not the
identity of an earlier hosted generation run. Do not resume historical records
with changed collection code.
