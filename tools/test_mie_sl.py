import sys, unicodedata
sys.path.insert(0,'/home/user/tools')
import accent_policy as ap
import check_lexicon as ck

MACRON = '\u0304'
ACUTE = '\u0301'
BREVE = '\u0306'
DOT = '\u0323'

def find_penult_index(form):
    # count syllables: vowels and syllabic resonants (r̥, l̥, m̥, n̥)
    # also handle digraphs? Just simple: vowels are a e i o u ə and their long forms, and syllabic resonants.
    vowels = set('aeiouə')
    i = 0
    n = len(form)
    indices = []
    while i < n:
        c = form[i]
        # check syllabic resonants
        if c in 'rlmn' and i+1 < n and form[i+1] == '\u0325':  # combining underring
            indices.append(i)
            i += 2
            continue
        if c in vowels:
            indices.append(i)
            i += 1
            continue
        # check long vowels: they are single chars with macron
        if c in 'āēīōū':
            indices.append(i)
            i += 1
            continue
        i += 1
    if len(indices) < 2:
        return indices[0] if indices else 0
    return indices[-2]

def stressed_index_from_accented(accented):
    # find the acute character and return index of the char before it
    n = len(accented)
    for i, ch in enumerate(accented):
        if ch == ACUTE:
            return i-1
    return None

def mie_lat_to_sl(form, accented=None):
    # determine stressed index
    if accented and ACUTE in accented:
        sidx = stressed_index_from_accented(accented)
    else:
        sidx = find_penult_index(form)
    out = []
    i = 0
    n = len(form)
    is_initial = True
    while i < n:
        c = form[i]
        # handle H1, H2, H3
        if c == 'H' and i+1 < n and form[i+1] in '123':
            out.append(form[i:i+2])
            i += 2
            continue
        # handle syllabic resonants
        if c in 'rlmn' and i+1 < n and form[i+1] == '\u0325':
            if is_initial:
                out.append('ѥ' + {'r':'р','l':'л','m':'м','n':'н'}[c])
            else:
                prefix = {'r':'ъ','l':'ъ','m':'ъ','n':'ь'}[c]
                out.append(prefix + {'r':'р','l':'л','m':'м','n':'н'}[c])
            if i == sidx:
                out.append(ACUTE)
            i += 2
            is_initial = False
            continue
        # handle iotation
        if c == 'j' and i+1 < n:
            v = form[i+1]
            if v in 'aeiou':
                # iotated vowel
                if v == 'a': cy = 'я'
                elif v == 'e': cy = 'е'
                elif v == 'o': cy = 'ё'
                elif v == 'u': cy = 'ю'
                elif v == 'i': cy = 'йи'  # not common
                # check long
                if i+2 < n and form[i+2] == v:  # long vowel (doubled)
                    cy += MACRON
                    if i+3 < n and form[i+3] == ACUTE:
                        pass
                    i += 4
                else:
                    # check long vowel with macron
                    if i+2 < n and form[i+2] in 'āēīōū':
                        cy += MACRON
                        i += 3
                    else:
                        i += 2
                if i == sidx+1:  # stress on the vowel
                    out.append(cy + ACUTE)
                else:
                    out.append(cy)
                is_initial = False
                continue
            else:
                out.append('й')
                i += 1
                is_initial = False
                continue
        # handle vowels
        if c in 'aeiou':
            cy = {'a':'а','e':'э','i':'и','o':'о','u':'у','ə':'ә'}[c]
            # check long vowel: next char is same or macron? In standard notation, long vowels are separate chars with macron.
            if i+1 < n and form[i+1] in 'āēīōū':
                # actually the vowel itself might be long? No, in standard notation, long vowels are written with macron on the vowel itself. e.g., ā. So c would be 'ā'. But here c is 'a', so next char might be macron? Actually the string might have 'a' then macron? Let's check. In II.2 CSV, long vowels are written as single characters with macron, e.g., 'ā'. So c will be 'ā' if long. So we don't need to check next char. Just map c.
                pass
            # map long vowels
            if c in 'āēīōū':
                base = {'ā':'а','ē':'э','ī':'и','ō':'о','ū':'у'}[c]
                cy = base + MACRON
                i += 1
            else:
                i += 1
            if i-1 == sidx:
                out.append(cy + ACUTE)
            else:
                out.append(cy)
            is_initial = False
            continue
        # handle consonants
        if c in 'ptkbdgsm nrlfw h':  # wait, need to handle digraphs
            # check digraphs
            if i+1 < n:
                pair = form[i:i+2]
                if pair in ('ch','th','bh','dh','gh','kh'):
                    # aspirated or labiovelar
                    if pair in ('bh','dh','gh','th','kh'):
                        base = {'b':'б','d':'д','g':'г','t':'т','k':'к'}[pair[0]]
                        cy = base + DOT
                        i += 2
                        if i-2 == sidx:
                            out.append(cy + ACUTE)
                        else:
                            out.append(cy)
                        continue
                    if pair == 'ch':
                        # labiovelar aspirated
                        # check next vowel for palatalization
                        j = i+2
                        while j < n and form[j] in ' ':
                            j += 1
                        next_v = form[j] if j < n else ''
                        if next_v in 'eēiī':
                            cy = 'ӂ̣'
                        else:
                            cy = 'г̣̆'
                        i += 2
                        if i-2 == sidx:
                            out.append(cy + ACUTE)
                        else:
                            out.append(cy)
                        continue
            if c in 'qc':
                # labiovelar
                j = i+1
                while j < n and form[j] in ' ':
                    j += 1
                next_v = form[j] if j < n else ''
                if c == 'q':
                    if next_v in 'eēiī':
                        cy = 'ч̆'
                    else:
                        cy = 'к̆'
                else:
                    if next_v in 'eēiī':
                        cy = 'ӂ'
                    else:
                        cy = 'г̆'
                i += 1
                if i-1 == sidx:
                    out.append(cy + ACUTE)
                else:
                    out.append(cy)
                continue
            if c in 'ptkbdgsm nrlfw h':
                cy = {'p':'п','t':'т','k':'к','b':'б','d':'д','g':'г','s':'с','z':'з','m':'м','n':'н','r':'р','l':'л','w':'в','h':'х','f':'ф'}[c]
                i += 1
                if i-1 == sidx:
                    out.append(cy + ACUTE)
                else:
                    out.append(cy)
                continue
        # unknown char
        out.append(c)
        i += 1
    res = ''.join(out)
    # apply accent policy
    res = ap.CYR_TOK.sub(ap.fix_cyr_token, res)
    return res

# test
for w, acc in [('pətēr', None), ('ábelos', 'ábelos'), ('widējō', 'widējō'), ('wl̥qos', None), ('cenā', None), ('wailós', 'wailós')]:
    print(w, '->', mie_lat_to_sl(w, acc))
