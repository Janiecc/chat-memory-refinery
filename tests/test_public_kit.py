"""Offline contract and privacy-gate tests for the isolated public template."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from public_kit import pipeline as pipeline_module
from public_kit.__main__ import main
from public_kit.pipeline import iter_tasks, load_conversations, make_candidate
from public_kit.providers import MockExtractorProvider, OpenAICompatibleExtractor
from public_kit.sinks import JsonlSink


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "public_kit" / "examples" / "synthetic-export.json"


class PublicKitTests(unittest.TestCase):
    def test_active_user_path_and_stable_ids(self):
        tasks = list(iter_tasks(load_conversations(FIXTURE)))
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["text"], "Project Atlas switched to passkeys.")
        self.assertEqual(tasks[1]["source_refs"][0]["message_id"], "msg3")
        self.assertEqual(tasks, list(iter_tasks(load_conversations(FIXTURE))))

    def test_quote_required_and_never_auto_confirm(self):
        task = next(iter_tasks(load_conversations(FIXTURE)))
        row = MockExtractorProvider().extract(task).entries[0]
        row["confirmation"] = "confirmed"
        candidate = make_candidate(task, row)
        self.assertEqual(candidate["confirmation"], "tentative")
        self.assertEqual(candidate["status"], "pending_review")
        row["evidence_quote"] = "not found in input"
        with self.assertRaisesRegex(ValueError, "evidence"):
            make_candidate(task, row)

    def test_multiple_candidates_from_one_source_have_distinct_stable_ids(self):
        task = next(iter_tasks(load_conversations(FIXTURE)))
        first = {
            "title": "Authentication",
            "body": "Project Atlas switched to passkeys.",
            "evidence_quote": "Project Atlas switched to passkeys.",
            "type": "decision",
        }
        second = {
            "title": "Project",
            "body": "The project is named Atlas.",
            "evidence_quote": "Project Atlas",
            "type": "statement",
        }
        candidate_a = make_candidate(task, first)
        candidate_b = make_candidate(task, second)
        self.assertNotEqual(candidate_a["candidate_id"], candidate_b["candidate_id"])
        self.assertEqual(candidate_a, make_candidate(task, first))
        with tempfile.TemporaryDirectory() as tmp:
            sink = JsonlSink(Path(tmp) / "multi.jsonl")
            sink.create_memory(candidate_a)
            sink.create_memory(candidate_b)
            self.assertEqual(sink.commit(), 2)

    def test_candidate_fields_fail_closed_on_schema_type_mismatch(self):
        task = next(iter_tasks(load_conversations(FIXTURE)))
        base = {
            "title": "x",
            "body": task["text"],
            "evidence_quote": task["text"],
        }
        for field, value in (
                ("project", []), ("context", {}), ("variant", 7), ("type", [])):
            with self.subTest(field=field):
                row = dict(base)
                row[field] = value
                with self.assertRaises(ValueError):
                    make_candidate(task, row)
        row = dict(base)
        row["type"] = "   "
        with self.assertRaisesRegex(ValueError, "type"):
            make_candidate(task, row)

    def test_conflicting_ids_fail_closed(self):
        records = load_conversations(FIXTURE)
        duplicated = json.loads(json.dumps(records[0]))
        duplicated["mapping"]["n1"]["message"]["content"]["parts"] = ["Changed"]
        with self.assertRaisesRegex(ValueError, "conflicting"):
            list(iter_tasks(records + [duplicated]))

    def test_zip_import_no_extraction(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.write(FIXTURE, arcname="conversations.json")
            self.assertEqual(len(list(iter_tasks(load_conversations(path)))), 2)
            self.assertFalse((Path(tmp) / "conversations.json").exists())

    def test_zip_resource_bounds_fail_closed(self):
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bounded.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("conversations.json", b"[]" * 16)
            with patch.object(pipeline_module, "MAX_ZIP_EXPORT_MEMBER_BYTES", 8):
                with self.assertRaisesRegex(ValueError, "too large"):
                    load_conversations(path)

            path2 = Path(tmp) / "too-many.zip"
            with zipfile.ZipFile(path2, "w") as archive:
                archive.writestr("conversations.json", b"[]")
                archive.writestr("ignored.txt", b"x")
            with patch.object(pipeline_module, "MAX_ZIP_ENTRIES", 1):
                with self.assertRaisesRegex(ValueError, "too many"):
                    load_conversations(path2)

            path3 = Path(tmp) / "total-too-large.zip"
            with zipfile.ZipFile(path3, "w") as archive:
                archive.writestr("conversations-000.json", b"[]" * 4)
                archive.writestr("conversations-001.json", b"[]" * 4)
            with patch.object(pipeline_module, "MAX_ZIP_EXPORT_TOTAL_BYTES", 8):
                with self.assertRaisesRegex(ValueError, "payload is too large"):
                    load_conversations(path3)

            path4 = Path(tmp) / "ratio-too-high.zip"
            compressible = b"[" + (b" " * 4096) + b"]"
            with zipfile.ZipFile(path4, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("conversations.json", compressible)
            with patch.object(pipeline_module, "ZIP_RATIO_CHECK_MIN_BYTES", 1), \
                    patch.object(pipeline_module, "MAX_ZIP_COMPRESSION_RATIO", 2.0):
                with self.assertRaisesRegex(ValueError, "unsafe compression ratio"):
                    load_conversations(path4)

    def test_offline_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "candidates.jsonl"
            self.assertEqual(main(["--input", str(FIXTURE)]), 0)
            self.assertFalse(target.exists())
            self.assertEqual(main(["--input", str(FIXTURE), "--mock",
                                   "--output", str(target)]), 0)
            rows = [json.loads(line) for line in target.read_text().splitlines()]
            self.assertEqual(len(rows), 2)
            self.assertEqual({r["status"] for r in rows}, {"pending_review"})
            self.assertEqual(os.stat(target).st_mode & 0o777, 0o600)
            self.assertEqual(main(["--input", str(FIXTURE), "--mock",
                                   "--output", str(target)]), 2)

    def test_output_inside_git_checkout_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside a Git"):
            JsonlSink(ROOT / "not-an-output-file.jsonl")

    def test_injected_provider_contract_no_network(self):
        class FakeClient:
            def extract_json(self, system_prompt, user_prompt, max_tokens=1600):
                return {"entries": [{"title": "x", "body": user_prompt,
                                     "evidence_quote": user_prompt}]}, {}
        task = next(iter_tasks(load_conversations(FIXTURE)))
        result = OpenAICompatibleExtractor(FakeClient()).extract(task)
        self.assertEqual(len(result.entries), 1)
        self.assertEqual(make_candidate(task, result.entries[0])["confirmation"],
                         "tentative")


if __name__ == "__main__":
    unittest.main()
