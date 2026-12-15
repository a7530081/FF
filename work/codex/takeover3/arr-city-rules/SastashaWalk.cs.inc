using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static class SastashaWalk
{
    // Live4 front F26816..27165, ms since DutyCommence F26758. Position reports only.
    // Player locations are replayed, not pathfound; only companions walk on server collision.
    private static readonly (int Ms, Vector3 Feet, double Facing)[] Reports =
    [
        (2132, new(373.248f, 46.66f, -225.02f), -0.002),
        (2466, new(373.248f, 46.66f, -225.02f), -0.019),
        (2467, new(373.248f, 46.66f, -225.02f), 0.467),
        (2800, new(373.248f, 46.66f, -225.02f), 0.557),
        (2801, new(373.248f, 46.66f, -225.02f), 0.681),
        (3134, new(373.248f, 46.66f, -225.02f), 0.706),
        (3134, new(373.248f, 46.66f, -225.02f), 0.972),
        (3467, new(373.248f, 46.66f, -225.02f), 1.118),
        (3467, new(373.248f, 46.66f, -225.02f), 1.384),
        (3799, new(373.248f, 46.66f, -225.02f), 1.552),
        (3800, new(373.248f, 46.66f, -225.02f), 1.77),
        (4133, new(373.248f, 46.66f, -225.02f), 1.931),
        (4134, new(373.248f, 46.66f, -225.02f), 2.499),
        (4466, new(373.248f, 46.66f, -225.02f), 2.909),
        (4467, new(373.248f, 46.66f, -225.02f), -2.79),
        (4800, new(373.248f, 46.66f, -225.02f), -2.649),
        (4800, new(373.248f, 46.66f, -225.02f), -2.461),
        (5133, new(373.248f, 46.66f, -225.02f), -2.425),
        (5134, new(373.229f, 46.66f, -225.028f), -1.935),
        (5468, new(372.937f, 46.647f, -225.067f), -1.629),
        (5468, new(371.034f, 46.612f, -225.179f), -1.629),
        (5801, new(370.384f, 46.635f, -225.217f), -1.629),
        (5802, new(369.087f, 46.608f, -225.285f), -1.609),
        (6143, new(368.435f, 46.574f, -225.307f), -1.604),
        (6143, new(367.136f, 46.574f, -225.349f), -1.598),
        (6475, new(366.484f, 46.588f, -225.362f), -1.575),
        (6476, new(365.422f, 46.414f, -225.966f), -1.462),
        (6809, new(364.878f, 46.38f, -226.32f), -1.269),
        (6809, new(363.674f, 46.282f, -226.392f), -0.392),
        (7143, new(363.292f, 46.296f, -226.015f), 0.059),
        (7143, new(363.292f, 46.288f, -225.726f), 0.779),
        (7475, new(363.292f, 46.288f, -225.726f), 0.909),
        (7477, new(363.269f, 46.293f, -225.878f), 0.911),
        (7809, new(363.269f, 46.297f, -226.037f), 0.911),
        (7810, new(363.269f, 46.302f, -226.356f), 0.903),
        (8142, new(363.269f, 46.302f, -226.398f), 0.691),
        (8143, new(363.269f, 46.302f, -226.487f), 0.601),
        (8477, new(363.269f, 46.301f, -226.535f), 0.601),
        (8477, new(363.269f, 46.301f, -226.537f), 1.037),
        (8809, new(363.269f, 46.302f, -226.407f), 1.173),
        (8810, new(363.269f, 46.302f, -226.395f), 0.921),
        (9142, new(363.269f, 46.302f, -226.407f), 0.921),
        (9143, new(363.269f, 46.302f, -226.407f), 0.223),
        (9476, new(363.268f, 46.302f, -226.387f), -0.311),
        (9476, new(363.268f, 46.292f, -225.851f), -1.333),
        (9809, new(363.268f, 46.289f, -225.76f), -1.471),
        (9809, new(363.268f, 46.302f, -226.401f), -1.475),
        (10143, new(363.268f, 46.302f, -226.497f), -0.585),
    ];

    public static void Check(FieldWorlds world, Career career, ref long clock)
    {
        var start = world.View(career,clock) ?? throw new InvalidDataException("No Sastasha field");
        static double Gap(double x,double z,double a,double b) => Math.Sqrt((x-a)*(x-a)+(z-b)*(z-b));
        if (start.TerritoryId!=1036 || start.Companions.Count!=3 || start.InCombat ||
            Gap(start.Self.X,start.Self.Z,373.248,-225.020)>0.5)
            throw new InvalidDataException($"Expected CFC4 entrance, got {start.TerritoryId} ({start.Self.X},{start.Self.Z})");
        var origin=clock;
        var previous=Reports[0].Feet;
        foreach(var (ms,feet,facing) in Reports)
        {
            long due=origin+(long)Math.Round(ms * CombatWorld.TicksPerSecond / 1000.0);
            while(clock<due) world.Tick(++clock);
            if (Gap(feet.X,feet.Z,previous.X,previous.Z)<0.3 && Math.Abs(feet.Y-previous.Y)<0.5)
                world.SyncClientPosition(career.CharacterId,feet,facing);
            else
                world.SyncClientWalk(career.CharacterId,feet,facing,1);
            previous=feet;
        }
        // The last location is still before the lock. Do not continue through it or move the party.
        var end=world.View(career,clock) ?? throw new InvalidDataException("Lost Sastasha field");
        if (end.TerritoryId!=1036 || end.InCombat || end.Companions.Count!=3 ||
            Gap(end.Self.X,end.Self.Z,previous.X,previous.Z)>0.16)
            throw new InvalidDataException("Sastasha entrance replay diverged");
        var lag=new List<string>();
        foreach(var ally in end.Companions)
        {
            var distance=Gap(ally.X,ally.Z,end.Self.X,end.Self.Z);
            Console.WriteLine($"CFC4 follow {career.SelectedJobId}/{ally.JobId} at {ally.X:F3},{ally.Y:F3},{ally.Z:F3} gap={distance:F2}m after {Reports.Length} reports");
            if (!(distance<8)) lag.Add(ally.JobId);
        }
        // Same tolerance as FieldChecks.field_long_walk_on_real_collision_with_per_tick_territory_move.
        if (lag.Count>0) throw new InvalidDataException("Sastasha entrance stalled: "+string.Join(",",lag));
    }
}
