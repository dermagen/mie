#!/usr/bin/env python3
"""Собрать PDF курса из актуальных исходников без обращения к сети."""
from __future__ import annotations
import argparse
import io
import zipfile
import logging
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MIE = ROOT / 'mie'
FONTS = HERE / 'fonts'


def face(family: str, file: Path, weight: int, style: str) -> str:
    return (f'@font-face {{ font-family: "{family}"; src: url("{file.resolve().as_uri()}"); '
            f'font-style: {style}; font-weight: {weight}; }}\n')


def font_css(temporary: Path) -> str:
    css = ''
    styles = [('Regular', 400, 'normal'), ('Italic', 400, 'italic'),
              ('Bold', 700, 'normal'), ('BoldItalic', 700, 'italic')]
    for family in ('Tinos', 'Arimo'):
        for suffix, weight, style in styles:
            path = FONTS / 'fallback' / f'{family}-{suffix}.ttf'
            if not path.is_file():
                raise FileNotFoundError(f'Нет шрифта {path}')
            css += face(family, path, weight, style)
    # Файлы пользователя могут лежать отдельно или в прилагаемом архиве.
    microsoft = {
        'Cambria': [('cambria.ttc', 400, 'normal'), ('cambria.ttf', 400, 'normal'),
                    ('cambriai.ttf', 400, 'italic'), ('cambriab.ttf', 700, 'normal'),
                    ('cambriaz.ttf', 700, 'italic')],
        'Calibri': [('calibri.ttf', 400, 'normal'), ('calibrii.ttf', 400, 'italic'),
                    ('calibrib.ttf', 700, 'normal'), ('calibriz.ttf', 700, 'italic')],
    }
    archive = FONTS / 'microsoft' / 'fonts.tar.gz'
    unpacked = temporary / 'microsoft-fonts'
    # При неполном восстановлении папки берём тот же архив из комплекта.
    archive_data = archive.read_bytes() if archive.is_file() else None
    kit = ROOT / 'pdf-kit.zip'
    if archive_data is None and kit.is_file():
        with zipfile.ZipFile(kit) as zipped:
            try:
                archive_data = zipped.read('pdf/fonts/microsoft/fonts.tar.gz')
            except KeyError:
                pass
    if archive_data is not None:
        unpacked.mkdir()
        allowed = {name for files in microsoft.values() for name, _, _ in files}
        with tarfile.open(fileobj=io.BytesIO(archive_data), mode='r:gz') as bundle:
            for member in bundle:
                member_path = Path(member.name)
                if (member.isfile() and member_path.parent.as_posix() == 'microsoft'
                        and member_path.name in allowed and member.size <= 10_000_000):
                    file = bundle.extractfile(member)
                    if file is not None:
                        (unpacked / member_path.name).write_bytes(file.read())
    for family, files in microsoft.items():
        regular_used = False
        for name, weight, style in files:
            p = FONTS / 'microsoft' / name
            if not p.is_file():
                p = unpacked / name
            if p.is_file():
                if family == 'Cambria' and weight == 400 and style == 'normal':
                    if regular_used:
                        continue
                    regular_used = True
                css += face(family, p, weight, style)
    return css


def rebuild_html() -> None:
    print('Сборка HTML из mie/src…', flush=True)
    subprocess.run(['perl', 'src/build.pl'], cwd=MIE, check=True)


def newspaper_index(html, source, config, stylesheet, fetcher, HTML):
    """Измерить строки и явно разбить буквенные группы на страницы и колонки.

    WeasyPrint некорректно балансирует многоколоночный блок при переходе
    через страницу; поэтому печатный вариант раскладывается вручную после
    измерения фактическим шрифтом. HTML-исходник остаётся неизменным.
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    index = soup.select_one('.reverse-index')
    if not index:
        return html
    groups = []
    next_id = 0
    for heading in index.find_all('p', class_='dl', recursive=False):
        block = heading.find_next_sibling('div', class_='index-columns')
        entries = block.find_all('p', class_='de', recursive=False)
        for entry in entries:
            entry['data-index-id'] = str(next_id)
            next_id += 1
        groups.append((str(heading), entries))
    # Измеряем ширину одной колонки (та же геометрия, что у таблицы ниже).
    sample = ''.join(str(e) for _, entries in groups for e in entries)
    head = str(soup.head)
    measure_css = '<style>@page { size: 600px 300000px; margin: 0 } body { margin:0 } .measure { width: WIDTHpx } .reverse-index .de { margin: 0 0 .15em; }</style>'
    # Измеряем ширину по области набора конкретного формата.
    body_width = {'lulu': (6.25*96 - (20.175+22.175)*96/25.4),
                  'trade': (6*96 - (17+19)*96/25.4),
                  'a4': ((210-18-20)*96/25.4)}[newspaper_index.format]
    col_width = body_width / 4 - 2*96/25.4
    measure_css = measure_css.replace('WIDTH', str(col_width))
    measurement = HTML(string='<html>'+head+'<body><div class="reverse-index measure">'+sample+'</div>'+measure_css+'</body></html>', base_url=source.parent.as_uri()+'/', url_fetcher=fetcher).render(stylesheets=[stylesheet], font_config=config)
    heights = {}
    def visit(box):
        el = getattr(box, 'element', None)
        if el is not None and el.get('data-index-id') is not None and type(box).__name__ == 'BlockBox':
            heights[int(el.get('data-index-id'))] = box.margin_height()
        for child in getattr(box, 'children', ()): visit(child)
    for page in measurement.pages: visit(page._page_box)
    n=sum(len(g[1]) for g in groups)
    if len(heights) != n: raise RuntimeError(f'Не удалось измерить указатель: {len(heights)} из {n}')
    # Начальная позиция индекса и высота полосы набора из черновой вёрстки.
    draft = HTML(string=str(soup), base_url=source.parent.as_uri()+'/', url_fetcher=fetcher).render(stylesheets=[stylesheet], font_config=config)
    start = None
    def find_index(box):
        nonlocal start
        el = getattr(box,'element',None)
        if start is None and el is not None and 'reverse-index' in (el.get('class') or '').split() and type(box).__name__ == 'BlockBox':
            start = (box.position_y, box)
        for ch in getattr(box,'children',()): find_index(ch)
    for page in draft.pages:
        find_index(page._page_box)
        if start:
            pb=page._page_box; full=pb.height; remaining=pb.position_y+pb.margin_top+pb.height-start[0]-7
            break
    if start is None: raise RuntimeError('Не найдено начало указателя')
    full -= 7
    output=[]
    def newpage():
        nonlocal remaining
        output.append('<div class="index-pagebreak"></div>'); remaining=full
    def split(entries, capacity):
        cols=[[] for _ in range(4)]; used=[0.0]*4; c=0; count=0
        for entry in entries:
            h=heights[int(entry['data-index-id'])]+0.3
            while c<4 and used[c]+h>capacity: c+=1
            if c==4: break
            cols[c].append(entry);used[c]+=h;count+=1
        return cols, used, count
    for heading, entries in groups:
        remaining_entries=list(entries); first=True
        while remaining_entries:
            header=26 if first else 0
            if remaining < header + max(heights[int(remaining_entries[0]['data-index-id'])]+1, 15): newpage()
            capacity=remaining-header
            cols, used, count = split(remaining_entries, capacity)
            if not count: raise RuntimeError('Строка указателя не помещается на страницу')
            if count == len(remaining_entries):
                low=max(heights[int(e['data-index-id'])]+0.3 for e in remaining_entries); high=capacity
                for _ in range(22):
                    mid=(low+high)/2
                    if split(remaining_entries,mid)[2] == count: high=mid
                    else: low=mid
                cols,used,count=split(remaining_entries,high+0.01)
            if first: output.append(heading)
            output.append('<div class="index-row">'+''.join('<div class="index-cell">'+''.join(str(e) for e in col)+'</div>' for col in cols)+'</div>')
            remaining -= header + max(used) + 2
            remaining_entries=remaining_entries[count:]; first=False
            if remaining_entries: newpage()
    index.clear()
    index.append(BeautifulSoup(''.join(output),'html.parser'))
    return str(soup)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html-only', action='store_true',
                        help='не пересобирать HTML; использовать текущий готовый файл')
    parser.add_argument('--input', type=Path, help='использовать указанный HTML без пересборки')
    parser.add_argument('--format', choices=('a4', 'trade', 'lulu'), default='a4',
                        help='a4, trade или lulu (6 × 9 дюймов с вылетами)' )
    parser.add_argument('--output', type=Path,
                        help='путь к результату; по умолчанию MIE-kurs.pdf или MIE-kurs-6x9.pdf')
    args = parser.parse_args()
    try:
        from weasyprint import HTML, CSS, default_url_fetcher
        from weasyprint.text.fonts import FontConfiguration
        from pypdf import PdfReader
    except ImportError as e:
        parser.exit(2, f'Не установлены зависимости: {e}. См. pdf/README.md.\n')
    if args.input:
        source = args.input.resolve()
    elif (MIE / 'src' / 'build.pl').is_file():
        if not args.html_only:
            rebuild_html()
        source = MIE / 'MIE-kurs.html'
    else:
        source = HERE / 'MIE-kurs.html'
        print('Исходники проекта не найдены: используется HTML из папки pdf.', flush=True)
    html = source.read_text(encoding='utf-8')
    # Шрифты подключаются только из локальных файлов/системы: внешние ссылки
    # Google Fonts убираем, внутренние ссылки документа не трогаем.
    html = re.sub(r'<link\b[^>]*href=["\']https://fonts\.(?:googleapis|gstatic)\.com[^"\']*["\'][^>]*>\s*', '', html, flags=re.I)
    def local_fetcher(url, *a, **kw):
        if urlparse(url).scheme not in ('file', 'data'):
            raise ValueError(f'Внешние ресурсы при PDF-сборке отключены: {url}')
        return default_url_fetcher(url, *a, **kw)
    # WeasyPrint не поддерживает margin-inline/max-content в CSS содержания.
    # Явные печатные размеры сохраняют две выровненные по верху колонки.
    print_css = """<style media="print">
      .course-toc .toc-columns { width: 150mm; margin: 0 auto; grid-template-columns: 1fr 1fr; }
      /* Держим небольшой словарик вместе с его подписью. Если он больше
         страницы, движок всё равно может разбить его для размещения. */
      div.vocab { break-inside: avoid; page-break-inside: avoid; }
      caption { break-after: avoid; page-break-after: avoid; }
      .ex li:nth-last-child(2) { break-after: avoid; page-break-after: avoid; }
      /* Вступление, части и приложения начинаются справа. */
      h1 { break-before: right; }
      @page :blank { @bottom-center { content: none; } }
      @page colophon { @bottom-center { content: none; } }
      .colophon { page: colophon; }
      .index-row { display: table; table-layout: fixed; width: 100%; border-spacing: 0; break-inside: avoid; }
      .index-cell { display: table-cell; width: 25%; vertical-align: top; padding-right: 2mm; }
      .index-cell:last-child { padding-right: 0; }
      .index-pagebreak { break-before: page; height: 0; }
      .reverse-index .de { margin: 0 0 .15em; text-align: left; hyphens: none; overflow-wrap: break-word; }

    </style>"""
    if args.format in ('trade', 'lulu'):
        # Фронтиспис и содержание считаются, но номера на них не печатаются.
        print_css += """<style media="print">
          @page { size: 6in 9in; margin: 16mm 17mm 16mm 19mm;
                  @bottom-center { content: counter(page); font-family: "Cambria", "Tinos", serif; font-size: 9pt; } }
          @page frontmatter { size: 6in 9in; margin: 16mm 17mm 16mm 19mm;
                              @bottom-center { content: none; } }
          .title, .imprint, .tocpage { page: frontmatter; }
          .title { padding-top: 30mm; }
          .title .t1 { font-size: 20pt; hyphens: none; }
          .title .t2 { font-size: 13pt; hyphens: none; }
          .course-toc .toc-columns { width: 100%; gap: 4mm; }
          .course-toc .toc { font-size: 8pt; }
          table { font-size: 8pt; }
          thead th, tbody th { font-size: 8pt; }
          th, td { padding: 2pt 3pt; }
          table.par td, table.verb td { min-width: 0; }
          table.vocab td:last-child { font-size: 8pt; }
          .reverse-index { font-size: 7pt; }
          .index-columns { columns: 4; column-gap: 2mm; }
        </style>"""
    if args.format == 'lulu':
        # 0.125 дюйма вылета на каждой стороне 6×9; зеркальные поля.
        # Сохраняем прежние 19/17 мм от обрезного края, как просил пользователь.
        print_css += """<style media="print">
          @page { size: 6.25in 9.25in; margin: 19.175mm 20.175mm 40mm 22.175mm; }
          @page :left { margin-left: 20.175mm; margin-right: 22.175mm; }
          @page :right { margin-left: 22.175mm; margin-right: 20.175mm; }
          @page frontmatter { size: 6.25in 9.25in; }
          :root { --ie: #222; --tint: #eeeeee; --tint2: #f3f3f3; }
          .ie b { color: #222; }
        </style>"""
    html = html.replace('</head>', print_css + '</head>', 1)
    config = FontConfiguration()
    default_name = {'a4': 'MIE-kurs.pdf', 'trade': 'MIE-kurs-6x9.pdf', 'lulu': 'MIE-kurs-Lulu-6x9.pdf'}
    target = (args.output or HERE / default_name[args.format]).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f'Формирование {target}…', flush=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.pdf-build-') as tmp:
        intermediate = Path(tmp) / 'course.pdf'
        stylesheet = CSS(string=font_css(Path(tmp)), font_config=config, url_fetcher=local_fetcher)
        newspaper_index.format = args.format
        html = newspaper_index(html, source, config, stylesheet, local_fetcher, HTML)
        HTML(string=html, base_url=source.parent.as_uri() + '/', url_fetcher=local_fetcher).write_pdf(
            intermediate, stylesheets=[stylesheet], font_config=config)
        reader = PdfReader(str(intermediate))
        links = 0
        for page_number, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ''
            if re.search(r'Словарик урока\s+\d+\s*$', text):
                print(f'Внимание: возможно, заголовок словарика оторван от таблицы на странице {page_number}; проверьте вёрстку.', file=sys.stderr)
            for ref in page.get('/Annots', []):
                obj = ref.get_object()
                if obj.get('/Subtype') == '/Link':
                    action = obj.get('/A')
                    if obj.get('/Dest') or (action and action.get_object().get('/S') == '/GoTo'):
                        links += 1
        if not reader.pages or not links:
            raise RuntimeError('В PDF нет страниц или внутренних ссылок: готовый файл не заменён.')
        intermediate.replace(target)
    print(f'Готово: {len(reader.pages)} страниц, внутренних ссылок: {links}.', flush=True)


if __name__ == '__main__':
    logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')
    main()
