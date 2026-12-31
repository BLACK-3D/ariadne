using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Automation;
using System.Windows.Media;

namespace AriadneDesktop {
 internal sealed class ArticleHit { public string Title{get;set;} public string Path{get;set;} public bool FullText{get;set;} public override string ToString(){return FullText?Title+"  [article text]":Title;} }
 internal sealed class ArchiveReader:IDisposable {
  const int Port=11898;
  readonly object gate=new object(); Process proc; bool disposed; readonly string root=AppDomain.CurrentDomain.BaseDirectory;
  internal static string CleanHtml(string value){
   if(value==null||value.Length>2000000)throw new InvalidOperationException("Article exceeds text preview limit.");
   var t=Regex.Replace(value,@"<(script|style|noscript|svg|iframe)\b[^>]*>[\s\S]*?</\1\s*>","",RegexOptions.IgnoreCase,TimeSpan.FromSeconds(2));
   t=Regex.Replace(t,@"</?(?:p|div|li|tr|h[1-6]|br|section|article|blockquote)\b[^>]*>","\n",RegexOptions.IgnoreCase,TimeSpan.FromSeconds(2));
   t=Regex.Replace(t,@"<[^>]*>","",RegexOptions.None,TimeSpan.FromSeconds(2));
   t=WebUtility.HtmlDecode(t);t=new string(t.Where(c=>!Char.IsControl(c)||c=='\n'||c=='\t').ToArray());
   return Regex.Replace(t,@"\n\s*\n\s*\n","\n\n",RegexOptions.None,TimeSpan.FromSeconds(2)).Trim();
  }
  internal static string ArticlePath(string path){
   if(String.IsNullOrWhiteSpace(path)||path.Length>1024||path.Contains("\\")||path.StartsWith("/")||path.Any(Char.IsControl))throw new ArgumentException("Invalid article path");
   string[] parts=path.Split('/');if(parts.Any(x=>x=="."||x==".."||x.Length==0))throw new ArgumentException("Invalid article path");
   return "/content/"+PinnedAssets.BookName+"/"+String.Join("/",parts.Select(Uri.EscapeDataString));
  }
  void Start(){
   if(disposed)throw new ObjectDisposedException("Archive");
   if(proc!=null&&!proc.HasExited&&Backend.OwnsListener(proc.Id,Port))return;
   Stop();
   PinnedAssets.VerifyKiwix(root);
   var book=Path.Combine(root,"knowledge",PinnedAssets.ArchiveFile);
   PinnedAssets.VerifyFile(book,PinnedAssets.ArchiveHash);
   var listener=new TcpListener(IPAddress.Loopback,Port);try{listener.Start();}catch(SocketException){throw new InvalidOperationException("Local encyclopedia port is busy. No request sent.");}finally{listener.Stop();}
   var exe=Path.Combine(root,"kiwix","kiwix-serve.exe");
   var args="--address=127.0.0.1 --port="+Port+" --attachToProcess="+Process.GetCurrentProcess().Id+" --nodatealiases \""+book+"\"";
   var psi=new ProcessStartInfo(exe,args){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=Path.GetDirectoryName(exe),RedirectStandardOutput=true,RedirectStandardError=true};
   foreach(string key in psi.EnvironmentVariables.Keys.Cast<string>().ToArray())if(!new[]{"SYSTEMROOT","WINDIR","TEMP","TMP","PATH"}.Contains(key,StringComparer.OrdinalIgnoreCase))psi.EnvironmentVariables.Remove(key);
   psi.EnvironmentVariables["PATH"]=Environment.SystemDirectory+";"+Path.GetDirectoryName(exe);
   proc=Process.Start(psi);if(proc==null)throw new InvalidOperationException("Encyclopedia process could not start");
   proc.OutputDataReceived+=(s,e)=>{};proc.ErrorDataReceived+=(s,e)=>{};proc.BeginOutputReadLine();proc.BeginErrorReadLine();
   try{var sw=Stopwatch.StartNew();while(sw.Elapsed.TotalSeconds<15){if(proc.HasExited)throw new InvalidOperationException("Encyclopedia process exited");if(Backend.OwnsListener(proc.Id,Port))return;Thread.Sleep(100);}throw new TimeoutException("Encyclopedia did not open.");}catch{Stop();throw;}
  }
  string Fetch(string endpoint,int maxBytes){
   if(proc==null||proc.HasExited||!Backend.OwnsListener(proc.Id,Port))throw new InvalidOperationException("Cannot verify owned local encyclopedia service");
   if(!endpoint.StartsWith("/",StringComparison.Ordinal)||endpoint.StartsWith("//",StringComparison.Ordinal))throw new ArgumentException("Invalid local endpoint");
   var req=(HttpWebRequest)WebRequest.Create("http://127.0.0.1:"+Port+endpoint);req.Proxy=null;req.AllowAutoRedirect=false;req.Timeout=6000;req.ReadWriteTimeout=6000;req.UserAgent="Ariadne Field Essentials";
   using(var res=(HttpWebResponse)req.GetResponse())using(var s=res.GetResponseStream())using(var output=new MemoryStream()){
    if(res.StatusCode!=HttpStatusCode.OK)throw new InvalidOperationException("Local encyclopedia response unavailable.");
    if(res.ContentLength>maxBytes)throw new InvalidOperationException("Reference exceeds text preview limit");
    byte[] buf=new byte[8192];int n;while((n=s.Read(buf,0,buf.Length))>0){if(output.Length+n>maxBytes)throw new InvalidOperationException("Reference exceeds text preview limit");output.Write(buf,0,n);}
    return Encoding.UTF8.GetString(output.ToArray());
   }
  }
  // Kiwix 4.0.0 emits plain XHTML search result links. We do not render it.
  // Only direct result-list anchors to the exact pinned archive are accepted.
  internal static List<ArticleHit> ParseFullText(string html){
   var hits=new List<ArticleHit>();
   if(String.IsNullOrEmpty(html)||html.Length>262144)return hits;
   var list=Regex.Match(html,@"<div class=""results"">\s*<ul>([\s\S]*?)</ul>",RegexOptions.None,TimeSpan.FromSeconds(1));
   if(!list.Success)return hits;
   string prefix="/content/"+PinnedAssets.BookName+"/";
   var seen=new HashSet<string>(StringComparer.Ordinal);
   foreach(Match m in Regex.Matches(list.Groups[1].Value,@"<li>\s*<a href=""([^""]{1,4096})"">\s*([^<]{1,1024})</a>",RegexOptions.None,TimeSpan.FromSeconds(1))){
    string href=WebUtility.HtmlDecode(m.Groups[1].Value);
    if(!href.StartsWith(prefix,StringComparison.Ordinal))continue;
    string encoded=href.Substring(prefix.Length);
    if(encoded.Contains("?")||encoded.Contains("#")||encoded.Contains("\\")||Regex.IsMatch(encoded,"%(?![0-9A-Fa-f]{2})",RegexOptions.None,TimeSpan.FromSeconds(1)))continue;
    string path=Uri.UnescapeDataString(encoded);
    string title=WebUtility.HtmlDecode(m.Groups[2].Value).Trim();
    if(String.IsNullOrWhiteSpace(title)||title.Length>300||title.Any(Char.IsControl))continue;
    try{ArticlePath(path);}catch(ArgumentException){continue;}
    if(!seen.Add(path))continue;
    hits.Add(new ArticleHit{Path=path,Title=title,FullText=true});if(hits.Count==5)break;
   }
   return hits;
  }
  public List<ArticleHit> Search(string q,bool fullTextFallback=true){
   if(String.IsNullOrWhiteSpace(q)||q.Length>128||q.Any(Char.IsControl))return new List<ArticleHit>();
   lock(gate){Start();var raw=Fetch("/suggest?content="+Uri.EscapeDataString(PinnedAssets.BookName)+"&term="+Uri.EscapeDataString(q.Trim())+"&count=20",65536);
    var rows=new JavaScriptSerializer{MaxJsonLength=65536,RecursionLimit=10}.Deserialize<List<Dictionary<string,object>>>(raw);
    var hits=new List<ArticleHit>();foreach(var r in rows){
     if(!r.ContainsKey("kind")||(r["kind"] as string)!="path"||!r.ContainsKey("path")||!r.ContainsKey("value"))continue;
     var p=r["path"] as string;var title=r["value"] as string;if(String.IsNullOrWhiteSpace(title)||title.Length>300||title.Any(Char.IsControl))continue;
     try{ArticlePath(p);}catch(ArgumentException){continue;}hits.Add(new ArticleHit{Path=p,Title=title});if(hits.Count>=20)break;
    }
    if(hits.Count==0&&fullTextFallback){
     string html=Fetch("/search?content="+Uri.EscapeDataString(PinnedAssets.BookName)+"&pattern="+Uri.EscapeDataString(q.Trim())+"&pageLength=5",262144);
     return ParseFullText(html);
    }
    return hits;}
  }
  public string Article(ArticleHit hit){if(hit==null)throw new ArgumentNullException("hit");lock(gate){Start();string raw=Fetch(ArticlePath(hit.Path),2000000);string t=CleanHtml(raw);if(t.Length<30)throw new InvalidOperationException("No readable article text");return hit.Title+"\n\nSimple English Wikipedia • September 2026 • "+PinnedAssets.Edition+"\nOriginal title/history: https://simple.wikipedia.org/wiki/"+String.Join("/",hit.Path.Split('/').Select(Uri.EscapeDataString))+"\nText attribution: Wikipedia contributors; CC BY-SA and/or applicable original licenses. HTML removed for this local plain-text view. General knowledge, not reviewed safety instructions.\n\n"+t;}}
  void Stop(){if(proc!=null){try{if(!proc.HasExited){proc.Kill();proc.WaitForExit(3000);}}catch{}proc.Dispose();proc=null;}}
  public void Dispose(){lock(gate){disposed=true;Stop();}}
  public static int SelfTest(string output){
   var results=new List<object>();var checks=new List<bool>();var sw=Stopwatch.StartNew();
   Action<string,bool> ck=(n,p)=>{checks.Add(p);results.Add(new{test=n,ok=p});};
   try{
    ck("untrusted markup stripped",CleanHtml("<p>Alpha</p><script>BAD()</script><style>NOPE</style><iframe>X</iframe>").Trim()=="Alpha");
    bool bad=false;try{ArticlePath("../etc");}catch(ArgumentException){bad=true;}ck("path traversal blocked",bad);
    string prefix="/content/"+PinnedAssets.BookName+"/";
    string fixture="<div class=\"results\"><ul>"+
     "<li><a href=\""+prefix+"Water%20cycle\">Water &amp; cycle</a></li>"+
     "<li><a href=\"https://example.com/evil\">External</a></li>"+
     "<li><a href=\""+prefix+"%2e%2e/evil\">Traversal</a></li>"+
     "<li><a href=\""+prefix+"a%5Cb\">Backslash</a></li>"+
     "<li><a href=\""+prefix+"nul%00x\">Control</a></li>"+
     "<li><a href=\""+prefix+"a?b\">Query</a></li>"+
     "<li><a href=\""+prefix+"a#b\">Fragment</a></li>"+
     "<li><a href=\""+prefix+"a%zz\">Malformed</a></li>"+
     "<li><a href=\""+prefix+"Water%20cycle\">Duplicate</a></li>"+
     "<li><a href=\""+prefix+"Caf%C3%A9\">Caf&#233;</a></li>"+
     "</ul></div><li><a href=\""+prefix+"outside\">Outside</a></li>";
    var parsed=ParseFullText(fixture);
    ck("full-text parser pinned paths, escapes, controls and duplicate suppression",parsed.Count==2&&parsed[0].Path=="Water cycle"&&parsed[0].Title=="Water & cycle"&&parsed[1].Path=="Caf\u00e9"&&parsed.All(x=>x.FullText));
    ck("full-text parser bounded",ParseFullText(new string('x',262145)).Count==0);
    ck("full-text result cap",ParseFullText("<div class=\"results\"><ul>"+String.Concat(Enumerable.Range(0,12).Select(i=>"<li><a href=\""+prefix+"A"+i+"\">A"+i+"</a></li>"))+"</ul></div>").Count==5);
    using(var a=new ArchiveReader()){
     ck("blank search",a.Search("").Count==0);
     var subjects=new[]{"Photosynthesis","Fraction","Water cycle","Agriculture","Electricity","Geometry","Sanitation","Shelter","History","Education"};
     foreach(var q in subjects){var t=Stopwatch.StartNew();var hits=a.Search(q);var hit=hits.FirstOrDefault(x=>String.Equals(x.Title,q,StringComparison.OrdinalIgnoreCase))??hits.FirstOrDefault();var body=hit==null?"":a.Article(hit);bool good=hit!=null&&body.Length>180&&body.Contains("Wikipedia contributors");checks.Add(good);results.Add(new{test=q,ok=good,hits=hits.Count,selected=hit==null?"":hit.Title,chars=body.Length,ms=t.Elapsed.TotalMilliseconds});}
     ck("no invented article",a.Search("zzxxyyqq-not-a-real-article").Count==0);
     var phraseTests=new[]{
      new[]{"chlorophyll absorbs light","Chlorophyll","Chloroplast","Photosynthesis"},
      new[]{"water changes from liquid to gas","Phase change","Evaporation","Boiling"},
      new[]{"plants grow without soil","Hydroponics"},
      new[]{"bending of light through water","Refraction"},
      new[]{"rotation of crops reduces pests","Crop rotation"},
      // Separate previously untested phrases; expected titles fixed before live scoring.
      new[]{"device measures temperature","Thermometer"},
      new[]{"solid changes directly into gas","Sublimation"},
      new[]{"place where river meets sea","Estuary","River mouth"},
      new[]{"animals that eat plants","Herbivore","Herbivory"},
      new[]{"energy stored in food","Chemical energy","Food energy","Calorie"},
      new[]{"moving air caused by pressure differences","Wind"},
      new[]{"dividing numbers into equal parts","Division (mathematics)","Division"},
      new[]{"how mountains form tectonic plates","Mountain","Orogeny","Plate tectonics"},
      new[]{"gas plants take in for photosynthesis","Carbon dioxide","Photosynthesis"},
      new[]{"a machine that converts mechanical energy to electricity","Electric generator","Generator"},
      new[]{"amount of matter in an object","Mass"},
      new[]{"light travels through a vacuum","Light","Speed of light","Electromagnetic radiation"}
     };
     int titleScore=0,enhancedScore=0,freshTitle=0,freshEnhanced=0;bool articleReadable=true;
     for(int i=0;i<phraseTests.Length;i++){
      var c=phraseTests[i];var tt=Stopwatch.StartNew();var baseline=a.Search(c[0],false);double baselineMs=tt.Elapsed.TotalMilliseconds;
      tt.Restart();var enhanced=a.Search(c[0]);double enhancedMs=tt.Elapsed.TotalMilliseconds;
      Func<List<ArticleHit>,bool> good=rows=>rows.Take(5).Any(h=>c.Skip(1).Contains(h.Title,StringComparer.OrdinalIgnoreCase));
      bool before=good(baseline),after=good(enhanced);if(before)titleScore++;if(after)enhancedScore++;if(i>=5){if(before)freshTitle++;if(after)freshEnhanced++;}
      if(after&&!before){var picked=enhanced.Take(5).First(h=>c.Skip(1).Contains(h.Title,StringComparer.OrdinalIgnoreCase));try{articleReadable&=a.Article(picked).Length>180;}catch{articleReadable=false;}}
      results.Add(new{test="phrase "+c[0],fresh=i>=5,title_useful=before,enhanced_useful=after,title=baseline.Take(5).Select(h=>h.Title).ToArray(),enhanced=enhanced.Take(5).Select(h=>h.Title).ToArray(),title_ms=baselineMs,enhanced_ms=enhancedMs});
     }
     ck("phrase panel improved and fresh subset improved",enhancedScore>titleScore&&freshEnhanced>freshTitle);
     ck("new useful article paths actually readable",articleReadable);
     var exact=a.Search("Photosynthesis");ck("title-first order preserved",exact.Count>0&&exact[0].Title=="Photosynthesis"&&!exact[0].FullText);
     ck("fresh absent phrase controls",a.Search("zzxxyyqqabsentphrase").Count==0&&a.Search("qq-ww-xx-not-a-real-subject-9943").Count==0);
     results.Add(new{test="phrase summary",titleScore,enhancedScore,total=phraseTests.Length,freshTitle,freshEnhanced,freshTotal=phraseTests.Length-5});
     ck("encyclopedia WPF constructor",new EncyclopediaWindow().Title=="Ariadne Encyclopedia");
    }
    var docs=PinnedAssets.Manuals;foreach(var doc in docs){PinnedAssets.VerifyFile(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"manuals",doc.Key),doc.Value);ck("manual hash "+doc.Key,true);}
    bool pass=checks.All(x=>x);File.WriteAllText(output,new JavaScriptSerializer().Serialize(new{status=pass?"PASS":"FAIL",scope="native title and body-text fallback, phrase panel with fresh subset, parser controls, manual hashes, owned loopback only; network not disabled",edition=PinnedAssets.Edition,checks=results,total_ms=sw.Elapsed.TotalMilliseconds}),new UTF8Encoding(false));return pass?0:1;
   }catch(Exception e){File.WriteAllText(output,new JavaScriptSerializer().Serialize(new{status="FAIL",error=e.Message,checks=results}),new UTF8Encoding(false));return 1;}
  }
 }
 internal sealed class EncyclopediaWindow:Window{
  readonly ArchiveReader archive=new ArchiveReader();readonly TextBox query,body; readonly ListBox list;readonly Button search,open;bool closed;
  public EncyclopediaWindow(){
   Title="Ariadne Encyclopedia";Width=1080;Height=750;MinWidth=720;MinHeight=490;WindowStartupLocation=WindowStartupLocation.CenterOwner;
   var grid=new Grid{Margin=new Thickness(20)};Content=grid;grid.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});grid.RowDefinitions.Add(new RowDefinition{Height=new GridLength(1,GridUnitType.Star)});
   var top=new StackPanel();grid.Children.Add(top);top.Children.Add(new TextBlock{Text="Offline encyclopedia",FontSize=28,FontWeight=FontWeights.SemiBold});
   top.Children.Add(new TextBlock{Text="Search article titles first; if none match, search article text. General encyclopedia results are separate from reviewed reference cards. Plain text only; no article code executes or sends data to AI.",TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,5,0,10)});
   var line=new DockPanel();top.Children.Add(line);search=new Button{Content="Find articles",Padding=new Thickness(12,6,12,6),Margin=new Thickness(8,0,0,0)};DockPanel.SetDock(search,Dock.Right);line.Children.Add(search);
   query=new TextBox{MaxLength=128,FontSize=16,Padding=new Thickness(8)};AutomationProperties.SetName(query,"Encyclopedia title or article text search");line.Children.Add(query);
   var panel=new Grid{Margin=new Thickness(0,14,0,0)};Grid.SetRow(panel,1);grid.Children.Add(panel);panel.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});panel.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(2,GridUnitType.Star)});
   var left=new DockPanel{Margin=new Thickness(0,0,12,0)};panel.Children.Add(left);open=new Button{Content="Read selected article",IsEnabled=false,Padding=new Thickness(8),Margin=new Thickness(0,6,0,0)};DockPanel.SetDock(open,Dock.Bottom);left.Children.Add(open);
   list=new ListBox{FontSize=15};AutomationProperties.SetName(list,"Article titles");left.Children.Add(list);
   body=new TextBox{IsReadOnly=true,TextWrapping=TextWrapping.Wrap,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,FontSize=16,Padding=new Thickness(12),Text="Enter a title or phrase, e.g. fractions or chlorophyll absorbs light."};AutomationProperties.SetName(body,"Plain-text encyclopedia article");Grid.SetColumn(body,1);panel.Children.Add(body);
   list.SelectionChanged+=(s,e)=>open.IsEnabled=list.SelectedItem is ArticleHit&&search.IsEnabled;
   search.Click+=async(s,e)=>{search.IsEnabled=open.IsEnabled=false;body.Text="Searching local archive…";string q=query.Text;try{var hits=await Task.Run(()=>archive.Search(q));if(closed)return;list.ItemsSource=hits;body.Text=hits.Count>0?"Select an article to read.":"No matching title or article text in this snapshot. Try fewer words or a different term.";if(hits.Count>0)list.SelectedIndex=0;}catch(Exception ex){if(!closed)body.Text=ex.Message;}finally{if(!closed){search.IsEnabled=true;open.IsEnabled=list.SelectedItem is ArticleHit;}}};
   open.Click+=async(s,e)=>{var hit=list.SelectedItem as ArticleHit;if(hit==null)return;open.IsEnabled=search.IsEnabled=false;body.Text="Reading local article…";try{var text=await Task.Run(()=>archive.Article(hit));if(!closed)body.Text=text;}catch(Exception ex){if(!closed)body.Text=ex.Message;}finally{if(!closed){search.IsEnabled=true;open.IsEnabled=list.SelectedItem is ArticleHit;}}};
   Closed+=(s,e)=>{closed=true;archive.Dispose();};Loaded+=(s,e)=>query.Focus();
  }
 }
 internal sealed class ManualsWindow:Window{
  public ManualsWindow(){Title="Offline manuals";Width=650;Height=430;WindowStartupLocation=WindowStartupLocation.CenterOwner;
   var p=new StackPanel{Margin=new Thickness(20)};Content=p;p.Children.Add(new TextBlock{Text="Offline source documents",FontSize=26,FontWeight=FontWeights.SemiBold});p.Children.Add(new TextBlock{Text="Dated official PDFs for local reading. Select a document to open the system PDF viewer. If no offline PDF viewer is installed, read Knowledge-Handbook.txt and the local reference cards. Newer guidance may supersede the snapshot.",TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,8,0,10)});
   foreach(var item in PinnedAssets.Manuals){var b=new Button{Content=item.Key,Margin=new Thickness(0,3,0,3),Padding=new Thickness(8)};var pair=item;b.Click+=(s,e)=>{try{string f=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"manuals",pair.Key);PinnedAssets.VerifyFile(f,pair.Value);Process.Start(new ProcessStartInfo(f){UseShellExecute=true});}catch(Exception ex){MessageBox.Show(this,ex.Message+"\n\nIf the PDF viewer is missing, use the local reference cards or Knowledge-Handbook.txt in the extracted folder.","Document unavailable");}};p.Children.Add(b);}
  }
 }
}