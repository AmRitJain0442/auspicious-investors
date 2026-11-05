"""Detached Cloud Run execution with ADC, bounded requests and durable GCS checkpoints."""
from __future__ import annotations

import argparse
from collections import Counter
import contextlib
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import time
import uuid
import zipfile

from .core import _select_trials, atomic_text, canonical, read_jsonl, run_trials, strict_json, write_jsonl
from .budget import BudgetExhausted, BudgetLedger
from .gemini import GeminiProvider
from .stimuli import build_trials


def estimate_cost(trials, spec):
    """Conservative planning bound, not a Cloud Billing spending limit.

    UTF-8 request bytes plus 1024 overhead tokens bound text input conservatively.
    Reserve the maximum output and every allowed HTTP attempt; ignore caching discounts.
    Cloud retries are disabled, so they cannot multiply this reservation.
    """
    for value in (spec["model_budget_usd"], *spec["prices_usd_per_million"].values()):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError("Budget and recorded token prices must be positive finite numbers")
    if "pricing_valid_until" in spec and dt.datetime.now(dt.timezone.utc).date() > dt.date.fromisoformat(spec["pricing_valid_until"]):
        raise ValueError("Recorded model pricing has expired; verify prices before starting a new run")
    provider = GeminiProvider(spec["model"], project=spec["project"], **spec["generation"])
    input_tokens = 0
    for trial in trials:
        body = {"contents": [{"role": "user", "parts": [{"text": trial["prompt"]}]}],
                "generationConfig": provider.generation}
        input_tokens += len(json.dumps(body, ensure_ascii=False).encode("utf-8")) + 1024
    attempts = spec["generation"].get("max_attempts", 4)
    output_tokens = len(trials) * spec["generation"]["max_output_tokens"]
    prices = spec["prices_usd_per_million"]
    upper = attempts * (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000
    return {"trials": len(trials), "max_attempts_per_trial": attempts,
            "conservative_input_tokens_per_attempt": input_tokens,
            "max_output_tokens_per_attempt": output_tokens,
            "model_cost_upper_bound_usd": upper, "model_budget_usd": spec["model_budget_usd"],
            "pricing_source": spec["pricing_source"],
            "note": "Planning bound at the recorded prices; excludes cloud infrastructure and tax."}


class Checkpoint:
    def __init__(self, bucket, prefix, interval=30):
        self.bucket, self.prefix, self.interval = bucket, prefix, interval
        self.last = 0.0

    def __call__(self, connection, directory, force=False):
        if not force and time.monotonic() - self.last < self.interval:
            return
        target = directory / "checkpoint.sqlite"
        with contextlib.closing(sqlite3.connect(target)) as backup:
            connection.backup(backup)
            # A connection context manager commits but does not close. Flush copied
            # WAL pages into one self-contained file before uploading the snapshot.
            backup.execute("PRAGMA journal_mode=DELETE")
        self.bucket.blob(self.prefix + "/checkpoint.sqlite").upload_from_filename(str(target))
        counts = dict(connection.execute("SELECT status,COUNT(*) FROM results GROUP BY status"))
        self.bucket.blob(self.prefix + "/progress.json").upload_from_string(canonical({
            "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "counts": counts,
            "stored": sum(counts.values()), "state": "running"}), content_type="application/json")
        self.last = time.monotonic()


def upload_tree(bucket, prefix, directory):
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.name != ".lock" and not path.name.endswith(("-wal", "-shm")):
            bucket.blob(prefix + "/" + path.relative_to(directory).as_posix()).upload_from_filename(str(path))


def _guarded_collection(trials, trials_path, output, provider, spec, bucket, prefix, root, protocol_path, spec_hash):
    """Each bounded chunk reserves all request attempts before any of its calls."""
    size = spec.get("budget_chunk_trials", 400)
    pair_size = len({t["condition"] for t in trials})
    if type(size) is not int or size < pair_size or size % pair_size:
        raise ValueError("budget_chunk_trials must be a positive whole-pair multiple")
    ledger = BudgetLedger(bucket.blob(prefix + "/budget-ledger.json"), root / "budget-ledger.json",
                          spec_hash, spec["model_budget_usd"])
    checkpoint = Checkpoint(bucket, prefix)
    ordered = _select_trials(trials, None)
    completed = set()
    if (output / "journal.sqlite").exists():
        with sqlite3.connect(output / "journal.sqlite") as connection:
            completed = {row[0] for row in connection.execute("SELECT trial_id FROM results")}
    executed, summary = 0, None
    try:
        for end in range(size, len(ordered) + size, size):
            end = min(end, len(ordered))
            pending = [t for t in _select_trials(trials, end) if t["trial_id"] not in completed]
            if not pending:
                continue
            bound = estimate_cost(pending, spec)["model_cost_upper_bound_usd"]
            ledger.reserve(pending, bound)
            summary = run_trials(trials_path, output, provider, concurrency=spec["concurrency"],
                                 limit=end, prereg_path=protocol_path, checkpoint=checkpoint,
                                 engineering_smoke=_engineering_smoke(spec, trials))
            records = read_jsonl(output / "records.jsonl")
            pending_ids = {t["trial_id"] for t in pending}
            batch = [r for r in records if r["trial"]["trial_id"] in pending_ids]
            ledger.settle(batch, spec, estimate_cost)
            executed += summary["executed"]
            completed.update(r["trial"]["trial_id"] for r in batch)
    except BudgetExhausted:
        records = read_jsonl(output / "records.jsonl") if (output / "records.jsonl").exists() else []
        write_jsonl(output / "records.jsonl", records)
        summary = {"executed": executed, "stored": len(records), "selected": len(trials),
                   "total_trials": len(trials), "counts": dict(Counter(r["result"]["status"] for r in records)),
                   "complete": False, "output": str(output), "budget_exhausted": True}
        atomic_text(output / "summary.json", json.dumps(summary, indent=2) + "\n")
        return summary, dict(ledger.state)
    if summary is None:
        summary = run_trials(trials_path, output, provider, concurrency=spec["concurrency"],
                             prereg_path=protocol_path, checkpoint=checkpoint,
                             engineering_smoke=_engineering_smoke(spec, trials))
    summary["executed"] = executed
    atomic_text(output / "summary.json", json.dumps(summary, indent=2) + "\n")
    return summary, dict(ledger.state)


def _engineering_smoke(spec, trials):
    """Smoke declarations only change the permission/order collection gate."""
    declared = bool((spec.get("collection_plan") or {}).get("engineering_smoke"))
    return declared and any("permission_context" in trial for trial in trials)


def run_cloud(bucket_name, run_id, directory="/work"):
    from google.cloud import storage
    from google.api_core.exceptions import PreconditionFailed

    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,100}", run_id):
        raise ValueError("Invalid run identifier")
    bucket = storage.Client().bucket(bucket_name)
    prefix = "runs/" + run_id
    raw = bucket.blob(prefix + "/run.json").download_as_bytes()
    spec = strict_json(raw.decode("utf-8"))
    if spec.get("budget_mode", "static") not in ("static", "guarded_chunks"):
        raise ValueError("budget_mode must be static or guarded_chunks")
    if os.environ.get("AUSPICIOUS_SOURCE_REVISION") and spec.get("source_revision") != os.environ["AUSPICIOUS_SOURCE_REVISION"]:
        raise ValueError("Run specification source revision does not match this container")
    spec_hash = hashlib.sha256(raw).hexdigest()
    status_blob = bucket.blob(prefix + "/status.json")
    if status_blob.exists():
        prior = strict_json(status_blob.download_as_text())
        if prior.get("spec_sha256") != spec_hash:
            raise ValueError("Run specification changed; use a new run identifier")
        if prior.get("state") in {"completed", "completed_with_errors"}:
            print(canonical(prior), flush=True)
            return prior
    owner = os.environ.get("CLOUD_RUN_EXECUTION") or uuid.uuid4().hex
    lease = bucket.blob(prefix + "/lease.json")
    try:
        lease.upload_from_string(canonical({"owner": owner, "created_at": dt.datetime.now(dt.timezone.utc).isoformat()}),
                                 content_type="application/json", if_generation_match=0)
    except PreconditionFailed:
        raise ValueError("This run is already owned by another execution; inspect its lease before resuming") from None
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    state = {"state": "running", "run_id": run_id, "spec_sha256": spec_hash, "execution": owner,
             "project": spec["project"], "model": spec["model"], "bucket": bucket_name,
             "source_revision": spec.get("source_revision"), "container_image": spec.get("container_image"),
             "started_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    checkpoint_blob = bucket.blob(prefix + "/checkpoint.sqlite")
    try:
        status_blob.upload_from_string(canonical(state), content_type="application/json")
        inputs = root / "inputs"
        inputs.mkdir(exist_ok=True)
        design = Path(spec["design_config"])
        shutil.copyfile(design, inputs / "design.json")
        design_spec = strict_json(design.read_text(encoding="utf-8"))
        material_path = Path(design_spec["data_path"])
        if not material_path.is_absolute():
            material_path = design.parent / material_path
        shutil.copyfile(material_path, inputs / "stimuli.json")
        atomic_text(inputs / "run.json", raw.decode("utf-8"))
        protocol_path = None
        if spec.get("collection_plan") is not None:
            protocol_path = inputs / "collection-plan.json"
            atomic_text(protocol_path, canonical(spec["collection_plan"]) + "\n")
        builder = spec.get("study_builder", "standard")
        if builder == "timing_cost_priority":
            from .validation import build_timing_trials
            built = build_timing_trials(design, inputs / "trials.jsonl")
        elif builder == "permission_ordering":
            from .permission import build_permission_trials, require_collection_ready
            plan = spec.get("collection_plan") or {}
            files = plan.get("image_files_sha256")
            if not isinstance(files, dict) or not files:
                raise ValueError("Permission runs need collection_plan.image_files_sha256; prepare them with "
                                 "scripts/prepare_permission_run.py")
            for name, expected in sorted(files.items()):
                if not Path(name).is_file() or hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
                    raise ValueError(f"{name} in this image differs from the prepared run specification; "
                                     "rebuild the image from the commit that prepared it")
            extension = inputs / "permission-extension.json"
            shutil.copyfile(Path(spec["permission_extension"]), extension)
            built = build_permission_trials(design, extension, inputs / "trials.jsonl")
            # Refuse before any budget reservation or upload of a collectable run.
            require_collection_ready(read_jsonl(inputs / "trials.jsonl"), inputs / "trials.jsonl",
                                     engineering_smoke=bool(plan.get("engineering_smoke")),
                                     exploratory_authorization=plan.get("unreviewed_exploratory_authorization"))
        elif builder == "standard":
            built = build_trials(design, inputs / "trials.jsonl")
        else:
            raise ValueError("Unknown study_builder")
        trials = read_jsonl(inputs / "trials.jsonl")
        estimate = estimate_cost(trials, spec)
        if spec.get("budget_mode", "static") == "static" and estimate["model_cost_upper_bound_usd"] > spec["model_budget_usd"]:
            raise ValueError("Conservative request-cost bound exceeds this run's model budget")
        atomic_text(root / "cost-plan.json", json.dumps(estimate, indent=2) + "\n")
        atomic_text(root / "design-summary.json", json.dumps(built, indent=2) + "\n")
        upload_tree(bucket, prefix, inputs.parent)
        output = root / "model"
        output.mkdir(exist_ok=True)
        if checkpoint_blob.exists():
            checkpoint_blob.download_to_filename(str(output / "journal.sqlite"))
        provider = GeminiProvider(spec["model"], project=spec["project"], **spec["generation"])
        ledger_state = None
        if spec.get("budget_mode") == "guarded_chunks":
            summary, ledger_state = _guarded_collection(trials, inputs / "trials.jsonl", output, provider, spec,
                                                       bucket, prefix, root, protocol_path, spec_hash)
        else:
            summary = run_trials(inputs / "trials.jsonl", output, provider, concurrency=spec["concurrency"],
                                 prereg_path=protocol_path, checkpoint=Checkpoint(bucket, prefix),
                                 engineering_smoke=_engineering_smoke(spec, trials))
        from .analysis import analyze
        analyze(output / "records.jsonl", root / "analysis", bootstrap=0, trials_path=inputs / "trials.jsonl",
                inference_method="descriptive")
        if builder == "permission_ordering":
            from .permission import analyze_permission
            analyze_permission(output / "records.jsonl", inputs / "trials.jsonl", root / "permission-analysis")
        if spec.get("exploratory_split_tables"):
            analyze(output / "records.jsonl", root / "analysis-all-splits-exploratory", bootstrap=0,
                    trials_path=inputs / "trials.jsonl", evaluation_splits=("train", "dev", "test"),
                    inference_method="descriptive")
        records = read_jsonl(output / "records.jsonl")
        usage = {"promptTokenCount": 0, "candidatesTokenCount": 0, "thoughtsTokenCount": 0,
                 "totalTokenCount": 0, "cachedContentTokenCount": 0}
        for record in records:
            for key in usage:
                usage[key] += record["result"].get("usage", {}).get(key, 0)
        terminal = ("budget_exhausted" if summary.get("budget_exhausted") else
                    "completed_with_errors" if summary["counts"].get("error") else "completed")
        state.update(state=terminal, budget_ledger=ledger_state,
                     summary=summary, usage=usage, cost_plan=estimate,
                     finished_at=dt.datetime.now(dt.timezone.utc).isoformat())
        hashes = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in root.rglob("*") if p.is_file() and p.name != ".lock"
                  and not p.name.endswith(("-wal", "-shm"))}
        atomic_text(root / "checksums.json", json.dumps(hashes, indent=2) + "\n")
        with zipfile.ZipFile(root / "results.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(root.rglob("*")):
                if path.is_file() and path.name not in {"results.zip", ".lock"} and not path.name.endswith(("-wal", "-shm")):
                    archive.write(path, path.relative_to(root))
        upload_tree(bucket, prefix, root)
        status_blob.upload_from_string(canonical(state), content_type="application/json")
        print(canonical(state), flush=True)
        return state
    except BaseException as exc:
        state.update(state="failed", error_type=type(exc).__name__,
                     finished_at=dt.datetime.now(dt.timezone.utc).isoformat())
        status_blob.upload_from_string(canonical(state), content_type="application/json")
        raise
    finally:
        lease.delete(if_generation_match=lease.generation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    run_cloud(args.bucket, args.run_id)


if __name__ == "__main__":
    main()
