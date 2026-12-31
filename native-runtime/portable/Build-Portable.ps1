param(
 [Parameter(Mandatory=$true)][string]$DesktopSource,
 [Parameter(Mandatory=$true)][string]$Compiler,
 [Parameter(Mandatory=$true)][string]$Icon,
 [Parameter(Mandatory=$true)][string]$Server,
 [Parameter(Mandatory=$true)][string]$Client,
 [Parameter(Mandatory=$true)][string]$CurlDll,
 [Parameter(Mandatory=$true)][string]$Model,
 [Parameter(Mandatory=$true)][string]$OutputDir
)
$ErrorActionPreference='Stop'
$here=$PSScriptRoot
$dest=[IO.Path]::GetFullPath($OutputDir)
if(Test-Path -LiteralPath $dest){throw "Use a new output directory; no existing installation will be overwritten."}
$expected=@(
 @{path=$Server;name='llama-blood-server.exe';hash='92d61c34c29e9d5252ef6fc0721b1df6409d296b4d579bcaac423054b1ef0b1d'},
 @{path=$Client;name='ariadne_cpp.exe';hash='5d0ab64d9ad20e7d22f77d580e76ff90316c877e133e7519f18a1a1e91026a5b'},
 @{path=$CurlDll;name='libcurl-x64.dll';hash='7db229f43ec39f070b92b97e4504358d6e4666edae54dcf2b2a5c3fc79ae62e6'},
 @{path=$Model;name='Qwen3-4B-Q4_K_M.gguf';hash='7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'}
)
foreach($a in $expected){if((Get-FileHash -LiteralPath $a.path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $a.hash){throw "Unqualified input $($a.name)"}}
$src=[IO.File]::ReadAllText((Resolve-Path -LiteralPath $DesktopSource).Path)
function Replace-One([string]$text,[string]$old,[string]$new){
 if([regex]::Matches($text,[regex]::Escape($old)).Count -ne 1){throw "Desktop source has drifted: review the patch manually."}
 return $text.Replace($old,$new)
}
$src=Replace-One $src 'Path.Combine(root,"..","..","Ariadne-Blood-Upstream","llama-blood-server.exe")' 'Path.Combine(root,"runtime","llama-blood-server.exe")'
$src=Replace-One $src 'Path.Combine(root,"..","ariadne-cpp-win-x64","ariadne_cpp.exe")' 'Path.Combine(root,"runtime","ariadne_cpp.exe")'
$src=Replace-One $src 'Path.Combine(root,"..","models","Qwen3-4B-Q4_K_M.gguf")' 'Path.Combine(root,"models","Qwen3-4B-Q4_K_M.gguf")'
$anchor='top.Children.Add(Label("WORKSPACE",11,Muted,true,new Thickness(2,24,0,8)));'
$inject=@'
var vaultButton=Btn("Knowledge Vault",Accent,Brushes.White);
vaultButton.Margin=new Thickness(0,12,0,0);top.Children.Add(vaultButton);
vaultButton.Click+=(s,e)=>{try{new VaultWindow{Owner=this}.ShowDialog();}catch(Exception ex){MessageBox.Show(ex.Message,"Reference library unavailable");}};
'@
$src=Replace-One $src $anchor ($inject+[Environment]::NewLine+$anchor)
$src=Replace-One $src 'if(args.Length==1&&args[0]=="--self-test"){' @'
if(args.Length==1&&args[0]=="--vault-self-test")return KnowledgeVault.SelfTest(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"vault-selftest.json"));
if(args.Length==0||(args.Length==1&&args[0]=="--library")){
                try{
                    var app=new Application();
                    VaultWindow home=null;
                    Action openChat=null;
                    if(args.Length==0)openChat=()=>{
                        try{
                            var root=AppDomain.CurrentDomain.BaseDirectory;
                            foreach(var path in new[]{"runtime/llama-blood-server.exe","runtime/ariadne_cpp.exe","runtime/libcurl-x64.dll","models/Qwen3-4B-Q4_K_M.gguf"})
                                if(!File.Exists(Path.Combine(root,path)))throw new InvalidOperationException("Optional local AI is not installed. The reference library remains available.");
                            using(var backend=new Backend()){new AriadneWindow(backend){Owner=home}.ShowDialog();}
                        }catch(Exception ex){MessageBox.Show(home,ex.Message,"Local AI unavailable",MessageBoxButton.OK,MessageBoxImage.Information);}
                    };
                    home=new VaultWindow(new KnowledgeVault(),openChat);
                    app.Run(home);return 0;
                }catch(Exception ex){MessageBox.Show(ex.Message,"Ariadne Knowledge Vault");return 1;}
            }
if(args.Length==1&&args[0]=="--self-test"){
'@
$src=Replace-One $src 'if(args.Length!=0)return 2;' 'return 2; // Unknown command-line arguments are rejected.'
$src=Replace-One $src 'try{using(var backend=new Backend()){var app=new Application();app.Run(new AriadneWindow(backend));}return 0;}' ''
$src=Replace-One $src 'catch(Exception e){MessageBox.Show("Ariadne could not open: "+e.Message,"Ariadne",MessageBoxButton.OK,MessageBoxImage.Error);return 1;}' ''
$src=Replace-One $src 'What are we working on?' 'What do you need to know?'
$src=Replace-One $src 'Ask a question, explore a concept, or get a second perspective. The Blood engine starts only when you send your first message.' 'Open Knowledge Vault for instant offline references, or ask the local AI below. The Blood engine starts only when you send a message.'
$fw=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$references=@('System.dll','System.Core.dll','System.Xaml.dll','System.Web.Extensions.dll','WPF\WindowsBase.dll','WPF\PresentationCore.dll','WPF\PresentationFramework.dll','WPF\UIAutomationTypes.dll','WPF\UIAutomationProvider.dll')|ForEach-Object{Join-Path $fw $_}
foreach($r in $references){if(!(Test-Path -LiteralPath $r)){throw "Missing .NET Framework assembly: $r"}}
New-Item -ItemType Directory -Path $dest|Out-Null
$stage=Join-Path $dest 'build-source'
New-Item -ItemType Directory -Path $stage,(Join-Path $dest 'runtime'),(Join-Path $dest 'models')|Out-Null
$generated=Join-Path $stage 'AriadnePortable.cs'
[IO.File]::WriteAllText($generated,$src,[Text.UTF8Encoding]::new($false))
$exe=Join-Path $dest 'Ariadne.exe'
$source=Join-Path $here 'KnowledgeVault.cs'
$data=Join-Path $here 'cards.json'
$argsList=@('/nologo','/target:winexe','/platform:x64','/optimize+','/warnaserror+','/langversion:7.3',"/out:$exe","/win32icon:$Icon","/resource:$data,Ariadne.Knowledge.cards.json") + ($references|ForEach-Object{"/reference:$_"}) + @($generated,$source)
& $Compiler @argsList
if($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $exe)){throw 'Failed to compile portable shell'}
foreach($a in $expected){
 $sub=if($a.name.EndsWith('.gguf')){'models'}else{'runtime'}
 $to=Join-Path (Join-Path $dest $sub) $a.name
 Copy-Item -LiteralPath $a.path -Destination $to
 if((Get-FileHash -LiteralPath $to -Algorithm SHA256).Hash.ToLowerInvariant() -ne $a.hash){throw "Copy verification failed for $($a.name)"}
}
Copy-Item -LiteralPath $data -Destination (Join-Path $dest 'cards.json')
Copy-Item -LiteralPath (Join-Path $here 'OPEN-ME.txt') -Destination (Join-Path $dest 'OPEN-ME.txt')
$receipt=Get-ChildItem -LiteralPath $dest -Recurse -File|Where-Object {$_.FullName -notlike "$stage\*"}|ForEach-Object{[pscustomobject]@{path=$_.FullName.Substring($dest.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}}
$receipt|ConvertTo-Json -Depth 4|Set-Content -LiteralPath (Join-Path $dest 'payload-manifest.json') -Encoding UTF8
Write-Output "Built verified local portable payload in $dest. Run Ariadne.exe --vault-self-test and --self-test."
