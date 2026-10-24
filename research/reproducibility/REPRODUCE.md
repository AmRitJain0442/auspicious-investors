# Reproduce the computational study

Collection runs are finite, frozen datasets. The scripts below make no model
calls and require no GCP credentials. Do not rerun cloud launchers to reproduce
tables: that would incur new charges and sample new hosted-model responses.

Use Python 3.12 on Linux/macOS, or WSL Ubuntu on Windows, with the recorded
plotting/PDF versions in `requirements-analysis.txt`. The core imports POSIX
`fcntl` file locking, so these analysis commands require a POSIX environment;
native Windows Python is not the tested execution path. At the repository root:

```text
python -m pip install -r research/reproducibility/requirements-analysis.txt
python -B scripts/analyze_validation_campaign.py --check-ready
python -B scripts/verify_finqa_predictions.py
python -B scripts/verify_original_recovery.py
python -B scripts/analyze_validation_campaign.py
python -B scripts/plot_validation_campaign.py
python -B scripts/build_paper_assets.py
python -B scripts/export_paired_examples.py
python -B scripts/verify_paper_claims.py
```

Final analysis refuses incomplete rosters, absent verified terminal downloads,
changed compressed/raw hashes, duplicate trial IDs, changed prompts, structural
exclusions, ambiguous task matches, or mixed model-version strata. The pilot
golden check is separately available:

```text
python -B scripts/analyze_validation_campaign.py --pilot-check
```

Read `research/campaign.json`, each run specification and the two frozen
protocols to distinguish the original study, the post-interim follow-up and the
prospective scenario extension. Engineering preflights are archived for audit
but excluded by the explicit analysis roster. The designated original test
partition had already been inspected; its name does not imply fresh held-out
confirmation. Repeated seeds, prompt variants and model versions do not create
additional independent scenarios.

Each evidence folder contains deterministic gzip JSONL files with the exact raw
responses and exact trial roster. Python's `gzip.open(..., 'rt', encoding='utf-8')`
reads them directly. Trial prompts and result fields retain unsuccessful outputs.
The tuple `(run_id, trial_id)` identifies an observation: matched models can
intentionally share a trial ID. The final tables retain planned denominators,
complete-pair counts and support bounds rather than discarding failures silently.

The main collection source and each follow-up collector have separate pinned Git
commits and image digests. The final analysis source can be newer; its module
hashes are recorded in `ANALYSIS_MANIFEST.json`. This separation is intentional.
The transfer collector's legacy `inputs/stimuli.json` is a default-data copy;
`inputs/actual-stimuli.json` and `MATERIAL_PROVENANCE.json` preserve the correct
protocol-bound source without replacing the original artifact. The exact raw
prompts, review-context sidecars and canonical data hash are authoritative.

The archive includes the public FinQA data and its original MIT license. Our
score is execution-answer matching on the deterministic 200-item subset, with
all errors/invalid programs incorrect. It is not symbolic program equivalence
or an official full-test leaderboard score. `verify_finqa_predictions.py` also
compares each retained prediction with four reviewed pure functions from the
pinned upstream evaluator. No upstream command-line code is executed.

The detailed manuscript is generated only after all planned data and scoring
checks are complete. Its source and a TeX build command will accompany the final
paper. A TeX distribution is needed to rebuild PDFs; model/cloud libraries are
unnecessary for the descriptive tables and figures above.

Byte-for-byte output identity is expected for derived numeric tables given the
same Python environment. Manifests contain fresh timestamps, and PDF rendering
can vary by TeX/font installation. Every delivered artifact is separately hashed.
These artifacts are a private research delivery; no public data release, human
study, independent material validation or external preregistration is implied.
