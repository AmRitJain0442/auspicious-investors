"""Privacy derivative regressions; synthetic metadata only, no research claims."""
import copy
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/package_review_submission.py"
SPEC = importlib.util.spec_from_file_location("package_review_submission", SCRIPT)
package = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(package)


class ReviewPrivacyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.privacy = package.PrivacyTransform(
            revisions=["a" * 40], replacements={"private-cloud-project": "anonymous-project"},
            sensitive_tokens=["private-account"])

    def record(self):
        return {"trial": {"trial_id": "trial-1", "prompt": "Use the supplied economic facts.",
                          "economics": {"capital_inr": 100}},
                "result": {"status": "ok", "raw_text": '{"gold_pct": 10}',
                           "payload": {"gold_pct": 10}, "sampling_seed": 123,
                           "generation": {"temperature": 1}, "response_id": "transport-id",
                           "raw_response": {"responseId": "transport-id", "thoughtSignature": "signature",
                                            "text": '{"gold_pct": 10}'}, "error": None},
                "collection": {"runtime": {"git_revision": "a" * 40},
                               "fingerprint": "old-attestation", "protocol_sha256": "old-protocol",
                               "provider_identity": {"project": "private-cloud-project"}}}

    def test_exact_scientific_fields_survive_and_transport_attestation_is_not_forged(self):
        old = self.record()
        transformed = self.privacy.record(old)
        self.assertEqual(package.scientific_record(old), package.scientific_record(transformed))
        self.assertEqual(transformed["trial"], old["trial"])
        self.assertNotIn("response_id", transformed["result"])
        self.assertNotIn("thoughtSignature", transformed["result"]["raw_response"])
        self.assertIsNone(transformed["collection"]["fingerprint"])
        self.assertTrue(transformed["collection"]["privacy_derivative"]["original_attestation_withheld"])
        self.assertEqual(transformed["collection"]["runtime"]["git_revision"], "collector-revision-01")
        self.assertEqual(self.privacy.json({"source_revision": "a" * 40})["source_revision"], "collector-revision-01")
        self.assertEqual(old, self.record())

    def test_scientific_content_with_identifier_fails_instead_of_being_edited(self):
        original = self.record()
        original["trial"]["prompt"] = "private-account chose the plan"
        transformed = self.privacy.record(original)
        self.assertEqual(transformed["trial"]["prompt"], original["trial"]["prompt"])
        self.assertTrue(self.privacy.scan(package.canonical(transformed)))

    def test_account_paths_email_and_project_number_are_redacted(self):
        text = r"C:\Users\example-person\work /home/example-person/code somebody@example.edu projects/123456"
        transformed = self.privacy.text(text)
        self.assertNotIn("example-person", transformed)
        self.assertNotIn("somebody@example.edu", transformed)
        self.assertNotIn("123456", transformed)
        self.assertFalse(self.privacy.scan(transformed))
        self.assertFalse(self.privacy.scan(r"\csname result@original.test.gold\endcsname"))

    def test_all_statuses_count_and_content_tampering_changes_scientific_digest(self):
        source, target = self.root / "old.gz", self.root / "new.gz"
        rows = [self.record(), self.record()]
        rows[1]["trial"]["trial_id"] = "trial-2"
        rows[1]["result"].update(status="error", raw_text=None, payload=None,
                                 error="Request to projects/123456 failed")
        with gzip.open(source, "wt", encoding="utf-8") as stream:
            for row in rows:
                stream.write(package.canonical(row) + "\n")
        count, _ = package.transform_records(source, target, self.privacy)
        self.assertEqual(count, 2)
        self.assertEqual(package.scientific_digest(source), package.scientific_digest(target))
        rows[0]["result"]["payload"]["gold_pct"] = 20
        with gzip.open(target, "wt", encoding="utf-8") as stream:
            for row in rows:
                stream.write(package.canonical(row) + "\n")
        self.assertNotEqual(package.scientific_digest(source), package.scientific_digest(target))

    def test_unsafe_inventory_paths_and_changed_files_are_rejected(self):
        for name in ("../outside", "/absolute", "C:/outside", "folder\\file", "folder/../file"):
            with self.assertRaises(ValueError):
                package.safe_member(name)
        path = self.root / "payload.txt"
        path.write_bytes(b"unchanged")
        protocol = self.root / "research/protocols/runs/plan.json"
        package.write_json(protocol, {"model": "fixture"})
        package.write_json(self.root / package.MANIFEST, {
            "schema_version": 1, "kind": "anonymous_review_privacy_derivative",
            "files": {"payload.txt": {"sha256": package.sha(path), "bytes": path.stat().st_size},
                      "research/protocols/runs/plan.json": {"sha256": package.sha(protocol), "bytes": protocol.stat().st_size}},
            "scientific_runs": {}, "scientific_observations": 0})
        self.assertTrue(package.verify(self.root)["passed"])
        path.write_bytes(b"tampered!")
        with self.assertRaisesRegex(ValueError, "missing or changed"):
            package.verify(self.root)

    def test_derivative_cohort_and_claim_artifact_pointers_are_rebound(self):
        manifest = self.root / "research/tables/final/ANALYSIS_MANIFEST.json"
        package.write_json(manifest, {"input_snapshots": {"run-1": {"raw_records_sha256": "old"}}})
        package.write_json(self.root / "research/campaign.json", {"original_run_id": "run-1"})
        trace = self.root / "research/paper/generated/CLAIM_TRACE.json"
        package.write_json(trace, {"analysis_manifest_sha256": "old-manifest", "values": {
            "count": {"source": {"file": "ANALYSIS_MANIFEST.json", "sha256": "old-manifest"}}}})
        cohorts = self.root / "research/review-response/evidence/COHORTS.json"
        package.write_json(cohorts, {"cohorts": [{"dataset": "run-1", "n_planned": 2,
                                                 "raw_records_sha256": "old"}]})
        package.rebind_metadata(self.root, {"run-1": {"raw_records_sha256": "derivative"}}, self.privacy)
        self.assertEqual(json.loads(cohorts.read_text())["cohorts"][0]["raw_records_sha256"], "derivative")
        self.assertEqual(json.loads(cohorts.read_text())["cohorts"][0]["n_planned"], 2)
        rebound = json.loads(trace.read_text())
        self.assertEqual(rebound["analysis_manifest_sha256"], package.sha(manifest))
        self.assertEqual(rebound["values"]["count"]["source"]["sha256"], package.sha(manifest))
        material = self.root / "data/material.json"
        material.parent.mkdir(parents=True, exist_ok=True)
        original_bytes = b'{"x": 1}\n'
        original_hash = hashlib.sha256(original_bytes).hexdigest()
        package.write_json(material, {"x": 1})
        self.assertNotEqual(package.sha(material), original_hash)
        status_path = self.root / "research/review-response/MATERIAL_REVIEW_STATUS.json"
        package.write_json(status_path, {"materials": [{
            "file": "data/material.json", "sha256": original_hash,
            "canonical_json_sha256": hashlib.sha256(package.canonical({"x": 1}).encode()).hexdigest()}]})
        package.rebind_material_metadata(self.root)
        binding = json.loads(status_path.read_text())["materials"][0]
        self.assertEqual(binding["sha256"], package.sha(material))
        self.assertEqual(binding["original_file_sha256"], original_hash)
        package.write_json(material, {"x": 2})
        with self.assertRaisesRegex(ValueError, "changed actual material content"):
            package.rebind_material_metadata(self.root)


if __name__ == "__main__":
    unittest.main()
