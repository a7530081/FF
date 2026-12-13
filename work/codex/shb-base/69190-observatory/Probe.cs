#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using E=Reimagined.Runs.DutyObjective;
using Pair=Reimagined.Runs.PairedAdmission;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0;
var stages=new List<int>();
Operation Op()=>new($"observatory-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
var targets=JsonSerializer.Deserialize<int[][]>(File.ReadAllBytes("targets.json"))!;
var answers=new List<int>();
int held=0;
foreach(int test in new[]{0,1,2}){
    var k=new R.RouteKey("offline","10",69190,910+test);
    var next=k with {Quest=69209,Attempt=920+test};
    var stale=k with {Attempt=500};
    R.RouteLedger ledger=new(k,11,null,null,null);
    Pair.Snapshot? pair=null;
    R Open(){
        var s=new R(jobs,Path.GetFullPath($"stars-{test}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger.Key.Quest==q?ledger:null);
        s.AttachPairedAdmission((o,a,q)=>pair);
        return s;
    }
    var talk=Op();
    var v=new R.SceneVisit(k,new(1030576,7952827,844,34),new(37,[],[],[2069,2070]),0,true,true,true,false);
    var proof=new R.ObservatoryEvidence(k,talk.Id,v.Target,37,0,false,true,true,true,1,2,3,4,5);
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");
        s.AtLastDuty(Op(),69190,test==0?7:11);
        gil=s.GetInventorySnapshot(Op()).Gil;
        Check(!s.GetInventorySnapshot(Op()).Slots.Any(x=>x.ItemId is 23992 or 27904),"preexisting");
    }
    if(test==0){
        var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,101);
        var t=new S.Ticket(a,7,652,67,838);
        var boss=new E.Actor(t,789,8210,10177);
        var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",21,true,true,false);
        int[] ids=[21400,21401,21402,21403,21404,21419];
        var evidence=new E.Evidence(ids.Select((id,i)=>new E.Mark(t,5,i,id,true)).ToArray(),new(boss,boss,true),result);
        var door=new P.Entry(t,t,new(818,7952767,2010235,853910,0,1900750),true,true,true,true,838);
        pair=new(k.Attempt,7,t,null,null);
        S.Win win;
        using(var s=Open()){
            Check(P.SameVictory(a,7,door,result,true),"first door");
            Check(!s.PairedObjectiveWon(Op(),a,evidence with {Marks=evidence.Marks[..5]},true).Accepted,"short");
            var ack=s.PairedObjectiveWon(Op(),a,evidence,true);
            Check(ack.Entry?.Seq==8 && ack.Checkpoint!=null,"first "+ack.Reason);
            win=ack.Checkpoint!;
        }
        var arrival=new S.Arrival(a,8,28,1,5020000,881,1,false,true,0);
        var ret=Op();
        pair=new(k.Attempt,8,t,null,win);
        S.Ack returned;
        using(var s=Open()){
            returned=s.PairedDutyReturned(ret,a,win,arrival,true);
            Check(returned.Entry?.Seq==9,"return "+returned.Reason);
        }
        var second=a with {Instance=102};
        var t2=new S.Ticket(second,9,687,20066,847);
        var door2=new P.Entry(t2,t2,new(881,7955914,2010236,853911,0,1900757),true,true,true,true,847);
        var verdict=new S.Result(t2,t2,t2,result.Family,30,true,true,false);
        pair=new(k.Attempt,9,t2,new(win,ret.Id,arrival,returned),null);
        using(var s=Open()){
            Check(P.SameVictory(second,9,door2,verdict,true),"second admission control");
            Check(s.PairedObjectiveWon(Op(),second,evidence with {Marks=[],Verdict=verdict},true).Reason=="missing-paired-evidence","empty");
            Check(s.PairedObjectiveWon(Op(),second,evidence with {Verdict=verdict},true).Reason=="unverified-objective","borrowed");
            No(s.ObservatoryTalk(talk,k,v,(_,_)=>proof,true));
            held=s.GetQuestSnapshot(Op()).Active.Single().Seq;
            Check(held==9,"cannot skip");
        }
        continue;
    }
    using(var s=Open()){
        No(s.ObservatoryTalk(talk,k,v,(_,_)=>proof));
        No(s.ObservatoryTalk(talk,k,v,null,true));
        foreach(var bad in new[]{proof with {Flag=true},proof with {AL=1},proof with {Advanced=null},proof with {Accepted=false},
            proof with {Ended=false},proof with {Id="wrong"},proof with {Key=stale},proof with {Scene=35},
            proof with {Changed=4},proof with {SecondMovie=2},proof with {FirstMovie=1},proof with {Finished=3}})
            No(s.ObservatoryTalk(talk,k,v,(_,_)=>bad,true));
        foreach(var row in targets){
            var actor=new R.SceneActor(row[4],row[1],844,row[2]);
            No(s.ObservatoryTalk(talk,k,v with {Target=actor},(_,_)=>proof with {Actor=actor},true));
            if(row[0]==1030576)continue;
            var other=new R.SceneActor(row[0],row[1],844,row[2]);
            No(s.ObservatoryTalk(talk,k,v with {Target=other,Cast=new(row[3],[],[],[])},(_,_)=>proof with {Actor=other,Scene=row[3]},true));
        }
        foreach(var bad in new[]{v with {Cast=new(37,[],[],[2070,2069])},v with {Cast=new(37,[],[],[2069])},
            v with {Finished=null},v with {Cancelled=true},v with {Dispatched=false}})
            No(s.ObservatoryTalk(talk,k,bad,(_,_)=>proof,true));
        var ack=s.ObservatoryTalk(talk,k,v,(_,_)=>proof,true);
        Check(ack.Entry?.Seq==255,"contact "+ack.Reason);
    }
    var pay=Op();
    var r=v with {Target=new(1031257,8035854,351,41),Cast=new(44,[],[],[])};
    var claim=new R.ObservatoryClaim(k,pay.Id,6,7,8,9,10,test,true,true);
    var offer=new R.OpeningVisit(r with {Key=next,Target=r.Target with {Slot=null},Cast=new(1,[],[],[])},0,false,0,true,true,null);
    using(var s=Open()){
        Check(s.ObservatoryTalk(talk,k,v,(_,_)=>proof,true).Entry?.Seq==255,"contact retry");
        ledger=new(next,0,null,null,null);
        No(s.AfterObservatory(Op(),next,offer,true,true));
        ledger=new(k,255,null,null,null);
        No(s.ObservatoryReport(pay,k,v,proof,r,(_,_)=>claim));
        foreach(var bad in new[]{claim with {Arrival=5},claim with {Answer=0},claim with {Answer=null},claim with {Done=false},
            claim with {Menu=9},claim with {Delivered=false},claim with {Key=stale}})
            No(s.ObservatoryReport(pay,k,v,proof,r,(_,_)=>bad,true));
        No(s.ObservatoryReport(pay,k,v,proof with {Id="missing"},r,(_,_)=>claim,true));
        No(s.ObservatoryReport(pay,k,v,proof with {Changed=4},r,(_,_)=>claim,true));
        No(s.ObservatoryReport(pay,k,v,proof,r with {Target=new(1029800,7928426,842,42)},(_,_)=>claim,true));
        Check(s.GetInventorySnapshot(Op()).Gil==gil,"early pay");
        var ack=s.ObservatoryReport(pay,k,v,proof,r,(_,_)=>claim,true);
        Check(ack.Cleared && ack.Reward?.Gil==7500,"pay "+ack.Reason);
    }
    using(var s=Open()){
        Check(s.ObservatoryReport(pay,k,v,proof,r,(_,_)=>claim,true).Accepted,"retry");
        var secondPay=Op();
        No(s.ObservatoryReport(secondPay,k,v,proof,r,(_,_)=>claim with {Id=secondPay.Id},true));
        var inv=s.GetInventorySnapshot(Op());
        Check(inv.Gil==gil+7500,"balance");
        foreach(int id in new[]{23992,27904})Check(inv.Slots.Where(x=>x.ItemId==id && !x.Hq).Sum(x=>x.Quantity)==1,"item");
        ledger=new(next,0,null,null,null);
        No(s.AfterObservatory(Op(),next,offer,true));
        Check(s.AfterObservatory(Op(),next,offer,true,true).Entry?.Seq==1,"next");
        answers.Add(test);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,held,answers}));
