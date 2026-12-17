using Reimagined.Combat;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // Recruitment and quest allies can have different owners. Authority for a live
    // companion is membership in the current field session and its combat world.
    internal int? CompanionRunLevel(string leaderId, string id, string job,
        CombatWorld? expectedWorld = null, string? expectedRunId = null)
    {
        if (!sessions.TryGetValue(leaderId, out var session) ||
            (expectedWorld != null && !ReferenceEquals(expectedWorld, session.World)) ||
            !session.Companions.Any(member => member.Id == id && member.JobId == job) ||
            session.World.ActorRunLevel(id, job, expectedRunId) is not int level)
            return null;
        int cap = LevelSync.GetValueOrDefault(session.Territory.Map.TerritoryId);
        return cap > 0 ? Math.Min(level, cap) : level;
    }
}
