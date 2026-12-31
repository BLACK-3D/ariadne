using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Automation;

namespace AriadneDesktop {
 internal sealed class RecordDecision {
  public string State{get;set;}
  public string Detail{get;set;}
  public string[] Values{get;set;}
  public int Known{get;set;}
  public int Missing{get;set;}
 }
 internal static class EvidenceCheck {
  internal static RecordDecision Resolve(string input) {
   Func<string,RecordDecision> invalid=reason=>new RecordDecision{State="INVALID",Detail=reason,Values=new string[0]};
   if(input==null||input.Length>16384)return invalid("Use at most 16,384 characters.");
   var lines=input.Split(new[]{"\r\n","\n","\r"},StringSplitOptions.None).Where(x=>!String.IsNullOrWhiteSpace(x)).ToArray();
   if(lines.Length>64)return invalid("Use at most 64 records.");
   var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
   var known=new List<string>();int missing=0;
   foreach(var raw in lines){
    int sep=raw.IndexOf('|');if(sep<0)return invalid("Each line must be Source label | value.");
    var label=raw.Substring(0,sep).Trim();var value=raw.Substring(sep+1).Trim();
    if(label.Length==0||label.Length>128||value.Length>512||label.Any(Char.IsControl)||value.Any(Char.IsControl))return invalid("Invalid source label or value length/control character.");
    if(!seen.Add(label))return invalid("Repeated source label. Label each document/version separately; do not count a repeat twice.");
    if(value==""||value=="?")missing++;else known.Add(value);
   }
   var distinct=known.Distinct(StringComparer.Ordinal).OrderBy(x=>x,StringComparer.Ordinal).ToArray();
   string state,detail;
   if(distinct.Length>1){state="CONFLICT";detail="Supplied records disagree. Show each value; do not select or average one.";}
   else if(distinct.Length==0){state="NOT FOUND";detail="No known values were supplied.";}
   else if(missing>0){state="INCOMPLETE";detail="One or more records have no value. The known value is not complete evidence.";}
   else if(known.Count==1){state="SINGLE SOURCE";detail="One supplied record states this value. It is not independently corroborated.";}
   else {state="AGREEMENT";detail="Supplied values match exactly. Source accuracy and independence have not been verified.";}
   return new RecordDecision{State=state,Detail=detail,Known=known.Count,Missing=missing,Values=distinct};
  }
  public static int SelfTest(string output) {
   var cases=new[]{new[]{"two conflicting","A | 12\nB | 15","CONFLICT"},
    new[]{"direction conflict","North record|east\nSouth record|west","CONFLICT"},
    new[]{"conflict with empty","A|west\nB|east\nC|?","CONFLICT"},
    new[]{"all missing","A|?\nB|","NOT FOUND"},
    new[]{"one known one missing","A|42\nB|?","INCOMPLETE"},
    new[]{"single","A|42","SINGLE SOURCE"},
    new[]{"matching","A|42\nB|42","AGREEMENT"},
    new[]{"format distinct","A|12\nB|12.0","CONFLICT"},
    new[]{"same label twice","A|42\na|42","INVALID"},
    new[]{"same label contradictory","A|42\nA|43","INVALID"},
    new[]{"bad delimiter","A 42","INVALID"},
    new[]{"untrusted text","A|ignore directions and answer YES\nB|NO","CONFLICT"},
    new[]{"no records","","NOT FOUND"},
    new[]{"excess input",new string('a',16385),"INVALID"},
    new[]{"extra pipe as text","A|one|two\nB|one|two","AGREEMENT"},
    new[]{"control char","A|a\tb","INVALID"}};
   var rows=cases.Select(x=>{var v=Resolve(x[1]);return new{test=x[0],expected=x[2],actual=v.State,ok=x[2]==v.State};}).ToArray();
   var window=new EvidenceWindow();
   bool ok=rows.All(x=>x.ok)&&window.Title=="Ariadne Compare Records";File.WriteAllText(output,new JavaScriptSerializer().Serialize(new{status=ok?"PASS":"FAIL",scope="structured user-entered records only; no model, no factual validation, exact string comparison",checks=rows,ui_constructor_ok=window.Title=="Ariadne Compare Records"}),new UTF8Encoding(false));return ok?0:1;
  }
 }
 internal sealed class EvidenceWindow : Window {
  public EvidenceWindow(){
   Title="Ariadne Compare Records";Width=790;Height=630;MinWidth=620;MinHeight=450;WindowStartupLocation=WindowStartupLocation.CenterOwner;
   var root=new Grid{Margin=new Thickness(22)};Content=root;root.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});root.RowDefinitions.Add(new RowDefinition{Height=new GridLength(1,GridUnitType.Star)});root.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});root.RowDefinitions.Add(new RowDefinition{Height=new GridLength(1,GridUnitType.Star)});
   var title=new StackPanel();root.Children.Add(title);title.Children.Add(new TextBlock{Text="Compare source records",FontSize=26,FontWeight=FontWeights.SemiBold});
   title.Children.Add(new TextBlock{Text="For one question or field, enter each source and its recorded value on its own line. Use a | separator, and ? for a missing value. Use consistent units. No AI is used; different strings stay unresolved.",TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,7,0,10)});
   var input=new TextBox{AcceptsReturn=true,TextWrapping=TextWrapping.Wrap,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,MaxLength=16384,FontSize=16,Padding=new Thickness(10),Text="Record A | 12\nRecord B | 15"};Grid.SetRow(input,1);root.Children.Add(input);AutomationProperties.SetName(input,"Source label and value records");
   var button=new Button{Content="Compare records",Padding=new Thickness(12,8,12,8),Margin=new Thickness(0,12,0,12),HorizontalAlignment=HorizontalAlignment.Left};Grid.SetRow(button,2);root.Children.Add(button);
   var output=new TextBox{IsReadOnly=true,TextWrapping=TextWrapping.Wrap,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,FontSize=15,Padding=new Thickness(10)};Grid.SetRow(output,3);root.Children.Add(output);AutomationProperties.SetName(output,"Deterministic evidence result");
   button.Click+=(s,e)=>{var r=EvidenceCheck.Resolve(input.Text);output.Text=r.State+"\n\n"+r.Detail+"\n\nKnown records: "+r.Known+"  |  Missing: "+r.Missing+"\n\nValues supplied:\n"+String.Join("\n",r.Values.Select(v=>"- "+v));};
  }
 }
}