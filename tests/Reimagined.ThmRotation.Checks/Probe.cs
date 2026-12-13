using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>Manual probe: &lt;project&gt; probe JOB LEVEL all|none|q1,q2 SECONDS [move|still|wander] [ENEMIES]. Prints the rule trace.</summary>
static class Probe
{
    public static int Run(SkillCatalog catalog, string[] args)
    {
        var job = args[2]; var level = int.Parse(args[3]); var quests = args[4]; var seconds = int.Parse(args[5]);
        var mode = args.Length > 6 ? args[6] : "still"; var count = args.Length > 7 ? int.Parse(args[7]) : 1;
        var r = Harness.Drive(catalog, job, level, quests == "all" ? null : quests == "none" ? [] : quests.Split(',').Select(int.Parse).ToArray(),
            seconds, mode == "move", count, wander: mode == "wander");
        Console.WriteLine("kit: " + string.Join(",", r.Kit));
        foreach (var e in r.Rules) Console.WriteLine($"{e.Tick / 60.0,7:F2} {e.Rule,-40} {e.Ability}");
        Console.WriteLine("idle gcd s: " + r.IdleSeconds.ToString("F2") + "  damage: " + r.Damage);
        return 0;
    }
}
