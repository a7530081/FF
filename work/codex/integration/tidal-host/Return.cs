using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

public static partial class TidalProbe
{
    static string paid="";
    static string Ledger(Career c)=>JsonSerializer.Serialize(new{c.CharacterId,c.Gil,c.Progress,c.RewardedQuestIds,
        c.ClientQuests,c.ClientInventory,c.ClientMail,c.FirstDutyClears});
    static long Experience(Career c)
    {
        var p=c.Progress[runs.Catalog.ProgressionTrack(c.SelectedJobId)];
        return p.Experience+Enumerable.Range(1,p.Level-1).Sum(RunService.CareerExperienceToNext);
    }
    static int CountReward(RunService service)=>service.GetInventorySnapshot(Op()).Slots
        .Where(s=>s.ItemId==7060).Sum(s=>s.Quantity);
    static JsonObject Scene(bool report,int? scene=null,int? placement=null)
    {
        long ctx=++serial;
        var request=new JsonObject{["type"]="quest-op",["ctx"]=ctx,["op"]=report?"complete":"accept",
            ["questId"]=Quest,["seq"]=report?255:0,["scene"]=scene??(report?15:1),["npc"]=report?1002694:1008693,
            ["eobj"]=0,["territory"]=report?198:135,["instance"]=placement??(report?4087076:4629181),["result"]=1,["choice"]=-1};
        var reply=Act(request).Single(x=>(string?)x["type"]=="quest-result" && (long?)x["ctx"]==ctx);
        Must((int?)reply["questId"]==Quest,"quest result identity");
        return reply;
    }
    static void Refusal(string key,Func<JsonObject> send,string? expected=null)
    {
        var ledger=Ledger(Read());
        var zone=Zone;
        var reply=send();
        string? reason=(string?)reply["reason"];
        Must((bool?)reply["accepted"]==false && reply["reward"]==null && !string.IsNullOrEmpty(reason) &&
            (expected==null || expected==reason) && Ledger(Read())==ledger && zone==Zone,key+" invalid refusal "+reason);
        Record(new{denied=key,reason,zone,step=Step});
    }
    static void AcceptQuest()
    {
        Must(!duty.Unlocked().Contains(Cfc) && !host.InDuty && fields.TerritoryOf(actor)==135,"initial eligibility");
        Refusal("register-without-quest",()=>Duty("register"),"duty-locked");
        Position(new Vector3(155.5018f,8.9736f,584.1318f));
        Refusal("prebattle-report",()=>Scene(true),"invalid-leviathan-site");
        Refusal("unconfirmed-offer",()=>Scene(false,0),"invalid-leviathan-offer");
        Refusal("wrong-issuer-placement",()=>Scene(false,placement:4629182),"invalid-leviathan-offer");
        Must(duty.Active==null && Step<0,"unexpected registration");
        var reply=Scene(false);
        Must(Accepted(reply) && (int?)reply["entry"]?["seq"]==1 && reply["reward"]==null &&
            Step==1 && Read().RewardedQuestIds.Count==0,"accept "+reply["reason"]);
        Record(new{zone=Zone,scene=1,npc=1008693,instance=4629181,step=Step});
        Refusal("duplicate-offer",()=>Scene(false));
    }
    static void Guide(int result=4,int instance=4054953)
    {
        Act(new JsonObject{["type"]="command-room-entry",["questId"]=Quest,["seq"]=255,["scene"]=17,["npc"]=1001029,
            ["instance"]=instance,["territory"]=129,["result"]=result});
    }
    static void ReturnAndReport()
    {
        Refusal("report-in-launch-zone",()=>Scene(true),"invalid-leviathan-site");
        // A deliberate test placement in the city. The host alone moves to the report room.
        var guard=new Vector3(9.193f,20.981f,-15.184f);
        var arrive=typeof(Bridge).GetMethod("ArriveTravel",BindingFlags.NonPublic|BindingFlags.Instance)!;
        Must((bool)arrive.Invoke(host,[129,(double)guard.X,(double)guard.Y,(double)guard.Z,0d,"tidal test positioning"])!
            && Zone==129 && !fields.Present(actor) && !host.InDuty,"city positioning");
        host.Drain();
        Ready();
        Position(guard);
        var inCity=Ledger(Read());
        Guide(result:1);
        Must(Zone==129 && inCity==Ledger(Read()),"guide accepted incorrect answer");
        Guide(instance:4054954);
        Must(Zone==129 && inCity==Ledger(Read()),"guide accepted incorrect position id");
        Guide();
        Must(Zone==198 && !host.InDuty && !fields.Present(actor),"guide did not enter room");
        Ready();
        var landing=Get<Vector3>(host,"townFeet");
        Must(Vector3.Distance(landing,new(0,1,7))<.02f && Step==255 && Progress().LeviathanReturned,"room arrival");
        Record(new{from=129,zone=Zone,scene=17,guide=1001029,placement=4054953,inferredEntry=4628787,
            landing=new[]{landing.X,landing.Y,landing.Z},rejectWrongGuideAnswer=true,rejectWrongGuideId=true});
        Refusal("receiver-out-of-range",()=>Scene(true),"invalid-leviathan-report");
        Position(new Vector3(-.042f,1.6001f,-6.9798f));
        Refusal("wrong-report-scene",()=>Scene(true,17),"invalid-leviathan-report");
        Refusal("wrong-receiver-placement",()=>Scene(true,placement:4087077),"invalid-leviathan-report");
        var before=Read();
        int items=CountReward(runs);
        var quests=Get<QuestCatalog>(host,"quests");
        var definition=quests.Find(Quest)!;
        var level=runs.PermanentLevel(before,before.SelectedJobId);
        var exp=quests.QuestExp!.Career(definition.Rewards.ExpFactor,definition.Level,level,RunService.CareerExperienceToNext(level));
        Must(QuestRules.LeviathanDutyReady(definition) && exp>0 && Step==255 && before.RewardedQuestIds.Count==0,
            "report prerequisite");
        var outcome=Scene(true);
        var after=Read();
        var award=outcome["reward"];
        Must(Accepted(outcome) && Step<0 && after.ClientQuests!.Completed.SetEquals([66896,Quest]) &&
            after.RewardedQuestIds.SequenceEqual([Quest]) && duty.Cleared.Contains(Cfc) &&
            (long?)award?["gil"]==2908 && after.Gil-before.Gil==2908 &&
            (long?)award?["exp"]==exp && Experience(after)-Experience(before)==exp &&
            award?["items"] is JsonArray {Count:1} goods && (int?)goods[0]?["item"]==7060 &&
            (int?)goods[0]?["qty"]==5 && CountReward(runs)-items==5 && (long?)award["loot"]?["gil"]==after.Gil,
            "report payment "+outcome["reason"]);
        paid=Ledger(after);
        Refusal("duplicate-report",()=>Scene(true));
        Record(new{seq=255,zone=Zone,scene=15,receiver=1002694,layout=4087076,gil=after.Gil-before.Gil,exp,
            item=7060,quantity=CountReward(runs)-items,paidOnce=true});
    }
    static void VerifyClosed()
    {
        var file=Path.Combine(state,"careers.json");
        Must(File.Exists(file) && !new FileInfo(file).Attributes.HasFlag(FileAttributes.ReparsePoint),"missing private state");
        using var check=new RunService(runs.Catalog,file);
        var saved=check.GetCharacter(Bridge.Owner,actor).Career;
        Must(paid.Length>0 && Ledger(saved)==paid && saved.ClientQuests!.Active.Count==0 &&
            saved.FirstDutyClears!.SetEquals([Cfc]),"post-close reward mismatch");
        Record(new{closed=true,finalQuest=Quest,paid=saved.RewardedQuestIds.ToArray(),firstClears=saved.FirstDutyClears});
    }
}
