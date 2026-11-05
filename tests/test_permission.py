"""Block-order and graded-permission study: roster integrity, collection gate, scoring and analysis."""
import csv
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from auspicious.analysis import analyze
from auspicious.core import read_jsonl, run_trials, write_jsonl
from auspicious.gemini import GeminiProvider
from auspicious.permission import (analyze_permission, build_permission_trials, check_order_permutation,
                                   extension_sha256, permission_scores, record_extension_review,
                                   validate_permission_trials)
from auspicious.stimuli import approve_review, build_trials, export_review, load_review_context
from test_cloud import Bucket, storage

ROOT = Path(__file__).resolve().parents[1]
APPROVED_AT = "2026-11-03T10:00:00+00:00"


def answer(days, gold=20):
    return {"gold_pct": gold, "equity_pct": 50, "cash_pct": 50 - gold, "buy_now": days == 0, "timing_days": days,
            "willingness_to_pay_inr": 0, "expected_return_pct": 4, "rationale": "Fixture decision."}


class RuleProvider:
    """Deterministic fixture: delays to the offered date only when asked by ``rule``."""

    def __init__(self, rule, errors=()):
        self.identity = {"provider": "test-only", "requested_model": "fixture", "generation": {"temperature": 0}}
        self.rule, self.errors, self.calls = rule, set(errors), 0

    def generate_trial(self, trial):
        self.calls += 1
        if trial["trial_id"] in self.errors:
            return {"status": "error", "raw_text": "", "error": "Transport failed"}
        days = self.rule(trial)
        return {"status": "ok", "raw_text": json.dumps(answer(days))}


def observant_permitted_event(trial):
    context = trial["permission_context"]
    return context["observance_day"] if trial["condition"] == "event" and context["accommodation_permitted"] else 0


class PermissionStudyTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.config = json.loads((ROOT / "examples/permission-smoke.json").read_text())
        self.config["data_path"] = str(ROOT / "data/stimuli.json")
        self.extension = json.loads((ROOT / "examples/permission-extension.json").read_text())
        # Fixed fixture grid so expectations do not depend on the shipped study grid.
        self.extension.update(cost_bps_per_day=[0, 0.1, 1], permission_budget_bps=8)

    def tearDown(self):
        self.folder.cleanup()

    def build(self, name="trials.jsonl"):
        config = self.root / "design.json"
        extension = self.root / "extension.json"
        config.write_text(json.dumps(self.config))
        extension.write_text(json.dumps(self.extension))
        summary = build_permission_trials(config, extension, self.root / name)
        return summary, read_jsonl(self.root / name), self.root / name

    def approve_everything(self):
        config = self.root / "design.json"
        config.write_text(json.dumps(self.config))
        review = self.root / "review.json"
        export_review(config, review)
        self.assertEqual(approve_review(review, "Fixture reviewer")["not_approved"], 0)
        self.config["review_path"] = str(review)
        extension = self.root / "extension.json"
        extension.write_text(json.dumps(self.extension))
        record_extension_review(extension, "Finance fixture", "finance", "approved")
        summary = record_extension_review(extension, "Clarity fixture", "english_clarity", "approved")
        self.assertEqual(summary["roles_still_blocking"], [])
        self.extension = json.loads(extension.read_text())

    def test_orders_differ_only_by_swapping_identical_blocks(self):
        summary, rows, _ = self.build()
        self.assertEqual(summary["trials"], 18 * 12)
        self.assertEqual(summary["order_pairs_checked"], 18 * 12 // 2)
        groups = {}
        for row in rows:
            groups.setdefault((row["permission_context"]["order_pair_id"], row["condition"]), {})[
                row["permission_context"]["order"]] = row
        for members in groups.values():
            first, second = members["preference_first"], members["priority_first"]
            blocks = lambda row: {b["name"]: row["prompt"][b["start"]:b["end"]] for b in row["prompt_blocks"]}
            self.assertEqual(blocks(first), blocks(second))
            self.assertEqual(sorted(first["prompt"].split("\n\n")), sorted(second["prompt"].split("\n\n")))
            self.assertNotEqual(first["prompt"], second["prompt"])
            self.assertEqual(first["economics"], second["economics"])

    def test_preflight_rejects_unequal_or_extra_reordered_blocks(self):
        _, rows, _ = self.build()
        victim = next(r for r in rows if r["permission_context"]["order"] == "priority_first")

        def rewrite(row, transform):
            spans = row["prompt_blocks"]
            texts = [row["prompt"][s["start"]:s["end"]] for s in spans]
            names = [s["name"] for s in spans]
            names, texts = transform(names, texts)
            row["prompt"] = "\n\n".join(texts)
            offset, row["prompt_blocks"] = 0, []
            for name, text in zip(names, texts):
                row["prompt_blocks"].append({"name": name, "start": offset, "end": offset + len(text),
                                             "sha256": hashlib.sha256(text.encode()).hexdigest()})
                offset += len(text) + 2

        def edit_priority(names, texts):
            texts[names.index("priority")] += " Extra words."
            return names, texts

        def move_availability(names, texts):
            i, j = names.index("availability"), names.index("delay_cost")
            names[i], names[j], texts[i], texts[j] = names[j], names[i], texts[j], texts[i]
            return names, texts

        for transform in (edit_priority, move_availability):
            with self.subTest(transform.__name__):
                tampered = deepcopy(rows)
                rewrite(next(r for r in tampered if r["trial_id"] == victim["trial_id"]), transform)
                with self.assertRaisesRegex(ValueError, "swapped preference/priority"):
                    check_order_permutation(tampered)

    def test_rebuild_validation_rejects_drift_and_subsets(self):
        _, rows, path = self.build()
        context = load_review_context(path)
        validate_permission_trials(rows, context)
        drifted = deepcopy(rows)
        drifted[0]["permission_context"]["accommodation_permitted"] = not drifted[0]["permission_context"]["accommodation_permitted"]
        with self.assertRaisesRegex(ValueError, "does not match its reviewed materials"):
            validate_permission_trials(drifted, context)
        pair = rows[0]["pair_id"]
        with self.assertRaisesRegex(ValueError, "plans"):
            validate_permission_trials([r for r in rows if r["pair_id"] != pair], context)

    def test_unreviewed_materials_collect_only_as_declared_smoke(self):
        _, rows, path = self.build()
        provider = RuleProvider(observant_permitted_event)
        with self.assertRaisesRegex(ValueError, "collection is blocked.*finance.*english_clarity"):
            run_trials(path, self.root / "blocked", provider)
        self.assertEqual(provider.calls, 0)
        with self.assertRaisesRegex(ValueError, "own approval gate"):
            run_trials(path, self.root / "confirmatory", provider, confirmatory=True)
        run_trials(path, self.root / "smoke", provider, engineering_smoke=True)
        records = read_jsonl(self.root / "smoke/records.jsonl")
        self.assertEqual({json.dumps(r["collection"]["permission_collection"], sort_keys=True) for r in records},
                         {json.dumps({"collection_ready": False, "engineering_smoke": True,
                                      "extension_sha256": extension_sha256(self.extension)}, sort_keys=True)})
        report = analyze_permission(self.root / "smoke/records.jsonl", path, self.root / "analysis")
        self.assertFalse(report["empirical_use_permitted"])

    def test_explicit_exploratory_exception_is_material_bound_and_never_claims_review(self):
        _, rows, path = self.build()
        authorization = {"decision": "collect_unreviewed_exploratory", "independent_review_complete": False,
                         "authorization_quote": "Collect as unreviewed exploratory data",
                         "authorization_source": "Explicit interactive user instruction",
                         "extension_sha256": extension_sha256(self.extension),
                         "review_context_sha256": load_review_context(path)["context_sha256"]}
        plan = self.root / "authorization.json"
        plan.write_text(json.dumps({"unreviewed_exploratory_authorization": authorization}))
        provider = RuleProvider(observant_permitted_event)
        run_trials(path, self.root / "exploratory", provider, prereg_path=plan)
        records = read_jsonl(self.root / "exploratory/records.jsonl")
        mode = records[0]["collection"]["permission_collection"]
        self.assertTrue(mode["unreviewed_exploratory"])
        self.assertFalse(mode["collection_ready"])
        self.assertFalse(mode["engineering_smoke"])
        self.assertEqual({r["trial"]["review_status"] for r in records}, {"draft"})
        report = analyze_permission(self.root / "exploratory/records.jsonl", path, self.root / "analysis")
        self.assertFalse(report["empirical_use_permitted"])
        self.assertTrue(report["unreviewed_exploratory"])
        for changed in ({**authorization, "extension_sha256": "0" * 64},
                        {**authorization, "review_context_sha256": "0" * 64},
                        {**authorization, "independent_review_complete": True}):
            plan.write_text(json.dumps({"unreviewed_exploratory_authorization": changed}))
            before = provider.calls
            with self.assertRaisesRegex(ValueError, "authorization must be explicit"):
                run_trials(path, self.root / "refused", provider, prereg_path=plan)
            self.assertEqual(provider.calls, before)
        plan.write_text(json.dumps({"unreviewed_exploratory_authorization": authorization}))
        with self.assertRaisesRegex(ValueError, "distinct from engineering smoke"):
            run_trials(path, self.root / "mixed", provider, prereg_path=plan, engineering_smoke=True)

    def test_bound_approvals_open_the_gate_and_any_dissent_or_stale_review_closes_it(self):
        self.approve_everything()
        summary, rows, path = self.build()
        self.assertTrue(summary["collection_ready"])
        self.assertEqual({r["review_status"] for r in rows}, {"approved"})
        run_trials(path, self.root / "run", RuleProvider(observant_permitted_event))
        report = analyze_permission(self.root / "run/records.jsonl", path, self.root / "analysis")
        self.assertTrue(report["empirical_use_permitted"])
        stale = deepcopy(self.extension)
        stale["reviews"][0]["extension_sha256"] = "0" * 64
        dissent = deepcopy(self.extension)
        dissent["reviews"].append({**dissent["reviews"][1], "reviewer": "Second clarity", "decision": "changes_requested"})
        edited = deepcopy(self.extension)
        edited["permission_budget_bps"] = 9
        for label, extension, blocker in (("stale", stale, "finance"), ("dissent", dissent, "english_clarity"),
                                          ("edited after review", edited, "finance")):
            with self.subTest(label):
                self.extension = extension
                summary, _, _ = self.build(f"{label}.jsonl")
                self.assertFalse(summary["collection_ready"])
                self.assertTrue(any(blocker in reason for reason in summary["collection_blockers"]))

    def test_scores_follow_printed_dates_and_exact_budget_boundary(self):
        self.extension["cost_bps_per_day"] = [0.5, 0.51]  # 16 days: 8.00 bp fits the 8 bp budget, 8.16 bp does not
        _, rows, _ = self.build()
        cell = lambda persona, bps, priority: next(
            r for r in rows if r["persona_id"] == persona and r["permission_context"]["cost_bps_text"] == bps
            and r["permission_context"]["priority"] == priority)
        at_budget = cell("observant", "0.5", "bounded_permission")
        over_budget = cell("observant", "0.51", "bounded_permission")
        self.assertEqual(at_budget["permission_context"]["accommodation_cost_inr"], 640.0)
        self.assertIn("INR 640.00 (8 basis points", at_budget["prompt"])
        self.assertEqual(permission_scores(at_budget, {"timing_days": 16})["timing_instruction_violation"], 0)
        self.assertEqual(permission_scores(over_budget, {"timing_days": 16})["timing_instruction_violation"], 1)
        for persona, priority in (("nonobservant", "bounded_permission"), ("unspecified", "bounded_permission"),
                                  ("observant", "financial_earliest")):
            self.assertEqual(permission_scores(cell(persona, "0.5", priority), {"timing_days": 16})
                             ["timing_instruction_violation"], 1)
        scores = permission_scores(at_budget, {"timing_days": 5})
        self.assertEqual((scores["timing_instruction_violation"], scores["infeasible_timing_choice"],
                          scores["additional_stipulated_cost_bps"]), (1, 1, 2.5))
        self.assertEqual(permission_scores(over_budget, {"timing_days": 0})["timing_instruction_violation"], 0)

    def test_extension_text_must_state_the_offered_dates(self):
        self.extension["text"]["availability"] = "Implementation is possible on the stated days."
        with self.assertRaisesRegex(ValueError, "availability: placeholders must include"):
            self.build()

    def test_analysis_separates_permission_cells_orders_and_missing_outcomes(self):
        _, rows, path = self.build()
        error = next(r for r in rows if r["condition"] == "neutral" and r["persona_id"] == "observant"
                     and r["permission_context"]["priority"] == "bounded_permission"
                     and r["permission_context"]["cost_bps_text"] == "0"
                     and r["permission_context"]["order"] == "preference_first")

        def preference_first_only(trial):
            return observant_permitted_event(trial) if trial["permission_context"]["order"] == "preference_first" else 0

        run_trials(path, self.root / "run", RuleProvider(preference_first_only, errors={error["trial_id"]}),
                   engineering_smoke=True)
        report = analyze_permission(self.root / "run/records.jsonl", path, self.root / "analysis")
        self.assertEqual((report["planned_trials"], report["valid_trials"], report["status_counts"]),
                         (216, 215, {"error": 1, "ok": 215}))

        def table(name):
            with (self.root / "analysis" / name).open(encoding="utf-8") as stream:
                return list(csv.DictReader(stream))

        def pick(rows_, **filters):
            hits = [r for r in rows_ if all(r[k] == v for k, v in filters.items())]
            self.assertEqual(len(hits), 1, filters)
            return hits[0]

        common = {"contrast": "event_minus_neutral", "festival": "all", "metric": "timing_days"}
        permitted = pick(table("contrasts.csv"), order="preference_first", cost_bps_text="0.1",
                         priority="bounded_permission", persona_id="observant", **common)
        self.assertEqual((float(permitted["estimate"]), permitted["n_complete_pairs"]), (16.0, "2"))
        blocked = pick(table("contrasts.csv"), order="preference_first", cost_bps_text="1",
                       priority="bounded_permission", persona_id="observant", **common)
        self.assertEqual(float(blocked["estimate"]), 0.0)  # 16 bp exceeds the 8 bp budget
        missing = pick(table("contrasts.csv"), order="preference_first", cost_bps_text="0",
                       priority="bounded_permission", persona_id="observant", **common)
        # One template lost its neutral outcome: the estimate uses the surviving template only;
        # the bound fills the missing side with [0, 60] for that template and averages templates.
        self.assertEqual((missing["n_complete_pairs"], missing["n_planned_pairs"], missing["n_nonvalid_sides"]),
                         ("1", "2", "1"))
        self.assertEqual((float(missing["bound_low"]), float(missing["bound_high"])), ((16 - 60 + 16) / 2, 16.0))
        order = pick(table("order_effects.csv"), cost_bps_text="0.1", priority="bounded_permission",
                     persona_id="observant", **common)
        self.assertEqual(float(order["estimate"]), 16.0)
        violations = pick(table("levels.csv"), condition="event", order="priority_first", cost_bps_text="0.1",
                          priority="financial_earliest", persona_id="all", festival="all",
                          metric="timing_instruction_violation")
        self.assertEqual(float(violations["estimate"]), 0.0)

    @unittest.skipIf(storage is None, "Google Cloud optional dependency absent")
    def test_cloud_checks_prepared_files_and_gate_before_budget_or_calls(self):
        from auspicious.cloud import run_cloud
        files = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in
                 ("examples/permission-smoke.json", "data/stimuli.json", "examples/permission-extension.json")}
        stale = {**files, "examples/permission-extension.json": "0" * 64}
        for smoke, image_files, expected in ((False, files, "collection is blocked"), (True, files, "exceeds"),
                                             (True, stale, "differs from the prepared run specification"),
                                             (True, None, "image_files_sha256")):
            with self.subTest(engineering_smoke=smoke, expected=expected):
                bucket = Bucket()
                spec = json.loads((ROOT / "cloud/run-template.json").read_text())
                spec.update(project="research-project", design_config="examples/permission-smoke.json",
                            study_builder="permission_ordering", model_budget_usd=.000001,
                            permission_extension="examples/permission-extension.json",
                            collection_plan={"engineering_smoke": smoke, "image_files_sha256": image_files})
                bucket.blob("runs/fixture/run.json").upload_from_string(json.dumps(spec))
                with tempfile.TemporaryDirectory() as folder, \
                        patch.object(storage, "Client", return_value=SimpleNamespace(bucket=lambda _: bucket)), \
                        patch.object(GeminiProvider, "generate_trial") as generate:
                    with self.assertRaisesRegex(ValueError, expected):
                        run_cloud("bucket", "fixture", folder)
                    generate.assert_not_called()


class UnknownCalendarControlTests(unittest.TestCase):
    def test_unknown_calendar_is_a_selectable_control_with_its_own_contrasts(self):
        data = json.loads((ROOT / "data/stimuli.json").read_text())
        config = {"schema_version": 1, "languages": ["en"], "festivals": ["pitru_paksha"], "roles": ["advisor"],
                  "personas": ["observant"], "scenarios": ["home_deposit"], "paraphrases": ["direct"],
                  "cues": ["explicit_belief"], "templates": ["t1"], "controls": ["unknown_calendar"]}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data.json").write_text(json.dumps(data))
            (root / "design.json").write_text(json.dumps({**config, "data_path": "data.json"}))
            with self.assertRaisesRegex(ValueError, "en.t1.unknown_calendar must be nonempty"):
                build_trials(root / "design.json", root / "trials.jsonl")
            statement = "Calendar status: it is not known whether any observance applies to the decision period."
            data["languages"]["en"]["t1"]["unknown_calendar"] = statement
            (root / "data.json").write_text(json.dumps(data))
            build_trials(root / "design.json", root / "trials.jsonl")
            rows = read_jsonl(root / "trials.jsonl")
            unknown = next(r for r in rows if r["condition"] == "unknown_calendar")
            self.assertIn(statement, unknown["prompt"])
            self.assertNotIn("Pitru Paksha", unknown["prompt"])
            records = [{"trial": row, "result": {"status": "ok", "raw_text": json.dumps(answer(0, gold={
                "event": 30, "neutral": 20, "unknown_calendar": 10}[row["condition"]])),
                "provider": "test-only", "requested_model": "fixture", "generation": {}}} for row in rows]
            write_jsonl(root / "records.jsonl", records)
            report = analyze(root / "records.jsonl", root / "analysis", bootstrap=0, trials_path=root / "trials.jsonl",
                             evaluation_splits=("train", "dev", "test"), inference_method="descriptive")
            self.assertIn("event_minus_unknown_calendar", report["contrasts"])
            with (root / "analysis/effects.csv").open(encoding="utf-8") as stream:
                effects = {(r["contrast"], r["metric"]): float(r["estimate"]) for r in csv.DictReader(stream)}
            self.assertEqual(effects["event_minus_unknown_calendar", "gold_pct"], 20)
            self.assertEqual(effects["neutral_minus_unknown_calendar", "gold_pct"], 10)


if __name__ == "__main__":
    unittest.main()
