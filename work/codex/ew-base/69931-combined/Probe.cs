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
Operation Op()=>new($"moon-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
var paid=new List<int>();
void Hold(S.Ack a){Check(!a.Accepted && a.Entry==null,"unexpected duty");denied++;}
for(int pick=0;pick<2;pick++){
string lastId="";
R.MoonReceipt last=null!;
var k=new R.RouteKey("offline","10",69931,728);
var other=k with {Attempt=729};
R.RouteLedger? ledger=new(k,0,null,null,null);
R Open(){
    var s=new R(jobs,Path.GetFullPath($"moon-{pick}.json"));
    s.AttachItems(items,starter);
    s.AttachQuests(book);
    s.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && q==ledger?.Key.Quest?ledger:null);
    return s;
}
var rows=JsonSerializer.Deserialize<Row[]>(File.ReadAllText("observed.json"),new JsonSerializerOptions{PropertyNameCaseInsensitive=true})!;
R.SceneVisit Visit(Row r)=>new(k,r.Target,new(r.Scene,r.Bound,r.Created,[]),0,true,true,true,false);
var first=new R.OpeningVisit(Visit(rows[0]),0,false,0,true,true,null);
long gil;
using(var svc=Open()){
    svc.CreateCharacter(Op(),"GLA");
    No(svc.TakeMoonGate(Op(),k,first,true,true));
    svc.BeforeContactChain(Op(),69930,83);
    gil=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.TakeMoonGate(Op(),k,first,true));
    No(svc.TakeMoonGate(Op(),k,first,null,true));
    No(svc.TakeMoonGate(Op(),k,first with {Offered=false},true,true));
    No(svc.TakeMoonGate(Op(),k,first with {Visit=first.Visit with {Cancelled=true}},true,true));
    var a=svc.TakeMoonGate(Op(),k,first,true,true);
    Check(a.Entry?.Seq==1,"offer "+a.Reason);
    stages.Add(1);
}
for(int i=1;i<=3;i++){
    var r=rows[i];
    var v=Visit(r);
    R.MoonWait? wait=i==3?new(pick==0?new(1042016,9024249,958,21):null,pick==1,true,12,
        11,12,13,14,15,16,17,true,new(k.Owner,k.Actor,k.Attempt,69931,4,new(24,"LogMessageContentOpen",80,997),true)):null;
    var e=new R.MoonReceipt(k,i,i+1,0,false,true,true,true,v,wait);
    var op=Op();last=e;lastId=op.Id;
    ledger=new(k,i,null,null,null);
    using(var svc=Open()){
        void Reject(R.MoonReceipt? x)=>No(svc.MoonContact(Op(),k,x,true));
        No(svc.MoonContact(Op(),k,e));
        ledger=new(other,i,null,null,null);Reject(e);ledger=new(k,i,null,null,null);
        foreach(var bad in new R.MoonReceipt?[]{null,e with {Key=other},e with {To=i+2},e with {AL=1},e with {Flag=true},
            e with {Advanced=null},e with {Active=false},e with {Interacted=false},e with {AL=null}})Reject(bad);
        foreach(var bad in new[]{v with {Cancelled=true},v with {Finished=false},v with {Arrived=null},v with {Key=other},
            v with {Dispatched=false},v with {Target=v.Target with {Slot=0}},v with {Target=v.Target with {Level=0}},
            v with {Cast=v.Cast with {Scene=25}},v with {Cast=v.Cast with {Created=[1]}}})Reject(e with {Visit=bad});
        if(i==3){
            var w=wait!;
            foreach(var x in new R.MoonWait?[]{null,w with {Action=13},w with {AlreadyBelow=null},w with {Below=false},
                w with {Guide=new(1042017,9024250,958,21)},w with {AlreadyBelow=pick==0},w with {Success=false},
                w with {Arrived=12},w with {Start=12},w with {End=13},w with {Dispatch=14},w with {Finished=15},
                w with {Changed=16},w with {Notice=null},w with {Notice=w.Notice! with {Attempt=729}}})
                Reject(e with {Wait=x});
            Reject(e with {Visit=v with {Target=new(1042016,9024249,958,21)}});
            Reject(e with {Visit=v with {Target=new(2012113,8951690,958,20)}});
            Reject(e with {Visit=v with {Cast=v.Cast with {Scene=23}}});
        }
        var ack=svc.MoonContact(op,k,e,true);
        Check(ack.Entry?.Seq==i+1 && ack.Reward==null,"stage "+i+" "+ack.Reason);
        stages.Add(i+1);
    }
    using(var reload=Open()){
        Check(reload.MoonContact(op,k,e,true).Entry?.Seq==i+1,"retry");
        No(reload.MoonContact(Op(),k,e,true));
        Check(reload.GetInventorySnapshot(Op()).Gil==gil,"payment");
    }
}
var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,8120+pick);
var t=new S.Ticket(active,4,785,80,969);
var entry=new P.Entry(t,t,new(958,8951690,2012113,854434,0,1900786),true,true,true,true,969);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",23,true,true,false);
var boss=new E.Actor(t,321,10285,13309);
var obj=new E.Evidence(Enumerable.Range(0,6).Select(i=>new E.Mark(t,32,i,30500+i,true)).ToArray(),new(boss,boss,true),verdict);
S.Win win;
var victory=Op();
ledger=new(k,4,t,null,null);
using(var s=Open()){
    Hold(s.MoonGateWon(Op(),k,entry,obj,last,lastId));
    Hold(s.MoonGateWon(Op(),k,entry,obj,last,"missing",true));
    Hold(s.MoonGateWon(Op(),k,entry,obj,last with {Wait=last.Wait! with {Changed=18}},lastId,true));
    Hold(s.MoonGateWon(Op(),k,entry with {Selected=false},obj,last,lastId,true));
    Hold(s.MoonGateWon(Op(),k,entry with {Object=entry.Object with {Level=8951668}},obj,last,lastId,true));
    Hold(s.MoonGateWon(Op(),k,entry,obj with {Marks=obj.Marks[..5]},last,lastId,true));
    Hold(s.MoonGateWon(Op(),k,entry,obj with {Last=new(boss,boss with {RuntimeId=322},true)},last,lastId,true));
    Hold(s.MoonGateWon(Op(),k,entry,obj with {Verdict=verdict with {Won=false}},last,lastId,true));
    var ack=s.MoonGateWon(victory,k,entry,obj,last,lastId,true);
    Check(ack.Entry?.Seq==5 && ack.Checkpoint!=null,"won "+ack.Reason);
    win=ack.Checkpoint!;
}
var arrival=new S.Arrival(active,5,40,1,5020000,1024,1,false,true,0);
var back=new R.DirectBack(win,arrival,43,[2638],true);
var leave=Op();
using(var s=Open()){
    Check(s.MoonGateWon(victory,k,entry,obj,last,lastId,true).Entry?.Seq==5,"win retry");
    ledger=new(k,5,t,win,null);
    Hold(s.MoonGateReturned(Op(),k,back));
    Hold(s.MoonGateReturned(Op(),k,back with {Movies=[3052]},true));
    Hold(s.MoonGateReturned(Op(),k,back with {Arrival=arrival with {Territory=969}},true));
    Hold(s.MoonGateReturned(Op(),k,back with {MovieEnded=null},true));
    var ack=s.MoonGateReturned(leave,k,back,true);
    Check(ack.Entry?.Seq==255,"return "+ack.Reason);
}
var proof=new T.Proof(t,255,42,1039969,1024,8951702,45,0,true,true,true,true,-1);
var report=Visit(rows[4]);
var next=k with {Quest=69932,Attempt=730};
var start=first with {Visit=Visit(rows[5]) with {Key=next}};
var pay=Op();
using(var s=Open()){
    ledger=new(next,0,null,null,null);
    No(s.AfterMoonGate(Op(),next,start,true,true));
    ledger=new(k,255,t,win,leave.Id);
    No(s.DeliverMoonGate(Op(),k,back,leave.Id,report,proof));
    No(s.DeliverMoonGate(Op(),k,back,leave.Id,report with {Cast=start.Visit.Cast},proof,true));
    No(s.DeliverMoonGate(Op(),k,back,leave.Id,report,proof with {Choice=4},true));
    No(s.DeliverMoonGate(Op(),k,back,leave.Id,report,proof with {RewardAccepted=false},true));
    ledger=new(k,255,t,win,"missing");
    No(s.DeliverMoonGate(Op(),k,back,"missing",report,proof,true));
    ledger=new(k,255,t,win,leave.Id);
    var ack=s.DeliverMoonGate(pay,k,back,leave.Id,report,proof,true);
    Check(ack.Cleared && ack.Reward?.Gil==3000,"pay "+ack.Reason);
}
using(var s=Open()){
    Check(s.DeliverMoonGate(pay,k,back,leave.Id,report,proof,true).Accepted,"retry");
    No(s.DeliverMoonGate(Op(),k,back,leave.Id,report,proof,true));
    var inv=s.GetInventorySnapshot(Op());
    Check(inv.Gil==gil+3000,"gil");
    Check(s.GetQuestSnapshot(Op()).Completed.Contains(69931),"paid log");
    ledger=new(next,0,null,null,null);
    No(s.AfterMoonGate(Op(),next,start,true));
    No(s.AfterMoonGate(Op(),next,start with {Visit=report with {Key=next}},true,true));
    var ack=s.AfterMoonGate(Op(),next,start,true,true);
    Check(ack.Entry?.Seq==1 && ack.Entry.Quest==69932,"next "+ack.Reason);
    paid.Add(pick);
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,stages,paid}));
record Row(R.SceneActor Target,int Scene,R.SceneActor[] Bound,int[] Created,int[] Hidden);
