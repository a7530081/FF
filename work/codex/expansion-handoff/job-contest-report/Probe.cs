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
S Open(){var s=new S(jobs,Path.GetFullPath($"contest-{routes}.json"));s.AttachItems(items,starter);s.AttachQuests(book);return s;}

const int q=70393,npc=1049803;
foreach(var (qty,line) in new[]{(5,111),(6,112),(7,112),(8,113),(9,113)}){
    routes++;
    var o=Op();var trade=Op();
    var a=new S.Contest("test","10",o.Id,11,q,4,28,1049802,613,10407026,41,2003502,qty,line,qty%2,2003501,1,true,true,false,false,true);
    var t=new S.ContestTrade(a,trade.Id,npc,628,10407486,45,2003501,1,0,true,false);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,4);
        Check(s.ObserveContest(o,a,_=>a)==-1,"off");
        foreach(var x in new[]{a with{Scene=45},a with{Slot=29},a with{Npc=npc},a with{Place=0},a with{Zone=628},
            a with{Line=line==113?112:113},a with{CountItem=t.Item},a with{Quantity=0},a with{Remaining=qty+1},
            a with{RewardItem=a.CountItem},a with{Held=0},a with{FlagBefore=true},a with{FlagAfter=false},
            a with{Cancelled=true},a with{Success=false},a with{Active=false}}){
            var u=Op();var bad=x with{Token=u.Id};
            Check(s.ObserveContest(u,bad,_=>bad,true)==-1,"bad contest");rejected++;
        }
        Check(s.ObserveContest(o,a,_=>a,true)==255,"contest");
    }
    using(var s=Open()){
        var p=s.GetQuestSnapshot(Op()).Active.Single();
        Check(p.Counters["UI8BL"]==a.Remaining && p.Counters["UI8BH"]==1,"counters");
        Check(s.QuestComplete(Op(),q,npc,0).Reason=="pending-job-trade","premature");
        Check(s.ObserveContestTrade(trade,t,_=>t)==-1,"trade off");
        foreach(var x in new[]{t with{Prior=a with{Attempt=12}},t with{Item=a.CountItem},t with{Npc=a.Npc},
            t with{Zone=613},t with{Scene=41},t with{After=1},t with{Committed=false},t with{Cancelled=true}}){
            var u=Op();var bad=x with{Token=u.Id};
            Check(s.ObserveContestTrade(u,bad,_=>bad,true)==-1,"bad trade");rejected++;
        }
        Check(s.QuestComplete(Op(),q,npc,0).Reason=="pending-job-trade","blocked");
        Check(s.ObserveContestTrade(trade,t,_=>t,true)==255,"trade");
    }
    using var after=Open();
    Check(after.ObserveContestTrade(trade,t,_=>t,true)==255,"retry");
    var turn=Op();var result=after.QuestComplete(turn,q,npc,0);
    Check(result.Accepted && result.Cleared,"complete "+result.Reason);
    Check(after.QuestComplete(turn,q,npc,0).Accepted,"idempotent");
    Check(!after.QuestComplete(Op(),q,npc,0).Accepted,"once");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected}));
