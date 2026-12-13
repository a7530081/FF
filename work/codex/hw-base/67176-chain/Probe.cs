#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using E=Reimagined.Runs.DutyObjective;
using T=Reimagined.Runs.DutyTurnIn;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0;
var stages=new List<int>();
Operation Op()=>new($"ally-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
var paths=new List<int>();
var casts=JsonSerializer.Deserialize<int[][][]>(File.ReadAllText("casts.json"))!;
R.SceneActor[] Bound(int i)=>casts[i].Select(x=>new R.SceneActor(x[0],x[1],x[2],x[3])).ToArray();
void Hold(S.Ack a){Check(!a.Accepted && a.Entry==null,"changed");denied++;}

int paid=0;
int?[] answers=[1,2,3,0,null];
void First(string file,int scene){

    var k=new R.RouteKey("offline","10",67176,scene+100);
    var other=k with {Attempt=999};
    var next=k with {Quest=67177,Attempt=500};
    R.RouteLedger ledger=new(k,0,null,null,null);
    R Open(){
        var s=new R(jobs,Path.GetFullPath(file));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger.Key.Quest==q?ledger:null);
        return s;
    }
    R.SceneVisit V(R.SceneActor actor,R.Appearance cast)=>new(k,actor,cast,0,true,true,true,false);
    var offer=new R.OpeningVisit(V(new(1012780,5864734,418,null),new(1,Bound(0),[],[])),0,false,0,true,true,null);
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");
        No(s.TakeAlly(Op(),k,offer,true,true));
        s.BeforeContactChain(Op(),67175,57);
        gil=s.GetInventorySnapshot(Op()).Gil;
        No(s.TakeAlly(Op(),k,offer,true));
        No(s.TakeAlly(Op(),k,offer with {Offered=false},true,true));
        Check(s.TakeAlly(Op(),k,offer,true,true).Entry?.Seq==1,"accept");
    }
    var guard=new R.SceneActor(1013101,5858369,419,21);
    R.AllyTalk Talk(int stage)=>stage switch{
        1=>new(V(new(1012778,5864731,418,6),new(8,Bound(1),[],[])),0,false,null,null,null),
        2=>new(V(new(1012212,5841298,419,13),new(15,[],[],[])),0,false,new(k.Owner,k.Actor,k.Attempt,67176,3,new(15,"LogMessageContentOpen",34,305),true),null,null),
        5=>new(V(new(1012212,5841298,419,20),new(scene,[],[],[])),0,false,null,null,null),
        6=>new(V(guard,new(22,[],[],[])),0,false,null,V(guard,new(23,[],[],[857])),true),
        _=>throw new Exception()};
    R.AllyDispatch Contact(int stage){
        var e=Talk(stage);var v=e.Visit;var op=Op();int to=stage==6?255:stage+1;
        var d=new R.AllyDispatch(k,op.Id,stage,to,v.Target,v.Cast.Scene,1,2,3,4,true,true);
        ledger=new(k,stage,null,null,null);
        using(var s=Open()){
            No(s.AllyContact(op,k,stage,e,(_,_)=>d));
            No(s.AllyContact(op,k,stage,e,null,true));
            foreach(var wrong in new[]{d with {Key=other},d with {Operation="stale"},d with {Scene=scene==21?24:21},
                d with {Successful=null},d with {Accepted=false},d with {Changed=3},d with {Next=2+to}})
                No(s.AllyContact(op,k,stage,e,(_,_)=>wrong,true));
            No(s.AllyContact(op,k,stage,e with {Visit=v with {Cancelled=true}},(_,_)=>d,true));
            No(s.AllyContact(op,k,stage,e with {Visit=v with {Finished=false}},(_,_)=>d,true));
            if(stage==5){
                foreach(var tgt in new[]{v.Target with {Npc=1012783},v.Target with {Slot=13},v.Target with {Slot=22}}){
                    No(s.AllyContact(op,k,stage,e with {Visit=v with {Target=tgt}},(_,_)=>d with {Target=tgt},true));
                }
                No(s.AllyContact(op,k,stage,e with {Visit=v with {Cast=new(17,[],[],[])}},(_,_)=>d with {Scene=17},true));
            }
            if(stage==6){
                No(s.AllyContact(op,k,stage,e with {Follow=null},(_,_)=>d,true));
                No(s.AllyContact(op,k,stage,e with {Ordered=false},(_,_)=>d,true));
            }
            var ack=s.AllyContact(op,k,stage,e,(_,_)=>d,true);
            Check(ack.Entry?.Seq==to,"stage "+stage+" "+ack.Reason);
        }
        using(var s=Open()){
            Check(s.AllyContact(op,k,stage,e,(_,_)=>d,true).Entry?.Seq==to,"retry");
            var dup=Op();
            No(s.AllyContact(dup,k,stage,e,(_,_)=>d with {Operation=dup.Id},true));
        }
        return d;
    }
    Contact(1);var last=Contact(2);
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,3,34,34,1066);
    var entry=new P.Entry(t,t,new(419,5864780,2005548,852836,0,1900621),true,true,true,true,1066);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",15,true,true,false);
    ledger=new(k,3,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.AllyWon(Op(),k,entry,result,Talk(2),last));
        Hold(s.AllyWon(Op(),k,entry,result,Talk(2),last with {Changed=5},true));
        Hold(s.AllyWon(Op(),k,entry,result with {Won=false},Talk(2),last,true));
        Hold(s.AllyWon(Op(),k,entry with {Selected=false},result,Talk(2),last,true));
        var ack=s.AllyWon(Op(),k,entry,result,Talk(2),last,true);
        Check(ack.Entry?.Seq==4 && ack.Checkpoint!=null,"win "+ack.Reason);
        win=ack.Checkpoint!;
    }
    ledger=new(k,4,t,win,null);
    var back=new R.DirectBack(win,new(a,4,18,1,5020000,419,1,false,true,0),19,[856],true);
    using(var s=Open()){
        Hold(s.AllyReturn(Op(),k,back,10181226));
        Hold(s.AllyReturn(Op(),k,back,5841298,true));
        Hold(s.AllyReturn(Op(),k,back with {MovieEnded=false},10181226,true));
        var ack=s.AllyReturn(Op(),k,back,10181226,true);
        Check(ack.Entry?.Seq==5,"back "+ack.Reason);
    }
    Contact(5);Contact(6);
    var report=V(new(1013227,5865011,419,23),new(25,[],[],[]));
    var post=offer with {Visit=V(new(1013227,5865011,419,null),new(1,[new(1012580,5852706,419,0)],[],[])) with {Key=next}};
    var pay=Op();
    using(var s=Open()){
        ledger=new(next,0,null,null,null);
        No(s.TakeAlly(Op(),next,post,true,true));
        ledger=new(k,255,null,null,null);
        No(s.AllyReport(Op(),k,report,true,true));
        No(s.AllyReport(Op(),k,report with {Target=new(1012776,5864726,418,23)},true,true,true));
        No(s.AllyReport(Op(),k,report,false,true,true));
        Check(s.AllyReport(pay,k,report,true,true,true).Cleared,"claim");
    }
    using(var s=Open()){
        Check(s.AllyReport(pay,k,report,true,true,true).Accepted,"retry payment");
        No(s.AllyReport(Op(),k,report,true,true,true));
        Check(s.GetInventorySnapshot(Op()).Gil==gil+5000,"payment");
        ledger=new(next,0,null,null,null);
        No(s.TakeAlly(Op(),next,post with {Visit=report with {Key=next}},true,true));
        Check(s.TakeAlly(Op(),next,post,true,true).Entry?.Seq==255,"following");
        paths.Add(scene);
    }

}
void Later(string file,int i){
    R.RouteLedger? host=null;

    R.ChangeProof? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath(file));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachChangeProof(k=>trace);
        return svc;
    }

    long start;
    using(var svc=Open()){
        var log=svc.GetQuestSnapshot(Op());
        Check(log.Completed.Contains(67176) && log.Active.Single().Quest==67177 && log.Active.Single().Seq==255,"handoff");
        start=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(bool a in new[]{true,false}){

        var k=new R.RouteKey("offline","10",a?67177:67178,a?500:501);
        R.SceneActor who=a?new(1013227,5865011,419,null):new(1013384,5877112,418,null);
        R.SceneActor companion=a?new(1012580,5852706,419,0):new(1013076,5877111,418,0);
        var v=new R.SceneVisit(k,who,new(1,[companion],[],[]),0,true,true,true,false);
        host=new(k,0,null,null,null);
        var offer=new R.ChangeProof(k,0,true,true,true,false,[0,1],a?[5852706]:[5877111,5877111],[],[],null,null,null);
        if(!a)using(var svc=Open()){
            trace=offer with {Bound=[5877111]};
            No(svc.TakeChange(Op(),k,v,0,false,true));
            trace=offer;
            No(svc.TakeChange(Op(),k,v,0,false));
            No(svc.TakeChange(Op(),k,v,1,false,true));
            No(svc.TakeChange(Op(),k,v,0,true,true));
            foreach(var bad in new[]{v with {Target=companion},v with {Cancelled=true},v with {SeqZero=null},
                v with {Cast=v.Cast with {Bound=[]}},v with {Cast=v.Cast with {Bound=[companion with {Slot=3}]}}})
                No(svc.TakeChange(Op(),k,bad,0,false,true));
            var op=Op();
            Check(svc.TakeChange(op,k,v,0,false,true).Entry?.Seq==255,"take");
            Check(svc.TakeChange(op,k,v,0,false,true).Accepted,"retry");
            No(svc.TakeChange(Op(),k,v,0,false,true));
        }
        int? input=a?answers[i]:null;
        var good=new R.ChangeProof(k,255,true,true,true,false,a?[3,4,5]:[4],[],
            a?[1011887,1012111,1008193]:[],a?[858,859,861,862]:[863],input,a?i==4:null,a?Math.Min(i+1,3):null);
        R.SceneActor person=a?new(1013183,5861241,428,1):new(1013261,5895763,418,2);
        var r=new R.SceneVisit(k,person,new(a?5:4,[],[],a?[]:[863]),0,true,true,true,false);
        var pay=Op();
        using(var svc=Open()){
            trace=good;
            No(svc.PayChange(Op(),k,r,input,true,true,true));
            host=new(k,255,null,null,null);
            No(svc.PayChange(Op(),k,r,input,true,true));
            No(svc.PayChange(Op(),k,r,input,false,true,true));
            No(svc.PayChange(Op(),k,r,input,true,null,true));
            foreach(var bad in new[]{good with {Allowed=null},good with {Ended=false},good with {Confirmed=false},
                good with {Aborted=true},good with {Key=k with {Attempt=99}},good with {Scenes=[9]},
                good with {Branch=4},good with {Films=[858,859,860,861,862]},good with {Created=[1011887]},
                good with {MenuCancel=a?null:false},good with {Answer=7}}){
                trace=bad;No(svc.PayChange(Op(),k,r,input,true,true,true));
            }
            trace=good;
            foreach(var bad in new[]{r with {Cancelled=true},r with {Target=person with {Slot=3}},
                r with {Target=who},r with {Cast=r.Cast with {Scene=9}},r with {Target=person with {Area=419}}})
                No(svc.PayChange(Op(),k,bad,input,true,true,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==start+(a?0:752),"before");
            var ack=svc.PayChange(pay,k,r,input,true,true,true);
            Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==(a?752:470),"pay "+ack.Reason);
            paid++;
        }
        using(var svc=Open()){
            Check(svc.PayChange(pay,k,r,input,true,true,true).Accepted,"retry pay");
            No(svc.PayChange(Op(),k,r,input,true,true,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==start+(a?752:1222),"double");
        }
    }

    using(var svc=Open()){
        var log=svc.GetQuestSnapshot(Op());
        Check(!log.Active.Any() && log.Completed.Order().SequenceEqual(new[]{67175,67176,67177,67178}),"complete");
        Check(svc.GetInventorySnapshot(Op()).Gil==start+1222,"total");
    }
}
foreach(int scene in new[]{21,24})for(int i=0;i<answers.Length;i++){
    var file=$"ally-{scene}-{i}.json";
    First(file,scene);
    Later(file,i);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paths,answers,paid}));
