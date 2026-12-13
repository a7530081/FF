#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using Pair=Reimagined.Runs.PairedAdmission;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0;
Operation Op()=>new($"skyarrival-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var held=new List<int>();
var routes=new HashSet<int>();
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null && ack.Checkpoint==null,"unsafe victory");denied++;}
using(var plain=new R(jobs,Path.GetFullPath("off.json"))){
    plain.AttachItems(items,starter);plain.AttachQuests(book);
    plain.CreateCharacter(Op(),"GLA");plain.BeforeContactChain(Op(),69999,90);
    Check(plain.QuestAccept(Op(),70000,1042216).Entry?.Seq==1,"off accept");
}
foreach(int i in new[]{1,2,3}){
    var k=new R.RouteKey("offline","10",70000,100+i);
    R.RouteLedger ledger=new(k,0,null,null,null);
    var active=new S.Active(k.Owner,k.Actor,70000,k.Attempt,101);
    var second=active with {Instance=102};
    var t=new S.Ticket(active,1,792,84,973);
    var u=new S.Ticket(second,3,796,20079,997);
    P.Open prompt=new(1,"LogMessageContentOpen",84,1001);
    R.OpeningVisit first=new(new(k,new(1042216,9064134,960,null),new(1,[],[],[]),0,true,true,true,false),0,false,0,true,true,prompt);
    R Open(){
        var s=new R(jobs,Path.GetFullPath($"end-{i}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger);
        s.AttachPairedAdmission((o,a,q)=>new(k.Attempt,1,t,null,null));s.AttachEndRoute(true);
        return s;
    }
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.BeforeContactChain(Op(),69999,90);
        gil=s.GetInventorySnapshot(Op()).Gil;
        No(s.QuestAccept(Op(),70000,1042216));
        No(s.EndOffer(Op(),k,first,i,true));
        No(s.EndOffer(Op(),k,first,i,false,true));
        No(s.EndOffer(Op(),k,first,0,true,true));
        No(s.EndOffer(Op(),k,first,4,true,true));
        No(s.EndOffer(Op(),k,first with {Accepted=null},i,true,true));
        No(s.EndOffer(Op(),k,first with {Prompt=null},i,true,true));
        No(s.EndOffer(Op(),k,first with {Flag=true},i,true,true));
        var ok=s.EndOffer(Op(),k,first,i,true,true);
        Check(ok.Entry?.Seq==1,"accept "+ok.Reason);
    }
    const string family="DIRECTOR_RESULT_ID_INSTANCE_CONTENT";
    R.EndLeg a=new(new(k.Owner,k.Actor,k.Attempt,70000,1,prompt,true),
        new(t,t,new(960,8961296,2012370,854527,0,1900793),true,true,true,true,973),
        new(t,t,t,family,1,true,true,false),new(active,2,9,1,5020000,1029,1,false,true,0),8962536,2724);
    R.EndLeg b=new(new(k.Owner,k.Actor,k.Attempt,70000,3,new(11,"LogMessageContentOpen",20079,1004),true),
        new(u,u,new(1029,8962534,2012371,854528,0,1900792),true,true,true,true,997),
        new(u,u,u,family,11,true,true,false),new(second,4,13,1,5020000,1026,1,false,true,0),8962247,2725);
    Check(R.EndShape(k,a,b,true),"shape");
    Check(!R.EndShape(k,a,b) && !R.EndShape(k,b,a,true),"order");
    foreach(var x in new[]{a with {Movie=2725},a with {Marker=8962247},a with {Door=b.Door},
        a with {Outcome=b.Outcome},a with {Back=b.Back},a with {Notice=b.Notice}})
        Check(!R.EndShape(k,x,b,true),"mix");
    Check(!R.EndShape(k,a,b with {Back=b.Back with {Territory=1029}},true),"zone");
    ledger=new(k,1,t,null,null);
    using(var s=Open()){
        No(s.QuestTalk(Op(),70000,1041173));No(s.QuestComplete(Op(),70000,1041179,-1));
        Hold(s.PairedDutyWon(Op(),active,a.Outcome,true));Hold(s.StoryDutyWon(Op(),active,a.Outcome,true));
        Hold(s.PairedDutyWon(Op(),second,b.Outcome,true));
        int seq=s.GetQuestSnapshot(Op()).Active.Single().Seq;
        Check(seq==1 && s.GetInventorySnapshot(Op()).Gil==gil,"open");held.Add(seq);routes.Add(i);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,routes=routes.Count,held}));
