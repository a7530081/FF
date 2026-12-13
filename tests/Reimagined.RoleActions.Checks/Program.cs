using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// E27 lane data-role-actions checks: role actions load from data/jobs/role-actions/catalog-extension.json, are granted by level, and
// their rules act in CombatWorld. Engineering evidence only (no client behaviour is claimed).
// Usage: Reimagined.RoleActions.Checks <project root>
var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var jobsDir = Path.Combine(project, "data/jobs");
var failed = 0;
void Require(bool condition, string detail) { if (!condition) throw new InvalidOperationException(detail); }
void Check(string name, Action test)
{
    try { test(); Console.WriteLine("PASS " + name); }
    catch (Exception error) { failed++; Console.WriteLine("FAIL " + name + " " + error.Message); }
}
List<CombatEvent> Events(CombatWorld world) { var list = new List<CombatEvent>(); world.EventsSince(0, list); return list; }

Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "1");
Check("opt_in_only_and_unchanged_serialized_catalog", () =>
{
    string? baseline = null;
    foreach (string? setting in new string?[] { null, "0", "true", "2", " 1" })
    {
        Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, setting);
        var off = JobData.LoadManifest(jobsDir);
        Require(!off.RoleActionsLoaded && !off.Abilities.Any(a => a.SourceActionIds.Contains(7542)), "7542 while disabled");
        var snapshot = JsonSerializer.Serialize(off);
        baseline ??= snapshot;
        Require(baseline == snapshot, "catalog changed without explicit opt-in");
    }
});
Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "1");
var catalog = JobData.LoadManifest(jobsDir);
var extension = JsonDocument.Parse(File.ReadAllText(Path.Combine(jobsDir, RoleActionCatalog.ExtensionFile))).RootElement;

JsonElement? Generated(string job, int actionId)
{
    var path = Path.Combine(jobsDir, "generated", job.ToLowerInvariant(), "actions.json");
    if (!File.Exists(path)) return null;
    foreach (var a in JsonDocument.Parse(File.ReadAllText(path)).RootElement.GetProperty("actions").EnumerateArray())
        if (a.GetProperty("id").GetInt32() == actionId) return a.Clone();
    return null;
}

RunState Run(string job, int level, params string[] abilities)
{
    var build = catalog.Builds.First(b => b.JobIds.Contains(job));
    var run = new RunState { Id = "ra-" + job + level, CharacterId = "ra-" + job, JobId = job, BuildId = build.Id, PermanentLevelAtEntry = level };
    foreach (var a in abilities) run.Abilities[a] = 1;
    return run;
}
EncounterDefinition Boss(bool attacks = false) => new("ra-boss", "Checks boss",
    [new EnemyDefinition("boss", "Checks boss", new CombatPoint(0, 2.5), 5_000_000, true, 100,
        Attacks: attacks ? [new EnemyAttackDefinition("slam", "circle", 2, 4, Damage: 900, RecoverySeconds: 3),
            new EnemyAttackDefinition("bolt", "single", 2, 2, Damage: 1200, RecoverySeconds: 3, DamageKind: "magical")] : [])]);

Check("grants_match_the_tc_sheet_for_every_loaded_job", () =>
{
    var grants = 0;
    var lucidJobs = new HashSet<string>();
    foreach (var grant in extension.GetProperty("grants").EnumerateArray())
    {
        var jobId = grant.GetProperty("job").GetString()!;
        var job = catalog.Jobs.FirstOrDefault(j => j.Id == jobId);
        if (job is null) continue;
        foreach (var idElement in grant.GetProperty("abilityIds").EnumerateArray())
        {
            var requested = catalog.Ability(idElement.GetString()!);
            Require(job.CanUseClassSkill(requested), $"{jobId} cannot use {requested.Id}");
            var action = requested.SourceActionIds[0];
            var owners = job.CoreAbilityIds.Concat(job.RequiredRoleAbilityIds).Concat(job.AllowedSkillIds)
                .Distinct().Select(catalog.Ability).Where(a => a.SourceActionIds.Contains(action)).ToArray();
            Require(owners.Length == 1, $"{jobId} action {action} has {owners.Length} owners");
            var owner = owners.Single();
            Require(job.RequiredRoleAbilityIds.Contains(owner.Id), $"{jobId} lacks role grant {owner.Id}");
            Require(job.CanUseClassSkill(owner), $"{jobId} cannot use {owner.Id}");
            if (action == 7562 && jobId is "ACN" or "SMN")
            {
                Require(requested.Id == "caster.lucid_dreaming" && owner.Id == "acn.lucid_dreaming",
                    $"{jobId} should retain its own 7562");
                Require(RoleActionCatalog.LastSkipped.Contains($"{jobId}: action 7562 already owned through another ability"),
                    $"{jobId} missing duplicate grant diagnostic");
                Require(lucidJobs.Add(jobId), $"{jobId} duplicate 7562 grant");
            }
            else Require(owner.Id == requested.Id, $"{jobId} expected {requested.Id}, got {owner.Id}");
            var rec = Generated(jobId, action) ?? throw new InvalidOperationException($"{jobId}: no generated record {action}");
            foreach (var ability in new[] { requested, owner }.DistinctBy(a => a.Id))
            {
                Require(rec.GetProperty("flags").GetProperty("roleAction").GetBoolean(), $"{ability.SourceActionIds[0]} is not a role action in the sheet");
                Require(rec.GetProperty("name").GetString() == ability.Name, $"{ability.Id} name {ability.Name} != TC {rec.GetProperty("name").GetString()}");
                var sheet = rec.GetProperty("sheet");
                Require(sheet.GetProperty("unlockLevel").GetInt32() == ability.MinPermanentLevel, $"{ability.Id} level {ability.MinPermanentLevel}");
                if (ability.Gameplay.TryGetProperty("cooldownSeconds", out var cd))
                    Require(Math.Abs(sheet.GetProperty("recastSeconds").GetDouble() - cd.GetDouble()) < 0.001, $"{ability.Id} recast");
                Require(Math.Abs(sheet.GetProperty("castSeconds").GetDouble() - (ability.Gameplay.TryGetProperty("castSeconds", out var cs) ? cs.GetDouble() : 0)) < 0.001, $"{ability.Id} cast");
            }
            grants++;
        }
    }
    Require(lucidJobs.Count == 2, "expected 7562 grants for ACN and SMN");
    Require(grants >= 40, "only " + grants + " grants checked");
});

Check("every_role_action_of_each_loaded_job_has_a_rules_ability", () =>
{
    var missing = new List<string>();
    foreach (var job in catalog.Jobs)
    {
        var path = Path.Combine(jobsDir, "generated", job.Id.ToLowerInvariant(), "actions.json");
        if (!File.Exists(path)) continue;
        var owned = job.CoreAbilityIds.Concat(job.RequiredRoleAbilityIds).Concat(job.AllowedSkillIds)
            .Select(id => catalog.Abilities.FirstOrDefault(a => a.Id == id)).Where(a => a is not null).ToList();
        foreach (var a in JsonDocument.Parse(File.ReadAllText(path)).RootElement.GetProperty("actions").EnumerateArray())
        {
            if (!a.GetProperty("flags").GetProperty("roleAction").GetBoolean()) continue;
            var id = a.GetProperty("id").GetInt32();
            if (!owned.Any(o => o!.SourceActionIds.Contains(id))) missing.Add($"{job.Id}:{id} {a.GetProperty("name").GetString()}");
        }
    }
    Require(missing.Count == 0, "no rules ability: " + string.Join(", ", missing));
});

Check("switch_off_leaves_the_catalog_unchanged", () =>
{
    Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "0");
    try
    {
        var off = JobData.LoadManifest(jobsDir);
        Require(off.Abilities.All(a => a.Id != "melee.bloodbath"), "bloodbath present with the switch off");
        Require(!off.Job("PGL").RequiredRoleAbilityIds.Contains("melee.bloodbath"), "PGL grant present with the switch off");
        Require(!off.Ability("caster.swiftcast").JobIds.Contains("ACN"), "caster.swiftcast widened with the switch off");
    }
    finally { Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "1"); }
});

Check("bloodbath_opens_at_level_12_and_the_client_action_maps_to_it", () =>
{
    var bloodbath = catalog.Ability("melee.bloodbath");
    var quests = new HashSet<int>();
    Require(!RunService.PermanentlyEligible(catalog.Job("PGL"), 11, quests, bloodbath), "eligible at Lv11");
    Require(RunService.PermanentlyEligible(catalog.Job("PGL"), 12, quests, bloodbath), "not eligible at Lv12");
    Require(RunService.PermanentlyEligible(catalog.Job("NIN"), 50, quests, catalog.Ability("melee.true_north")), "NIN true north Lv50");
    // Program.cs abilityByAction: the first catalog ability naming the action (TryAdd)
    var first = catalog.Abilities.First(a => a.SourceActionIds.Contains(7542));
    Require(first.Id == "melee.bloodbath", "7542 maps to " + first.Id);
});

Check("bloodbath_heals_a_quarter_of_physical_damage_dealt_for_20_seconds", () =>
{
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("p", Run("PGL", 12, "pgl.bootshine", "melee.bloodbath"), new CombatPoint(0, 0));
    world.SetAutoCast("p", false);
    world.SetTarget("p", "boss");
    world.TryGetActor("p", out _, out _, out var max);
    world.SetHealthForTestAid("p", max / 4);
    var r = world.RequestAbility("p", "melee.bloodbath");
    Require(r.Accepted, "bloodbath refused " + r.Reason);
    var snap = world.Snapshot().Actors.Single(a => a.Id == "p");
    Require(snap.EffectStatuses!.Any(s => s.SourceStatusId == 84 && s.Name == "浴血"), "no 浴血 (84) status in the snapshot");
    world.Advance(60);
    Require(world.RequestAbility("p", "pgl.bootshine", "boss").Accepted, "bootshine refused");
    world.Advance(5);
    var ev = Events(world);
    var hit = ev.Last(e => e.Kind == "damage" && e.ActorId == "p" && e.AbilityId == "pgl.bootshine");
    var heal = ev.LastOrDefault(e => e.Kind == "healed" && e.Detail == "lifesteal" && e.InstanceId == hit.InstanceId);
    Require(heal is not null, "no lifesteal heal after the weaponskill");
    Require(heal!.Amount == (int)Math.Floor(hit.Amount * 0.25), $"lifesteal {heal.Amount} for {hit.Amount}");
    var recast = world.RequestAbility("p", "melee.bloodbath");
    Require(!recast.Accepted && recast.Reason == "cooldown", "second bloodbath " + recast.Reason);
    world.Advance(60 * 21);
    world.SetHealthForTestAid("p", max / 4);
    var before = Events(world).Count(e => e.Detail == "lifesteal");
    for (var i = 0; i < 200 && !world.RequestAbility("p", "pgl.bootshine", "boss").Accepted; i++) world.Advance(1);
    world.Advance(5);
    Require(Events(world).Count(e => e.Detail == "lifesteal") == before, "lifesteal after the 20 s status ended");
});

Check("arms_length_request_by_the_tank_copy_resolves_to_the_melee_copy", () =>
{
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("p", Run("PGL", 32, "pgl.bootshine", "melee.arms_length"), new CombatPoint(0, 0));
    world.SetAutoCast("p", false);
    // Program.cs maps 7548 to the first catalog ability (tank.arms_length); CombatWorld.OwnedAlias resolves it to the owned copy.
    var first = catalog.Abilities.First(a => a.SourceActionIds.Contains(7548));
    var r = world.RequestAbility("p", first.Id);
    Require(r.Accepted, $"{first.Id} for PGL refused {r.Reason}");
});

int FirstHit(bool feint, string kind)
{
    var world = new CombatWorld(catalog, Boss(attacks: true));
    world.AddActor("p", Run("PGL", 22, "pgl.bootshine", "melee.feint"), new CombatPoint(0, 0));
    world.SetAutoCast("p", false);
    world.SetTarget("p", "boss");
    world.AddEnmity("boss", "p", 100);
    if (feint) Require(world.RequestAbility("p", "melee.feint", "boss").Accepted, "feint refused");
    for (var i = 0; i < 600 && !Events(world).Any(e => e.Kind == "enemy-hit" && e.TargetId == "p" && e.AbilityId == kind); i++) world.Advance(1);
    return Events(world).First(e => e.Kind == "enemy-hit" && e.TargetId == "p" && e.AbilityId == kind).Amount;
}
Check("feint_lowers_the_enemy_physical_hit_by_10_percent_and_magical_by_5", () =>
{
    var plain = FirstHit(false, "slam"); var weak = FirstHit(true, "slam");
    Require(weak < plain && Math.Abs(weak - plain * 0.9) <= 2, $"physical {plain} -> {weak}");
    var mplain = FirstHit(false, "bolt"); var mweak = FirstHit(true, "bolt");
    Require(mweak < mplain && Math.Abs(mweak - mplain * 0.95) <= 2, $"magical {mplain} -> {mweak}");
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("p", Run("PGL", 22, "melee.feint"), new CombatPoint(0, 0));
    world.SetAutoCast("p", false);
    world.PlaceActor("p", new CombatPoint(0, -20));
    var far = world.RequestAbility("p", "melee.feint", "boss");
    Require(!far.Accepted && far.Reason == "invalid-role-target", "feint at 22.5 m: " + far.Reason);
});

Check("true_north_makes_an_unmet_positional_count", () =>
{
    var test = JsonSerializer.Deserialize<RoleActionExtension>("""
        {"schemaVersion":1,"abilities":[{"id":"test.flank_strike","name":"test","sourceActionIds":[999999],"category":"active","jobIds":["PGL"],
         "gameplay":{"element":"physical","weaponskill":true,"potency":100,"positional":"flank","positionalPotency":300,"rangeMeters":3,"castSeconds":0}}]}
        """, new JsonSerializerOptions { PropertyNameCaseInsensitive = true, Converters = { new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase) } })!;
    var local = JobData.LoadManifest(jobsDir);
    RoleActionCatalog.Apply(local, test);
    int Hit(bool north)
    {
        var build = local.Builds.First(b => b.JobIds.Contains("PGL"));
        var run = new RunState { Id = "tn", CharacterId = "tn", JobId = "PGL", BuildId = build.Id, PermanentLevelAtEntry = 50 };
        run.Abilities["test.flank_strike"] = 1; run.Abilities["melee.true_north"] = 1;
        var world = new CombatWorld(local, Boss(attacks: true));
        world.AddActor("p", run, new CombatPoint(0, 0));
        world.SetAutoCast("p", false);
        world.AddEnmity("boss", "p", 100);           // the boss faces p: p stands in front (positional unmet)
        if (north) Require(world.RequestAbility("p", "melee.true_north").Accepted, "true north refused");
        world.Advance(60);
        Require(world.RequestAbility("p", "test.flank_strike", "boss").Accepted, "strike refused");
        world.Advance(5);
        return Events(world).Last(e => e.Kind == "damage" && e.AbilityId == "test.flank_strike").Amount;
    }
    var front = Hit(false); var north = Hit(true);
    Require(north > front * 2.5, $"front {front} true north {north}");
});

(double Before, double After) Pursuit(string? graze)
{
    var enemy = new EnemyDefinition("runner", "Runner", new CombatPoint(0, 20), 5_000_000, false, 10, Attacks: [new EnemyAttackDefinition("hit", Damage: 1)],
        PursuitSpeed: 6, MeleeReach: 1);
    var world = new CombatWorld(catalog, new EncounterDefinition("ra-run", "run", [enemy]));
    world.AddActor("p", Run("ARC", 10, "ranged.leg_graze", "ranged.foot_graze"), new CombatPoint(0, 0));
    world.SetAutoCast("p", false);
    world.AddEnmity("runner", "p", 100);
    if (graze is not null) Require(world.RequestAbility("p", graze, "runner").Accepted, graze + " refused");
    world.TryGetEnemy("runner", out var start, out _, out _);
    world.Advance(60);
    world.TryGetEnemy("runner", out var end, out _, out _);
    return (start.Distance(new CombatPoint(0, 0)), end.Distance(new CombatPoint(0, 0)));
}
Check("foot_graze_binds_and_leg_graze_slows_a_pursuing_enemy", () =>
{
    var free = Pursuit(null); var bound = Pursuit("ranged.foot_graze"); var heavy = Pursuit("ranged.leg_graze");
    var freeStep = free.Before - free.After; var heavyStep = heavy.Before - heavy.After;
    Require(freeStep > 4, "free pursuit moved " + freeStep);
    Require(Math.Abs(bound.Before - bound.After) < 0.01, "bound enemy moved " + (bound.Before - bound.After));
    Require(Math.Abs(heavyStep - freeStep * 0.6) < 0.3, $"heavy step {heavyStep} vs free {freeStep}");
});

Check("peloton_only_out_of_combat_and_ends_when_combat_starts", () =>
{
    var enemy = new EnemyDefinition("idle", "Idle", new CombatPoint(0, 30), 1000, false, 10, Attacks: []);
    var world = new CombatWorld(catalog, new EncounterDefinition("ra-pel", "pel", [enemy]));
    world.AddActor("p", Run("ARC", 20, "ranged.peloton"), new CombatPoint(0, 0));
    world.SetAutoCast("p", false);
    var r = world.RequestAbility("p", "ranged.peloton");
    Require(r.Accepted, "peloton out of combat refused " + r.Reason);
    Require(world.Snapshot().Actors.Single(a => a.Id == "p").EffectStatuses!.Any(s => s.SourceStatusId == 1199), "no 速行 (1199)");
    world.AddEnmity("idle", "p", 10);
    world.Advance(2);
    Require(!world.Snapshot().Actors.Single(a => a.Id == "p").EffectStatuses!.Any(s => s.SourceStatusId == 1199), "速行 kept in combat");
    world.Advance(60 * 6);
    var again = world.RequestAbility("p", "ranged.peloton");
    Require(!again.Accepted && again.Reason == "in-combat", "peloton in combat: " + again.Reason);
});

Check("reprisal_for_marauder_and_caster_role_for_arcanist", () =>
{
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("m", Run("MRD", 22, "tank.reprisal"), new CombatPoint(0, 0));
    world.SetAutoCast("m", false);
    Require(world.RequestAbility("m", "tank.reprisal").Accepted, "MRD reprisal refused");
    world.AddActor("a", Run("ACN", 18, "caster.swiftcast", "acn.lucid_dreaming"), new CombatPoint(3, 0));
    world.SetAutoCast("a", false);
    Require(world.RequestAbility("a", "caster.swiftcast").Accepted, "ACN swiftcast refused");
    var quests = new HashSet<int>();
    Require(RunService.PermanentlyEligible(catalog.Job("SMN"), 44, quests, catalog.Ability("caster.surecast")), "SMN surecast");
    Require(RunService.PermanentlyEligible(catalog.Job("SCH"), 48, quests, catalog.Ability("healer.rescue")), "SCH rescue");
    Require(RunService.PermanentlyEligible(catalog.Job("WHM"), 48, quests, catalog.Ability("healer.rescue")), "WHM rescue");
});

RunState PugilistRotation(string id)
{
    var job = catalog.Job("PGL");
    var build = catalog.Builds.First(b => b.JobIds.Contains(job.Id));
    var run = new RunState { Id = id, CharacterId = id, JobId = job.Id, BuildId = build.Id, PermanentLevelAtEntry = 22 };
    foreach (var a in catalog.Abilities.Where(a => (job.AllowedSkillIds.Contains(a.Id) || job.RequiredRoleAbilityIds.Contains(a.Id)) &&
                 RunService.PermanentlyEligible(job, run.PermanentLevelAtEntry, run.AbilityQuestsAtEntry, a)))
        run.Abilities[a.Id] = 1;
    Require(!run.Abilities.ContainsKey("pgl.steel_peak"), "Steel Peak granted before quest 66094");
    Require(run.Abilities.ContainsKey("melee.bloodbath") && run.Abilities.ContainsKey("melee.feint"), "missing PGL role actions");
    return run;
}

Check("auto_rotation_uses_bloodbath_when_low_in_melee", () =>
{
    var world = new CombatWorld(catalog, Boss());
    var run = PugilistRotation("auto");
    run.Abilities.Remove("melee.second_wind");     // isolate the bloodbath rule from Second Wind (same threshold)
    world.AddActor("p", run, new CombatPoint(0, 0), autoPilot: true);
    world.AddEnmity("boss", "p", 100);
    world.TryGetActor("p", out _, out _, out var max);
    world.SetHealthForTestAid("p", max / 4);
    world.Advance(60 * 20);
    var ev = Events(world);
    Console.WriteLine("  auto rules seen: " + string.Join(",", ev.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p").Select(e => e.Detail).Distinct()));
    Require(ev.Any(e => e.ActorId == "p" && e.AbilityId == "melee.bloodbath" && e.Kind == "utility-used"), "auto never used bloodbath");
});

Check("overlap_with_a_later_hand_catalog_ability_is_skipped_not_fatal", () =>
{
    Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "0");
    SkillCatalog plain;
    try { plain = JobData.LoadManifest(jobsDir); } finally { Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "1"); }
    var options = new JsonSerializerOptions { PropertyNameCaseInsensitive = true, Converters = { new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase) } };
    var own = JsonSerializer.Deserialize<AbilityDefinition>("""
        {"id":"pgl.bloodbath_hand","name":"浴血","sourceActionIds":[7542],"category":"tactical","jobIds":["PGL"],"minPermanentLevel":12,
         "gameplay":{"ogcd":true,"cooldownSeconds":90,"castSeconds":0,"applyStatus":[{"id":"bloodbath","target":"self","seconds":20}]}}
        """, options)!;
    plain.Abilities.Add(own);
    plain.Job("PGL").RequiredRoleAbilityIds.Add(own.Id);
    var ext = JsonSerializer.Deserialize<RoleActionExtension>(File.ReadAllText(Path.Combine(jobsDir, RoleActionCatalog.ExtensionFile)), options)!;
    RoleActionCatalog.Apply(plain, ext);
    Require(!plain.Job("PGL").RequiredRoleAbilityIds.Contains("melee.bloodbath"), "PGL granted a second 7542 ability");
    Require(plain.Job("MNK").RequiredRoleAbilityIds.Contains("melee.bloodbath"), "MNK lost its grant");
    Require(RoleActionCatalog.LastSkipped.Any(s => s.StartsWith("PGL: action 7542", StringComparison.Ordinal)), "skip not reported");
});

Check("auto_rotation_feints_a_telegraphed_hit", () =>
{
    var world = new CombatWorld(catalog, Boss(attacks: true));
    var run = PugilistRotation("autof");
    world.AddActor("p", run, new CombatPoint(0, 0), autoPilot: true);
    world.AddEnmity("boss", "p", 100);
    world.Advance(60 * 30);
    Require(Events(world).Any(e => e.ActorId == "p" && e.AbilityId == "melee.feint" && e.Kind == "utility-used"), "auto never used feint");
});

Check("true_north_has_two_charges", () =>
{
    var world = new CombatWorld(catalog, Boss());
    world.AddActor("p", Run("PGL", 50, "melee.true_north"), new CombatPoint(0, 0));
    world.SetAutoCast("p", false);
    Require(world.RequestAbility("p", "melee.true_north").Accepted, "first charge refused");
    world.Advance(60);
    Require(world.RequestAbility("p", "melee.true_north").Accepted, "second charge refused");
    world.Advance(60);
    var third = world.RequestAbility("p", "melee.true_north");
    Require(!third.Accepted && third.Reason == "cooldown", "third use " + third.Reason);
});

// The live path: the run is built by RunService (original kit, field run) and the client's request arrives as ConfirmIntent.
Check("original_kit_field_run_grants_bloodbath_at_12_and_the_client_confirm_is_accepted", () =>
{
    var dir = Path.Combine(Path.GetTempPath(), "roleactions-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(dir);
    try
    {
        var seq = 0;
        Operation Op() => new("ra-" + ++seq, "owner", "character");
        RunState FieldRun(int level)
        {
            using var s = new RunService(JobData.LoadManifest(jobsDir), Path.Combine(dir, $"careers-{level}.json")) { OriginalKitRuns = true };
            s.CreateCharacter(Op(), "PGL");
            long need = 0; for (var l = 1; l < level; l++) need += RunService.CareerExperienceToNext(l);
            if (level == 12)
            {
                var delta = RunService.CareerExperienceToNext(11);
                s.GrantCareerExperience(Op(), "PGL", need - delta);
                Require(s.GetQuestSnapshot(Op()).Level == 11, "expected Lv11 before transition");
                s.GrantCareerExperience(Op(), "PGL", delta);
                Require(s.GetQuestSnapshot(Op()).Level == 12, "expected Lv12 after transition");
            }
            else s.GrantCareerExperience(Op(), "PGL", need);
            var build = catalog.Builds.First(b => b.JobIds.Contains("PGL")).Id;
            return s.EnterFieldRun(Op(), "role-actions-check", build, 7).Run!;
        }
        var at11 = FieldRun(11); var at12 = FieldRun(12); var at22 = FieldRun(22);
        Require(at11.PermanentLevelAtEntry == 11 && !at11.Abilities.ContainsKey("melee.bloodbath"), "Lv11 run owns bloodbath");
        Require(at12.Abilities.ContainsKey("melee.bloodbath"), "Lv12 run lacks bloodbath: " + string.Join(",", at12.Abilities.Keys));
        Require(at22.Abilities.ContainsKey("melee.feint") && !at22.Abilities.ContainsKey("melee.arms_length"), "Lv22 kit");
        var world = new CombatWorld(catalog, Boss());
        world.AddActor("character", at22, new CombatPoint(0, 0));
        world.SetAutoCast("character", false);
        // Program.cs Confirm: abilityByAction[7542] -> ConfirmIntent(actor, ability, clientTarget)
        var bb = catalog.Abilities.First(a => a.SourceActionIds.Contains(7542)).Id;
        Require(catalog.RoleActionsLoaded, "extension missing");
        var firstWorld = new CombatWorld(catalog, Boss());
        firstWorld.AddActor("character", at12, new CombatPoint(0, 0));
        firstWorld.SetAutoCast("character", false);
        var firstUse = firstWorld.ConfirmIntent("character", bb, null);
        Require(firstUse.Item1.Accepted, "Lv12 confirm refused");
        var (r1, _) = world.ConfirmIntent("character", bb, null);
        Require(r1.Accepted, "confirm 7542 refused " + r1.Reason);
        world.Advance(60);
        var fe = catalog.Abilities.First(a => a.SourceActionIds.Contains(7549)).Id;
        var (r2, _) = world.ConfirmIntent("character", fe, "boss");
        Require(r2.Accepted && r2.Reason == "accepted", "confirm 7549 " + r2.Reason);
    }
    finally { try { Directory.Delete(dir, true); } catch (IOException) { } }
});

Console.WriteLine($"roleactions: {(failed == 0 ? "all passed" : failed + " failed")}");
return failed == 0 ? 0 : 1;
