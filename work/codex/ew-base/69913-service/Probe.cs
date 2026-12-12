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
Operation Op()=>new($"tower69913-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
int paid=0,following=0,wins=0,returned=0,targets=0;
for(int answer=1;answer<=3;answer++)
{
var key=new R.RouteKey("offline","10",69913,45+answer);
var next=key with {Quest=69914,Attempt=55+answer};
R.RouteLedger? host=new(key,0,null,null,null);
var issuer=new R.SceneActor(1040291,8956856,987,null);
var npc=new R.SceneActor(1040252,8932756,957,17);
var friend=new R.SceneActor(1040253,8932757,957,18);
var permit=new R.TowerPermit(key,issuer,1,true,true,true,true,true,null);
R.TowerPermit? allow=permit;
R Open(int i=4)
{
    var svc=new R(jobs,Path.GetFullPath($"tower69913-flow-{answer}-{i}.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    svc.AttachRouteLedger((o,u,q)=>o==key.Owner && u==key.Actor && q==host?.Key.Quest?host:null);
    svc.AttachTowerPermit(k=>allow);
    return svc;
}
R.SceneVisit Visit(R.SceneActor actor,int scene)=>new(key,actor,new(scene,[],[],[]),null,true,true,true,false);
var offer=new R.WalkOffer(new(Visit(issuer,1),[],[],null,null,null,null,null,null),0,true,true,true);
var future=new R.WalkOffer(new(new(next,npc with {Slot=null},new(1,[friend with {Slot=0}],[],[]),
    0,true,true,true,false),[],[],0,false,null,null,null,null),0,true,true,true);
if(answer==1)
for(int i=0;i<4;i++)
{
    using var svc=Open(i);
    svc.CreateCharacter(Op(),"GLA");
    svc.BeforeTower(Op(),i is 1 or 3,i is 2 or 3,i==3?80:81);
    var deniedOffer=svc.TakeTower(Op(),key,offer,true);
    No(deniedOffer);
    Check(deniedOffer.Reason==(i==3?"level":"prerequisite"),"missing prior "+deniedOffer.Reason);
}
long balance;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    svc.BeforeTower(Op(),true,true,81);
    balance=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.TakeTower(Op(),key,offer));
    foreach(var absent in new R.TowerPermit?[]{null,permit with {Eligible=null},permit with {Dispatched=false},
        permit with {Accepted=null},permit with {Key=key with {Attempt=44}},permit with {SeqZero=0},
        permit with {Done69903=false},permit with {Done69912=null},permit with {Scene=0},permit with {Actor=npc}})
    {
        allow=absent;
        No(svc.TakeTower(Op(),key,offer,true));
    }
    allow=permit;
    var start=offer.Event.Visit;
    foreach(var v in new[]{start with {Target=issuer with {Slot=0}},start with {Cast=start.Cast with {Movies=[2616]}},
        start with {Target=npc},start with {Cancelled=true},start with {Dispatched=null},start with {SeqZero=0}})
        No(svc.TakeTower(Op(),key,offer with {Event=offer.Event with {Visit=v}},true));
    No(svc.TakeTower(Op(),key,offer with {Eligible=false},true));
    No(svc.TakeTower(Op(),key,offer with {Accepted=false},true));
    var op=Op();
    Check(svc.TakeTower(op,key,offer,true).Entry?.Seq==1,"offer");
    Check(svc.TakeTower(op,key,offer,true).Accepted,"offer retry");
}
allow=null;
var movie=new R.TowerIntro(2,2616,true,true);
var talk=new R.WalkVisit(Visit(new(1037646,8866625,957,0),3),[],[],0,false,null,null,null,null);
var talkOp=Op();
using(var svc=Open())
{
    No(svc.TowerTalk(Op(),key,movie,talk,true));
    host=new(key,1,null,null,null);
    No(svc.TowerTalk(Op(),key,movie,talk));
    foreach(var absent in new R.TowerIntro?[]{null,movie with {Scene=1},movie with {Movie=2617},
        movie with {Dispatched=null},movie with {Ended=false}})
        No(svc.TowerTalk(Op(),key,absent,talk,true));
    var v=talk.Visit;
    foreach(var wrong in new[]{talk with {Flag=true},talk with {AL=1},talk with {AL=null},talk with {Action=12},
        talk with {Visit=v with {Target=issuer}},talk with {Visit=v with {SeqZero=0}},
        talk with {Visit=v with {Cancelled=true}},talk with {Visit=v with {Cast=v.Cast with {Scene=4}}}})
        No(svc.TowerTalk(Op(),key,movie,wrong,true));
    Check(svc.TowerTalk(talkOp,key,movie,talk,true).Entry?.Seq==2,"talk");
    No(svc.TowerTalk(Op(),key,movie,talk,true));
}
var prompt=new P.Open(6,"LogMessageContentOpen",78,996);
int[] created=[1036118,1036119,1026569,1026570,1026571,1032779,1036120,1016760,1038053];
var waits=new R.WalkVisit(Visit(new(2011956,8945937,957,2),6) with {Cast=new(6,[],created,[])},
    [],[2011959],0,false,12,true,null,prompt);
var wait=new R.TowerWait(talkOp.Id,waits,answer,44+answer,true,true,true,true);
var open=Op();
using(var svc=Open())
{
    Check(svc.TowerTalk(talkOp,key,movie,talk,true).Accepted,"talk retry");
    No(svc.WaitTower(Op(),key,wait,true));
    host=new(key,2,null,null,null);
    No(svc.WaitTower(Op(),key,wait));
    foreach(var wrong in new[]{wait with {TalkId="unknown"},wait with {Answer=0},wait with {Answer=4},
        wait with {Reply=44},wait with {Answer=null},wait with {Interacted=false},wait with {ActorHidden=null},
        wait with {ControlRestored=false},wait with {EntranceAvailable=null}})
        No(svc.WaitTower(Op(),key,wrong,true));
    foreach(var wrong in new[]{waits with {Flag=true},waits with {AL=1},waits with {AL=null},
        waits with {Action=null},waits with {ActionSucceeded=false},waits with {Hidden=[]},waits with {Hidden=[2011957]},
        waits with {Prompt=null},waits with {Prompt=new(6,"InstanceDungeonOpenDisplay",78,996)}})
        No(svc.WaitTower(Op(),key,wait with {Event=wrong},true));
    var v=waits.Visit;
    foreach(var bad in new[]{v with {Arrived=null},v with {Dispatched=null},v with {Finished=false},v with {SeqZero=0},
        v with {Cancelled=true},v with {Target=new(2011957,8945938,957,1)},v with {Target=v.Target with {Slot=4}},
        v with {Cast=v.Cast with {Scene=4}},v with {Cast=v.Cast with {Scene=5}},
        v with {Cast=v.Cast with {Created=created[..8]}},v with {Cast=v.Cast with {Created=created.Reverse().ToArray()}},
        v with {Target=v.Target with {Area=952}},v with {Key=next}})
        No(svc.WaitTower(Op(),key,wait with {Event=waits with {Visit=bad}},true));
    var ok=svc.WaitTower(open,key,wait,true);
    Check(ok.Entry?.Seq==3,"wait "+ok.Reason);
    No(svc.WaitTower(Op(),key,wait,true));
}
var active=new S.Active(key.Owner,key.Actor,key.Quest,key.Attempt,840+answer);
var t=new S.Ticket(active,3,783,78,952);
var entry=new P.Entry(t,t,new(957,8945944,2011959,854437,0,1900788),true,true,true,true,952);
var display=new P.Display(key.Owner,key.Actor,key.Attempt,key.Quest,3,prompt,true);
var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5,true,true,false);
var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,35,i,27100+i,true)).ToArray();
var evidence=new R.TowerEvidence(open.Id,wait,entry,display,marks,verdict);
var changed=evidence with {Opening=wait with {Answer=answer%3+1,Reply=45+answer%3}};
var other=t with {Session=active with {Instance=999}};
var victory=Op();
S.Win win;
using(var svc=Open())
{
    Check(svc.WaitTower(open,key,wait,true).Accepted,"wait retry");
    host=new(key,3,other,null,null);
    Hold(svc.TowerWon(Op(),key,evidence,true));
    host=new(key,3,t,null,null);
    Hold(svc.TowerWon(Op(),key,evidence));
    Hold(svc.TowerWon(Op(),key,null,true));
    Hold(svc.TowerWon(Op(),key,changed,true));
    foreach(var bad in new[]{evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()},
        evidence with {WaitId=talkOp.Id},evidence with {Display=display with {Seen=false}},
        evidence with {Entry=entry with {Object=entry.Object with {Level=8945937}}},
        evidence with {Entry=entry with {ActualZone=957}},evidence with {Entry=entry with {Entered=other}},
        evidence with {Verdict=verdict with {Won=false}},evidence with {Verdict=verdict with {Listener=16}},
        evidence with {Verdict=verdict with {Reported=other}},evidence with {Verdict=verdict with {Dispatched=null}}})
        Hold(svc.TowerWon(Op(),key,bad,true));
    for(int j=0;j<6;j++)
    {
        var m=marks[j];
        foreach(var miss in new[]{m with {Completed=false},m with {Ticket=other},m with {Text=10265},m with {Group=36}})
        {
            var failed=marks.ToArray();
            failed[j]=miss;
            Hold(svc.TowerWon(Op(),key,evidence with {Marks=failed},true));
        }
    }
    var ok=svc.TowerWon(victory,key,evidence,true);
    Check(ok.Entry?.Seq==4 && ok.Checkpoint!=null,"won "+ok.Reason);
    win=ok.Checkpoint!;
    wins++;
    targets+=marks.Length;
}
var arrival=new S.Arrival(active,4,16,1,5020000,957,1,false,true,null);
var back=new R.DirectBack(win,arrival,19,[2617,2618],true);
var leave=Op();
using(var svc=Open())
{
    Check(svc.TowerWon(victory,key,evidence,true).Checkpoint==win,"win retry");
    host=new(key,4,t,win,null);
    Hold(svc.TowerBack(Op(),key,back,evidence));
    Hold(svc.TowerBack(Op(),key,back,changed,true));
    Hold(svc.TowerBack(Op(),key,back,null,true));
    foreach(var wrong in new[]{arrival with {Kind=2},arrival with {Territory=952},arrival with {PriorFlag=true},
        arrival with {Source=1040252},arrival with {Dispatched=null},arrival with {Slot=5},
        arrival with {SeqZero=0},arrival with {Session=other.Session}})
        Hold(svc.TowerBack(Op(),key,back with {Arrival=wrong},evidence,true));
    foreach(var order in new int[][]{[],[2617],[2618],[2616,2617],[2618,2617]})
        Hold(svc.TowerBack(Op(),key,back with {Movies=order},evidence,true));
    Hold(svc.TowerBack(Op(),key,back with {MovieEnded=null},evidence,true));
    Check(svc.TowerBack(leave,key,back,evidence,true).Entry?.Seq==255,"return");
    returned++;
}
var report=Visit(npc,20) with {Cast=new(20,[friend],[],[])};
var proof=new T.Proof(t,255,17,1040252,957,8932756,20,null,true,true,true,true,-1);
var award=new R.TowerAward(back,leave.Id,evidence,report,proof);
var pay=Op();
using(var svc=Open())
{
    Check(svc.TowerBack(leave,key,back,evidence,true).Entry?.Seq==255,"return retry");
    host=new(key,255,t,win,leave.Id);
    No(svc.TowerReport(Op(),key,award));
    No(svc.TowerReport(Op(),key,award with {Evidence=changed},true));
    No(svc.TowerReport(Op(),key,award with {ReturnedId="unknown"},true));
    foreach(var bad in new[]{report with {SeqZero=0},report with {Target=friend},report with {Cancelled=true},
        report with {Cast=report.Cast with {Bound=[friend with {Slot=0}]}},report with {Cast=report.Cast with {Bound=[]}}})
        No(svc.TowerReport(Op(),key,award with {Visit=bad},true));
    foreach(var bad in new[]{proof with {RewardAccepted=false},proof with {Choice=0},proof with {Completed=false},
        proof with {Npc=1038589},proof with {Npc=1040253},proof with {Slot=18},proof with {Last=other}})
        No(svc.TowerReport(Op(),key,award with {Proof=bad},true));
    Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
    var ok=svc.TowerReport(pay,key,award,true);
    Check(ok.Cleared && ok.Reward?.Gil==3000,"pay "+ok.Reason);
    paid++;
}
using(var svc=Open())
{
    Check(svc.TowerReport(pay,key,award,true).Accepted,"pay retry");
    No(svc.TowerReport(Op(),key,award,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==balance+3000,"paid once");
    host=new(next,0,null,null,null);
    var again=new R.TowerPermit(next,npc with {Slot=null},1,true,true,true,null,null,0);
    foreach(var wrong in new R.TowerPermit?[]{null,permit,again with {SeqZero=null},again with {SeqZero=1},
        again with {Accepted=false},again with {Eligible=null},again with {Key=key}})
    {
        allow=wrong;
        No(svc.AfterTower(Op(),next,future,key,pay.Id,award,true));
    }
    allow=again;
    No(svc.AfterTower(Op(),next,future,key,pay.Id,award));
    No(svc.AfterTower(Op(),next,future,key,leave.Id,award,true));
    No(svc.AfterTower(Op(),next,future,key with {Attempt=41},pay.Id,award,true));
    No(svc.AfterTower(Op(),next,future,key,pay.Id,award with {Evidence=changed},true));
    No(svc.AfterTower(Op(),next,future with {Eligible=null},key,pay.Id,award,true));
    No(svc.AfterTower(Op(),next,future with {Accepted=null},key,pay.Id,award,true));
    var v=future.Event.Visit;
    foreach(var bad in new[]{v with {Target=npc},v with {Cast=v.Cast with {Bound=[]}},
        v with {Key=key},v with {Cancelled=true},v with {SeqZero=null},v with {Cast=v.Cast with {Bound=[friend]}}})
        No(svc.AfterTower(Op(),next,future with {Event=future.Event with {Visit=bad}},key,pay.Id,award,true));
    var accepted=svc.AfterTower(Op(),next,future,key,pay.Id,award,true);
    Check(accepted.Entry?.Quest==69914 && accepted.Entry.Seq==1,"next "+accepted.Reason);
    following++;
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,wins,returned,targets,prior=2,gil=3000}));
