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
int n=0,denied=0,checks=0,following=0,paid=0,opened=0,wins=0,returns=0;
Operation Op()=>new($"redmoon70278-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome ack){Check(!ack.Accepted && ack.Reward==null,"unearned");denied++;}
void Hold(S.Ack ack){Check(!ack.Accepted && ack.Entry==null,"changed");denied++;}
int[] ids=[33918,33919,33920];
var prizes=new List<int>();
for(int choice=0;choice<3;choice++)
{
    var k=new R.RouteKey("offline","10",70278,278+choice*3);
    var next=k with {Quest=70279,Attempt=k.Attempt+1};
    var other=k with {Attempt=k.Attempt+2};
    R.RouteLedger? ledger=new(k,0,null,null,null);
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"redmoon70278-{choice}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && ledger?.Key.Quest==q?ledger:null);
        return svc;
    }
    var first=new R.SceneVisit(k,new(1045482,9906225,1162,null),new(1,[],[],[]),0,true,true,true,false);
    var take=new R.OpeningVisit(first,0,false,0,true,true,null);
    var investigate=first with {Target=new(2013357,9906229,1162,3),Cast=new(6,[],[],[3068,3069,3070])};
    var prompt=new P.Open(7,"LogMessageContentOpen",20089,1174);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,70278,2,prompt,true);
    var search=new R.RedMoonSearch(investigate,10,0,false,true,true,[5,6,7],display);
    var searchOp=Op();
    var report=first with {Target=new(1045757,9943301,959,16),Cast=new(19,[],[],[])};
    R.SceneActor[] cast=[new(1045757,9943301,959,0),new(1045759,9943303,959,1),new(1045488,9907002,959,2)];
    var postVisit=first with {Key=next,Target=new(1045758,9943302,959,null),Cast=new(1,cast,[1042980],[])};
    var post=new R.OpeningVisit(postVisit,0,false,0,true,true,null);
    long start;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeRedMoon(Op(),k,take,true,true));
        svc.BeforeContactChain(Op(),70277,90);
        start=svc.GetInventorySnapshot(Op()).Gil;
        Check(!svc.GetInventorySnapshot(Op()).Slots.Any(x=>ids.Contains(x.ItemId)),"empty fixture");
        ledger=new(next,0,null,null,null);
        No(svc.TakeRedMoon(Op(),next,post,true,true));
        ledger=new(k,0,null,null,null);
        No(svc.TakeRedMoon(Op(),k,take,true));
        No(svc.TakeRedMoon(Op(),k,take,null,true));
        No(svc.TakeRedMoon(Op(),k,take,false,true));
        foreach(var v in new R.OpeningVisit?[]{null,take with {Offered=false},take with {OfferScene=1},
            take with {Accepted=null},take with {Prompt=prompt},take with {Visit=first with {Target=report.Target}},
            take with {Visit=first with {Target=first.Target with {Slot=4}}},take with {Visit=first with {Key=other}},
            take with {Visit=first with {Dispatched=false}},take with {Visit=first with {Cancelled=true}},
            take with {Visit=first with {Cast=new(1,[],[1042980],[])}},take with {Visit=first with {SeqZero=null}},
            take with {Flag=true},take with {AL=1}})
            No(svc.TakeRedMoon(Op(),k,v,true,true));
        var accepted=svc.TakeRedMoon(Op(),k,take,true,true);
        Check(accepted.Entry?.Seq==1,"accept "+accepted.Reason);
        No(svc.SearchRedMoon(Op(),k,search,true));
        ledger=new(k,1,null,null,null);
        No(svc.SearchRedMoon(Op(),k,search));
        foreach(var v in new R.SceneVisit[]{investigate with {Key=other},investigate with {Target=new(2013365,9906321,1162,11)},
            investigate with {Target=investigate.Target with {Level=9906230}},investigate with {Target=investigate.Target with {Area=1159}},
            investigate with {Target=investigate.Target with {Slot=4}},investigate with {Target=investigate.Target with {Npc=2013365}},
            investigate with {Cast=new(5,[],[],[3068,3069,3070])},investigate with {Cast=new(6,[],[],[3068,3070,3069])},
            investigate with {Cast=new(6,[],[],[3068,3069])},investigate with {SeqZero=null},investigate with {Dispatched=false},
            investigate with {Arrived=null},investigate with {Finished=false},investigate with {Cancelled=true}})
            No(svc.SearchRedMoon(Op(),k,search with {Visit=v},true));
        foreach(var g in new R.RedMoonSearch?[]{null,search with {Serial=0},search with {AL=1},search with {Flag=true},
            search with {InReach=null},search with {Completed=false},search with {CompletedScenes=[5,6]},
            search with {CompletedScenes=[5,7,6]},search with {Display=display with {Seen=null}},
            search with {Display=display with {Attempt=other.Attempt}},search with {Display=display with {Stage=1}},
            search with {Display=display with {Message=prompt with {Scene=6}}},
            search with {Display=display with {Message=prompt with {Content=949}}},
            search with {Display=display with {Message=prompt with {Image=1173}}},
            search with {Display=display with {Message=prompt with {Method="OpenDawnUI"}}}})
            No(svc.SearchRedMoon(Op(),k,g,true));
        var ack=svc.SearchRedMoon(searchOp,k,search,true);
        Check(ack.Entry?.Seq==2,"search "+ack.Reason);opened++;
        No(svc.SearchRedMoon(Op(),k,search,true));
    }
    var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,114001+choice);
    var t=new S.Ticket(active,2,949,20089,1140);
    var wrongDuty=t with {Cfc=950,Content=20090,Zone=1159};
    var cube=new R.CubeTransfer(k,t,11,12,2,new(2013365,9906321,1162,11),14,true,true,true,true,true,1159,true,13,18);
    var entry=new P.Entry(t,t,new(1159,9906958,2013364,854676,0,1900832),true,true,true,true,1140);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",8,true,true,false);
    S.Win victory;
    var won=Op();
    using(var svc=Open())
    {
        Check(svc.SearchRedMoon(searchOp,k,search,true).Entry?.Seq==2,"search retry");
        ledger=new(k,2,t,null,null);
        Hold(svc.RedMoonWon(Op(),k,search,searchOp.Id,cube,entry,result));
        Hold(svc.RedMoonWon(Op(),k,search,"missing",cube,entry,result,true));
        Hold(svc.RedMoonWon(Op(),k,search with {Serial=9},searchOp.Id,cube,entry,result,true));
        foreach(var v in new R.CubeTransfer?[]{null,cube with {Key=other},cube with {Ticket=wrongDuty},
            cube with {SelectedAt=10},cube with {ArrivedAt=11},cube with {EnteredAt=12},cube with {WonAt=13},
            cube with {Stage=3},cube with {Scene=13},cube with {InReach=null},cube with {Dispatched=false},
            cube with {Target=cube.Target with {Slot=14}},cube with {Target=cube.Target with {Level=9906229}},
            cube with {Target=investigate.Target},cube with {Yes=false},cube with {Finished=null},
            cube with {TransferConfirmed=false},cube with {PlayerArrived=null},cube with {Zone=1140}})
            Hold(svc.RedMoonWon(Op(),k,search,searchOp.Id,v,entry,result,true));
        foreach(var e in new P.Entry?[]{null,entry with {Object=entry.Object with {ArraySlot=1}},
            entry with {Object=entry.Object with {Guide=1900833}},entry with {Object=entry.Object with {Level=9906959}},
            entry with {Object=entry.Object with {Zone=1140}},entry with {Object=entry.Object with {EObj=2013366}},
            entry with {ActualZone=1159},entry with {Entered=wrongDuty},entry with {Selected=false},entry with {Accepted=null},
            entry with {InReach=false},entry with {Interacted=null}})
            Hold(svc.RedMoonWon(Op(),k,search,searchOp.Id,cube,e,result,true));
        foreach(var r in new S.Result?[]{null,result with {Won=null},result with {Won=false},result with {Dispatched=null},
            result with {PriorFlag=true},result with {Family="OpenDawnUI"},result with {Listener=12},
            result with {Reported=wrongDuty},result with {Reported=t with {Session=active with {Instance=114012}}},
            result with {Entered=t with {Session=active with {Attempt=other.Attempt}}}})
            Hold(svc.RedMoonWon(Op(),k,search,searchOp.Id,cube,entry,r,true));
        var ack=svc.RedMoonWon(won,k,search,searchOp.Id,cube,entry,result,true);
        Check(ack.Entry?.Seq==3 && ack.Checkpoint!=null,"victory "+ack.Reason);wins++;victory=ack.Checkpoint!;
        Hold(svc.RedMoonWon(Op(),k,search,searchOp.Id,cube,entry,result,true));
    }
    var arrival=new S.Arrival(active,3,12,1,5020000,959,1,false,true,0);
    var back=new R.DirectBack(victory,arrival,15,[3071],true);
    var m=new R.RedMoonLeg(t,won.Id,20,21,1159,275058,2013366,9906959,854684,1,131528,9906322,1162,true,true,true,true,true);
    var s=new R.RedMoonLeg(t,won.Id,23,24,1162,275042,2013363,9906334,131527,null,131527,9879485,959,true,true,true,true,true);
    var log=new R.RedMoonLog(searchOp.Id,search,cube,entry);
    var route=new R.RedMoonRoute(log,back,19,1159,true,m,22,s,25);
    var returned=Op();
    using(var svc=Open())
    {
        Check(svc.RedMoonWon(won,k,search,searchOp.Id,cube,entry,result,true).Checkpoint==victory,"win retry");
        var fake=victory with {ReceiptId="absent"};
        ledger=new(k,3,t,fake,null);
        Hold(svc.RedMoonBack(Op(),k,route with {Back=back with {Victory=fake},Moon=m with {WinId="absent"},Sea=s with {WinId="absent"}},true));
        ledger=new(k,3,t,victory,null);
        Hold(svc.RedMoonBack(Op(),k,route));
        foreach(var v in new R.RedMoonRoute?[]{null,route with {Log=log with {SearchId="missing"}},
            route with {Log=log with {Entry=entry with {ActualZone=1159}}},
            route with {Log=log with {Transfer=cube with {WonAt=17}}},route with {Log=log with {Search=search with {Serial=9}}},
            route with {ExitConfirmed=null},route with {ExitZone=1140},route with {ExitedAt=18},route with {ExitedAt=20},
            route with {SceneEndedAt=21},route with {SceneEndedAt=23},route with {CallbackAt=24},
            route with {Moon=s,Sea=m},route with {Back=back with {BeforeScene=16}},route with {Back=back with {Movies=[3070]}},
            route with {Back=back with {Movies=[]}},route with {Back=back with {MovieEnded=null}}})
            Hold(svc.RedMoonBack(Op(),k,v,true));
        foreach(var bad in new R.RedMoonLeg[]{m with {Object=2013444,Instance=10034926,Layer=275056,Handler=70278,Option=null},
            m with {Object=2013444},m with {Instance=10034926},m with {Layer=275056},m with {Handler=70278},
            m with {Option=0},m with {Warp=131529},m with {Destination=9906335},m with {Destination=10110243},
            m with {Zone=959},m with {Source=1140},m with {WinId="missing"},m with {Ticket=wrongDuty},
            m with {SelectedAt=21},m with {Active=null},m with {InReach=false},m with {Selected=false},
            m with {Confirmed=null},m with {PlayerArrived=false}})
            Hold(svc.RedMoonBack(Op(),k,route with {Moon=bad},true));
        foreach(var bad in new R.RedMoonLeg[]{s with {Warp=131528},s with {Option=0},s with {Destination=9906999},
            s with {Destination=9907000},s with {Instance=9906321},s with {Object=2013365},s with {WinId="other"},
            s with {Ticket=wrongDuty},s with {ArrivedAt=23},s with {Active=false},s with {InReach=null},
            s with {Selected=null},s with {Confirmed=false},s with {PlayerArrived=null}})
            Hold(svc.RedMoonBack(Op(),k,route with {Sea=bad},true));
        foreach(var a in new S.Arrival[]{arrival with {Kind=2},arrival with {Source=5010000},arrival with {Territory=1140},
            arrival with {Territory=1159},arrival with {Territory=1162},arrival with {Slot=15},arrival with {Dispatched=false},
            arrival with {Bit=2},arrival with {PriorFlag=true},arrival with {SeqZero=null},arrival with {Session=active with {Instance=1}}})
            Hold(svc.RedMoonBack(Op(),k,route with {Back=back with {Arrival=a}},true));
        var ack=svc.RedMoonBack(returned,k,route,true);
        Check(ack.Entry?.Seq==255,"return "+ack.Reason);returns++;
        Hold(svc.RedMoonBack(Op(),k,route,true));
    }
    var proof=new T.Proof(t,255,16,1045757,959,9943301,19,0,true,true,true,true,choice);
    var pay=Op();
    using(var svc=Open())
    {
        Check(svc.RedMoonBack(returned,k,route,true).Entry?.Seq==255,"return retry");
        ledger=new(k,255,t,victory,"absent");
        No(svc.GiveRedMoon(Op(),k,route,"absent",report,proof,true));
        ledger=new(k,255,t,victory,returned.Id);
        No(svc.GiveRedMoon(Op(),k,route,returned.Id,report,proof));
        No(svc.GiveRedMoon(Op(),k,route with {CallbackAt=26},returned.Id,report,proof,true));
        No(svc.GiveRedMoon(Op(),k,route with {Log=log with {SearchId="missing"}},returned.Id,report,proof,true));
        foreach(var bad in new T.Proof?[]{null,proof with {Choice=-1},proof with {Choice=3},proof with {Npc=1042980},
            proof with {Slot=0},proof with {Slot=15},proof with {Last=wrongDuty},proof with {Scene=15},proof with {SeqZero=null},
            proof with {ReachedReport=false},proof with {RewardAccepted=null},proof with {Completed=false},proof with {Dispatched=false}})
            No(svc.GiveRedMoon(Op(),k,route,returned.Id,report,bad,true));
        foreach(var v in new R.SceneVisit?[]{null,postVisit,report with {Target=postVisit.Target},report with {Key=other},
            report with {Target=report.Target with {Npc=1042980}},report with {Cast=postVisit.Cast},report with {Cancelled=true}})
            No(svc.GiveRedMoon(Op(),k,route,returned.Id,v,proof,true));
        Check(!svc.GetQuestSnapshot(Op()).Completed.Contains(70278),"premature credit");
        var ack=svc.GiveRedMoon(pay,k,route,returned.Id,report,proof,true);
        Check(ack.Cleared && ack.Reward is {Gil:4063,Items.Count:1},"payment "+ack.Reason);paid++;
    }
    using(var svc=Open())
    {
        Check(svc.GiveRedMoon(pay,k,route,returned.Id,report,proof,true).Accepted,"reward retry");
        No(svc.GiveRedMoon(Op(),k,route,returned.Id,report,proof,true));
        No(svc.GiveRedMoon(Op(),k,route,returned.Id,report,proof with {Choice=(choice+1)%3},true));
        var inv=svc.GetInventorySnapshot(Op());
        var earned=inv.Slots.Where(x=>ids.Contains(x.ItemId)).ToArray();
        Check(inv.Gil==start+4063 && earned.Sum(x=>x.Quantity)==1 &&
              earned.All(x=>x.ItemId==ids[choice] && !x.Hq),"one normal item and 4063 gil");
        prizes.Add(ids[choice]);
        var snapshot=svc.GetQuestSnapshot(Op());
        Check(snapshot.Completed.Contains(70278) && snapshot.Active.Count==0,"no auto-accept");
        ledger=new(next,0,null,null,null);
        No(svc.TakeRedMoon(Op(),next,post,true));
        No(svc.TakeRedMoon(Op(),next,post,null,true));
        No(svc.TakeRedMoon(Op(),next,post with {Flag=true},true,true));
        No(svc.TakeRedMoon(Op(),next,post with {AL=1},true,true));
        No(svc.TakeRedMoon(Op(),next,post with {Accepted=null},true,true));
        foreach(var bad in new R.SceneVisit[]{postVisit with {SeqZero=null},postVisit with {SeqZero=1},
            postVisit with {Target=report.Target},postVisit with {Target=postVisit.Target with {Slot=5}},
            postVisit with {Target=new(1045466,9879082,959,3)},postVisit with {Cast=new(1,cast.Reverse().ToArray(),[1042980],[])},
            postVisit with {Cast=new(1,cast[..2],[1042980],[])},postVisit with {Cast=new(1,cast,[],[])},
            postVisit with {Cast=new(1,cast,[1045757],[])},postVisit with {Cast=new(1,[cast[0] with {Npc=1042980},..cast[1..]],[1045757],[])},
            postVisit with {Finished=null},postVisit with {Cancelled=true}})
            No(svc.TakeRedMoon(Op(),next,post with {Visit=bad},true,true));
        var ack=svc.TakeRedMoon(Op(),next,post,true,true);
        Check(ack.Entry is {Quest:70279,Seq:1},"next "+ack.Reason);following++;
        No(svc.TakeRedMoon(Op(),next,post,true,true));
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,following,opened,wins,returns,prizes,next=70279}));
