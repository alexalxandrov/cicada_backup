"""Columnar transposition cipher with ragged-column support."""
from __future__ import annotations


def _validate_key(key: str) -> list[int]:
    if not isinstance(key, str) or not key:
        raise ValueError("key must be a non-empty permutation of digits 1..n")
    if not key.isascii() or not key.isdigit():
        raise ValueError("key must contain only ASCII digits")
    digits = [int(ch) for ch in key]
    if sorted(digits) != list(range(1, len(digits) + 1)):
        raise ValueError("key must be a permutation of 1..n without duplicates")
    return digits


def encrypt(text: str, key: str) -> str:
    order = _validate_key(key)
    if not text:
        return ""
    width = len(order)
    rows = (len(text) + width - 1) // width
    result: list[str] = []
    for col in sorted(range(width), key=lambda i: order[i]):
        result.extend(text[row * width + col]
                      for row in range(rows)
                      if row * width + col < len(text))
    return "".join(result)


def decrypt(text: str, key: str) -> str:
    order = _validate_key(key)
    if not text:
        return ""
    width = len(order)
    rows = (len(text) + width - 1) // width
    remainder = len(text) % width
    column_lengths = [rows if remainder == 0 or col < remainder else rows - 1
                      for col in range(width)]

    columns: dict[int, str] = {}
    offset = 0
    for col in sorted(range(width), key=lambda i: order[i]):
        length = column_lengths[col]
        columns[col] = text[offset:offset + length]
        offset += length
    if offset != len(text):
        raise ValueError("ciphertext length is inconsistent with the key")

    output: list[str] = []
    for row in range(rows):
        for col in range(width):
            if row < len(columns[col]):
                output.append(columns[col][row])
    return "".join(output)
