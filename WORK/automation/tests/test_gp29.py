import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gp29 import (
    RUNES, LATIN, MODULUS, affine, atbash, beaufort, caesar,
    key_to_indices, parse_runes, plaintext_autokey, to_runes,
    transform_layout, vigenere,
)


class GematriaPrimusTests(unittest.TestCase):
    def test_alphabet_is_29_symbols(self):
        self.assertEqual((len(RUNES), len(LATIN), MODULUS), (29, 29, 29))

    def test_round_trip_rune_parse_render(self):
        values = list(range(29))
        self.assertEqual(parse_runes(to_runes(values)), values)

    def test_parse_ignores_layout(self):
        self.assertEqual(parse_runes("ᚠ-ᚢ.ᚦ/\n&"), [0, 1, 2])

    def test_unknown_runic_character_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_runes("ᚠᛮ")

    def test_key_digraphs(self):
        self.assertEqual(key_to_indices("TH", parse_digraphs=True), [2])
        self.assertEqual(key_to_indices("NG", parse_digraphs=True), [21])
        self.assertEqual(key_to_indices("INSTAR"), [10, 9, 15, 16, 24, 4])
        self.assertEqual(key_to_indices("SENECAEST"), [15, 18, 9, 18, 5, 24, 18, 15, 16])

    def test_vigenere_inverse(self):
        plain, key = list(range(29)) * 3, key_to_indices("INSTAR")
        cipher = vigenere(plain, key, direction=1)
        self.assertEqual(vigenere(cipher, key, direction=-1), plain)

    def test_caesar_inverse(self):
        plain = list(range(29))
        self.assertEqual(caesar(caesar(plain, 7), -7), plain)

    def test_atbash_is_involution(self):
        plain = list(range(29))
        self.assertEqual(atbash(atbash(plain)), plain)

    def test_beaufort_is_involution(self):
        plain, key = list(range(29)), key_to_indices("SEN")
        self.assertEqual(beaufort(beaufort(plain, key), key), plain)

    def test_plaintext_autokey_round_trip(self):
        plain, key = list(range(29)) * 2, key_to_indices("SEN")
        cipher = [(p + (key[i] if i < len(key) else plain[i-len(key)])) % 29
                  for i, p in enumerate(plain)]
        self.assertEqual(plaintext_autokey(cipher, key), plain)

    def test_affine_inverse(self):
        plain = list(range(29))
        cipher = [(7 * p + 11) % 29 for p in plain]
        self.assertEqual(affine(cipher, 7, 11), plain)

    def test_affine_rejects_noninvertible_multiplier(self):
        with self.assertRaises(ValueError):
            affine([1, 2, 3], 29, 1)

    def test_layout_is_preserved(self):
        self.assertEqual(transform_layout("ᚠ-ᚢ.ᚦ\n&", [2, 1, 0]),
                         "ᚦ-ᚢ.ᚠ\n&")


if __name__ == "__main__":
    unittest.main()
