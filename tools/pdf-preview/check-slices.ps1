param([string]$Pdf, [int]$W = 400, [double]$TopMm = 16)
# Finds text lines cut in half at page breaks: the remainder of such a line sits exactly at the
# top edge of the text block, above where normal text starts. Exit text: "slices: N of M pages".
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName System.Drawing
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
[void][Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$ext = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asOp = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asAct = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Wait-Op($op, $type) { $t = $asOp.MakeGenericMethod($type).Invoke($null, @($op)); $t.Wait(); $t.Result }
$file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path $Pdf).Path)) ([Windows.Storage.StorageFile])
$doc = Wait-Op ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
$found = 0
for ($p = 1; $p -le $doc.PageCount; $p++) {
  $page = $doc.GetPage($p - 1); $st = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  $o = New-Object Windows.Data.Pdf.PdfPageRenderOptions; $o.DestinationWidth = $W
  $asAct.Invoke($null, @($page.RenderToStreamAsync($st, $o))).Wait()
  $img = [System.Drawing.Bitmap][System.Drawing.Image]::FromStream([System.IO.WindowsRuntimeStreamExtensions]::AsStream($st))
  $iw = $img.Width; $px = $iw / 152.4  # real width: Windows applies the display scale
  $y0 = [int][math]::Floor($TopMm * $px); $max = 0
  foreach ($y in ($y0 - 1), $y0) {
    $dark = 0
    for ($x = [int](15 * $px); $x -lt $iw - 15 * $px; $x++) { if ($img.GetPixel($x, $y).GetBrightness() -lt 0.6) { $dark++ } }
    if ($dark -gt $max) { $max = $dark }
  }
  if ($max -gt 20 -and $max -lt 0.5 * $iw) { $found++; "p. $p : line cut at the top, $max px" }
  $img.Dispose(); $page.Dispose()
}
"slices: $found of $($doc.PageCount) pages"
