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
Operation Op()=>new($"pier-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
var paths=new List<int>();
var casts=JsonSerializer.Deserialize<int[][][]>(File.ReadAllText("casts.json"))!;
R.SceneActor[] Bound(int i)=>casts[i].Select(x=>new R.SceneActor(x[0],x[1],x[2],x[3])).ToArray();
void Hold(S.Ack a){Check(!a.Accepted && a.Entry==null,"changed");denied++;}
foreach(int scene in new[]{22}){
    var k=new R.RouteKey("offline","10",70415,scene+100);
    var other=k with {Attempt=999};
    var next=k with {Quest=70416,Attempt=500};
    R.RouteLedger ledger=new(k,0,null,null,null);
    R Open(){
        var s=new R(jobs,Path.GetFullPath($"pier-{scene}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger.Key.Quest==q?ledger:null);
        return s;
    }
    R.SceneVisit V(R.SceneActor actor,R.Appearance cast)=>new(k,actor,cast,null,true,true,true,false);
    var offer=new R.OpeningVisit(V(new(1046762,10313816,1185,null),new(1,[],[],[])),0,false,0,true,true,null);
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");
        No(s.TakePier(Op(),k,offer,true,true));
        s.BeforeContactChain(Op(),70414,92);
        gil=s.GetInventorySnapshot(Op()).Gil;
        No(s.TakePier(Op(),k,offer,true));
        No(s.TakePier(Op(),k,offer with {Offered=false},true,true));
        Check(s.TakePier(Op(),k,offer,true,true).Entry?.Seq==1,"accept");
    }
    var guard=new R.SceneActor(1046776,10314691,1188,21);
    var pre=new R.SceneActor(1046766,10314674,1185,3);
    R.DirectBack? previous=null;
    string? leaveId=null;
    R.PierTalk Talk(int stage)=>stage switch{
        1=>new(V(new(1046764,10314350,1185,0),new(3,Bound(0),[1047302,1045158],[])),0,false,null,null,null),
        2=>new(V(pre,new(5,Bound(1),[],[])),0,false,new(k.Owner,k.Actor,k.Attempt,70415,3,new(6,"LogMessageContentOpen",94,1249),true),V(pre,new(6,[],[],[3285])),true),
        5=>new(V(new(1046790,10756728,1188,20),new(22,[],[],[])),0,false,null,null,null),
        6=>new(V(guard,new(23,Bound(2),[],[])),0,false,null,V(guard,new(24,[],[],[3288,3289])),true),
        _=>throw new Exception()};
    R.PierDispatch Contact(int stage){
        var e=Talk(stage);var v=e.Visit;var op=Op();int to=stage==6?255:stage+1;
        var d=new R.PierDispatch(k,op.Id,stage,to,v.Target,v.Cast.Scene,1,2,3,4,true,true,stage==5?false:null,stage==5?false:null,stage==5?true:null);
        ledger=new(k,stage,null,null,null);
        using(var s=Open()){
            No(s.PierContact(op,k,stage,e,(_,_)=>d));
            No(s.PierContact(op,k,stage,e,null,true));
            foreach(var wrong in new[]{d with {Key=other},d with {Operation="stale"},d with {Scene=scene==21?24:21},
                d with {Successful=null},d with {Accepted=false},d with {Changed=3},d with {Next=2+to}})
                No(s.PierContact(op,k,stage,e,(_,_)=>wrong,true));
            No(s.PierContact(op,k,stage,e with {Visit=v with {Cancelled=true}},(_,_)=>d,true));
            No(s.PierContact(op,k,stage,e with {Visit=v with {Finished=false}},(_,_)=>d,true));
            if(stage==5){
                No(s.PierContact(op,k,stage,e,(_,_)=>d,true));
                No(s.PierContact(op,k,stage,e,(_,_)=>d,true,previous,"missing"));
                foreach(var bad in new[]{d with {CalledAccept=true},d with {CalledAnnounce=true},d with {DefaultHandled=null},d with {CalledAccept=null}})
                    No(s.PierContact(op,k,stage,e,(_,_)=>bad,true,previous,leaveId));
                foreach(var tgt in new[]{new R.SceneActor(1046777,10314692,1188,22),new R.SceneActor(1046781,10314696,1188,26),v.Target with {Slot=22}}){
                    No(s.PierContact(op,k,stage,e with {Visit=v with {Target=tgt}},(_,_)=>d with {Target=tgt},true,previous,leaveId));
                }
                No(s.PierContact(op,k,stage,e with {Visit=v with {Cast=new(17,[],[],[])}},(_,_)=>d with {Scene=17},true,previous,leaveId));
            }
            if(stage==6){
                No(s.PierContact(op,k,stage,e with {Follow=null},(_,_)=>d,true));
                No(s.PierContact(op,k,stage,e with {Ordered=false},(_,_)=>d,true));
            }
            var ack=s.PierContact(op,k,stage,e,(_,_)=>d,true,previous,leaveId);
            Check(ack.Entry?.Seq==to,"stage "+stage+" "+ack.Reason);
        }
        using(var s=Open()){
            Check(s.PierContact(op,k,stage,e,(_,_)=>d,true,previous,leaveId).Entry?.Seq==to,"retry");
            var dup=Op();
            No(s.PierContact(dup,k,stage,e,(_,_)=>d with {Operation=dup.Id},true,previous,leaveId));
        }
        return d;
    }
    Contact(1);var last=Contact(2);
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,3,826,94,1167);
    var entry=new P.Entry(t,t,new(1185,10314690,2013686,854747,0,1900848),true,true,true,true,1167);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",10,true,true,false);
    var boss=new E.Actor(t,400,12711,16741);
    var result=new E.Evidence(Enumerable.Range(0,6).Select(i=>new E.Mark(t,74,i,38400+i,true)).ToArray(),new(boss,boss,true),verdict);
    ledger=new(k,3,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.PierWon(Op(),k,entry,result,Talk(2),last));
        Hold(s.PierWon(Op(),k,entry,result,Talk(2),last with {Changed=5},true));
        Hold(s.PierWon(Op(),k,entry,result with {Verdict=verdict with {Won=false}},Talk(2),last,true));
        Hold(s.PierWon(Op(),k,entry with {Selected=false},result,Talk(2),last,true));
        Hold(s.PierWon(Op(),k,entry,result with {Marks=result.Marks[..5]},Talk(2),last,true));
        Hold(s.PierWon(Op(),k,entry,result with {Last=new(boss,boss with {RuntimeId=401},true)},Talk(2),last,true));
        var ack=s.PierWon(Op(),k,entry,result,Talk(2),last,true);
        Check(ack.Entry?.Seq==4 && ack.Checkpoint!=null,"win "+ack.Reason);
        win=ack.Checkpoint!;
    }
    ledger=new(k,4,t,win,null);
    var back=new R.DirectBack(win,new(a,4,18,1,5020000,1188,1,false,true,null),20,[3286,3287],true);
    using(var s=Open()){
        Hold(s.PierReturn(Op(),k,back,10314701));
        Hold(s.PierReturn(Op(),k,back,10756728,true));
        Hold(s.PierReturn(Op(),k,back with {MovieEnded=false},10314701,true));
        var returned=Op();previous=back;leaveId=returned.Id;
        var ack=s.PierReturn(returned,k,back,10314701,true);
        Check(ack.Entry?.Seq==5,"back "+ack.Reason);
    }
    Contact(5);Contact(6);
    var report=V(new(1046781,10314696,1188,26),new(29,Bound(3),[],[]));
    var post=offer with {Visit=V(new(1046785,10314700,1188,null),new(1,Bound(4),[],[])) with {Key=next}};
    var pay=Op();
    using(var s=Open()){
        ledger=new(next,0,null,null,null);
        No(s.TakePier(Op(),next,post,true,true));
        ledger=new(k,255,null,null,null);
        No(s.PierReport(Op(),k,report,true,true));
        No(s.PierReport(Op(),k,report with {Target=new(1046790,10756728,1188,20)},true,true,true));
        No(s.PierReport(Op(),k,report,false,true,true));
        Check(s.PierReport(pay,k,report,true,true,true).Cleared,"claim");
    }
    using(var s=Open()){
        Check(s.PierReport(pay,k,report,true,true,true).Accepted,"retry payment");
        No(s.PierReport(Op(),k,report,true,true,true));
        Check(s.GetInventorySnapshot(Op()).Gil==gil+3000,"payment");
        ledger=new(next,0,null,null,null);
        No(s.TakePier(Op(),next,post with {Visit=report with {Key=next}},true,true));
        Check(s.TakePier(Op(),next,post,true,true).Entry?.Seq==1,"following");
        paths.Add(scene);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paths}));
