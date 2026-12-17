namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // This is the level used for damage and ability gates. SyncLoadout can advance it
    // while a field visit is in progress, without replacing the actor or its run.
    public int? ActorRunLevel(string id, string job, string? expectedRunId = null) =>
        actors.TryGetValue(id, out var actor) && actor.JobId == job && actor.PermanentLevel > 0 &&
        (expectedRunId is null || actor.RunId == expectedRunId) ? actor.PermanentLevel : null;
}
