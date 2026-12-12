#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0,following=0,paid=0,opened=0,wins=0,returns=0,doors=0,halls=0,islands=0;
Operation Op()=>new($"sky69945-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"changed");denied++;}
int[] ids=[5765,5766,5770,5825];
var prizes=new List<int>();
for(int choice=0;choice<4;choice++)
{
    var k=new R.RouteKey("offline","10",69945,198+choice*3);
    var next=k with {Quest=69946,Attempt=k.Attempt+1};
    var other=k with {Attempt=k.Attempt+2};
    R.RouteLedger? ledger=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"sky69945-{choice}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && ledger?.Key.Quest==q?ledger:null);
        return svc;
    }
    var first=new R.SceneVisit(k,new(1038969,8951431,962,null),new(1,[],[],[]),null,true,true,true,false);
    var take=new R.OpeningVisit(first,null,null,0,true,true,null);
    var doorOp=Op();
    var hallOp=Op();
    var islandOp=Op();
    var pilotOp=Op();
    var door=new R.EwHallDoor(k,10,962,2011936,8929654,854378,1,131403,8929915,true,true,false);
    int[] created=[1036118,1036118,1036119,1026569,1026571,1032779,1036120,1015833,1035457];
    var hall=new R.EwSkyArea(k,doorOp.Id,10,11,1,0,5020000,1,987,1,false,true,true,true,false,2,8951483,created,[]);
    var island=new R.EwSkyArea(k,hallOp.Id,11,12,2,2,5020000,1,957,1,false,true,true,true,false,4,null,[],[2656]);
    R.SceneActor[] six=[new(1038979,8951448,957,12),new(1038980,8951449,957,13),new(1038981,8951450,957,14),
        new(1038982,8951451,957,15),new(1038983,8951452,957,16),new(1038984,8951453,957,17)];
    var meet=first with {Target=new(1038978,8951447,957,11),Cast=new(13,six,[1036118],[])};
    var prompt=new P.Open(13,"LogMessageContentOpen",83,998);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,4,prompt,true);
    var open=new R.EwSkyBrief(meet,0,false,display,islandOp.Id,12);
    R.SceneActor extra=new(1039000,8951519,963,50);
    var report=first with {Target=new(1038992,8951510,963,42),Cast=new(43,[extra],[],[])};
    R.SceneActor[] cast=[new(1038993,8951511,963,0),new(1038994,8951512,963,1),new(1038995,8951513,963,2),
        new(1038996,8951514,963,3),new(1038997,8951515,963,4),new(1038998,8951516,963,5),new(1038999,8951517,963,6)];
    var postVisit=report with {Key=next,Target=report.Target with {Slot=null},SeqZero=0,Cast=new(1,cast,[],[])};
    var post=new R.OpeningVisit(postVisit,0,false,0,true,true,null);
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeEwSky(Op(),k,take,true,true));
        svc.BeforeContactChain(Op(),69944,85);
        start=svc.GetInventorySnapshot(Op()).Gil;
        Check(!svc.GetInventorySnapshot(Op()).Slots.Any(s=>ids.Contains(s.ItemId)),"empty fixture");
        ledger=new(next,0,null,null,null);
        No(svc.TakeEwSky(Op(),next,post,true,true));
        ledger=new(k,0,null,null,null);
        No(svc.TakeEwSky(Op(),k,take,true));
        No(svc.TakeEwSky(Op(),k,take,null,true));
        No(svc.TakeEwSky(Op(),k,take,false,true));
        foreach(var v in new R.OpeningVisit?[]{null,take with {Offered=false},take with {OfferScene=1},
            take with {Accepted=null},take with {Prompt=prompt},take with {Visit=first with {Target=report.Target}},
            take with {Visit=first with {Target=first.Target with {Slot=1}}},take with {Visit=first with {Key=other}},
            take with {Visit=first with {Dispatched=false}},take with {Visit=first with {Cancelled=true}},
            take with {Visit=first with {Cast=new(1,[],[1036118],[])}},take with {Visit=first with {SeqZero=0}}})
            No(svc.TakeEwSky(Op(),k,v,true,true));
        var accepted=svc.TakeEwSky(Op(),k,take,true,true);
        Check(accepted.Entry?.Seq==1,"accept "+accepted.Reason);
        Hold(svc.EwSkyDoor(Op(),k,door,true));
        ledger=new(k,1,null,null,null);
        Hold(svc.EwSkyDoor(Op(),k,door));
        Hold(svc.EwSkyArrived(Op(),k,hall,door,null,true));
        foreach(var d in new R.EwHallDoor?[]{null,door with {Key=other},door with {Serial=0},door with {Zone=987},
            door with {Object=2012228},door with {Level=8929915},door with {Destination=8951483},
            door with {Option=0},door with {Warp=1704131},door with {Handler=854519},door with {InReach=null},
            door with {Confirmed=false},door with {Cancelled=true}})
            Hold(svc.EwSkyDoor(Op(),k,d,true));
        var ack=svc.EwSkyDoor(doorOp,k,door,true);
        Check(ack.Accepted && ack.Entry?.Seq==1 && ack.Checkpoint==null,"door only");doors++;
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==1,"door cannot advance");
    }
    using(var svc=Open())
    {
        Check(svc.EwSkyDoor(doorOp,k,door,true).Entry?.Seq==1,"door retry");
        Hold(svc.EwSkyArrived(Op(),k,hall,door,null));
        Hold(svc.EwSkyArrived(Op(),k,hall,null,null,true));
        Hold(svc.EwSkyArrived(Op(),k,hall with {PriorSerial=9},door with {Serial=9},null,true));
        Hold(svc.EwSkyArrived(Op(),k,island,null,hall,true));
        foreach(var h in new R.EwSkyArea?[]{null,hall with {Key=other},hall with {PriorId="absent"},hall with {PriorSerial=8},
            hall with {Serial=10},hall with {Slot=2},hall with {Source=2011936},hall with {Kind=2},hall with {Zone=962},
            hall with {Zone=957},hall with {PriorFlag=true},hall with {Bit=2},hall with {Arrived=null},
            hall with {Dispatched=false},hall with {Finished=null},hall with {Cancelled=true},hall with {Scene=4},
            hall with {ScenePosition=8929915},hall with {ScenePosition=8951434},hall with {Created=created.Distinct().ToArray()},
            hall with {Created=created[..8]},hall with {Movies=[2656]}})
            Hold(svc.EwSkyArrived(Op(),k,h,door,null,true));
        var ack=svc.EwSkyArrived(hallOp,k,hall,door,null,true);
        Check(ack.Entry?.Seq==2,"hall "+ack.Reason);halls++;
        Hold(svc.EwSkyArrived(Op(),k,hall,door,null,true));
    }
    using(var svc=Open())
    {
        Check(svc.EwSkyArrived(hallOp,k,hall,door,null,true).Entry?.Seq==2,"hall retry");
        ledger=new(k,2,null,null,null);
        Hold(svc.EwSkyArrived(Op(),k,island,null,hall));
        Hold(svc.EwSkyArrived(Op(),k,island,door,null,true));
        Hold(svc.EwSkyArrived(Op(),k,island,null,hall with {PriorId="unknown"},true));
        foreach(var v in new R.EwSkyArea?[]{null,island with {PriorId=doorOp.Id},island with {Serial=11},island with {PriorSerial=10},
            island with {Zone=987},island with {Zone=963},island with {Kind=2},island with {Source=2011936},
            island with {Arrived=false},island with {Cancelled=true},island with {PriorFlag=null},island with {Slot=0},
            island with {Scene=2},island with {Movies=[]},island with {Movies=[2657]},island with {Finished=false}})
            Hold(svc.EwSkyArrived(Op(),k,v,null,hall,true));
        Check(svc.EwSkyArrived(islandOp,k,island,null,hall,true).Entry?.Seq==3,"island");islands++;
        Hold(svc.EwSkyArrived(Op(),k,island,null,hall,true));
    }
    using(var svc=Open())
    {
        Check(svc.EwSkyArrived(islandOp,k,island,null,hall,true).Entry?.Seq==3,"island retry");
        ledger=new(k,3,null,null,null);
        No(svc.EwSkyContact(Op(),k,open,island));
        No(svc.EwSkyContact(Op(),k,open,null,true));
        No(svc.EwSkyContact(Op(),k,open,island with {PriorId=doorOp.Id},true));
        foreach(var v in new R.EwSkyBrief?[]{null,open with {PriorId=hallOp.Id},open with {PriorId="missing"},
            open with {Visit=meet with {Target=meet.Target with {Slot=26}}},open with {Visit=meet with {Target=report.Target}},
            open with {Visit=meet with {Cast=new(13,six,[],[])}},open with {AL=1},open with {Flag=true},
            open with {ArrivalSerial=11},open with {Display=display with {Seen=null}},
            open with {Display=display with {Message=prompt with {Content=84}}},
            open with {Display=display with {Message=prompt with {Image=999}}},
            open with {Display=display with {Message=prompt with {Method="OpenDawnUI"}}}})
            No(svc.EwSkyContact(Op(),k,v,island,true));
        for(int i=0;i<six.Length;i++)
        {
            var bad=six.ToArray();
            bad[i]=bad[i] with {Slot=27+i};
            No(svc.EwSkyContact(Op(),k,open with {Visit=meet with {Cast=new(13,bad,[1036118],[])}},island,true));
        }
        var ack=svc.EwSkyContact(pilotOp,k,open,island,true);
        Check(ack.Entry?.Seq==4,"open "+ack.Reason);opened++;
    }
    var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,97001+choice);
    var t=new S.Ticket(active,4,789,83,970);
    var wrongDuty=t with {Cfc=790,Content=84,Zone=971};
    var entry=new P.Entry(t,t,new(957,8951468,2012228,854519,0,1900789),true,true,true,true,970);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",25,true,true,false);
    var actor=new E.Actor(t,8776,10719,13291);
    var last=new E.Last(actor,actor,true);
    var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,33,i,30200+i,true)).ToArray();
    var evidence=new E.Evidence(marks,last,result);
    S.Win victory;
    var won=Op();
    using(var svc=Open())
    {
        Check(svc.EwSkyContact(pilotOp,k,open,island,true).Entry?.Seq==4,"pilot retry");
        ledger=new(k,4,t,null,null);
        Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,entry,evidence));
        Hold(svc.EwSkyWon(Op(),k,open,"missing",entry,evidence,true));
        Hold(svc.EwSkyWon(Op(),k,open with {PriorId="other"},pilotOp.Id,entry,evidence,true));
        foreach(var e in new P.Entry?[]{null,entry with {Object=entry.Object with {ArraySlot=1,Guide=721668}},
            entry with {Object=entry.Object with {Guide=721668}},entry with {Object=entry.Object with {Level=8951447}},
            entry with {Object=entry.Object with {Zone=962}},entry with {Object=entry.Object with {EObj=1038978}},
            entry with {ActualZone=957},entry with {Entered=wrongDuty},entry with {Selected=false},entry with {Accepted=null},
            entry with {InReach=false},entry with {Interacted=null}})
            Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,e,evidence,true));
        foreach(var r in new S.Result[]{result with {Won=null},result with {Won=false},result with {Dispatched=null},
            result with {PriorFlag=true},result with {Family="OpenDawnUI"},result with {Listener=40},
            result with {Reported=wrongDuty},result with {Reported=t with {Session=active with {Instance=97012}}},
            result with {Entered=t with {Session=active with {Attempt=other.Attempt}}}})
            Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,entry,evidence with {Verdict=r},true));
        foreach(var ev in new E.Evidence?[]{null,evidence with {Last=last with {DeathConfirmed=null}},
            evidence with {Last=last with {Defeated=actor with {RuntimeId=8777}}},
            evidence with {Last=last with {Appeared=actor with {NameId=10718}}},
            evidence with {Last=last with {Defeated=actor with {BaseId=13289}}},
            evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()}})
            Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,entry,ev,true));
        foreach(var wrong in new[]{actor with {RuntimeId=0},actor with {NameId=10718,BaseId=13289},
                                    actor with {Ticket=wrongDuty},actor with {NameId=13291,BaseId=10719}})
            Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,entry,evidence with {Last=new(wrong,wrong,true)},true));
        for(int i=0;i<6;i++)
        {
            var copy=marks.ToArray();
            copy[i]=copy[i] with {Completed=false};
            Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,entry,evidence with {Marks=copy},true));
            copy[i]=marks[i] with {Text=30206};
            Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,entry,evidence with {Marks=copy},true));
        }
        var ack=svc.EwSkyWon(won,k,open,pilotOp.Id,entry,evidence,true);
        Check(ack.Entry?.Seq==5 && ack.Checkpoint!=null,"victory "+ack.Reason);wins++;victory=ack.Checkpoint!;
        Hold(svc.EwSkyWon(Op(),k,open,pilotOp.Id,entry,evidence,true));
    }
    var arrival=new S.Arrival(active,5,40,1,5020000,963,1,false,true,null);
    var back=new R.DirectBack(victory,arrival,41,[2657],true);
    var returned=Op();
    using(var svc=Open())
    {
        Check(svc.EwSkyWon(won,k,open,pilotOp.Id,entry,evidence,true).Checkpoint==victory,"win retry");
        var fake=victory with {ReceiptId="absent"};
        ledger=new(k,5,t,fake,null);
        Hold(svc.EwSkyBack(Op(),k,back with {Victory=fake},true));
        ledger=new(k,5,t,victory,null);
        Hold(svc.EwSkyBack(Op(),k,back));
        foreach(var v in new R.DirectBack?[]{null,back with {BeforeScene=42},back with {Movies=[2656]},
            back with {Movies=[]},back with {MovieEnded=null},back with {Arrival=arrival with {Kind=2}},
            back with {Arrival=arrival with {Source=5010000}},back with {Arrival=arrival with {Territory=970}},
            back with {Arrival=arrival with {Territory=957}},back with {Arrival=arrival with {Slot=41}},
            back with {BeforeScene=42,Arrival=arrival with {Source=1039684,Slot=41,Territory=957}},
            back with {Arrival=arrival with {Dispatched=false}},back with {Arrival=arrival with {Bit=2}},
            back with {Arrival=arrival with {PriorFlag=true}},back with {Arrival=arrival with {Stage=2}},
            back with {Arrival=arrival with {Session=active with {Instance=1}}}})
            Hold(svc.EwSkyBack(Op(),k,v,true));
        var ack=svc.EwSkyBack(returned,k,back,true);
        Check(ack.Entry?.Seq==255,"return "+ack.Reason);returns++;
        Hold(svc.EwSkyBack(Op(),k,back,true));
    }
    var proof=new T.Proof(t,255,42,1038992,963,8951510,43,null,true,true,true,true,choice);
    var pay=Op();
    using(var svc=Open())
    {
        Check(svc.EwSkyBack(returned,k,back,true).Entry?.Seq==255,"return retry");
        ledger=new(k,255,t,victory,"absent");
        No(svc.GiveEwSky(Op(),k,back,"absent",report,proof,true));
        ledger=new(k,255,t,victory,returned.Id);
        No(svc.GiveEwSky(Op(),k,back,returned.Id,report,proof));
        foreach(var bad in new T.Proof?[]{null,proof with {Choice=-1},proof with {Choice=4},proof with {Npc=1038978},
            proof with {Slot=41},proof with {Slot=11},proof with {Last=wrongDuty},proof with {Scene=42},
            proof with {ReachedReport=false},proof with {RewardAccepted=null},proof with {Completed=false},proof with {Dispatched=false}})
            No(svc.GiveEwSky(Op(),k,back,returned.Id,report,bad,true));
        foreach(var v in new R.SceneVisit?[]{null,postVisit,report with {Target=postVisit.Target},report with {Key=other},
            report with {Cast=new(43,[],[],[])},report with {Cast=new(43,[extra with {Slot=49}],[],[])},
            report with {Target=meet.Target},report with {Cancelled=true}})
            No(svc.GiveEwSky(Op(),k,back,returned.Id,v,proof,true));
        Check(!svc.GetQuestSnapshot(Op()).Completed.Contains(69945),"premature credit");
        var ack=svc.GiveEwSky(pay,k,back,returned.Id,report,proof,true);
        Check(ack.Cleared && ack.Reward is {Gil:3000,Items.Count:1},"payment "+ack.Reason);paid++;
    }
    using(var svc=Open())
    {
        Check(svc.GiveEwSky(pay,k,back,returned.Id,report,proof,true).Accepted,"reward retry");
        No(svc.GiveEwSky(Op(),k,back,returned.Id,report,proof,true));
        No(svc.GiveEwSky(Op(),k,back,returned.Id,report,proof with {Choice=(choice+1)%4},true));
        var inv=svc.GetInventorySnapshot(Op());
        var earned=inv.Slots.Where(s=>ids.Contains(s.ItemId)).ToArray();
        Check(inv.Gil-start==3000 && earned.Sum(s=>s.Quantity)==(choice==3?1:2) &&
              earned.All(s=>s.ItemId==ids[choice] && !s.Hq),"one reward only");
        prizes.Add(ids[choice]);
        var snapshot=svc.GetQuestSnapshot(Op());
        Check(snapshot.Completed.Contains(69945) && snapshot.Active.Count==0,"no auto-accept");
        ledger=new(next,0,null,null,null);
        No(svc.TakeEwSky(Op(),next,post,true));
        No(svc.TakeEwSky(Op(),next,post,null,true));
        No(svc.TakeEwSky(Op(),next,post with {Flag=true},true,true));
        No(svc.TakeEwSky(Op(),next,post with {AL=1},true,true));
        No(svc.TakeEwSky(Op(),next,post with {Accepted=null},true,true));
        foreach(var bad in new R.SceneVisit[]{postVisit with {SeqZero=null},postVisit with {SeqZero=1},
            postVisit with {Target=report.Target},postVisit with {Target=meet.Target},
            postVisit with {Cast=new(1,cast.Reverse().ToArray(),[],[])},
            postVisit with {Cast=new(1,cast[..6],[],[])},postVisit with {Cast=new(1,[..cast,extra],[],[])},
            postVisit with {Cancelled=true}})
            No(svc.TakeEwSky(Op(),next,post with {Visit=bad},true,true));
        var ack=svc.TakeEwSky(Op(),next,post,true,true);
        Check(ack.Entry is {Quest:69946,Seq:1},"next "+ack.Reason);following++;
        No(svc.TakeEwSky(Op(),next,post,true,true));
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,doors,halls,islands,opened,wins,returns,prizes,next=69946}));
