#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0,following=0,wins=0,returned=0,targets=0;
Operation Op()=>new($"gold70445-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
var key=new R.RouteKey("offline","10",70445,112);
var old=key with {Attempt=111};
var next=key with {Quest=70446,Attempt=113};
R.RouteLedger? host=new(key,0,null,null,null);
R.GoldPermission? gate=null;
R Open()
{
    var svc=new R(jobs,Path.GetFullPath("gold70445-route.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((owner,id,q)=>owner==key.Owner && id==key.Actor && q==host?.Key.Quest?host:null);
    svc.AttachGoldPermission((k,s)=>gate);
    return svc;
}
R.SceneVisit Visit(R.RouteKey k,R.SceneActor who,int scene,R.SceneActor[] bound,int[] made,int[] films)=>
    new(k,who,new(scene,bound,made,films),0,true,true,true,false);
var issuer=new R.SceneActor(1047695,10321461,1189,null);
R.GoldPermission Expected(R.SceneVisit v,int stage)=>new(v.Key,stage,v.Target,v.Cast.Scene,v.SeqZero,true,true,true,true);
R.GoldPermission?[] Missing(R.GoldPermission yes)=>[null,yes with {Actor=issuer with {Slot=33}},
    yes with {Key=old},yes with {Eligible=null},yes with {Accepted=false},yes with {Dispatched=null},
    yes with {Succeeded=false},yes with {Stage=6},yes with {Scene=0},yes with {SeqZero=1}];
R.SceneActor[] first=[new(1047696,10321462,1189,0),new(1047697,10321465,1189,1),
    new(1047698,10321467,1189,2),new(1047699,10321468,1189,3),new(1047700,10321470,1189,4)];
var initial=Visit(key,issuer,1,first,[],[]);
var offer=new R.WalkOffer(new(initial,[],[],0,false,null,null,null,null),0,true,true,true);
var take=Op();
long start;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    gate=Expected(initial,0);
    No(svc.TakeGold(Op(),key,offer,true));
    svc.BeforeContactChain(Op(),70444,95);
    start=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.TakeGold(Op(),key,offer));
    foreach(var absent in Missing(Expected(initial,0)))
    {
        gate=absent;
        No(svc.TakeGold(Op(),key,offer,true));
    }
    gate=Expected(initial,0);
    foreach(var v in new[]{initial with {Target=new(1047688,10319786,1189,null)},initial with {SeqZero=null},
        initial with {Target=issuer with {Slot=0}},initial with {Cancelled=true},initial with {Dispatched=null},
        initial with {Cast=initial.Cast with {Bound=first[..4]}}})
        No(svc.TakeGold(Op(),key,offer with {Event=offer.Event with {Visit=v}},true));
    No(svc.TakeGold(Op(),key,offer with {Accepted=null},true));
    No(svc.TakeGold(Op(),key,offer with {Event=offer.Event with {Flag=true}},true));
    Check(svc.TakeGold(take,key,offer,true).Entry?.Seq==1,"take");
    Check(svc.TakeGold(take,key,offer,true).Accepted,"take retry");
    Check(svc.GoldQuestCurrent(Op(),true)==null,"on take");
}
R.WalkVisit[] steps=[
    new(Visit(key,new(1047701,10321480,1189,5),7,[new(1047702,10321482,1189,6),new(1047703,10321483,1189,7),
        new(1047704,10321484,1189,8),new(1047705,10321485,1189,9),new(1047706,10321486,1189,10)],
        [1047302,1036997],[]),[],[],0,false,null,null,null,null),
    new(Visit(key,new(1047623,10764814,1189,11),13,[],[],[]),[],[],null,null,null,null,null,null),
    new(Visit(key,new(2013658,10321499,1189,12),15,[],[1047302,1047302,1036997,1045158,1036118,1036119,1050363,1050362],[]),
        [],[],null,null,12,true,null,null)
];
var prior=take;
for(int stage=1;stage<=3;stage++)
{
    var e=steps[stage-1];
    var v=e.Visit;
    using var svc=Open();
    host=new(key,stage,null,null,null);
    foreach(var rejected in Missing(Expected(v,stage)))
    {
        gate=rejected;
        No(svc.GoldContact(Op(),key,stage,prior.Id,e,true));
    }
    gate=Expected(v,stage);
    No(svc.GoldContact(Op(),key,stage,prior.Id,e));
    No(svc.GoldContact(Op(),key,stage,"missing",e,true));
    foreach(var bad in new[]{v with {Key=old},v with {SeqZero=null},v with {Finished=null},
        v with {Cancelled=true},v with {Arrived=false},v with {Target=v.Target with {Area=1185}},
        v with {Target=v.Target with {Slot=1}},v with {Cast=v.Cast with {Scene=14}},
        v with {Cast=v.Cast with {Created=[1047701]}}})
        No(svc.GoldContact(Op(),key,stage,prior.Id,e with {Visit=bad},true));
    No(svc.GoldContact(Op(),key,stage,prior.Id,e with {AL=1},true));
    if(stage==1)
    {
        foreach(var side in new R.SceneActor[]{new(1051052,10746786,1189,null),new(1050884,10594183,1189,null)})
            No(svc.GoldContact(Op(),key,stage,prior.Id,e with {Visit=v with {Target=side}},true));
    }
    else No(svc.GoldContact(Op(),key,stage,prior.Id,e with {AL=0,Flag=false},true));
    if(stage==3)
    {
        No(svc.GoldContact(Op(),key,stage,prior.Id,e with {ActionSucceeded=false},true));
        No(svc.GoldContact(Op(),key,stage,prior.Id,e with {Action=null},true));
    }
    var op=Op();
    var ok=svc.GoldContact(op,key,stage,prior.Id,e,true);
    Check(ok.Entry?.Seq==stage+1,"contact "+stage+" "+ok.Reason);
    Check(svc.GoldContact(op,key,stage,prior.Id,e,true).Accepted,"retry");
    No(svc.GoldContact(Op(),key,stage,prior.Id,e,true));
    prior=op;
}
var bird=new R.SceneActor(1047707,10321500,1189,13);
var prompt=new P.Open(18,"LogMessageContentOpen",96,1251);
var ask=new R.WalkVisit(Visit(key,bird,16,[],[],[]),[],[],0,false,null,null,true,null);
var fly=Visit(key,bird,17,[],[],[]);
var landing=Visit(key,bird,18,[],[1047302,1036997,1045158,1036118,1036119,1047302],[]);
var land=new R.WalkVisit(landing,[10804464],[],null,null,null,null,null,prompt);
var ride=new R.GoldRide(ask,fly,land,281,[10319984,10319985],[1047707,1051626],true,true,true,true,0,true,true);
var board=Op();
using(var svc=Open())
{
    host=new(key,4,null,null,null);
    foreach(var rejected in Missing(Expected(ask.Visit,4)))
    {
        gate=rejected;
        No(svc.RideGold(Op(),key,prior.Id,ride,true));
    }
    gate=Expected(ask.Visit,4);
    No(svc.RideGold(Op(),key,prior.Id,ride));
    No(svc.RideGold(Op(),key,take.Id,ride,true));
    foreach(var bad in new[]{ride with {Flying=false},ride with {Dismounted=281},ride with {Mount=0},
        ride with {Paths=[10319985,10319984]},ride with {Paths=[10319984]},ride with {FirstPathEnded=null},
        ride with {Hidden=[1047707]},ride with {InOrder=null},ride with {SameEvent=false},
        ride with {RegainedControl=null},ride with {DoorAvailable=false},ride with {Flight=fly with {Finished=null}},
        ride with {Flight=fly with {Key=old}},ride with {Flight=fly with {Cancelled=true}},
        ride with {Land=land with {Prompt=null}},ride with {Land=land with {Markers=[10321534]}},
        ride with {Land=land with {Visit=landing with {Cast=landing.Cast with {Created=landing.Cast.Created[..5]}}}}})
        No(svc.RideGold(Op(),key,prior.Id,bad,true));
    foreach(var bad in new[]{ask with {Flag=true},ask with {AL=1},ask with {Yes=false},ask with {Yes=null},
        ask with {Visit=ask.Visit with {Target=new(1051626,10924126,1189,13)}},
        ask with {Visit=ask.Visit with {Target=bird with {Slot=25}}}})
        No(svc.RideGold(Op(),key,prior.Id,ride with {Ask=bad},true));
    foreach(int another in new[]{29,32,40})
        No(svc.RideGold(Op(),key,prior.Id,ride with {
            Ask=ask with {Visit=ask.Visit with {Cast=new(another,[],[],[])}},
            Flight=fly with {Cast=new(another+1,[],[],[]) }},true));
    var ok=svc.RideGold(board,key,prior.Id,ride,true);
    Check(ok.Entry?.Seq==5,"ride "+ok.Reason);
    Check(svc.GoldQuestCurrent(Op(),true)==null,"ride granted permanent flight");
    No(svc.RideGold(Op(),key,prior.Id,ride,true));
}
var active=new S.Active(key.Owner,key.Actor,key.Quest,key.Attempt,821);
var t=new S.Ticket(active,5,829,96,1194);
var entry=new P.Entry(t,t,new(1189,10321547,2013659,854746,0,1900850),true,true,true,true,1194);
var display=new P.Display(key.Owner,key.Actor,key.Attempt,key.Quest,5,prompt,true);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",19,true,true,false);
var actor=new E.Actor(t,311,12728,16839);
var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,75,i,38600+i,true)).ToArray();
var evidence=new E.Evidence(marks,new(actor,actor,true),verdict);
var other=actor with {RuntimeId=312};
var changed=evidence with {Last=new(other,other,true)};
var victory=Op();
S.Win win;
using(var svc=Open())
{
    Check(svc.RideGold(board,key,prior.Id,ride,true).Accepted,"ride retry");
    gate=null;
    host=new(key,5,t,null,null);
    Hold(svc.GoldWon(Op(),key,prior.Id,entry,display,evidence,true));
    Hold(svc.GoldWon(Op(),key,board.Id,entry,display,evidence));
    Hold(svc.GoldWon(Op(),key,board.Id,entry,display,null,true));
    Hold(svc.GoldWon(Op(),key,board.Id,entry,display with {Seen=false},evidence,true));
    Hold(svc.GoldWon(Op(),key,board.Id,entry with {Object=entry.Object with {Level=10321500}},display,evidence,true));
    Hold(svc.GoldWon(Op(),key,board.Id,entry with {ActualZone=1189},display,evidence,true));
    foreach(var bad in new[]{evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()},
        evidence with {Last=new(actor,other,true)},evidence with {Last=new(actor,actor,null)},
        evidence with {Verdict=verdict with {Won=false}},evidence with {Verdict=verdict with {Listener=26}},
        evidence with {Verdict=verdict with {Reported=t with {Session=active with {Instance=999}}}}})
        Hold(svc.GoldWon(Op(),key,board.Id,entry,display,bad,true));
    for(int j=0;j<6;j++)
    {
        var failed=marks.ToArray();
        failed[j]=failed[j] with {Completed=false};
        Hold(svc.GoldWon(Op(),key,board.Id,entry,display,evidence with {Marks=failed},true));
    }
    var ok=svc.GoldWon(victory,key,board.Id,entry,display,evidence,true);
    Check(ok.Entry?.Seq==6 && ok.Checkpoint!=null,"won "+ok.Reason);win=ok.Checkpoint!;wins++;targets+=marks.Length;
}
var arrival=new S.Arrival(active,6,26,1,5020000,1185,1,false,true,0);
var back=new R.DirectBack(win,arrival,31,[3321],true);
var leave=Op();
using(var svc=Open())
{
    Check(svc.GoldWon(victory,key,board.Id,entry,display,evidence,true).Checkpoint==win,"win retry");
    host=new(key,6,t,win,null);
    Check(svc.GoldQuestCurrent(Op(),true)==null,"early current");
    Hold(svc.GoldBack(Op(),key,back,evidence));
    Hold(svc.GoldBack(Op(),key,back,changed,true));
    Hold(svc.GoldBack(Op(),key,back,null,true));
    foreach(var wrong in new[]{arrival with {Kind=2},arrival with {Territory=1189},arrival with {PriorFlag=true},
        arrival with {Source=1047707},arrival with {Dispatched=null},arrival with {Slot=27}})
        Hold(svc.GoldBack(Op(),key,back with {Arrival=wrong},evidence,true));
    foreach(var order in new int[][]{[],[3322],[3321,3322]})
        Hold(svc.GoldBack(Op(),key,back with {Movies=order},evidence,true));
    Hold(svc.GoldBack(Op(),key,back with {MovieEnded=null},evidence,true));
    Check(svc.GoldBack(leave,key,back,evidence,true).Entry?.Seq==255,"return");returned++;
}
var receiver=new R.SceneActor(1047718,10306322,1185,29);
R.SceneActor[] guests=[new(1047719,10306323,1185,30),new(1047720,10306324,1185,31),new(1047721,10306325,1185,32)];
var visit=Visit(key,receiver,35,guests,[],[]);
var proof=new T.Proof(t,255,29,1047718,1185,10306322,35,0,true,true,true,true,-1);
var award=new R.GoldAward(back,leave.Id,evidence,visit,proof);
var pay=Op();
using(var svc=Open())
{
    Check(svc.GoldBack(leave,key,back,evidence,true).Accepted,"return retry");
    host=new(key,255,t,win,leave.Id);
    No(svc.GoldReport(Op(),key,award));
    No(svc.GoldReport(Op(),key,award with {Evidence=changed},true));
    No(svc.GoldReport(Op(),key,award with {ReturnedId=board.Id},true));
    foreach(var wrong in new[]{visit with {SeqZero=null},visit with {Cast=visit.Cast with {Bound=guests[..2]}},
        visit with {Cancelled=true},visit with {Target=receiver with {Slot=30}},visit with {Target=bird}})
        No(svc.GoldReport(Op(),key,award with {Visit=wrong},true));
    foreach(var wrong in new[]{proof with {Choice=0},proof with {RewardAccepted=null},proof with {Completed=false},
        proof with {Slot=34},proof with {SeqZero=null},proof with {Npc=1046541}})
        No(svc.GoldReport(Op(),key,award with {Proof=wrong},true));
    Check(svc.GetInventorySnapshot(Op()).Gil==start && svc.GoldQuestCurrent(Op(),true)==null,"before payment");
    var ok=svc.GoldReport(pay,key,award,true);
    Check(ok.Cleared && ok.Reward?.Gil==1343,"reward "+ok.Reason);
    paid++;
}
int[] warnings=[48,49];
var giver=Visit(next,new(1046541,10312631,1185,null),1,[],[],[]) with {SeqZero=null};
var future=new R.WalkOffer(new(giver,[],[],null,null,null,null,null,null),0,true,true,true);
var follow=Op();
using(var svc=Open())
{
    Check(svc.GoldReport(pay,key,award,true).Accepted,"reward retry");
    No(svc.GoldReport(Op(),key,award,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==start+1343,"paid twice");
    Check(svc.GoldQuestCurrent(Op())==null && svc.GoldQuestCurrent(Op(),true)==2818429,"completed current");
    host=new(next,0,null,null,null);
    foreach(var rejected in Missing(Expected(giver,0)))
    {
        gate=rejected;
        No(svc.AfterGold(Op(),next,future,warnings,key,pay.Id,award,true));
    }
    gate=Expected(giver,0);
    No(svc.AfterGold(Op(),next,future,warnings,key,pay.Id,award));
    No(svc.AfterGold(Op(),next,future,warnings,key,leave.Id,award,true));
    No(svc.AfterGold(Op(),next,future,warnings,old,pay.Id,award,true));
    No(svc.AfterGold(Op(),next,future,warnings,key,pay.Id,award with {Evidence=changed},true));
    foreach(var incomplete in new int[][]{[],[48],[49],[49,48]})
        No(svc.AfterGold(Op(),next,future,incomplete,key,pay.Id,award,true));
    foreach(var wrong in new[]{giver with {SeqZero=0},giver with {Target=giver.Target with {Slot=33}},
        giver with {Key=key},giver with {Cancelled=true},giver with {Target=receiver}})
        No(svc.AfterGold(Op(),next,future with {Event=future.Event with {Visit=wrong}},warnings,key,pay.Id,award,true));
    No(svc.AfterGold(Op(),next,future with {Accepted=false},warnings,key,pay.Id,award,true));
    var ok=svc.AfterGold(follow,next,future,warnings,key,pay.Id,award,true);
    Check(ok.Accepted && !ok.Cleared && ok.Reward==null && ok.Entry is {Quest:70446,Seq:255},"next "+ok.Reason);
    following++;
}
using(var svc=Open())
{
    Check(svc.AfterGold(follow,next,future,warnings,key,pay.Id,award,true).Entry?.Seq==255,"following retry");
    No(svc.AfterGold(Op(),next,future,warnings,key,pay.Id,award,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==start+1343 && svc.GoldQuestCurrent(Op(),true)==2818429,"after accept");
}
var krile=new R.SceneActor(1047726,10306545,1185,0);
var movies=Visit(next,krile,2,[],[],[3322,3323]) with {SeqZero=null};
var reply=Visit(next,krile,3,[],[],[]) with {SeqZero=null};
var receipt=new R.DawnTurnIn(movies,reply,255,true,true,true,-1);
var claim=Op();
using(var svc=Open())
{
    No(svc.FinishNewDay(Op(),next,receipt,true));
    host=new(next,255,null,null,null);
    foreach(var deniedGate in Missing(Expected(reply,255))){
        gate=deniedGate;
        No(svc.FinishNewDay(Op(),next,receipt,true));
    }
    gate=Expected(reply,255);
    No(svc.FinishNewDay(Op(),next,receipt));
    No(svc.FinishNewDay(Op(),key,receipt,true));
    No(svc.FinishNewDay(Op(),next,null,true));
    foreach(var bad in new[]{receipt with {Allowed=null},receipt with {AcceptedReward=false},
        receipt with {Completed=null},receipt with {Choice=0},receipt with {Stage=0},
        receipt with {Movies=null},receipt with {Visit=null},receipt with {Movies=reply},
        receipt with {Movies=movies with {Key=next with {Attempt=114}}},
        receipt with {Movies=movies with {Target=issuer}},receipt with {Movies=movies with {Finished=false}},
        receipt with {Movies=movies with {Cast=movies.Cast with {Movies=[3323,3322]}}},
        receipt with {Movies=movies with {Cast=movies.Cast with {Movies=[3322]}}},
        receipt with {Movies=movies with {Cast=movies.Cast with {Scene=4,Movies=[3324]}}}})
        No(svc.FinishNewDay(Op(),next,bad,true));
    foreach(var bad in new[]{giver,reply with {SeqZero=0},reply with {Key=key},
        reply with {Target=krile with {Slot=1}},reply with {Target=krile with {Area=1189}},
        reply with {Target=krile with {Level=10306546}},reply with {Target=krile with {Npc=1047727}},
        reply with {Cast=reply.Cast with {Scene=4}},reply with {Cancelled=true},reply with {Dispatched=null}})
        No(svc.FinishNewDay(Op(),next,receipt with {Visit=bad},true));
    Check(svc.GetInventorySnapshot(Op()).Gil==start+1343,"uncredited");
    var ok=svc.FinishNewDay(claim,next,receipt,true);
    Check(ok.Cleared && ok.Accepted && ok.Reward?.Gil==1120,"dawn "+ok.Reason);
}
using(var svc=Open())
{
    Check(svc.FinishNewDay(claim,next,receipt,true).Accepted,"dawn retry");
    No(svc.FinishNewDay(Op(),next,receipt,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==start+2463 && svc.GoldQuestCurrent(Op(),true)==2818429,"net total");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,wins,returned,targets,current=2818429,gil=1343,secondPaid=1,netGil=2463}));
