using System.Text.Json;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    private FieldWorlds.ThunderPlan? thunderPlan;

    // Validate all inputs before enrolling the quest or exposing the finder row.
    private bool PrepareThunder(string project)
    {
        thunderPlan=null;
        if (!QuestTrialIds.Contains(69421) || !QuestRules.ThunderTrial || !DutyCombat || !a.SpawnDataset ||
            Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN")!="1" ||
            Environment.GetEnvironmentVariable("OF_THUNDER_REPLAY")=="1")
            return false;
        try
        {
            thunderPlan=FieldWorlds.PrepareThunder(territories,project);
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or
            JsonException or KeyNotFoundException or InvalidOperationException or FormatException or ArgumentException or OverflowException)
        {
            Say($"CFC 77 trial disabled: data or terrain mismatch ({e.GetType().Name})");
            return false;
        }
    }

    private void AttachThunderCombat(string project)
    {
        if (thunderPlan is not {} plan) return;
        if (!string.Equals(Path.GetFullPath(project),Path.GetFullPath(territories.ProjectRoot),StringComparison.OrdinalIgnoreCase) ||
            dutyHost?.Catalog.Duties.GetValueOrDefault(77) is not {} duty ||
            quests?.Find(69421) is not {} quest || !QuestRules.ThunderReady(quest) ||
            !fields.InstallThunder(plan,duty))
        {
            thunderPlan=null;
            Say("CFC 77 trial disabled: quest, roster or field not bound");
            return;
        }
        Say($"CFC 77 eight-player local trial: {plan.Field.Spawns[0].StatSource}; clear via local field rule only");
    }

    private bool VerifyThunderField(DutyDef duty) =>
        thunderPlan is {} plan && duty is { Cfc:77, Territory:374, InstanceContentRow:20022, TotalPlayers:8,
            UnlockQuest:69421, FieldFinalOnly:true, ThunderObservation:null } &&
        duty.ThunderCombat==plan.Target && dutyHost?.EquipmentRefusal!=null &&
        ReferenceEquals(fields.Territories.GetValueOrDefault(374),plan.Field) &&
        plan.Field.Spawns.Count is 1 or 4 && plan.Field.Spawns[0] is {InstanceId:4712010,BNpcBaseId:2987,BNpcNameId:2832, Level:50,
            Template:{IsBoss:true,MaxHealth:>0,Attacks.Count:>0}} &&
        (plan.Field.Spawns.Count==1 || FieldWorlds.ThunderPhaseManifest(plan.Field)!=null);

    private object? ThunderFieldDefeat(FieldSpawn spawn,FieldKillView? kill)
    {
        if (kill==null || !InDutyWorld ||
            dutyHost?.Active is not {Duty.Cfc:77,Phase:DutyPhase.Entered} session ||
            !VerifyThunderField(session.Duty)) return null;
        return dutyHost.OnThunderFieldDefeat(session,()=>
            fields.CompleteThunderField(CharacterId,session,spawn,kill,tick));
    }
}
