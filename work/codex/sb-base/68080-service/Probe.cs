#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using T=Reimagined.Runs.DutyTurnIn;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int serial=0,checks=0,denied=0,paid=0,following=0,secondPaid=0,wins=0,returned=0,groups=0,hq=0,secondHq=0;
Operation Op()=>new($"fort68080-{++serial}","offline","10");
void Check(bool ok,string label){if(!ok)throw new InvalidDataException(label);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null && ack.Entry==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null && ack.Checkpoint==null,"wrong duty");denied++;}
var k=new R.RouteKey("offline","10",68080,81);
var next=k with {Quest=68081,Attempt=82};
var old=k with {Attempt=80};
R.SceneVisit Visit(R.RouteKey key,R.SceneActor target,int scene,R.SceneActor[] cast,int[] created)=>
    new(key,target,new(scene,cast,created,[]),0,true,true,true,false);
var take=new R.OpeningVisit(Visit(k,new(1023606,6992968,620,null),1,
    [new(1020437,6905897,620,2),new(1023607,6992969,620,5),new(1022346,6905400,620,6)],[]),0,false,0,true,true,null);
var after=new R.OpeningVisit(Visit(next,new(1020648,6858976,620,null),1,
    [new(1020647,6858974,620,0),new(1020650,6858978,620,1)],[]),0,false,0,true,true,null);
R.SceneActor[] objects=[new(2009011,7021926,620,7),new(2009012,7021927,620,15),new(2009013,7021928,620,28)];
R.FortTarget[] targets=[new(7553,7021931,8,853695,1),new(7554,7021932,9,853605,1),
    new(8045,7021933,16,853701,2),new(8033,7021934,17,853702,1),
    new(8040,7021935,29,853705,1),new(7568,7021936,30,853620,0)];
var prompt=new P.Open(48,"LogMessageContentOpen",55,495);
var talk=new R.WalkVisit(Visit(k,new(1020646,6858973,620,23),31,[],[]),[],[],0,false,null,null,null,null);
var scout=new R.WalkVisit(Visit(k,new(2008212,6865502,620,36),48,[],[1011887,1011887,1019541,1021989]),
    [],[],0,false,null,null,null,prompt);
var report=Visit(k,new(1020647,6858974,620,46),57,[],[]);
var last=Visit(next,new(1020656,6859093,620,4),6,[],[]);
int[] firstIds=[18676,18682,18688,18700,5633],lastIds=[18694,18706,18712,5668];
var paths=new List<object>();
foreach(int stage in new[]{1,2,4})
    Check(book.Find(68080)!.Step(stage) is {Qty:0,TodoCounter:null,Kills.Count:0},"projected loader");
for(int pick=0;pick<5;pick++)
for(int final=0;final<4;final++)
{
    int order=(4*pick+final)%8;
    R.RouteLedger? host=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"fort68080-case-{pick}-{final}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,u,id)=>o==k.Owner && u==k.Actor && host?.Key.Quest==id?host:null);
        return svc;
    }
    long start;
    void Accept(R svc,R.RouteKey key,R.OpeningVisit offer,int expected)
    {
        No(svc.TakeFort(Op(),key,offer,true));
        No(svc.TakeFort(Op(),key,offer,null,true));
        No(svc.TakeFort(Op(),key,offer with {Offered=false},true,true));
        No(svc.TakeFort(Op(),key,offer with {Flag=true},true,true));
        No(svc.TakeFort(Op(),key,offer with {AL=1},true,true));
        var v=offer.Visit;
        foreach(var bad in new[]{v with {Arrived=false},v with {Key=old},v with {Dispatched=false},
                v with {Target=v.Target with {Slot=0}},v with {Cast=v.Cast with {Bound=v.Cast.Bound[..^1]}}})
            No(svc.TakeFort(Op(),key,offer with {Visit=bad},true,true));
        var ack=svc.TakeFort(Op(),key,offer,true,true);
        Check(ack.Entry?.Quest==key.Quest && ack.Entry.Seq==expected && ack.Reward==null,"accept "+ack.Reason);
    }
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeFort(Op(),k,take,true,true));
        svc.BeforeContactChain(Op(),68079,69);
        start=svc.GetInventorySnapshot(Op()).Gil;
        Accept(svc,k,take,1);
        host=new(next,0,null,null,null);
        No(svc.TakeFort(Op(),next,after,true,true));
    }
    for(int stage=1;stage<=5;stage++)
    {
        using var svc=Open();
        host=new(k,stage,null,null,null);
        var op=Op();
        if(stage==3 || stage==5)
        {
            var e=stage==3?talk:scout;
            var v=e.Visit;
            bool? interact=stage==3?null:true;
            No(svc.FortContact(Op(),k,stage,e,interact));
            No(svc.FortContact(Op(),k,stage,e,false,true));
            No(svc.FortContact(Op(),k,stage,e with {AL=1},interact,true));
            No(svc.FortContact(Op(),k,stage,e with {Flag=true},interact,true));
            foreach(var bad in new[]{v with {Key=old},v with {Dispatched=null},v with {Finished=false},
                    v with {Target=v.Target with {Slot=31}},v with {Cancelled=true},v with {Arrived=false}})
                No(svc.FortContact(Op(),k,stage,e with {Visit=bad},interact,true));
            if(stage==5)
            {
                No(svc.FortContact(Op(),k,stage,e with {Prompt=prompt with {Content=242}},interact,true));
                No(svc.FortContact(Op(),k,stage,e with {Visit=v with {Cast=v.Cast with {Created=v.Cast.Created[1..]}}},interact,true));
            }
            var step=svc.FortContact(op,k,stage,e,interact,true);
            Check(step.Entry?.Seq==stage+1,"talk "+stage+" "+step.Reason);
            Check(svc.FortContact(op,k,stage,e,interact,true).Accepted,"contact retry");
            No(svc.FortContact(Op(),k,stage,e,interact,true));
            continue;
        }
        int i=stage==4?2:stage-1, flip=(order>>i)&1;
        var trigger=new R.FortTrigger(k,stage,objects[i],1000+i,0,true,true,true,false,true);
        R.FortCredit Member(int j)=>new(k,stage,trigger.Serial,620,targets[i*2+(j^flip)],
            100+stage*10+j,1001+stage*10+j,j,true,true,true,true);
        var a=Member(0);
        var b=Member(1);
        var pair=new R.FortPair(trigger,[a,b],2,true);
        No(svc.FortGroupCleared(Op(),k,stage,pair));
        No(svc.FortGroupCleared(Op(),k,stage,pair with {Credits=[a]},true));
        No(svc.FortGroupCleared(Op(),k,stage,pair with {Credits=[a,b,b]},true));
        No(svc.FortGroupCleared(Op(),k,stage,pair with {ALAfter=1},true));
        No(svc.FortGroupCleared(Op(),k,stage,pair with {TodoConfirmed=null},true));
        foreach(var wrong in new[]{trigger with {PriorFlag=true},trigger with {Activated=false},
                trigger with {Dispatched=null},trigger with {Interacted=false},trigger with {InReach=false},
                trigger with {Object=objects[(i+1)%3]},trigger with {Key=old}})
            No(svc.FortGroupCleared(Op(),k,stage,pair with {Trigger=wrong},true));
        foreach(var wrong in new[]{b with {Key=old},b with {Stage=3},b with {Trigger=0},b with {Area=1145},
                b with {Owned=null},b with {Spawned=false},b with {Credited=false},b with {Defeated=null},
                b with {ALBefore=2},b with {Target=a.Target},b with {Target=targets[(2*i+2)%6]},
                b with {Target=b.Target with {Level=a.Target.Level}},b with {Target=b.Target with {Index=3}},
                b with {RuntimeId=a.RuntimeId},b with {DeathId=a.DeathId}})
            No(svc.FortGroupCleared(Op(),k,stage,pair with {Credits=[a,wrong]},true));
        var ack=svc.FortGroupCleared(op,k,stage,pair,true);
        Check(ack.Entry?.Seq==stage+1,"pair "+stage+" "+ack.Reason);groups++;
        Check(svc.FortGroupCleared(op,k,stage,pair,true).Accepted,"pair retry");
        No(svc.FortGroupCleared(Op(),k,stage,pair,true));
    }
    var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,500+pick*4+final);
    var ticket=new S.Ticket(active,6,242,55,1145);
    var entry=new P.Entry(ticket,ticket,new(620,6865505,2008215,853508,0,1900690),true,true,true,true,1145);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,6,prompt,true);
    var verdict=new S.Result(ticket,ticket,ticket,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",42,true,true,false);
    S.Win win;
    using(var svc=Open())
    {
        host=new(k,6,ticket,null,null);
        Hold(svc.FortWon(Op(),k,entry,display,verdict));
        Hold(svc.FortWon(Op(),k,entry with {Object=entry.Object with {EObj=2008212}},display,verdict,true));
        Hold(svc.FortWon(Op(),k,entry,display with {Seen=false},verdict,true));
        Hold(svc.FortWon(Op(),k,entry,display,verdict with {Reported=ticket with {Session=active with {Instance=9}}},true));
        Hold(svc.FortWon(Op(),k,entry,display,verdict with {Won=false},true));
        var ack=svc.FortWon(Op(),k,entry,display,verdict,true);
        Check(ack.Entry?.Seq==7 && ack.Checkpoint!=null,"win "+ack.Reason);win=ack.Checkpoint!;wins++;
    }
    var arrival=new S.Arrival(active,7,45,1,5020000,620,1,false,true,0);
    var back=new R.DirectBack(win,arrival,56,[1475,1476],true);
    var proof=new T.Proof(ticket,255,46,1020647,620,6858974,57,0,true,true,true,true,pick);
    var leave=Op();
    using(var svc=Open())
    {
        host=new(k,7,ticket,win,null);
        No(svc.FortPay(Op(),k,back,leave.Id,report,proof,true));
        Hold(svc.FortBack(Op(),k,back));
        foreach(var bad in new[]{arrival with {Kind=2},arrival with {PriorFlag=true},arrival with {Territory=1145},
                arrival with {Dispatched=false},arrival with {Slot=42}})
            Hold(svc.FortBack(Op(),k,back with {Arrival=bad},true));
        Hold(svc.FortBack(Op(),k,back with {Movies=[1476,1475]},true));
        Hold(svc.FortBack(Op(),k,back with {MovieEnded=false},true));
        Check(svc.FortBack(leave,k,back,true).Entry?.Seq==255,"return");returned++;
    }
    void CheckBag(R svc,bool both)
    {
        var inv=svc.GetInventorySnapshot(Op());
        Check(inv.Gil-start==(both?4666:4101),"gil");
        foreach(var set in new[]{firstIds,lastIds})
        {
            bool first=set==firstIds;
            int selected=first?pick:final;
            var slots=inv.Slots.Where(s=>set.Contains(s.ItemId));
            Check(slots.Sum(s=>s.Quantity)==(!first && !both?0:selected==set.Length-1?3:1) &&
                slots.All(s=>s.ItemId==set[selected] && s.Hq==(selected!=set.Length-1)),"item");
        }
    }
    var claim=Op();
    using(var svc=Open())
    {
        Check(svc.FortBack(leave,k,back,true).Accepted,"retry return");
        host=new(k,255,ticket,win,leave.Id);
        No(svc.FortPay(Op(),k,back,leave.Id,report,proof));
        No(svc.FortPay(Op(),k,back,win.ReceiptId,report,proof,true));
        No(svc.FortPay(Op(),k,back,leave.Id,after.Visit,proof,true));
        foreach(var bad in new[]{proof with {Choice=5},proof with {Choice=-1},
                proof with {RewardAccepted=false},proof with {Completed=null}})
            No(svc.FortPay(Op(),k,back,leave.Id,report,bad,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==start,"early credit");
        var ack=svc.FortPay(claim,k,back,leave.Id,report,proof,true);
        Check(ack.Cleared && ack.Reward?.Gil==4101,"first pay "+ack.Reason);paid++;
    }
    var result=new R.PlanReport(last,255,true,true,final);
    using(var svc=Open())
    {
        Check(svc.FortPay(claim,k,back,leave.Id,report,proof,true).Accepted,"retry pay");
        No(svc.FortPay(Op(),k,back,leave.Id,report,proof with {Choice=(pick+1)%5},true));
        CheckBag(svc,false);if(pick<4)hq++;
        host=new(next,0,null,null,null);
        Accept(svc,next,after,255);following++;
        No(svc.AfterFortPay(Op(),next,result,true));
    }
    var pay=Op();
    using(var svc=Open())
    {
        host=new(next,255,null,null,null);
        No(svc.AfterFortPay(Op(),next,result));
        foreach(var bad in new[]{result with {Completed=null},result with {RewardAccepted=false},
                result with {Choice=-1},result with {Choice=4},result with {Stage=1},result with {Visit=after.Visit},
                result with {Visit=last with {Target=after.Visit.Target}},result with {Visit=last with {Arrived=false}},
                result with {Visit=last with {Dispatched=null}},result with {Visit=last with {Key=old}}})
            No(svc.AfterFortPay(Op(),next,bad,true));
        CheckBag(svc,false);
        var ack=svc.AfterFortPay(pay,next,result,true);
        Check(ack.Cleared && ack.Reward?.Gil==565,"second pay "+ack.Reason);secondPaid++;
    }
    using(var svc=Open())
    {
        Check(svc.AfterFortPay(pay,next,result,true).Accepted,"retry second");
        No(svc.AfterFortPay(Op(),next,result with {Choice=(final+1)%4},true));
        CheckBag(svc,true);if(final<3)secondHq++;
    }
    paths.Add(new{pick,final,order});
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,secondPaid,groups,wins,returned,hq,secondHq,paths}));
