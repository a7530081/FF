using System.Text.Json;
using Reimagined.Runs;
Directory.SetCurrentDirectory(args.Single());
var quests=QuestCatalog.Load("data/original-client/quests/turn-in.json");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var skills=JobData.LoadManifest("data/jobs");
var starters=StarterData.Load(Environment.CurrentDirectory);
var travel=TravelCatalog.Load("data/original-client/travel").WithFlight(FlightData.Load("data/original-client/travel/flight-e17.json"));
int count=0;
Operation Op(string who="main") => new("case-"+ ++count,"synthetic-owner",who);
void Check(bool ok,string msg){if(!ok)throw new Exception(msg);}
void Refused(QuestOutcome got,string why) => Check(!got.Accepted && got.Reason==why && got.Reward==null,got.Op+" "+got.Reason+" expected "+why);
var replay=new List<object>();
foreach(bool current in new[]{false,true})
{
    using var svc=new RunService(skills,Path.Combine(Environment.CurrentDirectory,"fixtures",current+".json"));
    svc.AttachQuests(quests);svc.AttachItems(items,starters);svc.AttachTravel(travel.WithArrCurrent(current));
    foreach(var (name,stage) in new (string,int?)[]{("main",255),("s6",6),("s7",7),("other",null)})
    {
        svc.CreateCharacter(Op(name),"THM");svc.FixtureSetInitialStage(Op(name),stage);
        Check(!svc.FlightSync(Op(name),156,false).Open,"opened before completion");
        Refused(svc.QuestAccept(Op(name),66711,1006693),"prerequisite");
        if(name=="main") continue;
        Refused(svc.QuestComplete(Op(name),70058,1006692,-1),stage.HasValue?"not-ready":"not-active");
        Check(!svc.FixtureRewardState(Op(name)).Paid && svc.GetQuestSnapshot(Op(name)).Completed.Count==0,"wrong character paid");
    }
    bool ownershipRejected=false;
    try {svc.QuestComplete(new Operation("foreign-turn-in","other-owner","main"),70058,1006692,-1);}
    catch(RuleException e) when(e.Code=="character-owner-mismatch"){ownershipRejected=true;}
    Check(ownershipRejected,"foreign owner");
    var before=svc.GetInventorySnapshot(Op());
    var baseline=svc.FixtureRewardState(Op());
    Refused(svc.QuestComplete(Op(),70058,1006693,-1),"wrong-npc");
    Check(!svc.FixtureRewardState(Op()).Paid && svc.GetInventorySnapshot(Op()).Gil==before.Gil,"wrong NPC paid");
    var receipt=Op();var first=svc.QuestComplete(receipt,70058,1006692,-1);
    Check(first.Accepted && first.Cleared && first.CompleteFlag && first.Reward is not null,"complete refused");
    var reward=first.Reward!;
    Check(reward.Gil==15000 && reward.Items.OrderBy(i=>i.ItemId).SequenceEqual([new(6008,1),new(6221,1)]) && reward.Exp>0,"reward");
    var repeat=svc.QuestComplete(receipt,70058,1006692,-1);
    Check(repeat.Accepted && JsonSerializer.Serialize(repeat)==JsonSerializer.Serialize(first),"same receipt");
    Refused(svc.QuestComplete(Op(),70058,1006692,-1),"not-active");
    var after=svc.GetInventorySnapshot(Op());
    int Qty(InventorySnapshot snap,int id)=>snap.Slots.Where(i=>i.ItemId==id).Sum(i=>i.Quantity);
    Check(after.Gil-before.Gil==15000 && Qty(after,6008)-Qty(before,6008)==1 && Qty(after,6221)-Qty(before,6221)==1,"repeat award");
    var finalState=svc.FixtureRewardState(Op());
    Check(finalState.Paid && !baseline.Paid && finalState.Experience-baseline.Experience==reward.Exp,"experience paid twice");
    var done=svc.GetQuestSnapshot(Op());Check(done.Completed.SequenceEqual([70058]) && !done.Active.Any(r=>r.Quest==70058),"terminal log");
    var flight=svc.FlightSync(Op(),156,false);
    Check(flight.Open==current && flight.Added.Count==(current?17:0) && !flight.FlyQuests.Contains(66060),"flight");
    var second=svc.FlightSync(Op(),156,false);Check(second.Added.Count==0 && !svc.FlightSync(Op(),156,true).Open,"repeat/duty flight");
    Refused(svc.QuestAccept(Op(),66711,1006692),"wrong-npc");
    var next=svc.QuestAccept(Op(),66711,1006693);
    Check(next.Accepted && svc.GetQuestSnapshot(Op()).Active.Single().Quest==66711,"next quest");
    Refused(svc.QuestAccept(Op(),66711,1006693),"already-active");
    foreach(var name in new[]{"s6","s7","other"})
    {
        Check(!svc.FlightSync(Op(name),156,false).Open,"other character flight");
        Refused(svc.QuestAccept(Op(name),66711,1006693),"prerequisite");
        Check(!svc.FixtureRewardState(Op(name)).Paid,"other character reward");
    }
    replay.Add(new{arrCurrent=current,sourceSeq=255,reward.Exp,reward.Gil,reward.Items,flight.Added,nextQuest=next.QuestId,nextSeq=next.Entry?.Seq,earlyStages=new[]{6,7},replayedSameReceipt=true,secondReceipt="not-active"});
}
File.WriteAllText("result.json",JsonSerializer.Serialize(replay));
