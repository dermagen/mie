param([string]$Pdf, [string]$Out, [int]$Cols = 6, [int]$Rows = 3, [int]$W = 330, [int]$From = 1, [int]$To = 0)
# PDF -> contact sheets via the Windows built-in renderer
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
function Wait-Act($a) { $asAct.Invoke($null, @($a)).Wait() }
$file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Pdf)) ([Windows.Storage.StorageFile])
$doc = Wait-Op ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
if ($To -le 0 -or $To -gt $doc.PageCount) { $To = $doc.PageCount }
$H = [int]($W * 1.5); $per = $Cols * $Rows; $n = 0; $sheet = $null
for ($p = $From; $p -le $To; $p++) {
  if ($n % $per -eq 0) {
    $bmp = New-Object System.Drawing.Bitmap (($W + 8) * $Cols), (($H + 8) * $Rows)
    $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::Gray); $first = $p
  }
  $page = $doc.GetPage($p - 1); $st = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  $o = New-Object Windows.Data.Pdf.PdfPageRenderOptions; $o.DestinationWidth = $W
  Wait-Act ($page.RenderToStreamAsync($st, $o))
  $img = [System.Drawing.Image]::FromStream([System.IO.WindowsRuntimeStreamExtensions]::AsStream($st))
  $g.DrawImage($img, ($n % $Cols) * ($W + 8) + 4, [math]::Floor(($n % $per) / $Cols) * ($H + 8) + 4, $W, $H)
  $img.Dispose(); $page.Dispose(); $n++
  if ($n % $per -eq 0 -or $p -eq $To) { $f = '{0}-{1:d3}.png' -f $Out, $first; $bmp.Save($f); $g.Dispose(); $bmp.Dispose(); $f }
}
