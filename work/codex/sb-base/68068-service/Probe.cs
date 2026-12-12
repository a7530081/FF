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
int n=0,denied=0,checks=0,following=0,paid=0;
Operation Op()=>new($"bliss68068-{++n}","offline","10");
void Check(bool ok,string message){if(!ok)throw new InvalidDataException(message);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"changed");denied++;}
int touched=0,arrived=0,wins=0,returns=0,hq=0;
var k=new R.RouteKey("offline","10",68068,121);
var next=k with {Quest=68069,Attempt=122};
var other=k with {Attempt=123};
var prompt=new P.Open(15,"LogMessageContentOpen",20048,502);
R.SceneVisit Visit(R.RouteKey key,R.SceneActor actor,int scene,R.SceneActor[] bound)=>
    new(key,actor,new(scene,bound,[],[]),0,true,true,true,false);
var take=new R.OpeningVisit(Visit(k,new(1020827,6794381,612,null),1,
    [new(1020586,6853903,612,0),new(1020587,6853905,612,1),new(1020588,6853906,612,2)]),0,false,0,true,true,null);
var first=new R.WalkVisit(Visit(k,new(1020589,6853911,612,3),5,
    [new(1020590,6853912,612,4),new(1020591,6853914,612,5),new(1020592,6853915,612,6)]),
    [],[],0,false,null,null,null,null);
var touch=new R.BlissTouch(k,2,new(2008200,6853918,612,7),10,0,0,false,true,true,true,false);
var land=new R.BlissLand(k,3,11,10,9,1,5020000,683,1,false,0,true,true,12,1465,true);
var ship=first with {Visit=Visit(k,new(1020593,6854476,683,12),15,[]),Prompt=prompt};
var report=Visit(k,new(1020592,6853915,612,24),26,[]);
var post=new R.OpeningVisit(Visit(next,new(1020589,6853911,612,null),1,
    [new(1020590,6853912,612,0),new(1020591,6853914,612,1),new(1020592,6853915,612,2)]),0,false,0,true,true,null);
int[] ids=[18559,18560,18561,5673];
var pairs=new List<object>();
for(int answer=0;answer<3;answer++)
for(int option=0;option<ids.Length;option++)
{
    R.RouteLedger? gate=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"bliss68068-{answer}-{option}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && gate?.Key.Quest==q?gate:null);
        return svc;
    }
    long start;
    var request=Op();
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeBliss(Op(),k,take,true,true));
        svc.BeforeContactChain(Op(),68067,67);
        var before=svc.GetInventorySnapshot(Op());
        start=before.Gil;
        Check(!before.Slots.Any(s=>ids.Contains(s.ItemId)),"fixture");
        No(svc.TakeBliss(Op(),k,take,true));
        No(svc.TakeBliss(Op(),k,take,null,true));
        No(svc.TakeBliss(Op(),k,take with {Accepted=null},true,true));
        No(svc.TakeBliss(Op(),k,take with {Visit=take.Visit with {Target=post.Visit.Target}},true,true));
        No(svc.TakeBliss(Op(),k,take with {Visit=take.Visit with {Cast=new(1,[],[],[])}},true,true));
        Check(svc.TakeBliss(Op(),k,take,true,true).Entry?.Seq==1,"accept");
        gate=new(k,1,null,null,null);
        No(svc.BlissContact(Op(),k,1,first,null));
        No(svc.BlissContact(Op(),k,1,first with {Visit=first.Visit with {Target=take.Visit.Target}},null,true));
        No(svc.BlissContact(Op(),k,1,first with {Visit=first.Visit with {Dispatched=null}},null,true));
        No(svc.BlissContact(Op(),k,1,first with {Flag=true},null,true));
        Check(svc.BlissContact(Op(),k,1,first,null,true).Entry?.Seq==2,"first");
        gate=new(k,2,null,null,null);
        No(svc.BlissResonate(Op(),k,touch));
        foreach(var bad in new R.BlissTouch?[]{null,touch with {Target=new(2007972,6846369,612,7)},
            touch with {Target=new(2008201,6854480,683,7)},touch with {Target=touch.Target with {Level=7008347}},
            touch with {Target=touch.Target with {Area=683}},touch with {Target=touch.Target with {Slot=10}},
            touch with {Key=other},touch with {Stage=3},touch with {AL=1},touch with {SeqZero=null},
            touch with {PriorFlag=true},touch with {InReach=false},touch with {Dispatched=false},
            touch with {Succeeded=null},touch with {Cancelled=true}})
            No(svc.BlissResonate(Op(),k,bad,true));
        var ack=svc.BlissResonate(request,k,touch,true);
        Check(ack.Entry?.Seq==3,"resonance "+ack.Reason);
        Check(svc.BlissResonate(request,k,touch,true).Accepted,"resonance retry");
        No(svc.BlissResonate(Op(),k,touch,true));
        touched++;
    }
    using(var svc=Open())
    {
        gate=new(k,3,null,null,null);
        No(svc.BlissResonate(Op(),k,touch,true));
        No(svc.BlissArrival(Op(),k,touch,request.Id,land));
        No(svc.BlissArrival(Op(),k,touch,"absent",land,true));
        No(svc.BlissArrival(Op(),k,touch with {Serial=9},request.Id,land with {TouchSerial=9},true));
        foreach(var bad in new R.BlissLand?[]{null,land with {Key=other},land with {Stage=6},land with {Kind=2},
            land with {Serial=10},land with {TouchSerial=11},land with {Slot=10},land with {Source=2008200},
            land with {Territory=612},land with {Territory=719},land with {Bit=2},land with {PriorFlag=true},
            land with {SeqZero=null},land with {Dispatched=null},land with {Arrived=false},land with {Scene=13},
            land with {Movie=1466},land with {Finished=false}})
            No(svc.BlissArrival(Op(),k,touch,request.Id,bad,true));
        var arrivalOp=Op();
        Check(svc.BlissArrival(arrivalOp,k,touch,request.Id,land,true).Entry?.Seq==4,"arrival");
        Check(svc.BlissArrival(arrivalOp,k,touch,request.Id,land,true).Accepted,"arrival retry");
        No(svc.BlissArrival(Op(),k,touch,request.Id,land,true));
        arrived++;
        gate=new(k,4,null,null,null);
        var reply=new R.BlissAnswer(k,4,15,answer,true,false);
        No(svc.BlissContact(Op(),k,4,ship,reply));
        No(svc.BlissContact(Op(),k,4,ship with {Prompt=null},reply,true));
        No(svc.BlissContact(Op(),k,4,ship with {Prompt=prompt with {Content=20046}},reply,true));
        No(svc.BlissContact(Op(),k,4,ship with {AL=1},reply,true));
        foreach(var bad in new R.BlissAnswer?[]{null,reply with {Key=other},reply with {Confirmed=null},reply with {Answer=null},
            reply with {Answer=3},reply with {Cancelled=true},reply with {Scene=13},reply with {Stage=3}})
            No(svc.BlissContact(Op(),k,4,ship,bad,true));
        Check(svc.BlissContact(Op(),k,4,ship,reply,true).Entry?.Seq==5,"menu");
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,888);
    var t=new S.Ticket(a,5,263,20048,719);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,5,prompt,true);
    var entry=new P.Entry(t,t,new(683,6854480,2008201,853507,0,1900689),true,true,true,true,719);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",17,true,true,false);
    S.Win victory;
    using(var svc=Open())
    {
        gate=new(k,5,t,null,null);
        Hold(svc.BlissWon(Op(),k,entry,display,result));
        Hold(svc.BlissWon(Op(),k,entry with {Object=entry.Object with {Level=6853918,EObj=2008200}},display,result,true));
        Hold(svc.BlissWon(Op(),k,entry,display with {Seen=null},result,true));
        Hold(svc.BlissWon(Op(),k,entry,display,result with {Won=false},true));
        Hold(svc.BlissWon(Op(),k,entry,display,result with {Reported=t with {Session=a with {Instance=889}}},true));
        Hold(svc.BlissWon(Op(),k,entry,display,result with {Reported=t with {Content=20046}},true));
        var ack=svc.BlissWon(Op(),k,entry,display,result,true);
        Check(ack.Entry?.Seq==6 && ack.Checkpoint!=null,"battle "+ack.Reason);victory=ack.Checkpoint!;wins++;
    }
    var arrival=new S.Arrival(a,6,23,1,5020000,612,1,false,true,0);
    var back=new R.DirectBack(victory,arrival,25,[1466,1467],true);
    var returned=Op();
    using(var svc=Open())
    {
        gate=new(k,6,t,victory,null);
        Hold(svc.BlissBack(Op(),k,back));
        Hold(svc.BlissBack(Op(),k,back with {Arrival=arrival with {Territory=683,Slot=9}},true));
        Hold(svc.BlissBack(Op(),k,back with {Arrival=arrival with {PriorFlag=true}},true));
        Hold(svc.BlissBack(Op(),k,back with {Movies=[1467]},true));
        Hold(svc.BlissBack(Op(),k,back with {MovieEnded=null},true));
        Check(svc.BlissBack(returned,k,back,true).Entry?.Seq==255,"return");
        returns++;
    }
    var proof=new T.Proof(t,255,24,1020592,612,6853915,26,0,true,true,true,true,option);
    var pay=Op();
    using(var svc=Open())
    {
        gate=new(k,255,t,victory,"missing");
        No(svc.GiveBliss(Op(),k,back,"missing",report,proof,true));
        gate=new(k,255,t,victory,returned.Id);
        No(svc.GiveBliss(Op(),k,back,returned.Id,report,proof));
        No(svc.GiveBliss(Op(),k,back,returned.Id,ship.Visit,proof,true));
        No(svc.GiveBliss(Op(),k,back,returned.Id,report with {Cancelled=true},proof,true));
        foreach(var bad in new[]{proof with {Choice=-1},proof with {Choice=4},proof with {Completed=false},
            proof with {RewardAccepted=null},proof with {Dispatched=false},proof with {Npc=1020589},proof with {Scene=25}})
            No(svc.GiveBliss(Op(),k,back,returned.Id,report,bad,true));
        var held=svc.GetInventorySnapshot(Op());
        Check(held.Gil==start && !held.Slots.Any(s=>ids.Contains(s.ItemId)),"premature");
        var ack=svc.GiveBliss(pay,k,back,returned.Id,report,proof,true);
        Check(ack.Cleared && ack.Reward?.Gil==4229,"payment "+ack.Reason);paid++;
    }
    using(var svc=Open())
    {
        Check(svc.GiveBliss(pay,k,back,returned.Id,report,proof,true).Accepted,"payment retry");
        No(svc.GiveBliss(Op(),k,back,returned.Id,report,proof with {Choice=(option+1)%4},true));
        var inv=svc.GetInventorySnapshot(Op());
        var earned=inv.Slots.Where(s=>ids.Contains(s.ItemId)).ToArray();
        Check(inv.Gil-start==4229 && earned.Sum(s=>s.Quantity)==(option==3?3:1) &&
              earned.All(s=>s.ItemId==ids[option] && s.Hq==(option<3)),"reward");
        if(earned.Any(s=>s.Hq))hq++;
        gate=new(next,0,null,null,null);
        No(svc.TakeBliss(Op(),next,post,true));
        No(svc.TakeBliss(Op(),next,post,false,true));
        No(svc.TakeBliss(Op(),next,post with {Visit=post.Visit with {Target=report.Target}},true,true));
        No(svc.TakeBliss(Op(),next,post with {Visit=post.Visit with {Cast=new(1,first.Visit.Cast.Bound,[],[])}},true,true));
        No(svc.TakeBliss(Op(),next,post with {Accepted=false},true,true));
        No(svc.TakeBliss(Op(),next,post with {Visit=post.Visit with {SeqZero=null}},true,true));
        Check(svc.TakeBliss(Op(),next,post,true,true).Entry?.Seq==1,"next");following++;
    }
    pairs.Add(new{answer,option});
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,touched,arrived,wins,returns,hq,pairs,next=68069}));
