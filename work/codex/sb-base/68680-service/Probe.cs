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
Operation Op()=>new($"burn68680-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
var key=new R.RouteKey("offline","10",68680,53);
var next=key with {Quest=68681,Attempt=54};
R.RouteLedger? host=new(key,0,null,null,null);
R Open()
{
    var svc=new R(jobs,Path.GetFullPath("burn68680-68680.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((o,u,q)=>o==key.Owner && u==key.Actor && q==host?.Key.Quest?host:null);
    return svc;
}
R.WalkVisit Observe(R.RouteKey k,R.SceneActor a,int scene,R.SceneActor[] actors,int[] created,P.Open? prompt=null,bool gate=true)=>
    new(new(k,a,new(scene,actors,created,[]),0,true,true,true,false),[],created,gate?0:null,gate?false:null,null,null,null,prompt);
var issuer=new R.SceneActor(1025597,7350474,744,null);
var contact=new R.SceneActor(1026261,7592853,614,4);
var npc=new R.SceneActor(1026268,7592887,759,20);
var guard=new R.SceneActor(1025354,7295572,759,3);
R.SceneActor[] anchors=[new(1025545,7343652,744,0),new(1026259,7592104,744,1),new(1026260,7592105,744,2)];
var offer=new R.WalkOffer(Observe(key,issuer,1,anchors,[]),0,true,true,true);
var following=new R.WalkOffer(Observe(next,npc with {Slot=null},1,
    [new(1026269,7592889,759,0),new(1026270,7592895,759,1),new(1026271,7592906,759,2),
     new(1026272,7592908,759,3)],[]),0,true,true,true);
long balance;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    No(svc.BurnOffer(Op(),key,offer,true));
    svc.BeforeContactChain(Op(),68679,70);
    balance=svc.GetInventorySnapshot(Op()).Gil;
    host=new(next,0,null,null,null);
    No(svc.BurnOffer(Op(),next,following,true));
    host=new(key,0,null,null,null);
    No(svc.BurnOffer(Op(),key,offer));
    foreach(var bad in new[]{offer with {Eligible=null},offer with {Offered=false},offer with {Accepted=false},
        offer with {Event=offer.Event with {AL=1}},offer with {Event=offer.Event with {Flag=true}},
        offer with {Event=Observe(key,issuer,1,anchors.Reverse().ToArray(),[])},
        offer with {Event=Observe(key,issuer,1,anchors[..2],[])},
        offer with {Event=Observe(key,guard,5,[],[]) with {Yes=true}},
        offer with {Event=Observe(key,npc,1,anchors,[])}})
        No(svc.BurnOffer(Op(),key,bad,true));
    var request=Op();
    Check(svc.BurnOffer(request,key,offer,true).Entry?.Seq==1,"take");
    Check(svc.BurnOffer(request,key,offer,true).Accepted,"take retry");
}
var prompt=new P.Open(6,"LogMessageContentOpen",63,637);
var talk=Observe(key,contact,6,[],[],prompt);
using(var svc=Open())
{
    No(svc.BurnContact(Op(),key,talk,true));
    host=new(key,1,null,null,null);
    No(svc.BurnContact(Op(),key,talk));
    var v=talk.Visit;
    foreach(var wrong in new[]{v with {Key=next},v with {Arrived=null},v with {Dispatched=false},
        v with {Cancelled=true},v with {Finished=false},v with {SeqZero=null},
        v with {Target=contact with {Area=1173}},v with {Target=npc},v with {Target=issuer},
        v with {Cast=v.Cast with {Bound=[npc]}},v with {Target=contact with {Slot=12}}})
        No(svc.BurnContact(Op(),key,talk with {Visit=wrong},true));
    No(svc.BurnContact(Op(),key,talk with {AL=1},true));
    No(svc.BurnContact(Op(),key,talk with {Flag=true},true));
    No(svc.BurnContact(Op(),key,talk with {Prompt=null},true));
    No(svc.BurnContact(Op(),key,talk with {Prompt=prompt with {Image=638}},true));
    var request=Op();
    var ok=svc.BurnContact(request,key,talk,true);
    Check(ok.Entry?.Seq==2,"contact "+ok.Reason);
    Check(svc.BurnContact(request,key,talk,true).Accepted,"talk retry");
    No(svc.BurnContact(Op(),key,talk,true));
}
var active=new S.Active(key.Owner,key.Actor,key.Quest,key.Attempt,821);
var t=new S.Ticket(active,2,585,63,1173);
var entry=new P.Entry(t,t,new(614,7603507,2009596,853848,0,1900730),true,true,true,true,1173);
var display=new P.Display(key.Owner,key.Actor,key.Attempt,key.Quest,2,prompt,true);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",11,true,true,false);
S.Win win;
using(var svc=Open())
{
    host=new(key,2,t,null,null);
    Hold(svc.BurnWon(Op(),key,entry,display,verdict));
    Hold(svc.BurnWon(Op(),key,entry,display,null,true));
    Hold(svc.BurnWon(Op(),key,entry,display with {Seen=false},verdict,true));
    Hold(svc.BurnWon(Op(),key,entry with {Object=entry.Object with {Level=7604054}},display,verdict,true));
    Hold(svc.BurnWon(Op(),key,entry with {Object=entry.Object with {Guide=0}},display,verdict,true));
    Hold(svc.BurnWon(Op(),key,entry with {ActualZone=614},display,verdict,true));
    Hold(svc.BurnWon(Op(),key,entry,display,verdict with {Won=false},true));
    Hold(svc.BurnWon(Op(),key,entry,display,verdict with {Listener=19},true));
    Hold(svc.BurnWon(Op(),key,entry,display,verdict with {Reported=t with {Session=active with {Instance=822}}},true));
    var ok=svc.BurnWon(Op(),key,entry,display,verdict,true);
    Check(ok.Entry?.Seq==3 && ok.Checkpoint!=null,"won "+ok.Reason);
    win=ok.Checkpoint!;
}
var arrival=new S.Arrival(active,3,19,1,5020000,759,1,false,true,0);
var back=new R.DirectBack(win,arrival,20,[1808],true);
var leave=Op();
var report=Observe(key,npc,21,[],[],gate:false);
var proof=new T.Proof(t,255,20,1026268,759,7592887,21,0,true,true,true,true,-1);
using(var svc=Open())
{
    host=new(key,255,t,win,leave.Id);
    No(svc.BurnReport(Op(),key,back,leave.Id,report,proof,true));
    host=new(key,3,t,win,null);
    Hold(svc.BurnBack(Op(),key,back));
    foreach(var wrong in new[]{arrival with {Kind=2},arrival with {Territory=1173},arrival with {PriorFlag=true},
        arrival with {Source=1026268},arrival with {Dispatched=null},arrival with {Slot=11},arrival with {SeqZero=null}})
        Hold(svc.BurnBack(Op(),key,back with {Arrival=wrong},true));
    Hold(svc.BurnBack(Op(),key,back with {Movies=[]},true));
    Hold(svc.BurnBack(Op(),key,back with {Movies=[1809]},true));
    Hold(svc.BurnBack(Op(),key,back with {MovieEnded=null},true));
    Check(svc.BurnBack(leave,key,back,true).Entry?.Seq==255,"return");
}
var pay=Op();
using(var svc=Open())
{
    host=new(key,255,t,win,leave.Id);
    No(svc.BurnReport(Op(),key,back,leave.Id,report,proof));
    No(svc.BurnReport(Op(),key,back,leave.Id,following.Event,proof,true));
    No(svc.BurnReport(Op(),key,back,"foreign",report,proof,true));
    foreach(var bad in new[]{proof with {RewardAccepted=false},proof with {Choice=0},proof with {Completed=false},
        proof with {Npc=1025597},proof with {Npc=1026261},proof with {SeqZero=null}})
        No(svc.BurnReport(Op(),key,back,leave.Id,report,bad,true));
    No(svc.BurnReport(Op(),key,back with {Arrival=arrival with {Kind=2}},leave.Id,report,proof,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
    var ok=svc.BurnReport(pay,key,back,leave.Id,report,proof,true);
    Check(ok.Cleared && ok.Reward?.Gil==4265,"pay "+ok.Reason);
}
using(var svc=Open())
{
    Check(svc.BurnReport(pay,key,back,leave.Id,report,proof,true).Accepted,"pay retry");
    No(svc.BurnReport(Op(),key,back,leave.Id,report,proof,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==balance+4265,"paid once");
    host=new(next,0,null,null,null);
    No(svc.BurnOffer(Op(),next,following));
    No(svc.BurnOffer(Op(),next,following with {Eligible=null},true));
    No(svc.BurnOffer(Op(),next,following with {Accepted=null},true));
    var v=following.Event.Visit;
    foreach(var bad in new[]{v with {Target=npc},v with {Cast=v.Cast with {Bound=v.Cast.Bound[..3]}},
        v with {Key=key},v with {Cancelled=true},v with {SeqZero=null},
        v with {Cast=v.Cast with {Bound=[..v.Cast.Bound[..3],v.Cast.Bound[3] with {Slot=24}]}}})
        No(svc.BurnOffer(Op(),next,following with {Event=following.Event with {Visit=bad}},true));
    var accepted=svc.BurnOffer(Op(),next,following,true);
    Check(accepted.Entry?.Quest==68681 && accepted.Entry.Seq==1,"next");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid=1,following=68681,gil=4265}));
