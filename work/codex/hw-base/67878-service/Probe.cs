#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0;
Operation Op()=>new($"valley-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
var key=new R.RouteKey("offline","10",67878,53);
var next=key with {Quest=67879,Attempt=54};
R.RouteLedger? host=new(key,0,null,null,null);
R Open()
{
    var svc=new R(jobs,Path.GetFullPath("valley-67878.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((o,u,q)=>o==key.Owner && u==key.Actor && q==host?.Key.Quest?host:null);
    return svc;
}
R.WalkVisit Observe(R.RouteKey k,R.SceneActor a,int scene,R.SceneActor[] actors,int[] created,P.Open? prompt=null,bool gate=true)=>
    new(new(k,a,new(scene,actors,created,[]),0,true,true,true,false),[],created,gate?0:null,gate?false:null,null,null,null,prompt);
var issuer=new R.SceneActor(1017721,6432926,433,null);
R.SceneActor[] anchors=[new(1017720,6432928,433,0),new(1017722,6432927,433,1)];
var offer=new R.WalkOffer(Observe(key,issuer,1,anchors,[1017696,1017696]),0,true,true,true);
var x=new R.ValleyCreation(key,1017696,701,anchors[0],"BASE_BACK",5m,true);
var y=new R.ValleyCreation(key,1017696,702,anchors[1],"BASE_RIGHT",0.4m,true);
var npc=new R.SceneActor(1017724,6432931,155,15);
var following=new R.WalkOffer(Observe(next,npc with {Slot=null},1,
    [new(1017725,6432932,155,0),new(1017726,6432933,155,1),new(1044904,9616932,155,null)],[]),0,true,true,true);
long balance;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    No(svc.ValleyOffer(Op(),key,offer,[x,y],true));
    svc.BeforeContactChain(Op(),67877,60);
    balance=svc.GetInventorySnapshot(Op()).Gil;
    host=new(next,0,null,null,null);
    No(svc.ValleyOffer(Op(),next,following,[],true));
    host=new(key,0,null,null,null);
    No(svc.ValleyOffer(Op(),key,offer,[x,y]));
    foreach(var wrong in new R.ValleyCreation[][]{[],[x],[y,x],[x,x],[x,y with {RuntimeId=x.RuntimeId}],
        [x with {Anchor=y.Anchor},y],[x,y with {Key=next}],[x with {Arrangement="BASE_RIGHT"},y],
        [x,y with {Argument=4m}],[x with {Hidden=false},y],[x,y with {RuntimeId=0}]})
        No(svc.ValleyOffer(Op(),key,offer,wrong,true));
    foreach(var bad in new[]{offer with {Eligible=null},offer with {Offered=false},offer with {Accepted=false},
        offer with {Event=offer.Event with {Hidden=[]}},offer with {Event=offer.Event with {Flag=true}},
        offer with {Event=Observe(key,issuer,1,anchors.Reverse().ToArray(),[1017696,1017696])}})
        No(svc.ValleyOffer(Op(),key,bad,[x,y],true));
    var request=Op();
    Check(svc.ValleyOffer(request,key,offer,[x,y],true).Entry?.Seq==1,"take");
    Check(svc.ValleyOffer(request,key,offer,[x,y],true).Accepted,"take retry");
}
var prompt=new P.Open(6,"LogMessageContentOpen",46,442);
R.WalkVisit[] contacts=[
    Observe(key,new(1017723,6432930,155,2),4,[],[]),
    Observe(key,new(1017725,6432932,155,4),6,[npc with {Slot=5}],[],prompt)];
for(int stage=1;stage<=2;stage++)
{
    using var svc=Open();
    var e=contacts[stage-1];
    var v=e.Visit;
    No(svc.ValleyContact(Op(),key,stage,e,true));
    host=new(key,stage,null,null,null);
    No(svc.ValleyContact(Op(),key,stage,e));
    foreach(var wrong in new[]{v with {Key=next},v with {Arrived=null},v with {Dispatched=false},
        v with {Cancelled=true},v with {Finished=false},v with {SeqZero=null},
        v with {Target=v.Target with {Area=433}},v with {Target=npc},v with {Cast=v.Cast with {Bound=[npc]}},
        v with {Target=v.Target with {Slot=3}}})
        No(svc.ValleyContact(Op(),key,stage,e with {Visit=wrong},true));
    No(svc.ValleyContact(Op(),key,stage,e with {AL=1},true));
    No(svc.ValleyContact(Op(),key,stage,e with {Flag=true},true));
    No(svc.ValleyContact(Op(),key,stage,e with {Prompt=stage==1?prompt:null},true));
    var request=Op();
    var ok=svc.ValleyContact(request,key,stage,e,true);
    Check(ok.Entry?.Seq==stage+1,"contact "+ok.Reason);
    Check(svc.ValleyContact(request,key,stage,e,true).Accepted,"talk retry");
    No(svc.ValleyContact(Op(),key,stage,e,true));
}
var active=new S.Active(key.Owner,key.Actor,key.Quest,key.Attempt,821);
var t=new S.Ticket(active,3,182,46,1113);
var entry=new P.Entry(t,t,new(155,6445302,2007427,853314,0,1900660),true,true,true,true,1113);
var display=new P.Display(key.Owner,key.Actor,key.Attempt,key.Quest,3,prompt,true);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",7,true,true,false);
S.Win win;
using(var svc=Open())
{
    host=new(key,3,t,null,null);
    Hold(svc.ValleyWon(Op(),key,entry,display,verdict));
    Hold(svc.ValleyWon(Op(),key,entry,display,null,true));
    Hold(svc.ValleyWon(Op(),key,entry,display with {Seen=false},verdict,true));
    Hold(svc.ValleyWon(Op(),key,entry with {Object=entry.Object with {Level=6445303}},display,verdict,true));
    Hold(svc.ValleyWon(Op(),key,entry with {ActualZone=155},display,verdict,true));
    Hold(svc.ValleyWon(Op(),key,entry,display,verdict with {Won=false},true));
    Hold(svc.ValleyWon(Op(),key,entry,display,verdict with {Listener=11},true));
    Hold(svc.ValleyWon(Op(),key,entry,display,verdict with {Reported=t with {Session=active with {Instance=822}}},true));
    var ok=svc.ValleyWon(Op(),key,entry,display,verdict,true);
    Check(ok.Entry?.Seq==4 && ok.Checkpoint!=null,"won "+ok.Reason);
    win=ok.Checkpoint!;
}
var arrival=new S.Arrival(active,4,11,1,5020000,155,1,false,true,0);
var back=new R.DirectBack(win,arrival,12,[1256],true);
var leave=Op();
using(var svc=Open())
{
    host=new(key,4,t,win,null);
    Hold(svc.ValleyBack(Op(),key,back));
    foreach(var wrong in new[]{arrival with {Kind=2},arrival with {Territory=1113},arrival with {PriorFlag=true},
        arrival with {Source=1017724},arrival with {Dispatched=null},arrival with {Slot=12}})
        Hold(svc.ValleyBack(Op(),key,back with {Arrival=wrong},true));
    Hold(svc.ValleyBack(Op(),key,back with {Movies=[]},true));
    Check(svc.ValleyBack(leave,key,back,true).Entry?.Seq==255,"return");
}
var report=Observe(key,npc,16,[],[],gate:false);
var proof=new T.Proof(t,255,15,1017724,155,6432931,16,0,true,true,true,true,-1);
var pay=Op();
using(var svc=Open())
{
    host=new(key,255,t,win,leave.Id);
    No(svc.ValleyReport(Op(),key,back,leave.Id,report,proof));
    No(svc.ValleyReport(Op(),key,back,leave.Id,following.Event,proof,true));
    No(svc.ValleyReport(Op(),key,back,leave.Id,report,proof with {RewardAccepted=false},true));
    No(svc.ValleyReport(Op(),key,back,leave.Id,report,proof with {Choice=0},true));
    No(svc.ValleyReport(Op(),key,back,leave.Id,report,proof with {Completed=false},true));
    No(svc.ValleyReport(Op(),key,back with {Arrival=arrival with {Kind=2}},leave.Id,report,proof,true));
    var before=svc.GetInventorySnapshot(Op());
    Check(before.Gil==balance && !before.Slots.Any(v=>v.ItemId==16818),"early");
    var ok=svc.ValleyReport(pay,key,back,leave.Id,report,proof,true);
    Check(ok.Cleared && ok.Reward?.Gil==5000,"pay "+ok.Reason);
}
using(var svc=Open())
{
    Check(svc.ValleyReport(pay,key,back,leave.Id,report,proof,true).Accepted,"pay retry");
    No(svc.ValleyReport(Op(),key,back,leave.Id,report,proof,true));
    var inv=svc.GetInventorySnapshot(Op());
    var item=inv.Slots.Where(v=>v.ItemId==16818);
    Check(inv.Gil==balance+5000 && item.Sum(v=>v.Quantity)==1 && item.All(v=>!v.Hq),"paid once");
    host=new(next,0,null,null,null);
    var v=following.Event.Visit;
    foreach(var bad in new[]{v with {Target=npc},v with {Cast=v.Cast with {Bound=v.Cast.Bound[..2]}},
        v with {Cast=v.Cast with {Bound=[..v.Cast.Bound[..2],v.Cast.Bound[2] with {Slot=2}]}}})
        No(svc.ValleyOffer(Op(),next,following with {Event=following.Event with {Visit=bad}},[],true));
    No(svc.ValleyOffer(Op(),next,following,[x,y],true));
    var accepted=svc.ValleyOffer(Op(),next,following,[],true);
    Check(accepted.Entry?.Quest==67879 && accepted.Entry.Seq==1,"next");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid=1,following=67879,gil=5000,item=16818}));
