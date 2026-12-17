#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Инвентаризация рунических символов из analysis/runic_chars_from_xml.txt"""

from collections import Counter

# Читаем файл целиком (до 1 МБ, это допустимо)
with open('/home/oleg/cicada/analysis/runic_chars_from_xml.txt', 'r') as f:
    content = f.read()

# Юникод рун находится в диапазоне U+16A0-U+17FF (фенейк, старорюнский)
RUNE_START = 0x16A0
RUNE_END = 0x17FF
runes = [c for c in content if RUNE_START <= ord(c) <= RUNE_END]

# Уникальные руны с частотой
unique_runes = Counter(runes)

print(f'=== ПОЛНЫЙ СПИСОК УНИКАЛЬНЫХ РУН ===')
print(f'Всего рунических символов: {len(runes)}')
print(f'Уникальных рун: {len(unique_runes)}')
print()
print('РУНЫ И ИХ ЧАСТОТА:')
for rune, count in sorted(unique_runes.items(), key=lambda x: -x[1]):
    print(f'  U+{ord(rune):04X}: {rune} — {count} раз')

# Сохраняем словарь в файл
with open('/home/oleg/cicada/WORK/agent_research/runes_inventory.txt', 'w', encoding='utf-8') as f:
    f.write('# Инвентарь рунических символов из analysis/runic_chars_from_xml.txt\n')
    f.write(f'# Всего: {len(runes)} символов, Уникальных: {len(unique_runes)}\n')
    for rune, count in sorted(unique_runes.items(), key=lambda x: -x[1]):
        f.write(f'{ord(rune):04X}:{rune}:{count}\n')

print()
print('Список сохранён в WORK/agent_research/runes_inventory.txt')
