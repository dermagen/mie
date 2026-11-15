# -*- coding: utf-8 -*-
"""Индекс словаря II.2 (lie-english.csv) для сверки форм документа."""
import csv
import re
import unicodedata

CSV = '/home/user/lexicon/II.2-LIE-English.csv'
ACC = '\u0301\u0300'
SONANT = 'rlmn'


def nfd(s):
    return unicodedata.normalize('NFD', s)


def key(s):
    """Ключ сравнения: без ударений, слоговые сонанты r̥/ṛ -> r°, нижний регистр."""
    s = nfd(s.replace('∂', 'ə')).lower()
    out = []
    for ch in s:
        if ch in ACC:
            continue
        if ch in '\u0323\u0325':
            if out and out[-1] in SONANT:
                out.append('°')
            continue
        out.append(ch)
    return unicodedata.normalize('NFC', ''.join(out))


def accent_pos(s):
    """Номер ударного слогового ядра (0-based) или None; ядра: гласные и слоговые сонанты."""
    s = nfd(s.replace('∂', 'ə')).lower()
    nuclei = -1
    prev_vowel = False
    for i, ch in enumerate(s):
        if ch in 'aeiouəā' or ch in 'ēīōū':
            # второй элемент дифтонга (i, u после гласной) не образует слога
            if ch in 'iu' and prev_vowel:
                prev_vowel = False
                if i + 1 < len(s) and s[i + 1] in ACC:
                    return nuclei      # ударение на втором элементе - относим к дифтонгу
                continue
            nuclei += 1
            prev_vowel = True
        elif ch in '\u0323\u0325' and i > 0 and s[i - 1] in SONANT:
            nuclei += 1
            prev_vowel = False
        elif ch in ACC:
            return nuclei
        elif unicodedata.combining(ch):
            continue
        else:
            prev_vowel = False
    return None


def variants(head):
    vs = []
    for tok in re.split(r'[\s,;/]+', head):
        tok = tok.strip()
        if not tok or tok in ('-',):
            continue
        if tok.startswith('(') and tok.endswith(')') and tok.count('(') == 1:
            tok = tok[1:-1]
        if '(' in tok:
            full = re.sub(r'[()]', '', tok)
            short = re.sub(r'\([^)]*\)', '', tok)
            vs += [full, short]
        else:
            vs.append(tok)
    return [v.strip('-!?.') for v in vs if v.strip('-!?.')]


def load():
    rows = list(csv.DictReader(open(CSV, encoding='utf-8')))
    idx = {}
    for r in rows:
        for v in variants(r['late_ie']):
            idx.setdefault(key(v), []).append((v, r))
    return rows, idx
