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
    plain.CreateCharacter(Op(),"GLA");plain.BeforeContactChain(Op(),69178,79);
    Check(plain.QuestAccept(Op(),69179,1030295).Entry?.Seq==1,"off accept");
    Check(plain.QuestTalk(Op(),69179,1030294).Entry?.Seq==2,"off talk");
}
foreach(int right in new[]{1,2,3}){
    var k=new R.RouteKey("offline","10",69179,100+right);
    R.RouteLedger ledger=new(k,0,null,null,null);
    Pair.Snapshot? pair=null;
    R Open(){
        var s=new R(jobs,Path.GetFullPath($"light-{right}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger.Key.Quest==q?ledger:null);
        s.AttachPairedAdmission((o,a,q)=>pair);s.AttachLightRoute(true);
        return s;
    }
    R.SceneVisit Visit(R.SceneActor who,int scene,int[] movies)=>new(k,who,new(scene,[],[],movies),0,true,true,true,false);
    var first=new R.OpeningVisit(new(k,new(1030295,7935272,814,null),new(1,[new(1030294,7935271,814,0)],[],[]),0,true,true,true,false),0,false,0,true,true,null);
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.BeforeContactChain(Op(),69178,79);
        gil=s.GetInventorySnapshot(Op()).Gil;
        No(s.QuestAccept(Op(),69179,1030295));
        No(s.LightOffer(Op(),k,first,true));
        No(s.LightOffer(Op(),k,first with {Accepted=null},true,true));
        No(s.LightOffer(Op(),k,first with {Flag=true},true,true));
        Check(s.LightOffer(Op(),k,first,true,true).Entry?.Seq==1,"offer");
    }
    var prompt=new P.Open(8,"LogMessageContentOpen",70,746);
    R.LightStep[] steps=[];
    R.SceneActor[] cast=[new(1030297,7936234,814,6),new(1030298,7936235,814,7),
        new(1030300,7936237,814,9),new(1030301,7936238,814,10),new(1030299,7936236,814,8)];
    for(int i=0;i<2;i++){
        ledger=new(k,i+1,null,null,null);
        var op=Op();
        var visit=i==0?Visit(new(1030294,7935271,814,2),5,[2049]):
            new R.SceneVisit(k,new(1030302,7936240,814,5),new(8,cast,[],[]),0,true,true,true,false);
        var contact=new R.LightStep(op.Id,visit,visit.Target.Level,0,false,i==0?[4,5]:[8],i==0?1:right,i==0?null:prompt);
        using(var s=Open()){
            void Bad(R.LightStep bad){
                var test=Op();No(s.LightTalk(test,k,[..steps,bad with {Id=test.Id}],true));
            }
            No(s.QuestTalk(Op(),69179,visit.Target.Npc));
            Bad(contact with {Flag=true});Bad(contact with {AL=1});Bad(contact with {Scenes=[]});
            Bad(contact with {Visit=visit with {Cancelled=true}});
            Bad(contact with {Answer=i==0?2:4});
            if(i==0){
                Bad(contact with {Visit=visit with {Target=visit.Target with {Slot=0}}});
                Bad(contact with {Visit=visit with {Cast=visit.Cast with {Movies=[]}}});
            }else{
                Bad(contact with {Prompt=null});
                Bad(contact with {Visit=visit with {Cast=visit.Cast with {Bound=cast[..4]}}});
                var test=Op();No(s.LightTalk(test,k,[steps[0] with {Id="unknown"},contact with {Id=test.Id}],true));
            }
            steps=[..steps,contact];
            var ok=s.LightTalk(op,k,steps,true);
            Check(ok.Accepted && ok.Entry?.Seq==i+2,"stage "+i+" "+ok.Reason);
        }
        using(var s=Open())Check(s.LightTalk(op,k,steps,true).Accepted,"retry");
    }
    var active=new S.Active(k.Owner,k.Actor,69179,k.Attempt,101);
    var t=new S.Ticket(active,3,659,70,822);
    var boss=new E.Actor(t,789,8262,10190);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",14,true,true,false);
    int[] ids=[20400,20401,20402,20403,20404,20414];
    var evidence=new E.Evidence(ids.Select((id,i)=>new E.Mark(t,4,i,id,true)).ToArray(),new(boss,boss,true),result);
    var door=new P.Entry(t,t,new(814,7952706,2010233,853908,0,1900749),true,true,true,true,822);
    var f=new R.LightFight(steps,door,new(k.Owner,k.Actor,k.Attempt,69179,3,prompt,true),evidence);
    ledger=new(k,3,t,null,null);
    pair=new(k.Attempt,3,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.PairedObjectiveWon(Op(),active,evidence,true));Hold(s.StoryDutyWon(Op(),active,result,true));
        Hold(s.LightWon(Op(),k,f));Hold(s.LightWon(Op(),k,f with {Door=door with {Interacted=false}},true));
        Hold(s.LightWon(Op(),k,f with {Proof=evidence with {Marks=evidence.Marks[..5]}},true));
        Hold(s.LightWon(Op(),k,f with {Steps=[steps[0],steps[1] with {Answer=right%3+1}]},true));
        var ok=s.LightWon(Op(),k,f,true);
        Check(ok.Entry?.Seq==4 && ok.Checkpoint!=null,"first "+ok.Reason);win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(active,4,24,1,5020000,880,1,false,true,0);
    var ret=Op();
    var back=new R.LightReturn(f,win,arrival,9941946,[26,27],[2050],true,new(27,"LogMessageContentOpen",20064,753));
    ledger=new(k,4,t,win,null);pair=new(k.Attempt,4,t,null,win);
    S.Ack returned;
    using(var s=Open()){
        Hold(s.PairedDutyReturned(Op(),active,win,arrival,true));
        Hold(s.LightBack(Op(),k,back));Hold(s.LightBack(Op(),k,back with {Movies=[]},true));
        Hold(s.LightBack(Op(),k,back with {Arrival=arrival with {Territory=844}},true));
        Hold(s.LightBack(Op(),k,back with {Fight=f with {Steps=[]}},true));
        returned=s.LightBack(ret,k,back,true);
        Check(returned.Entry?.Seq==5,"return "+returned.Reason);
    }
    var second=active with {Instance=102};
    var t2=new S.Ticket(second,5,666,20064,846);
    var door2=new P.Entry(t2,t2,new(880,7955846,2010234,853909,0,1900753),true,true,true,true,846);
    var verdict=new S.Result(t2,t2,t2,result.Family,26,true,true,false);
    pair=new(k.Attempt,5,t2,new(win,ret.Id,arrival,returned),null);ledger=new(k,5,t2,null,null);
    using(var s=Open()){
        Check(P.SameVictory(second,5,door2,verdict,true),"second door");
        Hold(s.PairedDutyWon(Op(),second,verdict,true));Hold(s.StoryDutyWon(Op(),second,verdict,true));
        Hold(s.PairedObjectiveWon(Op(),second,evidence with {Verdict=verdict},true));
        Hold(s.StoryDutyVerified(Op(),second,evidence with {Verdict=verdict},true));
        Hold(s.LightWon(Op(),k,f,true));No(s.QuestComplete(Op(),69179,1030303,-1));
        int stage=s.GetQuestSnapshot(Op()).Active.Single().Seq;
        Check(stage==5 && s.GetInventorySnapshot(Op()).Gil==gil,"open");held.Add(stage);
        routes.Add(steps[1].Answer);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,routes=routes.Count,held}));
