#!/usr/bin/env python3
"""Потоковый преобразователь рабочей записи курса в черновую орфографию MIE-sl.
Исходные ударения сохранены явно, без автоматического добавления. { } — жирный шрифт.
"""
import json, re, sys, unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]  # src4/ -> корень репозитория
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'lexicon'/'course_audit')]
import working_to_miesl, translit
from working_to_miesl import parse
from explicit_stress_renderer import to_new

# Учебные буквы ҫ, з, з̣ (v3): заглавные K, G, Gh рабочей записи больше не сливаются с k, g, gh.
# Какие корни их получают, решает колонка «корень ҫз» в dict.txt (build.pl проверяет тексты).
# Перед j действует основное правило: ч, ж, ж̣.
working_to_miesl.C[:] = [(a, a if a in ('K', 'G', 'Gh') else b) for a, b in working_to_miesl.C]
translit.PLAIN.update({'K': 'ҫ', 'G': 'з'})
translit.ASP['Gh'] = 'з' + translit.DOT
translit.PAL_Y.update({'K': 'ч', 'G': 'ж', 'Gh': 'ж' + translit.DOT})

# v4: между согласной и йотированной гласной пишется разделительный ъ, как в «объявление»:
# aljos -> алъёс, kapjō -> капъё̄. После гласной, в начале слова и в отдельно записанном
# суффиксе (-ё̄) его нет; после ч, ж, ж̣ гласная и так нейотированная. Этот флаг читает и
# tools/perl-port/python3. На границе выделения ъ относится к окончанию: ка́п<b>ъё̄</b>.
HARD_SIGN_BEFORE_IOT = True
IOT=re.compile(r'([бвгдзҫклмнпрстфх][\u0300-\u036f]*)(\|*)(?=[еёюя])')

# Разделители остаются вне слов; буквальные знаки пунктуации сохраняются.
WORD=re.compile(r"[A-Za-zə'{}^~]+")
def word(s, suffix=False):
    toks,cap,notes=parse(s, preserve_boundaries=True)
    text=to_new(toks,affix=True,src=s)
    if suffix:
        # После дефиса стоит окончание или суффикс, а не начало слова: -ъм, -ьнс, а не -ѥм.
        text=re.sub(r'^(\|*)ѥ(\|*)(.)',lambda m:m.group(1)+('ь' if m.group(3)=='н' else 'ъ')+m.group(2)+m.group(3),text)
    if HARD_SIGN_BEFORE_IOT:text=IOT.sub(r'\1\2ъ',text)
    if cap and text:
        # Перед заглавной могут быть открывающие маркеры выделения.
        i=next((i for i,c in enumerate(text) if c!='|'),None)
        if i is not None:text=text[:i]+text[i].upper()+text[i+1:]
    marks=['<b>' if c=='{' else '</b>' for c in s if c in '{}']
    if text.count('|') != len(marks):raise ValueError(f'границы выделения потеряны: {s!r}')
    for mark in marks:text=text.replace('|',mark,1)
    return unicodedata.normalize('NFC',text)
def convert(s):
    return WORD.sub(lambda m:word(m.group(),suffix=m.start()>0 and s[m.start()-1]=='-'),s)

if __name__=='__main__':
    for line in sys.stdin:
        try: print(json.dumps({'ok':convert(json.loads(line))},ensure_ascii=True),flush=True)
        except Exception as exc: print(json.dumps({'error':str(exc)},ensure_ascii=True),flush=True)
