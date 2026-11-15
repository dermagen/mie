# -*- coding: utf-8 -*-
"""
Convert MIE-lat (Standard Indo-European notation) to MIE-sl (Cyrillic notation).
Based on the rules in MIE-sl.md.
"""
import sys
sys.path.insert(0, '/home/user/tools')
import accent_policy as ap

ACUTE = '\u0301'
MACRON = '\u0304'
BREVE = '\u0306'
DOT_BELOW = '\u0323'
UNDERRING = '\u0325'

# Map for basic consonants
CONS = {
    'p': 'п', 't': 'т', 'k': 'к', 'b': 'б', 'd': 'д', 'g': 'г',
    's': 'с', 'z': 'з', 'm': 'м', 'n': 'н', 'r': 'р', 'l': 'л',
    'w': 'в', 'f': 'ф', 'h': 'х', 'v': 'в',
}

# Map for vowels (short)
VOW_SHORT = {
    'a': 'а', 'e': 'э', 'i': 'и', 'o': 'о', 'u': 'у', 'ə': 'ә',
}
# Map for vowels (long)
VOW_LONG = {
    'ā': 'а', 'ē': 'э', 'ī': 'и', 'ō': 'о', 'ū': 'у',
}

def is_front_vowel(c):
    return c in 'eēiī'

def convert(word):
    # Remove parentheses content? Keep them.
    out = []
    i = 0
    n = len(word)
    # Track if at start of word (for syllabic sonorants)
    at_start = True
    # Track if previous character was a vowel (for diphthongs)
    prev_vowel = False
    while i < n:
        c = word[i]
        # Handle acute accent: it's a combining character or precomposed
        if c == ACUTE:
            i += 1
            continue
        if c in 'áéíóú':
            base = c.replace('á','a').replace('é','e').replace('í','i').replace('ó','o').replace('ú','u')
            out.append(VOW_SHORT[base] + ACUTE)
            i += 1
            prev_vowel = True
            continue
        if c in 'ḗṓ':
            if c == 'ḗ':
                out.append('э' + MACRON + ACUTE)
            else:  # ṓ
                out.append('о' + MACRON + ACUTE)
            i += 1
            prev_vowel = True
            continue
        # Handle diphthongs: check for vowel + i/u
        # But we need to look ahead. Let's check for diphthong patterns.
        # Diphthongs: ei, oi, ai, eu, ou, au, and long ōi, āi
        # Also ī followed by vowel? Probably not.
        if c in 'aeōā' and i+1 < n:
            next_c = word[i+1]
            if next_c == 'i':
                # diphthong ending in i
                if c == 'e':
                    out.append('э' + ACUTE if False else 'э')
                    # check if stress on this diphthong
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('й' + ACUTE)
                        i += 3
                    else:
                        out.append('й')
                        i += 2
                    prev_vowel = True
                    continue
                elif c == 'o':
                    out.append('о')
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('й' + ACUTE)
                        i += 3
                    else:
                        out.append('й')
                        i += 2
                    prev_vowel = True
                    continue
                elif c == 'a':
                    out.append('а')
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('й' + ACUTE)
                        i += 3
                    else:
                        out.append('й')
                        i += 2
                    prev_vowel = True
                    continue
                elif c == 'ō':
                    out.append('о' + MACRON)
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('й' + ACUTE)
                        i += 3
                    else:
                        out.append('й')
                        i += 2
                    prev_vowel = True
                    continue
                elif c == 'ā':
                    out.append('а' + MACRON)
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('й' + ACUTE)
                        i += 3
                    else:
                        out.append('й')
                        i += 2
                    prev_vowel = True
                    continue
            if next_c == 'u':
                # diphthong ending in u
                if c == 'e':
                    out.append('э')
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('у' + ACUTE)
                        i += 3
                    else:
                        out.append('у')
                        i += 2
                    prev_vowel = True
                    continue
                elif c == 'o':
                    out.append('о')
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('у' + ACUTE)
                        i += 3
                    else:
                        out.append('у')
                        i += 2
                    prev_vowel = True
                    continue
                elif c == 'a':
                    out.append('а')
                    if i+2 < n and word[i+2] == ACUTE:
                        out.append('у' + ACUTE)
                        i += 3
                    else:
                        out.append('у')
                        i += 2
                    prev_vowel = True
                    continue
        # Handle iotation: j + vowel
        if c == 'j' and i+1 < n:
            v = word[i+1]
            if v in 'aeiouə':
                # iotated vowel
                if v == 'a': cy = 'я'
                elif v == 'e': cy = 'е'
                elif v == 'o': cy = 'ё'
                elif v == 'u': cy = 'ю'
                elif v == 'i': cy = 'йи'  # rare
                elif v == 'ə': cy = 'йә'  # rare
                # check long vowel
                if i+2 < n and word[i+2] in 'āēīōū':
                    cy = cy + MACRON
                    i += 3
                else:
                    i += 2
                # check stress
                if i < n and word[i] == ACUTE:
                    out.append(cy + ACUTE)
                    i += 1
                else:
                    out.append(cy)
                prev_vowel = True
                continue
            else:
                # j before consonant or end
                out.append('й')
                i += 1
                continue
        # Handle palatalization: k, g, gh, q, c, ch + j
        if i+1 < n and word[i+1] == 'j':
            cc = word[i]
            if cc in 'kghqc':
                # check for ghj, etc.
                if cc == 'k':
                    out.append('ч')
                    i += 2
                    prev_vowel = False
                    continue
                elif cc == 'g':
                    out.append('ж')
                    i += 2
                    prev_vowel = False
                    continue
                elif cc == 'gh':
                    out.append('ж' + DOT_BELOW)
                    i += 2
                    prev_vowel = False
                    continue
                elif cc == 'q':
                    out.append('ч̆')
                    i += 2
                    prev_vowel = False
                    continue
                elif cc == 'c':
                    out.append('ӂ')
                    i += 2
                    prev_vowel = False
                    continue
                elif cc == 'ch':
                    out.append('ӂ̣')
                    i += 2
                    prev_vowel = False
                    continue
        # Handle aspirated digraphs
        if i+1 < n:
            pair = word[i:i+2]
            if pair in ('bh','dh','gh','th','kh'):
                base = {'b':'б','d':'д','g':'г','t':'т','k':'к'}[pair[0]]
                out.append(base + DOT_BELOW)
                i += 2
                prev_vowel = False
                continue
            if pair == 'ch':
                # labiovelar aspirated
                j = i+2
                while j < n and word[j] == ' ':
                    j += 1
                next_v = word[j] if j < n else ''
                if is_front_vowel(next_v):
                    out.append('ӂ̣')
                else:
                    out.append('г̣̆')
                i += 2
                prev_vowel = False
                continue
        # Handle labiovelars
        if c in 'qc':
            j = i+1
            while j < n and word[j] == ' ':
                j += 1
            next_v = word[j] if j < n else ''
            if c == 'q':
                if is_front_vowel(next_v):
                    out.append('ч̆')
                else:
                    out.append('к̆')
            else:  # c
                if is_front_vowel(next_v):
                    out.append('ӂ')
                else:
                    out.append('г̆')
            i += 1
            prev_vowel = False
            continue
        # Handle syllabic sonorants
        if c in 'rlmn' and i+1 < n and word[i+1] == UNDERRING:
            if at_start:
                out.append('ѥ' + {'r':'р','l':'л','m':'м','n':'н'}[c])
            else:
                prefix = {'r':'ъ','l':'ъ','m':'ъ','n':'ь'}[c]
                out.append(prefix + {'r':'р','l':'л','m':'м','n':'н'}[c])
            i += 2
            prev_vowel = True
            continue
        # Handle vowels
        if c in VOW_SHORT:
            cy = VOW_SHORT[c]
            i += 1
            if i < n and word[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            prev_vowel = True
            continue
        if c in VOW_LONG:
            cy = VOW_LONG[c] + MACRON
            i += 1
            if i < n and word[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            prev_vowel = True
            continue
        # Handle consonants
        if c in CONS:
            cy = CONS[c]
            i += 1
            if i < n and word[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            prev_vowel = False
            continue
        # Handle H1, H2, H3
        if c == 'H' and i+1 < n and word[i+1] in '123':
            out.append(word[i:i+2])
            i += 2
            prev_vowel = False
            continue
        # Handle ʷ, ʰ, etc.
        if c in 'ʷʰʷ':
            out.append(c)
            i += 1
            prev_vowel = False
            continue
        # Handle other characters (spaces, etc.)
        out.append(c)
        i += 1
        prev_vowel = False
    res = ''.join(out)
    # Apply accent policy
    res = ap.CYR_TOK.sub(ap.fix_cyr_token, res)
    return res

if __name__ == '__main__':
    # Load test pairs
    import re
    text = open('/home/user/MIE-sl.md', encoding='utf-8').read()
    pattern = re.compile(r'(\*\*)?([А-Яа-яёЁ杨幂ВвБбГгДдЖжЗзИиЙйКкЛлМмНнОоПпРрСсТтУуФфХхЦцЧчШшЩщЪъЫыЬьЭэЮюЯяɓ̥̣̆́̄ӯӣә]+)\1? \(\*([^*]+)\*\)')
    pairs = []
    for m in pattern.finditer(text):
        cyr = m.group(2)
        lat = m.group(3)
        if len(cyr) >= 2 and re.search(r'[а-яё]', cyr):
            pairs.append((cyr, lat))
    # Also find patterns like: Cyrillic (*latin*)
    pattern2 = re.compile(r'([А-Яа-яёЁ杨幂ВвБбГгДдЖжЗзИиЙйКкЛлМмНнОоПпРрСсТтУуФфХхЦцЧчШшЩщЪъЫыЬьЭэЮюЯяɓ̥̣̆́̄ӯӣә]+) \(\*([^*]+)\*\)')
    for m in pattern2.finditer(text):
        cyr = m.group(1)
        lat = m.group(2)
        if len(cyr) >= 2 and re.search(r'[а-яё]', cyr):
            pairs.append((cyr, lat))
    # Remove duplicates
    seen = set()
    unique = []
    for cyr, lat in pairs:
        if (cyr, lat) not in seen:
            seen.add((cyr, lat))
            unique.append((cyr, lat))
    mismatches = 0
    for cyr, lat in unique:
        got = convert(lat)
        if got != cyr:
            print(f'MISMATCH: {lat!r} -> {got!r} (expected {cyr!r})')
            mismatches += 1
    print(f'Total: {len(unique)}, Mismatches: {mismatches}')
