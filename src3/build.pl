#!/usr/bin/perl
# Сборка курса MIE, версия 3: src3/*.html (+ dict.txt) -> MIE-kurs3.html
#
# Разметка в исходниках (латинская «рабочая» запись MIE):
#   [[...]]   -> кириллица MIE           <span class="ie">...</span>
#   [=...=]   -> кириллица + латиница    <span class="ie">...</span> <span class="lat">(...)</span>
#   [%...%]   -> только латиница MIE     <span class="lat">...</span>
#   внутри:  {...} — жирное (флексия), ^ — заглавная буква следующего звука
#
# Рабочая запись: a e i o u и словарный знак ə; долгота — удвоение (aa, ee ...); ударение — апостроф
# после гласной (bhe'roo, pate'er); ~ отделяет согласные (k~w ≠ kw); R L M N — слоговые ṛ ḷ ṃ ṇ; K G Gh — ḱ ǵ ǵʰ;
# kw gw gwh — лабиовелярные; bh dh gh — придыхательные; внутреннее y — [j], на выходе латиницы j; w — [w]; h — гортанный.
# Неслоговое i после гласной (oi, ei, ai) пишется как й автоматически.
#
# Макросы таблиц:  @@noun|o|stem|подпись@@  (o, on, a, i, i_ghost, u)
#                  @@verb|pres|stem|подпись@@ (pres, mood, mid)

use strict; use warnings; use utf8;
use open qw(:std :encoding(UTF-8));
use Unicode::Normalize qw(NFC NFD);
use File::Basename qw(dirname);
use IPC::Open2;
use JSON::PP;
use IO::Handle;
use Encode qw(decode FB_CROAK);
@ARGV = map { decode("UTF-8", $_, FB_CROAK) } @ARGV;

my $ACC = "\x{301}";
my %CV  = (a=>'а', e=>'э', i=>'и', o=>'о', u=>'у', 'ə'=>'ә');
my %YV  = (a=>'я', e=>'е', o=>'ё', u=>'ю', i=>'йи');
my %LMAC= (a=>'ā', e=>'ē', i=>'ī', o=>'ō', u=>'ū');
my %SON = (R=>['ъ','р','ṛ'], L=>['ъ','л','ḷ'], M=>['ъ','м','ṃ'], N=>['ь','н','ṇ']);
my @CONS = (
  ['gwh','гвх','ch'], ['kw','кв','q'], ['gw','гв','c'],
  ['bh','бх','bh'], ['dh','дх','dh'], ['gh','гх','gh'], ['th','тх','th'], ['kh','кх','kh'], ['Gh','ж','gh'],
  ['K','ц','k'], ['G','з','g'],
  ['p','п','p'], ['b','б','b'], ['t','т','t'], ['d','д','d'], ['k','к','k'], ['g','г','g'],
  ['s','с','s'], ['h','х','h'], ['m','м','m'], ['n','н','n'], ['r','р','r'], ['l','л','l'],
  ['w','в','w'], ['f','ф','f'],
);

sub tokenize {
  my ($s) = @_;
  my @t; my $i = 0; my $n = length $s;
  while ($i < $n) {
    my $c = substr($s, $i, 1);
    if ($c eq '~') { $i++; next } # разделить согласные, например k~w ≠ kw
    if ($c eq '{') { push @t, {t=>'M', v=>'<b>'};  $i++; next }
    if ($c eq '}') { push @t, {t=>'M', v=>'</b>'}; $i++; next }
    if ($c eq '^') { push @t, {t=>'CAP'}; $i++; next }
    if ($c =~ /[aeiouə]/) {
      my $k = {t=>'V', v=>$c, long=>0, st=>0}; $i++;
      if ($i < $n && substr($s,$i,1) eq "'") { $k->{st} = 1; $i++ }
      if ($c ne 'ə' && $i < $n && substr($s,$i,1) eq $c) {
        $k->{long} = 1; $i++;
        if ($i < $n && substr($s,$i,1) eq "'") { $k->{st} = 1; $i++ }
      }
      push @t, $k; next;
    }
    if ($c =~ /[RLMN]/) {
      my $k = {t=>'S', v=>$c, st=>0}; $i++;
      if ($i < $n && substr($s,$i,1) eq "'") { $k->{st} = 1; $i++ }
      push @t, $k; next;
    }
    if ($c eq 'y') { push @t, {t=>'Y'}; $i++; next }
    my $hit = 0;
    for my $cc (@CONS) {
      my $L = length $cc->[0];
      if (substr($s, $i, $L) eq $cc->[0]) {
        push @t, {t=>'C', v=>$cc->[0], c=>$cc->[1], l=>$cc->[2]}; $i += $L; $hit = 1; last;
      }
    }
    next if $hit;
    push @t, {t=>'O', v=>$c}; $i++;
  }
  # неслоговые i, u (второй элемент дифтонга); ударение, поставленное после
  # дифтонга (oi', au'), переносится на его первый элемент
  for my $k (0..$#t) {
    my $x = $t[$k];
    next unless $x->{t} eq 'V' && ($x->{v} eq 'i' || $x->{v} eq 'u') && !$x->{long};
    my $p = nb(\@t, $k, -1); my $q = nb(\@t, $k, 1);
    next unless defined $p && $t[$p]{t} eq 'V' && !$t[$p]{glide} && $t[$p]{v} ne $x->{v}
             && !(defined $q && ($t[$q]{t} eq 'V' || $t[$q]{t} eq 'Y'));
    $x->{glide} = 1 if $x->{v} eq 'i';
    if ($x->{st}) { $x->{st} = 0; $t[$p]{st} = 1 }
  }
  return @t;
}
# ближайший соседний токен, пропуская разметку
sub nb {
  my ($t, $k, $d) = @_;
  my $j = $k + $d;
  while ($j >= 0 && $j <= $#$t) { return $j unless $t->[$j]{t} eq 'M'; $j += $d }
  return undef;
}

# Редакция 2: исходная запись не меняется; ударения сохраняются только указанные.
my ($trans_in, $trans_out, $trans_pid);
my $json = JSON::PP->new->ascii(1);
sub cyr {
  my ($source) = @_;
  if (!$trans_pid) {
    my $script = dirname(__FILE__) . '/course_transcription.py';
    $trans_pid = open2($trans_out, $trans_in, 'python3', '-u', $script);
    $trans_in->autoflush(1);
  }
  print $trans_in $json->encode($source), "\n" or die "Транскриптор: ошибка записи: $!";
  my $line = <$trans_out>;
  defined $line or die "Транскриптор завершился при обработке: $source";
  my $reply = $json->decode($line);
  if (exists $reply->{error}) {
    warn "ТРАНСКРИПЦИЯ НЕ РАСПОЗНАНА: $source: $reply->{error}\n";
    return '⟦' . $source . '⟧'; # необработанная рабочая запись явно помечена
  }
  return $reply->{ok};
}
sub cyr_old {
  my @t = tokenize($_[0]);
  my $out = ''; my $cap = 0; my %used;
  my $emit = sub { my $s = shift; if ($cap) { $s = ucfirst $s; $cap = 0 } $out .= $s };
  my $marks = sub { my ($a, $b) = @_; for my $m ($a+1 .. $b-1) { if ($t[$m]{t} eq 'M') { $out .= $t[$m]{v}; $used{$m} = 1 } } };
  for my $k (0..$#t) {
    next if $used{$k};
    my $x = $t[$k];
    if    ($x->{t} eq 'M')   { $out .= $x->{v} }
    elsif ($x->{t} eq 'CAP') { $cap = 1 }
    elsif ($x->{t} eq 'O')   { $out .= $x->{v} }
    elsif ($x->{t} eq 'C') {
      my $j = nb(\@t, $k, 1);
      if ($x->{v} eq 's' && defined $j && $t[$j]{t} eq 'C' && $t[$j]{v} eq 't') {
        my $j2 = nb(\@t, $j, 1);
        if (defined $j2 && $t[$j2]{t} eq 'Y') { $marks->($k, $j2); $emit->('щ'); $used{$j} = $used{$j2} = 1; next }
      }
      if (($x->{v} eq 't' || $x->{v} eq 'k') && defined $j && $t[$j]{t} eq 'Y') {
        $marks->($k, $j); $emit->($x->{v} eq 't' ? 'ч' : 'ш'); $used{$j} = 1; next;
      }
      $emit->($x->{c});
    }
    elsif ($x->{t} eq 'Y') {
      my $j = nb(\@t, $k, 1);
      if (defined $j && $t[$j]{t} eq 'V' && !$t[$j]{glide}) {
        my $v = $t[$j];
        $marks->($k, $j);
        my $s = $YV{$v->{v}};
        $s .= $ACC if $v->{st};
        $s .= ($v->{v} eq 'e' ? 'е' : $CV{$v->{v}}) if $v->{long};   # yē = ее (по введению)
        $emit->($s); $used{$j} = 1;
      } else { $emit->('й') }
    }
    elsif ($x->{t} eq 'V') {
      if ($x->{glide}) { $emit->('й'); next }
      my $s = $CV{$x->{v}};
      $s .= $ACC if $x->{st};
      $s .= $CV{$x->{v}} if $x->{long};
      $emit->($s);
    }
    elsif ($x->{t} eq 'S') {
      my $m = $SON{$x->{v}};
      $emit->($m->[0] . ($x->{st} ? $ACC : '') . $m->[1]);
    }
  }
  return NFC($out);
}

sub lat {
  my @t = tokenize($_[0]);
  my $out = ''; my $cap = 0;
  my $emit = sub { my $s = shift; if ($cap) { $s = ucfirst $s; $cap = 0 } $out .= $s };
  for my $x (@t) {
    if    ($x->{t} eq 'M')   { $out .= $x->{v} }
    elsif ($x->{t} eq 'CAP') { $cap = 1 }
    elsif ($x->{t} eq 'O')   { $out .= $x->{v} }
    elsif ($x->{t} eq 'C')   { $emit->($x->{l}) }
    elsif ($x->{t} eq 'Y')   { $emit->('j') }
    elsif ($x->{t} eq 'V')   { $emit->(($x->{long} ? $LMAC{$x->{v}} : $x->{v}) . ($x->{st} ? $ACC : '')) }
    elsif ($x->{t} eq 'S')   { $emit->($SON{$x->{v}}[2] . ($x->{st} ? $ACC : '')) }
  }
  return NFC($out);
}

sub ie   { '<span class="ie">' . cyr($_[0]) . '</span>' }
sub iel  { '<span class="ie">' . cyr($_[0]) . '</span> <span class="lat">(' . lat($_[0]) . ')</span>' }
sub lato { '<span class="lat">' . lat($_[0]) . '</span>' }

# ---------- макросы таблиц ----------
my @CASES = ('Именительный', 'Родительный', 'Дательный', 'Винительный',
             'Творительный', 'Местный', 'Отложительный', 'Звательный');
# окончания: [ед.], [мн.] в порядке @CASES
my %NOUN = (
  o  => [[qw(os osyo ooi om oo oi ood e)],      [qw(oos oom obhos ons oois oisu obhos oos)]],
  on => [[qw(om osyo ooi om oo oi ood om)],     [qw(a oom obhos a oois oisu obhos a)]],
  a  => [[qw(aa aas aai aam aabhi aai aad a)],     [qw(aas aam aabhos aans aabhis aasu aabhos aas)]],
  i  => [[qw(is eis eyei im ii eei eis ei)],     [qw(eyes eyom ibhos ins ibhis isu ibhos eyes)]],
  i_ghost => [[qw(is eis eyei im ii eei eis i)], [qw(eyes eyom ibhos ins ibhis isu ibhos eyes)]],
  u  => [[qw(us ous ewei um uu eeu ous eu)],    [qw(ewes ewom ubhos uns ubhis usu ubhos ewes)]],
);
sub accend { # если основа без ударения — ударение на первую гласную окончания
  my ($stem, $end) = @_;
  return $stem . '{' . $end . '}' if $stem =~ /'/;
  $end =~ s/^([^aeiou]*[aeiou])/$1'/;
  return $stem . '{' . $end . '}';
}
sub noun_table {
  my ($type, $stem, $cap) = @_;
  my $e = $NOUN{$type} or die "noun type $type";
  my $h = qq{<table class="par">\n<caption>$cap</caption>\n<thead><tr><th>Падеж</th><th>Ед. число</th><th>Мн. число</th></tr></thead>\n<tbody>\n};
  for my $i (0..7) {
    $h .= '<tr><th>' . $CASES[$i] . '</th><td>' . ie(accend($stem, $e->[0][$i])) . '</td><td>' . ie(accend($stem, $e->[1][$i])) . "</td></tr>\n";
  }
  return $h . "</tbody>\n</table>\n";
}
my @PERS = ('1 л. ед.', '2 л. ед.', '3 л. ед.', '1 л. мн.', '2 л. мн.', '3 л. мн.');
my %VERB = (
  pres => [['Настоящее', '', [qw(oo esi eti omos ete onti)]],
           ['Имперфект', 'AUG', [qw(om es et omo ete ont)]],
           ['Будущее', '', [qw(syoo syesi syeti syomos syete syonti)]]],
  mood => [['Сослагательное', '', [qw(oo eesi eeti oomos eete oonti)]],
           ['Желательное', '', [qw(oim ois oit oime oite oint)]],
           ['Повелительное', '', ['', 'e', 'etood', '', 'ete', 'ontood']]],
  mid  => [['Медиальное наст.', '', [qw(oor esor etor omesdha edhwe ontor)]],
           ['Медиальный имперф.', '', [qw(a eso eto omedha edhwe onto)]]],
);
sub verb_table {
  my ($type, $stem, $cap) = @_;
  my $cols = $VERB{$type} or die "verb type $type";
  my $h = qq{<table class="par verb">\n<caption>$cap</caption>\n<thead><tr><th>Лицо</th>};
  $h .= '<th>' . $_->[0] . '</th>' for @$cols;
  $h .= "</tr></thead>\n<tbody>\n";
  for my $p (0..5) {
    $h .= '<tr><th>' . $PERS[$p] . '</th>';
    for my $c (@$cols) {
      my $end = $c->[2][$p];
      if ($end eq '') { $h .= '<td>—</td>'; next }
      my $st = $stem;
      if ($c->[1] eq 'AUG') { (my $u = $stem) =~ s/'//g; $st = "e'$u" }
      $h .= '<td>' . ie($st . '{' . $end . '}') . '</td>';
    }
    $h .= "</tr>\n";
  }
  return $h . "</tbody>\n</table>\n";
}

# ---------- словарь ----------
# Учебный алфавитный порядок: ѥ после е; долгота, ударение и диакритика
# согласных не меняют рубрику. Диакритика букв й и ё сохраняется.
my @ORDER = split //, 'абвгдеѥёжзийклмнопрсҫтуфхцчшщъыьэәюя';  # ҫ — учебная буква, после с
our @PAL_ROOTS;  # корни с учебными буквами ҫ/з/з̣ (колонка dict.txt)
# Проверка: у корней из dict.txt палатальный пишется заглавной K/G (ҫ/з/з̣), у прочих — строчной.
sub palatal_check {
  my ($text) = @_;
  my @pat;
  for my $r (@PAL_ROOTS) {
    my ($a, $body, $z) = $r =~ /^(\^?)(.*?)(\$?)$/;
    my @pos; my $norm = '';
    for my $c (split //, $body) { if ($c eq 'K' || $c eq 'G') { push @pos, length $norm; $norm .= lc $c } else { $norm .= $c } }
    my $re = ($a ? '^' : '') . quotemeta($norm) . ($z ? '$' : '');
    push @pat, [qr/$re/, \@pos];
  }
  my %bad;
  while ($text =~ /(?:\[\[|\[=|\[%)(.*?)(?:\]\]|=\]|%\])/g) {
    for my $w ($1 =~ /[\^]?[A-Za-zə'~{}]+/g) {
      my @ch = split //, $w; my ($n, @map) = ('');
      for my $i (0..$#ch) { next if $ch[$i] =~ /['{}^~]/; $n .= ($ch[$i] eq 'K' ? 'k' : $ch[$i] eq 'G' ? 'g' : $ch[$i]); push @map, $i }
      my %want;
      for my $p (@pat) { while ($n =~ /$p->[0]/g) { my $s = $-[0]; $want{$map[$s + $_]} = 1 for @{$p->[1]}; pos($n) = $s + 1 } }
      for my $i (0..$#ch) {
        $bad{$w}++ if ($want{$i} && $ch[$i] =~ /^[kg]$/) || (!$want{$i} && $ch[$i] =~ /^[KG]$/);
      }
    }
  }
  warn "ҫ/з/з̣ не по решению dict.txt (исправьте регистр K/G): " . join(', ', sort keys %bad) . "\n" if %bad;
}
my %ORD; @ORD{@ORDER} = (1..@ORDER);
sub sortbase {
  my $s = lc NFD($_[0]);
  $s =~ s/[\x{0300}\x{0301}\x{0304}\x{0323}]//g;
  $s =~ s/(?<!и)\x{0306}//g; # бреве на и образует букву й, а не лабиовелярность
  $s = NFC($s); $s =~ s/^[^\p{Cyrillic}]+//;
  return $s;
}
sub sortkey {
  my $s = sortbase($_[0]);
  return join '', map { exists $ORD{$_} ? sprintf('%02d', $ORD{$_}) : '99' } split //, $s;
}
sub dictionary {
  my ($file) = @_;
  open my $f, '<', $file or die "$file: $!";
  my @e;
  while (<$f>) {
    chomp; s/\r//; next if /^\s*(#|$)/;
    # v3: лемма | лемма БС | помета | перевод | ◊ параллели | корень ҫз | служебная заметка (не печатается)
    my ($w, $bs, $g, $ru, $par, $pal) = map { s/^\s+|\s+$//gr } split /\s\|\s/, $_, 7;
    die "dict.txt: строка без полей v3: $_\n" unless defined $ru;
    push @PAL_ROOTS, grep { length } split /,\s*/, ($pal // '');
    push @e, {w=>$w, bs=>$bs // '', g=>$g, ru=>$ru, par=>$par // '', c=>cyr($w =~ s/[{}]//gr)};
  }
  my $n = @e;
  my $h = qq{<p class="small">Всего слов: $n. Учебный алфавитный порядок: ѥ следует после е, ҫ — после с; макрон, акут, точка и бреве согласных не меняют рубрику, а й, ё и ә остаются отдельными буквами (ә следует после э). В скобках — латинская запись. Знак ° отмечает учебное слово: курс отступает от словарной формы ради узнаваемости, словарная форма указана рядом. После ◊ — родственные и сопоставимые слова; не все они подтверждают прямое родство.</p>\n<div class="dict">\n};
  my $letter = '';
  for my $x (sort { sortkey($a->{c}) cmp sortkey($b->{c}) } @e) {
    my $l = uc substr(sortbase($x->{c}), 0, 1);
    if ($l ne $letter) { $letter = $l; $h .= qq{<p class="dl">$l</p>\n} }
    my $par = $x->{par} ne '' ? qq{ <span class="par">◊ $x->{par}</span>} : '';
    # Учебное слово (°): курс отступает от словаря ради узнаваемости, словарная форма рядом.
    my $deg = $x->{bs} ne '' ? '°' : '';
    my $bs  = $x->{bs} ne '' ? ' (словарная форма: ' . iel($x->{bs}) . ')' : '';
    $h .= '<p class="de">' . ie($x->{w}) . $deg . ' <span class="lat">(' . lat($x->{w} =~ s/[{}]//gr) . ')</span>' . qq{ <span class="gr">$x->{g}</span> $x->{ru}$bs$par</p>\n};
  }
  $h .= "</div>\n";
  # обратный указатель
  my @r;
  for my $x (@e) {
    for my $g (split /\s*(?:,|\s+\/\s+)\s*/, $x->{ru} =~ s/\([^)]*\)//gr) {
      $g =~ s/^\s+|\s+$//g; next if $g eq '' || $g =~ /^[-—]/;
      $g =~ s/^в курсе также\s+//i;
      push @r, [$g, $x->{w}];
    }
  }
  # Если разные латинские записи сливаются в кириллице, сохранить их различие.
  my %rendered;
  for my $p (@r) { $rendered{$p->[0] . "|" . cyr($p->[1])}{lat($p->[1])} = 1 }
  my $ix = qq{<p class="small">Указатель помогает найти перевод; пометы и условия употребления смотрите в словаре. Латинская запись показана при совпадении кириллицы разных форм.</p>\n<div class="reverse-index">\n};
  $letter = '';
  my %seen;
  for my $p (sort { sortkey($a->[0]) cmp sortkey($b->[0]) or $a->[0] cmp $b->[0] } @r) {
    next if $seen{"$p->[0]|$p->[1]"}++;
    my $l = uc substr($p->[0], 0, 1);
    if ($l ne $letter && $l =~ /[А-ЯЁ]/) {
      $ix .= "</div>\n" if $letter ne '';
      $letter = $l;
      $ix .= qq{<p class="dl">$l</p>\n<div class="index-columns">\n};
    }
    my $collision = scalar keys %{$rendered{$p->[0] . "|" . cyr($p->[1])}} > 1;
    $ix .= qq{<p class="de">$p->[0] — } . ($collision ? iel($p->[1]) : ie($p->[1])) . "</p>\n";
  }
  $ix .= "</div>\n" if $letter ne '';
  $ix .= "</div>\n";
  return ($h, $ix);
}

# ---------- сборка ----------
if (@ARGV && $ARGV[0] eq '--test') {
  shift @ARGV; binmode STDIN, ':encoding(UTF-8)';
  my @w = @ARGV ? @ARGV : map { chomp; $_ } <STDIN>;
  printf "%-22s %-24s %s\n", $_, cyr($_), lat($_) for @w;
  exit;
}
# режим Markdown: perl build.pl --md вход.md выход.md
# ([[...]] -> кириллица, [=...=] -> кириллица (латиница), [%...%] -> латиница; {...} -> **...**)
if (@ARGV && $ARGV[0] eq '--md') {
  my ($in, $out) = @ARGV[1, 2];
  open my $f, '<', $in or die "$in: $!"; my $t = do { local $/; <$f> }; close $f;
  my $plain = sub { (my $s = shift) =~ s/[{}]//g; $s };
  $t =~ s/\[=(.+?)=\]/cyr($1) . ' (*' . lat($plain->($1)) . '*)'/ge;
  $t =~ s/\[%(.+?)%\]/'*' . lat($plain->($1)) . '*'/ge;
  $t =~ s/\[\[(.+?)\]\]/cyr($1)/ge;
  $t =~ s{</?b>}{**}g;
  die "Неразобранная разметка: $1\n" if $t =~ /(\[\[.{0,30}|\[=.{0,30}|\[%.{0,30})/;
  open my $o, '>', $out or die "$out: $!"; print $o $t; close $o;
  print "OK: $out\n"; exit;
}
my $dir = dirname(__FILE__);
my $outfile = $ARGV[0] // "$dir/../MIE-kurs3.html";
opendir my $dh, $dir or die; my @parts = sort grep { /^\d\d.*\.html$/ } readdir $dh; closedir $dh;
my $body = '';
for my $p (@parts) { open my $f, '<', "$dir/$p" or die; local $/; $body .= <$f> . "\n" }

# ключи к упражнениям: <aside class="key" title="Урок N">...</aside> переносятся в приложение
my $keys = '';
$body =~ s{<aside class="key" title="([^"]*)">(.*?)</aside>}{ $keys .= qq{<h4>$1</h4>\n$2\n}; '' }gse;
$body =~ s/<!--KEYS-->/$keys/;

my ($dict, $index) = dictionary("$dir/dict.txt");
palatal_check($body);
$body =~ s/<!--DICT-->/$dict/;
$body =~ s/<!--INDEX-->/$index/;

$body =~ s/\@\@noun\|(\w+)\|([^|]+)\|(.*?)\@\@/noun_table($1,$2,$3)/ge;
$body =~ s/\@\@verb\|(\w+)\|([^|]+)\|(.*?)\@\@/verb_table($1,$2,$3)/ge;
$body =~ s/\[=(.+?)=\]/iel($1)/ge;
$body =~ s/\[%(.+?)%\]/lato($1)/ge;
$body =~ s/\[\[(.+?)\]\]/ie($1)/ge;

# В читательской версии словарь и грамматика — разделы одного издания.
# Рабочую аббревиатуру БС не переносим в печатный текст.
$body =~ s/\bВ БС\b/В словаре/g;
$body =~ s/\bв БС\b/в словаре/g;
$body =~ s/\bиз БС\b/из словаря/g;
$body =~ s/\bпо БС\b/по словарю/g;
$body =~ s/\bс БС\b/со словарём/g;
$body =~ s/\bк БС\b/к словарю/g;
$body =~ s/\bот БС\b/от словаря/g;
$body =~ s/\b(форма|Форма|формы|форм|форму|формам|лемма|леммы|лемм|лемму|лемме|заголовок|заголовка|заголовку|заголовке|заголовки|заголовкам|строке|строкой|слове|прилагательное|помета|пометы|род|рода|роду|норма|нормы|образец|статья|статье|данные|данным|разговорнику|разговорнике|указателе) БС\b/$1 словаря/g;
$body =~ s/Большого словаря MIE/словаря MIE/g;
$body =~ s/Большом словаре MIE/словаре MIE/g;
$body =~ s/Большой словарь MIE/словарь MIE/g;
$body =~ s/Большого словаря/словаря/g;
$body =~ s/Большом словаре/словаре/g;
$body =~ s/Большой словарь/словарь/g;
$body =~ s/\bБС\b/словарь/g;
$body =~ s{([.!?]\s+)словарь\b}{$1Словарь}g;
$body =~ s{(>\s*)словарь\b}{$1Словарь}g;

# Оглавление: короткие подписи только в ссылках, полные заголовки не меняются.
my @toc_short = (
  'Вступление. Предисловие', 'Часть I. Звуки и письмо',
  'Урок 1. Гласные и дифтонги', 'Урок 2. Согласные',
  'Урок 3. Сжатие и ударение', 'Урок 4. Корень и аблаут',
  'Часть II. Первые шаги', 'Урок 5. «Быть» и местоимения',
  'Урок 6. Тематические глаголы', 'Урок 7. Первые падежи',
  'Урок 8. Второе склонение', 'Часть III. Имя',
  'Урок 9. Первое склонение', 'Урок 10. Прилагательные',
  'Урок 11. Падежи и предлоги', 'Урок 12. i- и u-основы',
  'Урок 13. r- и n-основы', 'Урок 14. s- и корневые основы',
  'Урок 15. Личные местоимения', 'Урок 16. Указательные и вопросительные',
  'Урок 17. Числительные', 'Урок 18. Сравнение и двойственное',
  'Часть IV. Глагол', 'Урок 19. Атематические глаголы',
  'Урок 20. Медиальный залог', 'Урок 21. Имперфект и аорист',
  'Урок 22. Перфект и будущее', 'Урок 23. Наклонения',
  'Урок 24. Причастия и инфинитив', 'Часть V. Слова и тексты',
  'Урок 25. Словообразование', 'Урок 26. Сложное предложение',
  'Хрестоматия. Тексты', 'Приложения',
  'Приложение А. Сводные таблицы', 'Приложение Б. Ключи',
  'Приложение В. Словарь MIE–русский', 'Приложение Г. Русско-MIE указатель',
  'Приложение Д. Латиница и кириллица MIE', 'Приложение Е. Источники'
);
my @toc_rows; my $n = 0;
$body =~ s{<(h1|h2)( class="[^"]*")?>(.*?)</\1>}{
  my ($tag, $cls, $txt) = ($1, $2 // '', $3); $n++;
  die "Нет краткой подписи оглавления для заголовка $n\n" unless defined $toc_short[$n-1];
  my $plain = $toc_short[$n-1];
  push @toc_rows, $tag eq 'h1' ? qq{<li class="tp"><a href="#s$n">$plain</a></li>\n} : qq{<li><a href="#s$n">$plain</a></li>\n};
  qq{<$tag$cls id="s$n">$txt</$tag>}
}ge;
die "Число заголовков и кратких подписей не совпадает\n" unless $n == @toc_short;
# Приложение Ж уже имеет постоянный id, поэтому не попадает в общий обход.
die "Не найдено приложение Ж\n" unless $body =~ /id="app-notes"/;
push @toc_rows, qq{<li><a href="#app-notes">Приложение Ж. Пояснения</a></li>\n};
my $split = int((@toc_rows + 1) / 2);
my $toc = qq{<div class="course-toc"><div class="toc-columns"><ul class="toc">\n};
$toc .= join '', @toc_rows[0 .. $split - 1];
$toc .= "</ul>\n<ul class=\"toc\">\n";
$toc .= join '', @toc_rows[$split .. $#toc_rows];
$toc .= "</ul></div></div>\n";
$body =~ s/<!--TOC-->/$toc/;

die "Неразобранная разметка: $1\n" if $body =~ /(\[\[.{0,30}|\[=.{0,30}|\@\@.{0,30})/;

# Подпись таблицы — отдельным абзацем перед ней: <caption> ограничен шириной таблицы,
# и у узких таблиц подпись переносилась раньше края полосы.
$body =~ s{<table\b([^>]*)>\s*<caption>(.*?)</caption>}{<p class="tcap">$2</p>\n<table$1>}gs;

open my $tf, '<', "$dir/head.inc" or die; my $head = do { local $/; <$tf> };
open my $o, '>', $outfile or die;
print $o $head, $body, "</body>\n</html>\n";
close $o or die "Ошибка записи $outfile: $!";
if (!$ENV{MIE_KEEP_EXPLICIT_ACCENTS}) {
  system('python3', "$dir/thin_display_accents.py", $outfile) == 0 or die "Не удалось применить правило ударения: $?";
}
print "OK: $outfile, частей: ", scalar(@parts), ", символов до упрощения: ", length($head . $body), "\n";

# режим проверки: perl build.pl --test "строка"
