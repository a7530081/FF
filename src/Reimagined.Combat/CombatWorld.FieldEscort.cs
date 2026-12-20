using System.Runtime.CompilerServices;
using Reimagined.Runs;

[assembly: InternalsVisibleTo("Reimagined.Server")]

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // One server-created non-party follower per field visit. Normal actors
    // cannot select this speed via AddActor, movement inputs, jobs or gear.
    private ActorState? fieldEscort;
    // Project estimate. The native walker was observed at 6.02-6.26 m/s
    // (docs/original-client-play.md, E18). Do not boost a normal companion.
    private const double EscortSpeed = 6.4;

    internal string? AddFieldEscort(string owner, CombatPoint start, int level, int health)
    {
        if (fieldEscort != null || !actors.TryGetValue(owner, out var leader) ||
            leader.Health <= 0 || leader.BuildId == ArtisanField.VisitId ||
            level < 1 || health is < 1 or > 1_000_000 || !start.IsFinite || !geometry.CanStand(start)) return null;

        var id = "escort-" + Guid.NewGuid().ToString("N");
        // Reuse a valid catalog shell, never the player's skills, stats, gear,
        // career or active run. The identity only lives in this combat world.
        var shell = new RunState
        {
            CharacterId = id, Id = id, Mode = RunMode.Field,
            JobId = leader.JobId, BuildId = leader.BuildId, PermanentLevelAtEntry = level,
            AutoLimitBreak = false
        };
        AddActor(id, shell, start, autoPilot: false, bonusHealth: Math.Clamp(health - 1000, 0, 10000), jobWeaponReady: false);
        SetAutoCast(id, false);
        SetRealMaxHealth(id, health);
        fieldEscort = actors[id];
        return id;
    }
}
