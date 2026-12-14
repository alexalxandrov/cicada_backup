#!/usr/bin/env python3
# Расшифровка страницы 17 Liber Primus

# Маппинг Hill-Climb 26 (из hillclimb26.txt)
hcmap = {
    'ᚻ': 'a', 'ᚾ': 't', 'ᚠ': 'o', 'ᛁ': 'm', 'ᛈ': 'i',
    'ᛗ': 's', 'ᚷ': 'r', 'ᛛ': 'p', 'ᛟ': 'd', 'ᛒ': 'c',
    'ᚱ': 'u', 'ᛚ': 'h', 'ᛝ': 'n', 'ᛋ': 'e', 'ᛞ': 'g',
    'ᛠ': 'f', 'ᚢ': 'l', 'ᛢ': 'k', 'ᛄ': 'q', 'ᛉ': 'j',
    'ᚣ': 'b'
}

# Ключ Vigenère длины 40 (из page17_results.txt)
vigenere_key = "fcmmfsmlmrdotcmttolimdasfmsmcossafctiaitosssmitamolmootcrdoorrpcstatlctrdyaaaramymteacfvsalosemremmalsietrtlaiicrislninseslanomsiorsadaoammissisaitsdamoooasittiioedieamtiaiiiostiisisimofsaiiiiaomaisis"

# Читаем исходный текст рун (абсолютный путь)
with open('/home/oleg/cicada/analysis/runic_chars_from_xml.txt', 'r') as f:
    lines = [line.strip() for line in f if line.strip()]
    ciphertext = ''.join(lines)

# Применяем маппинг Hill-Climb 26 к рунам
plain_letters = []
for char in ciphertext:
    plain_char = hcmap.get(char, char)
    plain_letters.append(plain_char)

# Расшифровка Vigenère
plaintext = []
key_len = len(vigenere_key)
for i, char in enumerate(plain_letters):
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
print(result)
