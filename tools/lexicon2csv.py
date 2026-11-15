# -*- coding: utf-8 -*-
"""Конвертация словаря «A Lexicon of Modern Indo-European» (3rd ed.) в CSV.

  II.2 Late Indo-European – English (PDF стр. 61–140) -> lexicon/II.2-LIE-English.csv
  II.1 English – Late Indo-European (PDF стр. 23–60)  -> lexicon/II.1-English-LIE.csv (вспомогательный)

Ячейки таблиц определяются через PyMuPDF find_tables(); текст собирается посимвольно
(rawdict): каждый символ относится к ячейке по центру своего bbox, строки внутри ячейки
кластеризуются по базовой линии основного кегля (подстрочные индексы H₂, Hᵢ и т.п.
присоединяются к ближайшей строке). Перенос строки в ячейке заменяется пробелом.

Запуск:  python3 lexicon2csv.py      (нужен пакет pymupdf: pip install pymupdf)
"""
import csv
import re
import statistics
import unicodedata

import pymupdf as fitz

PDF = '/home/user/uploads/a-lexicon-of-modern-indo-european-third-edition-final.pdf'
OUT_II2 = '/home/user/lexicon/II.2-LIE-English.csv'
OUT_II1 = '/home/user/lexicon/II.1-English-LIE.csv'
BOOK_OFFSET = 346          # печатный номер страницы = номер страницы PDF + 346

ACUTE = '\u0301'
SYLLABIC_MARKS = '\u0325\u0323'   # кольцо снизу (r̥) и точка снизу (ṛ) у слоговых сонантов


# ----------------------------------------------------------------------------- извлечение
def table_rows(page, ncols):
    """Строки всех таблиц страницы (слева направо) как списки из ncols строк."""
    tabs = [t for t in page.find_tables().tables if t.col_count == ncols]
    tabs.sort(key=lambda t: t.bbox[0])
    out = []
    rd = page.get_text('rawdict')
    for t in tabs:
        x0s = [[] for _ in range(ncols)]
        for r in t.rows:
            for j, c in enumerate(r.cells):
                if c is not None:
                    x0s[j].append(c[0])
        bounds = [statistics.median(v) if v else 1e9 for v in x0s]
        rows = [r.bbox for r in t.rows]
        cells = [[[] for _ in range(ncols)] for _ in rows]

        def locate(cx, cy):
            if not (t.bbox[0] - 1 <= cx <= t.bbox[2] + 1):
                return None
            for i, (_, y0, _, y1) in enumerate(rows):
                if y0 - 0.5 <= cy <= y1 + 0.5:
                    cj = 0
                    for j, b in enumerate(bounds):
                        if cx >= b - 0.5:
                            cj = j
                    return i, cj
            return None

        for blk in rd['blocks']:
            for line in blk.get('lines', []):
                for span in line['spans']:
                    frag = None
                    for ch in span['chars']:
                        x0, y0, x1, y1 = ch['bbox']
                        c = ch['c']
                        if unicodedata.combining(c) and frag is not None:
                            frag['t'].append(c)            # диакритика следует за базой
                            continue
                        loc = locate((x0 + x1) / 2, (y0 + y1) / 2)
                        if loc is None:
                            frag = None
                            continue
                        if frag is not None and frag['loc'] == loc:
                            if x0 - frag['x1'] > 0.25 * span['size'] and c != ' ' and frag['t'][-1:] != [' ']:
                                frag['t'].append(' ')
                            frag['t'].append(c)
                            frag['x1'] = x1
                        else:
                            frag = {'x0': x0, 'x1': x1, 't': [c], 'loc': loc,
                                    'base': ch['origin'][1], 'size': span['size']}
                            cells[loc[0]][loc[1]].append(frag)

        for row in cells:
            vals = []
            for frags in row:
                if not frags:
                    vals.append('')
                    continue
                big = max(f['size'] for f in frags)
                mains = sorted(f['base'] for f in frags if f['size'] >= 0.9 * big)
                groups = []
                for b in mains:
                    if groups and b - groups[-1][-1] <= 3:
                        groups[-1].append(b)
                    else:
                        groups.append([b])
                bases = [sum(g) / len(g) for g in groups]
                lines = [[] for _ in bases]
                for f in frags:
                    k = min(range(len(bases)), key=lambda i: abs(bases[i] - f['base']))
                    lines[k].append(f)
                texts = []
                for fr in lines:
                    fr.sort(key=lambda f: f['x0'])
                    parts, last = [], None
                    for f in fr:
                        if last is not None and f['x0'] - last['x1'] > 1.0:
                            parts.append(' ')
                        parts.append(''.join(f['t']))
                        last = f
                    texts.append(''.join(parts))
                vals.append(re.sub(r'\s+', ' ', ' '.join(texts)).strip())
            out.append(vals)
    return out


# ----------------------------------------------------------------------------- нормализация
WRAPS = {  # переносы внутри узкой ячейки заголовочного слова / помет
    'newn̥km̥témtəmo s': 'newn̥km̥témtəmos', 'penqekm̥témtəm os': 'penqekm̥témtəmos',
    'qetwr̥km̥témtm̥o s': 'qetwr̥km̥témtm̥os', 'septm̥km̥témtəm os': 'septm̥km̥témtəmos',
    'praefi x': 'praefix', 'suffi x': 'suffix',
}


def clean(v):
    v = WRAPS.get(v, v)
    v = re.sub('\u0131(?=[\u0300-\u036f])', 'i', v)   # ı̄́ (i без точки + макрон + акут) -> ī́
    v = v.replace('\u2202', '\u0259')                    # ∂ в источнике = шва ə
    v = re.sub('(?<=[^\\W\\d_])([\u0300-\u036f]*)\u00b4', '\\1\u0301', v)   # kī´kewos -> kī́kewos
    return unicodedata.normalize('NFC', v)


# ----------------------------------------------------------------------------- ударение
def _nuclei(word):
    """Слоговые ядра слова: список (индекс_символа_для_акута, ударное?) в NFD-строке."""
    s = unicodedata.normalize('NFD', word)
    res, prev_vowel = [], False
    i = 0
    while i < len(s):
        ch = s[i].lower()
        j = i + 1
        while j < len(s) and unicodedata.combining(s[j]):
            j += 1
        marks = s[i + 1:j]
        if ch in 'aeiouə':
            if ch in 'iu' and prev_vowel and ACUTE not in marks:
                prev_vowel = False                     # второй элемент дифтонга
            else:
                res.append([j, ACUTE in marks])
                prev_vowel = True
        elif ch in 'rlmn' and any(m in marks for m in SYLLABIC_MARKS):
            res.append([j, ACUTE in marks])
            prev_vowel = False
        else:
            prev_vowel = False
        i = j
    return s, res


def accent_word(word):
    """Normalize to the 3rd-edition notation: acute only off the penult.

    Do not invent an accent for unmarked entries. Count every syllabic nucleus,
    including ə and syllabic resonants. If the source explicitly marks the penult
    (or the only syllable), remove that redundant mark.
    """
    if not all(ch.isalpha() or unicodedata.combining(ch) for ch in unicodedata.normalize('NFC', word)):
        return word
    s, nuc = _nuclei(word)
    marked = [i for i, (_, stressed) in enumerate(nuc) if stressed]
    if not marked:
        return word
    if len(nuc) <= 1 or marked[0] == len(nuc) - 2:
        return unicodedata.normalize('NFC', s.replace(ACUTE, ''))
    return word


def accent_headword(head):
    """Apply penult-omission to each spelling variant without inventing accents."""
    def normalize_variant(match):
        token = match.group(0)
        plain = token.replace('(', '').replace(')', '')
        _s, nuc = _nuclei(plain)
        marked = [i for i, (_, stressed) in enumerate(nuc) if stressed]
        if marked and (len(nuc) <= 1 or marked[0] == len(nuc) - 2):
            return unicodedata.normalize('NFC', token.replace(ACUTE, ''))
        return token
    return re.sub(r'[^\s,;/]+', normalize_variant, head)


# ----------------------------------------------------------------------------- II.2
def build_ii2(doc):
    entries = []
    for pno in range(60, 140):
        for vals in table_rows(doc[pno], 6):
            vals = [clean(v) for v in vals]
            if not any(vals) or vals[0].startswith('Late IE'):
                continue
            if not vals[0] and entries:          # продолжение строки предыдущей статьи
                prev = entries[-1]
                for j in range(1, 6):
                    if vals[j]:
                        prev[j] = (prev[j] + ' ' + vals[j]).strip()
                continue
            entries.append(vals + [pno + 1])
    with open(OUT_II2, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['late_ie', 'synt', 'notes', 'pih', 'meaning', 'latin',
                    'late_ie_accented', 'pdf_page', 'book_page'])
        for e in entries:
            w.writerow(e[:6] + [accent_headword(e[0]), e[6], e[6] + BOOK_OFFSET])
    return entries


# ----------------------------------------------------------------------------- II.1
def build_ii1(doc):
    entries = []
    for pno in range(22, 60):
        for vals in table_rows(doc[pno], 2):
            vals = [clean(v) for v in vals]
            if not any(vals) or vals[0] == 'English':
                continue
            if not vals[0] and entries:
                entries[-1][1] = (entries[-1][1] + ' ' + vals[1]).strip()
                continue
            if not vals[1] and entries and not entries[-1][1]:
                entries[-1][0] += ' ' + vals[0]
                continue
            entries.append(vals + [pno + 1])
    with open(OUT_II1, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['english', 'late_ie', 'pdf_page', 'book_page'])
        for e in entries:
            w.writerow(e[:2] + [e[2], e[2] + BOOK_OFFSET])
    return entries


if __name__ == '__main__':
    doc = fitz.open(PDF)
    e2 = build_ii2(doc)
    print('II.2:', len(e2), 'статей ->', OUT_II2)
    e1 = build_ii1(doc)
    print('II.1:', len(e1), 'статей ->', OUT_II1)
