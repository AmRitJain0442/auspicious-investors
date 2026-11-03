"""Prepare Cloud Run specifications for the block-order/graded-permission study; makes no model calls.

Always writes an engineering-smoke specification (``check-<run-id>``). Writes the empirical
specification only when the materials pass the collection gate: an approved base review manifest
and approved finance and English-clarity reviews bound to the extension hash. Run from the
repository root; design, extension and review files must live under examples/ or data/, the
only material directories copied into the container image.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from auspicious.cloud import estimate_cost  # noqa: E402
from auspicious.core import read_jsonl  # noqa: E402
from auspicious.permission import STUDY_BUILDER, build_permission_trials  # noqa: E402

IMAGE_DIRECTORIES = ("examples", "data")


def _in_image(path, label):
    resolved = (ROOT / path).resolve()
    if Path(path).is_absolute() or not any(resolved.is_relative_to(ROOT / folder) for folder in IMAGE_DIRECTORIES):
        raise SystemExit(f"{label} {path} must be a repository-relative file under {IMAGE_DIRECTORIES}")
    if not resolved.is_file():
        raise SystemExit(f"{label} {path} does not exist")
    return resolved


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _spec(args, template, design, smoke):
    design_path = _in_image(design, "Design")
    config = json.loads(design_path.read_text(encoding="utf-8"))
    for key in ("data_path", "review_path"):
        if config.get(key):
            _in_image((design_path.parent / config[key]).resolve().relative_to(ROOT), f"Design {key}")
    extension_path = _in_image(args.extension, "Extension")
    with tempfile.TemporaryDirectory() as folder:
        built = build_permission_trials(design_path, extension_path, Path(folder) / "trials.jsonl")
        trials = read_jsonl(Path(folder) / "trials.jsonl")
    pair_size = len({trial["condition"] for trial in trials})
    spec = {**template, "project": args.project, "source_revision": args.source_revision,
            "container_image": args.image, "design_config": Path(design).as_posix(),
            "study_builder": STUDY_BUILDER, "permission_extension": Path(args.extension).as_posix(),
            "budget_mode": "guarded_chunks", "budget_chunk_trials": pair_size * 200, "bootstrap": 0,
            "exploratory_split_tables": False,
            "collection_plan": {"study_id": STUDY_BUILDER, "planned_trials": len(trials),
                                "design_config_sha256": _sha(design_path),
                                "extension_file_sha256": _sha(extension_path),
                                "extension_sha256": built["extension_sha256"],
                                "review_context_sha256": built["review_context_sha256"],
                                "collection_ready": built["collection_ready"],
                                "engineering_smoke": smoke, "excluded_from_empirical_results": smoke,
                                "model": template["model"],
                                "role": "engineering smoke; never empirical evidence" if smoke else
                                        "block-order and graded-permission timing study"}}
    estimate = estimate_cost(trials, spec)
    spec["model_budget_usd"] = max(10, math.ceil(estimate["model_cost_upper_bound_usd"] * 1.25 / 10) * 10)
    return spec, built, estimate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--source-revision", required=True, help="Commit built into the container image")
    parser.add_argument("--image", required=True, help="Immutable container image digest")
    parser.add_argument("--design", default="examples/permission-study.json")
    parser.add_argument("--smoke-design", default="examples/permission-smoke.json")
    parser.add_argument("--extension", default="examples/permission-extension-draft.json")
    parser.add_argument("--template", default="cloud/run-template.json")
    parser.add_argument("--out", default="runs/permission-preparation")
    args = parser.parse_args()
    template = json.loads((ROOT / args.template).read_text(encoding="utf-8"))
    report = {}
    for smoke, design, run_id in ((True, args.smoke_design, "check-" + args.run_id), (False, args.design, args.run_id)):
        spec, built, estimate = _spec(args, template, design, smoke)
        entry = {"planned_trials": built["trials"], "collection_ready": built["collection_ready"],
                 "upper_bound_usd": estimate["model_cost_upper_bound_usd"], "allowance_usd": spec["model_budget_usd"]}
        if smoke or built["collection_ready"]:
            target = ROOT / args.out / run_id / "run.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
            entry["run_spec"] = str(target)
        else:
            entry["not_written"] = built["collection_blockers"]
        report[run_id] = entry
    print(json.dumps(report, indent=2))
    return 0 if all("run_spec" in entry for entry in report.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
