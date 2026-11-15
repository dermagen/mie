# -*- coding: utf-8 -*-
"""
Convert MIE-lat (Standard Indo-European notation) to MIE-sl (Cyrillic notation).
Based on rules from MIE-sl.md.
"""
import sys
sys.path.insert(0, '/home/user/tools')
import accent_policy as ap

ACUTE = '\u0301'
MACRON = '\u0304'
BREVE = '\u0306'
DOT_BELOW = '\u0323'
UNDERRING = '\u0325'

def is_front_vowel(c):
    if c in 'eēiī':
        return True
    if c in 'éí':
        return True
    return False

def convert(word):
    out = []
    i = 0
    n = len(word)
    at_start = True
    prev_vowel = False
    while i < n:
        c = word[i]
        # Skip combining acute
        if c == ACUTE:
            i += 1
            continue
        # Precomposed acute vowels
        if c in 'áéíóú':
            base = c.replace('á','a').replace('é','e').replace('í','i').replace('ó','o').replace('ú','u')
            out.append({'a':'а','e':'э','i':'и','o':'о','u':'у'}[base] + ACUTE)
            i += 1
            prev_vowel = True
            continue
        if c in 'ḗṓ':
            if c == 'ḗ':
                out.append('э' + MACRON + ACUTE)
            else:
                out.append('о' + MACRON + ACUTE)
            i += 1
            prev_vowel = True
            continue
        # Precomposed long vowels with acute? (rare)
        if c in 'āēīōū':
            cy = {'ā':'а','ē':'э','ī':'и','ō':'о','ū':'у'}[c] + MACRON
            i += 1
            if i < n and word[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            prev_vowel = True
            continue
        # Diphthongs: vowel + i/u
        if c in 'aeoāō' and i+1 < n:
            next_c = word[i+1]
            if next_c == 'i':
                cy = {'a':'а','e':'э','o':'о','ō':'о','ā':'а'}[c]
                if c in 'ōā':
                    cy += MACRON
                out.append(cy)
                # check stress on diphthong
                if i+2 < n and word[i+2] == ACUTE:
                    out.append('й' + ACUTE)
                    i += 3
                else:
                    out.append('й')
                    i += 2
                prev_vowel = True
                continue
            if next_c == 'u':
                cy = {'a':'а','e':'э','o':'о'}[c]
                out.append(cy)
                if i+2 < n and word[i+2] == ACUTE:
                    out.append('у' + ACUTE)
                    i += 3
                else:
                    out.append('у')
                    i += 2
                prev_vowel = True
                continue
        # Iotation: j + vowel
        if c == 'j' and i+1 < n:
            v = word[i+1]
                if v in 'aeiouə':
                if v in 'aeiouə':
                    if v == 'a': cy = 'я'
                    elif v == 'e': cy = 'е'
                    elif v == 'o': cy = 'ё'
                    elif v == 'u': cy = 'ю'
                    elif v == 'i': cy = 'йи'
                    elif v == 'ə': cy = 'йә'
                    # check long vowel
                    if i+2 < n and word[i+2] in 'āēīōū':
                        cy = cy + MACRON
                        i += 3
                    else:
                        i += 2
                elif v in 'āēīōū':
                    if v == 'ā': cy = 'я̄'
                    elif v == 'ē': cy = 'е̄'
                    elif v == 'ī': cy = 'йӣ'
                    elif v == 'ō': cy = 'ё̄'
                    elif v == 'ū': cy = 'ю̄'
                    i += 2
                else:
                    out.append('й')
                    i += 1
                    continue
                # check stress
                if i < n and word[i] == ACUTE:
                    out.append(cy + ACUTE)
                    i += 1
                else:
                    out.append(cy)
                prev_vowel = True
                continue
            else:
                out.append('й')
                i += 1
                continue
        # Palatalization: k, g, gh, q, c, ch + j
        if i+1 < n and word[i+1] == 'j':
            cc = word[i]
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
        # Aspirated digraphs
        if i+1 < n:
            pair = word[i:i+2]
            if pair in ('bh','dh','gh','th','kh'):
                base = {'b':'б','d':'д','g':'г','t':'т','k':'к'}[pair[0]]
                out.append(base + DOT_BELOW)
                i += 2
                prev_vowel = False
                continue
            if pair == 'ch':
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
        # Labiovelars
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
            else:
                if is_front_vowel(next_v):
                    out.append('ӂ')
                else:
                    out.append('г̆')
            i += 1
            prev_vowel = False
            continue
        # Syllabic sonorants
        if c in 'rlmn' and i+1 < n and word[i+1] == UNDERRING:
            if at_start:
                out.append('ѥ' + {'r':'р','l':'л','m':'м','n':'н'}[c])
            else:
                prefix = {'r':'ъ','l':'ъ','m':'ъ','n':'ь'}[c]
                out.append(prefix + {'r':'р','l':'л','m':'м','n':'н'}[c])
            i += 2
            prev_vowel = True
            continue
        # Vowels
        if c in 'aeiouə':
            cy = {'a':'а','e':'э','i':'и','o':'о','u':'у','ə':'ә'}[c]
            i += 1
            if i < n and word[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            prev_vowel = True
            continue
        # Consonants
        if c in 'ptkbdgsm nrlfwhzv':
            cy = {'p':'п','t':'т','k':'к','b':'б','d':'д','g':'г','s':'с','z':'з','m':'м','n':'н','r':'р','l':'л','w':'в','h':'х','f':'ф','v':'в'}[c]
            i += 1
            if i < n and word[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            prev_vowel = False
            continue
        # H1, H2, H3
        if c == 'H' and i+1 < n and word[i+1] in '123':
            out.append(word[i:i+2])
            i += 2
            prev_vowel = False
            continue
        # ʰ, ʷ, etc.
        if c in 'ʰʷ':
            out.append(c)
            i += 1
            prev_vowel = False
            continue
        # x
        if c == 'x':
            out.append('кс')
            i += 1
            prev_vowel = False
            continue
        # Other chars (spaces, etc.)
        out.append(c)
        i += 1
        prev_vowel = False
    res = ''.join(out)
    res = ap.CYR_TOK.sub(ap.fix_cyr_token, res)
    return res

if __name__ == '__main__':
    # Test on sample CSV entries
    import csv
    with open('/home/user/mie/pre/II.2-LIE-English.csv', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            late = row['late_ie']
            if late in ('pətēr', 'widējō', 'bhrātēr', 'cenā', 'wḷqos', 'kwonṇs', 'noqtis', 'aqā', 'wodṛ', 'qṛsnos', 'leukós', 'dwō', 'septṃ', 'newṇ', 'dekṃ', 'oktṓ', 'stājō', 'oinos', 'páuros', 'ógnis', 'dhinos', 'astḗr', 'mégos', 'mā́kōn', 'crús', 'kóqros', 'odáugjai', 'qésai', 'rwtós', 'wélwtrom'):
                print(f'{late!r} -> {convert(late)!r}')
