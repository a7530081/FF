#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using M=Reimagined.Runs.ContactPrologue;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
var travel=TravelCatalog.Load("data/original-client/travel");
const string seals="data/original-client/proposals/flight-currents/seals.json";
var wind=new CurrentFlight("config/travel/flight.json",seals,travel.WithNativeCurrentTerritories(seals,true),true);
var casts=JsonSerializer.Deserialize<R.SealActor[][]>(File.ReadAllBytes("seal-cast.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int serial=0,checks=0,denied=0;
long before;
Operation Op()=>new($"seal-{++serial}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome q){Check(!q.Accepted && q.Reward==null,"unexpected "+q.Op);denied++;}
void Hold(S.Ack q){Check(!q.Accepted && q.Entry==null,"unexpected win");denied++;}
R Open()
{
    var service=new R(jobs,Path.GetFullPath($"seal-{68848}.json"));
    service.AttachQuests(book);
    service.AttachItems(items,starter);
    return service;
}
void NoWind(R svc)
{
    var ch=svc.ListCharacters("offline").Single(v=>v.CharacterId=="10");
    Check(!ch.AttunedAetherCurrentIds.Any() && wind.Progress(ch,816) is {Attuned:0},"field current");
}
var s=new M.Session("offline","10",68848,23);
var next=s with {Quest=68849,Attempt=24};
var take=new R.SealOffer(s,new(1030535,8052484,816,null),0,0,false,true,true,0,true,1,true,casts[0],new(242989,154387,true),null);
var follow=new R.SealOffer(next,new(1029162,7921804,816,null),0,0,false,true,true,0,true,1,true,casts[1],new(242995,154387,true),new(243022,154387,true));
var action=new R.SealDoor(s,new(2009828,7929755,816,5),0,0,false,true,true,true,false,new(8,"LogMessageContentOpen",65,743),new(242995,154387,true));
var a=new S.Active("offline","10",68848,23,91);
var ticket=new S.Ticket(a,2,649,65,821);
var entry=new P.Entry(ticket,ticket,new(816,7929754,2009829,853993,0,1900746),true,true,true,true,821);
var display=new P.Display(s.Owner,s.Actor,23,68848,2,action.Message!,true);
var win=new S.Result(ticket,ticket,ticket,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",11,true,true,false);
var arrival=new S.Arrival(a,3,17,1,5020000,816,1,false,true,0);
var claim=new R.SealClaim(a,255,new(1031669,8051701,816,18),new(1029166,7921806,816,19),
    242995,154387,20,0,true,true,true,true,true,false);
var pay=Op();
var leave=Op();
S.Win checkpoint;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    No(svc.OfferSeal(Op(),s,take,true));
    svc.BeforeContactChain(Op(),68847,73);
    NoWind(svc);
    before=svc.GetInventorySnapshot(Op()).Gil;
    No(svc.OfferSeal(Op(),s,take));
    No(svc.OfferSeal(Op(),next,follow,true));
    foreach(var bad in new[]{take with {Source=action.Layer},take with {Issuer=claim.Target},take with {Issuer=follow.Issuer},take with {AL=1},take with {Flag=true},
        take with {SeqZero=null},take with {Dispatched=false},take with {Offered=false},take with {Accepted=false}})
        No(svc.OfferSeal(Op(),s,bad,true));
    var accepted=svc.OfferSeal(Op(),s,take,true);
    Check(accepted.Accepted && accepted.Entry?.Seq==1,"offer "+accepted.Reason);
    No(svc.InspectSealDoor(Op(),s,action));
    foreach(var bad in new[]{action with {Door=new(2009829,7929754,816,5)},action with {Door=new(2010056,7936884,816,5)},
        action with {Layer=take.Source},action with {InReach=false},action with {Succeeded=null},action with {Cancelled=true},action with {Flag=true},
        action with {SeqZero=1},action with {Message=null},action with {Message=action.Message! with {Scene=7}}})
        No(svc.InspectSealDoor(Op(),s,bad,true));
    var inspect=svc.InspectSealDoor(Op(),s,action,true);
    Check(inspect.Accepted && inspect.Entry?.Seq==2,"door "+inspect.Reason);
}
using(var svc=Open())
{
    Hold(svc.SealVictory(Op(),s,a,action.Layer,entry,display,win));
    Hold(svc.SealVictory(Op(),s,a,action.Layer,entry,display,win with {Won=false},true));
    Hold(svc.SealVictory(Op(),s,a,action.Layer,entry,display,win with {Listener=17},true));
    Hold(svc.SealVictory(Op(),s,a,action.Layer,entry,display with {Seen=false},win,true));
    Hold(svc.SealVictory(Op(),s,a,action.Layer,entry with {Object=entry.Object with {EObj=2009828,Level=7929755}},display,win,true));
    Hold(svc.SealVictory(Op(),s,a,take.Source,entry,display,win,true));
    var ack=svc.SealVictory(Op(),s,a,action.Layer,entry,display,win,true);
    Check(ack.Accepted && ack.Entry?.Seq==3 && ack.Checkpoint!=null,"win "+ack.Reason);
    checkpoint=ack.Checkpoint!;
    No(svc.ReportSeal(Op(),a,leave.Id,checkpoint,arrival,claim,true));
    Hold(svc.StoryDutyReturned(Op(),a,checkpoint,arrival with {Territory=821},true));
    var back=svc.StoryDutyReturned(leave,a,checkpoint,arrival,true);
    Check(back.Accepted && back.Entry?.Seq==255,"arrival "+back.Reason);
}
using(var svc=Open())
{
    var bypass=new DutyTurnIn.Proof(ticket,255,18,1031669,816,8051701,20,0,true,true,true,true,-1);
    No(svc.QualityDutyReward(Op(),a,bypass,true));
    No(svc.ReportSeal(Op(),a,leave.Id,checkpoint,arrival,claim));
    No(svc.ReportSeal(Op(),a,"missing",checkpoint,arrival,claim,true));
    No(svc.ReportSeal(Op(),a,leave.Id,checkpoint with {ReceiptId="other"},arrival,claim,true));
    No(svc.ReportSeal(Op(),a,leave.Id,checkpoint,arrival with {SeqZero=2},claim,true));
    foreach(var p in new[]{claim with {Target=claim.Guest},claim with {Guest=claim.Target},claim with {Target=follow.Issuer},
        claim with {Target=follow.Issuer with {Slot=18}},claim with {Target=claim.Target with {Id=1029157}},
        claim with {Target=claim.Target with {Id=1029020}},claim with {Target=claim.Target with {Level=8004087}},
        claim with {Target=claim.Target with {Level=7921804}},claim with {Target=claim.Target with {Slot=19}},
        claim with {Target=claim.Target with {Area=821}},claim with {Layer=244089},claim with {LayerSet=0},
        claim with {LayerActive=false},claim with {Session=a with {Attempt=24}},claim with {Stage=3},claim with {Scene=19},
        claim with {SeqZero=null},claim with {SeqZero=255},claim with {RewardAccepted=false},claim with {Completed=false},
        claim with {Dispatched=null},claim with {Interacted=false},claim with {Cancelled=true}})
        No(svc.ReportSeal(Op(),a,leave.Id,checkpoint,arrival,p,true));
    Check(svc.GetInventorySnapshot(Op()).Gil==before && svc.GetQuestSnapshot(Op()).Active.Single().Seq==255,"no payment");
    var result=svc.ReportSeal(pay,a,leave.Id,checkpoint,arrival,claim,true);
    Check(result.Accepted && result.Cleared && result.Reward?.Gil==4493 && !result.Reward.Items.Any(),"report "+result.Reason);
}
using(var svc=Open())
{
    Check(svc.ReportSeal(pay,a,leave.Id,checkpoint,arrival,claim,true).Accepted,"retry");
    No(svc.ReportSeal(Op(),a,leave.Id,checkpoint,arrival,claim,true));
    Check(svc.GetInventorySnapshot(Op()).Gil-before==4493,"saved payment");
    NoWind(svc);
    Check(!svc.GetQuestSnapshot(Op()).Active.Any(),"not automatic");
    No(svc.OfferSeal(Op(),next,follow));
    foreach(var bad in new[]{follow with {Issuer=claim.Target},follow with {Issuer=follow.Issuer with {Slot=0}},
        follow with {Issuer=follow.Issuer with {Level=8051701}},follow with {Issuer=follow.Issuer with {Id=1031669}},
        follow with {CastLayer=null},follow with {Source=take.Source},follow with {Cast=[]},follow with {Cast=follow.Cast.Reverse().ToArray()},follow with {Accepted=null}})
        No(svc.OfferSeal(Op(),next,bad,true));
    var offer=svc.OfferSeal(Op(),next,follow,true);
    Check(offer.Accepted && offer.Entry?.Seq==1,"follow "+offer.Reason);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,quest=68848,stages=new[]{1,2,3,255},gil=4493,wind=0,following=68849}));
