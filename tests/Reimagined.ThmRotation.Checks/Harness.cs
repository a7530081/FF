using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// rotation-THM lane harness: an original-kit THM (or BLM) actor at a level, with a chosen set of completed class/job quests, fighting
/// inert dummies under the original-client rules (spec rotations on, movement interrupts hard casts). Headless engineering check only:
/// no client behaviour is claimed from it.
/// </summary>
internal static class Harness
{
    public sealed record Step(long Tick, string Rule, string Ability);
    public sealed record Result(IReadOnlyList<string> Kit, IReadOnlyList<Step> Rules, double IdleSeconds, long Damage,
        IReadOnlyList<CombatEvent> Events);

    /// <summary>THM/BLM class and job quests that gate an action at Lv1-50 (TC Action.UnlockLink, data/original-client/progression/THM.json clientGates).</summary>
    public static readonly int[] GateQuests = [65886, 65889, 66609, 66610, 66611, 66612, 66614];

    static int counter;

    /// <param name="quests">null = every gate quest complete; otherwise exactly these (BLM always needs 66609, the job quest).</param>
    public static Result Drive(SkillCatalog catalog, string job, int level, int[]? quests, int seconds, bool moving = false, int enemies = 1,
        Action<CombatWorld>? setup = null, bool wander = false)   // wander: 2 s walking (alternating direction) then 4 s standing, repeated
    {
        var done = (quests ?? GateQuests).ToHashSet();
        var dir = Directory.CreateTempSubdirectory("thm-rot-");
        try
        {
            var runs = new RunService(catalog, Path.Combine(dir.FullName, "careers.json"), saveMode: SaveMode.Deferred)
                { OriginalKitRuns = true, QuestLockInterim = false };
            var n = 0; var tag = "t" + Interlocked.Increment(ref counter);
            var id = runs.CreateCharacter(new Operation(tag + "-c", "owner-" + tag, "pending-" + tag), "THM", "測試").Career.CharacterId;
            Operation Op() => new(tag + "-" + ++n, "owner-" + tag, id);
            long need = 0;
            for (var l = 1; l < level; l++) need += RunService.CareerExperienceToNext(l);
            if (need > 0) runs.GrantCareerExperience(Op(), "THM", need);
            foreach (var q in done) runs.GrantUnlockFlag(Op(), "jobquest." + q);
            if (job == "BLM") { runs.UnlockJob(Op(), "BLM"); runs.SelectJob(Op(), "BLM"); }
            var build = catalog.Builds.First(b => b.JobIds.Contains(job)).Id;
            var run = runs.EnterFieldRun(Op(), "thm-rotation-field", build, 0x5eedUL + (ulong)level).Run!;
            var world = new CombatWorld(catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true));
            world.AddActor("p", run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
            world.SetAutoCast("p", true);
            for (var i = 0; i < enemies; i++)
            {
                var mob = new EnemyDefinition("mob" + i, "rotation dummy", new CombatPoint(0.8 * i, 16), 50_000_000, false, 0, "", [], "rotation dummy (inert)") { Level = level };
                world.AddEnemy(mob, "p");
            }
            world.SetTarget("p", "mob0");
            setup?.Invoke(world);
            if (moving) world.SetMoveInput("p", 1, 0, true);
            long idle = 0;
            for (var t = 0; t < seconds * CombatWorld.TicksPerSecond; t++)
            {
                if (wander) { var phase = t % (6 * CombatWorld.TicksPerSecond); world.SetMoveInput("p", phase < 2 * CombatWorld.TicksPerSecond ? (t / (6 * CombatWorld.TicksPerSecond) % 2 == 0 ? 1 : -1) : 0, 0, true); }
                world.Advance();
                if (t % 6 == 0) { var me = world.Snapshot().Actors.First(a => a.Id == "p"); if (me.Cast is null && me.NextCastAt <= world.Tick) idle += 6; }
            }
            var events = new List<CombatEvent>(); world.EventsSince(0, events);
            var rules = events.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p").Select(e => new Step(e.Tick, e.Detail, e.AbilityId ?? "")).ToList();
            var damage = events.Where(e => e.Kind == "damage" && e.ActorId == "p").Sum(e => (long)e.Amount);
            runs.Dispose();
            return new Result(run.Abilities.Keys.OrderBy(k => k, StringComparer.Ordinal).ToList(), rules, idle / (double)CombatWorld.TicksPerSecond, damage, events);
        }
        finally { try { dir.Delete(true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
    }
}
