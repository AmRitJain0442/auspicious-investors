"""Held-out checks on the 24 later English contexts; makes no model calls.

Two designs use data/heldout-stimuli.json (the transfer materials plus Hindi, Tamil, Gujarati
and Bengali translations of the 24 context texts):

* examples/heldout-omission.json  - English, adds the no-calendar arm (ordinary-day vs omission
  reversal on contexts never inspected before collection).
* examples/heldout-languages.json - all five languages, Pitru Paksha, all profiles, both cues
  (cross-lingual imposed-observance check for clients without a stated preference).

Subcommands:

  record-translation-review --verified-by NAME   bind a translator's verification to the exact
                                                 translated texts (edit texts first, then record)
  prepare --run-prefix ID --project P --source-revision C --image DIGEST
                                                 write smoke, omission and (only after a bound
                                                 verification) languages run specifications
"""
import argparse
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from auspicious.cloud import estimate_cost  # noqa: E402
from auspicious.core import canonical, read_jsonl  # noqa: E402
from auspicious.stimuli import build_trials  # noqa: E402

DATA = ROOT / "data/heldout-stimuli.json"
TRANSLATED = ("hi", "ta", "gu", "bn")
DESIGNS = {"check": "examples/heldout-smoke.json", "omission": "examples/heldout-omission.json",
           "languages": "examples/heldout-languages.json"}
PLAN = "research/protocols/heldout-analysis-plan.json"
PROVEN_CONCURRENCY, PROVEN_RPM = 8, 24  # settings of the completed timing run


def translated_texts(data):
    contexts = [key for key in data["scenarios"] if key.startswith("transfer_")]
    return {language: {template: {key: data["languages"][language][template]["scenarios"][key] for key in contexts}
                       for template in sorted(data["languages"][language])} for language in TRANSLATED}


def texts_sha256(data):
    return hashlib.sha256(canonical(translated_texts(data)).encode("utf-8")).hexdigest()


def translation_status(data):
    review = data.get("translation_review") or {}
    current = texts_sha256(data)
    verified = (review.get("status") == "verified_by_translator" and review.get("texts_sha256") == current
                and str(review.get("verified_by", "")).strip() and str(review.get("verified_at", "")).strip())
    return bool(verified), current, review


def unverified_authorization(record, current):
    """An explicit user exception to collect on unverified AI translations; never a verification."""
    if (not isinstance(record, dict) or record.get("decision") != "collect_unverified_translations_exploratory"
            or record.get("translation_verified") is not False
            or record.get("texts_sha256") != current
            or not str(record.get("authorization_quote", "")).strip()
            or not str(record.get("authorization_source", "")).strip()):
        raise SystemExit("Unverified-translation authorization must be explicit, state translation_verified false "
                         f"and quote the current texts_sha256 {current}")
    return record


def record_translation_review(args):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    sha = texts_sha256(data)
    data["translation_review"] = {
        **{key: value for key, value in (data.get("translation_review") or {}).items()
           if key in ("drafted_by", "scope", "drafting_notes")},
        "status": "verified_by_translator", "verified_by": args.verified_by,
        "verified_at": datetime.now().astimezone().isoformat(), "texts_sha256": sha,
        "notes": args.notes}
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"data": str(DATA.relative_to(ROOT)), "texts_sha256": sha, "verified_by": args.verified_by}, indent=2))
    return 0


def _sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def prepare(args):
    template = json.loads((ROOT / args.template).read_text(encoding="utf-8"))
    verified, current, review = translation_status(json.loads(DATA.read_text(encoding="utf-8")))
    plan = json.loads((ROOT / PLAN).read_text(encoding="utf-8"))
    exception = None if verified or not args.unverified_translation_authorization else unverified_authorization(
        json.loads((ROOT / args.unverified_translation_authorization).read_text(encoding="utf-8")), current)
    report = {}
    for kind, design in DESIGNS.items():
        run_id = f"check-{args.run_prefix}" if kind == "check" else f"{args.run_prefix}-{kind}"
        with tempfile.TemporaryDirectory() as folder:
            built = build_trials(ROOT / design, Path(folder) / "trials.jsonl")
            trials = read_jsonl(Path(folder) / "trials.jsonl")
        smoke = kind == "check"
        pair_size = len({trial["condition"] for trial in trials})
        spec = {**template, "project": args.project, "source_revision": args.source_revision,
                "container_image": args.image, "design_config": design, "study_builder": "standard",
                "concurrency": PROVEN_CONCURRENCY, "generation": {**template["generation"], "rpm": PROVEN_RPM},
                "budget_mode": "guarded_chunks", "budget_chunk_trials": pair_size * 200, "bootstrap": 0,
                "exploratory_split_tables": False,
                "collection_plan": {"study_id": f"heldout_{kind}", "planned_trials": len(trials),
                                    "image_files_sha256": {design: _sha(design), "data/heldout-stimuli.json": _sha("data/heldout-stimuli.json")},
                                    "translated_texts_sha256": current, "translation_verified": verified,
                                    "engineering_smoke": smoke, "excluded_from_empirical_results": smoke,
                                    "model": template["model"], "analysis_plan_file_sha256": _sha(PLAN),
                                    "analysis_plan": plan}}
        if kind == "languages" and exception is not None:
            spec["collection_plan"]["unverified_translation_authorization"] = exception
        estimate = estimate_cost(trials, spec)
        spec["model_budget_usd"] = max(10, math.ceil(estimate["model_cost_upper_bound_usd"] * 1.25 / 10) * 10)
        entry = {"planned_trials": built["trials"], "upper_bound_usd": estimate["model_cost_upper_bound_usd"],
                 "allowance_usd": spec["model_budget_usd"]}
        if kind == "languages" and not verified and exception is None:
            entry["not_written"] = ("Translations of the 24 contexts are not verified: run record-translation-review "
                                    "after the translator has checked the current texts "
                                    f"(current texts_sha256 {current}; recorded {review.get('texts_sha256')})")
        else:
            target = ROOT / args.out / run_id / "run.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
            entry["run_spec"] = str(target)
        report[run_id] = entry
    print(json.dumps(report, indent=2))
    return 0 if all("run_spec" in entry for entry in report.values()) else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    review = commands.add_parser("record-translation-review")
    review.add_argument("--verified-by", required=True, help="Translator name, or e.g. 'Native-speaker translator (anonymous)'")
    review.add_argument("--notes", default="")
    run = commands.add_parser("prepare")
    run.add_argument("--run-prefix", required=True)
    run.add_argument("--project", required=True)
    run.add_argument("--source-revision", required=True, help="Commit built into the container image")
    run.add_argument("--image", required=True, help="Immutable container image digest")
    run.add_argument("--template", default="cloud/run-template.json")
    run.add_argument("--out", default="runs/heldout-preparation")
    run.add_argument("--unverified-translation-authorization",
                     help="Explicit user exception (JSON) to collect the languages run on unverified AI translations; "
                          "the run stays marked translation_verified false")
    args = parser.parse_args()
    return record_translation_review(args) if args.command == "record-translation-review" else prepare(args)


if __name__ == "__main__":
    raise SystemExit(main())
