using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // Only the host may expand a deferred instance roster. Never take the size or
    // job order from a field command, and never persist this as a field preference.
    internal bool TryRecruitDutyParty(string characterId, DutySession duty, IReadOnlyList<string> jobs, long tick)
    {
        if (duty is not { Phase: DutyPhase.Entered, Instance: > 0, Duty.TotalPlayers: 8 } ||
            duty.StartedTick != tick || jobs is not { Count: 7 } ||
            !sessions.TryGetValue(characterId, out var s) || !s.AwaitingDutyParty ||
            s.FullDutyParty != null || s.Companions.Count != 0 || s.Battle != null ||
            s.Territory.Map.Kind != "instance" || s.Territory.Map.TerritoryId != duty.Duty.Territory) return false;

        var leader = runs.GetCharacter(s.Owner, s.Id).Run;
        if (leader is not { Mode: RunMode.Field, Phase: RunPhase.Active } ||
            leader.Id != s.RunId || leader.JobId != s.JobId ||
            leader.PermanentLevelAtEntry < duty.Duty.LevelRequired) return false;
        var plans = CompanionPlanner.PlanFullDuty(catalog, leader.JobId, leader.PermanentLevelAtEntry, duty.Party);
        if (plans == null || !plans.Select(p => p.JobId).SequenceEqual(jobs)) return false;

        s.AwaitingDutyParty = false;
        s.FullDutyParty = duty;
        bool ready = false;
        try
        {
            AddCompanions(s, leader, tick, dutyPlans: plans);
            ready = s.Companions.Select(c => c.JobId).SequenceEqual(jobs) &&
                PartyAlive(characterId) == (8, 8);
            return ready;
        }
        finally
        {
            if (!ready)
            {
                foreach (var companion in s.Companions)
                {
                    s.World.RemoveActor(companion.Id);
                    EndRun(companion.Owner, companion.Id, "duty-party-incomplete");
                }
                s.Companions.Clear();
                s.FullDutyParty = null;
            }
        }
    }
}
