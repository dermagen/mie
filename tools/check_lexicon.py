# -*- coding: utf-8 -*-
"""Сверка MIE-форм руководства (кириллица) со словарём II.2.

Кириллица переводится обратно в латинскую запись MIE (по алгоритму раздела 11),
затем ищется в словаре по ключу без ударений. Для чтения орфографии Grammar 3rd ed.
явная акутуация сохраняется; если знака нет, многосложной форме приписывается
предпоследнее слоговое ядро. В подсчёт входят ə и слоговые сонанты; односложные слова
не имеют written accent. Это правило записи не тождественно underlying accent из §2.5.
"""
import collections
import csv
import re
import sys
import unicodedata

sys.path.insert(0, '/home/user/tools')
from lexindex import key, variants   # noqa: E402

CSV = '/home/user/lexicon/II.2-LIE-English.csv'
ACU, MAC, BRV, DOT, DIA = '\u0301', '\u0304', '\u0306', '\u0323', '\u0308'
FRONT = set('эи')        # перед ними ч̆/ӂ/ӂ̣ = q/c/ch (с макроном тоже)
VOW_CYR = set('аэеиоуяёюә')


def split_letters(word):
    s = unicodedata.normalize('NFD', word)
    out, i = [], 0
    while i < len(s):
        j = i + 1
        while j < len(s) and unicodedata.combining(s[j]):
            j += 1
        out.append((s[i], s[i + 1:j]))
        i = j
    return out


def cyr2lat(word):
    """Кириллица руководства -> латиница MIE (слоговые сонанты с кольцом снизу)."""
    L = split_letters(word)
    res = []
    n = len(L)
    for k, (b, m) in enumerate(L):
        low = b.lower()
        acc = ACU if ACU in m else ''
        long_ = MAC in m
        nxt = L[k + 1][0].lower() if k + 1 < n else ''
        prev = L[k - 1][0].lower() if k > 0 else ''

        def V(lat):
            v = lat + (MAC if long_ else '')
            return v + acc
        if low == 'и' and BRV in m:                    # й
            prev_is_v = k > 0 and prev in VOW_CYR and not (prev == 'и' and BRV in L[k - 1][1])
            next_is_v = nxt in VOW_CYR
            res.append('i' if prev_is_v and not next_is_v else 'j')
            continue
        if low == 'е' and DIA in m:
            res.append('j' + V('o')); continue
        simple_v = {'а': 'a', 'э': 'e', 'и': 'i', 'о': 'o', 'у': 'u', 'ә': 'ə'}
        if low in simple_v:
            res.append(V(simple_v[low])); continue
        iot = {'е': 'e', 'я': 'a', 'ю': 'u'}
        if low in iot:
            res.append('j' + V(iot[low])); continue
        asp = DOT in m
        lab = BRV in m
        if low == 'ж':
            front = nxt in FRONT
            if lab:
                res.append(('ch' if asp else 'c') + ('' if front else 'j'))
            else:
                res.append('ghj' if asp else 'gj')
            continue
        if low == 'ч':
            front = nxt in FRONT
            res.append('q' + ('' if front else 'j') if lab else 'kj')
            continue
        if low == 'к':
            res.append('q' if lab else ('kh' if asp else 'k')); continue
        if low == 'г':
            res.append(('ch' if asp else 'c') if lab else ('gh' if asp else 'g')); continue
        cons = {'б': 'b', 'д': 'd', 'т': 't', 'п': 'p', 'с': 's', 'в': 'w',
                'л': 'l', 'м': 'm', 'н': 'n', 'р': 'r', 'з': 'z'}
        if low in cons:
            c = cons[low] + ('h' if asp else '')
            res.append(c); continue
        if low in 'ъьѥ':
            # слоговой сонант: знак ударения переносится на сонант
            res.append(('SYL', acc)); continue
        res.append(b + m)
    # склейка слоговых сонантов
    out = []
    pend = None
    for x in res:
        if isinstance(x, tuple):
            pend = x[1]
            continue
        if pend is not None:
            out.append(x + '\u0325' + pend)
            pend = None
        else:
            out.append(x)
    return unicodedata.normalize('NFC', ''.join(out))


# ----------------------------------------------------------------------------- слоги
def nuclei(lat):
    """Ядра слова: список (тип, ударное?), тип: 'v' гласная, 'w' слабое ядро (ə, сонант)."""
    L = split_letters(lat)
    res, prev_v = [], False
    for b, m in L:
        c = b.lower()
        if c in 'aeiouəāēīōū':
            base = unicodedata.normalize('NFD', c)[0]
            if base in 'iu' and prev_v and ACU not in m:
                prev_v = False
                continue
            res.append(['w' if base == 'ə' else 'v', ACU in m])
            prev_v = True
        elif c in 'rlmn' and ('\u0325' in m or DOT in m):
            res.append(['w', ACU in m])
            prev_v = False
        else:
            prev_v = False
    return res


def stress_doc(cyr):
    """Ударный слог (индекс ядра) по правилам руководства (1.8)."""
    lat = cyr2lat(cyr)
    nuc = nuclei(lat)
    for i, (_, a) in enumerate(nuc):
        if a:
            return i, len(nuc)
    if len(nuc) == 1:
        return 0, 1
    if len(nuc) > 1:
        return len(nuc) - 2, len(nuc)
    return None, 0


def stress_lex(lat, rule=None):
    """Read explicit stress or the written default (penult; all nuclei count)."""
    nuc = nuclei(lat)
    for i, (_, a) in enumerate(nuc):
        if a:
            return i
    if len(nuc) <= 1:
        return 0 if nuc else None
    return len(nuc) - 2


def put_acute(lat, idx):
    """Латинская форма с явным знаком ударения на ядре idx (для отчёта)."""
    if idx is None:
        return lat
    L = split_letters(lat)
    out, prev_v, cnt = [], False, -1
    for b, m in L:
        c = b.lower()
        mark = False
        base = unicodedata.normalize('NFD', c)[0]
        if base in 'aeiouə':
            if base in 'iu' and prev_v and ACU not in m:
                prev_v = False
            else:
                cnt += 1; prev_v = True; mark = cnt == idx
        elif c in 'rlmn' and ('\u0325' in m or DOT in m):
            cnt += 1; prev_v = False; mark = cnt == idx
        else:
            prev_v = False
        m2 = m.replace(ACU, '')
        out.append(b + m2 + (ACU if mark else ''))
    return unicodedata.normalize('NFC', ''.join(out))


def load_lex():
    rows = list(csv.DictReader(open(CSV, encoding='utf-8')))
    idx = collections.defaultdict(list)
    for r in rows:
        for v in variants(r['late_ie']):
            idx[key(v)].append((unicodedata.normalize('NFC', v), r))
    return rows, idx
