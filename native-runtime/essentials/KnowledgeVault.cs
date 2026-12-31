using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Automation;

namespace AriadneDesktop {
    public sealed class VaultCard {
        public string Id {get;set;} public string Category {get;set;} public string Title {get;set;}
        public string Tags {get;set;} public string Body {get;set;} public string Boundary {get;set;}
        public string Source {get;set;} public string Url {get;set;} public string Reviewed {get;set;}
        public override string ToString(){return Category+"  |  "+Title;}
    }
    public sealed class KnowledgeVault {
        readonly List<VaultCard> cards;
        static readonly HashSet<string> StopWords=new HashSet<string>(new[]{"a","an","the","i","my","how","to","can","do","is","for","of","in","what","when","and","or","should","with"},StringComparer.Ordinal);
        public KnowledgeVault(){
            using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream("Ariadne.Knowledge.cards.json")){
                if(s==null||s.Length>1024*1024)throw new InvalidOperationException("Verified embedded reference library unavailable.");
                using(var r=new StreamReader(s,Encoding.UTF8,true)){
                    cards=new JavaScriptSerializer{MaxJsonLength=1024*1024,RecursionLimit=16}.Deserialize<List<VaultCard>>(r.ReadToEnd());
                }
            }
            if(cards==null||cards.Count==0||cards.Count>5000||cards.Select(c=>c.Id).Distinct(StringComparer.Ordinal).Count()!=cards.Count||
                cards.Any(c=>new[]{c.Id,c.Category,c.Title,c.Tags,c.Body,c.Boundary,c.Source,c.Reviewed}.Any(String.IsNullOrWhiteSpace)||
                    c.Url==null||(c.Url.Length>0&&(!Uri.IsWellFormedUriString(c.Url,UriKind.Absolute)||!c.Url.StartsWith("https://",StringComparison.Ordinal)))))
                throw new InvalidOperationException("Reference library schema failed validation.");
        }
        public int Count {get{return cards.Count;}}
        public string[] Categories(){return cards.Select(c=>c.Category).Distinct().OrderBy(x=>x,StringComparer.Ordinal).ToArray();}
        static string[] Words(string s){return Regex.Matches(s.ToLowerInvariant(),@"[\p{L}\p{Nd}]+").Cast<Match>().Select(m=>m.Value).ToArray();}
        public List<VaultCard> Search(string query,string category="All subjects"){
            if(query==null||query.Length>256)return new List<VaultCard>();
            string[] terms=Words(query).Where(x=>!StopWords.Contains(x)).Distinct().ToArray();
            if(terms.Length>20||(!String.IsNullOrWhiteSpace(query)&&terms.Length==0))return new List<VaultCard>();
            var selected=cards.Where(c=>category=="All subjects"||c.Category==category);
            if(terms.Length==0)return selected.OrderBy(c=>c.Category,StringComparer.Ordinal).ThenBy(c=>c.Title,StringComparer.Ordinal).ToList();
            var hits=new List<KeyValuePair<VaultCard,int>>();
            foreach(var c in selected){
                var title=new HashSet<string>(Words(c.Title));
                var tags=new HashSet<string>(Words(c.Tags));
                var body=new HashSet<string>(Words(c.Body+" "+c.Boundary+" "+c.Category));
                int score=0,matched=0;
                foreach(string term in terms){
                    int add=(title.Contains(term)?8:0)+(tags.Contains(term)?5:0)+(body.Contains(term)?1:0);
                    if(add>0){score+=add;matched++;}
                }
                if(matched>0&&matched==terms.Length)hits.Add(new KeyValuePair<VaultCard,int>(c,score));
            }
            return hits.OrderByDescending(h=>h.Value).ThenBy(h=>h.Key.Id,StringComparer.Ordinal).Select(h=>h.Key).ToList();
        }
        public static int SelfTest(string output) {
            var tests=new List<Dictionary<string,object>>(); var clock=Stopwatch.StartNew();
            Action<string,bool> check=(name,ok)=>tests.Add(new Dictionary<string,object>{{"test",name},{"ok",ok}});
            try{
                var v=new KnowledgeVault(); var load=clock.Elapsed.TotalMilliseconds;
                var queries=new Dictionary<string,string>{{"boil water","water-boil"},{"chemical contamination","water-chemicals"},{"generator carbon monoxide","generator-co"},{"refrigerator outage","food-outage"},{"severe bleeding","severe-bleeding"},{"handwashing","handwashing"},{"soil testing","soil-testing"},{"crop rotation","crop-rotation"},{"battery energy","power-budget"},{"family communications","family-communication"},{"scientific method","observations"},{"community ledger","community-log"}};
                foreach(var q in queries){var found=v.Search(q.Key);check(q.Key,found.Count>0&&found[0].Id==q.Value);}
                check("unknown query",v.Search("xyzzyplugh").Count==0);
                check("punctuation only",v.Search("!!!").Count==0);
                check("stopword only",v.Search("how can i").Count==0);
                check("case invariant",v.Search("BOIL WATER").FirstOrDefault()?.Id=="water-boil");
                check("bounded query",v.Search(new string('a',257)).Count==0);
                check("category filter",v.Search("generator","Food & agriculture").Count==0);
                check("browse all",v.Search("").Count==v.Count&&v.Count==30);
                check("water boundary",v.Search("boil water")[0].Boundary.Contains("hazardous chemicals"));
                check("offline UI constructor",new VaultWindow(v).Title=="Ariadne Knowledge Vault");
                check("fraction lesson",v.Search("fractions").FirstOrDefault()?.Id=="fractions");
                check("groundwater aquifers",v.Search("groundwater aquifer").FirstOrDefault()?.Id=="groundwater");
                check("canning source",v.Search("canning").FirstOrDefault()?.Id=="canning-safety");
                check("strict reference mode has no AI launcher",!new VaultWindow(v).HasChat);
                int callbacks=0;var home=new VaultWindow(v,()=>callbacks++);
                check("interactive home has optional launcher",home.HasChat&&callbacks==0);
                var sw=Stopwatch.StartNew();for(int i=0;i<100;i++)foreach(var q in queries)v.Search(q.Key);
                var pass=tests.All(t=>(bool)t["ok"]);
                File.WriteAllText(output,new JavaScriptSerializer().Serialize(new{status=pass?"PASS":"FAIL",cards=v.Count,checks=tests,embedded_load_ms=load,replay_queries=100*queries.Count,replay_ms=sw.Elapsed.TotalMilliseconds,scope="offline embedded references and UI construction; no model or network required"}),new UTF8Encoding(false));
                return pass?0:1;
            }catch(Exception e){File.WriteAllText(output,new JavaScriptSerializer().Serialize(new{status="FAIL",error=e.Message,checks=tests}),new UTF8Encoding(false));return 1;}
        }
    }
    public sealed class VaultWindow : Window {
        static Brush Color(string s){return (Brush)new BrushConverter().ConvertFromString(s);}
        readonly KnowledgeVault vault; readonly TextBox search,detail;
        readonly ComboBox categories;readonly ListBox results; readonly TextBlock status;
        readonly Brush ink=Color("#182321"), muted=Color("#64716E"), accent=Color("#217C69");
        TextBlock Label(string text,int size,Brush brush){return new TextBlock{Text=text,FontSize=size,Foreground=brush,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,0,0,8)};}
        public VaultWindow():this(new KnowledgeVault()){}
        public bool HasChat {get;private set;}
        public VaultWindow(KnowledgeVault data,Action openChat=null,Action openEncyclopedia=null,Action openManuals=null,Action compareEvidence=null){
            vault=data;Title="Ariadne Knowledge Vault";Width=1040;Height=730;MinWidth=720;MinHeight=500;Background=Color("#FBFCFA");FontFamily=new FontFamily("Segoe UI");WindowStartupLocation=WindowStartupLocation.CenterScreen;
            var root=new Grid{Margin=new Thickness(26)};Content=root;
            root.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});root.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});root.RowDefinitions.Add(new RowDefinition{Height=new GridLength(1,GridUnitType.Star)});root.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});
            var header=new DockPanel{LastChildFill=true};root.Children.Add(header);
            if(openChat!=null){
                var chat=new Button{Content="AI Lab (experimental)",Padding=new Thickness(14,8,14,8),Background=accent,Foreground=Brushes.White,VerticalAlignment=VerticalAlignment.Top,Margin=new Thickness(12,0,0,0)};
                AutomationProperties.SetName(chat,"Open separate experimental AI lab");DockPanel.SetDock(chat,Dock.Right);header.Children.Add(chat);HasChat=true;
                chat.Click+=(sender,e)=>openChat();
            }
            var tools=new StackPanel{Orientation=Orientation.Vertical,Margin=new Thickness(10,0,0,0)};
            DockPanel.SetDock(tools,Dock.Right);header.Children.Add(tools);
            foreach(var item in new[]{new KeyValuePair<string,Action>("Encyclopedia",openEncyclopedia),new KeyValuePair<string,Action>("Offline manuals",openManuals),new KeyValuePair<string,Action>("Compare records",compareEvidence)}){
                if(item.Value==null)continue;
                var b=new Button{Content=item.Key,Padding=new Thickness(10,6,10,6),Margin=new Thickness(0,0,0,5),Background=accent,Foreground=Brushes.White};
                AutomationProperties.SetName(b,item.Key);tools.Children.Add(b);var action=item.Value;b.Click+=(sender,e)=>action();
            }
            var title=new StackPanel();header.Children.Add(title);
            title.Children.Add(Label("ARIADNE  /  FIELD ESSENTIALS",13,accent));
            title.Children.Add(Label("What do you need to know?",30,ink));
            title.Children.Add(Label("Offline references. No AI generation, internet, account, or GPU required. 30 source-linked starter cards. Use Encyclopedia and Offline manuals for more. Not a complete emergency manual.",14,muted));
            var bar=new Grid{Margin=new Thickness(0,4,0,12)};bar.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1,GridUnitType.Star)});bar.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(220)});Grid.SetRow(bar,1);root.Children.Add(bar);
            search=new TextBox{FontSize=16,Padding=new Thickness(10),MaxLength=256,Margin=new Thickness(0,0,10,0)};AutomationProperties.SetName(search,"Search the offline knowledge vault");bar.Children.Add(search);
            categories=new ComboBox{FontSize=14,Padding=new Thickness(5),ItemsSource=new[]{"All subjects"}.Concat(vault.Categories()),SelectedIndex=0};AutomationProperties.SetName(categories,"Filter subject");Grid.SetColumn(categories,1);bar.Children.Add(categories);
            var content=new Grid();content.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(0.95,GridUnitType.Star)});content.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(1.45,GridUnitType.Star)});Grid.SetRow(content,2);root.Children.Add(content);
            results=new ListBox{FontSize=13,BorderBrush=Color("#CEDBD1"),Margin=new Thickness(0,0,12,0),HorizontalContentAlignment=HorizontalAlignment.Stretch};AutomationProperties.SetName(results,"Matching reference cards");content.Children.Add(results);
            detail=new TextBox{IsReadOnly=true,TextWrapping=TextWrapping.Wrap,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,FontSize=16,Padding=new Thickness(18),BorderBrush=Color("#CEDBD1"),Foreground=ink,Background=Brushes.White};AutomationProperties.SetName(detail,"Selected reference and source");Grid.SetColumn(detail,1);content.Children.Add(detail);
            status=Label("",12,muted);status.Margin=new Thickness(0,12,0,0);Grid.SetRow(status,3);root.Children.Add(status);
            results.SelectionChanged+=(s,e)=>{var c=results.SelectedItem as VaultCard;if(c==null){detail.Text="No matching reference in this edition. Try a single term or browse all subjects. No answer will be invented.";return;}detail.Text=c.Title+"\n\n"+c.Body+"\n\nIMPORTANT LIMIT\n"+c.Boundary+"\n\nSOURCE\n"+c.Source+"\n"+(c.Url.Length==0?"Original planning template":c.Url)+"\nSource checked: "+c.Reviewed+"\n\nOffline snapshot; local conditions and guidance may supersede this material.";};
            search.TextChanged+=(s,e)=>Refresh();categories.SelectionChanged+=(s,e)=>Refresh();Refresh();Loaded+=(s,e)=>search.Focus();
        }
        void Refresh(){
            var found=vault.Search(search.Text,categories.SelectedItem as string??"All subjects");results.ItemsSource=found;status.Text=found.Count+" of "+vault.Count+" reference cards  |  Search is local and deterministic";if(found.Count>0)results.SelectedIndex=0;else detail.Text="No matching reference in this edition. Try another term or browse all subjects. No answer will be invented.";
        }
    }
}
