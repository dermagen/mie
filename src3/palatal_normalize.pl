#!/usr/bin/perl
# Использование: perl src3/palatal_normalize.pl src3
# После изменения колонки «корень ҫз» в dict.txt приводит регистр K/G/Gh во всех текстах к решению словаря.
# Шаг 4б: учебные буквы ҫ/з/з̣. В рабочей записи заглавные K, G, Gh остаются только у выбранных корней,
# у остальных палатальных — строчные k, g, gh; у выбранных корней строчные поднимаются до заглавных.
use strict; use warnings; use utf8; binmode STDOUT, ':utf8';
our @ROOTS;
my $src = shift;
open my $dh, "<:utf8", "$src/dict.txt" or die;
while (<$dh>) { chomp; next if /^#/ || !/ \| /; my @x = split / \| /, $_, -1; push @ROOTS, map { [$_] } grep { length } split /,\s*/, ($x[5] // '') }
close $dh;
sub slurp { my $f = shift; open my $h, '<:utf8', $f or die "$f: $!"; local $/; my $t = <$h>; close $h; $t }
sub spit  { my ($f, $t) = @_; open my $h, '>:utf8', $f or die "$f: $!"; print $h $t; close $h }

# Подготовленные образцы: (регэксп по нормализованной строке, позиции палатальных в образце)
my @PAT;
for my $r (@ROOTS) {
  my ($anchor_s, $body, $anchor_e) = $r->[0] =~ /^(\^?)(.*?)(\$?)$/;
  my @pos; my $norm = '';
  for my $i (0 .. length($body) - 1) {
    my $c = substr($body, $i, 1);
    if ($c eq 'K' || $c eq 'G') { push @pos, length $norm; $norm .= lc $c } else { $norm .= $c }
  }
  my $re = ($anchor_s ? '^' : '') . quotemeta($norm) . ($anchor_e ? '$' : '');
  push @PAT, [qr/$re/, \@pos, $r->[0]];
}
my (%up, %down, %used);
sub token {
  my $w = shift;
  my @ch = split //, $w;
  # нормализация: убрать ' { } ^ ~, K->k, G->g; запомнить исходные индексы
  my ($n, @map) = ('');
  for my $i (0..$#ch) {
    my $c = $ch[$i];
    next if $c =~ /['{}^~]/;
    $n .= ($c eq 'K' ? 'k' : $c eq 'G' ? 'g' : $c); push @map, $i;
  }
  my %flag;
  for my $p (@PAT) {
    while ($n =~ /$p->[0]/g) {
      my $st = $-[0];
      $flag{$map[$st + $_]} = 1 for @{$p->[1]};
      $used{$p->[2]}++;
      pos($n) = $st + 1;
    }
  }
  my $changed = 0;
  for my $i (0..$#ch) {
    my $c = $ch[$i];
    if ($flag{$i} && ($c eq 'k' || $c eq 'g')) { $ch[$i] = uc $c; $changed = 1 }
    elsif (!$flag{$i} && ($c eq 'K' || $c eq 'G')) { $ch[$i] = lc $c; $changed = 1 }
  }
  my $o = join '', @ch;
  if ($changed) { ($o =~ /[KG]/ ? $up{"$w → $o"} : $down{"$w → $o"})++ }
  return $o;
}
sub conv { my $s = shift; $s =~ s/([\^]?[A-Za-zə'~{}]+)/token($1)/ge; $s }
for my $f (glob("$src/*.html"), "$src/dict.txt") {
  my $t = slurp($f); my $o = $t;
  $t =~ s/(\[\[)(.*?)(\]\])/$1.conv($2).$3/ge;
  $t =~ s/(\[=)(.*?)(=\])/$1.conv($2).$3/ge;
  $t =~ s/(\[%)(.*?)(%\])/$1.conv($2).$3/ge;
  $t =~ s/(@@(?:noun|verb)\|\w+\|)([^|]*)/$1.conv($2)/ge;
  if ($f =~ /dict\.txt$/) { $t =~ s/^([^|#\n]+)/conv($1)/gme }
  spit($f, $t) if $t ne $o;
}
print "ПОДНЯТО/ОСТАВЛЕНО заглавными:\n", map("  $_ ×$up{$_}\n", sort keys %up);
print "ОПУЩЕНО в строчные:\n", map("  $_ ×$down{$_}\n", sort keys %down);
print "Корни без употреблений: ", join(', ', grep { !$used{$_} } map { $_->[0] } @ROOTS), "\n";
