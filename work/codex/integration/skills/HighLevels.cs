using Reimagined.Combat;
using Reimagined.Runs;

// Same loaders as the two hosts. No listener or client is started.
sealed partial class Checks
{
    void HighLevels(SkillCatalog catalog, DirectoryInfo scratch, string mode)
    {
        using var runs = new RunService(catalog, Path.Combine(scratch.FullName, "levels-" + mode + ".json"), saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true, QuestLockInterim = false };
        var gateIds = catalog.Abilities.Select(a => a.RequiredQuestId).Concat(catalog.Kits.Values.SelectMany(k => k.Traits)
            .Select(t => t.RequiredQuestId)).Where(q => q > 0).ToHashSet();
        var count = 0;
        foreach (var id in new[] { "WAR", "MNK", "BLM", "WHM" })
        {
            var job = catalog.Job(id);
            var baseJob = job.BaseJobId!;
            var build = catalog.Builds.First(b => b.JobIds.Contains(id)).Id;
            Operation Op() => new("level-" + ++n, "level-owner", "level-" + id);
            runs.CreateCharacter(Op(), baseJob);
            runs.GrantCareerExperience(Op(), baseJob, Enumerable.Range(1, 99).Sum(l => (long)RunService.CareerExperienceToNext(l)));
            foreach (var flag in job.RequiredUnlocks) runs.GrantUnlockFlag(Op(), flag);
            var eligible = catalog.Abilities.Where(a => RunService.PermanentlyEligible(job, 100, gateIds, a));
            foreach (var gate in eligible.Select(a => a.RequiredQuestId).Concat(catalog.Kits[id].Traits.Select(t => t.RequiredQuestId))
                         .Where(q => q > 0).Distinct()) runs.GrantUnlockFlag(Op(), "jobquest." + gate);
            runs.UnlockJob(Op(), id);
            runs.SelectJob(Op(), id);

            var summaries = new List<string>();
            foreach (var level in new[] { 60, 70, 80, 90, 100 })
            {
                var run = runs.EnterFieldRun(Op(), "high-level-test", build, 987UL, level == 100 ? 0 : level).Run!;
                Check(run.PermanentLevelAtEntry == level, $"{id} failed to sync to {level}.");
                var abilities = run.Abilities.Keys.Select(catalog.Ability).ToList();
                Check(abilities.All(a => a.MinPermanentLevel <= level && (a.RequiredQuestId == 0 ||
                    run.AbilityQuestsAtEntry.Contains(a.RequiredQuestId))), $"{id}/{level} invalid ability grant.");
                var world = Spawn(catalog, run);
                world.SetAutoCast("p", true);
                world.Advance(30 * CombatWorld.TicksPerSecond);
                var events = new List<CombatEvent>();
                world.EventsSince(0, events);
                var choices = events.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p" && e.AbilityId != null)
                    .Select(e => e.AbilityId!).Distinct().ToList();
                Check(choices.All(run.Abilities.ContainsKey), $"{id}/{level} picked an unowned action.");
                Check(events.Any(e => e.Kind == "damage" && e.ActorId == "p" && e.AbilityId != null && run.Abilities.ContainsKey(e.AbilityId)),
                    $"{id}/{level} did not land an owned action in 30 s.");
                static bool Advanced(AbilityDefinition a) => a.MinPermanentLevel >= 60 && a.SourceActionIds.Count > 0;
                var granted = abilities.Count(Advanced);
                var chosen = choices.Select(catalog.Ability).Count(Advanced);
                summaries.Add($"{granted}/{chosen}");
                count++;
                runs.EndFieldRun(Op(), run.Id);
            }
            Console.WriteLine($"MATRIX {mode} {id} {string.Join(" ", summaries)}");
        }
        Console.WriteLine($"PASS {mode} {count} duty-level runs with damage and owned decisions");
    }
}
