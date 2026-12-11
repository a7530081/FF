using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>
/// Party limit break in the open field (command <c>limit-break</c>, routed by AuthorityHost because the field command
/// switch does not claim it). The session's long-lived CombatWorld holds the shared gauge of the player and companions.
/// </summary>
public sealed partial class FieldWorlds
{
    public CombatCommandResult LimitBreak(string characterId, string abilityId, string? targetId, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s)) throw new RuleException("field-unavailable", "不在野外。");
        s.LastSeen = tick;
        if (tick < s.LoadingUntil) throw new RuleException("field-loading", "區域載入中。");
        if (s.Mount != 0 || s.MountCall is not null || s.Altitude > 0.01) return new(false, "limit-break-mounted");
        return s.World.RequestLimitBreak(s.Id, abilityId, targetId);
    }

    /// <summary>Apply the career's auto limit-break setting to the live field actor (the run copy is updated by RunService).</summary>
    public void SetAutoLimitBreak(string characterId, bool enabled)
    {
        if (sessions.TryGetValue(characterId, out var s)) s.World.SetAutoLimitBreak(s.Id, enabled);
    }
}
