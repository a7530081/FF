using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
var inventory=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0,n=0;
Operation Op()=>new($"limited-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
S.BlueSelection? selected=null;
S Open(bool enable=true){
    var s=new S(jobs,Path.GetFullPath("limited.json")){EnforceReviewedJobAcceptance=true,EnableBlueQuestProgress=enable,ReadBlueSelection=(_,_)=>selected};
    s.AttachItems(inventory,starter);s.AttachQuests(book);return s;
}
Check(!jobs.Kits.ContainsKey("BLU"),"unexpected kit");
var synthetic=new Career{ClientQuests=new ClientQuestLog()};
synthetic.ClientQuests.Completed.Add(68728);
Check(S.PaidBlueSpell(synthetic,true)==null,"grant without payment");
synthetic.ClientQuests.Completed.Clear();
synthetic.RewardedQuestIds.Add(68728);
Check(S.PaidBlueSpell(synthetic,true)==null,"payment without completion");
using(var s=Open()){
    s.CreateCharacter(Op(),"GLA");
    Check(!s.QuestAccept(Op(),68728,1026928).Accepted,"early");
    s.BeforeFirst(Op(),70058,50);
    Check(s.QuestAccept(Op(),68728,1026928).Accepted,"accept");
}
foreach(int npc in new[]{1026929,1026936,1028430,1026930}){
    using var s=Open();
    Check(!s.QuestComplete(Op(),68728,1026932,0).Accepted,"skip");
    Check(s.ProbeSpell(Op(),true)==0,"not yet paid");
    Check(s.QuestTalk(Op(),68728,npc).Accepted,"talk");
}
var claim=Op();
using(var s=Open()){
    var r=s.QuestComplete(claim,68728,1026932,0);
    Check(r.Cleared && r.Accepted,"report");
    Check(r.Reward!.Items.Select(x=>x.ItemId).Order().SequenceEqual(new[]{22746,22747,24587}),"items");
}
var ready=new S.BlueSelection("test","10",36,false);
selected=ready;
using(var s=Open(false))Check(!s.QuestAccept(Op(),68729,1026932).Accepted,"default");
int[] before;
using(var s=Open()){
    before=s.Tracks(Op());
    Check(before[2]==0 && before[3]==0,"no payment");
    foreach(var invalid in new S.BlueSelection?[]{null,ready with{Job=1},ready with{Owner="x"},ready with{Actor="x"}}){
        selected=invalid;Check(!s.QuestAccept(Op(),68729,1026932).Accepted,"selection");
    }
    selected=ready;
    Check(!s.QuestAccept(Op(),68729,0).Accepted,"issuer");
    var a=s.QuestAccept(Op(),68729,1026932);
    Check(a.Accepted && a.Entry?.AcceptJob==36,"accept "+a.Reason);
}
var cast=Op();
var e=new S.PlacedAction("test","10",cast.Id,7,42,68729,1,1026934,1,135,7780599,11385,0,true,true,false,false,true);
using(var s=Open()){
    Check(!s.QuestComplete(Op(),68729,1026937,0).Accepted,"early report");
    var o=Op();var u=e with{Token=o.Id};
    Check(s.ObservePlacedAction(o,u,(_,_,_)=>u,true)==-1,"not equipped");
    selected=ready with{Equipped=true};
    foreach(var bad in new[]{e with{Target=0},e with{Action=11383},e with{Resolved=false},e with{Cancelled=true}}){
        var b=Op();var x=bad with{Token=b.Id};
        Check(s.ObservePlacedAction(b,x,(_,_,_)=>x,true)==-1,"bad");
    }
    Check(s.ObservePlacedAction(cast,e,(_,_,_)=>e,true)==255,"cast");
}
var turn=Op();
using(var s=Open(false))Check(!s.QuestComplete(Op(),68729,1026937,0).Accepted,"no fallback");
using(var s=Open()){
    Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==255,"reload");
    selected=null;Check(!s.QuestComplete(Op(),68729,1026937,0).Accepted,"wrong job");
    selected=ready;
    Check(!s.QuestComplete(Op(),68729,0,0).Accepted,"wrong npc");
    var done=s.QuestComplete(turn,68729,1026937,0);
    Check(done.Accepted && done.Cleared,"claim "+done.Reason);
}
using var last=Open();
var after=last.Tracks(Op());
Check(after.Take(2).SequenceEqual(before.Take(2)),"original experience");
Check(after[2]>1 || after[3]>0,"blue xp");
Check(last.QuestComplete(turn,68729,1026937,0).Accepted,"retry");
Check(!last.QuestComplete(Op(),68729,1026937,0).Accepted,"repeat");
Check(after.SequenceEqual(last.Tracks(Op())),"paid once");
Console.WriteLine(JsonSerializer.Serialize(new{checks,claim=68729,before,after}));
