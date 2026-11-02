"""Independent hand-calculated checks for the new evidence/weight exposure."""
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_publishability_evidence import (
    jsonl_gzip, leave_one_out, sha, verify_tables, weighted_pairs,
)


class PublishabilityEvidenceTests(unittest.TestCase):
    def test_exposed_weights_preserve_cells_templates_and_scenarios(self):
        pairs = []
        for scenario, language, template, values in [
            ("A", "en", "t1", [0, 0, 0]), ("A", "en", "t2", [20]),
            ("A", "hi", "t1", [10]), ("A", "hi", "t2", [40]),
            ("B", "en", "t1", [100]),
        ]:
            for value in values:
                pairs.append({"cluster": scenario, "a": {"language": language, "template_id": template},
                              "diff": {"gold_pct": value}})
        weights = list(weighted_pairs(pairs))
        self.assertAlmostEqual(sum(w for _, w in weights), 1)
        self.assertEqual(sum(p["diff"]["gold_pct"] * w for p, w in weights), 58.75)
        # The sole B observation has half the total weight, despite seven A observations.
        self.assertEqual(weights[-1][1], .5)

    def test_scenario_deletion_ranges_are_hand_computed(self):
        rows = [{"dataset": "fixture", "split": "test", "contrast": "event_minus_neutral",
                 "metric": "gold_pct", "scenario": s, "estimate": value}
                for s, value in [("A", 1), ("B", 4), ("C", 7)]]
        results = list(leave_one_out(rows))
        self.assertEqual([r["remaining_estimate"] for r in results], [5.5, 4, 2.5])
        self.assertEqual([r["full_bank_estimate"] for r in results], [4] * 3)
        duplicate = rows + [deepcopy(rows[0])]
        with self.assertRaisesRegex(ValueError, "Duplicate scenario"):
            list(leave_one_out(duplicate))

    def test_trace_compression_does_not_embed_local_filename_or_time(self):
        with tempfile.TemporaryDirectory() as name:
            first, second = Path(name) / "one.gz", Path(name) / "two.gz"
            for path in (first, second):
                with jsonl_gzip(path) as write:
                    write({"status": "error", "metrics": None})
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(json.loads(gzip.decompress(first.read_bytes())), {"status": "error", "metrics": None})

    def test_table_comparison_rejects_changed_evidence_or_values(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            paths = [root / "frozen", root / "reproduced"]
            for path in paths:
                path.mkdir()
                (path / "effects.csv").write_bytes(b"estimate\n1\n")
                (path / "ANALYSIS_MANIFEST.json").write_text(json.dumps({
                    "tables": {"effects.csv": sha(path / "effects.csv")}, "input_snapshots": {"fixture": "original"},
                }))
            _, _, comparisons = verify_tables(paths[1], paths[0])
            self.assertTrue(comparisons[0]["byte_identical"])
            (paths[1] / "effects.csv").write_bytes(b"estimate\n2\n")
            with self.assertRaisesRegex(ValueError, "CSV mismatch"):
                verify_tables(paths[1], paths[0])


if __name__ == "__main__":
    unittest.main()
