#!/usr/bin/env python3
"""Decode Liber Primus page 17 using the hill‑climb mapping from earlier.

The mapping was discovered by a hill‑climb search that produced a score of 651.32.
It maps 21 runes to letters of the English alphabet.
"""

import pathlib
import re

# Path to the rune file and mapping file
RUNE_FILE = pathlib.Path("analysis/runes_page17.txt")
MAPPING_FILE = pathlib.Path("analysis/hillclimb_output.txt")

# Load rune text
TEXT = RUNE_FILE.read_text(encoding="utf-8")
RUNES = [c for c in TEXT if ord(c) > 127 and not c.isspace() and c not in "-/\u0026%$\n\r§"]

# Load mapping from hillclimb_output.txt
content = MAPPING_FILE.read_text(encoding="utf-8")
mapping_match = re.search(r"mapping:\s*\{([^}]+)\}", content, flags=re.S)
if mapping_match:
    mapping_str = mapping_match.group(1)
    # Extract rune-letter pairs
    MAPPING = {}
    for m in re.finditer(r"'([^']+)':\s*'([a-zA-Z])", mapping_str):
        MAPPING[m.group(1)] = m.group(2)
else:
    MAPPING = {}

# Decode
decoded = [MAPPING.get(c, "?") for c in RUNES]
output = "".join(decoded)

# Summary
mapped_count = len(MAPPING)
unmapped_runes = sorted({c for c in RUNES if c not in MAPPING})
print(f"Mapping size: {mapped_count}")
print(f"Unmapped runes: {unmapped_runes}")

# Write output
out_file = pathlib.Path("analysis/page17_decrypted_hillclimb.txt")
out_file.write_text(output, encoding="utf-8")
print(output[:500])
