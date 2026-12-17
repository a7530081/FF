using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// Offline only. Load the production libraries, never the host or a player profile.
try
{
    foreach (var key in Environment.GetEnvironmentVariables().Keys.OfType<string>()
                 .Where(k => k.StartsWith("OF_", StringComparison.OrdinalIgnoreCase)).ToArray())
        Environment.SetEnvironmentVariable(key, null);
    var output = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Parent!.Parent!;
    if (output.Name != ".artifacts" || output.Parent?.Name != "job-coverage")
        throw new InvalidOperationException("Run via Run-Checks.ps1.");
    string root = Path.GetFullPath(Path.Combine(output.Parent.FullName, "../../../.."));
    var data = Path.Combine(root, "data");
    var jobs = Path.Combine(data, "jobs");
    var temp = output.CreateSubdirectory("synthetic-" + Guid.NewGuid().ToString("N"));
    var quests = QuestCatalog.Load(Path.Combine(data, "original-client", "quests", "playable.json"));
    var profiles = new List<object>();
    foreach (var (key, extended, roles) in new[] {
        ("default", false, false), ("role", false, true), ("four", true, false), ("combined", true, true) })
    {
        Environment.SetEnvironmentVariable("OF_E28_KITS", extended ? "MNK" : null);
        foreach (var name in new[] { "OF_E28_KIT_WAR", "OF_E28_BLM_KIT", "OF_E28_WHM_KIT" })
            Environment.SetEnvironmentVariable(name, extended ? "1" : null);
        Environment.SetEnvironmentVariable("OF_ROLE_ACTIONS", roles ? "1" : null);
        var catalog = JobData.LoadManifest(jobs);
        if (extended && !(E28BlmKit.Apply(catalog, jobs) && E28WhmKit.Apply(catalog, jobs)))
            throw new InvalidDataException($"Cannot apply host overlays in {key}.");
        if (catalog.RoleActionsLoaded != roles) throw new InvalidDataException("Role action switch ignored.");
        var relevant = catalog.Abilities.Select(a => a.RequiredQuestId).Concat(
            catalog.Kits.Values.SelectMany(k => k.Traits).Select(t => t.RequiredQuestId)).Where(q => q > 0).ToHashSet();
        var interim = relevant.Where(q => !quests.Reachable(q)).Order().ToArray();
        var details = new List<object>();
        foreach (var job in catalog.Jobs.Where(j => !j.IsArtisan).OrderBy(j => j.Id, StringComparer.Ordinal))
        {
            try { details.Add(Probe(catalog, job, quests, key, temp, relevant, interim)); }
            catch (Exception ex) { throw new InvalidOperationException($"Profile {key}, job {job.Id}", ex); }
        }
        profiles.Add(new {
            key, roles, extended, details, interim,
            ability = catalog.Abilities.Select(a => new { a.Id, a.MinPermanentLevel, a.SourceActionIds, a.RequiredQuestId }),
            traits = catalog.Kits.Values.SelectMany(k => k.Traits).Select(t => t.RequiredQuestId).Where(q => q > 0).Distinct().Order(),
            jobQuests = catalog.JobQuests.Select(j => j.QuestId).Order(),
            jobIndex = catalog.JobQuestIndex.Select(j => j.JobId).Order(),
        });
        Console.WriteLine($"PASS {key} jobs={details.Count} gates={relevant.Count} interim={interim.Length}");
    }
    var result = new {
        profiles,
        quests = quests.Quests.Keys.Order(),
        reachable = quests.Quests.Keys.Where(quests.Reachable).Order(),
        combatQuests = quests.Quests.Values.Where(q => QuestRules.CategoryJobs.ContainsKey(q.CategoryName)).Select(q => q.Id).Order(),
        categoryJobs = QuestRules.CategoryJobs,
        links = JobData.QuestLockedActions(jobs).ToDictionary(a => a.Id, a => a.UnlockLink)
    };
    File.WriteAllText(Path.Combine(output.FullName, "runtime.json"), JsonSerializer.Serialize(result));
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine(ex);
    return 1;
}

static object Probe(SkillCatalog catalog, JobDefinition job, QuestCatalog quests, string key, DirectoryInfo temp,
                    HashSet<int> relevant, int[] interim)
{
    using var runs = new RunService(catalog, Path.Combine(temp.FullName, key + "-" + job.Id + ".json"), saveMode: SaveMode.Deferred)
        { OriginalKitRuns = true, QuestLockInterim = false };
    runs.AttachQuests(quests);
    if (!runs.QuestLockInterimList().Select(t => t.QuestId).SequenceEqual(interim))
        throw new InvalidDataException("Quest reachability and interim decisions differ.");
    int ordinal = 0;
    Operation Op() => new("job-audit-" + ++ordinal, "synthetic", "career-" + job.Id);
    var baseId = job.BaseJobId ?? job.Id;
    var build = catalog.Builds.First(b => b.JobIds.Contains(job.Id)).Id;
    runs.CreateCharacter(Op(), baseId);
    runs.GrantCareerExperience(Op(), baseId, Enumerable.Range(1, 99).Sum(l => (long)RunService.CareerExperienceToNext(l)));
    if (job.BaseJobId != null)
    {
        foreach (var flag in job.RequiredUnlocks) runs.GrantUnlockFlag(Op(), flag);
        runs.UnlockJob(Op(), job.Id);
        runs.SelectJob(Op(), job.Id);
    }
    var eligible = catalog.Abilities.Where(a => RunService.PermanentlyEligible(job, 100, relevant, a)).ToArray();
    var required = eligible.Select(a => a.RequiredQuestId).Concat(catalog.Kits[job.Id].Traits.Select(t => t.RequiredQuestId))
                           .Where(q => q > 0).Distinct().Order().ToArray();
    var samples = new List<object>();
    void Sample(string gate, int level)
    {
        var run = runs.EnterFieldRun(Op(), "job-audit", build, 987UL, level == 100 ? 0 : level).Run!;
        if (run.PermanentLevelAtEntry != level || run.JobId != job.Id)
            throw new InvalidDataException($"Level or job mismatch {level}.");
        var owned = run.Abilities.Keys.Select(catalog.Ability).ToArray();
        foreach (var a in owned)
            if (a.MinPermanentLevel > level || (a.RequiredQuestId > 0 && !run.AbilityQuestsAtEntry.Contains(a.RequiredQuestId)))
                throw new InvalidDataException($"Unexpected grant {a.Id}, {level}/{gate}.");
        var decisions = new HashSet<string>();
        var landed = new HashSet<string>();
        if (gate == "full")
        {
            var world = new CombatWorld(catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true));
            world.AddActor("p", run, new CombatPoint(0, 0));
            world.SetAutoCast("p", false);
            world.AddEnemy(new EnemyDefinition("dummy", "dummy", new CombatPoint(0, 2), 50_000_000, false, 0, "", [], "inert")
                { Level = level }, "p");
            world.SetTarget("p", "dummy");
            world.SetAutoCast("p", true);
            world.Advance(30 * CombatWorld.TicksPerSecond);
            var events = new List<CombatEvent>();
            world.EventsSince(0, events);
            foreach (var e in events.Where(e => e.ActorId == "p" && e.AbilityId != null))
            {
                if (e.Kind == "strategy-rule") decisions.Add(e.AbilityId!);
                if (e.Kind == "damage" && run.Abilities.ContainsKey(e.AbilityId!)) landed.Add(e.AbilityId!);
            }
            if (!decisions.All(run.Abilities.ContainsKey))
                throw new InvalidDataException($"Strategy used an unowned ability {level}.");
        }
        samples.Add(new {
            gate, level, owned = owned.Select(a => a.Id).Order(StringComparer.Ordinal),
            decisions = decisions.Order(StringComparer.Ordinal), landed = landed.Order(StringComparer.Ordinal),
            gates = run.AbilityQuestsAtEntry.Order()
        });
        runs.EndFieldRun(Op(), run.Id);
    }
    Sample("strict", 100);
    runs.QuestLockInterim = true;
    Sample("interim", 100);
    runs.QuestLockInterim = false;
    foreach (var q in required) runs.GrantUnlockFlag(Op(), "jobquest." + q);
    foreach (var level in new[] { 30, 50, 60, 70, 80, 90, 100 }) Sample("full", level);
    return new {
        job.Id, job.BaseJobId, job.SourceClassJobId, job.PromotionLevel, job.RequiredUnlocks,
        starter = job.StartingTownId != null, required, samples,
        eligible = eligible.Select(a => a.Id).Order(StringComparer.Ordinal)
    };
}
