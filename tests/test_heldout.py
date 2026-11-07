"""Held-out materials: translations stay isolated and the verification gate binds the exact texts."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from auspicious.core import read_jsonl
from auspicious.stimuli import build_trials

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepare_heldout_runs", ROOT / "scripts/prepare_heldout_runs.py")
heldout = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(heldout)


class HeldoutMaterialTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "data/heldout-stimuli.json").read_text(encoding="utf-8"))

    def test_only_the_translated_context_texts_differ_from_the_transfer_materials(self):
        original = json.loads((ROOT / "data/transfer-stimuli.json").read_text(encoding="utf-8"))
        stripped = deepcopy(self.data)
        stripped.pop("translation_review")
        stripped["status"] = original["status"]
        for language in heldout.TRANSLATED:
            for template in stripped["languages"][language].values():
                for key in [k for k in template["scenarios"] if k.startswith("transfer_")]:
                    del template["scenarios"][key]
        self.assertEqual(stripped, original)

    def test_verification_binds_the_exact_translated_texts(self):
        record = {"status": "verified_by_translator", "verified_by": "Translator", "verified_at": "2026-11-06T10:00:00+05:30",
                  "texts_sha256": heldout.texts_sha256(self.data)}
        self.data["translation_review"] = record
        self.assertTrue(heldout.translation_status(self.data)[0])
        edited = deepcopy(self.data)
        edited["languages"]["bn"]["t2"]["scenarios"]["transfer_pension_bridge"] += "।"
        self.assertFalse(heldout.translation_status(edited)[0])
        for missing in ("verified_by", "verified_at"):
            incomplete = deepcopy(self.data)
            incomplete["translation_review"][missing] = " "
            self.assertFalse(heldout.translation_status(incomplete)[0])

    def test_unverified_translation_authorization_is_explicit_and_bound(self):
        current = heldout.texts_sha256(self.data)
        record = {"decision": "collect_unverified_translations_exploratory", "translation_verified": False,
                  "texts_sha256": current, "authorization_quote": "Collect as unverified exploratory",
                  "authorization_source": "test"}
        self.assertEqual(heldout.unverified_authorization(record, current), record)
        for key, value in (("texts_sha256", "0" * 64), ("translation_verified", True), ("decision", "verified"),
                           ("authorization_quote", " ")):
            with self.assertRaises(SystemExit):
                heldout.unverified_authorization({**record, key: value}, current)

    def test_language_design_builds_every_language_on_all_24_contexts(self):
        with tempfile.TemporaryDirectory() as folder:
            build_trials(ROOT / "examples/heldout-languages.json", Path(folder) / "trials.jsonl")
            rows = read_jsonl(Path(folder) / "trials.jsonl")
        self.assertEqual(len(rows), 4320)
        for language in ("en", *heldout.TRANSLATED):
            self.assertEqual(len({r["scenario_id"] for r in rows if r["language"] == language}), 24)


if __name__ == "__main__":
    unittest.main()
