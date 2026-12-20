using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>Transient quest ally. This view is independent of party slots, loot and the companion roster.</summary>
public sealed record FieldEscortView(string Id, string Name, int BNpcBaseId, int BNpcNameId, int Level,
    double X, double Y, double Z, double Facing, int Health, int MaxHealth, int Quest, int Territory, int Placement);

public sealed partial class FieldWorlds
{
    // Local 152/QST_GaiUse116 layout. 4515258 and ENpc 1008276/4491855 overlap.
    // Quest 66726 GetBattleNpcNameId uses BNPCNAME0 (2358) on ENEMY0 in seq 3/4,
    // overriding the legacy spawn table's 2359. ENpc and BNpc have the same TC name.
    private sealed class MoogleGuard(string actor, Vector3 feet, long tick)
    {
        internal const int Quest = 66726, Zone = 152, Layout = 4515258, Level = 50;
        internal static readonly Vector3 Start = new(-542.9019f, 11.4248f, 62.269f);
        // Only 2003347/4550125 records escort arrival. The separate 2003046 switch
        // is less than 2 cm away. QuestHost must check both object and instance.
        internal static readonly Vector3 End = new(-318.6156f, 12.2549f, -35.033f);
        // Estimated following limits. Use the existing 6 m interaction bound and
        // the 25 m companion catch-up distance, but lose the escort there.
        internal const float Reach = 6, Leash = 25;
        internal readonly string Actor = actor;
        internal Vector3 Feet = feet;
        internal long Tick = tick;
        internal double Facing = -.11594;
    }

    public string? BeginMoogleEscort(string characterId)
    {
        if (Environment.GetEnvironmentVariable("OF_MOOGLE_ESCORT") != "1" ||
            !sessions.TryGetValue(characterId, out var s) || s.Guard != null || s.Battle != null ||
            s.Territory.Map.TerritoryId != MoogleGuard.Zone || s.Territory.Map.BgName != "f1f2" ||
            !(Vector3.Distance(s.Feet, MoogleGuard.Start) <= MoogleGuard.Reach) || s.Altitude > .01 ||
            !s.World.TryGetActor(s.Id, out _, out var hp, out _) || hp <= 0) return null;
        // A new attempt can be reserved just before the seq 3 -> 4 mutation.
        // QuestHost cancels it if the matching binding is refused.
        var career = runs.GetCharacter(s.Owner, s.Id).Career;
        if (career.ClientQuests is not { } log || log.Completed.Contains(MoogleGuard.Quest) ||
            log.Active.GetValueOrDefault(MoogleGuard.Quest) is not { Seq: 3 or 4 } current ||
            current.Counters.GetValueOrDefault("UI8AL") != 0) return null;
        var floor = FieldTerritory.Stand(s.Territory.Map.Collision, MoogleGuard.Start, 2, 2);
        if (floor is not { } start || !(Vector3.Distance(start, MoogleGuard.Start) <= 3)) return null;
        // Level is from the layout. Health follows the project's field curve,
        // not a measured HP value for this friendly actor.
        var max = monsterHpV3?.Health(MoogleGuard.Level) ?? FieldMonsterRules.FieldHealth(monsterHp, MoogleGuard.Level);
        var actor = s.World.AddFieldEscort(s.Id, ToCombat(start), MoogleGuard.Level, max);
        if (actor == null) return null;
        s.Guard = new MoogleGuard(actor, start, s.World.Tick);
        if (ObserveMoogle(s, out _, out _)) return actor;
        return null;
    }

    public void EndMoogleEscort(string characterId, string? actorId = null)
    {
        if (sessions.TryGetValue(characterId, out var s) && s.Guard is { } g &&
            (actorId == null || actorId == g.Actor)) RemoveMoogle(s);
    }

    private static void RemoveMoogle(Session s)
    {
        if (s.Guard is not { } g) return;
        s.Guard = null;
        if (s.World.TryGetActor(g.Actor, out _, out _, out _)) s.World.RemoveActor(g.Actor);
    }

    public (bool Alive, bool Arrived, Vector3? Position) MoogleEscortStatus(string characterId, string actorId)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Guard is not { } g ||
            g.Actor != actorId || !ObserveMoogle(s, out _, out _)) return (false, false, null);
        return (true, Vector3.Distance(g.Feet, MoogleGuard.End) <= MoogleGuard.Reach, g.Feet);
    }

    public FieldEscortView? MoogleEscortView(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Guard is not { } g ||
            !ObserveMoogle(s, out var hp, out var max)) return null;
        return new(g.Actor, "咕波洛・叩普", 2482, 2358, MoogleGuard.Level, g.Feet.X, g.Feet.Y, g.Feet.Z,
            g.Facing, hp, max, MoogleGuard.Quest, MoogleGuard.Zone, MoogleGuard.Layout);
    }

    // Check both sides of each simulation step. Never carry forward a stale
    // arrival bit and never re-place a guard to recover a missed or warped step.
    private static bool ObserveMoogle(Session s, out int hp, out int max)
    {
        hp = max = 0;
        if (s.Guard is not { } g) return false;
        if (s.World.TryGetActor(g.Actor, out var p, out hp, out max) && hp > 0 &&
            s.World.TryGetActor(s.Id, out _, out var leaderHp, out _) && leaderHp > 0 &&
            s.Territory.Map.TerritoryId == MoogleGuard.Zone && s.Battle == null && s.Altitude <= .01)
        {
            var at = ToWorld(p);
            var delta = at - g.Feet;
            var dt = s.World.Tick - g.Tick;
            // The grounded mover may adjust Y when taking a step or sliding.
            // A change of position outside a simulation tick is not a walk.
            if (Vector3.Distance(s.Feet, at) <= MoogleGuard.Leash &&
                (dt == 0 && delta.LengthSquared() <= 0.0001f ||
                 dt == 1 && Planar(at, g.Feet) <= .25 && Math.Abs(delta.Y) <= 2))
            {
                if (Math.Abs(delta.X) + Math.Abs(delta.Z) > .0001) g.Facing = Math.Atan2(delta.X, delta.Z);
                g.Feet = at;
                g.Tick = s.World.Tick;
                return true;
            }
        }
        RemoveMoogle(s);
        return false;
    }

    private static void SteerMoogle(Session s)
    {
        if (s.Guard is not { } g || !ObserveMoogle(s, out _, out _)) return;
        // Same A* steering, ground collision, no-drop and immobilization checks as
        // the party navigator, without its mount/stranding teleport fallback.
        s.World.MoveToFormation(g.Actor, ToCombat(s.Feet));
    }
}
