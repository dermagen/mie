# -*- coding: utf-8 -*-
"""
Convert MIE-lat (Standard Indo-European notation) to IPA.
Approximate phonetic transcription based on standard MIE phonology.
"""
import sys

ACUTE = '\u0301'
MACRON = '\u0304'
BREVE = '\u0306'
DOT_BELOW = '\u0323'
UNDERRING = '\u0325'

def convert_to_ipa(word, stress_idx=None):
    """Convert a MIE-lat word to IPA."""
    out = []
    i = 0
    n = len(word)
    while i < n:
        c = word[i]
        if stress_idx is not None and i == stress_idx:
            out.append('ˈ')
        # Skip combining acute (stress mark) - we'll handle stress separately if needed
        if c == ACUTE:
            i += 1
            continue
        # Skip combining macron (length is already encoded in the vowel character)
        if c == MACRON:
            i += 1
            continue
        # Skip combining breve
        if c == BREVE:
            i += 1
            continue
        # Skip combining dot below (aspiration is already encoded in digraphs)
        if c == DOT_BELOW:
            i += 1
            continue
        # Skip combining underring (syllabic resonant is handled by the base letter + ring)
        if c == UNDERRING:
            i += 1
            continue

        # Handle digraphs first
        if i+1 < n:
            pair = word[i:i+2]
            if pair in ('bh', 'dh', 'gh', 'th', 'kh'):
                # Aspirated voiced/voiceless stops
                mapping = {'bh': 'bʰ', 'dh': 'dʰ', 'gh': 'ɡʰ', 'th': 'tʰ', 'kh': 'kʰ'}
                out.append(mapping[pair])
                i += 2
                continue
            if pair == 'ch':
                # Labiovelar aspirated: [ɡʷʰ]
                out.append('ɡʷʰ')
                i += 2
                continue
            if pair == 'sh':
                out.append('ʃ')
                i += 2
                continue
            if pair == 'kh':
                out.append('kʰ')
                i += 2
                continue

        # Handle single consonants
        if c in 'ptk':
            out.append(c)
            i += 1
            continue
        if c in 'bdg':
            out.append(c if c != 'g' else 'ɡ')
            i += 1
            continue
        if c in 'sz':
            out.append(c)
            i += 1
            continue
        if c in 'mnrl':
            # Check for syllabic resonant (followed by underring)
            if i+1 < n and word[i+1] == UNDERRING:
                # Syllabic resonant
                mapping = {'r': 'r̩', 'l': 'l̩', 'm': 'm̩', 'n': 'n̩'}
                out.append(mapping[c])
                i += 2
                continue
            out.append(c)
            i += 1
            continue
        # Precomposed syllabic resonants
        if c in 'ṛḷṃṇ':
            mapping = {'ṛ': 'r̩', 'ḷ': 'l̩', 'ṃ': 'm̩', 'ṇ': 'n̩'}
            out.append(mapping[c])
            i += 1
            continue
        if c == 'w':
            out.append('w')
            i += 1
            continue
        if c == 'j':
            out.append('j')
            i += 1
            continue
        if c == 'h':
            out.append('h')
            i += 1
            continue
        if c == 'x':
            out.append('ks')
            i += 1
            continue
        if c == 'q':
            out.append('kʷ')
            i += 1
            continue
        if c == 'c':
            out.append('ɡʷ')
            i += 1
            continue

        # Handle laryngeals
        if c == 'H' and i+1 < n and word[i+1] in '123':
            num = word[i+1]
            if num == '1':
                out.append('h')
            elif num == '2':
                out.append('ɦ')
            elif num == '3':
                out.append('ɣ')
            i += 2
            continue

        # Handle vowels
        if c in 'aeiou':
            out.append(c)
            i += 1
            continue
        if c in 'āēīōū':
            mapping = {'ā': 'aː', 'ē': 'eː', 'ī': 'iː', 'ō': 'oː', 'ū': 'uː'}
            out.append(mapping[c])
            i += 1
            continue
        if c == 'ə':
            out.append('ə')
            i += 1
            continue
        if c in 'áéíóú':
            # Precomposed acute vowels
            base = c.replace('á','a').replace('é','e').replace('í','i').replace('ó','o').replace('ú','u')
            out.append(base)
            i += 1
            continue
        if c in 'ḗṓ':
            if c == 'ḗ':
                out.append('eː')
            else:
                out.append('oː')
            i += 1
            continue

        # Handle ṃ (syllabic m with dot below) - already handled? ṃ is a single char U+1E43
        if c == 'ṃ':
            out.append('m̩')
            i += 1
            continue

        # Handle spaces and punctuation
        if c == ' ':
            out.append(' ')
            i += 1
            continue
        if c in '()-/,!?':
            # Skip punctuation or keep as space? We'll skip
            i += 1
            continue

        # Unknown character - keep as is
        out.append(c)
        i += 1

    return ''.join(out)

if __name__ == '__main__':
    # Test
    tests = [
        ('pətēr', 'pəteːr'),
        ('bhrātēr', 'bʰraːteːr'),
        ('widējō', 'wideːjoː'),
        ('cenā', 'ɡʷenaː'),
        ('wl̥qos', 'wl̩kʷos'),
        ('aqā', 'akʷaː'),
        ('leukós', 'leukos'),
        ('noqtis', 'nokʷtis'),
        ('oktōu', 'okoːu'),
        ('əgjō', 'əɡjoː'),
        ('dhugtēr', 'dʰuɡteːr'),
        ('H2euH2o-', 'ɦeuɦo-'),
        ('kwonn̥s', 'kwon̩s'),
        ('newn̥', 'newn̩'),
        ('dekṃ', 'dekm̩'),
        ('septṃ', 'septm̩'),
    ]
    for inp, expected in tests:
        got = convert_to_ipa(inp)
        if got != expected:
            print(f'MISMATCH: {inp!r} -> {got!r} (expected {expected!r})')
        else:
            print(f'OK: {inp!r} -> {got!r}')
