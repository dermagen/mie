#!/usr/bin/perl
# PDF 6×9 дюймов из собранного HTML курса без Python: печатные стили формата «trade»
# из pdf/build_pdf.py + печать через headless Microsoft Edge (Chromium).
# Использование: perl tools/perl-port/pdf-6x9.pl [вход.html] [выход.pdf]
# По умолчанию: MIE-kurs3.html -> MIE-kurs3-6x9.pdf в корне репозитория.
# Отличия от WeasyPrint-сборки: указатель раскладывается CSS-колонками (без ручной
# раскладки newspaper_index), шрифты — системные Cambria/Calibri.
use strict; use warnings; use utf8; binmode STDERR, ':utf8';
use File::Basename qw(dirname); use MIME::Base64 (); use File::Path (); use File::Spec; use File::Temp qw(tempdir); use Cwd qw(abs_path);
binmode STDOUT, ':utf8';
my $root = abs_path(dirname(__FILE__) . '/../..');
my $in  = $ARGV[0] // "$root/MIE-kurs3.html";
my $out = $ARGV[1] // ($in =~ s/\.html$/-6x9.pdf/r);
open my $h, '<:utf8', $in or die "$in: $!"; my $html = do { local $/; <$h> }; close $h;

# Только локальные шрифты: ссылки на Google Fonts убираем.
$html =~ s{<link\b[^>]*href=["']https://fonts\.(?:googleapis|gstatic)\.com[^"']*["'][^>]*>\s*}{}gi;
my $css = <<'CSS';
<style media="print">
  .course-toc .toc-columns { width: 100%; margin: 0 auto; grid-template-columns: 1fr 1fr; gap: 4mm; }
  div.vocab { break-inside: avoid; page-break-inside: avoid; }
  caption { break-after: avoid; page-break-after: avoid; }
  .ex li:nth-last-child(2) { break-after: avoid; page-break-after: avoid; }
  h1 { break-before: right; }
  @page { size: 6in 9in; margin: 16mm 17mm 16mm 19mm;
          @bottom-center { content: counter(page); font-family: "Cambria", "Tinos", serif; font-size: 9pt; } }
  @page :blank { @bottom-center { content: none; } }
  @page frontmatter { size: 6in 9in; margin: 16mm 17mm 16mm 19mm; @bottom-center { content: none; } }
  @page colophon { @bottom-center { content: none; } }
  .title, .imprint, .tocpage { page: frontmatter; }
  .colophon { page: colophon; }
  .title { padding-top: 30mm; }
  .title .t1 { font-size: 20pt; hyphens: none; }
  .title .t2 { font-size: 13pt; hyphens: none; }
  .course-toc .toc { font-size: 8pt; }
  table { font-size: 8pt; }
  thead th, tbody th { font-size: 8pt; }
  th, td { padding: 2pt 3pt; }
  table.par td, table.verb td { min-width: 0; }
  table.vocab td:last-child { font-size: 8pt; }
  .reverse-index { font-size: 7pt; }
  .index-columns { columns: 4; column-gap: 2mm; }
  .reverse-index .de { margin: 0 0 .15em; text-align: left; hyphens: none; overflow-wrap: break-word; }
</style>
CSS
# Свободные Tinos/Arimo из pdf/fonts/fallback — второй шрифт стека, как в WeasyPrint-сборке:
# знаки, которых нет в Cambria/Calibri, берутся из них, а не из случайных системных шрифтов.
my $fonts = '';
for my $fam ('Tinos', 'Arimo') {
  for (['Regular', 400, 'normal'], ['Italic', 400, 'italic'], ['Bold', 700, 'normal'], ['BoldItalic', 700, 'italic']) {
    my $f = "$root/pdf/fonts/fallback/$fam-$_->[0].ttf";
    next unless -f $f;
    # Chromium не грузит шрифты file:// со страницы file://, поэтому шрифт встраивается data-URI.
    open my $fh, '<:raw', $f or die "$f: $!"; my $bin = do { local $/; <$fh> }; close $fh;
    my $b64 = MIME::Base64::encode_base64($bin, '');
    $fonts .= qq{\@font-face { font-family: "$fam"; src: url("data:font/ttf;base64,$b64") format("truetype"); font-weight: $_->[1]; font-style: $_->[2]; }\n};
  }
}
$css = "<style>\n$fonts</style>\n$css" if $fonts;
$html =~ s{</head>}{$css</head>} or die "нет </head>\n";

my $tmp = tempdir('mie-pdf-XXXXXX', TMPDIR => 1);  # удаляется в конце: Edge держит профиль ещё какое-то время
my $page = "$tmp/course-6x9.html";
open $h, '>:utf8', $page or die; print $h $html; close $h;
my ($edge) = grep { -x } ('/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', '/c/Program Files/Microsoft/Edge/Application/msedge.exe');
die "Не найден Microsoft Edge\n" unless $edge;
my $win = sub { my $p = shift; my $w = `cygpath -w "$p"`; chomp $w; $w };
my $url = 'file:///' . do { my $m = `cygpath -m "$page"`; chomp $m; $m };
unlink $out;
system($edge, '--headless=new', '--disable-gpu', '--no-first-run', '--user-data-dir=' . $win->("$tmp/profile"),
       '--no-pdf-header-footer', '--virtual-time-budget=20000', '--print-to-pdf=' . $win->($out), $url) == 0
  or die "Edge завершился с ошибкой: $?\n";
# Запущенный из MSYS Edge отсоединяется и печатает в фоне: ждём, пока файл появится и перестанет расти.
my ($last, $stable) = (-1, 0);
for (1 .. 240) {
  my $size = -s $out // 0;
  $stable = ($size && $size == $last) ? $stable + 1 : 0; $last = $size;
  last if $stable >= 3;
  select(undef, undef, undef, 0.5);
}
die "PDF не создан: $out\n" unless -s $out;
open $h, '<:raw', $out or die; my $pdf = do { local $/; <$h> }; close $h;
my ($pages) = sort { $b <=> $a } ($pdf =~ m{/Type\s*/Pages\b[^>]*?/Count\s+(\d+)}g, $pdf =~ m{/Count\s+(\d+)[^>]*?/Type\s*/Pages\b}g);
printf "Готово: %s, страниц: %s, %.0f КБ\n", $out, $pages // '?', (-s $out) / 1024;
for (1 .. 20) { File::Path::remove_tree($tmp, {error => \my $e}); last unless -d $tmp; select(undef, undef, undef, 0.5) }
