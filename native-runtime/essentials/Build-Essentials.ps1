param(
 [Parameter(Mandatory=$true)][ValidateSet('full','mini')][string]$Variant,
 [Parameter(Mandatory=$true)][string]$InputRoot,
 [Parameter(Mandatory=$true)][string]$Compiler,
 [Parameter(Mandatory=$true)][string]$Icon,
 [Parameter(Mandatory=$true)][string]$PriorRuntime,
 [Parameter(Mandatory=$true)][string]$OutputDir
)
$ErrorActionPreference='Stop'
$here=$PSScriptRoot
$out=[IO.Path]::GetFullPath($OutputDir)
if(Test-Path -LiteralPath $out){throw 'Refuse to overwrite existing installation'}
$lock=Get-Content -LiteralPath (Join-Path $here 'asset-lock.json') -Raw|ConvertFrom-Json
$spec=$lock.variants.$Variant
function CheckedCopy($src,$dest,$hash){
 if((Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw "Input integrity failure: $([IO.Path]::GetFileName($src))"}
 Copy-Item -LiteralPath $src -Destination $dest
 if((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw "Copy integrity failure: $([IO.Path]::GetFileName($dest))"}
}
New-Item -ItemType Directory -Path $out|Out-Null
foreach($dir in @('cpu','kiwix','knowledge','models','runtime','manuals')){New-Item -ItemType Directory -Path (Join-Path $out $dir)|Out-Null}
foreach($row in $lock.cpu){CheckedCopy (Join-Path (Join-Path $InputRoot 'llama-cpu') $row.name) (Join-Path (Join-Path $out 'cpu') $row.name) $row.sha256}
foreach($row in $lock.kiwix){CheckedCopy (Join-Path (Join-Path $InputRoot 'kiwix') $row.name) (Join-Path (Join-Path $out 'kiwix') $row.name) $row.sha256}
foreach($row in $lock.manuals){CheckedCopy (Join-Path (Join-Path $InputRoot 'manuals') $row.name) (Join-Path (Join-Path $out 'manuals') $row.name) $row.sha256}
foreach($row in $lock.client){CheckedCopy (Join-Path $PriorRuntime $row.name) (Join-Path (Join-Path $out 'runtime') $row.name) $row.sha256}
CheckedCopy (Join-Path (Join-Path $InputRoot 'downloads') $spec.archiveSource) (Join-Path (Join-Path $out 'knowledge') ($spec.book+'.zim')) $spec.bookhash
CheckedCopy (Join-Path (Join-Path $InputRoot 'downloads') $spec.modelSource) (Join-Path (Join-Path $out 'models') $spec.model) $spec.modelhash
$fw=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$references=@('System.dll','System.Core.dll','System.Xaml.dll','System.Web.Extensions.dll','WPF\WindowsBase.dll','WPF\PresentationCore.dll','WPF\PresentationFramework.dll','WPF\UIAutomationTypes.dll','WPF\UIAutomationProvider.dll')|ForEach-Object{Join-Path $fw $_}
$cards=Join-Path $here 'cards.json'
$exe=Join-Path $out 'Ariadne.exe'
$argsList=@('/nologo','/target:winexe','/platform:x64','/optimize+','/warnaserror+','/langversion:7.3',"/out:$exe","/win32icon:$Icon","/resource:$cards,Ariadne.Knowledge.cards.json")+($references|ForEach-Object{"/reference:$_"})+@((Join-Path $here 'AriadneEssentials.cs'),(Join-Path $here 'KnowledgeVault.cs'),(Join-Path $here 'ArchiveReader.cs'),(Join-Path $here 'EvidenceCheck.cs'),(Join-Path $here ("PinnedAssets-"+$Variant+".cs")))
& $Compiler @argsList
if($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $exe)){throw 'Compile failed'}
Copy-Item -LiteralPath $cards -Destination (Join-Path $out 'cards.json')
foreach($n in @('OPEN-ME.txt','THIRD-PARTY-NOTICES.txt','asset-lock.json')){Copy-Item -LiteralPath (Join-Path $here $n) -Destination (Join-Path $out $n)}
$sb=[Text.StringBuilder]::new();[void]$sb.AppendLine('ARIADNE FIELD ESSENTIALS - SOURCE LINKED STARTER HANDBOOK')
foreach($c in (Get-Content -LiteralPath $cards -Raw|ConvertFrom-Json)){[void]$sb.AppendLine(" ");[void]$sb.AppendLine(('=== '+$c.Category+' | '+$c.Title+' ==='));[void]$sb.AppendLine($c.Body);[void]$sb.AppendLine(('LIMIT: '+$c.Boundary));[void]$sb.AppendLine(('SOURCE: '+$c.Source+' '+$c.Url+' | checked '+$c.Reviewed))}
[IO.File]::WriteAllText((Join-Path $out 'Knowledge-Handbook.txt'),$sb.ToString(),[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $out -Recurse -File|ForEach-Object {[pscustomobject]@{path=$_.FullName.Substring($out.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}})
$rows|ConvertTo-Json -Depth 4|Set-Content -LiteralPath (Join-Path $out 'payload-manifest.json') -Encoding UTF8
[pscustomobject]@{status='BUILT';variant=$Variant;bytes=($rows|Measure-Object -Property bytes -Sum).Sum;files=$rows.Count}|ConvertTo-Json