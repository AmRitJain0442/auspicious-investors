"""Build and verify a blinded, raw-data-complete offline review derivative.

Canonical evidence is never edited. Scientific task/result fields remain exact;
identifying infrastructure metadata is withheld or consistently aliased. This is
a privacy derivative, not a replacement or renewed attestation of collection.
"""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import zipfile


SCHEMA = 1
MANIFEST = "ANONYMOUS_MANIFEST.json"
RUNTIME_FILES = {"research/paper/generated/CLAIM_VALIDATION.json"}
COLLECTION_ALIASES = {"source_revision", "git_revision", "source_collector_revision"}
WITHHELD_KEYS = {"response_id", "responseId", "thoughtSignature"}
EXCLUDED_SUBMISSION_RECEIPTS = {"BUILD_VALIDATION.json", "ANONYMOUS_PACKAGE.json", "ANONYMOUS_REPLAY.json",
                                "ANONYMOUS_REPLAY_VALIDATION.json", "VISUAL_REVIEW.json", "README.md",
                                "PUBLICATION.json", "OFFLINE_TESTS.json", "FINAL_ALIGNMENT.json"}
LOCAL_PATH = re.compile(r"(?:[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/][A-Za-z0-9._-]+(?:[\\/][^\s\"<>]*)?|/home/[A-Za-z0-9._-]+(?:/[^\s\"<>]*)?)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
TEX_RESULT_MACRO = re.compile(r"\\csname result@[^\\]+\\endcsname")
# Official template support contact is third-party attribution, not an author.
PUBLIC_CONTACTS = {"support@softconf.com"}
SCIENTIFIC_RESULT_EXCLUSIONS = {"raw_response", "response_id", "error"}
SOURCE_MODULES = ("__init__.py", "analysis.py", "core.py", "finqa.py", "validation.py",
                  "inference.py", "protocol.py", "stimuli.py")
SOURCE_SCRIPTS = ("analyze_validation_campaign.py", "build_paper_assets.py",
                  "verify_paper_claims.py", "export_paired_examples.py",
                  "package_review_submission.py", "verify_publishability_evidence.py")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())


def safe_member(name):
    path = PurePosixPath(name)
    if (not name or "\\" in name or path.is_absolute() or ".." in path.parts
            or ":" in name or path.as_posix() != name):
        raise ValueError("Unsafe package path")
    return path


def definitions(campaign):
    return [{"run_id": "vertex-flash-pilot-20261023", "expected_trials": 2400},
            {"run_id": campaign["original_run_id"], "expected_trials": 28800},
            *campaign["runs"]]


class PrivacyTransform:
    """Rules are learned from local provenance; author identifiers are not shipped."""

    def __init__(self, revisions=(), replacements=None, sensitive_tokens=()):
        self.revisions = {value: f"collector-revision-{i + 1:02d}"
                          for i, value in enumerate(sorted(set(revisions)))}
        self.replacements = dict(replacements or {})
        self.replacements.update(self.revisions)
        self.sensitive_tokens = tuple(sorted(set(sensitive_tokens), key=len, reverse=True))
        self._collection_cache = {}

    @classmethod
    def discover(cls, repo, campaign):
        revisions = set()
        replacements = {}
        sensitive = set()
        for obj in [campaign, *campaign["runs"], *[
                json.loads((repo / "research/evidence" / item["run_id"] / "run.json").read_text(encoding="utf-8-sig"))
                for item in definitions(campaign)]]:
            revision = obj.get("source_revision")
            if revision:
                revisions.add(revision)
            for key in ("project", "bucket"):
                if isinstance(obj.get(key), str):
                    replacements[obj[key]] = f"anonymous-{key}"
                    sensitive.add(obj[key])
        try:
            process = subprocess.run(["git", "-C", str(repo), "remote", "-v"],
                                     capture_output=True, text=True, check=True, timeout=5)
            for match in re.finditer(r"(?:https://github\.com/|git@github\.com:)([^/\s]+)/([^\s]+)", process.stdout):
                owner, name = match.groups()
                sensitive.add(owner)
                url = match.group(0)
                replacements[url] = "anonymous-repository"
                replacements[url.removesuffix(".git")] = "anonymous-repository"
        except (OSError, subprocess.SubprocessError):
            pass
        # A local account name may occur in source prose without the whole path.
        for match in re.finditer(r"(?:[A-Za-z]:[\\/]Users[\\/]|/home/)([^\\/]+)", str(repo)):
            if len(match.group(1)) >= 4:
                sensitive.add(match.group(1))
        return cls(revisions, replacements, sensitive)

    def text(self, value):
        for old, new in sorted(self.replacements.items(), key=lambda item: len(item[0]), reverse=True):
            value = value.replace(old, new)
        value = LOCAL_PATH.sub("anonymous-local-path", value)
        value = re.sub(r"projects/\d+", "projects/anonymous-project-number", value)
        for token in self.sensitive_tokens:
            value = re.sub(re.escape(token), "anonymous-account", value, flags=re.IGNORECASE)
        if "@" in value:
            value = EMAIL.sub(lambda match: match.group() if match.group().lower() in PUBLIC_CONTACTS else "anonymous-contact", value)
        return value

    def json(self, value):
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.json(item) for item in value]
        if isinstance(value, dict):
            return {self.text(key): self.json(item) for key, item in value.items() if key not in WITHHELD_KEYS}
        return value

    def record(self, original):
        result = {key: self.json(value) for key, value in original.items()
                  if key not in {"trial", "result", "collection"}}
        # Never silently repair or paraphrase a stimulus or an actual model answer.
        result["trial"] = copy.deepcopy(original["trial"])
        result["result"] = {}
        for key, value in original["result"].items():
            if key not in SCIENTIFIC_RESULT_EXCLUSIONS:
                result["result"][key] = copy.deepcopy(value)
            elif key not in WITHHELD_KEYS:
                result["result"][key] = self.transport(value) if key == "raw_response" else self.json(value)
        if original.get("collection") is not None:
            source = original["collection"]
            cache_key = source.get("fingerprint")
            cached = self._collection_cache.get(cache_key)
            if cached is None or source != cached[0]:
                collection = self.json(source)
                collection["fingerprint"] = None
                collection["protocol_sha256"] = None
                collection["privacy_derivative"] = {
                    "original_attestation_withheld": True,
                    "note": "Identifying collection metadata transformed; no new collection attestation. Scientific fields unchanged."}
                self._collection_cache[cache_key] = (copy.deepcopy(source), collection)
            result["collection"] = copy.deepcopy(self._collection_cache[cache_key][1])
        if scientific_record(original) != scientific_record(result):
            raise ValueError("Privacy transformation changed scientific record content")
        return result

    def transport(self, value):
        if isinstance(value, dict):
            return {key: (copy.deepcopy(item) if key == "text" else self.transport(item))
                    for key, item in value.items() if key not in WITHHELD_KEYS}
        if isinstance(value, list):
            return [self.transport(item) for item in value]
        return self.json(value)

    def scan(self, text):
        lowered = text.casefold()
        if (("/home/" in lowered or "users" in lowered)
                and LOCAL_PATH.search(text.replace("\\\\", "\\"))):
            return True
        if "@" in text and any(match.group().lower() not in PUBLIC_CONTACTS
                               for match in EMAIL.finditer(TEX_RESULT_MACRO.sub("", text))):
            return True
        if any(token.casefold() in lowered for token in self.sensitive_tokens):
            return True
        return any(value in text for value in self.revisions)


def scientific_record(record):
    """All task fields and nontransport result fields, including failed status/seed."""
    return {"trial": record["trial"], "result": {
        key: value for key, value in record["result"].items()
        if key not in SCIENTIFIC_RESULT_EXCLUSIONS}}


def scientific_digest(path):
    result = hashlib.sha256()
    count = 0
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                result.update((canonical(scientific_record(json.loads(line))) + "\n").encode())
                count += 1
    return count, result.hexdigest()


def transform_records(source, destination, privacy, scientific_proof=None):
    digest = hashlib.sha256()
    count = 0
    scientific = hashlib.sha256()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(source, "rt", encoding="utf-8") as input_stream, destination.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=6) as output:
            for line in input_stream:
                if not line.strip():
                    continue
                original = json.loads(line)
                record = privacy.record(original)
                scientific.update((canonical(scientific_record(original)) + "\n").encode())
                content = canonical(record) + "\n"
                if privacy.scan(content):
                    raise ValueError("Identifying scientific content or unresolved metadata; manual review needed")
                encoded = content.encode()
                output.write(encoded)
                digest.update(encoded)
                count += 1
    if scientific_proof is not None:
        scientific_proof.update(observations=count, scientific_fields_sha256=scientific.hexdigest())
    return count, digest.hexdigest()


def source_paths(repo, complete_manuscript):
    paths = [repo / "auspicious" / name for name in SOURCE_MODULES]
    paths += [repo / "scripts" / name for name in SOURCE_SCRIPTS]
    paths += [repo / "pyproject.toml"]
    for directory in ("data", "research/datasets", "research/protocols"):
        paths.extend(path for path in (repo / directory).rglob("*")
                     if path.is_file() and path.suffix.lower() in {".json", ".md", ".py"})
    paths.append(repo / "research/datasets/FinQA-LICENSE")
    for directory in ("research/tables/final", "research/paper/generated", "research/submission"):
        paths.extend(path for path in (repo / directory).rglob("*")
                     if path.is_file() and path.suffix.lower() in {".csv", ".json", ".tex", ".bib", ".sty", ".bst", ".pdf", ".md"}
                     and path.name not in {"CLAIM_VALIDATION.json", *EXCLUDED_SUBMISSION_RECEIPTS})
    for directory in ("research/figures/final", "research/figures/diagrams"):
        paths.extend(path for path in (repo / directory).glob("*.pdf") if path.is_file())
    review = repo / "research/review-response/evidence"
    for pattern in ("*.csv", "*.tex", "COHORTS.json"):
        paths.extend(review.glob(pattern))
    for name in ("PROSPECTIVE_VALIDATION.md", "MATERIAL_REVIEW_STATUS.json"):
        path = repo / "research/review-response" / name
        if path.exists():
            paths.append(path)
    if complete_manuscript:
        for name in ("manuscript.tex", "supplement.tex", "Mahurat_Manuscript.pdf", "Mahurat_Supplement.pdf"):
            if not (repo / "research/submission" / name).is_file():
                raise ValueError("Build the main manuscript and supplement before packaging")
    return sorted(set(paths))


def rebind_metadata(package, snapshots, privacy):
    path = package / "research/tables/final/ANALYSIS_MANIFEST.json"
    analysis = json.loads(path.read_text())
    analysis["campaign_sha256"] = sha(package / "research/campaign.json")
    analysis["input_snapshots"] = snapshots
    analysis["privacy_derivative"] = True
    analysis["provenance_scope"] = "Sanitized evidence and exact original scientific endpoints; authentic Git/cloud attestation retained privately."
    write_json(path, analysis)
    bound = sha(path)
    generated = package / "research/paper/generated"
    trace_path = generated / "CLAIM_TRACE.json"
    trace = json.loads(trace_path.read_text())
    trace["analysis_manifest_sha256"] = bound
    for entry in trace["values"].values():
        if entry["source"]["file"] == "ANALYSIS_MANIFEST.json":
            entry["source"]["sha256"] = bound
    write_json(trace_path, trace)
    examples_path = generated / "PAIRED_EXAMPLES.json"
    if examples_path.exists():
        examples = json.loads(examples_path.read_text())
        examples["analysis_manifest_sha256"] = bound
        write_json(examples_path, examples)
    cohorts_path = package / "research/review-response/evidence/COHORTS.json"
    if cohorts_path.exists():
        cohorts = json.loads(cohorts_path.read_text())
        # Replace artifact pointers wherever the materialized cohort schema
        # stores them, without changing any configuration or support values.
        def bind(value, run=None):
            if isinstance(value, list):
                return [bind(item, run) for item in value]
            if not isinstance(value, dict):
                return value
            run = value.get("run_id", value.get("dataset", run))
            out = {}
            for key, item in value.items():
                if run in snapshots and key in snapshots[run] and (key.endswith("sha256") or key == "privacy_derivative"):
                    out[key] = snapshots[run][key]
                else:
                    out[key] = bind(item, key if key in snapshots else run)
            return out
        cohorts = bind(cohorts)
        if isinstance(cohorts, dict):
            cohorts["privacy_derivative"] = True
        write_json(cohorts_path, cohorts)
    rebind_material_metadata(package)


def rebind_material_metadata(package):
    path = Path(package) / "research/review-response/MATERIAL_REVIEW_STATUS.json"
    if not path.exists():
        return
    status = json.loads(path.read_text())
    for material in status["materials"]:
        file = Path(package) / material["file"]
        value = json.loads(file.read_text(encoding="utf-8-sig"))
        canonical_hash = hashlib.sha256(canonical(value).encode()).hexdigest()
        if canonical_hash != material["canonical_json_sha256"]:
            raise ValueError("Privacy transformation changed actual material content: " + material["file"])
        material.setdefault("original_file_sha256", material["sha256"])
        material["sha256"] = sha(file)
        material["privacy_derivative_byte_binding"] = True
    status["privacy_derivative"] = True
    status["material_binding_scope"] = "sha256 binds derivative file bytes; original_file_sha256 binds unchanged private source bytes; canonical JSON content is identical. No independent review approval is inferred."
    write_json(path, status)


def check_pdf(path, privacy):
    """Inspect decoded PDF text and metadata; compressed bytes are insufficient."""
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("Building a review PDF package requires PyMuPDF for the identifier check") from exc
    with fitz.open(path) as document:
        if document.embfile_names():
            raise ValueError("Embedded files need a separate anonymity review: " + path.name)
        text = json.dumps(document.metadata) + "\n" + "\n".join(page.get_text() for page in document)
        if privacy.scan(text):
            raise ValueError("Direct identifier in decoded PDF text/metadata: " + path.name)


REVIEW_README = """# MAHURAT anonymous review evidence

This derivative contains the complete 47,352-observation scientific campaign,
including exact prompts, trial identities, raw answer text, parsed outputs,
failed-output statuses and requested settings. It is not an aggregate-only
manuscript bundle. Engineering preflights and unrelated historical artifacts
are excluded from the scientific denominator.

Identifying local/cloud/repository metadata has been withheld or consistently
aliased. Original collection fingerprints are explicitly unavailable in this
derivative; no authentic attestation has been silently renewed. The authors
retain the unchanged private originals. The per-run scientific digests in
ANONYMOUS_MANIFEST.json bind exact task objects and nontransport result fields.
Transport response IDs/signatures and identifying error metadata are excluded
from those digests; answer text, parsed values, status and seeds are included.

Use Python 3.12 on Linux/macOS or WSL. No API access, credentials or model
libraries are needed. From this extracted directory run:

```sh
python -B scripts/package_review_submission.py verify --directory . --replay
```

The command verifies file/content hashes and per-run scientific digests, reruns
the unchanged descriptive analyzer from all retained raw records, byte-compares
every one of the 27 frozen CSVs, and checks the numerical LaTeX claim trace.
Fresh replay manifests have timestamps and derivative artifact hashes; they are
not expected to equal the private original provenance bytes. Replay outputs
are written below runs/. Runtime-generated CLAIM_VALIDATION.json is excluded
from the shipped inventory. Regeneration is scientific verification of retained
responses, not new model sampling.

Direct analysis command:

```sh
python -B scripts/analyze_validation_campaign.py --out runs/replayed-tables
```

Main paper and supplement: research/submission/Mahurat_Manuscript.pdf and
Mahurat_Supplement.pdf. Editable TeX sources use the official ACL style and
research/paper/generated/numbers.tex. Run pdflatex, bibtex, pdflatex twice in
research/submission (a TeX installation is separate from raw-data analysis).
For example, from the extracted root:

```sh
cd research/submission
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Manuscript manuscript.tex
bibtex Mahurat_Manuscript
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Manuscript manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Manuscript manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Supplement supplement.tex
bibtex Mahurat_Supplement
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Supplement supplement.tex
pdflatex -interaction=nonstopmode -halt-on-error -jobname=Mahurat_Supplement supplement.tex
```

Do not substitute the private-repository build helper: its private proof receipt
is deliberately absent here. These commands render the supplied checked data;
the separate --replay command regenerates the scientific CSVs from raw records.
Vector plots are under research/figures/. Exact cohort configuration and
additional evidence are under research/review-response/evidence/.

All estimates are finite-corpus descriptive measurements. Independent bilingual
validation, reviewed fresh materials and the proposed ordering/graded-cost
collection have not been represented as completed. Anonymization reduces
direct author identifiers; distinctive scientific content can remain linkable.
Human authors must inspect the complete review package before submission.

Third-party material: FinQA data/evaluator retain their upstream MIT notice in
research/datasets/FinQA-LICENSE. The official ACL style retains its upstream
notices. No new license for the authors' research material is invented here.
"""


def build(repo, destination, archive, receipt, complete_manuscript=True):
    repo, destination = Path(repo).resolve(), Path(destination).resolve()
    archive = Path(archive).resolve() if archive else None
    if destination == repo or repo.is_relative_to(destination):
        raise ValueError("Destination cannot contain the source repository")
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Use a new empty destination; existing review editions are preserved")
    if archive and archive.exists():
        raise ValueError("Archive already exists; preserve the prior edition")
    campaign = json.loads((repo / "research/campaign.json").read_text())
    privacy = PrivacyTransform.discover(repo, campaign)
    paths = source_paths(repo, complete_manuscript)
    destination.mkdir(parents=True, exist_ok=True)
    source_checks = {}
    for source in paths:
        relative = source.relative_to(repo).as_posix()
        safe_member(relative)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        original = sha(source)
        if source.suffix.lower() == ".json":
            write_json(target, privacy.json(json.loads(source.read_text(encoding="utf-8-sig"))))
        elif source.suffix.lower() in {".py", ".md", ".toml", ".tex", ".bib", ".sty", ".bst"}:
            # Code and scientific text must be preserved. Fail closed on direct
            # identities instead of silently modifying a scoring implementation.
            content = source.read_text(encoding="utf-8-sig")
            if privacy.scan(content):
                raise ValueError("Identifying source text requires a separately reviewed derivative: " + relative)
            target.write_bytes(source.read_bytes())
        else:
            shutil.copyfile(source, target)
        if source.suffix.lower() == ".pdf":
            check_pdf(target, privacy)
        source_checks[relative] = {"original_sha256": original}
    write_json(destination / "research/campaign.json", privacy.json(campaign))
    snapshots = {}
    scientific = {}
    for definition in definitions(campaign):
        name = definition["run_id"]
        print("Anonymizing complete scientific run:", name, flush=True)
        source = repo / "research/evidence" / name
        target = destination / "research/evidence" / name
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / "trials.jsonl.gz", target / "trials.jsonl.gz")
        proof = {}
        count, raw_hash = transform_records(source / "records.jsonl.gz", target / "records.jsonl.gz", privacy, proof)
        if count != definition["expected_trials"]:
            raise ValueError("Scientific roster count changed")
        scientific[name] = {**proof,
                            "raw_records_privacy_transformed": True,
                            "trial_objects_and_prompt_bytes_unchanged": True}
        snapshot = privacy.json(json.loads((source / "snapshot.json").read_text()))
        snapshot.update(raw_records_sha256=raw_hash,
                        compressed_records_sha256=sha(target / "records.jsonl.gz"),
                        compressed_roster_sha256=sha(target / "trials.jsonl.gz"),
                        privacy_derivative=True,
                        provenance_scope="Derived hashes; original cloud/Git attestation withheld, exact scientific fields unchanged")
        write_json(target / "snapshot.json", snapshot)
        snapshots[name] = snapshot
        write_json(target / "run.json", privacy.json(json.loads((source / "run.json").read_text(encoding="utf-8-sig"))))
        terminal_path = source / "download-complete.json"
        terminal = json.loads(terminal_path.read_text(encoding="utf-8-sig")) if terminal_path.exists() else {}
        terminal = privacy.json(terminal)
        terminal["privacy_derivative"] = True
        terminal["verification_scope"] = "Original completion flag retained; derivative file integrity is verified by the anonymous manifest"
        write_json(target / "download-complete.json", terminal)
        for item in sorted((source / "inputs").glob("*")):
            if item.suffix != ".json":
                continue
            write_json(target / "inputs" / item.name,
                       privacy.json(json.loads(item.read_text(encoding="utf-8-sig"))))
        for filename in ("records.jsonl.gz", "trials.jsonl.gz", "snapshot.json", "run.json", "download-complete.json"):
            original = source / filename
            if original.exists():
                source_checks[(target / filename).relative_to(destination).as_posix()] = {"original_sha256": sha(original)}
    rebind_metadata(destination, snapshots, privacy)
    (destination / "REVIEW_README.md").write_bytes(REVIEW_README.encode())
    files = {}
    for path in sorted(destination.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(destination).as_posix()
        files[name] = {"sha256": sha(path), "bytes": path.stat().st_size,
                       "privacy_transformed": source_checks.get(name, {}).get("original_sha256") not in (None, sha(path))}
        if path.suffix.lower() in {".json", ".csv", ".md", ".tex", ".bib", ".py", ".sty", ".bst", ".toml"}:
            if privacy.scan(path.read_text(encoding="utf-8-sig")):
                raise ValueError("Remaining direct identifier: " + name)
    manifest = {"schema_version": SCHEMA,
                "kind": "anonymous_review_privacy_derivative",
                "scientific_observations": sum(item["observations"] for item in scientific.values()),
                "scientific_fields": "Exact trial object and result fields except raw_response/response_id/error transport metadata",
                "collection_attestation": "Authentic private originals retained; identifying provenance withheld, not newly attested",
                "original_collector_git_revisions_withheld": True,
                "complete_manuscript": complete_manuscript,
                "scientific_runs": scientific, "files": files,
                "frozen_csvs": {path.name: sha(path) for path in sorted((destination / "research/tables/final").glob("*.csv"))},
                "anonymity_scope": "Direct infrastructure/account identifiers only; scientific content may remain linkable. Human author review required."}
    write_json(destination / MANIFEST, manifest)
    check = verify(destination)
    archive_info = None
    if archive:
        archive_info = archive_package(destination, archive)
    report = {"schema_version": SCHEMA, "passed": True, "archive": archive_info,
              "manifest_sha256": sha(destination / MANIFEST), "validation": check,
              "canonical_evidence_edited": False,
              "complete_manuscript": complete_manuscript,
              "source_to_derivative": {name: {**row, "derivative_sha256": files[name]["sha256"]}
                                       for name, row in source_checks.items() if name in files},
              "scope": "Anonymous privacy derivative; table replay is a separate verify --replay step. No new empirical collection or independent human review."}
    if receipt:
        write_json(receipt, report)
    return report


def archive_package(directory, archive):
    root, archive = Path(directory), Path(archive)
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            name = path.relative_to(root).as_posix()
            if path.relative_to(root).parts[0] == "runs" or name in RUNTIME_FILES or "__pycache__" in path.parts:
                continue
            safe_member(name)
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, path.read_bytes())
    return {"file": archive.name, "sha256": sha(archive), "bytes": archive.stat().st_size}


def seal_traces(directory, archive, receipt=None):
    """Regenerate blinded observation/weight traces before sealing a review ZIP.

    Run on POSIX with the analysis Python. This adds evidence derived from the
    sanitized records, not relabelled traces from identifying original bytes.
    """
    root = Path(directory).resolve()
    first_replay = verify(root, replay=True)
    manifest = json.loads((root / MANIFEST).read_text())
    target = root / "research/review-response/evidence"
    source = root / "runs/evidence-replay"
    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.iterdir()):
        if path.is_file():
            shutil.copyfile(path, target / path.name)
    for filename in ("cohort-config.tex", "scenario-sensitivity.tex"):
        generated = root / "runs" / filename
        presented = root / "research/submission/generated" / filename
        if presented.exists() and sha(generated) != sha(presented):
            raise ValueError("Derivative trace generation changes the compiled submission table: " + filename)
    current_script = Path(__file__).resolve()
    shipped_script = root / "scripts/package_review_submission.py"
    if current_script != shipped_script:
        shutil.copyfile(current_script, shipped_script)
    rebind_material_metadata(root)
    manifest["derivative_trace"] = {
        "raw_reanalysis_performed": True,
        "frozen_csvs_byte_identical": first_replay["frozen_csvs_byte_identical"],
        "scored_and_weighted_trace_source": "Regenerated from sanitized records; source-file and semantic record hashes bind this derivative",
        "verification_file": "research/review-response/evidence/REANALYSIS_VERIFICATION.json"}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        if (name == MANIFEST or path.relative_to(root).parts[0] == "runs"
                or "__pycache__" in path.parts or name in RUNTIME_FILES):
            continue
        previous = manifest["files"].get(name, {})
        manifest["files"][name] = {"sha256": sha(path), "bytes": path.stat().st_size,
                                   "privacy_transformed": previous.get("privacy_transformed", False)}
    write_json(root / MANIFEST, manifest)
    validation = verify(root)
    archive_info = archive_package(root, archive)
    report = json.loads(Path(receipt).read_text()) if receipt and Path(receipt).exists() else {}
    report.update(passed=True, archive=archive_info, manifest_sha256=sha(root / MANIFEST),
                  validation=validation, derivative_trace=manifest["derivative_trace"],
                  canonical_evidence_edited=False,
                  scope="Complete blinded scientific derivative; all27 CSVs replayed exactly and sanitized observation/weight traces regenerated. Fresh archive extraction must be verified separately.")
    for name, row in report.get("source_to_derivative", {}).items():
        if name in manifest["files"]:
            row["derivative_sha256"] = manifest["files"][name]["sha256"]
    if "scripts/package_review_submission.py" in report.get("source_to_derivative", {}):
        report["source_to_derivative"]["scripts/package_review_submission.py"]["original_sha256"] = sha(current_script)
    if receipt:
        write_json(receipt, report)
    return report


def verify(directory, replay=False):
    root = Path(directory).resolve()
    manifest = json.loads((root / MANIFEST).read_text())
    if manifest.get("schema_version") != SCHEMA or manifest.get("kind") != "anonymous_review_privacy_derivative":
        raise ValueError("Unknown anonymous package format")
    for name, entry in manifest["files"].items():
        safe_member(name)
        target = root / name
        if (not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(root)
                or target.stat().st_size != entry["bytes"]
                or sha(target) != entry["sha256"]):
            raise ValueError("Package file missing or changed: " + name)
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
              and path.relative_to(root).parts[0] != "runs"
              and "__pycache__" not in path.relative_to(root).parts
              and path.relative_to(root).as_posix() not in RUNTIME_FILES}
    if actual != set(manifest["files"]) | {MANIFEST}:
        raise ValueError("Unexpected or unindexed package files")
    count = 0
    for name, expected in manifest["scientific_runs"].items():
        n, digest = scientific_digest(root / "research/evidence" / name / "records.jsonl.gz")
        if n != expected["observations"] or digest != expected["scientific_fields_sha256"]:
            raise ValueError("Scientific-field content mismatch: " + name)
        count += n
    if count != manifest["scientific_observations"]:
        raise ValueError("Scientific denominator changed")
    result = {"passed": True, "files_checked": len(manifest["files"]),
              "anonymous_manifest_sha256": sha(root / MANIFEST),
              "scientific_observations_checked": count, "scientific_runs_checked": len(manifest["scientific_runs"]),
              "raw_reanalysis_performed": False}
    if replay:
        output = root / "runs/replayed-tables"
        subprocess.run([sys.executable, "-B", "scripts/analyze_validation_campaign.py", "--out", str(output)],
                       cwd=root, check=True)
        found = {path.name: sha(path) for path in output.glob("*.csv")}
        if found != manifest["frozen_csvs"]:
            changed = sorted(set(found) ^ set(manifest["frozen_csvs"]) |
                             {name for name in set(found) & set(manifest["frozen_csvs"])
                              if found[name] != manifest["frozen_csvs"][name]})
            raise ValueError("Replayed frozen tables differ: " + str(changed))
        subprocess.run([sys.executable, "-B", "scripts/verify_paper_claims.py"], cwd=root, check=True)
        trace_script = root / "scripts/verify_publishability_evidence.py"
        if trace_script.exists():
            subprocess.run([sys.executable, "-B", str(trace_script),
                            "--frozen-dir", "research/tables/final", "--reanalysis-dir", str(output),
                            "--out", "runs/evidence-replay", "--cohort-tex", "runs/cohort-config.tex"], cwd=root, check=True)
        result.update(raw_reanalysis_performed=True, frozen_csvs_byte_identical=len(found),
                      numeric_claim_trace_verified=True, derivative_trace_regenerated=trace_script.exists())
        write_json(root / "runs/ANONYMOUS_REPLAY_VERIFICATION.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build_parser = commands.add_parser("build")
    build_parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    build_parser.add_argument("--destination", required=True)
    build_parser.add_argument("--archive")
    build_parser.add_argument("--receipt")
    build_parser.add_argument("--allow-incomplete-manuscript", action="store_true",
                              help="Evidence-only smoke build; receipt clearly marks incomplete manuscript")
    verify_parser = commands.add_parser("verify")
    verify_parser.add_argument("--directory", default=".")
    verify_parser.add_argument("--replay", action="store_true")
    verify_parser.add_argument("--receipt", help="Write a separate verification receipt outside the package inventory")
    seal_parser = commands.add_parser("seal-traces", help="POSIX: reanalyze blinded evidence, include derivative traces and seal a complete ZIP")
    seal_parser.add_argument("--directory", required=True)
    seal_parser.add_argument("--archive", required=True)
    seal_parser.add_argument("--receipt")
    args = parser.parse_args()
    if args.command == "build":
        report = build(args.repo, args.destination, args.archive, args.receipt,
                       not args.allow_incomplete_manuscript)
        print(json.dumps({key: value for key, value in report.items() if key != "source_to_derivative"}, indent=2))
    elif args.command == "verify":
        report = verify(args.directory, args.replay)
        if args.receipt:
            write_json(args.receipt, report)
        print(json.dumps(report, indent=2))
    else:
        report = seal_traces(args.directory, args.archive, args.receipt)
        print(json.dumps({key: value for key, value in report.items() if key != "source_to_derivative"}, indent=2))


if __name__ == "__main__":
    main()
