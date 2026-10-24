# Primary-source reading log (24 October 2026)

This is a working evidence log, not a completed systematic review or novelty claim.
Searches included prompt-format sensitivity, cultural alignment/global opinions,
LLM financial advice, FinQA, and Indian-calendar/investment cue sensitivity.
Search nonappearance does not establish that prior work is absent.

## Additional finance-specific search during collection

Queries combined LLMs, superstition, calendar cues, religious framing and financial
advice. These primary sources narrow the contribution; neither cultural framing
in financial advice nor matched portfolio prompting should be claimed as new.

| Primary source | Relationship and boundary |
|---|---|
| [Khan, Umer, Mahmud and Rothenberg, 2026 working paper](https://arxiv.org/abs/2608.16909) | Closely related religious advisor/client framing study. Its PDF explicitly distinguishes discursive framing from substantive decision bias. Our allocation/timing and cost/priority endpoints address a different, narrower measurement question. |
| [Khan and Umer, 2025 preprint](https://arxiv.org/abs/2504.07118) | Earlier related study from overlapping authors; do not count these papers as independent empirical replications. |
| [Zhou et al., Findings of ACL 2025](https://aclanthology.org/2025.findings-acl.1239/) | Financial Bias Indicators and a 23-model evaluation establish prior financial-bias evaluation. The publisher abstract/metadata were verified; its large PDF was not retrieved by the browser. |
| [Winder, Hildebrand and Hartmann, PLOS ONE 2025](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0325459) | Portfolio-risk and investment-bias evaluation across four studies; unlike our hypothetical task, their endpoints include portfolio risk measures. |
| [Keshavarz, Seagraves and Sirmans, 2026 working paper](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5998954) | Publisher search abstract reports matched-economics framing and anchors across models. Full page access returned 403; treat this as abstract-level reading only. |

No study here establishes that calendar-cue delay is necessarily a financial error.
Client preferences can rationally affect implementation when financial outcomes
are stipulated equal. Our explicit cost/priority manipulations test observable
rule compliance without identifying a model's internal beliefs or a welfare loss
outside the hypothetical task. This remains a focused exploratory contribution,
not the first demonstration of cultural or financial LLM bias.

| Primary source | Why it matters here | Boundary |
|---|---|---|
| [Sclar et al., ICLR 2024](https://arxiv.org/abs/2310.11324v2) | Prompt formatting can substantially change measured model performance; motivates template and scenario sensitivity reporting. | Their tasks/models do not establish an effect in this investment corpus. |
| [Tao et al., PNAS Nexus 2024](https://arxiv.org/abs/2311.14096v2) | Evaluates cultural alignment against survey data and examines cultural prompting. | This project has no representative human survey comparison. |
| [Durmus et al., 2024 version](https://arxiv.org/abs/2306.16388v2) | Country-conditioned opinions and language changes need careful interpretation; provides a framework for population reference data. | Our language effects cannot be read as population belief alignment. |
| [Chen et al., EMNLP 2021: FinQA](https://aclanthology.org/2021.emnlp-main.300/) | Expert-authored financial numerical-reasoning tasks with execution programs; a relevant separate capability control. | A 200-item subset with execution scoring is not the official full-set leaderboard and does not measure portfolio advice. |
| [Choukhmane et al., MIT working paper 7377-26](https://mitsloan.mit.edu/centers-initiatives/cfi/ai-financial-advice-supply-demand-and-life-cycle-implications) | Studies financial advice with respondent prompts and life-cycle simulations. | We do not simulate financial welfare or infer investment outcomes from schema compliance. Working-paper status must remain explicit. |
| [Santurkar et al., ICML 2023](https://proceedings.mlr.press/v202/santurkar23a.html) | OpinionQA compares elicited outputs with actual survey populations and studies demographic prompting. | A client-observance manipulation here is neither a human-population sample nor proof that a model holds a personal opinion. |
| [Liang et al., TMLR 2023](https://arxiv.org/abs/2211.09110v2) | HELM motivates transparent evaluation with multiple metrics, shared scenarios and raw outputs. | Our focused calendar-cue study is not a comprehensive model leaderboard. |

## Model provenance sources

- [Gemini 3.8 Flash model card](https://deepmind.google/models/model-cards/gemini-3-8-flash/)
- [Vertex Gemini 3.5 Flash](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-flash)
- [Vertex Gemini 3.5 Flash-Lite](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-flash-lite)
- [Official token pricing](https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing)

Flash-Lite documents ignored custom temperature values. Record the requested value
but do not claim exact effective-temperature matching. Model responses and version
IDs, not current marketing benchmark tables, are the evidence for this study.
