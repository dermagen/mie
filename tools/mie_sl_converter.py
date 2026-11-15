# -*- coding: utf-8 -*-
"""
Convert MIE-lat (Standard Indo-European notation) to MIE-sl (Cyrillic notation).
Input: late_ie string from II.2-LIE-English.csv (already includes stress accents).
Output: Cyrillic string in MIE-sl notation.
"""
import sys, os
sys.path.insert(0, '/home/user/tools')
import accent_policy as ap

# Combining diacritics
ACUTE = '\u0301'  # combining acute
MACRON = '\u0304' # combining macron
BREVE = '\u0306'  # combining breve
DOT_BELOW = '\u0323'  # combining dot below
UNDERRING = '\u0325'  # combining underring

def convert(late_ie):
    out = []
    i = 0
    n = len(late_ie)
    while i < n:
        c = late_ie[i]
        # Handle stress accents: skip them, but we'll add them after the vowel/syllabic resonant
        if c in (ACUTE,):
            i += 1
            continue
        # Handle precomposed acute vowels
        if c in 'áéíóú':
            base = c.replace('á','a').replace('é','e').replace('í','i').replace('ó','o').replace('ú','u')
            # map base vowel
            cy = {'a':'а','e':'э','i':'и','o':'о','u':'у'}[base]
            out.append(cy + ACUTE)
            i += 1
            continue
        # Handle precomposed long vowels with acute
        if c in '\u0101\u0113\u012b\u014d\u016b':  # ā ē ī ō ū
            cy = {'\u0101':'а','\u0113':'э','\u012b':'и','\u014d':'о','\u016b':'у'}[c] + MACRON
            out.append(cy)
            i += 1
            continue
        if c in '\u00f3\u00e9\u00ed\u00fa\u014d\u01b5':  # ó é í ú ṓ ḗ
            # these are precomposed
            if c == '\u014d':  # ṓ
                cy = 'о' + MACRON + ACUTE
            elif c == '\u01b5':  # ḗ
                cy = 'э' + MACRON + ACUTE
            else:
                base = {'ó':'o','é':'e','í':'i','ú':'u'}[c]
                cy = {'o':'о','e':'э','i':'и','u':'у'}[base] + ACUTE
            out.append(cy)
            i += 1
            continue
        # Handle aspirated digraphs
        if i+1 < n:
            pair = late_ie[i:i+2]
            if pair in ('bh','dh','gh','th','kh'):
                base = {'b':'б','d':'д','g':'г','t':'т','k':'к'}[pair[0]]
                out.append(base + DOT_BELOW)
                i += 2
                continue
            if pair == 'ch':
                # labiovelar aspirated
                j = i+2
                while j < n and late_ie[j] == ' ':
                    j += 1
                next_v = late_ie[j] if j < n else ''
                if next_v in 'eēiī':
                    cy = 'ӂ̣'
                else:
                    cy = 'г̣̆'
                out.append(cy)
                i += 2
                continue
        # Handle labiovelars
        if c in 'qc':
            j = i+1
            while j < n and late_ie[j] == ' ':
                j += 1
            next_v = late_ie[j] if j < n else ''
            if c == 'q':
                if next_v in 'eēiī':
                    cy = 'ч̆'
                else:
                    cy = 'к̆'
            else:  # c
                if next_v in 'eēiī':
                    cy = 'ӂ'
                else:
                    cy = 'г̆'
            out.append(cy)
            i += 1
            continue
        # Handle syllabic resonants
        if c in 'rlmn' and i+1 < n and late_ie[i+1] == UNDERRING:
            # check if initial
            if i == 0:
                out.append('ѥ' + {'r':'р','l':'л','m':'м','n':'н'}[c])
            else:
                prefix = {'r':'ъ','l':'ъ','m':'ъ','n':'ь'}[c]
                out.append(prefix + {'r':'р','l':'л','m':'м','n':'н'}[c])
            i += 2
            continue
        # Handle iotation
        if c == 'j' and i+1 < n:
            v = late_ie[i+1]
            if v in 'aeiou':
                if v == 'a': cy = 'я'
                elif v == 'e': cy = 'е'
                elif v == 'o': cy = 'ё'
                elif v == 'u': cy = 'ю'
                elif v == 'i': cy = 'йи'  # rare
                # check long vowel
                if i+2 < n and late_ie[i+2] in '\u0101\u0113\u012b\u014d\u016b':
                    # actually if v is followed by long vowel? No, v itself might be long? In II.2, long vowels are separate chars. So if v is 'e' and next is '\u0113', then it's long. But usually it's just the long vowel itself. Let's handle if v is long.
                    pass
                # Check if v itself is long (should be handled by the next iteration, but we need to consume it)
                if v in '\u0101\u0113\u012b\u014d\u016b':
                    cy = cy + MACRON
                    i += 3
                else:
                    i += 2
                # Check if stress is on this vowel (i.e., next char is acute)
                if i < n and late_ie[i] == ACUTE:
                    out.append(cy + ACUTE)
                    i += 1
                else:
                    out.append(cy)
                continue
            else:
                out.append('й')
                i += 1
                continue
        # Handle vowels
        if c in 'aeiouə':
            cy = {'a':'а','e':'э','i':'и','o':'о','u':'у','ə':'ә'}[c]
            i += 1
            # check if next is acute
            if i < n and late_ie[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            continue
        if c in '\u0101\u0113\u012b\u014d\u016b':  # long vowels
            cy = {'\u0101':'а','\u0113':'э','\u012b':'и','\u014d':'о','\u016b':'у'}[c] + MACRON
            i += 1
            if i < n and late_ie[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            continue
        # Handle consonants
        if c in 'ptkbdgsmnrlfwhzv':
            cy = {'p':'п','t':'т','k':'к','b':'б','d':'д','g':'г','s':'с','z':'з','m':'м','n':'н','r':'р','l':'л','w':'в','h':'х','f':'ф','v':'в'}[c]
            i += 1
            if i < n and late_ie[i] == ACUTE:
                out.append(cy + ACUTE)
                i += 1
            else:
                out.append(cy)
            continue
        # Handle x
        if c == 'x':
            cy = 'кс'
            i += 1
            out.append(cy)
            continue
        # Handle other chars: keep as is (spaces, etc.)
        out.append(c)
        i += 1
    res = ''.join(out)
    # Apply accent policy
    res = ap.CYR_TOK.sub(ap.fix_cyr_token, res)
    return res

if __name__ == '__main__':
    # test
    tests = [
        ('pətēr', 'пəтēр'),
        ('ábelos', 'áбэлос'),
        ('widējō', 'видēйō'),
        ('wl̥qos', 'вѥлкос'),
        ('cenā', 'цэнā'),
        ('wailós', 'ваилóс'),
        ('kmtom', 'кmтом'),
        ('bheeroo', 'бхэроо'),
        ('H1epNeH1-q', 'H1эпнэH1-q'),
        ('H3gʷerH3-', 'H3гʷэрH3-'),
        ('Ḱʷ', 'Ḱʷ'),
        ('H1eksH1', 'H1эксH1'),
        ('H1éksH1', 'H1э́ксH1'),
        ('n̥sti', 'н̥сти'),
        ('pl̥nós', 'пл̥нóс'),
        ('bhrā́tēr', 'бхрā́тēр'),
        ('dūsḗ', 'дūсэ́'),
        ('ménos', 'мэ́нос'),
        ('H1r̥ḗH1', 'H1р̥э́H1'),
        ('H1m̥-', 'H1м̥-'),
        ('H1l̥-', 'H1л̥-'),
        ('H1r̥-', 'H1р̥-'),
        ('H1n̥-', 'H1н̥-'),
        ('bhedʰyō', 'бхэдʰйō'),
        ('bʰédʰyeti', 'бʰэ́дʰйети'),
        ('sp(h)ášti', 'сп(h)áшти'),
        ('déḗsoi', 'дэ́э́soi'),
    ]
    for inp, expected in tests:
        got = convert(inp)
        if got != expected:
            print(f'MISMATCH: {inp!r} -> {got!r} (expected {expected!r})')
        else:
            print(f'OK: {inp!r} -> {got!r}')
