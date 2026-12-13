import unittest

from ciphers.brute_force import brute_caesar, brute_vigenere, find_best_candidate
from ciphers.transposition import decrypt as transposition_decrypt
from ciphers.transposition import encrypt as transposition_encrypt


class TestBruteForce(unittest.TestCase):
    def test_caesar(self):
        found = next((shift, plain) for shift, plain in brute_caesar("Uifsf")
                     if shift == 1)
        self.assertEqual(found[1], "There")

    def test_vigenere_candidate_key(self):
        candidates = brute_vigenere("LXFOPVEFRNHR", candidate_keys=["lemon"])
        self.assertEqual(next(candidates), ("lemon", "ATTACKATDAWN"))

    def test_vigenere_is_lazy_and_bounded(self):
        self.assertEqual(len(list(brute_vigenere(
            "ABC", max_key_len=5, max_candidates=3))), 3)

    def test_best_candidate_no_match(self):
        self.assertEqual(find_best_candidate([("x", "zzzzzz")])[2], 0)

    def test_transposition_round_trip_ragged(self):
        for key in ("1", "21", "3142", "53124"):
            for plaintext in ("", "A", "AB", "ABCDE", "trailing  ", "a\nb-c!"):
                encrypted = transposition_encrypt(plaintext, key)
                self.assertEqual(transposition_decrypt(encrypted, key), plaintext)

    def test_transposition_rejects_invalid_key(self):
        for key in ("", "0", "112", "1x2", "１２"):
            with self.assertRaises(ValueError):
                transposition_encrypt("abc", key)


if __name__ == "__main__":
    unittest.main()
