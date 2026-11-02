# Reference and format verification

Checked on 2 November 2026 against the primary sources linked below. This is a
targeted check of cited metadata and the specific comparison made in the paper,
not a systematic review or independent peer review. The new bibliography is
[references.bib](../submission/references.bib). Working papers remain labeled as
working papers; overlapping authors' papers are not independent replications.

| Key | Primary source checked | Supported use and boundary |
|---|---|---|
| `sclar` | [ICLR camera-ready version on arXiv](https://arxiv.org/abs/2310.11324v2) | Meaning-preserving prompt-format sensitivity motivates multiple prompt forms. Our ordinary-day/omitted conditions change information and are not a replication of that manipulation. |
| `tao` | [Authors' preprint](https://arxiv.org/abs/2311.14096), [publisher DOI](https://doi.org/10.1093/pnasnexus/pgae346) | Comparison with representative human surveys; this study has no such human reference. Publisher PDF metadata confirms PNAS Nexus 3(9), pgae346, 2024. |
| `santurkar` | [PMLR proceedings and metadata](https://proceedings.mlr.press/v202/santurkar23a.html) | OpinionQA compares outputs with public-opinion groups. Conditional generated answers do not themselves measure a population's preferences. |
| `durmus` | [Version 2 on arXiv](https://arxiv.org/abs/2306.16388v2) | GlobalOpinionQA compares with cross-national surveys; translation does not ensure alignment with the language population. First posted 2023, revised April 2024. |
| `zhou` | [ACL Anthology paper and publisher BibTeX](https://aclanthology.org/2025.findings-acl.1239/) | Existing financial-bias evaluation across 23 models establishes relevant prior work. This study's timing-permission estimand is different. |
| `winder` | [PLOS article](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0325459) | Four studies use investment-bias/portfolio-risk endpoints; our fixed hypothetical returns do not measure portfolio risk or welfare. |
| `choukhmane` | [MIT Sloan paper page](https://mitsloan.mit.edu/centers-initiatives/cfi/ai-financial-advice-supply-demand-and-life-cycle-implications) | Human-written prompts and simulated life-cycle outcomes supply a different decision-quality endpoint. Metadata confirms four authors and working paper 7377-26, May 2026. |
| `khan2025` | [Authors' preprint](https://arxiv.org/abs/2504.07118) | Religious framing in financial communications precedes this paper. Not presented as a peer-reviewed result. |
| `khan2026` | [Working paper](https://arxiv.org/abs/2608.16909), [full PDF](https://arxiv.org/pdf/2608.16909) | Sections 4.1 and 7 distinguish substantive decision changes from discursive framing, with the empirical focus on the latter. We add baseline information, individual observance and permission-sensitive timing endpoints, not a first religious-framing finding. |
| `finqa` | [EMNLP publisher record](https://aclanthology.org/2021.emnlp-main.300/) | Expert-authored financial-report numerical-program task; a separate diagnostic, not validation of calendar-sensitive recommendations. |
| `helm` | [Authors' paper and TMLR journal reference](https://arxiv.org/abs/2211.09110v2) | Supports multi-metric evaluation and release of raw prompts/completions. Does not validate our material semantics. |
| `googlelite` | [Provider documentation](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-flash-lite) | Current documentation states custom temperature/top-k/top-p values are ignored. Requested temperature matching is therefore not evidence of effective sampling equality. Hosted version strings are not immutable checkpoint attestations. |

The ACL publisher's exported BibTeX currently gives family/given order for two
Zhou-paper authors differently from the rendered PDF. The new bibliography
retains the publisher export rather than guessing a correction. HELM's long
author list is deliberately abbreviated with BibTeX `and others`.

## Format and submission route

The [FinNLP 2027 call](https://sigfintech.github.io/finnlp2027/call-for-papers.html)
specifies ACL formatting, up to eight pages excluding references for long papers,
anonymous direct submissions, and supplementary artifacts. Deadlines are TBA in
the checked page. The page was retrieved directly when browser extraction failed.
This draft adopts the unmodified [official ACL style](https://github.com/acl-org/acl-style-files),
pinned by content in [ACL_TEMPLATE_SOURCE.json](../submission/ACL_TEMPLATE_SOURCE.json).
No future deadline or eligibility is assumed; authors must check the final call.

The [ARR call](https://aclrollingreview.org/cfp) and
[responsible research guidance](https://ethics.aclweb.org/roles/researchers/)
require accurate reporting of limitations, artifacts and substantive AI help.
The manuscript explicitly describes assistance with materials, code, analysis,
figures and writing. It does not invent funding, conflicts, human validation or
author attestations; authors must finalize their own declarations before submission.
