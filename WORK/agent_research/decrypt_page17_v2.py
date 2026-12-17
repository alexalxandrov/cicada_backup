#!/usr/bin/env python3
# Расшифровка страницы 17 Liber Primus - версия 2 с правильным маппингом

# Маппинг Hill-Climb (из hillclimb_output.txt)
hcmap = {
    'ᚦ': 'i', 'ᚾ': 's', 'ᚠ': 'a', 'ᛁ': 'm', 'ᛈ': 'o',
    'ᛗ': 't', 'ᚷ': 'l', 'ᚻ': 'c', 'ᛟ': 'r', 'ᛒ': 'e',
    'ᚱ': 'f', 'ᛚ': 'd', 'ᛝ': 'n', 'ᛋ': 'p', 'ᛞ': 'y',
    'ᛠ': 'g', 'ᚢ': 'u', 'ᛡ': 'h', 'ᛄ': 'w', 'ᛉ': 'v',
    'ᚣ': 'b'
}

# Ключ Vigenère длины 40 (из page17_results.txt)
vigenere_key = "fcmmfsmlmrdotcmttolimdasfmsmcossafctiaitosssmitamolmootcrdoorrpcstatlctrdyaaaramymteacfvsalosemremmalsietrtlaiicrislninseslanomsiorsadaoammissisaitsdamoooasittiioedieamtiaiiiostiisisimofsaiiiiaomaisis"

# Читаем исходный текст рун (абсолютный путь)
with open('/home/oleg/cicada/analysis/runic_chars_from_xml.txt', 'r') as f:
    lines = [line.strip() for line in f if line.strip()]
    ciphertext = ''.join(lines)

# Применяем маппинг Hill-Climb к рунам
print(f"Исходный текст ({len(ciphertext)} символов): {ciphertext}")

plain_letters = []
for char in ciphertext:
    plain_char = hcmap.get(char, '')
    if plain_char:
        plain_letters.append(plain_char)
    else:
        # Если руны нет в маппинге, пропускаем или используем как есть
        plain_letters.append(char)

decrypted_text = ''.join(plain_letters)
print(f"После Hill-Climb ({len(decrypted_text)} символов): {decrypted_text}")

# Расшифровка Vigenère (A=0 при расшифровке)
plaintext = []
key_len = len(vigenere_key)
for i, char in enumerate(decrypted_text):
    if char.isalpha():
        key_char = vigenere_key[i % key_len]
        p_num = ord(char.lower()) - ord('a')
        k_num = ord(key_char.lower()) - ord('a')
        dec_num = (p_num - k_num) % 26
        dec_char = chr(dec_num + ord('a'))
        plaintext.append(dec_char)
    else:
        plaintext.append(char)

result = ''.join(plaintext)
print(f"\n=== ФИНАЛЬНЫЙ ТЕКСТ ({len(result)} символов):\n")
print(result)
