import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from condition_retrieval import ALLOWED_CLAIMS
from task11_review_pack import ANNOTATION_FIELDS, REVIEW_CASES, export_review_packet, write_csv
from task12_adjudication import OUTPUT_FIELDS, compare_annotations, read_packet
from task13_evaluation import FROZEN_STATUS, REFERENCE_FORMAT, evaluate_rankings, freeze_reference, read_case_input

REFERENCE_HASH = "a" * 64


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        example = json.loads(REVIEW_CASES.read_text())["cases"][0]
        self.cases = [dict(example, case_id=key) for key in ("hits", "abstains", "unresolved")]
        _, metadata = self.read_cases()
        self.reference = {
            "review_set_id": "TEST", "reference_status": FROZEN_STATUS, "reference_format": REFERENCE_FORMAT,
            "oncokg_dataset_sha256": {"snapshot": "b" * 64}, **metadata,
            "annotations": [
                {"case_id": case, "claim_id": claim, "label": label}
                for case, labels in (
                    ("hits", ["CONTEXT_MATCHED", "NOT_MATCHED"]),
                    ("abstains", ["CONTEXT_MATCHED", "NOT_EVALUATED"]),
                    ("unresolved", ["UNRESOLVED", "NOT_MATCHED"]),
                )
                for claim, label in zip(("one", "two"), labels)
            ],
        }
        self.predictions = {"system_id": "TEST-SYSTEM", "reference_sha256": REFERENCE_HASH,
                            "oncokg_dataset_sha256": {"snapshot": "b" * 64}, **metadata,
                            "cases": [{"case_id": "hits", "claim_ids": ["one"]},
                                      {"case_id": "abstains", "claim_ids": []},
                                      {"case_id": "unresolved", "claim_ids": ["two"]}]}

    def read_cases(self):
        return read_case_input(json.dumps({"cases": self.cases}).encode())

    def test_scoring_uses_fixed_k_and_excludes_unresolved_cases(self):
        result = evaluate_rankings(self.reference, self.predictions, REFERENCE_HASH, 2)
        self.assertEqual(result["excluded_unresolved_case_ids"], ["unresolved"])
        self.assertEqual(result["scored_cases"], 2)
        self.assertEqual(result["metrics"]["macro_precision_all_cases"], 0.25)
        self.assertEqual(result["metrics"]["macro_recall_positive_cases"], 0.5)
        self.assertEqual(result["metrics"]["mrr_positive_cases"], 0.5)

    def test_rejects_wrong_reference_hash_and_missing_or_duplicate_rankings(self):
        with self.assertRaisesRegex(ValueError, "different reference"):
            evaluate_rankings(self.reference, self.predictions, "c" * 64, 2)
        self.predictions["cases"].pop()
        with self.assertRaisesRegex(ValueError, "include every case"):
            evaluate_rankings(self.reference, self.predictions, REFERENCE_HASH, 2)
        self.predictions["cases"].append(self.predictions["cases"][0])
        with self.assertRaisesRegex(ValueError, "duplicate prediction"):
            evaluate_rankings(self.reference, self.predictions, REFERENCE_HASH, 2)

    def test_required_bindings_cannot_be_omitted(self):
        for field in ("oncokg_dataset_sha256", "case_input_sha256", "case_sha256_by_id"):
            for origin in ("predictions", "reference"):
                with self.subTest(field=field, origin=origin):
                    reference, predictions = self.reference.copy(), self.predictions.copy()
                    del {"reference": reference, "predictions": predictions}[origin][field]
                    with self.assertRaisesRegex(ValueError, field if field != "case_input_sha256" else "fingerprints"):
                        evaluate_rankings(reference, predictions, REFERENCE_HASH, 2)

    def test_case_fingerprints_bind_context_and_ignore_formatting_and_case_order(self):
        _, metadata = read_case_input(json.dumps({"cases": self.cases[::-1]}, indent=2, sort_keys=True).encode())
        self.assertEqual(metadata["case_input_sha256"], self.reference["case_input_sha256"])
        self.cases[0]["treatment_line"] = "second_line"
        _, changed = self.read_cases()
        with self.assertRaisesRegex(ValueError, "case input fingerprints"):
            evaluate_rankings(self.reference, dict(self.predictions, **changed), REFERENCE_HASH, 2)

    def test_rejects_duplicate_and_label_bearing_case_inputs(self):
        self.cases.append(self.cases[0])
        with self.assertRaisesRegex(ValueError, "unique case IDs"):
            self.read_cases()
        self.cases.pop()
        self.cases[0]["label"] = "NOT_MATCHED"
        with self.assertRaisesRegex(ValueError, "no reference labels"):
            self.read_cases()

    def test_legacy_reference_must_be_refrozen(self):
        del self.reference["reference_format"]
        with self.assertRaisesRegex(ValueError, "v2 frozen"):
            evaluate_rankings(self.reference, self.predictions, REFERENCE_HASH, 2)


class ReferenceFreezeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.packet = root / "packet"
        claims = [{"id": claim, "kind": "SYNTHETIC",
                   "source": {"title": "Synthetic source", "url": "https://example.org/fixture",
                              "locator": "Fixture section"}}
                  for claim in sorted(ALLOWED_CLAIMS)]
        with patch("task11_review_pack.load_sources", return_value=(
            {"claims": claims}, {"claims": []}, {"synthetic-snapshot": "b" * 64},
        )):
            export_review_packet(self.packet)
        _, self.keys = read_packet(self.packet)
        self.left, self.right, self.adjudication = (root / name for name in ("a.csv", "b.csv", "adjudication.csv"))
        self.completed = {"label": "NOT_EVALUATED", "reason": "Fixture only", "source_location": "Test section"}
        self.annotations = dict.fromkeys(self.keys, self.completed)

    def prepare(self, left, right, *, finalize=True):
        for path, annotations in ((self.left, left), (self.right, right)):
            write_csv(path, ANNOTATION_FIELDS, [
                {"case_id": case, "claim_id": claim, **row} for (case, claim), row in annotations.items()
            ])
        _, rows = compare_annotations(self.keys, left, right)
        if finalize:
            for row in rows:
                row.update(final_label="NOT_EVALUATED", final_reason="Fixture only", final_source_location="Test section")
        write_csv(self.adjudication, OUTPUT_FIELDS, rows)
        return rows

    def freeze(self, reviewer_b_id="reviewer-02"):
        return freeze_reference(self.packet, self.left, self.right, self.adjudication,
                                reviewer_a_id="reviewer-01", reviewer_b_id=reviewer_b_id,
                                reviewer_a_version="v1", reviewer_b_version="v2")

    def test_partial_or_blank_review_cannot_freeze_completed_adjudication(self):
        key = self.keys[0]
        for incomplete in ({key: self.completed}, dict(self.annotations) | {key: dict(self.completed, label="")}):
            for a, b, role in ((incomplete, self.annotations, "A"), (self.annotations, incomplete, "B")):
                with self.subTest(rows=len(incomplete), role=role):
                    self.prepare(a, b)
                    with self.assertRaisesRegex(ValueError, rf"Reviewer {role} must complete all 60"):
                        self.freeze()

    def test_duplicate_identity_and_duplicate_pair_are_rejected(self):
        self.prepare(self.annotations, self.annotations)
        with self.assertRaisesRegex(ValueError, "distinct reviewer IDs"):
            self.freeze(" Reviewer-01 ")
        with self.right.open("a") as file:
            file.write(self.right.read_text().splitlines()[1] + "\n")
        with self.assertRaisesRegex(ValueError, "Duplicate case/claim pair"):
            self.freeze()

    def test_completed_review_requires_reason_and_source_locator(self):
        key = self.keys[0]
        for field in ("reason", "source_location"):
            with self.subTest(field=field):
                incomplete = dict(self.annotations) | {key: dict(self.completed, **{field: "  "})}
                self.prepare(self.annotations, incomplete)
                with self.assertRaisesRegex(ValueError, "reason and source location"):
                    self.freeze()

    def test_freeze_preserves_provenance_and_rejects_unfinished_or_edited_review(self):
        self.prepare(self.annotations, self.annotations, finalize=False)
        with self.assertRaisesRegex(ValueError, "Complete the final label"):
            self.freeze()

        rows = self.prepare(self.annotations, self.annotations)
        frozen = self.freeze()
        self.assertEqual(frozen["reference_status"], FROZEN_STATUS)
        self.assertEqual(frozen["label_counts"], {"NOT_EVALUATED": len(self.keys)})
        self.assertEqual(frozen["review_agreement"]["paired_label_count"], 60)
        self.assertEqual(frozen["reviewers"]["b"]["submission_version"], "v2")
        self.assertEqual(frozen["reviewers"]["b"]["csv_sha256"], hashlib.sha256(self.right.read_bytes()).hexdigest())
        self.assertEqual(len(frozen["case_sha256_by_id"]), 12)
        self.assertEqual(len(frozen["adjudication_csv_sha256"]), 64)

        rows[0]["a_reason"] = "Edited original"
        write_csv(self.adjudication, OUTPUT_FIELDS, rows)
        with self.assertRaisesRegex(ValueError, "was edited"):
            self.freeze()

    def test_rejects_modified_case_file_even_with_refreshed_file_hash(self):
        self.prepare(self.annotations, self.annotations)
        case_file = self.packet / "cases.json"
        cases = json.loads(case_file.read_text())
        cases["cases"][0]["treatment_line"] = "other"
        case_file.write_text(json.dumps(cases))
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            self.freeze()
        manifest_file = self.packet / "manifest.json"
        manifest = json.loads(manifest_file.read_text())
        manifest["files_sha256"]["cases.json"] = hashlib.sha256(case_file.read_bytes()).hexdigest()
        manifest_file.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "does not match machine-readable"):
            self.freeze()


if __name__ == "__main__":
    unittest.main()
