#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сравнение инвентаря рунических символов с маппингом Hill-Climb + вывод полной расшифровки"""

# Маппинг из decrypt_page17_v2.py
hcmap = {
    'ᚦ': 'i', 'ᚾ': 's', 'ᚠ': 'a', 'ᛁ': 'm', 'ᛈ': 'o',
    'ᛗ': 't', 'ᚷ': 'l', 'ᚻ': 'c', 'ᛟ': 'r', 'ᛒ': 'e',
    'ᚱ': 'f', 'ᛚ': 'd', 'ᛝ': 'n', 'ᛋ': 'p', 'ᛞ': 'y',
    'ᛠ': 'g', 'ᚢ': 'u', 'ᛡ': 'h', 'ᛄ': 'w', 'ᛉ': 'v',
    'ᚣ': 'b'
}

# Загружаем инвентарь напрямую из источника
with open('/home/oleg/cicada/analysis/runic_chars_from_xml.txt', 'r', encoding='utf-8') as f:
    source_text = f.read()

# Находим все уникальные рунические символы (U+16A0-U+17FF)
runes_found = [c for c in source_text if 0x16A0 <= ord(c) <= 0x17FF]
rune_counts = {}
for c in runes_found:
    rune_counts[c] = rune_counts.get(c, 0) + 1

print("=== СРАВНЕНИЕ МАППИНГОВ ===")
print(f"Всего рунических символов в hcmap: {len(hcmap)}")
print(f"Уникальных рун в источнике: {len(rune_counts)}")

# Пересечение — руны которые есть и в hcmap, и в источнике
in_both = set(hcmap.keys()) & set(rune_counts.keys())
only_in_source = set(rune_counts.keys()) - set(hcmap.keys())

print(f"\nРун в источнике но не в hcmap: {len(only_in_source)}")
for rune in sorted(only_in_source, key=lambda x: -rune_counts[x]):
    code = hex(ord(rune))
    print(f"  {repr(rune)} (U{code}) — {rune_counts[rune]} раз")

print("\n=== ТЕКСТ ПОСЛЕ HCMA ===")

# Записываем результат расшифровки (только руну из маппинга)
decrypted_text = []
for char in source_text:
    plain_char = hcmap.get(char, None)
    if plain_char:
        decrypted_text.append(plain_char)
    else:
        # Рюны не в маппинге — пропускаем
        decrypted_text.append(' ')

decrypted_part = ''.join(decrypted_text)

# Выводим первые 1000 символов расшифровки
print("\n=== ТЕКСТ ПОСЛЕ HCMA (первые 1000 символов) ===")
print(decrypted_part[:1000])

# Попробуем Vigenère-расшифровку только для букв (без пробелов и цифр)
def vigenere_decrypt(text, key):
    result = []
    for i, char in enumerate(text):
        if char.isalpha():
            # Ключ повторяется
            key_char = key[i % len(key)]
            k_num = ord(key_char.upper()) - ord('A')  # K=1 для 'B'
            p_num = ord(char.upper()) - ord('A')
            dec_num = (p_num - k_num) % 26
            result.append(chr(dec_num + ord('A')))
        else:
            result.append(char)
    return ''.join(result)

# Ключ из decrypt_page17_v2.py
vigenere_key = "fcmmfsmlmrdotcmttolimdasfmsmcossafctiaitosssmitamolmootcrdoorrpcstatlctrdyaaaramymteacfvsalosemremmalsietrtlaiicrislninseslanomsiorsadaoammissisaitsdamoooasittiioedieamtiaiiiostiisisimofsaiiiiaomaisis"

# Расшифровываем
final_text = vigenere_decrypt(decrypted_part, vigenere_key)

print("\n=== ПОСЛЕ VIGENERE (первые 1000 символов) ===")
print(final_text[:1000])
