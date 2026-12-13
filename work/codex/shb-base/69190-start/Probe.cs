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
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"skyarrival-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var held=new List<int>();
var routes=new HashSet<(int,int)>();
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null && ack.Checkpoint==null,"unsafe victory");denied++;}
using(var plain=new R(jobs,Path.GetFullPath("off.json"))){
    plain.AttachItems(items,starter);plain.AttachQuests(book);
    plain.CreateCharacter(Op(),"GLA");plain.BeforeContactChain(Op(),69189,80);
    Check(plain.QuestAccept(Op(),69190,1030557).Entry?.Seq==1,"off accept");
    Check(plain.QuestTalk(Op(),69190,1030556).Entry?.Seq==2,"off talk");
}
foreach(int left in new[]{1,2})
foreach(int right in new[]{1,2,3}){
    var k=new R.RouteKey("offline","10",69190,100+left*10+right);
    R.RouteLedger ledger=new(k,0,null,null,null);
    Pair.Snapshot? pair=null;
    R Open(){
        var s=new R(jobs,Path.GetFullPath($"stars-{left}-{right}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger.Key.Quest==q?ledger:null);
        s.AttachPairedAdmission((o,a,q)=>pair);s.AttachStarsRoute(true);
        return s;
    }
    R.SceneVisit Visit(R.SceneActor who,int scene,int[] movies)=>new(k,who,new(scene,[],[],movies),0,true,true,true,false);
    var first=new R.OpeningVisit(Visit(new(1030557,7952534,818,null),1,[]),0,false,0,true,true,null);
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.BeforeContactChain(Op(),69189,80);
        gil=s.GetInventorySnapshot(Op()).Gil;
        No(s.QuestAccept(Op(),69190,1030557));
        No(s.StarsOffer(Op(),k,first,true));
        No(s.StarsOffer(Op(),k,first with {Accepted=null},true,true));
        No(s.StarsOffer(Op(),k,first with {Flag=true},true,true));
        Check(s.StarsOffer(Op(),k,first,true,true).Entry?.Seq==1,"offer");
    }
    int[] npcs=[1030556,1030561,1030560,1030558,1030559,1030562];
    int[] levels=[7952533,7952540,7952539,7952536,7952538,7952549];
    int[] slots=[5,10,14,17,19,20];
    int[] scenes=[7,12,16,19,21,24];
    var prompt=new P.Open(24,"LogMessageContentOpen",67,747);
    R.StarStep[] steps=[];
    for(int i=0;i<6;i++){
        ledger=new(k,i+1,null,null,null);
        var op=Op();
        var visit=Visit(new(npcs[i],levels[i],818,slots[i]),scenes[i],i==5?[2064]:[]);
        var contact=new R.StarStep(op.Id,visit,i==5?7952552:levels[i],i<4?0:null,i<4?false:null,
            i==5?[22,23,24]:[scenes[i]],i==4?[left,right]:[],i<4?null:true,i<4?null:false,i<4?null:false,i==5?prompt:null);
        using(var s=Open()){
            void Reject(R.StarStep bad)=>No(s.StarsTalk(op,k,[..steps,bad],true));
            No(s.QuestTalk(Op(),69190,npcs[i]));
            No(s.StarsTalk(op,k,[..steps,contact]));
            Reject(contact with {Visit=visit with {Cancelled=true}});
            Reject(contact with {Visit=visit with {Target=visit.Target with {Slot=0}}});
            Reject(contact with {Scenes=[2]});
            Reject(contact with {Flag=true});
            if(i>=4){
                Reject(contact with {DefaultDispatch=null});Reject(contact with {CalledAccept=true});
            }
            if(i==4){
                Reject(contact with {Answers=[left]});Reject(contact with {Answers=[3,right]});
                Reject(contact with {Answers=[left,4]});
            }
            if(i==5){
                Reject(contact with {Visit=visit with {Target=visit.Target with {Level=7952552}}});
                Reject(contact with {Marker=7952549});Reject(contact with {Prompt=null});
                Reject(contact with {Visit=visit with {Cast=new(24,[],[],[])}});
            }
            if(i>0){
                var bad=Op();
                No(s.StarsTalk(bad,k,[..steps[..^1],steps[^1] with {Id="stale"},contact with {Id=bad.Id}],true));
            }
            steps=[..steps,contact];
            var ok=s.StarsTalk(op,k,steps,true);
            Check(ok.Accepted && ok.Entry?.Seq==i+2,"stage "+i+" "+ok.Reason);
        }
        using(var s=Open())Check(s.StarsTalk(op,k,steps,true).Accepted,"retry");
    }
    var active=new S.Active(k.Owner,k.Actor,69190,k.Attempt,101);
    var t=new S.Ticket(active,7,652,67,838);
    var boss=new E.Actor(t,789,8210,10177);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",21,true,true,false);
    int[] ids=[21400,21401,21402,21403,21404,21419];
    var evidence=new E.Evidence(ids.Select((id,i)=>new E.Mark(t,5,i,id,true)).ToArray(),new(boss,boss,true),result);
    var door=new P.Entry(t,t,new(818,7952767,2010235,853910,0,1900750),true,true,true,true,838);
    var f=new R.StarsFight(steps,door,new(k.Owner,k.Actor,k.Attempt,69190,7,prompt,true),evidence);
    ledger=new(k,7,t,null,null);
    pair=new(k.Attempt,7,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.PairedObjectiveWon(Op(),active,evidence,true));Hold(s.StoryDutyWon(Op(),active,result,true));
        Hold(s.StarsWon(Op(),k,f));Hold(s.StarsWon(Op(),k,f with {Door=door with {Interacted=false}},true));
        Hold(s.StarsWon(Op(),k,f with {Proof=evidence with {Marks=evidence.Marks[..5]}},true));
        Hold(s.StarsWon(Op(),k,f with {Steps=[..steps[..4],steps[4] with {Answers=[3-left,right]},steps[5]]},true));
        var ok=s.StarsWon(Op(),k,f,true);
        Check(ok.Entry?.Seq==8 && ok.Checkpoint!=null,"first "+ok.Reason);win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(active,8,28,1,5020000,881,1,false,true,0);
    var ret=Op();
    var back=new R.StarsReturn(f,win,arrival,9942731,[31,32],[2065],true,new(32,"LogMessageContentOpen",20066,750));
    ledger=new(k,8,t,win,null);pair=new(k.Attempt,8,t,null,win);
    S.Ack returned;
    using(var s=Open()){
        Hold(s.PairedDutyReturned(Op(),active,win,arrival,true));
        Hold(s.StarsBack(Op(),k,back));Hold(s.StarsBack(Op(),k,back with {Movies=[]},true));
        Hold(s.StarsBack(Op(),k,back with {Arrival=arrival with {Territory=844}},true));
        Hold(s.StarsBack(Op(),k,back with {Fight=f with {Steps=[]}},true));
        returned=s.StarsBack(ret,k,back,true);
        Check(returned.Entry?.Seq==9,"return "+returned.Reason);
    }
    var second=active with {Instance=102};
    var t2=new S.Ticket(second,9,687,20066,847);
    var door2=new P.Entry(t2,t2,new(881,7955914,2010236,853911,0,1900757),true,true,true,true,847);
    var verdict=new S.Result(t2,t2,t2,result.Family,30,true,true,false);
    pair=new(k.Attempt,9,t2,new(win,ret.Id,arrival,returned),null);ledger=new(k,9,t2,null,null);
    using(var s=Open()){
        Check(P.SameVictory(second,9,door2,verdict,true),"second door");
        Hold(s.PairedDutyWon(Op(),second,verdict,true));Hold(s.StoryDutyWon(Op(),second,verdict,true));
        Hold(s.PairedObjectiveWon(Op(),second,evidence with {Verdict=verdict},true));
        Hold(s.StoryDutyVerified(Op(),second,evidence with {Verdict=verdict},true));
        Hold(s.StarsWon(Op(),k,f,true));No(s.QuestComplete(Op(),69190,1031257,-1));
        int stage=s.GetQuestSnapshot(Op()).Active.Single().Seq;
        Check(stage==9 && s.GetInventorySnapshot(Op()).Gil==gil,"open");held.Add(stage);
        routes.Add((steps[4].Answers[0],steps[4].Answers[1]));
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,routes=routes.Count,held}));
