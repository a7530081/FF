using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

public static partial class CrownProbe
{
    static string paid="";
    static string Ledger(Career c)=>JsonSerializer.Serialize(new{c.CharacterId,c.Gil,c.Progress,c.RewardedQuestIds,
        c.ClientQuests,c.ClientInventory,c.ClientMail,c.FirstDutyClears});
    static long Experience(Career c)
    {
        var p=c.Progress[runs.Catalog.ProgressionTrack(c.SelectedJobId)];
        return p.Experience+Enumerable.Range(1,p.Level-1).Sum(RunService.CareerExperienceToNext);
    }
    static JsonObject Scene(bool report)
    {
        long ctx=++serial;
        var request=new JsonObject {["type"]="quest-op",["ctx"]=ctx,["op"]=report?"complete":"scene-finished",
            ["questId"]=Quest,["seq"]=report?255:8,["scene"]=report?35:32,["npc"]=report?1007862:0,["eobj"]=0,
            ["territory"]=report?153:152,["instance"]=report?4307834:Arena,["result"]=1,["choice"]=-1};
        if(!report)request["listener"]=5020000;
        var reply=Act(request).Single(x=>(string?)x["type"]=="quest-result" && (long?)x["ctx"]==ctx);
        Must((int?)reply["questId"]==Quest,"wrong scene result");
        return reply;
    }
    static void ReturnAndReport(int instance)
    {
        var outcome=Scene(false);
        Must(Accepted(outcome) && outcome["reward"]==null && (int?)outcome["entry"]?["seq"]==255 &&
            Progress() is {Seq:255,MoogleReturned:true,PendingDutyReturn:null} && Progress().MoogleInstance==instance &&
            !Read().RewardedQuestIds.Contains(Quest),"return scene "+outcome["reason"]);
        var returned=Ledger(Read());
        var replay=Scene(false);
        Must(!Accepted(replay) && replay["reward"]==null && Ledger(Read())==returned,"duplicate return");
        Record(new{seq=8,zone=Zone,scene=32,after=Step,rejectedReplay=(string?)replay["reason"]});

        // The fixture jumps only between the two maps, never across a duty transition.
        var target=new Vector3(-140.032f,8.6655f,280.8728f);
        var arrive=typeof(Bridge).GetMethod("ArriveTravel",BindingFlags.NonPublic|BindingFlags.Instance)!;
        Must((bool)arrive.Invoke(host,[153,(double)target.X,(double)target.Y,(double)target.Z,0d,"crown test positioning"])!
            && Zone==153 && fields.TerritoryOf(actor)==153 && !host.InDuty,"153 positioning");
        host.Drain();
        Ready();
        Position(target);
        var before=Read();
        var quests=Get<QuestCatalog>(host,"quests");
        var definition=quests.Find(Quest)!;
        var level=runs.PermanentLevel(before,before.SelectedJobId);
        var exp=quests.QuestExp!.Career(definition.Rewards.ExpFactor,definition.Level,level,RunService.CareerExperienceToNext(level));
        Must(Progress().Seq==255 && definition.ReceiverNpc==1007862 && definition.Rewards.Gil==2842 &&
            definition.Rewards.OptionalItems.Count==0 && definition.Rewards.Items.Count==0,"report data");
        var completion=Scene(true);
        var after=Read();
        var award=completion["reward"];
        Must(Accepted(completion) && Step<0 && after.ClientQuests!.Completed.SetEquals([66725,Quest]) &&
             after.RewardedQuestIds.SequenceEqual([Quest]) && duty.Cleared.Contains(Cfc) &&
             (long?)award?["gil"]==2842 && after.Gil-before.Gil==2842 &&
             (long?)award?["exp"]==exp && Experience(after)-Experience(before)==exp &&
             award?["items"] is JsonArray{Count:0} && (long?)award["loot"]?["gil"]==after.Gil,
             "report payment "+completion["reason"]);
        paid=Ledger(after);
        var duplicate=Scene(true);
        Must(!Accepted(duplicate) && duplicate["reward"]==null && Ledger(Read())==paid,"paid twice");
        Record(new{seq=255,zone=Zone,scene=35,receiver=1007862,layout=4307834,
            gil=after.Gil-before.Gil,exp,paidOnce=true,rejectedReplay=(string?)duplicate["reason"]});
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
