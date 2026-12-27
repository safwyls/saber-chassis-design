# Draw every page of a PDF as PNG so the layout can be checked by eye. Needs Windows PowerShell 5.1 (powershell.exe), not pwsh:
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File pdf_pages.ps1 -Pdf C:\full\path\guide.pdf -OutDir C:\full\path\pages
param([Parameter(Mandatory)][string]$Pdf, [Parameter(Mandatory)][string]$OutDir, [int]$Width = 1100)
$ErrorActionPreference = 'Stop'
$Pdf = (Resolve-Path $Pdf).Path
$null = New-Item -ItemType Directory -Force $OutDir
$OutDir = (Resolve-Path $OutDir).Path
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$ops = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$gen = ($ops | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$act = ($ops | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Wait-Op($op, $type) { $task = $gen.MakeGenericMethod($type).Invoke($null, @($op)); $task.Wait(); $task.Result }
$file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Pdf)) ([Windows.Storage.StorageFile])
$doc = Wait-Op ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
for ($i = 0; $i -lt $doc.PageCount; $i++) {
  $pg = $doc.GetPage($i); $st = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  $o = New-Object Windows.Data.Pdf.PdfPageRenderOptions; $o.DestinationWidth = $Width
  $act.Invoke($null, @($pg.RenderToStreamAsync($st, $o))).Wait()
  $in = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($st.GetInputStreamAt(0))
  $f = [System.IO.File]::Create((Join-Path $OutDir ("p{0:d2}.png" -f ($i + 1)))); $in.CopyTo($f); $f.Close(); $in.Close(); $pg.Dispose()
}
"$($doc.PageCount) pages in $OutDir"
