param([Parameter(Mandatory=$true)][string]$PayloadDir,[Parameter(Mandatory=$true)][string]$ZipPath)
$ErrorActionPreference='Stop'
$p=(Resolve-Path -LiteralPath $PayloadDir).Path
$zip=[IO.Path]::GetFullPath($ZipPath)
$manifest=Join-Path $p 'payload-manifest.json'
if(Test-Path -LiteralPath $zip){throw 'Archive already exists; use a new filename.'}
$rows=@(Get-Content -LiteralPath $manifest -Raw|ConvertFrom-Json)
$allowed=@('Ariadne.exe','runtime/ariadne_cpp.exe','runtime/libcurl-x64.dll','runtime/llama-blood-server.exe','models/Qwen3-4B-Q4_K_M.gguf','cards.json','OPEN-ME.txt')
if($rows.Count -ne $allowed.Count -or @($rows.path|Select-Object -Unique).Count -ne $rows.Count){throw 'Unexpected build manifest; start from a fresh build.'}
foreach($row in $rows){if($row.path -cnotin $allowed){throw 'Unexpected manifest path.'};$f=Join-Path $p $row.path;if((Get-Item -LiteralPath $f).Length -ne $row.bytes -or (Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256){throw "Payload integrity failure: $($row.path)"}}
$cards=Get-Content -LiteralPath (Join-Path $p 'cards.json') -Raw|ConvertFrom-Json
$sb=[Text.StringBuilder]::new()
[void]$sb.AppendLine('ARIADNE FIELD EDITION - OFFLINE STARTER HANDBOOK')
[void]$sb.AppendLine('Dated source-linked reference summaries, not an exhaustive manual or substitute for local authorities and qualified help.')
foreach($c in $cards){[void]$sb.AppendLine();[void]$sb.AppendLine(('=== '+$c.Category+' | '+$c.Title+' ==='));[void]$sb.AppendLine($c.Body);[void]$sb.AppendLine(('IMPORTANT LIMIT: '+$c.Boundary));[void]$sb.AppendLine(('SOURCE: '+$c.Source+' '+$c.Url+' | checked '+$c.Reviewed))}
$handbook=Join-Path $p 'Knowledge-Handbook.txt'
if(Test-Path -LiteralPath $handbook){throw 'Handbook already exists; use a fresh build.'}
[IO.File]::WriteAllText($handbook,$sb.ToString(),[Text.UTF8Encoding]::new($false))
$rows+= [pscustomobject]@{path='Knowledge-Handbook.txt';bytes=(Get-Item -LiteralPath $handbook).Length;sha256=(Get-FileHash -LiteralPath $handbook -Algorithm SHA256).Hash.ToLowerInvariant()}
$rows|ConvertTo-Json -Depth 4|Set-Content -LiteralPath $manifest -Encoding UTF8
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$z=[IO.Compression.ZipFile]::Open($zip,[IO.Compression.ZipArchiveMode]::Create)
try{
 foreach($row in $rows){$f=Join-Path $p $row.path;[void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z,$f,$row.path,[IO.Compression.CompressionLevel]::NoCompression)}
 [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z,$manifest,'payload-manifest.json',[IO.Compression.CompressionLevel]::NoCompression)
}finally{$z.Dispose()}
$z=[IO.Compression.ZipFile]::OpenRead($zip)
try{
 if($z.Entries.Count -ne ($rows.Count+1)){throw 'Unexpected archive entries'}
 foreach($row in $rows){$e=$z.GetEntry($row.path);if($null -eq $e -or $e.Length -ne $row.bytes){throw "Incorrect archive entry: $($row.path)"};$stream=$e.Open();$sha=[Security.Cryptography.SHA256]::Create();try{$hash=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant();if($hash -ne $row.sha256){throw "Package archive digest mismatch: $($row.path)"}}finally{$stream.Dispose();$sha.Dispose()}}
 if($null -eq $z.GetEntry('payload-manifest.json')){throw 'Archive manifest missing'}
}finally{$z.Dispose()}
[pscustomobject]@{status='PASS';bytes=(Get-Item -LiteralPath $zip).Length;archive_sha256=(Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant();verified_entries=$rows.Count;scope='Local portable archive; not release certification'}|ConvertTo-Json -Depth 4
