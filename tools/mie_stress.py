# -*- coding: utf-8 -*-
"""
Determine stress position in a MIE-lat word according to PIE rules:
- Stress on the penultimate syllable if it is long (long vowel or diphthong).
- Otherwise stress on the antepenultimate syllable.
- For monosyllabic words, stress on the only syllable.
- For two-syllable words, stress on the penultimate (first syllable).

Returns the index of the stressed character (vowel or syllabic resonant).
"""
import sys

ACUTE = '\u0301'
MACRON = '\u0304'
BREVE = '\u0306'
DOT_BELOW = '\u0323'
UNDERRING = '\u0325'

# Vowels (short and long)
SHORT_VOWELS = set('aeiouə')
LONG_VOWELS = set('āēīōū')
# Precomposed acute vowels (short)
ACUTE_VOWELS = set('áéíóú')
# Precomposed long vowels with acute
LONG_ACUTE_VOWELS = set('ḗṓ')

# Syllabic resonants (combining underring)
SYL_RES = {'r', 'l', 'm', 'n'}  # followed by UNDERRING
# Precomposed syllabic resonants
PRECOMP_SYL_RES = set('ṛḷṃṇ')

def is_vowel(c):
    return c in SHORT_VOWELS or c in LONG_VOWELS or c in ACUTE_VOWELS or c in LONG_ACUTE_VOWELS or c == 'ə'

def is_syllabic_resonant(word, i):
    c = word[i]
    if c in PRECOMP_SYL_RES:
        return True
    if c in SYL_RES and i+1 < len(word) and word[i+1] == UNDERRING:
        return True
    return False

def is_long_nucleus(word, nucleus_idx, nucleus_char):
    """Check if the nucleus (vowel or syllabic resonant) is long.
    Long vowels: ā, ē, ī, ō, ū, ḗ, ṓ.
    Diphthongs: two vowels in sequence.
    Syllabic resonants are always short? In PIE, syllabic resonants are short.
    """
    if nucleus_char in LONG_VOWELS or nucleus_char in LONG_ACUTE_VOWELS:
        return True
    # Check for diphthong: next character is a vowel
    if nucleus_idx + 1 < len(word):
        next_c = word[nucleus_idx + 1]
        # But need to skip combining diacritics? For now, just check if next is vowel
        if is_vowel(next_c):
            # Also check if it's a long vowel? Diphthongs are long regardless.
            return True
    return False

def find_nuclei(word):
    """Find all syllable nuclei (vowels and syllabic resonants).
    Returns list of (index, char) for each nucleus.
    """
    nuclei = []
    i = 0
    n = len(word)
    while i < n:
        c = word[i]
        # Skip combining diacritics
        if c in (ACUTE, MACRON, BREVE, DOT_BELOW, UNDERRING):
            i += 1
            continue
        if is_vowel(c):
            nuclei.append((i, c))
            # Check for diphthong: if next char (after skipping diacritics) is also a vowel, skip it
            j = i + 1
            while j < n and word[j] in (ACUTE, MACRON, BREVE, DOT_BELOW, UNDERRING):
                j += 1
            if j < n and is_vowel(word[j]):
                # Diphthong: skip the second vowel
                i = j + 1
                continue
            i += 1
            continue
        if is_syllabic_resonant(word, i):
            nuclei.append((i, c))
            if c in SYL_RES:
                i += 2  # skip the underring
            else:
                i += 1
            continue
        i += 1
    return nuclei

def determine_stress_index(word):
    """Return the index of the stressed character in the word."""
    nuclei = find_nuclei(word)
    if not nuclei:
        return 0
    if len(nuclei) == 1:
        return nuclei[0][0]
    if len(nuclei) == 2:
        # Stress on penultimate (first syllable)
        return nuclei[0][0]
    # >= 3 syllables
    # Check penultimate nucleus
    penult_idx = len(nuclei) - 2
    penult_char = nuclei[penult_idx][1]
    penult_word_idx = nuclei[penult_idx][0]
    if is_long_nucleus(word, penult_word_idx, penult_char):
        # Stress on penultimate
        return penult_word_idx
    else:
        # Stress on antepenultimate
        antepenult_idx = len(nuclei) - 3
        return nuclei[antepenult_idx][0]

def get_penult_index(word):
    """Return the index of the penultimate nucleus (by MIE typographic convention).
    When no acute is written in the CSV, the accent is understood to be on the
    penult (or the only syllable for monosyllables).
    """
    nuclei = find_nuclei(word)
    if not nuclei:
        return 0
    if len(nuclei) == 1:
        return nuclei[0][0]
    # Penult = second-to-last nucleus
    return nuclei[-2][0]

if __name__ == '__main__':
    tests = [
        ('pətēr', 1),  # stress on pə (penultimate)
        ('widējō', 3),  # stress on dē (penultimate, long)
        ('ábelos', 0),  # stress on á (antepenultimate)
        ('bhrātēr', 1),  # stress on rā? Actually bhrātēr: bhrā.tēr, penultimate is tēr? Wait: bhrātēr has syllables: bhrā, tēr. Penultimate is bhrā (long). So stress on bhrā. Index 1? Actually bhrā is at index 2? Let's check.
        ('aqā', 0),  # monosyllabic? aqā: a, qā? Actually aqā is two syllables? a.qā. Penultimate is a (short). So stress on antepenultimate? But there are only two syllables. So stress on penultimate (a). Index 0.
        ('cenā', 0),  # cenā: ce.nā. Penultimate is ce (short). Two syllables -> stress on penultimate (ce). Index 0.
        ('leukós', 0),  # leukós: leukós. Syllables: leuk, os? Actually leukós: l-euk-ós? The diphthong eu is one syllable. So syllables: leuk, os? Wait, leukós has eu (diphthong) and o. So syllables: leu-kós? Actually, leukós: l-euk-ós. The nucleus is eu (diphthong) at index 1-2, and o at index 4. So two syllables. Stress on penultimate (eu). Index 1.
        ('oktōu', 0),  # oktōu: o, ktōu? Actually oktōu: o-ktōu. The diphthong ōu is one syllable. So two syllables: o, ktōu. Penultimate is o (short). Stress on penultimate (o). Index 0.
        ('wḷqos', 0),  # wḷqos: wḷ, qos. Penultimate is wḷ (syllabic resonant, short). Two syllables -> stress on penultimate (wḷ). Index 0.
        ('wodr̥', 0),  # wodr̥: wo, dr̥. Penultimate is wo (short). Two syllables -> stress on penultimate (wo). Index 0? Actually wo is at index 1.
    ]
    for word, expected in tests:
        idx = get_stress_mark_index(word)
        print(f'{word!r} -> stress at index {idx} (expected {expected})')

def add_acute_to_mie_lat(word, stress_idx):
    """Insert acute at stress_idx in the MIE-lat word.
    Returns a new string with the acute placed.
    """
    if stress_idx is None or stress_idx >= len(word):
        return word
    out = list(word)
    c = word[stress_idx]
    if c in 'āēīōū':
        # Long vowel: insert acute after the vowel (macron is part of the char)
        out.insert(stress_idx + 1, ACUTE)
    elif c in 'aeiouə':
        out.insert(stress_idx + 1, ACUTE)
    elif c in 'ḗṓ':
        out.insert(stress_idx + 1, ACUTE)
    elif c in 'ṛḷṃṇ':
        out.insert(stress_idx + 1, ACUTE)
    elif c in 'rlmn':
        # Syllabic resonant with combining underring
        if stress_idx + 1 < len(word) and word[stress_idx + 1] == UNDERRING:
            out.insert(stress_idx + 2, ACUTE)
        else:
            out.insert(stress_idx + 1, ACUTE)
    elif c in 'áéíóú':
        # Already acute? Do nothing.
        pass
    else:
        # Diphthong or other: insert after the first vowel
        out.insert(stress_idx + 1, ACUTE)
    return ''.join(out)
