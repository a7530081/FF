#nullable enable
using Reimagined.Runs;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;
using P=Reimagined.Runs.PhysicalDuty;
using B=Reimagined.Runs.PairedAdmission;
using System.Text.Json;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var data=JsonSerializer.Deserialize<FinaleData>(File.ReadAllBytes("finale.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int serial=0,checks=0,denied=0,wins=0,returns=0,following=0,payments=0;
Operation Op()=>new($"fn-{++serial}","offline","10");
void Check(bool v,string why){if(!v)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Reward==null,"changed");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Entry==null && r.Checkpoint==null,"unexpected battle");denied++;}
var k=new R.RouteKey("offline","10",67205,50);
var next=k with {Quest=67692,Attempt=51};
R.SceneVisit At(R.RouteKey key,R.SceneActor actor,int scene,params R.SceneActor[] bound)=>
    new(key,actor,new(scene,bound,[],[]),null,true,true,true,false);
var speaker=new R.SceneActor(1012850,5867850,402,0);
var other=new R.SceneActor(1013604,5889758,402,10);
var guest=new R.SceneActor(1012858,5912494,433,19);
var reporter=new R.SceneActor(1012857,5912493,433,18);
R.OpeningVisit Offer(R.SceneVisit v)=>new(v,null,null,0,true,true,null);
var start=Offer(At(k,new(1012848,5867844,402,null),1));
var follow=Offer(At(next,reporter with {Slot=null},1,guest with {Slot=null}));
var zones=new List<int>();
foreach(var last in data.Legs.Where(d=>d.Stage==5))
{
    R.RouteLedger? route=new(k,0,null,null,null);
    B.Snapshot? history=null;
    B.FirstLeg? first=null;
    R Open()
    {
        var svc=new R(jobs,Path.GetFullPath($"finale-{last.Obj.Zone}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,u,q)=>o==k.Owner && u==k.Actor && q==route?.Key.Quest?route:null);
        svc.AttachPairedAdmission((o,u,q)=>o==k.Owner && u==k.Actor && q==k.Quest?history:null);
        return svc;
    }
    long balance;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        No(svc.TakeFinale(Op(),k,start,true,true));
        svc.BeforeContactChain(Op(),67204,60);
        balance=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.TakeFinale(Op(),k,start,true));
        No(svc.TakeFinale(Op(),k,start,null,true));
        No(svc.TakeFinale(Op(),k,start with {Visit=At(k,speaker,1)},true,true));
        No(svc.TakeFinale(Op(),k,start with {Accepted=false},true,true));
        Check(svc.TakeFinale(Op(),k,start,true,true).Entry?.Seq==1,"start");
    }
    using(var svc=Open())
    {
        route=new(k,1,null,null,null);
        var kills=data.Points.Select((x,i)=>new R.FieldKill(k,x,500+i,500+i,402,true,true,true)).ToArray();
        var evidence=new R.FieldRecord(At(k,speaker,2),false,false,false,true,kills,6,true);
        No(svc.CountIntruders(Op(),k,evidence));
        foreach(var bad in new[]{evidence with {Bit1=true},evidence with {TriggerOwner=true},evidence with {BattleOwner=true},
            evidence with {Pop=null},evidence with {Contact=At(k,other,2)},evidence with {AL=5},evidence with {AL=null},
            evidence with {AllConfirmed=false},evidence with {Kills=kills[1..]}})
            No(svc.CountIntruders(Op(),k,bad,true));
        for(int i=0;i<6;i++)
        {
            var w=kills[i];
            var swap=kills[(i+1)%6];
            foreach(var bad in new[]{w with {Dead=false},w with {Owned=false},w with {Territory=507},w with {Credited=null},
                w with {Spawned=swap.Spawned,Defeated=swap.Defeated},w with {Spawned=swap.Spawned},w with {Point=swap.Point},
                w with {Key=k with {Attempt=51}},w with {Point=w.Point with {Level=swap.Point.Level}}})
            {
                var copy=kills.ToArray();copy[i]=bad;
                No(svc.CountIntruders(Op(),k,evidence with {Kills=copy},true));
            }
        }
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==1,"partial");
        var op=Op();
        Check(svc.CountIntruders(op,k,evidence with {Kills=kills.Reverse().ToArray()},true).Entry?.Seq==2,"complete six");
        Check(svc.CountIntruders(op,k,evidence,true).Accepted,"order");
        No(svc.CountIntruders(Op(),k,evidence,true));
    }
    using(var svc=Open())
    {
        route=new(k,2,null,null,null);
        var visit=At(k,speaker with {Slot=8},10);
        var open=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,3,data.Legs[0].Expected,true);
        No(svc.AfterIntruders(Op(),k,visit,true,open));
        foreach(var ok in new bool?[]{null,false})No(svc.AfterIntruders(Op(),k,visit,ok,open,true));
        foreach(var bad in new[]{visit with {Target=speaker},visit with {Target=other},visit with {Finished=false},
            visit with {Dispatched=null},visit with {Cancelled=true},visit with {Key=k with {Attempt=40}}})
            No(svc.AfterIntruders(Op(),k,bad,true,open,true));
        No(svc.AfterIntruders(Op(),k,visit,true,open with {Seen=false},true));
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==2,"still open");
        Check(svc.AfterIntruders(Op(),k,visit,true,open,true).Entry?.Seq==3,"host success only");
    }
    R.FinaleMovie? final=null;
    string id="";
    foreach(var d in new[]{data.Legs[0],last})
    {
        bool second=d.Stage==5;
        var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,701+d.Stage);
        var t=new S.Ticket(a,d.Stage,d.Cfc,d.Content,d.Zone);
        var door=new P.Entry(t,t,d.Obj,true,true,true,true,d.Zone);
        var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,d.Stage,d.Expected,true);
        var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",d.Slot,true,true,false);
        S.Win win;
        route=new(k,d.Stage,t,null,null);
        history=new(k.Attempt,d.Stage,t,first,null);
        using(var svc=Open())
        {
            Hold(svc.FinaleWon(Op(),k,door,display,result));
            Hold(svc.FinaleWon(Op(),k,door with {Object=d.Obj with {ArraySlot=2}},display,result,true));
            Hold(svc.FinaleWon(Op(),k,door with {ActualZone=d.Area},display,result,true));
            Hold(svc.FinaleWon(Op(),k,door,display with {Seen=false},result,true));
            Hold(svc.FinaleWon(Op(),k,door,display,result with {Listener=d.AreaSlot},true));
            Hold(svc.FinaleWon(Op(),k,door,display,result with {Won=false},true));
            if(second)
            {
                history=history with {First=null};
                Hold(svc.FinaleWon(Op(),k,door,display,result,true));
                history=history with {First=first};
            }
            var ack=svc.FinaleWon(Op(),k,door,display,result,true);
            Check(ack.Accepted && ack.Entry?.Seq==d.Stage+1 && ack.Checkpoint!=null,"won "+ack.Reason);
            win=ack.Checkpoint!;wins++;
        }
        route=new(k,d.Stage+1,t,win,null);
        history=history with {Stage=d.Stage+1,Pending=win};
        using(var svc=Open())
        {
            var arrival=new S.Arrival(a,d.Stage+1,d.AreaSlot,1,5020000,d.Area,1,false,true,null);
            var back=new R.DirectBack(win,arrival,second?17:12,second?[904,905,906,907,860,910,908,909,970]:[902,977],true);
            var e=new R.FinaleMovie(back,second?2:null,second?6:null,second?true:null);
            Hold(svc.FinaleBack(Op(),k,e));
            foreach(var bad in new[]{e with {AfterClip=5},e with {RollEnded=false},
                e with {Back=back with {Movies=back.Movies[1..]}},e with {Back=back with {MovieEnded=null}},
                e with {Back=back with {Arrival=arrival with {Territory=402}}}})
                Hold(svc.FinaleBack(Op(),k,bad,true));
            var op=Op();
            var ack=svc.FinaleBack(op,k,e,true);
            Check(ack.Accepted && ack.Entry?.Seq==(second?255:5),"back "+ack.Reason);
            if(!second)first=new(win,op.Id,arrival,ack);
            else {final=e;id=op.Id;}
            returns++;
        }
    }
    var ticket=final!.Back.Victory.Evidence.Registered;
    route=new(k,255,ticket,final.Back.Victory,id);
    var report=At(k,reporter,19,guest);
    var proof=new T.Proof(ticket,255,18,1012857,433,5912493,19,null,true,true,true,true,-1);
    var claim=Op();
    using(var svc=Open())
    {
        No(svc.ReportFinale(Op(),k,final,id,report,proof));
        No(svc.ReportFinale(Op(),k,final,first!.ReturnId,report,proof,true));
        No(svc.ReportFinale(Op(),k,final,id,follow.Visit,proof,true));
        No(svc.ReportFinale(Op(),k,final,id,At(k,reporter,19),proof,true));
        No(svc.ReportFinale(Op(),k,final,id,report,proof with {RewardAccepted=false},true));
        No(svc.ReportFinale(Op(),k,final with {StaffRoll=1},id,report,proof,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
        var ack=svc.ReportFinale(claim,k,final,id,report,proof,true);
        Check(ack.Cleared && ack.Reward?.Gil==10000,"pay "+ack.Reason);
        payments++;
    }
    using(var svc=Open())
    {
        Check(svc.ReportFinale(claim,k,final,id,report,proof,true).Accepted,"replay payment");
        No(svc.ReportFinale(Op(),k,final,id,report,proof,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==balance+10000 && !svc.GetQuestSnapshot(Op()).Active.Any(),"balance");
        route=new(next,0,null,null,null);
        No(svc.TakeFinale(Op(),next,follow with {Visit=report},true,true));
        No(svc.TakeFinale(Op(),next,follow with {Accepted=false},true,true));
        var ack=svc.TakeFinale(Op(),next,follow,true,true);
        Check(ack.Accepted && ack.Entry?.Quest==67692 && ack.Entry.Seq==1,"next "+ack.Reason);
        following++;
    }
    zones.Add(last.Obj.Zone);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,zones,wins,returns,payments,following}));
record FinaleData(R.Placement[] Points,Door[] Legs);
record Door(int Stage,int Cfc,int Content,int Zone,int Slot,int Area,int AreaSlot,P.Entrance Obj,P.Open Expected);
