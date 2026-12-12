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
S Open(){
    var s=new S(jobs,Path.GetFullPath("limited.json")){EnforceReviewedJobAcceptance=true};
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
using var after=Open();
Check(after.QuestComplete(claim,68728,1026932,0).Accepted,"retry");
Check(!after.QuestComplete(Op(),68728,1026932,0).Accepted,"duplicate");
Check(after.QuestAccept(Op(),68729,1026932).Reason=="class","wrong job");
var snap=after.GetQuestSnapshot(Op());
Check(snap.Completed.Contains(68728) && snap.Active.Count==0,"saved");
Check(after.ProbeSpell(Op(),false)==0,"off");
Check(after.ProbeSpell(Op(),true)==11385,"reward survives reload");
var rules=new QuestRules(book);
var log=new ClientQuestLog();
foreach(var q in snap.Completed)log.Completed.Add(q);
var next=book.Find(68729)!;
Check(rules.AcceptBlockForNativeJob(log,next,36,"BLU",1,1,true)==null,"native eligibility");
var e=new S.BlueEvidence("test","10",36,1,11385,1026934,135,7780599,7,after.ProbeSpell(Op(),true)==11385,true,true,false);
Check(!S.EligibleBlueAction(log,Op(),e,true),"inactive");
rules.Accept(log,next,36);
Check(!S.EligibleBlueAction(log,Op(),e),"disabled");
foreach(var bad in new[]{e with{SelectedJob=1},e with{Level=0},e with{Action=11383},e with{Actor="11"},
    e with{Learned=false},e with{Equipped=false},e with{Resolved=false},e with{Cancelled=true},
    e with{Target=0},e with{Zone=0},e with{Placement=0},e with{Instance=0}})
    Check(!S.EligibleBlueAction(log,Op(),bad,true),"invalid");
Check(S.EligibleBlueAction(log,Op(),e,true),"synthetic proof");
Check(log.Active[68729].Seq==1 && !log.Completed.Contains(68729),"no auto credit");
Console.WriteLine(JsonSerializer.Serialize(new{checks,learned=11385,claim=68728,unplayed=68729}));
