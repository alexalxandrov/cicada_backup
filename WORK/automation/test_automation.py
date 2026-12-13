#!/usr/bin/env python3
"""Dependency-free regression tests for the automation foundation."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard
from guard import git_blob_sha1, validate_run_id, verify_sources
from page17_engine import (
    GP_RUNES, GP_TRANSLITERATION, analyze, decrypt_indices,
    extract_runes, index_of_coincidence, translate_indices,
)


class GuardTests(unittest.TestCase):
    def test_source_verifier_detects_missing_and_modified_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "protected.txt"
            source.write_bytes(b"immutable\n")
            expected = git_blob_sha1(source.read_bytes())
            with patch.dict(guard.LOCKED_BLOBS, {"protected.txt": expected}, clear=True):
                self.assertEqual([], verify_sources(root))
                source.write_bytes(b"changed\n")
                self.assertIn("protected source changed", verify_sources(root)[0])
                source.unlink()
                self.assertIn("missing protected source", verify_sources(root)[0])

    def test_git_blob_hash(self):
        self.assertEqual("ce013625030ba8dba906f756967f9e9ca394464a", git_blob_sha1(b"hello\n"))

    def test_run_id_validation(self):
        self.assertEqual("pass-01", validate_run_id("pass-01"))
        with self.assertRaises(ValueError):
            validate_run_id("../outside")


class CipherTests(unittest.TestCase):
    def test_alphabet_has_29_unique_runes(self):
        self.assertEqual(29, len(GP_RUNES))
        self.assertEqual(29, len(set(GP_RUNES)))
        self.assertEqual(29, len(GP_TRANSLITERATION))

    def test_extract_uses_explicit_gp_order_not_unicode_sort(self):
        self.assertEqual([0, 1, 2, 28], extract_runes("ᚠᚢᚦᛠ"))

    def test_encrypt_decrypt_inverse_for_both_directions(self):
        plain = [0, 3, 18, 27, 4, 4, 2, 13, 5]
        key = [7, 12, 23]
        cipher_sub = [(p + key[i % len(key)]) % 29 for i, p in enumerate(plain)]
        self.assertEqual(plain, decrypt_indices(cipher_sub, key, "subtract", False))
        cipher_add = [(p - key[i % len(key)]) % 29 for i, p in enumerate(plain)]
        self.assertEqual(plain, decrypt_indices(cipher_add, key, "add", False))

    def test_translate_preserves_separators(self):
        self.assertEqual("F-U/TH", translate_indices([0, 1, 2], "ᚠ-ᚢ/ᚦ"))

    def test_ic_range(self):
        self.assertEqual(0.0, index_of_coincidence([0, 1, 2, 3]))
        self.assertGreater(index_of_coincidence([1, 1, 1, 1]), 0.99)

    def test_analysis_returns_all_configurations_and_separate_metrics(self):
        cipher = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
        raw = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄ"
        report = analyze(cipher, raw, {"the", "and"}, 2, 4)
        self.assertEqual(8, report["candidate_count"])
        self.assertEqual(4, len(report["top_candidates"]))
        self.assertIn("dictionary_score", report["top_candidates"][0])
        self.assertIn("frequency_log_likelihood_per_rune", report["top_candidates"][0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
