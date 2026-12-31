param([Parameter(Mandatory=$true)][string]$ManualDir)
# Run with Windows PowerShell 5.1, not PowerShell 7.
$ErrorActionPreference='Stop'
if($PSVersionTable.PSEdition -ne 'Desktop'){throw 'Use Windows PowerShell 5.1'}
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
[void][Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
[void][Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$asTask=([System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1})[0]
function Await($operation,$type){$t=$asTask.MakeGenericMethod($type).Invoke($null,@($operation));if(!$t.Wait(20000)){throw "WinRT operation timeout"};$t.Result}
$action=([System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object {$_.Name -eq 'AsTask' -and !$_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'})[0]
$root=(Resolve-Path -LiteralPath $ManualDir).Path
foreach($f in Get-ChildItem -LiteralPath $root -Filter '*.pdf'){
 try{
 $file=Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
 $pdf=Await ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
 $page=$pdf.GetPage(0)
 $stream=[Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
 try {$t=$action.Invoke($null,@($page.RenderToStreamAsync($stream)));if(!$t.Wait(20000)){throw 'Render timeout'};[pscustomobject]@{name=$f.Name;pages=$pdf.PageCount;first_page_render_bytes=$stream.Size;status='PASS'}}finally{$page.Dispose();$stream.Dispose()}
 }catch{[pscustomobject]@{name=$f.Name;status='FAIL';error=$_.Exception.Message}}
}