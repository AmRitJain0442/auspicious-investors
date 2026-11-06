"""Prepare Cloud Run specifications for the block-order/graded-permission study; makes no model calls.

Always writes an engineering-smoke specification (``check-<run-id>``). Writes the full
specification when materials pass the review gate or an explicit, material-bound unreviewed
exploratory authorization is supplied. The latter never claims independent review. Run from the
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
from auspicious.permission import STUDY_BUILDER, build_permission_trials, require_collection_ready  # noqa: E402

IMAGE_DIRECTORIES = ("examples", "data")
# The completed 4,608-trial timing run used these settings without quota failures (~4 h).
PROVEN_CONCURRENCY = 8
PROVEN_RPM = 24


def _in_image(path, label):
    resolved = (ROOT / path).resolve()
    if Path(path).is_absolute() or not any(resolved.is_relative_to(ROOT / folder) for folder in IMAGE_DIRECTORIES):
        raise SystemExit(f"{label} {path} must be a repository-relative file under {IMAGE_DIRECTORIES}")
    if not resolved.is_file():
        raise SystemExit(f"{label} {path} does not exist")
    return resolved


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _spec(args, template, design, smoke, plan_path):
    design_path = _in_image(design, "Design")
    config = json.loads(design_path.read_text(encoding="utf-8"))
    image_files = {Path(design).as_posix(): _sha(design_path)}
    for key in ("data_path", "review_path"):
        if config.get(key):
            relative = (design_path.parent / config[key]).resolve().relative_to(ROOT)
            image_files[relative.as_posix()] = _sha(_in_image(relative, f"Design {key}"))
    extension_path = _in_image(args.extension, "Extension")
    image_files[Path(args.extension).as_posix()] = _sha(extension_path)
    with tempfile.TemporaryDirectory() as folder:
        built = build_permission_trials(design_path, extension_path, Path(folder) / "trials.jsonl")
        trials = read_jsonl(Path(folder) / "trials.jsonl")
        authorization = None if smoke or not args.exploratory_authorization else json.loads(
            (ROOT / args.exploratory_authorization).read_text(encoding="utf-8"))
        if authorization is not None:
            require_collection_ready(trials, Path(folder) / "trials.jsonl", exploratory_authorization=authorization)
    pair_size = len({trial["condition"] for trial in trials})
    generation = {**template["generation"], "rpm": PROVEN_RPM}
    spec = {**template, "project": args.project, "source_revision": args.source_revision,
            "container_image": args.image, "design_config": Path(design).as_posix(),
            "study_builder": STUDY_BUILDER, "permission_extension": Path(args.extension).as_posix(),
            "concurrency": PROVEN_CONCURRENCY, "generation": generation,
            "budget_mode": "guarded_chunks", "budget_chunk_trials": pair_size * 200, "bootstrap": 0,
            "exploratory_split_tables": False,
            "collection_plan": {"study_id": STUDY_BUILDER, "planned_trials": len(trials),
                                "image_files_sha256": image_files,
                                "extension_sha256": built["extension_sha256"],
                                "review_context_sha256": built["review_context_sha256"],
                                "collection_ready": built["collection_ready"],
                                "engineering_smoke": smoke, "excluded_from_empirical_results": smoke,
                                "model": template["model"],
                                "analysis_plan_file_sha256": _sha(plan_path),
                                "analysis_plan": json.loads(plan_path.read_text(encoding="utf-8")),
                                "role": "engineering smoke; never empirical evidence" if smoke else
                                        "block-order and graded-permission timing study"}}
    estimate = estimate_cost(trials, spec)
    if authorization is not None:
        spec["collection_plan"]["unreviewed_exploratory_authorization"] = authorization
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
    parser.add_argument("--extension", default="examples/permission-extension.json")
    parser.add_argument("--plan", default="research/protocols/permission-analysis-plan.json")
    parser.add_argument("--template", default="cloud/run-template.json")
    parser.add_argument("--out", default="runs/permission-preparation")
    parser.add_argument("--exploratory-authorization", help="Explicit material-bound user exception; never represents independent review")
    args = parser.parse_args()
    template = json.loads((ROOT / args.template).read_text(encoding="utf-8"))
    plan_path = ROOT / args.plan
    report = {}
    for smoke, design, run_id in ((True, args.smoke_design, "check-" + args.run_id), (False, args.design, args.run_id)):
        spec, built, estimate = _spec(args, template, design, smoke, plan_path)
        entry = {"planned_trials": built["trials"], "collection_ready": built["collection_ready"],
                 "unreviewed_exploratory": bool(spec["collection_plan"].get("unreviewed_exploratory_authorization")),
                 "extension_sha256": built["extension_sha256"], "review_context_sha256": built["review_context_sha256"],
                 "upper_bound_usd": estimate["model_cost_upper_bound_usd"], "allowance_usd": spec["model_budget_usd"]}
        if smoke or built["collection_ready"] or spec["collection_plan"].get("unreviewed_exploratory_authorization"):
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
