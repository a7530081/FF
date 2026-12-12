using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"drop-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}

var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
S Open(){var s=new S(jobs,Path.GetFullPath("drop.json"));s.AttachItems(items,starter);s.AttachQuests(book);return s;}
const int q=70392,npc=1049800;
var op=Op();var trade=Op();
var k=new S.JobEnemyReceipt(55,10401949,17628,33,33,0,1,true,true,true);
var e=new S.JobDrop("test","10",op.Id,9,55,q,4,155,10386763,10386796,k,2003499,33,0,1,true,true,false,false,true,true);
var t=new S.JobDropTrade(e,trade.Id,npc,10386716,155,25,2003499,1,0,true,true,false);
using(var s=Open()){
    s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,4);
    Check(s.ObserveJobDrop(op,e,_=>e)==-1,"off");
    foreach(var x in new[]{e with{Actor="12"},e with{Attempt=0},e with{Encounter=2},e with{Zone=0},
        e with{Marker=e.Range},e with{Range=e.Marker},e with{Source=77},e with{Before=1},e with{After=0},
        e with{Granted=false},e with{FlagBefore=true},e with{FlagAfter=false},e with{Cancelled=true},
        e with{Entered=false},e with{Active=false},e with{Item=1},e with{Kill=k with{Base=1049799}},
        e with{Kill=k with{Defeated=false}},e with{Kill=k with{Death=3}},e with{Kill=k with{Attributed=false}}}){
        var o=Op();var b=x with{Token=o.Id};
        Check(s.ObserveJobDrop(o,b,_=>b,true)==-1,"bad drop");rejected++;
    }
    Check(s.ObserveJobDrop(op,e,_=>e,true)==255,"to report");
}
using(var s=Open()){
    Check(s.GetQuestSnapshot(Op()).Active.Single().Counters["UI8BH"]==1,"quantity");
    Check(s.QuestComplete(Op(),q,npc,0).Reason=="pending-job-trade","blocked");
    Check(s.ObserveJobDropTrade(trade,t,_=>t)==-1,"off");
    foreach(var x in new[]{t with{Drop=e with{Attempt=1}},t with{Drop=e with{Encounter=56}},t with{Drop=e with{Source=1}},
        t with{Npc=0},t with{Zone=0},t with{Place=0},t with{Scene=26},t with{Item=1},t with{Before=0},
        t with{After=1},t with{Active=false},t with{Committed=false},t with{Cancelled=true}}){
        var o=Op();var b=x with{Token=o.Id};
        Check(s.ObserveJobDropTrade(o,b,_=>b,true)==-1,"bad trade");rejected++;
    }
    Check(s.QuestComplete(Op(),q,npc,0).Reason=="pending-job-trade","still blocked");
    Check(s.ObserveJobDropTrade(trade,t,_=>t,true)==255,"trade");
}
using(var s=Open()){
    Check(s.ObserveJobDropTrade(trade,t,_=>t,true)==255,"retry");
    var o=Op();var b=t with{Token=o.Id};
    Check(s.ObserveJobDropTrade(o,b,_=>b,true)==-1,"cannot repeat");
    Check(s.GetQuestSnapshot(Op()).Active.Single().Counters.GetValueOrDefault("UI8BH")==0,"used");
    var turn=Op();var result=s.QuestComplete(turn,q,npc,0);
    Check(result.Accepted && result.Cleared,"complete "+result.Reason);
    Check(s.QuestComplete(turn,q,npc,0).Accepted,"idempotent");
    Check(!s.QuestComplete(Op(),q,npc,0).Accepted,"paid once");
    routes++;
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected}));
