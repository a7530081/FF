using System.Text.Json;
using Reimagined.Runs;
using M=Reimagined.Runs.FullMoon;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.TerritoryDispatch;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var q=book.Find(68610)!;
int serial=0,checks=0,rejected=0;
var stages=new List<int>();
Operation Op()=>new($"moon-{++serial}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void Deny(QuestOutcome result){Check(!result.Accepted && result.Reward==null,"unexpected credit");rejected++;}
void Seq(RunService svc,int n)
{
    var log=svc.GetQuestSnapshot(Op());
    Check(log.Active.Single().Seq==n && !log.Completed.Contains(68610),"expected "+n);
    stages.Add(n);
}
RunService Open()
{
    var s=new RunService(jobs,Path.GetFullPath("moon-test.json"));
    s.AttachQuests(book);
    s.AttachItems(items,starter);
    return s;
}
var r=new M.Run("offline","10",101);
M.Seen Target(int stage,int zone,int npc,int level,int? slot,int scene)=>
    new(r,new(stage,zone,npc,level,slot,scene),0,stage==255?null:0,stage==255?null:false,true,true,true,false);
var offer=new M.Offer(Target(0,744,1024999,7227008,null,0),1,true,true);
var boat=new M.Contact(Target(1,614,1025523,7343497,4,6),[new(1025574,7348605,9),new(1025575,7348609,7),
    new(1025524,7343505,5),new(1025576,7348610,8),new(1025525,7343509,6)]);
var doman=new M.Contact(Target(7,759,1025538,7348672,24,26),[new(1025539,7348673,26),new(1025540,7348679,27)]);
var turn=new M.Turn(Target(255,744,1025597,7350474,28,30),true,true);
var first=new M.Landing(r,new T.Witness("10",68610,2,101,10,0,true,5020000,1,786,1,false),true,13,20055,true,true);
var last=new M.Landing(r,new T.Witness("10",68610,6,101,20,0,true,5020000,1,759,1,false),true,null,null,null,null);
IEnumerable<M.Seen> Reject(M.Seen s)
{
    var t=s.Target;
    foreach(var target in new[]{t with {Area=t.Area+1},t with {Npc=t.Npc+1},t with {Slot=(t.Slot??-1)+1},
        t with {Scene=t.Scene+1},t with {Stage=t.Stage+1},t with {Level=t.Level+1}})
        yield return s with {Target=target};
    yield return s with {Session=r with {Actor="11"}};
    yield return s with {Session=r with {Attempt=100}};
    yield return s with {SeqZero=null};
    yield return s with {SeqZero=t.Stage==0?1:t.Stage};
    yield return s with {Arrived=false};
    yield return s with {Dispatched=null};
    yield return s with {Succeeded=false};
    yield return s with {Cancelled=true};
    if(t.Stage!=255)
    {
        yield return s with {AL=1};
        yield return s with {FirstFlag=true};
    }
}
void Contact(RunService svc,M.Contact t)
{
    foreach(var s in Reject(t.Source))Deny(svc.FullMoonStep(Op(),r,t with {Source=s},null,true));
    foreach(var guest in t.Bound)
        Deny(svc.FullMoonStep(Op(),r,t with {Source=t.Source with {Target=t.Source.Target with {Npc=guest.Npc}}},null,true));
    Deny(svc.FullMoonStep(Op(),r,t with {Bound=t.Bound.Reverse().ToArray()},null,true));
    Deny(svc.FullMoonStep(Op(),r,t,null));
    var op=Op();
    var result=svc.FullMoonStep(op,r,t,null,true);
    Check(result.Accepted && svc.FullMoonStep(op,r,t,null,true).Accepted,"contact "+result.Reason);
    Deny(svc.FullMoonStep(Op(),r,t,null,true));
}
void Area(RunService svc,M.Landing a)
{
    var w=a.Witness;
    foreach(var v in new[]{w with {Source=a==first?1025523:1025528},w with {Territory=a==first?778:786},
        w with {Slot=w.Slot+1},w with {SeqZero=w.Seq},w with {Kind=2},w with {Bit=2},w with {PriorFlag=true},
        w with {Owner="11"},w with {Attempt=102},w with {Dispatched=null}})
        Deny(svc.FullMoonStep(Op(),r,null,a with {Witness=v},true));
    Deny(svc.FullMoonStep(Op(),r,null,a with {PreviousCommitted=null},true));
    Deny(svc.FullMoonStep(Op(),r,null,a));
    if(a==first)
    {
        foreach(var v in new[]{a with {Content=537},a with {Scene=12},a with {Opened=false},a with {SceneCompleted=null}})
            Deny(svc.FullMoonStep(Op(),r,null,v,true));
    }
    var op=Op();
    var result=svc.FullMoonStep(op,r,null,a,true);
    Check(result.Accepted && svc.FullMoonStep(op,r,null,a,true).Accepted,"area "+result.Reason);
    Deny(svc.FullMoonStep(Op(),r,null,a,true));
}
long start;
Check(q.Previous.SequenceEqual([68609]) && book.Find(68611)!.Previous.SequenceEqual([68610]),"order");
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    Deny(svc.FullMoonAccept(Op(),r,offer,true));
    svc.BeforeContactChain(Op(),68609,70);
    start=svc.GetInventorySnapshot(Op()).Gil;
    foreach(var s in Reject(offer.Source))Deny(svc.FullMoonAccept(Op(),r,offer with {Source=s},true));
    Deny(svc.FullMoonAccept(Op(),r,offer));
    Deny(svc.FullMoonAccept(Op(),r,offer with {Accepted=false},true));
    Deny(svc.FullMoonAccept(Op(),r,offer with {AcceptedScene=0},true));
    Deny(svc.FullMoonAccept(Op(),r,offer with {Source=Target(0,744,1024998,7227008,0,0)},true));
    var accepted=svc.FullMoonAccept(Op(),r,offer,true);
    Check(accepted.Accepted,"offer "+accepted.Reason);
    Seq(svc,1);
    Deny(svc.QuestAccept(Op(),68611,1025009));
    Deny(svc.FullMoonComplete(Op(),r,turn,true));
    Deny(svc.FullMoonStep(Op(),r,null,first,true));
    foreach(int scene in new[]{14,15})
        Deny(svc.FullMoonStep(Op(),r,boat with {Source=Target(1,614,1025523,7343497,4,scene)},null,true));
    Contact(svc,boat);
    Seq(svc,2);
}
var active=new S.Active("offline","10",68610,101,405);
var ticket=new S.Ticket(active,3,537,20055,778);
var outcome=new S.Result(ticket,ticket,ticket,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",12,true,true,false);
var back=new S.Arrival(active,4,14,1,5020000,786,1,false,true,0);
var actor=new DutyContact.Talk(ticket,5,1025528,7394028,786,16,18,0,0,false,true,true,true,false,null,null,[]);
using(var svc=Open())
{
    Check(!svc.StoryDutyWon(Op(),active,outcome,true).Accepted,"too early");
    Area(svc,first);
    Seq(svc,3);
    Check(!svc.StoryDutyWon(Op(),active,outcome with {Won=false},true).Accepted,"loss");
    Check(!svc.StoryDutyWon(Op(),active,outcome with {Entered=ticket with {Zone=786}},true).Accepted,"same name");
    var win=svc.StoryDutyWon(Op(),active,outcome,true);
    Check(win.Accepted,"win");
    Seq(svc,4);
    Check(!svc.StoryDutyReturned(Op(),active,win.Checkpoint,back with {Territory=778},true).Accepted,"still in instance");
    Check(svc.StoryDutyReturned(Op(),active,win.Checkpoint,back,true).Accepted,"back");
    Seq(svc,5);
    Deny(svc.StoryDutyTalk(Op(),active,actor with {Scene=23},true));
    Check(svc.StoryDutyTalk(Op(),active,actor,true).Accepted,"first Hien");
    Seq(svc,6);
}
using(var svc=Open())
{
    Deny(svc.StoryDutyTalk(Op(),active,actor,true));
    Deny(svc.FullMoonStep(Op(),r,doman,null,true));
    Area(svc,last);
    Seq(svc,7);
    Deny(svc.FullMoonStep(Op(),r,doman with {Source=Target(7,786,1025528,7394028,21,23)},null,true));
    Contact(svc,doman);
    Seq(svc,255);
}
var claim=Op();
using(var svc=Open())
{
    foreach(int gate in new[]{5,33})
        Deny(svc.FullMoonComplete(Op(),r,turn with {Source=Target(255,759,1024974,7226675,31,gate)},true));
    foreach(var s in Reject(turn.Source))Deny(svc.FullMoonComplete(Op(),r,turn with {Source=s},true));
    Deny(svc.FullMoonComplete(Op(),r,turn with {RewardAccepted=false},true));
    Deny(svc.FullMoonComplete(Op(),r,turn with {Completed=null},true));
    Deny(svc.FullMoonComplete(Op(),r,turn));
    Check(svc.GetInventorySnapshot(Op()).Gil==start,"unpaid");
    var reward=svc.FullMoonComplete(claim,r,turn,true);
    Check(reward.Accepted && reward.Cleared && reward.Reward?.Gil==3000 && reward.Reward.Items.Count==0,"payout "+reward.Reason);
}
using(var svc=Open())
{
    Check(svc.FullMoonComplete(claim,r,turn,true).Accepted,"retry");
    Deny(svc.FullMoonComplete(Op(),r,turn,true));
    Check(svc.GetInventorySnapshot(Op()).Gil-start==3000,"total");
    Check(svc.GetQuestSnapshot(Op()).Completed.Order().SequenceEqual([68609,68610]),"done");
    var next=svc.QuestAccept(Op(),68611,1025009);
    Check(next.Accepted && next.Entry?.Seq==book.Find(68611)!.NextSeq(0),"next "+next.Reason);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,rejected,stages,delta=3000,next=68611}));
