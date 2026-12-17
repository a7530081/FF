using System.Collections.Concurrent;
using Reimagined.Runs;
using Reimagined.Server;

// Synthetic light parties only. Match OriginalFront's default CurrentStats and
// ApplyCompanionStats without food, OF_TEST_GEAR or changes to the inventory.
internal static class DutyStats
{
    private const string Owner = "test-owner";
    private static readonly ConcurrentDictionary<string, (PlayerStatPipeline Pipeline, RecommendedGear Gear)> Tables =
        new(StringComparer.OrdinalIgnoreCase);

    internal static void Apply(string root, RunService s, FieldWorlds world, string actor)
    {
        var (pipeline, recommended) = Tables.GetOrAdd(Path.GetFullPath(root), static path => (
            PlayerStatPipeline.Load(path) ?? throw new InvalidDataException("Missing duty player stats"),
            RecommendedGear.Load(path) ?? throw new InvalidDataException("Missing duty companion equipment")));
        int territory = world.TerritoryOf(actor) ?? throw new InvalidDataException("No duty territory");
        int sync = world.LevelSync.GetValueOrDefault(territory);
        var combat = world.WorldOf(actor);
        var party = combat.Snapshot().Actors;
        if (party.Count != 4 || !party.Any(a => a.Id == actor) || party.Any(a => a.Health <= 0))
            throw new InvalidDataException("Duty stats require the entire living light party before the pull");

        foreach (var member in party)
        {
            bool player = member.Id == actor;
            if (!member.JobWeaponReady)
                throw new InvalidDataException($"No usable weapon for {member.JobId} in {territory}");
            int? entry = player ? combat.ActorRunLevel(member.Id, member.JobId, member.RunId) :
                world.CompanionRunLevel(actor, member.Id, member.JobId, combat, member.RunId);
            if (entry is not > 0 || (sync > 0 && entry > sync))
                throw new InvalidDataException($"Duty {territory}: missing, stale or unsynced run for {member.JobId}");

            int level = Math.Min(entry.Value, 50);
            if (!pipeline.Knows(member.JobId, level))
                throw new InvalidDataException($"No stats for {member.JobId} at {level}");
            PlayerStatsResult stats;
            string gearSource;
            if (player)
            {
                var (gear, tribe) = s.EquippedGear(Owner, actor);
                var equipped = gear.Where(g => g.Condition > 0)
                    .Select(g => (Row: s.FindItem(g.ItemId), g.Hq)).Where(g => g.Row != null)
                    .Select(g => (g.Row!, g.Hq)).ToArray();
                stats = pipeline.Compute(member.JobId, level, tribe, equipped);
                gearSource = $"equipped:{equipped.Length}";
            }
            else
            {
                stats = recommended.Stats(pipeline, member.JobId, level, s.FindItem)
                    ?? throw new InvalidDataException($"No recommended set for {member.JobId} at {level}");
                gearSource = $"recommended:{recommended.For(member.JobId, level)?.SetLevel}";
            }

            if (!combat.SetRealMaxHealth(member.Id, stats.MaxHp, stats.ReferenceHp) ||
                !combat.SetPlayerStats(member.Id, stats.OutputScale, stats.PhysicalTaken, stats.MagicalTaken, stats.GcdFactor))
                throw new InvalidDataException($"Duty stats rejected for {member.JobId}");
            Console.WriteLine(FormattableString.Invariant(
                $"DUTY-STATS zone={territory} job={member.JobId} level={level} sync={sync} gear={gearSource} hp={stats.MaxHp} ref={stats.ReferenceHp} wd={stats.WeaponDamage} out={stats.OutputScale:0.000} phys={stats.PhysicalTaken:0.000} magic={stats.MagicalTaken:0.000} gcd={stats.GcdFactor:0.000}"));
        }
    }
}
