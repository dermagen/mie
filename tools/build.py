# -*- coding: utf-8 -*-
"""Сборка MIE-sl.md (редакция 2) из исходного файла и шаблонов."""
import re
import unicodedata
from translit import convert_old, ACUTE, MACRON, BREVE, DOT, LOG

ROOT = '/home/user'
src = open(ROOT + '/orig/MIE-sl.md', encoding='utf-8').read()

PH = {
    'CIRCLE': '\u25CC', 'MACRON': MACRON, 'BREVE': BREVE, 'DOT': DOT, 'ACUTE': ACUTE,
    'A-': 'а' + MACRON, 'E-': 'э' + MACRON, 'YE-': 'е' + MACRON, 'I-': 'и' + MACRON,
    'O-': 'о' + MACRON, 'U-': 'у' + MACRON, 'YA-': 'я' + MACRON, 'YO-': 'ё' + MACRON,
    'YU-': 'ю' + MACRON,
    'BH': 'б' + DOT, 'DH': 'д' + DOT, 'GH': 'г' + DOT, 'TH': 'т' + DOT, 'KH': 'к' + DOT,
    'ZHH': 'ж' + DOT,
    'K^': 'к' + BREVE, 'G^': 'г' + BREVE, 'GH^': 'г' + BREVE + DOT,
    'C^': 'ч' + BREVE, 'ZH^': 'ж' + BREVE, 'ZHH^': 'ж' + BREVE + DOT,
    'JE': '\u0465', 'JEC': '\u0464', 'SCHWA': '\u04D9', 'SCHWAC': '\u04D8',
}


def render_template(text):
    def mie(m):
        body = m.group(1)
        affix = body.startswith('~')
        if affix:
            body = body[1:]
        body = body.replace("'", ACUTE)
        res = convert_old(body, affix=affix)
        if '|' in res:
            stem, end = res.split('|', 1)
            res = stem + '**' + end.replace('|', '') + '**'
        return res
    text = re.sub(r'⟪([^⟫]+)⟫', mie, text)
    text = re.sub(r'\{([A-Z^\-]+)\}', lambda m: PH[m.group(1)], text)
    assert '⟪' not in text and '{' not in text, 'unrendered markup'
    return text


# ------------------------------------------------------------------ разделы 2–10
start = src.index('## 2. Имя существительное')
end = src.index('## 11. Обоснование бижективности')
body = src[start:end]

LETTERS = '\u0400-\u04FF\uA640-\uA69F\u0301'
TOK = re.compile('[%s]+(?:\\*\\*[%s]+)*' % (LETTERS, LETTERS))
BLACK = {'соответствует', 'эквивалент', 'имеет', 'Настоящее', 'прошедшее', 'Будущее',
         'Прошедшее', 'Словообразование', 'буквы', 'эсйэси', 'эсйо', 'поэт'}
EXTRA = {'эжс'}


def marker(w):
    l = w.lower().replace('**', '')
    return bool('\u0301' in l or re.search(r'.э', l)
                or re.search(r'(аа|ээ|оо|уу|ии|ее|яа|ёо|юу)', l)
                or re.search(r'бх|дх|гх|тх|кв|гв', l) or re.match(r'[ъь]', l) or '**' in w)


converted = []


def conv(m):
    w = m.group(0)
    if w in BLACK or w.strip(ACUTE) == '':
        return w
    if not (marker(w) or w in EXTRA):
        return w
    affix = m.start() > 0 and body[m.start() - 1] == '-'
    try:
        new = convert_old(w.replace('**', '|'), affix=affix).replace('|', '**')
    except ValueError:
        return w
    if new != w:
        converted.append((w, new))
    return new


body2 = TOK.sub(conv, body)


def patch(text, old, new, count=1):
    n = text.count(old)
    assert n == count, (n, old)
    return text.replace(old, new)


# --- раздел 2
voc = render_template("⟪въ'лкв|э⟫")
body2 = patch(body2, voc + ' *(о волк!)*', voc + ' *(о волк!; ст.-сл. вльче)*')
# вставляем примечание сразу после таблицы «волк»
anchor = '\n\n### ' + render_template("⟪гвэ'наа⟫") + ' (женщина)'
body2 = patch(body2, anchor, '\n\n' + render_template(
    "*Перед окончанием звательного падежа -э лабиовелярный палатализуется (см. 1.4): "
    "⟪въ'лквос⟫ — ⟪въ'лквэ⟫, как ст.-сл. влькъ — вльче.*") + anchor)
# дублированная форма в строке «юго́м» (Д.п. и Тв.п.)
old_yug = render_template("как у ⟪въ'лквос⟫: ⟪юг|о'сё⟫, ⟪юг|о'ой⟫, ⟪юг|о'ой⟫...")
new_yug = render_template("как у ⟪въ'лквос⟫: ⟪юг|о'сё⟫, ⟪юг|о'ой⟫, ⟪юг|о'о⟫...")
body2 = patch(body2, old_yug, new_yug)

# --- раздел 3
body2 = patch(body2, '*(kʷis, kʷid)*', '*(qis, qid)*')
old_q = render_template("⟪кво'сми⟫ *(ком, чём)*.")
body2 = patch(body2, old_q, old_q + render_template(
    " Чередование ⟪квис⟫ / ⟪кво'сё⟫ — по правилу 1.4 (ср. рус. *что* и *кто*)."))

# --- раздел 4: латиница MIE (j вместо y), без ларингалов
body2 = patch(body2, '*(es-ye/o-)*', '*(es-je/o-)*')
body2 = patch(body2, '*(s-yē-/s-ī-)*', '*(s-jē-/s-ī-)*')
body2 = patch(body2,
              "*(Здесь работает правило сжатия: *es-yo* → эсйо → " + render_template("⟪э'сёо⟫")
              + "; *es-ye-si* → эсйэси → э\u0301сеси.)*",
              render_template("*(Здесь работает правило сжатия: *es-jō* → эсй{O-} → ⟪э'сёо⟫; "
                              "*es-je-si* → эсйэси → ⟪э'сеси⟫.)*"))
body2 = patch(body2, '*Корень: ed- (h₁ed-); ', '*Корень: ed-; ')
body2 = patch(body2, '(корень *h₁em-*, ', '(корень *em-*, ')

# --- раздел 5: пример палатализации gj в сравнительной степени
old_cmp = render_template("⟪сэ'нёос⟫ *(старше; лат. senior)*.")
body2 = patch(body2, old_cmp, render_template(
    "⟪сэ'нёос⟫ *(старше; лат. senior)*, ⟪мэ'гйоос⟫ *(больше; лат. maior; gj → ж, см. 1.5)*."))

# --- раздел 8
t1 = '> *(Теперь я стою на земле. Вижу собак, которые несут дары.)*'
body2 = patch(body2, t1, t1 + '\n' + render_template(
    "> *Разбор:* ⟪цво'ньнс⟫ (*kwónṇs*): **кв** — сочетание *kw*; лабиовелярный *q* "
    "пишется одной буквой с бреве ({K^}), ср. ⟪но'квтис⟫ (*nóqtis*) в тексте 6."))
t2 = '> *(— Кто (вы двое) несёт дары? — Мы вдвоём несём дары земле.)*'
body2 = patch(body2, t2, t2 + '\n' + render_template(
    "> *Разбор:* ⟪Квис⟫ (*qis*): перед *i* лабиовелярный палатализуется ({C^}); "
    "ср. ⟪Квом⟫ (*qom*) в тексте 6, где перед *o* стоит {K^}. "
    "Односложные ⟪Квис⟫ и ⟪Вээ⟫ пишутся без знака ударения."))
body2 = patch(body2, '**Текст 5: Демонстрация буквы «е» (MIE *ye*)**',
              '**Текст 5: Демонстрация буквы «е» (MIE *je*)**')
old5 = render_template(
    "> *Разбор:* ⟪Де'еус⟫ (*Dyḗus*), ⟪трэ'ес⟫ (*tréyes*): **е** после согласной и после "
    "гласной одинаково означает *ye*.")
body2 = patch(body2, old5, render_template(
    "> *Разбор:* ⟪Де'еус⟫ (*Djḗus*), ⟪трэ'ес⟫ (*tréjes*): **е** после согласной и после "
    "гласной одинаково означает *je*, **{YE-}** — долгое *jē*. ⟪Де'еус⟫ — один слог "
    "(*ēu* — дифтонг), поэтому знак ударения не ставится."))
body2 = patch(body2, '**Текст 8: Йотированные кластеры**', '**Текст 8: Сочетания с j**')
old8 = ("> *Разбор:* " + render_template("⟪три'чос⟫") + " (*trítyos*), "
        + render_template("⟪гхо'щос⟫") + " (*ghóstyos*): **ч** заменяет *ty*, **щ** — *sty*.")
body2 = patch(body2, old8, render_template(
    "> *Разбор:* ⟪три'чос⟫ (*trítjos*), ⟪гхо'щос⟫ (*ghóstjos*): сочетания *tj, stj* пишутся "
    "как согласный + йотированная гласная. С *j* сливаются только заднеязычные "
    "и лабиовелярные: ⟪пи'сшос⟫ (*pískjos*) «рыбы», ⟪мэ'гйоос⟫ (*mégjōs*) «больше»."))

# --- раздел 9: латинские формы в орфографии MIE
for a, b in [('(*dhéǵhōm*)', '(*dhéghōm*)'), ('(*wóiḱos*)', '(*wóikos*)'),
             ('(*ḱwṓn*)', '(*kwṓn*)'), ('(*ǵénu*)', '(*génu*)'),
             ('(*ǵhéimā*)', '(*ghéimā*)'), ('(*méǵos*)', '(*mégos*)'),
             ('(*ḱléwō*)', '(*kléwō*)'), ('(*swéḱs*)', '(*swéks*)'),
             ('(*oḱtṓ*)', '(*oktṓ*)'), ('(*déḱṃ*)', '(*dékṃ*)'),
             ('(*wḷ́kʷos*)', '(*wḷ́qos*)'), ('(*ákʷā*)', '(*áqā*)'),
             ('(*nókʷtis*)', '(*nóqtis*)'), ('(*kʷṛsnós*)', '(*qṛsnós*)'),
             ('(*widḗyō*)', '(*widḗjō*)'), ('(*stā́yō*)', '(*stā́jō*)'),
             ('(*tréyes*)', '(*tréjes*)'), ('(*kʷétwores*)', '(*qétwores*)'),
             ('(*pénkʷe*)', '(*pénqe*)')]:
    body2 = patch(body2, a, b)

# ------------------------------------------------------------------ сборка
head = render_template(open(ROOT + '/tools/sec1.tpl.md', encoding='utf-8').read())
tail = render_template(open(ROOT + '/tools/sec11.tpl.md', encoding='utf-8').read())
out = head + body2 + tail
# Normalize to NFD so exact-string patches match combining-mark forms.
out = unicodedata.normalize('NFD', out)

# --- сверка по словарю MIE 3-го изд. (II.2): нормализация лексем и форм
lexical_pairs = [
    ('patḗr', 'pətēr'), ('dhugatḗr', 'dhugtēr'), ('ógnis', 'ecnis'),
    ('astḗr', 'stēr'), ('dhínos', 'dinos'), ('dhéghōm', 'dheghom'),
    ('qṛsnós', 'kr̥snos'), ('qéqlos', 'qeqlom'),
    ('ghabhḗjō', 'ghəbhējō'), ('dhédhēmi', 'dhídhēmi'),
    ('nūn', 'nū'), ('dwṓ', 'dwōu'), ('oktṓ', 'oktōu'),
    ('mégjōs', 'məgjos'), ('mégos', 'məgnos'), ('páuros', 'paulos'),
    ('sénos', 'senēks'), ('málos', 'dus'), ('ghéimā', 'ghjems'),
    ('gr̥nóm', 'grānóm'), ('pískjos', 'piskis'), ('léghjōs', 'éghjos'),
    ('kléwō', 'gheusō'), ('chermós', 'chormós'),
    ('qétwores', 'qetwóres'), ('kʷétwores', 'qetwóres'),
    ('wḷ́qos', 'wl̥qos'), ('egṓ', 'egō'),
]
for old, new in lexical_pairs:
    out = out.replace(old, new)

# Кириллические формы соответствуют именно выбранным словарным леммам.
cyr_pairs = [
    ('патэ̄́р', 'пәтэ̄р'), ('д̣угатэ̄́р', 'д̣угтэ̄р'),
    ('о́гнис', 'э́г̆нис'), ('астэ̄́р', 'стэ̄р'), ('д̣и́нос', 'ди́нос'),
    ('д̣э́г̣о̄м', 'д̣э́г̣ом'), ('к̆ърсно́с', 'кърснос'),
    ('ч̆э́к̆лос', 'ч̆э́к̆лом'), ('г̣аб̣э̄́ё̄', 'г̣әб̣э̄́ё̄'),
    ('д̣э́д̣э̄ми', 'д̣и́д̣э̄ми'), ('нӯн', 'нӯ'), ('Нӯн', 'Нӯ'),
    ('дво̄', 'дво̄у'), ('окто̄́', 'о́кто̄у'),
    ('мэ́жо̄с', 'мә́жос'), ('мэ́гос', 'мә́гнос'),
    ('па́урос', 'па́улос'), ('сэ́нос', 'сэ́нэ̄кс'), ('ма́лос', 'дус'),
    ('г̣э́йма̄', 'ж̣эмс'), ('гърно́м', 'гра̄но́м'),
    ('пи́счос', 'пи́скис'), ('лэ́ж̣о̄с', 'э́г̣жос'),
    ('клэ́во̄', 'г̣э́усо̄'), ('ч̆э́творэс', 'ч̆этво́рэс'),
    ('въ́лк̆ос', 'вълк̆ос'), ('эго̄́', 'эго̄'),
]
for old, new in cyr_pairs:
    out = out.replace(old, new)

# Лексиконные примеры для заднеязычных/лабиовелярных и словарных разделов.
out = out.replace('(*cénā*)', '(*cenā*)').replace('(*snóighʷos*)', '(*sneighs*)')
out = out.replace('сно́йг̣̆ос', 'снэйг̣с').replace('гвэ́на̄', 'ӂэна̄')
out = out.replace('квэ́творэс', 'ч̆этво́рэс')
out = out.replace('(*piskjos*)', '(*piskis*)')
out = out.replace('(*mégos*)', '(*məgnos*)')
out = out.replace('(*nūn*)', '(*nū*)')
out = out.replace('*ləkjō* → ләчо̄́', '*ləkjṓ* → ләчо̄́')
out = out.replace('(*akjēs*)', '(*ákjēs*)')
out = out.replace('(*cénā*)', '(*cenā*)')
out = out.replace('(*mégjōs*)', '(*məgjos*)')
out = out.replace('(*léghjōs*)', '(*éghjos*)')
out = out.replace('(*snóighʷos*)', '(*sneighs*)')
out = out.replace('ӂэ́на̄ «женщина»', 'ӂэна̄ «женщина»')
out = out.replace('ӂэ́на̄с', 'ӂэна̄с')
out = out.replace('ӂ̣эрмо́с', 'ӂ̣эрмо́с')
out = out.replace('(*chermós*)', '(*chormós*)')
out = out.replace('г̆рӣ́ва̄ «грива»', 'г̆ос «корова»')
out = out.replace('(*grīwā*)', '(*cows*)')
out = out.replace('пи́скис (*piskis*) «рыбы»', 'пи́скис (*piskis*) «рыба»')
out = out.replace('мә́жос (*məgjos*) «больше»', 'мә́жос (*məgjos*) «большой»')
out = out.replace('гърно́м', 'гра̄но́м').replace('гърна́', 'гра̄на́').replace('Гърно́м', 'Гра̄но́м')
out = out.replace('астэ́рэс', 'стэрэс').replace('астэ́р**э**', 'стэр**э**')
out = out.replace('ста̄́ё̄ (*stā́jō*) — стоять', 'си́ста̄ми (*sístāmi*) — стоять')
out = out.replace('(*stā́jō*)', '(*sístāmi*)')
out = out.replace('ста̄́ё̄', 'си́ста̄ми')
out = out.replace('сно́йг̣̆ос', 'снэйг̣с')
out = out.replace('ӂӣво́с', 'ӂӣво́с')
# Окончательная правка примеров и лемм с учётом столбца II.2.
out = out.replace('**ṛ** = **ър** (гра̄но́м «зерно»', '**ṛ** = **ър** (кърди́ «сердце»')
out = out.replace('но̄́мьн «имя»', 'но̄мьн «имя»')
out = out.replace('(*nōmn̥*)', '(*nōmṇ*)')
out = out.replace('во́дър (*wódṛ*)', 'водър (*wodr̥*)')
out = out.replace('мърти́с (*mṛtís*)', 'мъртис (*mr̥tis*)')
out = out.replace('ж̣эмс «зима»', 'г̣э́усо̄ «слышу»')
out = out.replace('къмто́м «сто», дэ́към «десять», гно̄́ско̄ «узнаю», гэ́ну «колено», г̣э́усо̄ «слышу»',
                  'кэ́ром (*kerom*) «волос», гэ́ну (*genu*) «колено», г̣э́усо̄ (*ghéusō*) «слышу»')
out = out.replace('перед передними гласными (*qetwóres* → *четыре*, *cénā* → *жена*)',
                  'перед передними гласными (*qetwóres* → *ч̆этво́рэс*, *cenā* → *ӂэна̄*)')
out = out.replace('*   перед *e, ē, i, ī*: ч̆ис «кто» (лат. *quis*), ч̆этво́рэс «четыре», ӂэ́на̄ «женщина» (ст.-сл. *жена*), ӂӣво́с «живой» (ст.-сл. *живъ*), ӂ̣эрмо́с «горячий» (рус. *жар*)',
                  '*   перед *e, ē, i, ī*: ч̆ис (*qis*) «кто», ч̆этво́рэс (*qetwóres*) «четыре», ӂэна̄ (*cenā*) «женщина», ӂӣво́с (*cīwós*) «живой», ӂ̣э́ро̄ (*chérō*) «тёплый»')
out = out.replace('*   перед *a, o, u*, перед согласными и в конце слова: к̆од «которое», а́к̆а̄ «вода», но́к̆тис «ночь», г̆ос «корова», снэйг̣с «снег» (ст.-сл. *снѣгъ*)',
                  '*   перед *a, o, u*, перед согласными и в конце слова: к̆од (*qod*) «которое», а́к̆а̄ (*aqā*) «вода», но́к̆тис (*noqtis*) «ночь», г̆овс (*cows*) «корова», г̣̆ормо́с (*chormós*) «тёплый')
out = out.replace('(*Djḗus*)', '(*Djēus*)').replace('(*tréjes*)', '(*trejes*)')
out = out.replace('(*dṓnom*)', '(*dṓnom*)')
out = out.replace('(*aqā*)', '(*áqā*)').replace('(*ecnis*)', '(*écnis*)')
out = out.replace('(*dinos*)', '(*dínos*)').replace('(*məgnos*)', '(*mə́gnos*)')
out = out.replace('(*paulos*)', '(*páulos*)').replace('(*senēks*)', '(*sénēks*)')
out = out.replace('(*gheusō*)', '(*ghéusō*)').replace('(*trejes*)', '(*tréjes*)')
out = out.replace('(*oktōu*)', '(*óktōu*)').replace('(*dekm̥*)', '(*dékṃ*)')
out = out.replace('(*kerom*)', '(*kérom*)').replace('(*genu*)', '(*génu*)')
out = out.replace('(*qetwóres* → *четыре*, *cenā* → *жена*)', '(*qetwóres* → ч̆этво́рэс, *cenā* → ӂэна̄)')
out = out.replace('Других случаев палатализации нет. Простые *k, g, gh* перед передними гласными **не** меняются (г̣э́усо̄ «слышу», гэ́ну «колено», г̣э́усо̄ «слышу»), а сочетания других согласных с *j* (*tj, stj, dj, lj, nj, sj* …) пишутся как согласный + йотированная гласная: три́тёс «третий», г̣о́стёс «гостя», а́лёс «другой».',
                  'Других случаев палатализации нет. Простые *k, g, gh* перед передними гласными **не** меняются (кэ́ром (*kérom*) «волос», гэ́ну (*génu*) «колено», г̣э́усо̄ (*ghéusō*) «слышу»), а сочетания других согласных с *j* (*tj, stj, dj, lj, nj, sj* …) пишутся как согласный + йотированная гласная: три́тёс (*trítjos*) «третий», стру́тёс (*strútjos*) «предок», а́лтёс (*áltjos*) «взрослый».')
out = out.replace('а́лёс «другой»', 'а́лтёс «взрослый»')
out = out.replace('(**не** меняются (кэ́ром (*kérom*) «волос», гэ́ну (*génu*) «колено», г̣э́усо̄ (*ghéusō*) «слышу»)', '(**не** меняются (кэ́ром (*kérom*) «волос», гэ́ну (*génu*) «колено», г̣э́усо̄ (*ghéusō*) «слышу»')
out = out.replace('Со до̄́на эн до́мом э́б̣эрэт', 'Сос до̄́на эн до́мом э́б̣эрэт')
out = out.replace('> **Три́тёс б̣ра̄́тэ̄р г̣о́стёс до́мом видэ̄́ети.**', '> **Три́тёс г̣о́стипотс до́мом видэ̄́ети.**')
out = out.replace('*(Третий брат видит дом гостя.)*', '*(Третий гость видит дом.)*')
out = out.replace('г̣о́стёс (*ghóstjos*)', 'г̣о́стипотс (*ghóstipots*)')
out = out.replace('Со до̄́на', 'Сос до̄́на')

out = out.replace('кво̄н (*kwṓn*) — собака (род. куно́с)', 'кво̄н (*kwōn*) — собака (род. квнос)')
out = out.replace('пәтэ̄р (*pətēr*)', 'пәтэ̄р (*pətēr*)')
out = out.replace('а́к̆а̄ (*áqā*)', 'а́к̆а̄ (*aqā*)')
out = out.replace('mṛtís', 'mr̥tis')
out = out.replace('*cénā*', '*cenā*')
out = out.replace('(*cénā*)', '(*cenā*)')
out = out.replace('(*séptṃ*)', '(*septm̥*)').replace('(*néwṇ*)', '(*newn̥*)').replace('(*dékṃ*)', '(*dekm̥*)')
out = out.replace('(*swéks*)', '(*sweks*)')
out = out.replace('сэ́птъм', 'сэптъм').replace('нэ́вьн', 'нэвьн').replace('свэкс', 'свэкс')
out = out.replace('кърди́ «сердце»', 'кърди́ (*kr̥dí*) «сердце»')
out = out.replace('В примерах ударение сверено со словарём MIE 3-го издания; если словарная форма дана без акцента, в кириллической форме знак также не добавляется.',
                  'При сверке ударения ориентир — словарь MIE 3-го издания и правило его автора: в примерах с начальным слоговым сонантом и швой ударение показано явно; остальные расхождения перечислены в отчёте.')
out = out.replace('(*qetwóres* → *четыре*, *cénā* → *жена*)', '(*qetwóres* → ч̆этво́рэс, *cenā* → ӂэна̄)')
out = out.replace('(*qetwóres* → *четыре*, *cenā* → *жена*)', '(*qetwóres* → ч̆этво́рэс, *cenā* → ӂэна̄)')
out = out.replace('(*séptṃ*)', '(*septm̥*)').replace('(*dékṃ*)', '(*dekm̥*)')
out = out.replace('(*déḱṃ*)', '(*dekm̥*)')
out = out.replace('(*sweks*)', '(*sweks*)')
out = out.replace('Тӯ глу́тром патрэ́й ди́до̄си, ар тод глу́тром мэ́га глэ́вэти.',
                  'Тӯ глу́тром патрэ́й ди́до̄си, ар тод глу́тром глэ́вэти.')
out = out.replace('мэ́г**о̄**', 'мә́гн**о̄**')
out = out.replace('wḷ́qos* > *vьlkъ* > волк', 'w > праслав. *vьlkъ* > волк')
out = out.replace('(_MIE *cénā*_)', '(_MIE *cenā*_)')
# Accents are normalized by accent_policy.py after all lexical rewrites. Do not
# synthesize default or penultimate accents in this build script.

# Final cleanup of lexical examples before the penult-omission policy.
for old, new in [('mə́gjos', 'məgjós'), ('mə́gnos', 'məgnós')]:
    out = out.replace(old, new)
out = out.replace('Въ́лк̆ос', 'Вълк̆о́с').replace('въ́лк̆ос', 'вълк̆о́с')
out = out.replace('въ́лк̆о-', 'вълк̆о́-')
out = out.replace('патрэ́й', 'пәтрэ́й').replace('патър', 'пәтър')
out = out.replace('па́ур**о̄с**', 'па́ул**о̄с**')
out = out.replace('Так же чередуются согласные в русских сравнительных степенях: *дорогой — дороже, лёгкий — легче*; ср. мәгно́с «большой» — мәжо́с (*məgjós*; [gj] → ж).',
                  'Например, словарное *məgjós* (мәжо́с) содержит сочетание *gj*, которое в кириллической передаче обозначается буквой ж.')
out = out.replace('Сравнительная степень: -ё̄с (м., ж.), -ёс (ср.) — к корню: сэ́нё̄с *(старше; лат. senior)*, мәжо́с *(больше; лат. maior; gj → ж, см. 1.5)*. Превосходная: -истос — нэ́вистос *(новейший)*. Предмет сравнения — в отложительном падеже.',
                  'Сравнительная степень образуется суффиксом *-jōs*; словарный пример — *meiwijṓs* «меньше» (мэйвиё̄с). Превосходная степень образуется суффиксом *-istos*: нэ́вистос «новейший». Предмет сравнения — в отложительном падеже.')

out = unicodedata.normalize('NFC', out)
from accent_policy import apply as apply_accent_policy
out = apply_accent_policy(out)
open(ROOT + '/MIE-sl.md', 'w', encoding='utf-8').write(out)

print('converted tokens:', len(converted))
print('stress removed:', sorted(set(LOG)))
