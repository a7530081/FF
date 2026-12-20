using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    private FieldWorlds.LeviathanDutyPlan? leviathanPlan;

    private bool PrepareLeviathanDuty(string project)
    {
        leviathanPlan=null;
        if (!QuestTrialIds.Contains(66897) || !QuestRules.LeviathanTrial || !DutyCombat || !a.SpawnDataset ||
            !territories.FieldMaps.ContainsKey(135) || roomWarps?.AdmiralRouteAvailable(territories)!=true) return false;
        try
        {
            leviathanPlan=FieldWorlds.PrepareLeviathanDuty(territories,project);
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or
            JsonException or KeyNotFoundException or InvalidOperationException or FormatException or ArgumentException or OverflowException)
        {
            Say($"CFC 72 trial disabled: data or terrain mismatch ({e.GetType().Name})");
            return false;
        }
    }

    private void AttachLeviathanDuty(string project)
    {
        if (leviathanPlan is not {} plan) return;
        if (!string.Equals(Path.GetFullPath(project),Path.GetFullPath(territories.ProjectRoot),StringComparison.OrdinalIgnoreCase) ||
            dutyHost?.Catalog.Duties.GetValueOrDefault(72) is not {} duty || questHost==null ||
            quests?.Find(66897) is not {} quest || !QuestRules.LeviathanDutyReady(quest) ||
            !fields.InstallLeviathanDuty(plan,duty) || !VerifyLeviathanField(duty) || !HasDutyLanding(duty))
        {
            leviathanPlan=null;
            Say("CFC 72 trial disabled: quest, entry or field not bound");
            return;
        }
        dutyHost.LeviathanAtLaunch=()=>AtLeviathanSite(135);
        questHost.LeviathanAt=AtLeviathanSite;
        Say("CFC 72 eight-person trial: verified field result only, local combat estimates");
    }

    private bool AtLeviathanSite(int zone) =>
        leviathanPlan!=null && QuestRules.LeviathanTrial && runs.LeviathanRouteReady && RoomWarpHost.SwitchOn &&
        territory==zone && !InDuty && !deathReturning && (zone==135
            ? fields.Present(CharacterId) && fields.TerritoryOf(CharacterId)==135 &&
              !fields.InInstance(CharacterId) && !fields.HumanDown(CharacterId)
            : zone is 129 or 198 && !fields.Present(CharacterId) && territories.Maps.ContainsKey(zone));

    private bool VerifyLeviathanField(DutyDef duty) =>
        QuestRules.LeviathanTrial && runs.LeviathanRouteReady && leviathanPlan is {} plan &&
        duty is {Cfc:72,Territory:281,InstanceContentRow:20017,TotalPlayers:8,
            LevelRequired:50,LevelSync:50,TimeLimitMin:60,UnlockQuest:66897,FieldFinalOnly:true} &&
        duty.LeviathanCombat==plan.Target && duty.LeviathanTail==plan.Tail && dutyHost?.EquipmentRefusal!=null &&
        ReferenceEquals(fields.Territories.GetValueOrDefault(281),plan.Field) &&
        FieldWorlds.LeviathanRosterValid(plan.Field);

    private object? LeviathanFieldDefeat(FieldSpawn spawn,FieldKillView? kill)
    {
        // An encounter can broadcast the tail and head together. Only the original
        // head instance is eligible and the field must prove the paired result.
        if (kill==null || !InDutyWorld || territory!=281 || fields.TerritoryOf(CharacterId)!=281 ||
            dutyHost?.Active is not {Duty.Cfc:72,Phase:DutyPhase.Entered} session ||
            !VerifyLeviathanField(session.Duty) || !ReferenceEquals(spawn,leviathanPlan!.Field.Spawns[0])) return null;
        return dutyHost.OnLeviathanFieldDefeat(session,()=>
            fields.CompleteLeviathanDuty(CharacterId,session,spawn,kill,tick));
    }

    // 5010000 is the only duty listener. A real visit to the launch field records
    // the return (also after reconnect), without inventing a scene or another step.
    private void ObserveLeviathanReturn()
    {
        if (!AtLeviathanSite(135) || Career().ClientQuests?.Active.GetValueOrDefault(66897) is not {LeviathanReturned:false} p ||
            !QuestRules.LeviathanWon(p)) return;
        if (runs.LeviathanReturn(Op("leviathan-return"),135).Accepted)
            Console.WriteLine("CFC 72 returned to launch field 135, quest 66897 remains at report");
    }

    private bool LeviathanGuide(JsonObject m,QuestProgress? step)
    {
        static int? Number(JsonNode? value) => value is JsonValue v && v.TryGetValue<int>(out var n) ? n : null;
        return AtLeviathanSite(129) && QuestRules.LeviathanWon(step) && step!.LeviathanReturned &&
            (Number(m["seq"]),Number(m["scene"]),Number(m["npc"]),Number(m["instance"]),
             Number(m["territory"]),Number(m["result"]))==(255,17,1001029,4054953,129,4) &&
            !m.ContainsKey("cancelled") && !m.ContainsKey("won");
    }
}
