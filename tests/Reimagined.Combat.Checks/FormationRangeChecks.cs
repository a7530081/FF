using Reimagined.Combat;
using Reimagined.Runs;

internal static class FormationRangeChecks
{
    public static void Register(SkillCatalog catalog, Func<RunState> run, Action<string, Action> check)
    {
        var home = new CombatPoint(1, 0);
        var center = new CombatPoint(0, 0);

        CombatWorld Create(double seconds, bool pool = false, ICombatGeometry? geometry = null)
        {
            var attack = new EnemyAttackDefinition("large", TelegraphSeconds: seconds,
                Radius: 16, Damage: 0, DamagePercent: pool ? 0 : 20,
                FirstUseSeconds: .1, RecoverySeconds: 30, TargetsPlayerPosition: false, ActionId: 100,
                PersistentArea: pool ? new AreaEffectDefinition("burn", DurationSeconds: 15,
                    Radius: 16, DamagePerTick: 1, TickSeconds: 1) : null);
            var enemy = new EnemyDefinition("caster", "caster", center, 1000000, true, 30, Attacks: [attack]);
            var world = new CombatWorld(catalog, new EncounterDefinition("large", "large", [enemy]),
                geometry ?? new OpenCombatGeometry());
            world.AddActor("ally", run(), home);
            world.SetAutoCast("ally", false);
            return world;
        }

        bool Evade(CombatWorld world, int ticks)
        {
            bool moved = false;
            for (int i = 0; i < ticks; i++)
            {
                if (world.TryAvoidGround("ally", home)) moved = true;
                else world.SetMoveInput("ally", 0, 0);
                world.Advance();
            }
            return moved;
        }

        check("formation_large_cast_uses_remaining_time_beyond_14m", () =>
        {
            var world = Create(5);
            int initial = world.Snapshot().Actors.Single().Health;
            Evade(world, 410);
            var snapshot = world.Snapshot();
            var ally = snapshot.Actors.Single();
            if (!snapshot.Events.Any(e => e.Kind == "enemy-attack-resolved") ||
                ally.Position.Distance(center) <= 16 || ally.Health != initial)
                throw new InvalidOperationException($"Reachable escape failed at {ally.Position}, hp={ally.Health}");
        });

        check("formation_large_pool_can_escape_after_resolve", () =>
        {
            var world = Create(.25, pool: true);
            world.Advance(150);
            if (world.Snapshot().Areas?.Count != 1)
                throw new InvalidOperationException("Expected one active pool");
            Evade(world, 240);
            if (world.Snapshot().Actors.Single().Position.Distance(center) <= 16)
                throw new InvalidOperationException("Stayed inside 16m pool");
        });

        check("formation_large_cast_rejects_late_or_obstructed_escape", () =>
        {
            foreach (var (world, ticks) in new[] { (Create(5), 240), (Create(5, geometry: new Enclosure()), 120) })
            {
                // First world has less than three seconds left, second has no clear path.
                world.Advance(ticks);
                if (Evade(world, 10) || world.Snapshot().Actors.Single().Position.Distance(home) > .001)
                    throw new InvalidOperationException("Attempted unreachable escape");
            }
        });
    }

    private sealed class Enclosure : ICombatGeometry
    {
        public bool CanStand(CombatPoint p) => p.IsFinite;
        public bool HasLineOfSight(CombatPoint from, CombatPoint to) => from.Distance(to) < 3;
    }
}
