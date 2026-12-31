param([Parameter(Mandatory=$true)][string]$PayloadDir,[Parameter(Mandatory=$true)][string]$ZipPath)
$ErrorActionPreference='Stop'
$p=(Resolve-Path -LiteralPath $PayloadDir).Path
$zip=[IO.Path]::GetFullPath($ZipPath)
if(Test-Path -LiteralPath $zip){throw 'Archive already exists'}
$mf=Join-Path $p 'payload-manifest.json'
$rows=@(Get-Content -LiteralPath $mf -Raw|ConvertFrom-Json)
if($rows.Count -lt 10 -or @($rows.path|Select-Object -Unique).Count -ne $rows.Count){throw 'Manifest invalid'}
foreach($r in $rows){
 if($r.path -notmatch '^(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+$' -or $r.path.Split('/') -contains '..' -or $r.path.Split('/') -contains '.'){throw 'Bad manifest path'}
 $f=Join-Path $p $r.path
 if((Get-Item -LiteralPath $f).Length -ne $r.bytes -or (Get-FileHash -LiteralPath $f).Hash.ToLowerInvariant() -ne $r.sha256){throw "Digest mismatch $($r.path)"}
}
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$z=[IO.Compression.ZipFile]::Open($zip,[IO.Compression.ZipArchiveMode]::Create)
try{foreach($r in $rows){$level=if($r.path.EndsWith('.zim')){[IO.Compression.CompressionLevel]::NoCompression}else{[IO.Compression.CompressionLevel]::Optimal};[void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z,(Join-Path $p $r.path),$r.path,$level)};[void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z,$mf,'payload-manifest.json',[IO.Compression.CompressionLevel]::Optimal)}finally{$z.Dispose()}
$z=[IO.Compression.ZipFile]::OpenRead($zip)
try{if($z.Entries.Count -ne $rows.Count+1){throw 'Archive entry count mismatch'};foreach($r in $rows){$e=$z.GetEntry($r.path);if($null -eq $e -or $e.Length -ne $r.bytes){throw 'Wrong archive entry'};$s=$e.Open();$hash=[Security.Cryptography.SHA256]::Create();try{$h=[BitConverter]::ToString($hash.ComputeHash($s)).Replace('-','').ToLowerInvariant();if($h -ne $r.sha256){throw 'Archive digest mismatch'}}finally{$s.Dispose();$hash.Dispose()}}}finally{$z.Dispose()}
$bytes=(Get-Item -LiteralPath $zip).Length
[pscustomobject]@{status='PASS';verified_entries=$rows.Count;bytes=$bytes;sha256=(Get-FileHash -LiteralPath $zip).Hash.ToLowerInvariant();under_decimal_2gb=($bytes -lt 2000000000);under_github_2gib=($bytes -lt 2147483648)}|ConvertTo-Json