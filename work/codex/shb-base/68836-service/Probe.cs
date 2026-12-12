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
int n=0,checks=0,denied=0;
Operation Op()=>new($"ward68836-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
var key=new R.RouteKey("offline","10",68836,55);
var next=key with {Quest=68837,Attempt=56};
R.RouteLedger? host=new(key,0,null,null,null);
var issuer=new R.SceneActor(1028923,7919070,844,null);
var npc=new R.SceneActor(1029846,7929693,813,12);
R.WardPermit? allow=new(key,0,issuer,1,true,true,true);
R Open(int i=4)
{
    var svc=new R(jobs,Path.GetFullPath($"ward68836-{i}.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((o,u,q)=>o==key.Owner && u==key.Actor && q==host?.Key.Quest?host:null);
    svc.AttachWardPermit((k,s)=>allow);
    return svc;
}
R.WalkVisit Visit(R.SceneActor actor,int scene,R.SceneActor[] cast,int[] movies,P.Open? prompt=null)=>
    new(new(key,actor,new(scene,cast,[],movies),null,true,true,true,false),[],[],
        prompt==null?null:0,prompt==null?null:false,null,null,null,prompt);
var offer=new R.WalkOffer(Visit(issuer,1,[],[1975]),0,true,true,true);
var permit=allow!;
R.SceneActor[] companions=[new(1029847,7929694,813,3),new(1029848,7929695,813,4),new(1029849,7929696,813,5)];
var following=new R.WalkOffer(new(new(next,npc with {Slot=null},new(1,
    [new(1029847,7929694,813,0),new(1029848,7929695,813,1),new(1029849,7929696,813,2),
     new(1028930,7928725,813,3)],[],[]),0,true,true,true,false),[],[],0,false,null,null,null,null),0,true,true,true);
for(int i=0;i<4;i++)
{
    using var svc=Open(i);
    svc.CreateCharacter(Op(),"GLA");
    svc.BeforeWard(Op(),i is 1 or 3,i is 2 or 3,i==3?70:71);
    var deniedOffer=svc.WardOffer(Op(),key,offer,true);
    No(deniedOffer);
    Check(deniedOffer.Reason==(i==3?"level":"prerequisite"),"missing prior "+deniedOffer.Reason);
}
long balance;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    svc.BeforeWard(Op(),true,true,71);
    balance=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.WardOffer(Op(),key,offer));
    foreach(var absent in new R.WardPermit?[]{null,permit with {Eligible=null},permit with {Dispatched=false},
        permit with {Succeeded=null},permit with {Key=key with {Attempt=54}},permit with {Stage=1},permit with {Scene=0}})
    {
        allow=absent;
        No(svc.WardOffer(Op(),key,offer,true));
    }
    allow=permit;
    var start=offer.Event.Visit;
    foreach(var v in new[]{start with {Target=issuer with {Slot=0}},start with {Cast=start.Cast with {Movies=[]}},
        start with {Target=npc},start with {Cancelled=true},start with {Dispatched=null},start with {SeqZero=0}})
        No(svc.WardOffer(Op(),key,offer with {Event=offer.Event with {Visit=v}},true));
    No(svc.WardOffer(Op(),key,offer with {Eligible=false},true));
    No(svc.WardOffer(Op(),key,offer with {Accepted=false},true));
    var op=Op();
    Check(svc.WardOffer(op,key,offer,true).Entry?.Seq==1,"offer");
    Check(svc.WardOffer(op,key,offer,true).Accepted,"offer retry");
}
var prompt=new P.Open(4,"LogMessageContentOpen",72,742);
R.WalkVisit[] talks=[Visit(issuer with {Slot=0},2,[],[]),Visit(new(1028928,7919040,813,1),3,[],[]),
    Visit(npc with {Slot=2},4,companions,[],prompt)];
for(int stage=1;stage<=3;stage++)
{
    using var svc=Open();
    var e=talks[stage-1];
    var v=e.Visit;
    host=new(key,stage,null,null,null);
    var required=new R.WardPermit(key,stage,v.Target,stage+1,true,true,true);
    if(stage<3)
    {
        foreach(var absent in new R.WardPermit?[]{null,required with {Eligible=false},required with {Dispatched=null},
            required with {Succeeded=false},required with {Key=next},required with {Actor=npc},required with {Stage=3}})
        {
            allow=absent;
            No(svc.WardTalk(Op(),key,stage,e,true));
        }
        allow=required;
    }
    else
    {
        allow=null;
        No(svc.WardTalk(Op(),key,stage,e with {Prompt=null},true));
        No(svc.WardTalk(Op(),key,stage,e with {Visit=v with {Cast=v.Cast with {Bound=companions[..2]}}},true));
    }
    No(svc.WardTalk(Op(),key,stage,e));
    No(svc.WardTalk(Op(),key,stage,e with {Flag=true},true));
    No(svc.WardTalk(Op(),key,stage,e with {AL=1},true));
    foreach(var bad in new[]{v with {Arrived=null},v with {Dispatched=null},v with {Finished=false},
        v with {Cancelled=true},v with {Target=npc},v with {Target=v.Target with {Slot=7}},
        v with {Cast=v.Cast with {Scene=8}},v with {Target=v.Target with {Area=837}}})
        No(svc.WardTalk(Op(),key,stage,e with {Visit=bad},true));
    var op=Op();
    var ok=svc.WardTalk(op,key,stage,e,true);
    Check(ok.Entry?.Seq==stage+1,"stage "+stage+" "+ok.Reason);
    Check(svc.WardTalk(op,key,stage,e,true).Accepted,"step retry");
    No(svc.WardTalk(Op(),key,stage,e,true));
}
var active=new S.Active(key.Owner,key.Actor,key.Quest,key.Attempt,821);
var t=new S.Ticket(active,4,676,72,837);
var entry=new P.Entry(t,t,new(813,7929698,2009808,853991,0,1900745),true,true,true,true,837);
var display=new P.Display(key.Owner,key.Actor,key.Attempt,key.Quest,4,prompt,true);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",6,true,true,false);
var actor=new E.Actor(t,311,8301,10124);
var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,6,i,22100+i,true)).ToArray();
var evidence=new E.Evidence(marks,new(actor,actor,true),verdict);
var other=actor with {RuntimeId=312};
var changed=evidence with {Last=new(other,other,true)};
S.Win win;
using(var svc=Open())
{
    host=new(key,4,t,null,null);
    Hold(svc.WardWon(Op(),key,entry,display,evidence));
    Hold(svc.WardWon(Op(),key,entry,display,null,true));
    Hold(svc.WardWon(Op(),key,entry,display with {Seen=false},evidence,true));
    Hold(svc.WardWon(Op(),key,entry with {Object=entry.Object with {Level=7934299}},display,evidence,true));
    Hold(svc.WardWon(Op(),key,entry with {ActualZone=813},display,evidence,true));
    foreach(var bad in new[]{evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()},
        evidence with {Last=new(actor,other,true)},evidence with {Last=new(actor,actor,null)},
        evidence with {Verdict=verdict with {Won=false}},evidence with {Verdict=verdict with {Listener=11}},
        evidence with {Verdict=verdict with {Reported=t with {Session=active with {Instance=999}}}}})
        Hold(svc.WardWon(Op(),key,entry,display,bad,true));
    for(int j=0;j<6;j++)
    {
        var failed=marks.ToArray();
        failed[j]=failed[j] with {Completed=false};
        Hold(svc.WardWon(Op(),key,entry,display,evidence with {Marks=failed},true));
    }
    var ok=svc.WardWon(Op(),key,entry,display,evidence,true);
    Check(ok.Entry?.Seq==5 && ok.Checkpoint!=null,"won "+ok.Reason);win=ok.Checkpoint!;
}
var arrival=new S.Arrival(active,5,11,1,5020000,813,1,false,true,null);
var back=new R.DirectBack(win,arrival,12,[1976,1977,1978],true);
var leave=Op();
using(var svc=Open())
{
    host=new(key,5,t,win,null);
    Hold(svc.WardBack(Op(),key,back,evidence));
    Hold(svc.WardBack(Op(),key,back,changed,true));
    Hold(svc.WardBack(Op(),key,back,null,true));
    foreach(var wrong in new[]{arrival with {Kind=2},arrival with {Territory=837},arrival with {PriorFlag=true},
        arrival with {Source=1029846},arrival with {Dispatched=null},arrival with {Slot=6}})
        Hold(svc.WardBack(Op(),key,back with {Arrival=wrong},evidence,true));
    foreach(var order in new int[][]{[],[1976],[1977],[1978],[1976,1978],[1976,1978,1977]})
        Hold(svc.WardBack(Op(),key,back with {Movies=order},evidence,true));
    Hold(svc.WardBack(Op(),key,back with {MovieEnded=null},evidence,true));
    Check(svc.WardBack(leave,key,back,evidence,true).Entry?.Seq==255,"return");
}
var report=Visit(npc,13,[],[]).Visit;
var proof=new T.Proof(t,255,12,1029846,813,7929693,13,null,true,true,true,true,-1);
var pay=Op();
using(var svc=Open())
{
    host=new(key,255,t,win,leave.Id);
    No(svc.WardReport(Op(),key,back,leave.Id,evidence,report,proof));
    No(svc.WardReport(Op(),key,back,leave.Id,changed,report,proof,true));
    No(svc.WardReport(Op(),key,back,leave.Id,evidence,talks[2].Visit,proof,true));
    No(svc.WardReport(Op(),key,back,"foreign",evidence,report,proof,true));
    foreach(var bad in new[]{proof with {RewardAccepted=false},proof with {Choice=0},proof with {Completed=false},
        proof with {Npc=1028923},proof with {Npc=1028928},proof with {Slot=2}})
        No(svc.WardReport(Op(),key,back,leave.Id,evidence,report,bad,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
    var ok=svc.WardReport(pay,key,back,leave.Id,evidence,report,proof,true);
    Check(ok.Cleared && ok.Reward?.Gil==4663,"pay "+ok.Reason);
}
using(var svc=Open())
{
    Check(svc.WardReport(pay,key,back,leave.Id,evidence,report,proof,true).Accepted,"pay retry");
    No(svc.WardReport(Op(),key,back,leave.Id,evidence,report,proof,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==balance+4663,"paid once");
    host=new(next,0,null,null,null);
    No(svc.WardOffer(Op(),next,following));
    No(svc.WardOffer(Op(),next,following with {Eligible=null},true));
    No(svc.WardOffer(Op(),next,following with {Accepted=null},true));
    var v=following.Event.Visit;
    foreach(var bad in new[]{v with {Target=npc},v with {Cast=v.Cast with {Bound=v.Cast.Bound[..3]}},
        v with {Key=key},v with {Cancelled=true},v with {SeqZero=null},v with {Cast=v.Cast with {Bound=companions}}})
        No(svc.WardOffer(Op(),next,following with {Event=following.Event with {Visit=bad}},true));
    var accepted=svc.WardOffer(Op(),next,following,true);
    Check(accepted.Entry?.Quest==68837 && accepted.Entry.Seq==1,"next");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid=1,following=68837,gil=4663,targets=6,prior=2}));
