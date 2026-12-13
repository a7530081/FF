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
Operation Op()=>new($"door-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
int[] itemsByChoice=[33917,33921,33928,33929];
var paid=new List<int>();
void Hold(S.Ack a){Check(!a.Accepted && a.Entry==null,"unexpected duty");denied++;}
for(int pick=0;pick<4;pick++){
string lastId="";
R.DoorReceipt last=null!;
var k=new R.RouteKey("offline","10",70272,728);
var other=k with {Attempt=729};
R.RouteLedger? ledger=new(k,0,null,null,null);
R Open(){
    var s=new R(jobs,Path.GetFullPath($"door-{pick}.json"));
    s.AttachItems(items,starter);
    s.AttachQuests(book);
    s.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && q==ledger?.Key.Quest?ledger:null);
    return s;
}
var rows=JsonSerializer.Deserialize<Row[]>(File.ReadAllText("observed.json"),new JsonSerializerOptions{PropertyNameCaseInsensitive=true})!;
R.SceneVisit Visit(Row r)=>new(k,r.Target,new(r.Scene,r.Bound,r.Created,r.Scene==28?[3052]:[]),0,true,true,true,false);
var first=new R.OpeningVisit(Visit(rows[0]),0,false,0,true,true,null);
long gil;
using(var svc=Open()){
    svc.CreateCharacter(Op(),"GLA");
    No(svc.TakeDoor(Op(),k,first,true,true));
    svc.BeforeContactChain(Op(),70271,90);
    gil=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.TakeDoor(Op(),k,first,true));
    No(svc.TakeDoor(Op(),k,first,null,true));
    No(svc.TakeDoor(Op(),k,first with {Offered=false},true,true));
    No(svc.TakeDoor(Op(),k,first with {Visit=first.Visit with {Cancelled=true}},true,true));
    var a=svc.TakeDoor(Op(),k,first,true,true);
    Check(a.Entry?.Seq==1,"offer "+a.Reason);
    stages.Add(1);
}
for(int i=1;i<=6;i++){
    var r=rows[i];
    var v=Visit(r);
    R.SceneVisit? follow=i switch{3=>v with {Cast=new(11,[],[],[3051])},6=>v with {Cast=new(29,[],[],[])},_=>null};
    var e=new R.DoorReceipt(k,i,i+1,0,false,true,true,true,v,r.Hidden,i==5?9842563:null,i==5?true:null,
        i==3?true:null,follow,follow!=null?true:null,i==6?new(k.Owner,k.Actor,k.Attempt,70272,7,new(29,"LogMessageContentOpen",90,1173),true):null);
    var op=Op();last=e;lastId=op.Id;
    ledger=new(k,i,null,null,null);
    using(var svc=Open()){
        void Reject(R.DoorReceipt? x)=>No(svc.DoorContact(Op(),k,x,true));
        No(svc.DoorContact(Op(),k,e));
        ledger=new(other,i,null,null,null);Reject(e);ledger=new(k,i,null,null,null);
        foreach(var bad in new R.DoorReceipt?[]{null,e with {Key=other},e with {To=i+2},e with {AL=1},e with {Flag=true},
            e with {Advanced=null},e with {Active=false},e with {Interacted=false},e with {Hidden=[0]}})Reject(bad);
        foreach(var bad in new[]{v with {Cancelled=true},v with {Finished=false},v with {Arrived=null},v with {Key=other},
            v with {Dispatched=false},v with {Target=v.Target with {Slot=0}},v with {Target=v.Target with {Level=0}},
            v with {Cast=v.Cast with {Scene=25}},v with {Cast=v.Cast with {Created=[1]}}})Reject(e with {Visit=bad});
        if(i==2)Reject(e with {Visit=v with {Target=rows[1].Target}});
        if(i==3)Reject(e with {Confirmed=false});
        if(i==5){
            Reject(e with {InRange=null});Reject(e with {SearchRange=9842558});
            Reject(e with {Visit=v with {Target=v.Cast.Bound.Single()}});
            Reject(e with {Visit=v with {Target=v.Target with {Level=9842563}}});
            Reject(e with {Visit=v with {Cast=v.Cast with {Bound=[]}}});
        }
        if(follow!=null){
            Reject(e with {Ordered=false});Reject(e with {Follow=null});
            Reject(e with {Follow=follow with {Key=other}});Reject(e with {Follow=follow with {Finished=false}});
        }
        if(i==6){
            Reject(e with {Notice=null});Reject(e with {Notice=e.Notice! with {Attempt=729}});
            Reject(e with {Visit=follow!});Reject(e with {Visit=v with {Cast=v.Cast with {Movies=[]}}});
        }
        var ack=svc.DoorContact(op,k,e,true);
        Check(ack.Entry?.Seq==i+1 && ack.Reward==null,"stage "+i+" "+ack.Reason);
        stages.Add(i+1);
    }
    using(var reload=Open()){
        Check(reload.DoorContact(op,k,e,true).Entry?.Seq==i+1,"retry");
        No(reload.DoorContact(Op(),k,e,true));
        Check(reload.GetInventorySnapshot(Op()).Gil==gil,"payment");
    }
}
var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,8120+pick);
var t=new S.Ticket(active,7,822,90,1126);
var entry=new P.Entry(t,t,new(962,9837804,2013359,854675,0,1900831),true,true,true,true,1126);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",28,true,true,false);
var boss=new E.Actor(t,321,12334,16042);
var obj=new E.Evidence(Enumerable.Range(0,6).Select(i=>new E.Mark(t,64,i,36600+i,true)).ToArray(),new(boss,boss,true),verdict);
S.Win win;
var victory=Op();
ledger=new(k,7,t,null,null);
using(var s=Open()){
    Hold(s.DoorWon(Op(),k,entry,obj,last,lastId));
    Hold(s.DoorWon(Op(),k,entry,obj,last,"missing",true));
    Hold(s.DoorWon(Op(),k,entry,obj,last with {Ordered=false},lastId,true));
    Hold(s.DoorWon(Op(),k,entry with {Selected=false},obj,last,lastId,true));
    Hold(s.DoorWon(Op(),k,entry with {Object=entry.Object with {Level=9837546}},obj,last,lastId,true));
    Hold(s.DoorWon(Op(),k,entry,obj with {Marks=obj.Marks[..5]},last,lastId,true));
    Hold(s.DoorWon(Op(),k,entry,obj with {Last=new(boss,boss with {RuntimeId=322},true)},last,lastId,true));
    Hold(s.DoorWon(Op(),k,entry,obj with {Verdict=verdict with {Won=false}},last,lastId,true));
    var ack=s.DoorWon(victory,k,entry,obj,last,lastId,true);
    Check(ack.Entry?.Seq==8 && ack.Checkpoint!=null,"won "+ack.Reason);
    win=ack.Checkpoint!;
}
var arrival=new S.Arrival(active,8,34,1,5020000,962,1,false,true,0);
var back=new R.DirectBack(win,arrival,38,[3053],true);
var leave=Op();
using(var s=Open()){
    Check(s.DoorWon(victory,k,entry,obj,last,lastId,true).Entry?.Seq==8,"win retry");
    ledger=new(k,8,t,win,null);
    Hold(s.DoorReturned(Op(),k,back));
    Hold(s.DoorReturned(Op(),k,back with {Movies=[3052]},true));
    Hold(s.DoorReturned(Op(),k,back with {Arrival=arrival with {Territory=1126}},true));
    Hold(s.DoorReturned(Op(),k,back with {MovieEnded=null},true));
    var ack=s.DoorReturned(leave,k,back,true);
    Check(ack.Entry?.Seq==255,"return "+ack.Reason);
}
var proof=new T.Proof(t,255,35,1045420,962,9837549,39,0,true,true,true,true,pick);
var report=Visit(rows[7]);
var next=k with {Quest=70273,Attempt=730};
var start=first with {Visit=Visit(rows[8]) with {Key=next}};
var pay=Op();
using(var s=Open()){
    ledger=new(next,0,null,null,null);
    No(s.AfterDoor(Op(),next,start,true,true));
    ledger=new(k,255,t,win,leave.Id);
    No(s.DeliverDoor(Op(),k,back,leave.Id,report,proof));
    No(s.DeliverDoor(Op(),k,back,leave.Id,report with {Cast=start.Visit.Cast},proof,true));
    No(s.DeliverDoor(Op(),k,back,leave.Id,report,proof with {Choice=4},true));
    No(s.DeliverDoor(Op(),k,back,leave.Id,report,proof with {RewardAccepted=false},true));
    ledger=new(k,255,t,win,"missing");
    No(s.DeliverDoor(Op(),k,back,"missing",report,proof,true));
    ledger=new(k,255,t,win,leave.Id);
    var ack=s.DeliverDoor(pay,k,back,leave.Id,report,proof,true);
    Check(ack.Cleared && ack.Reward?.Gil==6276,"pay "+ack.Reason);
}
using(var s=Open()){
    Check(s.DeliverDoor(pay,k,back,leave.Id,report,proof,true).Accepted,"retry");
    No(s.DeliverDoor(Op(),k,back,leave.Id,report,proof,true));
    var inv=s.GetInventorySnapshot(Op());
    Check(inv.Gil==gil+6276,"gil");
    for(int j=0;j<4;j++){
        var slots=inv.Slots.Where(x=>x.ItemId==itemsByChoice[j]);
        Check(slots.Sum(x=>x.Quantity)==(j==pick?1:0) && slots.All(x=>!x.Hq),"choice");
    }
    ledger=new(next,0,null,null,null);
    No(s.AfterDoor(Op(),next,start,true));
    No(s.AfterDoor(Op(),next,start with {Visit=report with {Key=next}},true,true));
    var ack=s.AfterDoor(Op(),next,start,true,true);
    Check(ack.Entry?.Seq==1 && ack.Entry.Quest==70273,"next "+ack.Reason);
    paid.Add(itemsByChoice[pick]);
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,stages,paid}));
record Row(R.SceneActor Target,int Scene,R.SceneActor[] Bound,int[] Created,int[] Hidden);
