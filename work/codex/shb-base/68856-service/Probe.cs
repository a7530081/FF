#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0,following=0,paid=0,opened=0,wins=0,returns=0;
Operation Op()=>new($"feast68856-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"changed");denied++;}
var k=new R.RouteKey("offline","10",68856,181);
var next=k with {Quest=68857,Attempt=182};
var other=k with {Attempt=183};
R.RouteLedger? ledger=new(k,0,null,null,null);
R Open()
{
    var svc=new R(jobs,Path.GetFullPath("feast68856-probe.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && ledger?.Key.Quest==q?ledger:null);
    return svc;
}
var first=new R.SceneVisit(k,new(1027690,7817597,816,null),new(1,[],[],[]),null,true,true,true,false);
var take=new R.OpeningVisit(first,null,null,0,true,true,null);
var before=first with {Target=new(2009840,7935423,816,0),Cast=new(3,[],[1028110],[])};
var prompt=new P.Open(3,"LogMessageContentOpen",20062,751);
var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,2,prompt,true);
var gate=new R.FeastGate(before,1,50,0,false,true,true,2009840,display);
var report=first with {Target=new(1029583,7924194,816,6),Cast=new(8,[],[],[])};
R.SceneActor[] cast=[new(1029583,7924194,816,3),new(1029585,7924192,816,0),
                     new(1029586,7924202,816,1),new(1029587,7924203,816,2)];
var meet=first with {Key=next,Target=new(1029584,7924191,816,null),Cast=new(1,cast,[],[]),SeqZero=0};
var post=new R.OpeningVisit(meet,0,false,0,true,true,null);
long start;
var openOp=Op();
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    No(svc.TakeFeast(Op(),k,take,true,true));
    svc.BeforeContactChain(Op(),68855,73);
    start=svc.GetInventorySnapshot(Op()).Gil;
    ledger=new(next,0,null,null,null);
    No(svc.TakeFeast(Op(),next,post,true,true));
    ledger=new(k,0,null,null,null);
    No(svc.TakeFeast(Op(),k,take,true));
    No(svc.TakeFeast(Op(),k,take,null,true));
    No(svc.TakeFeast(Op(),k,take,false,true));
    foreach(var v in new R.OpeningVisit?[]{null,take with {Offered=false},take with {OfferScene=1},
        take with {Accepted=null},take with {Prompt=prompt},take with {Visit=first with {Target=report.Target}},
        take with {Visit=first with {Target=first.Target with {Slot=1}}},take with {Visit=first with {Key=other}},
        take with {Visit=first with {Dispatched=false}},take with {Visit=first with {Cancelled=true}},
        take with {Visit=first with {Cast=meet.Cast}},take with {Visit=first with {SeqZero=0}}})
        No(svc.TakeFeast(Op(),k,v,true,true));
    var accepted=svc.TakeFeast(Op(),k,take,true,true);
    Check(accepted.Entry?.Seq==1,"accept "+accepted.Reason);
    No(svc.FeastOpen(Op(),k,gate,true));
    ledger=new(k,1,null,null,null);
    No(svc.FeastOpen(Op(),k,gate));
    foreach(var v in new R.SceneVisit[]{before with {Key=other},before with {Target=new(2009841,7935424,816,0)},
        before with {Target=new(2010063,7936894,816,0)},before with {Target=before.Target with {Level=7935424}},
        before with {Target=before.Target with {Area=845}},before with {Target=before.Target with {Slot=2}},
        before with {Cast=new(2,[],[],[])},before with {Cast=new(3,[],[],[])},
        before with {Cast=new(3,[],[1027690],[])},before with {Cast=new(3,cast,[1028110],[])},
        before with {Dispatched=false},before with {Arrived=null},before with {Finished=false},before with {Cancelled=true}})
        No(svc.FeastOpen(Op(),k,gate with {Visit=v},true));
    foreach(var g in new R.FeastGate?[]{null,gate with {Stage=2},gate with {Serial=0},gate with {AL=1},
        gate with {PriorFlag=true},gate with {InReach=false},gate with {ActionDone=null},gate with {Hidden=2009841},
        gate with {Display=display with {Seen=null}},gate with {Display=display with {Attempt=184}},
        gate with {Display=display with {Message=prompt with {Image=752}}},
        gate with {Display=display with {Message=prompt with {Content=20063}}}})
        No(svc.FeastOpen(Op(),k,g,true));
    var ack=svc.FeastOpen(openOp,k,gate,true);
    Check(ack.Entry?.Seq==2,"gate "+ack.Reason);opened++;
    No(svc.FeastOpen(Op(),k,gate,true));
}
var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,84501);
var t=new S.Ticket(a,2,657,20062,845);
var otherDuty=t with {Cfc=658,Content=20063,Zone=858};
var entry=new P.Entry(t,t,new(816,7935424,2009841,854019,0,1900751),true,true,true,true,845);
var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",2,true,true,false);
S.Win victory;
var won=Op();
using(var svc=Open())
{
    Check(svc.FeastOpen(openOp,k,gate,true).Entry?.Seq==2,"gate retry");
    ledger=new(k,2,t,null,null);
    Hold(svc.FeastWon(Op(),k,gate,openOp.Id,entry,result));
    Hold(svc.FeastWon(Op(),k,gate,"missing",entry,result,true));
    Hold(svc.FeastWon(Op(),k,gate with {Serial=51},openOp.Id,entry,result,true));
    foreach(var e in new P.Entry?[]{null,entry with {Object=new(816,7935423,2009840,68856,null,1900751)},
        entry with {Object=entry.Object with {ArraySlot=1,Guide=1900752}},entry with {Object=entry.Object with {Guide=1900752}},
        entry with {Object=entry.Object with {Handler=68856}},entry with {Object=entry.Object with {Level=7935423}},
        entry with {ActualZone=858},entry with {Entered=otherDuty},entry with {Selected=false},entry with {Accepted=null},
        entry with {InReach=false},entry with {Interacted=null}})
        Hold(svc.FeastWon(Op(),k,gate,openOp.Id,e,result,true));
    foreach(var r in new S.Result?[]{null,result with {Won=null},result with {Won=false},result with {Dispatched=null},
        result with {PriorFlag=true},result with {Family="TEXT_22000"},result with {Listener=4},
        result with {Reported=otherDuty},result with {Reported=t with {Session=a with {Instance=84502}}},
        result with {Entered=t with {Session=a with {Attempt=182}}}})
        Hold(svc.FeastWon(Op(),k,gate,openOp.Id,entry,r,true));
    ledger=new(k,2,otherDuty,null,null);
    Hold(svc.FeastWon(Op(),k,gate,openOp.Id,entry with {Registered=otherDuty,Entered=otherDuty,ActualZone=858,
        Object=entry.Object with {ArraySlot=1,Guide=1900752}},result with {Registered=otherDuty,Entered=otherDuty,Reported=otherDuty},true));
    ledger=new(k,2,t,null,null);
    var ack=svc.FeastWon(won,k,gate,openOp.Id,entry,result,true);
    Check(ack.Entry?.Seq==3 && ack.Checkpoint!=null,"victory "+ack.Reason);wins++;victory=ack.Checkpoint!;
    Hold(svc.FeastWon(Op(),k,gate,openOp.Id,entry,result,true));
}
var arrival=new S.Arrival(a,3,4,1,5020000,816,1,false,true,null);
var back=new R.DirectBack(victory,arrival,6,[1997,1998],true);
var returned=Op();
using(var svc=Open())
{
    Check(svc.FeastWon(won,k,gate,openOp.Id,entry,result,true).Checkpoint==victory,"win retry");
    var fake=victory with {ReceiptId="absent"};
    ledger=new(k,3,t,fake,null);
    Hold(svc.FeastBack(Op(),k,back with {Victory=fake},true));
    ledger=new(k,3,t,victory,null);
    Hold(svc.FeastBack(Op(),k,back));
    foreach(var v in new R.DirectBack?[]{null,back with {BeforeScene=3},back with {Movies=[1998,1997]},
        back with {Movies=[1997]},back with {MovieEnded=null},back with {Arrival=arrival with {Kind=2}},
        back with {Arrival=arrival with {Source=5010000}},back with {Arrival=arrival with {Territory=845}},
        back with {Arrival=arrival with {Territory=819}},back with {Arrival=arrival with {Slot=2}},
        back with {Arrival=arrival with {Dispatched=false}},back with {Arrival=arrival with {Bit=2}},
        back with {Arrival=arrival with {PriorFlag=true}},back with {Arrival=arrival with {Session=a with {Instance=1}}}})
        Hold(svc.FeastBack(Op(),k,v,true));
    var ack=svc.FeastBack(returned,k,back,true);
    Check(ack.Entry?.Seq==255,"return "+ack.Reason);returns++;
    Hold(svc.FeastBack(Op(),k,back,true));
}
var proof=new T.Proof(t,255,6,1029583,816,7924194,8,null,true,true,true,true,-1);
var pay=Op();
using(var svc=Open())
{
    Check(svc.FeastBack(returned,k,back,true).Entry?.Seq==255,"return retry");
    ledger=new(k,255,t,victory,"absent");
    No(svc.GiveFeast(Op(),k,back,"absent",report,proof,true));
    ledger=new(k,255,t,victory,returned.Id);
    No(svc.GiveFeast(Op(),k,back,returned.Id,report,proof));
    foreach(var bad in new T.Proof?[]{null,proof with {Choice=0},proof with {Npc=1029584},proof with {Slot=3},
        proof with {Last=otherDuty},proof with {Scene=18},proof with {ReachedReport=false},proof with {RewardAccepted=null},
        proof with {Completed=false},proof with {Dispatched=false}})
        No(svc.GiveFeast(Op(),k,back,returned.Id,report,bad,true));
    foreach(var v in new R.SceneVisit?[]{null,meet,report with {Target=cast[0]},report with {Key=other},
        report with {Cast=meet.Cast},report with {Cancelled=true}})
        No(svc.GiveFeast(Op(),k,back,returned.Id,v,proof,true));
    Check(!svc.GetQuestSnapshot(Op()).Completed.Contains(68856) && svc.GetInventorySnapshot(Op()).Gil==start,"premature credit");
    var ack=svc.GiveFeast(pay,k,back,returned.Id,report,proof,true);
    Check(ack.Cleared && ack.Reward is {Gil:3290,Items.Count:0},"payment "+ack.Reason);paid++;
}
using(var svc=Open())
{
    Check(svc.GiveFeast(pay,k,back,returned.Id,report,proof,true).Accepted,"reward retry");
    No(svc.GiveFeast(Op(),k,back,returned.Id,report,proof,true));
    Check(svc.GetInventorySnapshot(Op()).Gil-start==3290,"one payment");
    var snapshot=svc.GetQuestSnapshot(Op());
    Check(snapshot.Completed.Contains(68856) && snapshot.Active.Count==0,"no auto-accept");
    ledger=new(next,0,null,null,null);
    No(svc.TakeFeast(Op(),next,post,true));
    No(svc.TakeFeast(Op(),next,post,null,true));
    No(svc.TakeFeast(Op(),next,post with {Flag=true},true,true));
    No(svc.TakeFeast(Op(),next,post with {AL=1},true,true));
    No(svc.TakeFeast(Op(),next,post with {Accepted=null},true,true));
    foreach(var bad in new R.SceneVisit[]{meet with {SeqZero=null},meet with {SeqZero=1},meet with {Target=report.Target},
        meet with {Target=meet.Target with {Slot=3}},meet with {Cast=new(1,cast.Reverse().ToArray(),[],[])},
        meet with {Cast=new(1,[report.Target,..cast.Skip(1)],[],[])},meet with {Cast=new(1,cast[..3],[],[])},
        meet with {Cast=new(1,cast,[1028110],[])},meet with {Cancelled=true}})
        No(svc.TakeFeast(Op(),next,post with {Visit=bad},true,true));
    var ack=svc.TakeFeast(Op(),next,post,true,true);
    Check(ack.Entry is {Quest:68857,Seq:1},"next "+ack.Reason);following++;
    No(svc.TakeFeast(Op(),next,post,true,true));
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,opened,wins,returns,gil=3290,next=68857}));
