#!/usr/bin/perl
# PDF 6×9 дюймов из собранного HTML курса без Python: печатные стили формата «trade»
# из pdf/build_pdf.py + печать через headless Microsoft Edge (Chromium).
# Использование: perl tools/perl-port/pdf-6x9.pl [вход.html] [выход.pdf]
# По умолчанию: MIE-kurs3.html -> MIE-kurs3-6x9.pdf в корне репозитория.
# Отличия от WeasyPrint-сборки: указатель раскладывается CSS-колонками (без ручной
# раскладки newspaper_index), шрифты — системные Cambria/Calibri.
use strict; use warnings; use utf8; binmode STDERR, ':utf8';
use File::Basename qw(dirname); use File::Copy (); use MIME::Base64 (); use File::Path (); use File::Spec; use File::Temp qw(tempdir); use Cwd qw(abs_path);
binmode STDOUT, ':utf8';
my $root = abs_path(dirname(__FILE__) . '/../..');
my $in  = $ARGV[0] // "$root/MIE-kurs3.html";
my $out = $ARGV[1] // ($in =~ s/\.html$/-6x9.pdf/r);
open my $h, '<:utf8', $in or die "$in: $!"; my $html = do { local $/; <$h> }; close $h;

# Окончания и суффиксы (-ем, -m-) и «1-го» не рвутся после дефиса: за ним ставится U+2060.
{ my ($hd, $bd) = $html =~ m{^(.*?</head>)(.*)$}s or die "нет </head>\n";
  $bd =~ s{(?<=[\s>(«/*\d])-(?=\p{L})}{-\x{2060}}g; $html = $hd . $bd; }

# Только локальные шрифты: ссылки на Google Fonts убираем.
$html =~ s{<link\b[^>]*href=["']https://fonts\.(?:googleapis|gstatic)\.com[^"']*["'][^>]*>\s*}{}gi;
my $css = <<'CSS';
<style media="print">
  .course-toc .toc-columns { width: 100%; margin: 0 auto; grid-template-columns: 1fr 1fr; gap: 4mm; }
  div.vocab { break-inside: avoid; page-break-inside: avoid; }
  caption, p.tcap { break-after: avoid; page-break-after: avoid; }
  .ex li:nth-last-child(2) { break-after: avoid; page-break-after: avoid; }
  h1 { break-before: right; }
  /* Колонцифра — у верхнего края нижнего поля, примерно на его середине, а не у обреза. */
  @page { size: 6in 9in; margin: 16mm 17mm 16mm 19mm;
          @bottom-center { content: counter(page); font-family: "Cambria", "Tinos", serif; font-size: 9pt;
                           vertical-align: top; padding-top: 4mm; } }
  /* Без колонцифры: пустые страницы, титул, выходные сведения, содержание,
     заглавные страницы частей и раздела приложений (h1 + строка-аннотация), колофон. */
  @page :blank { @bottom-center { content: none; } }
  @page frontmatter { size: 6in 9in; margin: 16mm 17mm 16mm 19mm; @bottom-center { content: none; } }
  @page parttitle { size: 6in 9in; margin: 16mm 17mm 16mm 19mm; @bottom-center { content: none; } }
  @page colophon { @bottom-center { content: none; } }
  @page blankpage { size: 6in 9in; margin: 16mm 17mm 16mm 19mm; @bottom-center { content: none; } }
  .mie-blankpage { page: blankpage; break-before: page; height: 1px; }
  .title, .imprint, .tocpage { page: frontmatter; }
  h1:has(+ p.center), h1 + p.center { page: parttitle; }
  .colophon { page: colophon; }
  .title { padding-top: 30mm; }
  .title .t1 { font-size: 20pt; hyphens: none; }
  .title .t2 { font-size: 13pt; hyphens: none; }
  .course-toc .toc { font-size: 7.6pt; }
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
my ($edge) = grep { -x } ('/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', '/c/Program Files/Microsoft/Edge/Application/msedge.exe');
die "Не найден Microsoft Edge\n" unless $edge;
my $win = sub { my $p = shift; my $w = `cygpath -w "$p"`; $w =~ s/\s+$//; $w };

# Переносы (hyphens: auto): словари Chromium скачивает в папку профиля hyphen-data,
# а у чистого временного профиля их нет. Копируем словари из обычного профиля Edge
# (или из папки, указанной в MIE_HYPHEN_DATA).
my $hyph_src = $ENV{MIE_HYPHEN_DATA} // do {
  my $la = $ENV{LOCALAPPDATA} // ''; $la = `cygpath -u "$la"` if $la; $la =~ s/\s+$//;
  "$la/Microsoft/Edge/User Data/hyphen-data";
};
my ($hyph_ver) = sort { $b cmp $a } grep { -f "$_/hyph-ru.hyb" } glob(qq{"$hyph_src/*"});
warn "Нет словарей переносов Edge ($hyph_src): PDF будет без автоматических переносов.\n" unless $hyph_ver;

# Одна печать: свой профиль на каждый проход (Edge ещё держит предыдущий).
my $pass = 0;
sub print_pdf {
  my ($doc) = @_;
  $pass++;
  my $page = "$tmp/course-6x9-$pass.html";
  open my $fh, '>:utf8', $page or die; print $fh $doc; close $fh;
  my $prof = "$tmp/profile-$pass";
  if ($hyph_ver) {
    my $dst = "$prof/hyphen-data/" . (split m{/}, $hyph_ver)[-1];
    File::Path::make_path("$dst/_metadata");
    for my $f (glob(qq{"$hyph_ver/*"}), glob(qq{"$hyph_ver/_metadata/*"})) {
      next unless -f $f;
      (my $rel = $f) =~ s{^\Q$hyph_ver\E/}{};
      File::Copy::copy($f, "$dst/$rel") or die "Не удалось скопировать $f: $!\n";
    }
  }
  my $url = 'file:///' . do { my $m = `cygpath -m "$page"`; $m =~ s/\s+$//; $m };
  unlink $out;
  system($edge, '--headless=new', '--disable-gpu', '--no-first-run', '--user-data-dir=' . $win->($prof),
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
}

# Номера страниц, с которых начинаются разделы h1 (вступление, части, приложения),
# по тексту PDF: первая строка страницы — подпись раздела прописными.
my @h1 = map { uc } $html =~ m{<h1\b[^>]*><span class="pn">(.*?)</span>}g;
my $have_pdftotext = `pdftotext -v 2>&1` =~ /pdftotext/;
sub h1_pages {
  my $txt = `pdftotext -q -enc UTF-8 -layout "$out" -`;
  utf8::decode($txt);
  my @pg = split /\f/, $txt;
  my @res; my $from = 0;
  for my $label (@h1) {
    my ($found) = grep {
      my ($first) = grep { /\S/ } split /\r?\n/, $pg[$_];
      defined $first && ($first =~ s/^\s+|\s+$//gr) eq $label
    } $from .. $#pg;
    push @res, defined $found ? $found + 1 : undef;
    $from = $found + 1 if defined $found;
  }
  return @res;
}

print_pdf($html);
# Edge не выполняет break-before: right — разделы h1 ставятся на нечётные (правые) страницы
# вставкой пустой страницы без колонцифры перед ними. Разрыв перед h1 принудительный,
# поэтому каждая вставка сдвигает всё дальнейшее ровно на одну страницу.
if (!$have_pdftotext) {
  warn "Нет pdftotext: разделы не выравниваются на нечётные страницы.\n";
} else {
  my @p = h1_pages();
  my ($shift, @ins) = (0);
  for my $i (0 .. $#h1) {
    next unless defined $p[$i];
    if (($p[$i] + $shift) % 2 == 0) { push @ins, $i; $shift++ }
  }
  if (@ins) {
    my %ins = map { $_ => 1 } @ins; my $k = -1;
    $html =~ s{(<h1\b)}{ $k++; ($ins{$k} ? '<div class="mie-blankpage"></div>' : '') . $1 }ge;
    print_pdf($html);
    my @q = h1_pages();
    my @bad = grep { defined $q[$_] && $q[$_] % 2 == 0 } 0 .. $#h1;
    warn "Разделы на чётных страницах: " . join(', ', map { "$h1[$_] (с. $q[$_])" } @bad) . "\n" if @bad;
  }
}
open $h, '<:raw', $out or die; my $pdf = do { local $/; <$h> }; close $h;
my ($pages) = sort { $b <=> $a } ($pdf =~ m{/Type\s*/Pages\b[^>]*?/Count\s+(\d+)}g, $pdf =~ m{/Count\s+(\d+)[^>]*?/Type\s*/Pages\b}g);
printf "Готово: %s, страниц: %s, %.0f КБ\n", $out, $pages // '?', (-s $out) / 1024;
for (1 .. 20) { File::Path::remove_tree($tmp, {error => \my $e}); last unless -d $tmp; select(undef, undef, undef, 0.5) }
