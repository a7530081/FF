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
int serial=0,checks=0,denied=0,paid=0,following=0,secondPaid=0,wins=0,returned=0;
Operation Op()=>new($"wall67890-{++serial}","offline","10");
void Check(bool ok,string label){if(!ok)throw new InvalidDataException(label);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null && ack.Entry==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null && ack.Checkpoint==null,"wrong duty");denied++;}
var k=new R.RouteKey("offline","10",67890,81);
var next=k with {Quest=67891,Attempt=82};
var old=k with {Attempt=80};
R.WalkVisit EventAt(R.SceneActor a,int scene,R.SceneActor[] bound,int[] created,bool gate=true,P.Open? prompt=null)=>
    new(new(k,a,new(scene,bound,created,[]),0,true,true,true,false),[],[],gate?0:null,gate?false:null,null,null,null,prompt);
var offer=new R.WalkOffer(EventAt(new(1018020,6449998,156,null),1,[new(1018021,6449999,156,0)],[]),0,true,true,true);
var stones=EventAt(new(5020000,6487638,351,1),3,[],
    [1016758,1015833,1015842,1017687,1011896,1011887,1008178,1008179,1017687],false);
var area=new R.StonesArrival(k,1,1,1,5020000,351,1,false,true,true,0);
var prompt=new P.Open(22,"LogMessageContentOpen",48,470);
R.WalkVisit[] contacts=[
    EventAt(new(1018022,6472078,351,2),4,[],[]),
    EventAt(new(1018023,6471088,152,9),11,[],[1008179,1008178,1015842,1011896,1017687,1017687]),
    EventAt(new(1018024,6471041,152,16),18,[],[1011887]),
    EventAt(new(1018025,6487403,152,18),21,[new(1018010,6495212,152,20)],[],true,prompt)
];
var report=EventAt(new(1018026,6471034,152,26),29,[],[1015842,1011895,1011278,1011887,1011896],false);
var post=new R.OpeningVisit(new(next,new(1018029,6471038,152,null),new(1,[],[],[]),0,true,true,true,false),
    0,false,0,true,true,null);
var finish=new R.PupilReport(new(next,new(1018033,6472113,351,5),
    new(7,[],[1011887,1008180,1011889,1015833,1012189],[]),0,true,true,true,false),255,true,true,true,-1);

var answers=new List<int>();
for(int option=0;option<2;option++)
{
    R.RouteLedger? host=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"wall67890-case-{option}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,u,id)=>o==k.Owner && u==k.Actor && host?.Key.Quest==id?host:null);
        return svc;
    }
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeWall(Op(),k,offer,true));
        svc.BeforeContactChain(Op(),67889,60);
        start=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.TakeWall(Op(),k,offer));
        No(svc.TakeWall(Op(),k,offer with {Accepted=false},true));
        No(svc.TakeWall(Op(),k,offer with {Eligible=null},true));
        No(svc.TakeWall(Op(),k,offer with {Event=offer.Event with {Flag=true}},true));
        var v=offer.Event.Visit;
        foreach(var bad in new[]{v with {Target=v.Target with {Slot=0}},v with {Dispatched=null},
             v with {Cast=v.Cast with {Bound=[]}},v with {Key=old}})
            No(svc.TakeWall(Op(),k,offer with {Event=offer.Event with {Visit=bad}},true));
        Check(svc.TakeWall(Op(),k,offer,true).Entry?.Seq==1,"take");
        host=new(next,0,null,null,null);
        No(svc.TakePupil(Op(),next,post,true,true));
    }
    using(var svc=Open())
    {
        host=new(k,1,null,null,null);
        No(svc.EnterStones(Op(),k,stones,area));
        No(svc.WallTalk(Op(),k,1,stones,null,true));
        foreach(var bad in new R.StonesArrival?[]{null,area with {Key=old},area with {Stage=7},area with {Slot=24},
                area with {Kind=2},area with {Source=2002881},area with {Area=156},area with {Bit=2},
                area with {PriorFlag=true},area with {PlayerArrived=null},area with {PlayerArrived=false},
                area with {Dispatched=null},area with {SeqZero=1}})
            No(svc.EnterStones(Op(),k,stones,bad,true));
        var v=stones.Visit;
        foreach(var other in new[]{4498853,4498659,6487636,6572669})
            No(svc.EnterStones(Op(),k,stones with {Visit=v with {Target=v.Target with {Level=other}}},area,true));
        foreach(var bad in new[]{v with {Arrived=false},v with {Cast=v.Cast with {Created=v.Cast.Created.Distinct().ToArray()}},
                v with {Cancelled=true},v with {Dispatched=false},v with {Finished=null}})
            No(svc.EnterStones(Op(),k,stones with {Visit=bad},area,true));
        var first=Op();
        var ack=svc.EnterStones(first,k,stones,area,true);
        Check(ack.Entry?.Seq==2,"arrival "+ack.Reason);
        Check(svc.EnterStones(first,k,stones,area,true).Accepted,"retry arrival");
        No(svc.EnterStones(Op(),k,stones,area,true));
    }
    for(int stage=2;stage<=5;stage++)
    {
        using var svc=Open();
        host=new(k,stage,null,null,null);
        var e=contacts[stage-2];
        var v=e.Visit;
        R.SceneVisit? later=stage switch {
            4=>v with {Cast=new(19,[],[],[1300,1301])},
            5=>v with {Cast=new(22,[],[],[])},_=>null};
        No(svc.WallTalk(Op(),k,stage,e,later));
        No(svc.WallTalk(Op(),k,stage,e with {Flag=true},later,true));
        No(svc.WallTalk(Op(),k,stage,e with {AL=1},later,true));
        foreach(var bad in new[]{v with {Key=old},v with {Dispatched=null},v with {Arrived=false},
            v with {Target=contacts[(stage-1)%4].Visit.Target},v with {Target=v.Target with {Slot=null}},
            v with {Cast=v.Cast with {Scene=3}},v with {Cast=v.Cast with {Created=[1011889]}},v with {Finished=false}})
            No(svc.WallTalk(Op(),k,stage,e with {Visit=bad},later,true));
        if(later!=null)
        {
            No(svc.WallTalk(Op(),k,stage,e,null,true));
            No(svc.WallTalk(Op(),k,stage,e,later with {Finished=false},true));
            No(svc.WallTalk(Op(),k,stage,e,later with {Key=old},true));
            No(svc.WallTalk(Op(),k,stage,e,later with {Cast=later.Cast with {Movies=[1301,1300]}},true));
        }
        else No(svc.WallTalk(Op(),k,stage,e,v,true));
        if(stage==5)
        {
            No(svc.WallTalk(Op(),k,stage,e with {Prompt=prompt with {Image=0}},later,true));
            No(svc.WallTalk(Op(),k,stage,e with {Visit=v with {Cast=v.Cast with {Bound=[]}}},later,true));
        }
        var req=Op();
        var ack=svc.WallTalk(req,k,stage,e,later,true);
        Check(ack.Entry?.Seq==stage+1,"contact "+stage+" "+ack.Reason);
        Check(svc.WallTalk(req,k,stage,e,later,true).Accepted,"retry contact");
        No(svc.WallTalk(Op(),k,stage,e,later,true));
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,451+option);
    var t=new S.Ticket(a,6,219,48,1114);
    var otherTicket=t with {Session=a with {Instance=999}};
    var entry=new P.Entry(t,t,new(152,6487393,2007503,853348,0,1900675),true,true,true,true,1114);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,6,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",21,true,true,false);
    S.Win win;
    using(var svc=Open())
    {
        host=new(k,6,t,null,null);
        Hold(svc.WallWon(Op(),k,entry,display,verdict));
        Hold(svc.WallWon(Op(),k,entry with {Object=entry.Object with {ArraySlot=1}},display,verdict,true));
        Hold(svc.WallWon(Op(),k,entry with {Entered=otherTicket},display,verdict,true));
        Hold(svc.WallWon(Op(),k,entry with {ActualZone=152},display,verdict,true));
        Hold(svc.WallWon(Op(),k,entry,display with {Message=prompt with {Content=219}},verdict,true));
        Hold(svc.WallWon(Op(),k,entry,display with {Seen=false},verdict,true));
        Hold(svc.WallWon(Op(),k,entry,display,verdict with {Won=null},true));
        Hold(svc.WallWon(Op(),k,entry,display,verdict with {Reported=otherTicket},true));
        var ack=svc.WallWon(Op(),k,entry,display,verdict,true);
        Check(ack.Entry?.Seq==7 && ack.Checkpoint!=null,"win "+ack.Reason);
        win=ack.Checkpoint!;wins++;
    }
    var actual=new S.Arrival(a,7,24,1,5020000,152,1,false,true,0);
    var b=new R.DirectBack(win,actual,27,[1302,1303,1304],true);
    var voice=new R.WallVoice(t,27,1304,"03500/Q4",option,true,true,false);
    var leave=Op();
    var proof=new T.Proof(t,255,26,1018026,152,6471034,29,0,true,true,true,true,-1);
    using(var svc=Open())
    {
        host=new(k,7,t,win,null);
        No(svc.PayWall(Op(),k,b,voice,leave.Id,report,proof,true));
        Hold(svc.WallBack(Op(),k,b,voice));
        foreach(var bad in new[]{actual with {Territory=351},actual with {Kind=2},actual with {Slot=1},
                 actual with {PriorFlag=true},actual with {Dispatched=false},actual with {Session=otherTicket.Session}})
            Hold(svc.WallBack(Op(),k,b with {Arrival=bad},voice,true));
        Hold(svc.WallBack(Op(),k,b with {Movies=[1302,1304,1303]},voice,true));
        Hold(svc.WallBack(Op(),k,b with {MovieEnded=false},voice,true));
        foreach(var bad in new R.WallVoice?[]{null,voice with {Scene=19},voice with {Movie=1303},
                voice with {Menu="03500/Q3"},voice with {Option=null},voice with {Option=-1},voice with {Option=2},
                voice with {Answered=false},voice with {Cancelled=true},voice with {BranchCompleted=null},
                voice with {BranchCompleted=false},voice with {Ticket=otherTicket}})
            Hold(svc.WallBack(Op(),k,b,bad,true));
        var fake=win with {ReceiptId="wall67890-absent"};
        host=new(k,7,t,fake,null);
        Hold(svc.WallBack(Op(),k,b with {Victory=fake},voice,true));
        host=new(k,7,t,win,null);
        var ack=svc.WallBack(leave,k,b,voice,true);
        Check(ack.Entry?.Seq==255,"return "+ack.Reason);returned++;answers.Add(option);
    }
    var claim=Op();
    using(var svc=Open())
    {
        Check(svc.WallBack(leave,k,b,voice,true).Accepted,"retry return");
        host=new(k,255,t,win,leave.Id);
        No(svc.PayWall(Op(),k,b,voice,leave.Id,report,proof));
        No(svc.PayWall(Op(),k,b,voice,win.ReceiptId,report,proof,true));
        No(svc.PayWall(Op(),k,b,voice with {Option=1-option},leave.Id,report,proof,true));
        No(svc.PayWall(Op(),k,b,voice,leave.Id,report,proof with {Choice=option},true));
        No(svc.PayWall(Op(),k,b,voice,leave.Id,report,proof with {RewardAccepted=false},true));
        No(svc.PayWall(Op(),k,b,voice,leave.Id,report,proof with {Completed=null},true));
        No(svc.PayWall(Op(),k,b,voice,leave.Id,report with {Visit=post.Visit},proof,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==start,"early credit");
        var ack=svc.PayWall(claim,k,b,voice,leave.Id,report,proof,true);
        Check(ack.Cleared && ack.Reward?.Gil==5000,"reward "+ack.Reason);paid++;
    }
    void Balance(R svc,bool both)
    {
        var inv=svc.GetInventorySnapshot(Op());
        Check(inv.Gil-start==(both?5848:5000),"gil");
        foreach(int id in new[]{17635,17631})
        {
            var slots=inv.Slots.Where(s=>s.ItemId==id);
            Check(slots.Sum(s=>s.Quantity)==(both || id==17635?1:0) && slots.All(s=>!s.Hq),"quantity and quality");
        }
    }
    using(var svc=Open())
    {
        Check(svc.PayWall(claim,k,b,voice,leave.Id,report,proof,true).Accepted,"retry pay");
        No(svc.PayWall(Op(),k,b,voice,leave.Id,report,proof,true));
        Balance(svc,false);
        host=new(next,0,null,null,null);
        No(svc.TakePupil(Op(),next,post,true));
        No(svc.TakePupil(Op(),next,post,null,true));
        No(svc.TakePupil(Op(),next,post with {Accepted=false},true,true));
        No(svc.TakePupil(Op(),next,post with {AL=1},true,true));
        No(svc.TakePupil(Op(),next,post with {Flag=true},true,true));
        No(svc.TakePupil(Op(),next,post with {Visit=report.Visit},true,true));
        var ack=svc.TakePupil(Op(),next,post,true,true);
        Check(ack.Entry is {Quest:67891,Seq:255} && ack.Reward==null,"take 255 "+ack.Reason);following++;
        No(svc.PayPupil(Op(),next,finish,true));
    }
    var last=Op();
    using(var svc=Open())
    {
        host=new(next,255,null,null,null);
        No(svc.PayPupil(Op(),next,finish));
        var v=finish.Visit;
        foreach(var bad in new[]{finish with {Completed=null},finish with {RewardAccepted=false},
                finish with {PlayerInStones=false},finish with {Choice=option},finish with {Stage=1},
                finish with {Visit=report.Visit},finish with {Visit=v with {Cancelled=true}},
                finish with {Visit=v with {Target=v.Target with {Area=156}}},
                finish with {Visit=v with {Target=v.Target with {Level=4498659}}},
                finish with {Visit=v with {Cast=v.Cast with {Created=v.Cast.Created[..4]}}}})
            No(svc.PayPupil(Op(),next,bad,true));
        Balance(svc,false);
        var ack=svc.PayPupil(last,next,finish,true);
        Check(ack.Cleared && ack.Reward?.Gil==848,"pupil reward "+ack.Reason);secondPaid++;
    }
    using(var svc=Open())
    {
        Check(svc.PayPupil(last,next,finish,true).Accepted,"retry final");
        No(svc.PayPupil(Op(),next,finish,true));
        Balance(svc,true);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,secondPaid,wins,returned,answers}));
