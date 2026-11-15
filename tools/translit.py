# -*- coding: utf-8 -*-
"""
Перевод слов MIE из старой «удвоенной» кириллицы (MIE-sl.md, ред. 1)
в новую диакритическую модель (ред. 2).

Старая кириллица -> токены (фонемы MIE) -> новая кириллица / латиница.

Палатальный ряд (ḱ, ǵ, ǵʰ) по 3-му изд. Кильеса не различается:
старые ц, з, ж читаются как k, g, gh.
"""
import unicodedata

ACUTE = '\u0301'   # знак ударения
MACRON = '\u0304'  # долгота
BREVE = '\u0306'   # лабиовелярность
DOT = '\u0323'     # придыхание

# ---------------------------------------------------------------- разбор старой записи
OLD_VOWELS = {  # буква -> (гласная, йотированная?)
    'а': ('a', False), 'э': ('e', False), 'е': ('e', True), 'и': ('i', False),
    'о': ('o', False), 'у': ('u', False), 'я': ('a', True), 'ё': ('o', True),
    'ю': ('u', True), 'ә': ('ə', False),
}
LONG_PARTNER = {'а': 'а', 'э': 'э', 'е': 'е', 'и': 'и', 'о': 'о', 'у': 'у',
                'я': 'а', 'ё': 'о', 'ю': 'у'}
SIMPLE_CONS = {'б': 'b', 'в': 'w', 'г': 'g', 'д': 'd', 'к': 'k', 'л': 'l', 'м': 'm',
               'н': 'n', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'х': 'h', 'ф': 'f'}
ASP_DIGRAPH = {'бх': 'bh', 'дх': 'dh', 'гх': 'gh', 'тх': 'th', 'кх': 'kh'}
SON_LETTER = {'р': 'r', 'л': 'l', 'м': 'm', 'н': 'n'}


def parse_old(word):
    """word: строчная старая запись; '|' = граница основы и окончания."""
    s = word
    toks = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == '|':
            toks.append(('|',)); i += 1; continue
        if s.startswith('гвх', i):
            toks.append(('C', 'gwh')); i += 3; continue
        if s.startswith('гв', i):
            toks.append(('C', 'gw')); i += 2; continue
        if s.startswith('кв', i):
            toks.append(('C', 'kw')); i += 2; continue
        if s[i:i + 2] in ASP_DIGRAPH:
            toks.append(('C', ASP_DIGRAPH[s[i:i + 2]])); i += 2; continue
        if c == 'ц':                       # ḱ -> k
            toks.append(('C', 'k')); i += 1; continue
        if c == 'з':                       # ǵ -> g
            toks.append(('C', 'g')); i += 1; continue
        if c == 'ж':                       # ǵʰ -> gh
            toks.append(('C', 'gh')); i += 1; continue
        if c == 'ч':                       # ty
            toks += [('C', 't'), ('Y',)]; i += 1; continue
        if c == 'ш':                       # ky
            toks += [('C', 'k'), ('Y',)]; i += 1; continue
        if c == 'щ':                       # sty
            toks += [('C', 's'), ('C', 't'), ('Y',)]; i += 1; continue
        if c in 'ъь':
            j = i + 1; stress = False
            if j < n and s[j] == ACUTE:
                stress = True; j += 1
            if j < n and s[j] in SON_LETTER:
                toks.append(('S', SON_LETTER[s[j]], stress)); i = j + 1; continue
            raise ValueError('bad ъ/ь in %r' % word)
        if c in OLD_VOWELS:
            base, iot = OLD_VOWELS[c]
            j = i + 1; stress = False
            if j < n and s[j] == ACUTE:
                stress = True; j += 1
            long_ = False
            if c in LONG_PARTNER and j < n and s[j] == LONG_PARTNER[c]:
                long_ = True; j += 1
            if iot:
                toks.append(('Y',))
            toks.append(('V', base, long_, stress)); i = j; continue
        if c == 'й':
            toks.append(('Y',)); i += 1; continue
        if c in SIMPLE_CONS:
            toks.append(('C', SIMPLE_CONS[c])); i += 1; continue
        raise ValueError('unknown char %r in %r' % (c, word))
    return toks


# ---------------------------------------------------------------- новая кириллица
NEW_VOWEL = {'a': 'а', 'e': 'э', 'i': 'и', 'o': 'о', 'u': 'у', 'ə': 'ә'}
NEW_IOT = {'a': 'я', 'e': 'е', 'o': 'ё', 'u': 'ю'}
ASP = {'bh': 'б' + DOT, 'dh': 'д' + DOT, 'gh': 'г' + DOT, 'th': 'т' + DOT, 'kh': 'к' + DOT}
PLAIN = {'p': 'п', 't': 'т', 'k': 'к', 'b': 'б', 'd': 'д', 'g': 'г', 's': 'с', 'm': 'м',
         'n': 'н', 'r': 'р', 'l': 'л', 'w': 'в', 'h': 'х', 'f': 'ф'}
PAL_Y = {'k': 'ч', 'g': 'ж', 'gh': 'ж' + DOT,
         'kw': 'ч' + BREVE, 'gw': 'ж' + BREVE, 'gwh': 'ж' + BREVE + DOT}
LABIO_FRONT = {'kw': 'ч' + BREVE, 'gw': 'ж' + BREVE, 'gwh': 'ж' + BREVE + DOT}
LABIO_BACK = {'kw': 'к' + BREVE, 'gw': 'г' + BREVE, 'gwh': 'г' + BREVE + DOT}
SON = {'r': 'р', 'l': 'л', 'm': 'м', 'n': 'н'}

LOG = []  # сообщения о снятых ударениях


def to_new(toks, affix=False, src=''):
    n = len(toks)

    def nxt(i):
        j = i + 1
        while j < n and toks[j][0] == '|':
            j += 1
        return j

    first_real = next((k for k, t in enumerate(toks) if t[0] != '|'), None)
    units = []          # dict(text, nuc, stress, yo)
    absorbed = set()
    prev_kind = None    # тип предыдущего реального токена (для неслогового u)
    i = 0
    while i < n:
        t = toks[i]
        if t[0] == '|':
            units.append({'text': '|'}); i += 1; continue
        if t[0] == 'C':
            name = t[1]
            j = nxt(i)
            nt = toks[j] if j < n else None
            if name in PAL_Y and nt is not None and nt[0] == 'Y':
                # (3) k/g/gh/kʷ/gʷ/gʷʰ + y -> ч ж ж̣ ч̆ ӂ ӂ̣ ; y поглощается
                units.append({'text': PAL_Y[name]})
                absorbed.add(j)
            elif name in LABIO_FRONT:
                if nt is not None and nt[0] == 'V' and nt[1] in ('e', 'i'):
                    units.append({'text': LABIO_FRONT[name]})
                else:
                    units.append({'text': LABIO_BACK[name]})
            elif name in ASP:
                units.append({'text': ASP[name]})
            else:
                units.append({'text': PLAIN[name]})
            prev_kind = 'C'; i += 1; continue
        if t[0] == 'Y':
            if i in absorbed:
                i += 1; continue
            j = nxt(i)
            nt = toks[j] if j < n else None
            if nt is not None and nt[0] == 'V' and nt[1] in NEW_IOT:
                for _ in range(i + 1, j):
                    units.append({'text': '|'})
                base, long_, stress = nt[1], nt[2], nt[3]
                units.append({'text': NEW_IOT[base] + (MACRON if long_ else ''),
                              'nuc': True, 'stress': stress, 'yo': base == 'o'})
                prev_kind = 'V'; i = j + 1; continue
            units.append({'text': 'й'})
            prev_kind = 'C'; i += 1; continue
        if t[0] == 'V':
            base, long_, stress = t[1], t[2], t[3]
            nuc = not (base == 'u' and not long_ and prev_kind == 'V' and not stress)
            units.append({'text': NEW_VOWEL[base] + (MACRON if long_ else ''),
                          'nuc': nuc, 'stress': stress, 'yo': False})
            prev_kind = 'V' if nuc else 'C'
            i += 1; continue
        if t[0] == 'S':
            son, stress = t[1], t[2]
            if i == first_real:
                pre = 'ѥ'                       # (7) протетический ѥ
            else:
                pre = 'ь' if son == 'n' else 'ъ'
            units.append({'text': pre, 'nuc': True, 'stress': stress, 'yo': False})
            units.append({'text': SON[son]})
            prev_kind = 'C'; i += 1; continue
        raise ValueError(t)

    nuclei = [u for u in units if u.get('nuc')]
    mono = len(nuclei) <= 1
    out = []
    for u in units:
        txt = u['text']
        if u.get('nuc') and u.get('stress'):
            if u.get('yo'):
                LOG.append(('ё', src))            # (5) ударение на ё: акут не ставится (типографское правило)
            elif mono and not affix:
                LOG.append(('mono', src))         # (6) односложные без ударения
            else:
                txt += ACUTE
        out.append(txt)
    return ''.join(out)


def convert_old(word, affix=False):
    """Старая запись (может содержать '|' и заглавную букву) -> новая."""
    cap = word[:1].isupper()
    res = to_new(parse_old(word.lower()), affix=affix, src=word)
    if cap:
        res = res[:1].upper() + res[1:]
    return res


# ---------------------------------------------------------------- латиница (для проверки)
LAT_CONS = {'kw': 'kʷ', 'gw': 'gʷ', 'gwh': 'gʷh'}


def to_latin(toks):
    out = []
    for t in toks:
        if t[0] == '|':
            continue
        if t[0] == 'C':
            out.append(LAT_CONS.get(t[1], t[1]))
        elif t[0] == 'Y':
            out.append('y')
        elif t[0] == 'V':
            out.append(t[1] + (MACRON if t[2] else '') + (ACUTE if t[3] else ''))
        elif t[0] == 'S':
            out.append(t[1] + DOT + (ACUTE if t[2] else ''))
    return unicodedata.normalize('NFC', ''.join(out))


def latin_old(word):
    return to_latin(parse_old(word.lower()))
