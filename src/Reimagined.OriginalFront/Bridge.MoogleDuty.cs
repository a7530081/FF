using System.Text.Json;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    private FieldWorlds.MoogleDutyPlan? mooglePlan;

    // The preceding escort remains available independently. A bad instance fixture
    // must leave the finder closed, never drop into a catalogue-only completion.
    private bool PrepareMoogleDuty(string project)
    {
        mooglePlan=null;
        if (!QuestTrialIds.Contains(66726) || !QuestRules.MoogleTrial || !DutyCombat || !a.SpawnDataset ||
            Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN")!="1") return false;
        try
        {
            mooglePlan=FieldWorlds.PrepareMoogleDuty(territories,project);
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or
            JsonException or KeyNotFoundException or InvalidOperationException or FormatException or ArgumentException or OverflowException)
        {
            Say($"CFC 66 trial disabled: data or terrain mismatch ({e.GetType().Name})");
            return false;
        }
    }

    private void AttachMoogleDuty(string project)
    {
        if (mooglePlan is not {} plan) return;
        if (!string.Equals(Path.GetFullPath(project),Path.GetFullPath(territories.ProjectRoot),StringComparison.OrdinalIgnoreCase) ||
            dutyHost?.Catalog.Duties.GetValueOrDefault(66) is not {} duty ||
            questHost is not {MoogleEscortReady:true} || quests?.Find(66726) is not {} quest ||
            !QuestRules.MoogleDutyReady(quest) || !fields.InstallMoogleDuty(plan,duty) || !VerifyMoogleField(duty))
        {
            mooglePlan=null;
            Say("CFC 66 trial disabled: escort, quest or field not bound");
            return;
        }
        // The zone label and the live field session must agree. This also prevents
        // an early arrival scene during departure or with the finder still active.
        bool AtField(int zone) => QuestRules.MoogleTrial && territory==zone && !InDuty &&
            fields.Present(CharacterId) && fields.TerritoryOf(CharacterId)==zone &&
            !fields.InInstance(CharacterId) && !fields.HumanDown(CharacterId);
        questHost.MoogleDutyAt=AtField;
        dutyHost.MoogleAtLaunch=()=>AtField(152);
        Say("CFC 66 eight-person local trial: seven courtiers and king; server field evidence required");
    }

    private bool VerifyMoogleField(DutyDef duty) =>
        QuestRules.MoogleTrial && mooglePlan is {} plan &&
        duty is {Cfc:66,Territory:1067,InstanceContentRow:20011,TotalPlayers:8,
            LevelRequired:50,LevelSync:50,UnlockQuest:66726,FieldFinalOnly:true} &&
        duty.MoogleCombat==plan.Target && dutyHost?.EquipmentRefusal!=null &&
        ReferenceEquals(fields.Territories.GetValueOrDefault(1067),plan.Field) &&
        FieldWorlds.MoogleRosterValid(plan.Field);

    private object? MoogleFieldDefeat(FieldSpawn spawn,FieldKillView? kill)
    {
        if (kill==null || !InDutyWorld || territory!=1067 || fields.TerritoryOf(CharacterId)!=1067 ||
            dutyHost?.Active is not {Duty.Cfc:66,Phase:DutyPhase.Entered} session ||
            !VerifyMoogleField(session.Duty) || !ReferenceEquals(spawn,mooglePlan!.Field.Spawns[0])) return null;
        return dutyHost.OnMoogleFieldDefeat(session,()=>
            fields.CompleteMoogleDuty(CharacterId,session,spawn,kill,tick));
    }
}
