# -*- coding: utf-8 -*-
"""Apply the single MIE accent and its Cyrillic typographic notation."""
import re
import sys
import unicodedata

ROOT = '/home/user'
sys.path.insert(0, ROOT + '/tools')
import lexindex as lx
import check_lexicon as ck

_, LEX = lx.load()
AC = '́'
BREVE = '̆'
MACRON = '̄'
DOT = '̣'
DIA = '̈'


def source_stress(form):
    nuclei = ck.nuclei(form)
    explicit = [i for i, (_, stressed) in enumerate(nuclei) if stressed]
    if explicit:
        return explicit[0], len(nuclei)
    return (len(nuclei) - 2 if len(nuclei) > 1 else None), len(nuclei)


def select_variant(hits, form):
    target = lx.accent_pos(form)
    for variant, row in hits:
        if lx.accent_pos(variant) == target:
            return variant, row
    return hits[0]


def strip_acute(form):
    decomposed = unicodedata.normalize('NFD', form)
    return unicodedata.normalize('NFC', ''.join(ch for ch in decomposed if ch != AC))


def fix_latin(form):
    hits = LEX.get(lx.key(form), [])
    if not hits:
        # Apply penult/monosyllable suppression to MIE inflections and citations,
        # while leaving foreign-language examples (e.g. Sanskrit cakrá) alone.
        nfd_form = unicodedata.normalize('NFD', form)
        is_mie = (bool(re.search(r'(?i)(?:[āēīōūəṛḷṃṇ]|[rlmn][̥̣]|bh|dh|gh|ch|qj|cj|chj|kw|gw)', form))
                  or any(mark in nfd_form for mark in (MACRON, '̥', DOT)))
        if not is_mie:
            return form
        nuclei = ck.nuclei(form)
        marked = [i for i, (_, stressed) in enumerate(nuclei) if stressed]
        if marked and (len(nuclei) <= 1 or marked[0] == len(nuclei) - 2):
            return strip_acute(form)
        return form
    source, _row = select_variant(hits, form)
    idx, n = source_stress(source)
    if idx is None or idx == n - 2:
        return strip_acute(form)
    return ck.put_acute(form, idx)


LATIN_WORD = re.compile(r"[A-Za-zÀ-ɏḀ-ỿə̀-ͯ]+")


def fix_latin_italic(m):
    form = m.group(1)
    if LATIN_WORD.fullmatch(form):
        return '*' + fix_latin(form) + '*'
    return m.group(0)


CYR_TOK = re.compile(r'[Ѐ-ӿꙀ-ꚟ̀-ͯ]+(?:\*\*[Ѐ-ӿꙀ-ꚟ̀-ͯ]+)*')
# These MIE examples are written with plain letters but are not Russian prose.
PLAIN_MIE_YO = {
    'тритёс', 'струтёс', 'алтёс', 'тосё', 'югосё',
    'трытёс', 'гловосё', 'квосё', 'сэнёос',
}


def fix_cyr_token(m):
    token = m.group(0)
    plain = token.replace('**', '')
    if AC not in unicodedata.normalize('NFD', plain):
        return token
    try:
        lat = ck.cyr2lat(plain)
        nuclei = ck.nuclei(lat)
    except Exception:
        return token
    if not nuclei:
        return token
    hits = LEX.get(lx.key(lat), [])
    if hits:
        source, _row = select_variant(hits, lat)
        idx, n = source_stress(source)
    else:
        idx, n = ck.stress_doc(plain)
    if idx is None or idx >= n or idx >= len(cyr_nuclei(plain)[1]):
        return strip_acute_token(token)
    _letters, nuclei_cyr, yo_nuclei = cyr_nuclei(plain)
    target = nuclei_cyr[idx]
    if idx in yo_nuclei:
        # stressed yo: typographic omission (Russian habit)
        return strip_acute_token(token)
    if yo_nuclei:
        # stressed non-yo in a yo-word: explicit acute, even on the penult
        show = True
    else:
        # baseline typographic rule: penult and monosyllables stay unmarked
        show = not (n == 1 or idx == n - 2)
    return set_acute_token(token, target, show)


def set_acute_token(token, target, show):
    """Rebuild a Cyrillic token with at most one acute, preserving ** boundaries."""
    out = []
    i, grapheme_index = 0, 0
    while i < len(token):
        if token.startswith('**', i):
            out.append('**')
            i += 2
            continue
        j = i + 1
        while j < len(token) and unicodedata.combining(token[j]):
            j += 1
        piece = token[i:j]
        piece = unicodedata.normalize('NFC',
                                      ''.join(ch for ch in unicodedata.normalize('NFD', piece)
                                              if ch != AC))
        if show and grapheme_index == target:
            piece = unicodedata.normalize('NFC', piece + AC)
        out.append(piece)
        grapheme_index += 1
        i = j
    return ''.join(out)


def strip_acute_token(token):
    return unicodedata.normalize('NFC', ''.join(ch for ch in unicodedata.normalize('NFD', token) if ch != AC))


def cyr_nuclei(token):
    """Return grapheme indices for syllable nuclei and those represented by ё."""
    plain = token.replace('**', '')
    letters = ck.split_letters(plain)
    nuclei, yo_nuclei = [], []
    prev_vowel = False
    for i, (base, marks) in enumerate(letters):
        b = base.lower()
        if b in 'аэеиоуяёюә':
            if b == 'и' and BREVE in marks:  # й is a glide, not a nucleus
                prev_vowel = False
                continue
            if b == 'у' and prev_vowel and AC not in marks:  # second element of a diphthong
                prev_vowel = False
                continue
            nuclei.append(i)
            if b == 'е' and DIA in marks:  # ё is decomposed as е + diaeresis in NFD
                yo_nuclei.append(len(nuclei) - 1)
            prev_vowel = True
        elif b == 'ѥ' or (b in 'ъь' and i + 1 < len(letters)
                            and letters[i + 1][0].lower() in 'рлмн'):
            # ѥ marks initial syllabic-resonant support; ъ/ь mark a syllabic
            # resonant only when followed by its Cyrillic sonorant letter.
            nuclei.append(i)
            prev_vowel = False
        elif b in 'ъь':
            prev_vowel = False
        else:
            prev_vowel = False
    return letters, nuclei, yo_nuclei


def stress_idx_for_cyr(plain):
    """Return the MIE stressed-nucleus index for a Cyrillic token."""
    try:
        lat = ck.cyr2lat(plain)
        hits = LEX.get(lx.key(lat), [])
        if hits:
            source, _row = select_variant(hits, lat)
            idx, n = source_stress(source)
            if idx is not None and 0 <= idx < n:
                return idx
    except Exception:
        pass
    idx, n = ck.stress_doc(plain)
    return idx


def is_mie_yo_token(plain):
    """True only for MIE Cyrillic forms, not Russian prose containing ё."""
    stripped = strip_acute_token(plain).lower()
    if stripped in PLAIN_MIE_YO:
        return True
    nfd = unicodedata.normalize('NFD', plain)
    for ch in nfd:
        if ch in (BREVE, MACRON, DOT) or ch in 'ѥә':
            return True
    letters = [ch for ch in nfd if not unicodedata.combining(ch)]
    if any(ch in 'ьъ' for ch in letters):
        return True
    return False


def normalize_yo_typographic_accent(m):
    """Keep exactly one typographic acute in MIE yo-words.

    The MIE accent is always one.  In Cyrillic, if that accent falls on ё,
    the acute may be omitted (Russian typographic habit).  If the accent does
    not fall on ё, the stressed vowel is shown with an explicit acute — even
    on the penult.  This is not a second accent and not yo-disamguation.
    """
    token = m.group(0)
    plain = token.replace('**', '')
    has_yo = any(base.lower() == 'е' and DIA in marks for base, marks in ck.split_letters(plain))
    if not has_yo or not is_mie_yo_token(plain):
        return token
    if plain.lower() == 'спэчё̄':  # intentionally quoted as an incorrect spelling example
        return token
    letters, nuclei, yo_nuclei = cyr_nuclei(token)
    if not nuclei:
        return token
    idx = stress_idx_for_cyr(plain)
    if idx is None or idx < 0 or idx >= len(nuclei):
        idx = len(nuclei) - 2 if len(nuclei) > 1 else 0
    if idx in yo_nuclei:
        return strip_acute_token(token)
    return set_acute_token(token, nuclei[idx], True)


INTRO = ('**Зачем эта запись.** MIE-sl — кириллическая орфография для русскоязычного пособия, '
         'а не попытка заставить русские правила чтения работать для MIE. Кириллица в разные эпохи и '
         'в разных странах служила письмом для языков с очень разной фонетикой; русское чтение здесь '
         'не предполагается. Знакомая графическая основа нужна прежде всего, чтобы читателю было легче '
         'увидеть устройство позднего индоевропейского: корни, окончания, чередования и связи с языками-наследниками.\n\n'
         'Основные фонологические различия MIE в этой записи сохранены; таблицы §1 и алгоритм §11 '
         'позволяют при желании восстановить точное чтение и исходную форму. Позиционные соответствия '
         'в §1.4–1.5 — приём кириллической передачи и узнавания, а не добавление к фонологии MIE '
         'славянских или романских звуковых изменений. §11 отдельно обозначает пределы обратимости '
         'для теоретически возможных, но не засвидетельствованных сочетаний. При чтении про себя '
         'допустимо произносить формы приблизительно или вовсе не озвучивать их, если это помогает '
         'следить за устройством материала; безошибочное чтение вслух не является условием работы с пособием. '
         'Сходство MIE-форм с русскими словами может служить мнемоникой, но само по себе не доказывает '
         'совпадения значения или этимологии.\n\n'
         '**Ударение в записи MIE-sl:** ударение в MIE всегда одно, но акут — типографский знак, который '
         'ставится не всегда. По правилу Grammar 3rd ed. акут обычно опускается на пенультиме и в '
         'односложных словах, где ударение понятно из контекста; в словарной форме без знака ударение '
         'подразумевается и может быть записано явно, если это удобно. Наличие **ё/ё̄** лишь немного '
         'меняет типографское правило: если ударение падает на **ё/ё̄**, знак может быть опущен даже вне '
         'пенультимы (по русской типографской привычке); если же ударение падает на другую гласную, она '
         'помечается явным акутом — даже если это пенультима. Это не второе ударение и не yo-дизамбигуация.\n\n')

ACCENT_SECTION = '''### 1.8. Система ударений
Ударение в MIE всегда одно. Знак ударения в MIE-sl — типографский знак, который ставится не всегда. По правилу Grammar 3rd ed. акут обычно опускается на пенультиме и в односложных словах, где ударение понятно из контекста; в словарной форме без знака ударение подразумевается и может быть записано явно, если это удобно.

Наличие ё/ё̄ лишь немного меняет это типографское правило. Если ударение падает на ё/ё̄, знак может быть опущен даже вне пенультимы (срабатывает русская типографская привычка). Если же ударение падает на другую гласную, она помечается явным акутом — даже если это пенультима. Это не второе ударение и не yo-дизамбигуация.

При подсчёте слогов учитываются шва и слоговые сонанты; дифтонг образует одно слоговое ядро. Если ударение не на пенультиме и не падает на ё, знак ставится над соответствующей гласной; у долгой гласной — над макроном, у дифтонга — над первым элементом; для слогового сонанта — над ъ/ь, а в начале слова — над протетическим ѥ. Примеры: пэ̄тэ̄р (*pətēr*, ударение на пенультиме, без знака), а́бэлос (*ábelos*, ударение не на пенультиме), видэ̄́ё̄ (*widējō*, ударение на пенультиме, но не на ё, поэтому явный акут стоит на э̄́).

В отдельно приводимых ударных суффиксах и окончаниях знак может сохраняться как обозначение морфемного ударения, даже если такая морфема дана изолированно: -мэ́, -ти́с.

'''

def apply(out):
    marker = '\n---\n\n## 1. Принципы транскрипции'
    if INTRO not in out and marker in out:
        out = out.replace(marker, '\n\n' + INTRO + '---\n\n## 1. Принципы транскрипции', 1)
    out = re.sub(r'(?<!\*)\*([A-Za-zÀ-ɏḀ-ỿə̀-ͯ]+)\*(?!\*)', fix_latin_italic, out)
    out = out.replace('*bhérō*', '*bherō*')
    tech_start = out.index('### 1.9. Техническое примечание')
    tech_end = out.index('\n---\n\n## 2.', tech_start)
    head = out[:tech_start]
    tail = out[tech_end:]
    head = CYR_TOK.sub(fix_cyr_token, head)
    tail = CYR_TOK.sub(fix_cyr_token, tail)
    head = CYR_TOK.sub(normalize_yo_typographic_accent, head)
    tail = CYR_TOK.sub(normalize_yo_typographic_accent, tail)
    out = head + out[tech_start:tech_end] + tail
    out = out.replace('э̄ = э + U+0304 + U+0301', 'э̄́ = э + U+0304 + U+0301')
    out, n = re.subn(r'### 1\.8\. Система ударений\n.*?(?=### 1\.9\.)', ACCENT_SECTION, out,
                     count=1, flags=re.S)
    if n != 1:
        raise ValueError(f'could not replace section 1.8: {n}')
    return out
