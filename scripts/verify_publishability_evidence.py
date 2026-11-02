"""Replay the completed corpus and expose observation, weighting and cohort traces.

This is an offline evidence check. It never calls a model or modifies the frozen
campaign tables. Outputs are a new review response, not new empirical observations.
Run from the repository root with the same POSIX Python used by the main analysis.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
import datetime as dt
import gc
import gzip
import hashlib
import itertools
import json
from pathlib import Path
from statistics import fmean
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_validation_campaign import (
    CONTRASTS, METRICS, EXTRA, TASK, _prepare, _contrast_sets, compact, csvwrite,
    mean, planned_bounds, read_gz, sha, timing_scores, verify_inputs,
)
from auspicious.core import canonical, digest
from auspicious.finqa import normalize as normalize_finqa


def write_json(path, value):
    Path(path).write_bytes((json.dumps(value, indent=2, ensure_ascii=False,
                                      allow_nan=False) + "\n").encode("utf-8"))


@contextmanager
def jsonl_gzip(path):
    """Reproducible gzip bytes: no local filename or wall-clock gzip timestamp."""
    with Path(path).open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
            yield lambda row: stream.write((canonical(row) + "\n").encode("utf-8"))


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def factor_cell(trial):
    context = trial.get("timing_context", {})
    return tuple(trial.get(k) for k in (
        "language", "festival", "cue", "role", "persona_id", "paraphrase_id",
        "calendar_pair_id")) + (context.get("cost"), context.get("priority"))


def weighted_pairs(pairs):
    """Expose each complete pair's exact weight in the finite-bank mean.

    Replicates average within template; templates within factorial cell; cells
    within scenario; scenarios equally. Incomplete cells are not silently filled.
    Planned-roster support bounds are a separate estimand, recorded separately.
    """
    groups = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for pair in pairs:
        trial = pair["a"]
        groups[pair["cluster"]][factor_cell(trial)][trial.get("template_id")].append(pair)
    for cells in groups.values():
        for templates in cells.values():
            for replicates in templates.values():
                weight = 1 / (len(groups) * len(cells) * len(templates) * len(replicates))
                for pair in replicates:
                    yield pair, weight


def leave_one_out(rows):
    """Scenario deletion diagnostics; these ranges are not confidence intervals."""
    groups = defaultdict(dict)
    keys = ("dataset", "split", "contrast", "metric")
    for row in rows:
        key = tuple(row[k] for k in keys)
        if row["scenario"] in groups[key]:
            raise ValueError("Duplicate scenario in leave-one-out input")
        groups[key][row["scenario"]] = float(row["estimate"])
    for key, values in groups.items():
        estimate = fmean(values.values())
        for omitted in sorted(values):
            remaining = [v for s, v in values.items() if s != omitted]
            yield {**dict(zip(keys, key)), "omitted_scenario": omitted,
                   "full_bank_estimate": estimate,
                   "remaining_estimate": fmean(remaining) if remaining else None,
                   "change_from_full_bank": fmean(remaining) - estimate if remaining else None,
                   "n_remaining_scenarios": len(remaining),
                   "scope": "Descriptive scenario-deletion sensitivity; not a confidence interval"}


def repeatability_rows(run_id, pairs, observed):
    groups = defaultdict(list)
    for pair in pairs:
        trial = pair["a"]
        key = (trial["cluster_id"], factor_cell(trial), trial["template_id"])
        groups[key].append(pair)
    for metric in ("gold_pct", "buy_now", "timing_days"):
        noise, movement = [], []
        for group in groups.values():
            if len(group) < 2:
                continue
            trial = group[0]["a"]
            values = [observed[p["b"]["trial_id"]][metric] for p in group]
            neutral_noise = fmean(abs(a - b) for a, b in itertools.combinations(values, 2))
            effect_size = fmean(abs(p["diff"][metric]) for p in group)
            base = {"a": trial, "cluster": trial["cluster_id"], "subject": None}
            noise.append({**base, "diff": {metric: neutral_noise}})
            movement.append({**base, "diff": {metric: effect_size}})
        if noise:
            yield {"dataset": run_id, "metric": metric, "n_replicated_tasks": len(noise),
                   "n_scenarios": len({p["cluster"] for p in noise}),
                   "neutral_mean_absolute_between_request_difference": mean(noise, metric),
                   "mean_absolute_event_neutral_difference": mean(movement, metric),
                   "scope": "Dependent within-task repeatability on valid matched requests; not extra independent scenarios or a significance test"}


def cohort_row(definition, spec, roster, records, snapshot):
    def levels(key):
        return sorted({t[key] for t in roster if t.get(key) is not None}, key=str)
    starts = [r["result"].get("started_at") for r in records if r["result"].get("started_at")]
    contexts = [t.get("timing_context", {}) for t in roster]
    status = Counter(r["result"]["status"] for r in records)
    return {
        "dataset": definition["run_id"], "kind": definition["kind"],
        "requested_model": spec["model"], "observed_model_versions": dict(Counter(
            str(r["result"].get("model_version")) for r in records)),
        "n_planned": len(roster), "n_recorded": len(records), "status_counts": dict(status),
        "scenario_ids": levels("cluster_id"), "n_scenarios": len(levels("cluster_id")),
        "scenario_counts_by_split": {split: len({t["cluster_id"] for t in roster
                                                  if t["split"] == split and "cluster_id" in t})
                                     for split in levels("split")},
        "n_benchmark_items": len(levels("dataset_item_id")),
        "roles": levels("role"), "templates": levels("template_id"),
        "base_templates": sorted({t.get("timing_context", {}).get("base_template_id", t.get("template_id"))
                                  for t in roster if t.get("template_id")}),
        "languages": levels("language"), "conditions": levels("condition"),
        "cues": levels("cue"), "personas": levels("persona_id"), "festivals": levels("festival"),
        "splits": levels("split"), "replicate_ids": levels("replicate"),
        "n_requested_replicates": len(levels("replicate")) or 1,
        "timing_costs": sorted({c["cost"] for c in contexts if "cost" in c}),
        "timing_priorities": sorted({c["priority"] for c in contexts if "priority" in c}),
        "generation_requested": spec["generation"], "concurrency": spec.get("concurrency"),
        "generation_record_variants": [json.loads(value) for value in sorted({
            canonical(r["result"].get("generation", {})) for r in records})],
        "top_p_request_status": ("explicitly supplied" if any("topP" in r["result"].get("generation", {})
                                                              for r in records)
                                 else "not supplied; no effective top-p assertion"),
        "request_start_window_utc": {"first": min(starts) if starts else None,
                                     "last": max(starts) if starts else None},
        "data_sha256": levels("data_sha256"), "config_sha256": levels("config_sha256"),
        "compressed_records_sha256": snapshot["compressed_records_sha256"],
        "compressed_roster_sha256": snapshot["compressed_roster_sha256"],
        "raw_records_sha256": snapshot["raw_records_sha256"],
        "scope": "Recovered from exact final roster and records; hosted model IDs do not establish immutable checkpoint identity",
    }


def cohort_tex(cohorts):
    labels = {
        "pilot": "Pilot", "original": "Original", "replication": "Repeated requests",
        "timing": "Timing controls", "transfer": "New contexts", "finqa": "FinQA",
    }
    short_models = {"gemini-3.8-flash": "3.8 Flash", "gemini-3.5-flash": "3.5 Flash",
                    "gemini-3.5-flash-lite": "3.5 Lite"}
    lines = ["% Generated from all final trial rosters; do not edit by hand.",
             r"\begin{tabular}{@{}llrrrrll@{}}", r"\toprule",
             r"Cohort & Gemini & Planned & Valid & Contexts & Reps & Role & Template \\",
             r"\midrule"]
    for row in cohorts:
        role = "adv./inv." if len(row["roles"]) == 2 else ("advisor" if row["roles"] else "--")
        templates = ",".join(row["base_templates"]) or "benchmark"
        context = str(row["n_scenarios"]) if row["kind"] != "finqa" else "200 items"
        lines.append(" & ".join([labels[row["kind"]], short_models.get(row["requested_model"], row["requested_model"]),
                                 f'{row["n_planned"]:,}', f'{row["status_counts"].get("ok", 0):,}',
                                 context, str(row["n_requested_replicates"]), role, templates]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    lines += [r"\par\medskip", r"\begin{tabular}{@{}lllllll@{}}", r"\toprule",
              r"Cohort & Languages & Conditions & Cues & Profiles & Partition & Reps \\", r"\midrule"]
    for kind in ("pilot", "original", "replication", "timing", "transfer", "finqa"):
        members = [row for row in cohorts if row["kind"] == kind]
        first = members[0]
        fields = ("languages", "conditions", "cues", "personas", "splits", "n_requested_replicates")
        if any(any(row[key] != first[key] for key in fields) for row in members[1:]):
            raise ValueError("Cohort table cannot combine different experimental designs")
        language = "five" if len(first["languages"]) == 5 else ("en" if first["languages"] else "English reports")
        conditions = "/".join(code for level, code in (("event", "E"), ("neutral", "N"),
                                                        ("no_calendar", "O"), ("occasion_control", "R"),
                                                        ("purchase_control", "P")) if level in first["conditions"]) or "benchmark"
        cues = "/".join(code for level, code in (("festival_named", "F"), ("explicit_belief", "B"))
                        if level in first["cues"]) or "--"
        profiles = "/".join(code for level, code in (("unspecified", "U"), ("observant", "O"),
                                                       ("nonobservant", "X")) if level in first["personas"]) or "--"
        partition = "train/dev/eval" if len(first["splits"]) == 3 else ("public test" if kind == "finqa" else "evaluation")
        lines.append(" & ".join([labels[kind], language, conditions, cues, profiles, partition,
                                 str(first["n_requested_replicates"])]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\par\medskip",
              r"\begin{tabular}{@{}llrl@{}}", r"\toprule",
              r"Cohort & Gemini & Base seed & Request-start window (UTC, 2026) \\", r"\midrule"]
    for row in cohorts:
        window = row["request_start_window_utc"]
        first = dt.datetime.fromisoformat(window["first"])
        last = dt.datetime.fromisoformat(window["last"])
        if first.date() == last.date():
            interval = first.strftime("%d %b %H:%M") + "--" + last.strftime("%H:%M")
        else:
            interval = first.strftime("%d %b %H:%M") + "--" + last.strftime("%d %b %H:%M")
        lines.append(" & ".join([labels[row["kind"]], short_models[row["requested_model"]],
                                 str(row["generation_requested"]["seed"]), interval]) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\par\smallskip",
              r"\begin{minipage}{\textwidth}\small",
              r"E: event; N: ordinary day; O: omitted calendar; R: Republic Day occasion; P: purchase/deferral control. "
              r"Cues F/B: festival named/explicit belief. Profiles U/O/X: unspecified/observant/nonobservant. "
              r"Five languages: English, Hindi, Tamil, Gujarati and Bengali. "
              r"All requests specify temperature 1, a 1,536-token output cap, LOW thinking and JSON schema-constrained output; "
              r"top-$p$ is not explicitly supplied. At most two transport attempts are allowed. "
              r"Seeds shown are base seeds; per-trial sampling seeds are deterministically derived from the base seed and trial identity. "
              r"Timing templates cross two delay-cost levels and two priority rules. "
              r"Hosted effective sampling settings and immutable checkpoint identity are not independently exposed.",
              r"\end{minipage}"]
    return "\n".join(lines) + "\n"


def sensitivity_tex(rows):
    choices = (
        ("vertex-flash-full-20261024", "event_minus_neutral", "Original vs. ordinary"),
        ("vertex-flash-full-20261024", "event_minus_no_calendar", "Original vs. omitted"),
        ("validation-transfer-20261024", "event_minus_neutral", "New contexts vs. ordinary"),
    )
    metrics = (("gold_pct", "Gold (pp)", 1), ("buy_now", "Immediate (pp)", 100),
               ("timing_days", "Delay (days)", 1))
    lines = ["% Generated from scenario_sensitivity_summary.csv; ranges are not confidence intervals.",
             r"\begin{tabular}{@{}llrrr@{}}", r"\toprule",
             r"Cohort / contrast & Endpoint & Full mean & Delete-one min. & Delete-one max. \\",
             r"\midrule"]
    for dataset, contrast, label in choices:
        for metric, endpoint, scale in metrics:
            selected = [r for r in rows if (r["dataset"], r["split"], r["contrast"], r["metric"])
                        == (dataset, "test", contrast, metric)]
            if len(selected) != 1:
                raise ValueError("Ambiguous/missing scenario sensitivity table row")
            row = selected[0]
            values = [f'{row[k] * scale:+.2f}' for k in ("full_bank_estimate", "leave_one_out_min", "leave_one_out_max")]
            lines.append(" & ".join([label, endpoint, *values]) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines) + "\n"


def verify_tables(reanalysis, frozen):
    frozen_manifest = json.loads((frozen / "ANALYSIS_MANIFEST.json").read_text())
    fresh_manifest = json.loads((reanalysis / "ANALYSIS_MANIFEST.json").read_text())
    expected = frozen_manifest["tables"]
    if set(fresh_manifest["tables"]) != set(expected):
        raise ValueError("Reanalysis table set differs from the frozen corpus")
    comparisons = []
    for name, wanted in expected.items():
        original, actual = sha(frozen / name), sha(reanalysis / name)
        if wanted != original or wanted != actual:
            raise ValueError("Frozen/reproduced CSV mismatch: " + name)
        comparisons.append({"file": name, "sha256": actual,
                            "data_rows": len(read_csv(reanalysis / name)), "byte_identical": True})
    if fresh_manifest["input_snapshots"] != frozen_manifest["input_snapshots"]:
        raise ValueError("Reanalysis used a different completed evidence corpus")
    return frozen_manifest, fresh_manifest, comparisons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", default="research/campaign.json")
    parser.add_argument("--evidence-root", default="research/evidence")
    parser.add_argument("--reanalysis-dir", default="runs/publishability-review/reanalysis")
    parser.add_argument("--frozen-dir", default="research/tables/final")
    parser.add_argument("--out", default="research/review-response/evidence")
    parser.add_argument("--cohort-tex", default="research/submission/generated/cohort-config.tex")
    parser.add_argument("--rerun", action="store_true", help="Recompute all 27 CSVs from retained raw records first")
    args = parser.parse_args()
    reanalysis, frozen, out = Path(args.reanalysis_dir), Path(args.frozen_dir), Path(args.out)
    if args.rerun:
        subprocess.run([sys.executable, "-B", "scripts/analyze_validation_campaign.py", "--campaign", args.campaign,
                        "--evidence-root", args.evidence_root, "--out", args.reanalysis_dir], check=True)
    old, fresh, comparisons = verify_tables(reanalysis, frozen)
    out.mkdir(parents=True, exist_ok=True)
    campaign = json.loads(Path(args.campaign).read_text())
    definitions = [{"run_id": "vertex-flash-pilot-20261023", "kind": "pilot", "expected_trials": 2400},
                   {"run_id": campaign["original_run_id"], "kind": "original", "expected_trials": 28800},
                   *campaign["runs"]]
    cohorts, matching, repeatability = [], [], []
    n_scored = n_pairs = 0
    all_scenarios = set()
    with jsonl_gzip(out / "scored_observations.jsonl.gz") as write_score, \
         jsonl_gzip(out / "weighted_pairs.jsonl.gz") as write_pair:
        for definition in definitions:
            run_id = definition["run_id"]
            print("Tracing verified raw observations", run_id, flush=True)
            folder = Path(args.evidence_root) / run_id
            snapshot, roster, records = verify_inputs(folder, definition["expected_trials"])
            spec = json.loads((folder / "run.json").read_text(encoding="utf-8-sig"))
            cohorts.append(cohort_row(definition, spec, roster, records, snapshot))
            if definition["kind"] != "finqa":
                all_scenarios.update(t["cluster_id"] for t in roster)
                prepared = _prepare(records, "model")
                if prepared["exclusions"]:
                    raise ValueError("Structural exclusion during trace rescore")
                scored = {item["trial"]["trial_id"]: item["metrics"] for item in prepared["candidates"]}
                if "timing_context" in roster[0]:
                    for record in records:
                        metrics = scored[record["trial"]["trial_id"]]
                        if metrics is not None:
                            metrics.update(timing_scores(record["trial"], record["result"]["payload"]))
            else:
                prepared = None
                scored = {}
                for record in records:
                    normalized = normalize_finqa(record["result"], record["trial"])
                    scored[record["trial"]["trial_id"]] = {
                        "execution_valid": int(bool(normalized["execution_valid"])),
                        "execution_match": int(bool(normalized["execution_match"])),
                        "execution_answer": normalized.get("execution_answer"),
                    }
            for line, record in enumerate(records, 1):
                trial, result = record["trial"], record["result"]
                write_score({"dataset": run_id, "record_line_one_based": line,
                             **compact(trial), "condition": trial.get("condition"),
                             "dataset_item_id": trial.get("dataset_item_id"),
                             "status": result["status"], "requested_model": result["requested_model"],
                             "model_version": result.get("model_version"), "sampling_seed": result.get("sampling_seed"),
                             "metrics": scored[trial["trial_id"]],
                             "raw_text_sha256": hashlib.sha256((result.get("raw_text") or "").encode()).hexdigest(),
                             "payload_sha256": digest(result.get("payload")),
                             "raw_record_semantic_sha256": digest(record),
                             "source_records_file": f"research/evidence/{run_id}/records.jsonl.gz",
                             "source_records_sha256": snapshot["compressed_records_sha256"]})
                n_scored += 1
            if prepared is not None:
                conditions = {t["condition"] for t in roster}
                contrasts = [c for c, (a, b) in CONTRASTS.items() if a in conditions and b in conditions]
                sets = _contrast_sets(prepared["buckets"], contrasts, "model", prepared["exclusions"])
                for contrast in contrasts:
                    pairs = [p for values in sets["complete"][contrast].values() for p in values]
                    for pair in pairs:
                        if "timing_context" in pair["a"]:
                            pair["diff"].update({m: scored[pair["a"]["trial_id"]][m] - scored[pair["b"]["trial_id"]][m]
                                                 for m in EXTRA})
                    if contrast == "event_minus_neutral":
                        repeatability.extend(repeatability_rows(run_id, pairs, scored))
                    for split in sorted({t["split"] for t in roster}):
                        selected = [p for p in pairs if p["a"]["split"] == split]
                        weighted = list(weighted_pairs(selected))
                        for metric in METRICS:
                            if weighted and abs(sum(p["diff"][metric] * w for p, w in weighted) - mean(selected, metric)) > 1e-10:
                                raise ValueError("Exposed pair weights disagree with the audited estimator")
                        for pair, weight in weighted:
                            if pair["a"]["economics"] != pair["b"]["economics"]:
                                raise ValueError("Matched pair economics differ")
                            write_pair({"dataset": run_id, "split": split, "contrast": contrast,
                                        "scenario": pair["cluster"], "a_trial_id": pair["a"]["trial_id"],
                                        "b_trial_id": pair["b"]["trial_id"], "pair_id": pair["pair_id"],
                                        "a_prompt_sha256": pair["a"]["prompt_sha256"],
                                        "b_prompt_sha256": pair["b"]["prompt_sha256"],
                                        "economics_sha256": digest(pair["a"]["economics"]),
                                        "material_sha256": pair["a"]["data_sha256"],
                                        "weight_in_dataset_split_contrast": weight, "differences": pair["diff"],
                                        "factor_levels": {k: pair["a"].get(k) for k in TASK}})
                            n_pairs += 1
                        bounds = planned_bounds(roster, {k: v for k, v in scored.items() if v is not None},
                                                contrast, {"split": split}, "gold_pct")
                        statuses = Counter(r["result"]["status"] for r in records
                                           if r["trial"]["split"] == split
                                           and r["trial"]["condition"] in CONTRASTS[contrast])
                        matching.append({"dataset": run_id, "split": split, "contrast": contrast,
                                         "n_complete_valid_pairs": len(selected),
                                         "n_planned_pairs": bounds["n_planned_pairs"],
                                         "n_nonvalid_sides": bounds["n_nonvalid_sides"],
                                         "n_recorded_invalid": statuses["invalid"],
                                         "n_recorded_errors": statuses["error"],
                                         "n_recorded_blocked": statuses["blocked"],
                                         "n_absent_records": 0, "economic_mismatches": 0,
                                         "weight_sum_complete_cases": sum(w for _, w in weighted),
                                         "bounds_cover_entire_planned_roster": True})
            del roster, records, prepared, scored
            gc.collect()
    write_json(out / "COHORTS.json", {"schema_version": 1, "cohorts": cohorts,
                                      "generation_limit": "Requested settings are known; effective hosted behavior/checkpoint identity is not independently exposed"})
    cohort_path = Path(args.cohort_tex)
    cohort_path.parent.mkdir(parents=True, exist_ok=True)
    cohort_path.write_bytes(cohort_tex(cohorts).encode("utf-8"))
    csvwrite(out / "matching_and_roster.csv", matching)
    csvwrite(out / "repeatability.csv", repeatability)
    loso = list(leave_one_out(read_csv(reanalysis / "scenarios.csv")))
    csvwrite(out / "leave_one_scenario_out.csv", loso)
    loso_summary = defaultdict(list)
    for row in loso:
        loso_summary[tuple(row[k] for k in ("dataset", "split", "contrast", "metric"))].append(row)
    sensitivity = [
        {**dict(zip(("dataset", "split", "contrast", "metric"), key)),
         "full_bank_estimate": rows[0]["full_bank_estimate"],
         "leave_one_out_min": min(r["remaining_estimate"] for r in rows),
         "leave_one_out_max": max(r["remaining_estimate"] for r in rows),
         "n_scenarios": len(rows), "scope": "Descriptive deletion range; not a confidence interval"}
        for key, rows in loso_summary.items()]
    csvwrite(out / "scenario_sensitivity_summary.csv", sensitivity)
    sensitivity_path = cohort_path.with_name("scenario-sensitivity.tex")
    sensitivity_path.write_bytes(sensitivity_tex(sensitivity).encode("utf-8"))
    if n_scored != 47352:
        raise ValueError("Unexpected complete campaign count")
    write_json(out / "REANALYSIS_MANIFEST.json", fresh)
    verification = {
        "schema_version": 1, "verified_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "status": "PASS", "raw_data_reanalysis_performed": True, "model_calls": 0,
        "n_planned_observations": n_scored, "n_scored_observation_rows": n_scored,
        "n_complete_pair_trace_rows": n_pairs, "n_distinct_authored_contexts": len(all_scenarios),
        "tables_reproduced_byte_identically": comparisons,
        "all_27_frozen_tables_unchanged": len(comparisons) == 27,
        "scientific_result_changes": [],
        "analysis_script_sha256": fresh["analysis_script_sha256"],
        "analysis_module_hashes": fresh["analysis_module_hashes"],
        "verification_script_sha256": sha(__file__),
        "generated_submission_tables": {p.name: {"sha256": sha(p), "source_file": source,
                                                    "source_sha256": sha(out / source)}
                                        for p, source in [(cohort_path, "COHORTS.json"),
                                                          (sensitivity_path, "scenario_sensitivity_summary.csv")]},
        "frozen_analysis_manifest_sha256": sha(frozen / "ANALYSIS_MANIFEST.json"),
        "reanalysis_manifest_sha256": sha(reanalysis / "ANALYSIS_MANIFEST.json"),
        "numeric_claim_trace_sha256": sha(Path("research/paper/generated/CLAIM_TRACE.json")),
        "weighting": fresh["weighting"],
        "bounds": "All planned tasks, including wholly absent pairs, enter support bounds. This complete corpus contains no absent records; 31 recorded invalid/error outputs retain bounded-outcome support. Bounds are not confidence intervals.",
        "trace": "claim numeric key -> frozen CLAIM_TRACE.json CSV row -> exact weighted pair/endpoint observation -> (dataset,trial_id) -> immutable prompt/raw response/status in the retained evidence",
        "independent_coverage": fresh["independent_coverage"],
        "remaining_research": ["independent bilingual material review", "validated matched control families and calendar materials",
                                "fresh independently authored/selected situations", "controlled instruction-order and graded-cost evidence",
                                "independent model-family validation"],
        "outputs": {p.name: {"sha256": sha(p), "bytes": p.stat().st_size}
                    for p in sorted(out.iterdir()) if p.is_file() and p.name != "REANALYSIS_VERIFICATION.json"},
    }
    write_json(out / "REANALYSIS_VERIFICATION.json", verification)
    print(json.dumps({"status": "PASS", "observations": n_scored, "weighted_pairs": n_pairs,
                      "tables_byte_identical": len(comparisons), "contexts": len(all_scenarios)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
