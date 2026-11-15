import re
text = open('/home/user/MIE-sl.md', encoding='utf-8').read()
# Find patterns: Cyrillic word (*latin*)
pattern = re.compile(r'(\*\*)?([А-Яа-яёЁ杨幂ВвБбГгДдЖжЗзИиЙйКкЛлМмНнОоПпРрСсТтУуФфХхЦцЧчШшЩщЪъЫыЬьЭэЮюЯяɓ̥̣̆́̄ӯӣә]+)\1? \(\*([^*]+)\*\)')
pairs = []
for m in pattern.finditer(text):
    cyr = m.group(2)
    lat = m.group(3)
    # skip if Cyrillic is just a letter (might be a section reference)
    if len(cyr) >= 2 and re.search(r'[а-яё]', cyr):
        pairs.append((cyr, lat))
# Also find patterns like: Cyrillic (*latin*)
pattern2 = re.compile(r'([А-Яа-яёЁ杨幂ВвБбГгДдЖжЗзИиЙйКкЛлМмНнОоПпРрСсТтУуФфХхЦцЧчШшЩщЪъЫыЬьЭэЮюЯяɓ̥̣̆́̄ӯӣә]+) \(\*([^*]+)\*\)')
for m in pattern2.finditer(text):
    cyr = m.group(1)
    lat = m.group(2)
    if len(cyr) >= 2 and re.search(r'[а-яё]', cyr):
        pairs.append((cyr, lat))
print(f'Found {len(pairs)} pairs')
# Remove duplicates
seen = set()
unique = []
for cyr, lat in pairs:
    if (cyr, lat) not in seen:
        seen.add((cyr, lat))
        unique.append((cyr, lat))
print(f'Unique: {len(unique)}')
for cyr, lat in unique[:200]:
    print(f'{cyr!r}\t{lat!r}')
