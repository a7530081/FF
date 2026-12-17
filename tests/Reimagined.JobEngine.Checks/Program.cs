using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;

// Job engine checks: data validation, level rule, sheet anchors, weaving, combos, gauges, planner, per-job fights,
// companions, draft legality, no-chore choices and the save migration (on a copy). Engineering evidence only.
var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var dataDir = Path.Combine(project, "data/jobs");
var catalog = JobData.LoadManifest(dataDir);
var checks = new List<object>();
var failed = 0;
var scratch = Path.Combine(Path.GetTempPath(), "jobengine-checks-" + Environment.ProcessId);
Directory.CreateDirectory(scratch);

void Require(bool condition, string detail) { if (!condition) throw new InvalidOperationException(detail); }
void Check(string name, Action test)
{
    try { test(); checks.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
    catch (Exception error) { failed++; checks.Add(new { name, passed = false, error = error.Message }); Console.WriteLine("FAIL " + name + " " + error.Message); }
}

// ---------- helpers ----------
var generated = new Dictionary<string, Dictionary<int, JsonElement>>(StringComparer.Ordinal);
Dictionary<int, JsonElement> Generated(string job)
{
    if (generated.TryGetValue(job, out var found)) return found;
    var path = Path.Combine(dataDir, "generated", job.ToLowerInvariant(), "actions.json");
    var map = new Dictionary<int, JsonElement>();
    if (File.Exists(path))
        foreach (var a in JsonDocument.Parse(File.ReadAllText(path)).RootElement.GetProperty("actions").EnumerateArray())
            map[a.GetProperty("id").GetInt32()] = a.Clone();
    return generated[job] = map;
}
int? SheetLevel(JobDefinition job, AbilityDefinition ability)
{
    foreach (var id in ability.SourceActionIds)
        foreach (var j in new[] { job.Id, job.BaseJobId }.OfType<string>())
            if (Generated(j).TryGetValue(id, out var a) && a.GetProperty("sheet").GetProperty("unlockLevel").ValueKind == JsonValueKind.Number)
                return Math.Max(1, a.GetProperty("sheet").GetProperty("unlockLevel").GetInt32());
    return null;
}
bool InKit(JobDefinition job, AbilityDefinition a) => job.CanUseClassSkill(a) &&
    (job.AllowedSkillIds.Contains(a.Id) || job.CoreAbilityIds.Contains(a.Id) || job.RequiredRoleAbilityIds.Contains(a.Id)) && a.Category != AbilityCategory.Limit;
RunState Kit(string jobId, int level, string id = "main")
{
    var build = catalog.Builds.First(b => b.JobIds.Contains(jobId));
    return Golden.FullKit(catalog, jobId, build.Id, level, true, id);
}
EncounterDefinition Boss(bool attacks = false, int health = 5_000_000) => new("checks-boss", "Checks boss",
    [new EnemyDefinition("boss", "Checks boss", new CombatPoint(0, 2.5), health, true, 100,
        Attacks: attacks ? [new EnemyAttackDefinition("slam", "circle", 2, 4, Damage: 90, RecoverySeconds: 3),
            new EnemyAttackDefinition("bolt", "single", 2, 2, Damage: 120, RecoverySeconds: 3, DamageKind: "magical")] : [])]);
List<CombatEvent> Events(CombatWorld world) { var list = new List<CombatEvent>(); world.EventsSince(0, list); return list; }

// ---------- validation failures ----------
string CopyData(Action<string> mutate)
{
    var dir = Path.Combine(scratch, "data-" + Guid.NewGuid().ToString("N")[..8]);
    foreach (var file in Directory.EnumerateFiles(dataDir, "*", SearchOption.AllDirectories))
    {
        var rel = Path.GetRelativePath(dataDir, file);
        if (rel.StartsWith("generated" + Path.DirectorySeparatorChar) && !rel.EndsWith("actions.json") && !rel.EndsWith("traits.json")) continue;
        if (rel.StartsWith("rotations")) continue;
        Directory.CreateDirectory(Path.GetDirectoryName(Path.Combine(dir, rel))!);
        File.Copy(file, Path.Combine(dir, rel));
    }
    mutate(dir);
    return dir;
}
void EditJson(string path, Action<JsonNode> edit)
{
    var node = JsonNode.Parse(File.ReadAllText(path))!;
    edit(node);
    File.WriteAllText(path, node.ToJsonString(new JsonSerializerOptions { WriteIndented = false }));
}
string LoadError(string dir)
{
    try { JobData.LoadManifest(dir); return ""; }
    catch (JobDataException e) { return string.Join("\n", e.Errors); }
    catch (InvalidDataException e) { return e.Message; }
}
Check("validation_rejects_an_empty_draft_pool", () =>
{
    var dir = CopyData(d => EditJson(Path.Combine(d, "curated/cnj.json"), n => n["draftPool"]!["entries"] = new JsonArray()));
    var error = LoadError(dir);
    Require(error.Contains("E-pool-empty") || error.Contains("E-pool-undeclared"), "empty pool accepted: " + error);
});
Check("validation_rejects_an_unknown_gameplay_key", () =>
{
    var dir = CopyData(d => EditJson(Path.Combine(d, "gladiator-starter.json"), n => n["abilities"]![0]!["gameplay"]!["teleportBehindTarget"] = true));
    Require(LoadError(dir).Contains("E-handler"), "unknown key accepted");
});
Check("validation_rejects_a_value_that_disagrees_with_the_sheet", () =>
{
    var dir = CopyData(d => EditJson(Path.Combine(d, "gladiator-starter.json"), n => n["abilities"]![0]!["gameplay"]!["potency"] = 999));
    Require(LoadError(dir).Contains("E-value"), "bad potency accepted");
});
Check("validation_rejects_a_strategy_rule_for_an_ability_the_job_cannot_use", () =>
{
    var dir = CopyData(d => EditJson(Path.Combine(d, "strategies/gla.json"), n => n["brackets"]![0]!["steps"]!.AsArray()
        .Add(new JsonObject { ["id"] = "bad", ["do"] = new JsonArray("war.inner_beast") })));
    Require(LoadError(dir).Contains("E-strategy-ability"), "foreign ability accepted");
});

// ---------- level rule: usable/offerable == sheet for every job and level ----------
Check("every_job_kit_and_draft_pool_opens_exactly_at_the_sheet_level_1_to_100", () =>
{
    var problems = new List<string>();
    foreach (var job in catalog.Jobs)
    {
        var kit = catalog.Abilities.Where(a => InKit(job, a)).ToList();
        for (var level = 1; level <= 100; level++)
        {
            var usable = kit.Where(a => a.MinPermanentLevel <= level).Select(a => a.Id).ToHashSet();
            var sheet = kit.Where(a => (SheetLevel(job, a) ?? a.MinPermanentLevel) <= level).Select(a => a.Id).ToHashSet();
            if (!usable.SetEquals(sheet)) problems.Add($"{job.Id} L{level}: +{string.Join(',', usable.Except(sheet))} -{string.Join(',', sheet.Except(usable))}");
            var offerable = (job.DraftPoolIds ?? []).Select(catalog.Ability).Where(a => a.MinPermanentLevel <= level).Select(a => a.Id);
            foreach (var id in offerable.Where(id => !sheet.Contains(id))) problems.Add($"{job.Id} L{level}: offerable {id} above sheet level");
        }
    }
    Require(problems.Count == 0, string.Join("; ", problems.Take(8)));
});
Check("quest_gated_abilities_match_the_sheet_and_open_only_after_their_quest_1_to_100", () =>
{
    // Sheet gates (TC Action.UnlockLink via the acquisition audit) for the implemented jobs; sheet values win over the guide page.
    // The checked-in projection is an independent historical baseline. Do not regenerate it from the code under test.
    var historical = Path.Combine(project, "evidence/jobs/quest-gates-applied.json");
    var reference = Path.Combine(project, "tests/Reimagined.JobEngine.Checks/quest-gates.json");
    var applied = JsonDocument.Parse(File.ReadAllText(reference)).RootElement;
    Require(applied.GetProperty("gates").GetArrayLength() == 37 &&
        applied.GetProperty("questGatedTraits").GetProperty("traits").GetArrayLength() == 32, "incomplete gate baseline");
    if (File.Exists(historical))
    {
        var original = JsonDocument.Parse(File.ReadAllText(historical)).RootElement;
        static IEnumerable<(string?, int)> Actions(JsonElement row) =>
            row.GetProperty("gates").EnumerateArray().Select(g => (g.GetProperty("abilityId").GetString(), g.GetProperty("requiredQuestId").GetInt32()))
                .OrderBy(t => t.Item1, StringComparer.Ordinal).ThenBy(t => t.Item2);
        static IEnumerable<(int, int)> Traits(JsonElement row) =>
            row.GetProperty("questGatedTraits").GetProperty("traits").EnumerateArray()
                .Select(g => (g.GetProperty("traitId").GetInt32(), g.GetProperty("questId").GetInt32())).Order();
        Require(Actions(original).SequenceEqual(Actions(applied)) && Traits(original).SequenceEqual(Traits(applied)),
            "historical quest gates disagree with the test baseline");
    }
    var quests = JsonDocument.Parse(File.ReadAllText(Path.Combine(dataDir, "job-quests.json"))).RootElement.GetProperty("jobQuests")
        .EnumerateArray().ToDictionary(q => q.GetProperty("questId").GetInt32(), q => q.Clone());
    var problems = new List<string>();
    var gates = applied.GetProperty("gates").EnumerateArray().ToDictionary(g => g.GetProperty("abilityId").GetString()!, g => g.GetProperty("requiredQuestId").GetInt32());
    foreach (var (id, quest) in gates)
    {
        var ability = catalog.Abilities.FirstOrDefault(a => a.Id == id);
        if (ability is null) { problems.Add(id + " missing"); continue; }
        if (ability.RequiredQuestId != quest) problems.Add($"{id} requiredQuestId {ability.RequiredQuestId} != sheet {quest}");
        if (!quests.TryGetValue(quest, out var q)) { problems.Add($"{id}: quest {quest} not in the chain"); continue; }
        if (q.GetProperty("requiredLevel").GetInt32() > ability.MinPermanentLevel) problems.Add($"{id}: quest {quest} level above the skill level");
        if (!q.TryGetProperty("issuer", out var issuer) || issuer.GetProperty("id").GetInt32() <= 0) problems.Add($"{id}: quest {quest} has no issuer");
    }
    // E22 original-quest-lock-v1: every gate comes from the sheet (JobData.ApplyQuestLocks). A sheet gate whose quest is not in the rules-route
    // chain is allowed and reported (the skill is unobtainable on the rules route until that quest is added: recorded gap).
    var sheetLinks = JobData.QuestLockedActions(dataDir).ToDictionary(x => x.Id, x => x.UnlockLink);
    var outsideChain = new List<string>();
    foreach (var a in catalog.Abilities.Where(a => a.RequiredQuestId != 0 && !gates.ContainsKey(a.Id)))
        if (!quests.ContainsKey(a.RequiredQuestId))
        {
            if (a.SourceActionIds.Count > 0 && sheetLinks.GetValueOrDefault(a.SourceActionIds[0]) == a.RequiredQuestId) outsideChain.Add($"{a.Id}:{a.RequiredQuestId}");
            else problems.Add($"{a.Id}: extra gate {a.RequiredQuestId} not in the chain and not the sheet UnlockLink");
        }
    if (outsideChain.Count > 0) Console.WriteLine("  sheet quest gates outside the rules chain (gap): " + string.Join(", ", outsideChain));
    var none = new HashSet<int>();
    var all = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q != 0).ToHashSet();
    var lockedCount = 0;
    foreach (var job in catalog.Jobs)
    {
        var kit = catalog.Abilities.Where(a => InKit(job, a)).ToList();
        for (var level = 1; level <= 100; level++)
        {
            foreach (var a in kit)
            {
                var levelReached = (SheetLevel(job, a) ?? a.MinPermanentLevel) <= level;
                var without = RunService.PermanentlyEligible(job, level, none, a);
                var with = RunService.PermanentlyEligible(job, level, all, a);
                if (with != levelReached) problems.Add($"{job.Id} L{level} {a.Id}: with quests {with} vs sheet level {levelReached}");
                if (without != (levelReached && a.RequiredQuestId == 0)) problems.Add($"{job.Id} L{level} {a.Id}: without quests {without}");
                if (levelReached && !without) lockedCount++;
                // a single missing quest locks only its own skills
                if (a.RequiredQuestId != 0 && levelReached)
                {
                    var allButOne = new HashSet<int>(all); allButOne.Remove(a.RequiredQuestId);
                    if (RunService.PermanentlyEligible(job, level, allButOne, a)) problems.Add($"{job.Id} L{level} {a.Id}: open without its quest");
                }
            }
        }
    }
    var traits = applied.GetProperty("questGatedTraits");
    foreach (var kit in catalog.Kits.Values)
        foreach (var t in kit.Traits)
            foreach (var g in traits.GetProperty("traits").EnumerateArray().Where(g => g.GetProperty("traitId").GetInt32() == t.TraitId))
                if (t.RequiredQuestId != g.GetProperty("questId").GetInt32()) problems.Add($"trait {t.TraitId} gate {t.RequiredQuestId} != sheet {g.GetProperty("questId").GetInt32()}");
    Require(gates.Count >= 37 && lockedCount > 0, $"gates {gates.Count}, locked {lockedCount}");
    Require(problems.Count == 0, string.Join("; ", problems.Take(8)));
});
Check("every_starting_class_has_a_usable_level_one_action", () =>
{
    foreach (var job in catalog.Jobs.Where(j => j.BaseJobId is null))
    {
        var run = Kit(job.Id, 1);
        var world = new CombatWorld(catalog, Boss());
        world.AddActor("main", run, new CombatPoint(0, 0), autoPilot: true);
        world.Advance(600);
        Require(Events(world).Any(e => e.Kind == "damage" && e.ActorId == "main"), job.Id + " dealt no damage at Lv1");
    }
});

// ---------- sheet anchors ----------
Check("per_level_potencies_match_tc_sheet_anchors", () =>
{
    void Anchor(string job, string ability, string key, int level, double expected)
    {
        var value = catalog.TryLevelValue(job, ability, key, level, out var v) ? v : Gameplay(ability, key);
        Require(Math.Abs(value - expected) < 1e-6, $"{job} {ability} {key}@{level} = {value}, sheet {expected}");
    }
    double Gameplay(string id, string key) => catalog.Ability(id).Gameplay.TryGetProperty(key, out var p) ? p.GetDouble() : double.NaN;
    Anchor("MRD", "mrd.heavy_swing", "potency", 1, 150);
    Anchor("MRD", "mrd.maim", "comboPotency", 4, 250);
    Anchor("MRD", "mrd.storm_eye", "comboPotency", 50, 380);
    Anchor("WAR", "war.inner_beast", "potency", 35, 330);
    Anchor("CNJ", "cnj.cure", "healPotency", 2, 450);
    Anchor("CNJ", "cnj.medica", "healPotency", 10, 300);
    Anchor("WHM", "whm.afflatus_solace", "healPotency", 52, 700);
    Anchor("GLA", "gla.rage_of_halone", "comboPotency", 26, 330);
    Anchor("BRD", "brd.empyreal_arrow", "potency", 54, 240);
});

// Base-class actions whose level brackets the sheet only states in the advanced job's copy (the conditions test the job id):
// after promotion the engine must resolve the job's copy, before promotion the class's copy. One action per implemented job,
// at the level just below a bracket and at the bracket. Also the actual damage of one hit for GLA/PLD 先鋒劍 at Lv84.
var bracketReport = new List<object>();
Check("base_class_actions_use_the_job_copy_after_promotion_and_the_class_copy_before", () =>
{
    var problems = new List<string>();
    foreach (var job in catalog.Jobs.Where(j => j.BaseJobId is not null && catalog.Jobs.Any(c => c.Id == j.BaseJobId)))
    {
        var cls = job.BaseJobId!;
        var picked = catalog.LevelValueTables
            .Where(e => e.Key.Job == job.Id && catalog.Ability(e.Key.Ability).JobIds.Contains(cls))
            .SelectMany(e => e.Value.Select(k => (Ability: catalog.Ability(e.Key.Ability), Key: k.Key, Levels: k.Value)))
            .Select(x => (x.Ability, x.Key, x.Levels, Bracket: x.Levels.Keys.FirstOrDefault(l => l > x.Ability.MinPermanentLevel &&
                SkillCatalog.At(x.Levels, l) != SkillCatalog.At(x.Levels, l - 1))))
            .Where(x => x.Bracket > 0).OrderBy(x => x.Ability.SourceActionIds.FirstOrDefault()).ThenBy(x => x.Key, StringComparer.Ordinal).FirstOrDefault();
        if (picked.Ability is null) { bracketReport.Add(new { job = job.Id, cls, example = (string?)null, note = "no base-class action of this job has a job-only level bracket in the sheet" }); continue; }
        var (ability, key, levels, bracket) = picked;
        double Resolve(string jobId, int level) => catalog.TryLevelValue(jobId, ability.Id, key, level, out var v) ? v
            : ability.Gameplay.TryGetProperty(key, out var flat) && flat.ValueKind == JsonValueKind.Number ? flat.GetDouble() : double.NaN;
        var jobBelow = Resolve(job.Id, bracket - 1); var jobAt = Resolve(job.Id, bracket);
        var classBelow = Resolve(cls, bracket - 1); var classAt = Resolve(cls, bracket);
        var classTable = catalog.LevelValueTables.GetValueOrDefault((cls, ability.Id))?.GetValueOrDefault(key);
        var classExpected = classTable is not null && SkillCatalog.At(classTable, bracket) is { } c ? c
            : ability.Gameplay.TryGetProperty(key, out var f) && f.ValueKind == JsonValueKind.Number ? f.GetDouble() : double.NaN;
        if (jobAt != levels[bracket] || jobBelow != SkillCatalog.At(levels, bracket - 1)) problems.Add($"{job.Id} {ability.Id}.{key}: job copy not used ({jobBelow}/{jobAt})");
        if (classAt != classExpected) problems.Add($"{cls} {ability.Id}.{key}@{bracket}: {classAt}, class copy says {classExpected}");
        bracketReport.Add(new { job = job.Id, cls, ability = ability.Id, sourceActionId = ability.SourceActionIds.FirstOrDefault(), key, bracket,
            jobBelow, jobAt, classBelow, classAt, classHasOwnBracket = classTable?.ContainsKey(bracket) ?? false });
    }
    // Engine path: one real hit of 先鋒劍 (9) at Lv84 by a GLA and by a PLD against the same target.
    double Hit(string jobId)
    {
        var world = new CombatWorld(catalog, Boss());
        var build = catalog.Builds.First(b => b.JobIds.Contains(jobId));
        var run = new RunState { Id = "b-" + jobId, CharacterId = "b-" + jobId, JobId = jobId, BuildId = build.Id, PermanentLevelAtEntry = 84 };
        run.Abilities["gla.fast_blade"] = 1;
        world.AddActor("p", run, new CombatPoint(0, 1));
        world.SetAutoCast("p", false);
        world.SetTarget("p", "boss");
        Require(world.RequestAbility("p", "gla.fast_blade").Accepted, jobId + " could not use fast blade");
        for (var i = 0; i < 60 && !Events(world).Any(e => e.Kind == "damage" && e.ActorId == "p"); i++) world.Advance(1);
        return Events(world).First(e => e.Kind == "damage" && e.ActorId == "p").Amount;
    }
    var gla = Hit("GLA"); var pld = Hit("PLD");
    bracketReport.Add(new { engineHit = "gla.fast_blade Lv84", gla, pld, ratio = Math.Round(pld / gla, 3), sheetRatio = Math.Round(200.0 / 150, 3) });
    if (Math.Abs(pld / gla - 200.0 / 150) > 0.05) problems.Add($"engine hit ratio PLD/GLA {pld}/{gla}, sheet 200/150");
    var reportDir = args.Contains("--isolated") ? Path.Combine(AppContext.BaseDirectory, "reports") :
        Path.Combine(project, "evidence/jobs");
    Directory.CreateDirectory(reportDir);
    File.WriteAllText(Path.Combine(reportDir, "level-bracket-job-copy.json"),
        JsonSerializer.Serialize(new { scope = "engineering check: TryLevelValue (Kit.cs Value) and one engine hit; not a client or play check", rows = bracketReport },
            new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
    Require(problems.Count == 0, string.Join("; ", problems));
});

// ---------- weaving, combo, resources, planner ----------
Check("weaving_uses_ogcds_between_gcds_without_clipping", () =>
{
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("main", Kit("WAR", 50), new CombatPoint(0, 0), autoPilot: true);
    world.Advance(60 * 40);
    var events = Events(world).Where(e => e.ActorId == "main").ToList();
    var gcdTicks = events.Where(e => e.Kind == "cast-started" && !catalog.Ability(e.AbilityId!).Gameplay.TryGetProperty("ogcd", out _))
        .Select(e => e.Tick).ToList();
    var weaves = events.Count(e => e.Kind == "utility-used" && catalog.Ability(e.AbilityId!).Gameplay.TryGetProperty("ogcd", out _));
    Require(weaves >= 3, "only " + weaves + " oGCDs woven");
    var gaps = gcdTicks.Zip(gcdTicks.Skip(1), (a, b) => b - a).ToList();
    Require(gaps.Count > 10 && gaps.Skip(1).All(g => g == 150), "GCD cadence clipped: " + string.Join(',', gaps.Distinct()));
});
Check("combo_bonus_applies_inside_the_window_and_is_lost_after_it", () =>
{
    int MaimDamage(int waitTicks)
    {
        var run = new RunState { Id = "c", CharacterId = "c", JobId = "MRD", BuildId = "mrd.foundation", PermanentLevelAtEntry = 10 };
        run.Abilities["mrd.heavy_swing"] = 1; run.Abilities["mrd.maim"] = 1;
        var world = new CombatWorld(catalog, Boss());
        world.AddActor("main", run, new CombatPoint(0, 0));
        world.SetAutoCast("main", false);
        world.SetTarget("main", "boss");
        Require(world.RequestAbility("main", "mrd.heavy_swing", "boss").Accepted, "heavy swing refused");
        world.Advance(waitTicks);
        var maim = world.RequestAbility("main", "mrd.maim", "boss");
        Require(maim.Accepted, "maim refused " + maim.Reason + " after " + waitTicks);
        world.Advance(5);
        return Events(world).Last(e => e.Kind == "damage" && e.AbilityId == "mrd.maim").Amount;
    }
    var inside = MaimDamage(160); var after = MaimDamage(60 * 31);
    Require(inside > after * 2, $"combo {inside} vs expired {after}");
});
Check("gauges_fill_spend_and_appear_in_the_snapshot_resources_view", () =>
{
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("war", Kit("WAR", 50, "war"), new CombatPoint(0, 0), autoPilot: true);
    world.Advance(60 * 30);
    var events = Events(world);
    Require(events.Any(e => e.ActorId == "war" && e.AbilityId == "war.inner_beast"), "inner beast never spent gauge");
    Require(world.Snapshot().Actors.Single(a => a.Id == "war").Resources!.ContainsKey("beastGauge"), "no beastGauge resource view");
    var whm = new CombatWorld(catalog, Boss());
    var healer = Kit("WHM", 52, "whm");
    whm.AddActor("whm", healer, new CombatPoint(0, 0), autoPilot: true);
    whm.Advance(60 * 70);
    var lily = whm.Snapshot().Actors.Single(a => a.Id == "whm").Resources!["lily"];
    Require(lily.Value == 3 && lily.Maximum == 3, $"lilies {lily.Value}/{lily.Maximum} after 70 s in combat");
    var low = new CombatWorld(catalog, Boss());
    low.AddActor("whm", Kit("WHM", 51, "whm"), new CombatPoint(0, 0), autoPilot: true);
    low.Advance(60 * 30);
    Require(!low.Snapshot().Actors.Single(a => a.Id == "whm").Resources!.TryGetValue("lily", out var none) || none.Maximum == 0, "lily gauge before Lv52");
});
Check("planner_follows_data_priority_spending_gauge_before_fillers", () =>
{
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("main", Kit("WAR", 50), new CombatPoint(0, 0), autoPilot: true);
    world.Advance(60 * 20);
    var rules = Events(world).Where(e => e.Kind == "strategy-rule").Select(e => e.Detail).ToHashSet();
    Require(rules.Contains("gauge.infuriate") && rules.Contains("gauge.inner-beast"), "rules fired: " + string.Join(',', rules));
});

// ---------- per-job scripted fights, solo and with companions ----------
foreach (var job in catalog.Jobs.Where(j => catalog.Builds.Any(b => b.JobIds.Contains(j.Id))))
foreach (var level in new[] { Math.Max(1, job.PromotionLevel), 50 }.Distinct())
{
    Check($"scripted_fight_{job.Id.ToLowerInvariant()}_lv{level}_solo_and_with_companions", () =>
    {
        foreach (var party in new[] { false, true })
        {
            var world = new CombatWorld(catalog, Boss(attacks: true, health: 400_000));
            world.AddActor("main", Kit(job.Id, level), new CombatPoint(0, 0), autoPilot: true);
            if (party)
                foreach (var (plan, i) in CompanionPlanner.Plan(catalog, job.Id, level).Select((p, i) => (p, i)))
                    world.AddActor("ai-" + i, Golden.FullKit(catalog, plan.JobId, plan.BuildId, plan.Level, true, "ai-" + i), new CombatPoint(i - 1, -1), autoPilot: true);
            world.Advance(60 * 60);
            var events = Events(world);
            Require(events.Count(e => e.Kind == "damage" && e.ActorId == "main") >= 10, $"{job.Id} party={party}: too little damage");
            Require(!events.Any(e => e.Kind == "cast-cancelled" && e.Detail == "ability-effect-unimplemented"), "unimplemented ability cast");
        }
    });
}

// ---------- companions ----------
Check("companions_complement_the_leader_role_at_the_leader_level", () =>
{
    var forMage = CompanionPlanner.Plan(catalog, "BLM", 50);
    Require(forMage.Select(p => p.Role).OrderBy(r => r).SequenceEqual(new[] { "damage", "healer", "tank" }), "roles for BLM");
    Require(forMage.All(p => p.Level == 50 && p.GearRule == "mirror-leader"), "level/gear rule");
    Require(forMage.Single(p => p.Role == "tank").JobId == "WAR" && forMage.Single(p => p.Role == "healer").JobId == "WHM", "advanced jobs at Lv50");
    Require(forMage.Single(p => p.Role == "damage").JobId is "ARC" or "BRD", "damage companion is not the leader's track");
    var forTank = CompanionPlanner.Plan(catalog, "GLA", 12);
    Require(!forTank.Any(p => p.Role == "tank") && forTank.Count(p => p.Role == "damage") == 2, "tank leader gets healer + two damage");
    Require(forTank.All(p => catalog.Job(p.JobId).BaseJobId is null), "below promotion level companions stay base classes");
    Require(forTank.Where(p => p.Role == "damage").Select(p => p.JobId).Distinct().Count() == 2, "damage companions are distinct jobs");
});

Check("companions_can_be_rogue_and_scholar_with_a_visible_weapon", () =>
{
    Require(CompanionPlanner.Candidates(catalog, "damage").Any(j => j.Id == "ROG"), "ROG not a damage candidate");
    Require(catalog.Job("ROG").CompanionWeapon == "item.7952" && catalog.Job("ROG").StarterEquipmentId is null, "ROG companion weapon");
    Require(catalog.Job("NIN").BaseJobId == "ROG", "NIN base");
    var many = CompanionPlanner.PlanRoles(catalog, "THM", 50, Enumerable.Repeat("damage", 12));
    Require(many.Any(p => p.JobId == "NIN"), "a wide damage roster reaches Ninja: " + string.Join(",", many.Select(p => p.JobId)));
    var healers = CompanionPlanner.PlanRoles(catalog, "THM", 50, new[] { "healer", "healer" });
    Require(healers.Select(p => p.JobId).SequenceEqual(new[] { "WHM", "SCH" }), "two healers: " + string.Join(",", healers.Select(p => p.JobId)));
    Require(healers.All(p => catalog.Job(p.JobId).PartyRole == "healer"), "healer slots play healer jobs");
    var low = CompanionPlanner.PlanRoles(catalog, "THM", 12, new[] { "healer", "healer" });
    Require(low.All(p => catalog.Job(p.JobId).PartyRole == "healer"), "below Lv30 no damage class fills a healer slot: " + string.Join(",", low.Select(p => p.JobId)));
});

// ---------- draft legality and no-chore choices ----------
Check("draft_offers_only_legal_abilities_and_never_stacks_choices_with_auto_pick", () =>
{
    var save = Path.Combine(scratch, "careers-" + Guid.NewGuid().ToString("N")[..8] + ".json");
    var runs = new RunService(catalog, save);
    var op = new Operation("create", "owner", "c1");
    runs.CreateCharacter(op, "GLA", "測試");
    runs.SetAutoPickChoices(new Operation("auto", "owner", "c1"), true);
    var view = runs.EnterRun(new Operation("enter", "owner", "c1"), new DungeonDefinition("route.test", 1, ["boss"]), "gla.foundation", 7);
    Require(view.Career.BuildByJob["GLA"] == "gla.foundation" && view.Career.RouteByJob["GLA"] == "route.test", "build/route not remembered per job");
    view = runs.AwardRunExperience(new Operation("xp", "owner", "c1"), 1_000_000);
    Require(view.Run!.PendingChoices <= 1, "choices stacked: " + view.Run.PendingChoices);
    var job = catalog.Job("GLA");
    foreach (var id in view.Run.Abilities.Keys)
    {
        var a = catalog.Ability(id);
        Require(a.MinPermanentLevel <= view.Run.PermanentLevelAtEntry && InKit(job, a), "illegal ability " + id);
    }
    if (view.Run.Offers is { } offer)
        foreach (var option in offer.Options) Require(catalog.Ability(option.AbilityId).MinPermanentLevel <= view.Run.PermanentLevelAtEntry, "offer above level");
    view = runs.ResolvePendingChoices(new Operation("resolve", "owner", "c1"));
    Require(view.Run!.PendingChoices == 0 && view.Run.Offers is null, "auto-pick left a pending choice");
});

// ---------- save migration on a copy ----------
Check("existing_saves_load_and_active_runs_hold_no_skill_above_level", () =>
{
    var source = Path.Combine(scratch, "fixture-active-run.json");
    using (var seed = new RunService(catalog, source))
    {
        seed.CreateCharacter(new Operation("create", "owner", "c1"), "GLA");
        seed.EnterRun(new Operation("enter", "owner", "c1"), new DungeonDefinition("route.test", 1, ["boss"]), "gla.foundation", 7);
    }
    var copy = Path.Combine(scratch, "careers-copy.json");
    File.Copy(source, copy, true);
    var before = File.ReadAllBytes(source);
    var runs = new RunService(catalog, copy);
    var doc = JsonDocument.Parse(File.ReadAllText(copy)).RootElement;
    if (doc.TryGetProperty("payload", out var payload)) doc = JsonDocument.Parse(payload.GetString()!).RootElement;
    var checkedRuns = 0;
    foreach (var career in doc.GetProperty("careers").EnumerateObject())
    {
        var owner = career.Value.GetProperty("ownerId").GetString()!;
        var view = runs.GetCharacter(owner, career.Name);
        if (view.Run is not { Phase: RunPhase.Active } run) continue;
        foreach (var id in run.Abilities.Keys)
            Require(catalog.Ability(id).MinPermanentLevel <= run.PermanentLevelAtEntry, $"{career.Name}: {id} above level");
        new CombatWorld(catalog, Boss()).AddActor("a", run, new CombatPoint(0, 0));
        checkedRuns++;
    }
    Require(checkedRuns == 1, "fixture run not checked");
    Require(before.SequenceEqual(File.ReadAllBytes(source)), "fixture changed");
    Console.WriteLine($"  migration: {checkedRuns} active runs loaded into a CombatWorld");
});

File.WriteAllText(Path.Combine(scratch, "results.json"), JsonSerializer.Serialize(new { failed, checks }));
Console.WriteLine($"jobengine: {checks.Count - failed} passed, {failed} failed");
try { Directory.Delete(scratch, true); } catch { }
return failed == 0 ? 0 : 1;
