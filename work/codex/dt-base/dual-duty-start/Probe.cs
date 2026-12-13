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
var routes=new HashSet<(int,int)>();
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null && ack.Checkpoint==null,"unsafe victory");denied++;}
foreach(var (id,answer) in new[]{(70495,1),(70495,2),(70840,0)}){
    bool a=id==70495;
    int issuer=a?1048011:1048161;
    var k=new R.RouteKey("offline","10",id,100+answer);
    R.RouteLedger ledger=new(k,0,null,null,null);
    Pair.Snapshot? pair=null;
    R Open(bool on=true){
        var s=new R(jobs,Path.GetFullPath($"{id}-{answer}-{on}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,c,q)=>ledger.Key.Quest==q?ledger:null);
        s.AttachPairedAdmission((o,c,q)=>pair);s.AttachDawnDualRoute(on);
        return s;
    }
    R.SceneActor actor=a?new(1048014,10406987,1192,3):new(1053865,11555152,1186,5);
    using(var s=Open(false)){
        s.CreateCharacter(Op(),"GLA");s.BeforeContactChain(Op(),id-1,100);
        Check(s.QuestAccept(Op(),id,issuer).Entry?.Seq==1 && s.QuestTalk(Op(),id,actor.Npc).Entry?.Seq==2,"off");
    }
    R.SceneActor[] friends=a?[new(1048010,10406937,1192,0),new(1048012,10406939,1192,1),new(1048013,10406940,1192,2)]:
        [new(1053860,11547251,1207,0),new(1053861,11547254,1207,1),new(1053862,11547256,1207,2),
         new(1053863,11547257,1207,3),new(1053864,11547259,1207,4)];
    R.OpeningVisit first=new(new(k,new(issuer,a?10406938:10414091,a?1192:1207,null),new(1,friends,[],[]),0,true,true,true,false),0,false,0,true,true,null);
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.BeforeContactChain(Op(),id-1,100);
        gil=s.GetInventorySnapshot(Op()).Gil;
        No(s.QuestAccept(Op(),id,issuer));
        No(s.DawnDualOffer(Op(),k,first,true));
        No(s.DawnDualOffer(Op(),k,first with {Accepted=null},true,true));
        No(s.DawnDualOffer(Op(),k,first with {Visit=first.Visit with {Cast=first.Visit.Cast with {Bound=[]}}},true,true));
        Check(s.DawnDualOffer(Op(),k,first,true,true).Entry?.Seq==1,"accept");
    }
    ledger=new(k,1,null,null,null);
    R.SceneActor[] cast=a?[new(1048015,10406988,1192,4),new(1048016,10406989,1192,5),new(1048017,10406990,1192,6)]:
        [new(1053866,11555154,1186,6),new(1053867,11555155,1186,7),new(1053868,11555162,1186,8),
        new(1053869,11555166,1186,9),new(1053870,11555170,1186,10)];
    P.Open prompt=a?new(5,"LogMessageContentOpen",95,1254):new(7,"InstanceDungeonOpenDisplay",101,1387);
    R.SceneVisit visit=new(k,actor,new(prompt.Scene,cast,a?[]:[1047302],[]),0,true,true,true,false);
    var op=Op();
    R.DawnDualStep step=new(op.Id,visit,actor.Level,0,false,[prompt.Scene],a?answer:null,prompt);
    using(var s=Open()){
        void Bad(R.DawnDualStep bad){
            var test=Op();No(s.DawnDualTalk(test,k,[bad with {Id=test.Id}],true));
        }
        No(s.QuestTalk(Op(),id,actor.Npc));
        Bad(step with {AL=1});Bad(step with {Flag=true});Bad(step with {Answer=3});
        Bad(step with {Visit=visit with {Cast=visit.Cast with {Bound=cast[..^1]}}});
        Bad(step with {Visit=visit with {Cast=visit.Cast with {Created=a?[1047302]:[]}}});
        Bad(step with {Prompt=null});Bad(step with {Visit=visit with {Cancelled=true}});
        Check(s.DawnDualTalk(op,k,[step],true).Entry?.Seq==2,"talk");
    }
    using(var s=Open())Check(s.DawnDualTalk(op,k,[step],true).Accepted,"retry");
    var active=new S.Active(k.Owner,k.Actor,id,k.Attempt,101);
    var t=new S.Ticket(active,2,a?827:1027,a?95:101,a?1199:1266);
    var boss=new E.Actor(t,789,a?12729:13749,a?16846:18318);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",a?7:12,true,true,false);
    var evidence=new E.Evidence(Enumerable.Range(a?38700:42114,6).Select((v,i)=>new E.Mark(t,a?77:96,i,v,true)).ToArray(),new(boss,boss,true),result);
    var door=new P.Entry(t,t,a?new(1192,10406999,2013791,854751,0,1900853):new(1186,11555207,2014676,854988,0,1900861),true,true,true,true,a?1199:1266);
    var f=new R.DawnDualFight([step],door,new(k.Owner,k.Actor,k.Attempt,id,2,prompt,true),evidence);
    ledger=new(k,2,t,null,null);pair=new(k.Attempt,2,t,null,null);

    S.Win win;
    using(var s=Open()){
        Hold(s.PairedObjectiveWon(Op(),active,evidence,true));Hold(s.StoryDutyWon(Op(),active,result,true));
        Hold(s.DawnDualWon(Op(),k,f));Hold(s.DawnDualWon(Op(),k,f with {Door=door with {Interacted=false}},true));
        Hold(s.DawnDualWon(Op(),k,f with {Proof=evidence with {Marks=evidence.Marks[..5]}},true));
        Hold(s.DawnDualWon(Op(),k,f with {Steps=[step with {Id="stale"}]},true));
        var ok=s.DawnDualWon(Op(),k,f,true);
        Check(ok.Entry?.Seq==3 && ok.Checkpoint!=null,"first "+ok.Reason);win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(active,3,a?12:20,1,5020000,a?1221:1275,1,false,true,0);
    var ret=Op();
    var back=new R.DawnDualReturn(f,win,arrival,a?10407017:11556880,a?[13]:[21],a?[3517,3402]:[3580,3581],true,a?new(13,"LogMessageContentOpen",20095,1257):new(21,"InstanceDungeonOpenDisplay",20100,1388));
    ledger=new(k,3,t,win,null);pair=new(k.Attempt,3,t,null,win);
    S.Ack returned;
    using(var s=Open()){
        Hold(s.PairedDutyReturned(Op(),active,win,arrival,true));
        Hold(s.DawnDualBack(Op(),k,back));Hold(s.DawnDualBack(Op(),k,back with {Movies=[]},true));
        Hold(s.DawnDualBack(Op(),k,back with {Arrival=arrival with {Territory=844}},true));
        Hold(s.DawnDualBack(Op(),k,back with {Fight=f with {Steps=[]}},true));
        returned=s.DawnDualBack(ret,k,back,true);
        Check(returned.Entry?.Seq==4,"return "+returned.Reason);
    }
    var second=active with {Instance=102};
    var t2=new S.Ticket(second,4,a?984:1030,a?20095:20100,a?1202:1270);
    var door2=new P.Entry(t2,t2,a?new(1221,10601213,2013792,854752,0,1900856):new(1275,11556915,2014677,854992,0,1900870),true,true,true,true,a?1202:1270);
    var verdict=new S.Result(t2,t2,t2,result.Family,a?14:22,true,true,false);
    pair=new(k.Attempt,4,t2,new(win,ret.Id,arrival,returned),null);ledger=new(k,4,t2,null,null);
    using(var s=Open()){
        Check(P.SameVictory(second,4,door2,verdict,true),"second door");
        Hold(s.PairedDutyWon(Op(),second,verdict,true));Hold(s.StoryDutyWon(Op(),second,verdict,true));
        Hold(s.PairedObjectiveWon(Op(),second,evidence with {Verdict=verdict},true));
        Hold(s.StoryDutyVerified(Op(),second,evidence with {Verdict=verdict},true));
        Hold(s.DawnDualWon(Op(),k,f,true));No(s.QuestComplete(Op(),id,issuer,-1));
        int stage=s.GetQuestSnapshot(Op()).Active.Single().Seq;
        Check(stage==4 && s.GetInventorySnapshot(Op()).Gil==gil,"open");held.Add(stage);
        routes.Add((id,answer));
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,routes=routes.Count,paths=routes.Select(x=>new[]{x.Item1,x.Item2}),held}));
