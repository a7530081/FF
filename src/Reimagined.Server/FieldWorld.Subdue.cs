using System.Numerics;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    internal QuestOutcome? CaptureWild(RunService service,Operation op,string target,int item)
    {
        if(!ReferenceEquals(runs,service) || item<=0 || !sessions.TryGetValue(op.CharacterId,out var s) ||
           s.Owner!=op.OwnerId || s.Battle!=null || s.FullDutyParty!=null || s.AwaitingDutyParty ||
           s.Territory.Map.Kind!="field" || s.DownSince>=0 || s.LastSeen<s.LoadingUntil ||
           s.Mount!=0 || s.MountCall!=null || !s.ById.TryGetValue(target,out var m) ||
           !m.Spawn.IsExpansionObservation || m.State!=MonsterState.Engaged || !s.Engaged.Contains(m) ||
           !s.World.TryGetActor(s.Id,out var at,out var alive,out _) || alive<=0 ||
           !s.World.TryGetEnemy(target,out var where,out var hp,out _) ||
           !FieldCollection.Weakened(hp,m.Spawn.Template.MaxHealth) ||
           !(Vector3.DistanceSquared(ToWorld(at),ToWorld(where))<=36f)) return null;
        var a=m.Spawn;
        int zone=s.Territory.Map.TerritoryId;
        if(FieldCollection.Find(zone,a.BNpcBaseId,a.BNpcNameId,a.Level,item)==null) return null;
        var result=runs.CollectFieldItem(op,zone,a.BNpcBaseId,a.BNpcNameId,a.Level,
            a.InstanceId,m.Generation,item,Guid.NewGuid().ToString("N"));
        if(result.Accepted) Disengage(s,m,s.LastSeen,"captured");
        return result;
    }

    // A subdued target remains dead in combat. Its proof belongs to the
    // triggered placement, never to a reusable monster name or a save file.
    private static TriggeredQuestActor? SubdueTarget(Session s, FieldSpawn spawn)
    {
        if (s.Battle != null || s.FullDutyParty != null || s.Territory.Map.Kind != "field" ||
            s.QuestTriggers is not {} triggers || !triggers.Placed.TryGetValue(spawn, out var target) ||
            !target.Original || target.Spawn is not { SubdueItem: > 0, Label: "msq-field" } spec ||
            spec.TerritoryId != s.Territory.Map.TerritoryId || spec.LayoutInstanceId != spawn.InstanceId ||
            spec.BNpcBaseId != spawn.BNpcBaseId || spec.BNpcNameId != spawn.BNpcNameId ||
            spawn.GroupId != $"quest.{spec.QuestId}" || !spawn.Id.StartsWith($"q{spec.Key}.", StringComparison.Ordinal) ||
            target.Actor is not { State: MonsterState.Dead, Health: 0 } actor || actor.QuestKey != spec.Key ||
            !ReferenceEquals(actor.Spawn, spawn) || !ReferenceEquals(s.ById.GetValueOrDefault(spawn.Id), actor) ||
            !ReferenceEquals(s.QuestMonsters.GetValueOrDefault(spec.Key), actor)) return null;
        return target;
    }

    private static bool ShowSubdue(Session s, Monster actor, long tick)
    {
        if (SubdueTarget(s, actor.Spawn) is not {} target) return false;
        if (target.SubdueClaim is {} claim) return claim.Held;
        // Diff runs every two ticks and snapshots *before* TakeDefeats.
        // Keep the same two-tick window as DefeatWindow and Bridge.Defeated
        // so a fall on an odd tick cannot despawn/recreate the actor.
        return s.Defeats.Recent.Any(k => tick - k.Tick is 0 or 1 && k.MonsterId == actor.Spawn.Id &&
            k.Generation == actor.Generation);
    }

    internal bool IsBatchSubdued(string characterId, string monsterId) =>
        !string.IsNullOrEmpty(characterId) && !string.IsNullOrEmpty(monsterId) &&
        sessions.TryGetValue(characterId, out var s) && s.ById.TryGetValue(monsterId, out var actor) &&
        actor.State == MonsterState.Dead && SubdueTarget(s, actor.Spawn) is {} target &&
        target.SubdueClaim?.Held == true;

    internal bool HoldBatchSubdue(string characterId, FieldDeath death, int item) =>
        item > 0 && death.Spawn is {} spawn && !string.IsNullOrEmpty(characterId) &&
        sessions.TryGetValue(characterId, out var s) &&
        SubdueTarget(s, spawn) is { SubdueClaim: {} proof } target &&
        target.Spawn.SubdueItem == item && proof.Hold(characterId, death, item);

    internal QuestOutcome? TakeBatchSubdue(RunService runs, Operation op, int id, int seq, int row,
        string monsterId, int item)
    {
        if (!ReferenceEquals(this.runs, runs) || item <= 0 || string.IsNullOrEmpty(monsterId) ||
            string.IsNullOrEmpty(op.CharacterId) || !sessions.TryGetValue(op.CharacterId, out var s) ||
            s.Owner != op.OwnerId || s.InCombat || s.Engaged.Count != 0 || s.AwaitingDutyParty ||
            s.Mount != 0 || s.MountCall != null || s.Ruby != null || s.Altitude != 0 ||
            s.DownSince >= 0 || s.LastSeen < s.LoadingUntil || !s.ById.TryGetValue(monsterId, out var actor) ||
            SubdueTarget(s, actor.Spawn) is not { SubdueClaim: { Held: true } claim } target ||
            target.Spawn.QuestId != id || target.Spawn.TodoIndex != seq ||
            target.Spawn.LayoutInstanceId != row || target.Spawn.SubdueItem != item ||
            !s.World.TryGetActor(s.Id, out var at, out var hp, out _) || hp <= 0 ||
            !(Vector3.DistanceSquared(ToWorld(at), s.Feet) <= .000001f) ||
            !(Vector3.DistanceSquared(s.Feet, actor.Position) <= 36f)) return null;

        var death = claim.Death;
        var (kill, spawn) = death;
        if (kill.MonsterId != monsterId || !ReferenceEquals(spawn, actor.Spawn) ||
            !runs.CanBatchSubdue(op, id, seq, kill.TerritoryId, row, spawn.BNpcBaseId, kill.BNpcNameId, kill.Level, item) ||
            !claim.TryTakeExpansionDeath(op.CharacterId, death, item, out var receipt)) return null;
        return runs.BatchDefeat(op, id, seq, kill.TerritoryId, row, spawn.BNpcBaseId, kill.BNpcNameId, kill.Level, receipt, item);
    }
}
