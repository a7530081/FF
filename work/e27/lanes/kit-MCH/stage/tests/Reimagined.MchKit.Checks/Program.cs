using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// E28 lane kit-MCH: legality checks for the 機工士 kit and its automatic rotation. Drives the path the original-client rules host uses:
// RunService { OriginalKitRuns } kit grant -> CombatWorld(SpecRotations: true) with AutoCast on (the E22 spec planner, SpecRotation.cs), as in
// work/e27/lanes/rotation-PGL. MCH is not a starting class, so tools/suite route_rotation does not cover it (it iterates the starting classes).
// Engineering checks only: nothing here is client or human-play evidence.
// Requires the kit installed in <project>/data/jobs and the engine hooks applied (tools/e28/mch_install.py).
// Usage: Reimagined.MchKit.Checks <project root>   env MCH_SECONDS (default 60)
var project = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
var seconds = int.TryParse(Environment.GetEnvironmentVariable("MCH_SECONDS"), out var s0) && s0 > 0 ? s0 : 60;
var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var inventory = JsonDocument.Parse(File.ReadAllText(Path.Combine(project, "data/jobs/e28-kits/MCH/kit-inventory.json"))).RootElement;
var failed = 0; var passed = 0;
void Check(string name, Action body)
{
    try { body(); passed++; Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + " :: " + e.Message); }
}
void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }

int[] gateQuests = [67233, 67234, 67235, 67240, 67242, 67243, 67244, 67246, 67248, 68445];   // Action.UnlockLink of the MCH rows (sheet)
const int JobQuest = 67232;

bool interim = false;   // RunService.QuestLockInterim: the host default is TRUE (env OF_QUEST_LOCK_INTERIM != "0"); the hand-driven checks use false (explicit grants)
RunState Kit(int level, params int[] quests)
{
    var temp = Directory.CreateTempSubdirectory("mch-kit-");
    try
    {
        var service = new RunService(catalog, Path.Combine(temp.FullName, "save.json")) { OriginalKitRuns = true, QuestLockInterim = interim };
        Operation Op() => new(Guid.NewGuid().ToString("N"), "owner", "mch");
        service.CreateCharacter(Op(), "ARC");
        service.GrantCareerExperience(Op(), "ARC", Enumerable.Range(1, 29).Sum(l => RunService.CareerExperienceToNext(l)));   // MCH needs a class at Lv30
        service.GrantUnlockFlag(Op(), "jobquest." + JobQuest);
        service.UnlockJob(Op(), "MCH");
        service.SelectJob(Op(), "MCH");
        service.GrantCareerExperience(Op(), "MCH", Enumerable.Range(1, level - 1).Sum(l => RunService.CareerExperienceToNext(l)));
        foreach (var q in quests) service.GrantUnlockFlag(Op(), "jobquest." + q);
        var run = service.EnterRun(Op(), new DungeonDefinition("mch-kit", 1, ["boss"]), "mch.foundation", 1).Run!;
        Require(run.PermanentLevelAtEntry == level && run.JobId == "MCH", $"kit MCH Lv{run.PermanentLevelAtEntry}, wanted Lv{level}");
        return run;
    }
    finally { temp.Delete(true); }
}
EncounterDefinition Boss() => new("mch-boss", "MCH dummy", [new EnemyDefinition("boss", "Dummy", new CombatPoint(0, 12), 50_000_000, true, 100, Attacks: [])]);
EncounterDefinition Pack() => new("mch-pack", "MCH pack",
    [.. new[] { (0.0, 12.0), (0.8, 12.0), (-0.8, 12.0), (0.0, 12.8) }.Select((p, i) =>
        new EnemyDefinition("mob-" + i, "Dummy mob", new CombatPoint(p.Item1, p.Item2), 50_000_000, false, 10, Attacks: []))]);
CombatWorld World(RunState run, EncounterDefinition? encounter, bool auto = true)
{
    var world = new CombatWorld(catalog, encounter, rules: new CombatRules(SpecRotations: true));
    world.AddActor("mch", run, new CombatPoint(0, 0));
    world.SetAutoCast("mch", auto);
    return world;
}
List<CombatEvent> Events(CombatWorld world) { var list = new List<CombatEvent>(); world.EventsSince(0, list); return list; }
ActorSnapshot Me(CombatWorld world) => world.Snapshot().Actors.Single(a => a.Id == "mch");
int Res(CombatWorld world, string id) => Me(world).Resources?.GetValueOrDefault(id)?.Value ?? 0;
bool Active(CombatWorld world, string name) => Me(world).EffectStatuses?.Any(s => s.Name == name && s.ExpiresAt > world.Tick) == true;
int Stacks(CombatWorld world, string name) => Me(world).EffectStatuses?.Where(s => s.Name == name && s.ExpiresAt > world.Tick).Select(s => s.Stacks).FirstOrDefault() ?? 0;
bool OffGlobal(string id) => catalog.Ability(id).Gameplay.TryGetProperty("ogcd", out var v) && v.ValueKind == JsonValueKind.True;
double Num(string id, string key) => catalog.Ability(id).Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;
int Damage(List<CombatEvent> events, string ability) => events.Where(e => e.Kind == "damage" && e.ActorId == "mch" && e.AbilityId == ability).Select(e => e.Amount).DefaultIfEmpty(0).Max();

/// <summary>Request an ability, advancing time until the rules accept it (GCD, animation lock); fails when refused for a reason other than timing.</summary>
CombatCommandResult Use(CombatWorld world, string ability, int patienceSeconds = 4, string? target = "boss")
{
    CombatCommandResult last = new(false, "never-tried");
    for (var i = 0; i < patienceSeconds * CombatWorld.TicksPerSecond; i++)
    {
        last = world.RequestAbility("mch", ability, target);
        if (last.Accepted) return last;
        if (last.Reason is not ("actor-busy" or "animation-locked" or "cooldown")) return last;
        world.Advance(1);
    }
    return last;
}
void Must(CombatWorld world, string ability, string? target = "boss")
{
    var r = Use(world, ability, 4, target);
    Require(r.Accepted, $"{ability} refused: {r.Reason}");
}

// ---------- 1. data and ownership ----------
var levels = new[] { 30, 34, 35, 40, 45, 50, 52, 54, 56, 58, 60, 62, 64, 66, 68, 70, 72, 74, 76, 78, 80, 82, 84, 88, 90, 92, 94, 96, 98, 100 };
Check("data_job_and_spec_cover_30_to_100", () =>
{
    var job = catalog.Job("MCH");
    Require(job.PromotionLevel == 30 && job.BaseJobId is null && job.PartyRole == "damage", "job shape");
    Require(catalog.Kits.TryGetValue("MCH", out var kit) && kit.Spec is not null, "no kit/spec loaded");
    for (var l = 30; l <= 100; l++) Require(kit!.Spec!.For(l) is not null, "no spec bracket at Lv" + l);
    Require(kit!.Resources.Select(r => r.Id).OrderBy(x => x).SequenceEqual(["battery", "heat"]), "gauges");
    Require(kit.Resources.Single(r => r.Id == "battery").UnlockLevel == 40 && kit.Resources.Single(r => r.Id == "heat").UnlockLevel == 30, "gauge unlock levels");
});
Check("data_every_sheet_action_has_a_catalog_ability_or_a_reason", () =>
{
    foreach (var a in inventory.GetProperty("actions").EnumerateArray())
    {
        var id = a.GetProperty("id").GetInt32();
        var mapped = a.GetProperty("catalogAbility").ValueKind == JsonValueKind.String;
        var lb = a.GetProperty("limitBreakTier").ValueKind == JsonValueKind.Number;
        Require(mapped || lb || id == 7416, $"Action {id} {a.GetProperty("name").GetString()} has neither an ability nor a recorded reason");
        if (mapped)
        {
            var ability = catalog.Ability(a.GetProperty("catalogAbility").GetString()!);
            Require(ability.Name == a.GetProperty("name").GetString(), $"name {ability.Name} != sheet");
            Require(ability.MinPermanentLevel == Math.Max(1, a.GetProperty("unlockLevel").GetInt32()), $"{ability.Id} grant level");
            var q = a.GetProperty("unlockQuest");
            Require((q.ValueKind == JsonValueKind.Number ? q.GetInt32() : 0) == ability.RequiredQuestId, $"{ability.Id} quest {ability.RequiredQuestId}");
        }
    }
});
HashSet<string> Expected(int level)
{
    var traitLevel = inventory.GetProperty("traits").EnumerateArray().ToDictionary(t => t.GetProperty("id").GetInt32(), t => t.GetProperty("level").GetInt32());
    var result = new HashSet<string>();
    foreach (var a in inventory.GetProperty("actions").EnumerateArray())
    {
        if (a.GetProperty("catalogAbility").ValueKind != JsonValueKind.String || Math.Max(1, a.GetProperty("unlockLevel").GetInt32()) > level) continue;
        // replaced by a trait that has been reached (status replacements such as 起爆 / 掘地飛輪 keep both owned)
        var replaced = inventory.GetProperty("actions").EnumerateArray().Any(o => o.GetProperty("replacements").EnumerateArray().Any(r =>
            r.GetProperty("base").GetInt32() == a.GetProperty("id").GetInt32() && r.GetProperty("replacement").GetInt32() != a.GetProperty("id").GetInt32() &&
            r.GetProperty("viaTrait").ValueKind == JsonValueKind.Number && traitLevel[r.GetProperty("viaTrait").GetInt32()] <= level));
        if (!replaced) result.Add(a.GetProperty("catalogAbility").GetString()!);
    }
    return result;
}
foreach (var level in levels)
    Check($"owned_lv{level}_matches_sheet_levels_traits_and_quests", () =>
    {
        var owned = Kit(level, gateQuests).Abilities.Keys.ToHashSet();
        var expected = Expected(level);
        Require(owned.SetEquals(expected), $"missing [{string.Join(",", expected.Except(owned))}] extra [{string.Join(",", owned.Except(expected))}]");
    });
Check("owned_quest_gates_hold", () =>
{
    var none = Kit(60).Abilities.Keys.ToHashSet();
    foreach (var gated in new[] { "mch.hypercharge", "mch.heat_blast", "mch.rook_autoturret", "mch.ricochet", "mch.auto_crossbow", "mch.heated_split_shot", "mch.tactician", "mch.drill", "mch.heated_slug_shot" })
        Require(!none.Contains(gated), gated + " owned without its quest");
    Require(none.Contains("mch.split_shot") && none.Contains("mch.hot_shot") && none.Contains("mch.wildfire"), "ungated base actions missing");
    Require(Kit(66, 67233).Abilities.ContainsKey("mch.hypercharge") && !Kit(66, 67233).Abilities.ContainsKey("mch.heat_blast"), "67233 gates only 超荷");
});

// ---------- 2. automatic rotation legality, single target and AoE, per level ----------
void Legality(int level, EncounterDefinition encounter, string label, int[]? quests = null)
{
    var run = Kit(level, quests ?? gateQuests);
    var world = World(run, encounter);
    var owned = run.Abilities.Keys.ToHashSet();
    var maxHeat = 0; var maxBattery = 0;
    for (var t = 0; t < seconds * 2; t++)
    {
        world.Advance(CombatWorld.TicksPerSecond / 2);
        var me = Me(world);
        foreach (var (id, r) in me.Resources ?? new Dictionary<string, ResourceSnapshot>())
        {
            Require(r.Value >= 0 && (r.Maximum == 0 || r.Value <= r.Maximum), $"resource {id} {r.Value}/{r.Maximum} at tick {world.Tick}");
            if (id == "heat") maxHeat = Math.Max(maxHeat, r.Value);
            if (id == "battery") maxBattery = Math.Max(maxBattery, r.Value);
        }
        Require(me.Health > 0, "actor died");
    }
    Require(level >= 40 || maxBattery == 0, "電能 appears below Lv40");
    var events = Events(world).Where(e => e.ActorId == "mch").ToList();
    Require(!events.Any(e => e.Kind is "cast-cancelled" or "cast-fizzled"), "a cast was cancelled: " + string.Join(",", events.Where(e => e.Kind == "cast-cancelled").Select(e => e.AbilityId + ":" + e.Detail)));
    var uses = events.Where(e => e.Kind is "cast-started" or "utility-used").ToList();
    Require(uses.Count >= seconds / 3, $"{label}: only {uses.Count} actions in {seconds}s");
    foreach (var u in uses)
    {
        Require(owned.Contains(u.AbilityId!), $"{label}: used {u.AbilityId} that Lv{level} does not own");
        Require(catalog.Ability(u.AbilityId!).MinPermanentLevel <= level, $"{u.AbilityId} above level");
    }
    // GCD cadence: consecutive GCD actions at least the data GCD apart (2.5 s; 1.5 s only for the overheated family, data key overheatedGcdSeconds)
    var gcds = uses.Where(u => u.Kind == "cast-started" && !OffGlobal(u.AbilityId!)).OrderBy(u => u.Tick).ToList();
    for (var i = 1; i < gcds.Count; i++)
    {
        var floor = Num(gcds[i - 1].AbilityId!, "overheatedGcdSeconds") > 0 ? 1.5 : 2.5;
        Require(gcds[i].Tick - gcds[i - 1].Tick >= Math.Round(floor * CombatWorld.TicksPerSecond) - 1,
            $"{label}: GCD gap {gcds[i].Tick - gcds[i - 1].Tick} after {gcds[i - 1].AbilityId} at tick {gcds[i].Tick}");
    }
    // own-recast actions: uses cannot exceed charges + elapsed / recast
    foreach (var group in uses.GroupBy(u => u.AbilityId!))
    {
        var a = catalog.Ability(group.Key);
        var recast = Num(group.Key, "cooldownSeconds");
        if (recast <= 0 || group.Key is "mch.hypercharge" or "mch.detonator") continue;
        var charges = Math.Max(Num(group.Key, "maxCharges"), 1);
        if (a.Gameplay.TryGetProperty("chargesByPermanentLevel", out var table))
            foreach (var p in table.EnumerateObject()) if (level >= int.Parse(p.Name)) charges = p.Value.GetDouble();
        var heatBlasts = uses.Count(u => u.AbilityId is "mch.heat_blast" or "mch.blazing_shot" or "mch.auto_crossbow");
        var reduction = a.Gameplay.TryGetProperty("cooldownGroup", out var g) && g.GetString() is "mch.gauss_round" or "mch.ricochet" ? heatBlasts * 15 : 0;
        var allowed = charges + Math.Floor((seconds + reduction) / recast);
        Require(group.Count() <= allowed, $"{label}: {group.Key} used {group.Count()} times, at most {allowed} legal (charges {charges}, recast {recast}s, reduction {reduction}s)");
    }
    // 過熱 discipline: every overheated-family use is preceded by a Hypercharge within 10 s and each window has at most 5 of them
    var hypers = uses.Where(u => u.AbilityId == "mch.hypercharge").Select(u => u.Tick).ToList();
    var blasts = uses.Where(u => u.AbilityId is "mch.heat_blast" or "mch.blazing_shot" or "mch.auto_crossbow").Select(u => u.Tick).ToList();
    foreach (var b in blasts) Require(hypers.Any(h => h <= b && b - h <= 10 * CombatWorld.TicksPerSecond), $"{label}: overheated action at {b} without a live 過熱 window");
    foreach (var h in hypers) Require(blasts.Count(b => b >= h && b - h <= 10 * CombatWorld.TicksPerSecond) <= 5, $"{label}: more than 5 overheated actions in one window");
    // Hypercharge needs 50 heat or the 超荷預備 from 槍管加熱: the first use cannot come before 10 combo hits (heat +5 each)
    if (hypers.Count > 0 && !uses.Any(u => u.AbilityId == "mch.barrel_stabilizer" && u.Tick <= hypers[0]))
        Require(gcds.Count(g => g.Tick < hypers[0]) >= 10, $"{label}: Hypercharge after only {gcds.Count(g => g.Tick < hypers[0])} GCDs without Barrel Stabilizer");
    if (seconds >= 60 && encounter.Id == "mch-boss") Require(maxHeat >= 50 || hypers.Count > 0, $"{label}: no Hypercharge and heat never reached 50 (max {maxHeat})");
}
foreach (var level in levels)
{
    Check($"auto_lv{level}_single_target_legal", () => Legality(level, Boss(), $"Lv{level} ST"));
    Check($"auto_lv{level}_aoe_legal", () => Legality(level, Pack(), $"Lv{level} AoE"));
}


// ---------- 2b. the quest-gate states the host can actually be in ----------
// QuestLockInterim=true (host default) treats not-yet-playable gate quests as done; false + no grants leaves the gated actions out.
// The spec lists must keep the job casting (unheated combo, Hot Shot) in those states, not collapse to nothing.
EncounterDefinition Crowd() => new("mch-crowd", "MCH crowd",
    [.. new[] { (0.0, 6.0), (1.0, 6.0), (-1.0, 6.0), (0.0, 7.0), (1.0, 7.0), (-1.0, 7.0) }.Select((p, i) =>
        new EnemyDefinition("mob-" + i, "Dummy mob", new CombatPoint(p.Item1, p.Item2), 50_000_000, false, 10, Attacks: []))]);
foreach (var level in new[] { 30, 54, 60, 80, 100 })
{
    Check($"gates_lv{level}_no_quests_interim_off_still_casts_st", () => { interim = false; Legality(level, Boss(), $"Lv{level} ST noquest", []); });
    Check($"gates_lv{level}_no_quests_interim_off_still_casts_aoe", () => { interim = false; Legality(level, Pack(), $"Lv{level} AoE noquest", []); });
    Check($"gates_lv{level}_no_quests_interim_on_host_default", () => { interim = true; try { Legality(level, Boss(), $"Lv{level} ST interim-on", []); } finally { interim = false; } });
    Check($"gates_lv{level}_only_67233_hypercharge_without_heat_blast", () => { interim = false; Legality(level, Boss(), $"Lv{level} ST 67233", [67233]); });
}
foreach (var level in new[] { 72, 90, 100 })
    Check($"aoe_lv{level}_crowd_of_6_inside_12m_uses_bioblaster_and_auto_crossbow", () =>
    {
        Legality(level, Crowd(), $"Lv{level} crowd");
        var world = World(Kit(level, gateQuests), Crowd());
        world.Advance(seconds * CombatWorld.TicksPerSecond);
        var used = Events(world).Where(e => e.ActorId == "mch" && e.Kind is "cast-started" or "utility-used").Select(e => e.AbilityId).ToHashSet();
        Require(used.Contains("mch.bioblaster"), "Bioblaster never used against 6 targets inside 12 m");
        Require(used.Contains("mch.auto_crossbow") || !used.Contains("mch.hypercharge"), "Auto Crossbow not used during 過熱 against 6 targets");
    });

// ---------- 3. rotation shape per bracket ----------
List<string> Seq(int level, EncounterDefinition encounter, int count = 12)
{
    var world = World(Kit(level, gateQuests), encounter);
    world.Advance(seconds * CombatWorld.TicksPerSecond);
    return Events(world).Where(e => e.ActorId == "mch" && e.Kind == "cast-started" && !OffGlobal(e.AbilityId!)).OrderBy(e => e.Tick).Take(count)
        .Select(e => e.AbilityId!.Replace("mch.", "")).ToList();
}
Check("shape_lv30_combo_hot_shot", () =>
{
    var s = Seq(30, Boss());
    Require(s.Take(3).SequenceEqual(["hot_shot", "split_shot", "slug_shot"]), string.Join(",", s));
    Require(s.Contains("clean_shot"), string.Join(",", s));
});
Check("shape_lv54_heated_combo", () =>
{
    var s = Seq(54, Boss(), 8);
    Require(s.Contains("heated_split_shot") && !s.Contains("split_shot"), string.Join(",", s));
});
Check("shape_lv76_air_anchor_replaces_hot_shot", () =>
{
    var s = Seq(76, Boss(), 10);
    Require(s.Contains("air_anchor") && !s.Contains("hot_shot"), string.Join(",", s));
});
Check("shape_lv90_chain_saw", () => Require(Seq(90, Boss(), 10).Contains("chain_saw"), string.Join(",", Seq(90, Boss(), 10))));
Check("shape_lv96_excavator_after_chain_saw", () =>
{
    var s = Seq(96, Boss(), 16);
    Require(s.Contains("chain_saw") && s.Contains("excavator") && s.IndexOf("chain_saw") < s.IndexOf("excavator"), string.Join(",", s));
});
Check("shape_lv100_full_metal_field_follows_barrel_stabilizer", () =>
{
    var world = World(Kit(100, gateQuests), Boss());
    world.Advance(seconds * CombatWorld.TicksPerSecond);
    var uses = Events(world).Where(e => e.ActorId == "mch" && e.Kind is "cast-started" or "utility-used").Select(e => e.AbilityId).ToList();
    Require(uses.Contains("mch.barrel_stabilizer") && uses.Contains("mch.full_metal_field"), string.Join(",", uses.Take(30)));
    Require(uses.IndexOf("mch.barrel_stabilizer") < uses.IndexOf("mch.full_metal_field"), "FMF before Barrel Stabilizer");
});
Check("shape_aoe_uses_spread_shot_then_scattergun", () =>
{
    Require(Seq(30, Pack(), 6).Contains("spread_shot"), string.Join(",", Seq(30, Pack(), 6)));
    var s = Seq(82, Pack(), 12);
    Require(s.Contains("scattergun") && !s.Contains("spread_shot"), string.Join(",", s));
});

// ---------- 4. gauge and status rules, driven by hand ----------
Check("rule_heat_gain_combo_and_battery_from_lv40", () =>
{
    var world = World(Kit(40, gateQuests), Boss(), auto: false);
    Must(world, "mch.split_shot"); Require(Res(world, "heat") == 5, "heat after split " + Res(world, "heat"));
    Must(world, "mch.slug_shot"); Require(Res(world, "heat") == 10, "heat after slug");
    Must(world, "mch.clean_shot");
    Require(Res(world, "heat") == 15 && Res(world, "battery") == 10, $"after combo heat {Res(world, "heat")} battery {Res(world, "battery")}");
    var lv35 = World(Kit(35, gateQuests), Boss(), auto: false);
    Must(lv35, "mch.split_shot"); Must(lv35, "mch.slug_shot"); Must(lv35, "mch.clean_shot");
    Require(Res(lv35, "battery") == 0, "電能 gained below its unlock level");
});
Check("rule_slug_shot_combo_potency_210_vs_100", () =>
{
    var world = World(Kit(30, gateQuests), Boss(), auto: false);
    Must(world, "mch.slug_shot");              // out of combo: 100
    Must(world, "mch.split_shot"); Must(world, "mch.slug_shot");   // in combo: 210
    var slugs = Events(world).Where(e => e.Kind == "damage" && e.AbilityId == "mch.slug_shot").Select(e => e.Amount).ToList();
    Require(slugs.Count == 2 && Math.Abs(slugs[1] / (double)slugs[0] - 2.1) < 0.03, "slug damage " + string.Join("/", slugs));
});
void FillHeat(CombatWorld world, int target)
{
    for (var guard = 0; guard < 40 && Res(world, "heat") < target; guard++)
    { Must(world, "mch.split_shot"); if (Res(world, "heat") < target) Must(world, "mch.slug_shot"); if (Res(world, "heat") < target) Must(world, "mch.clean_shot"); }
}
Check("rule_hypercharge_costs_50_heat_and_grants_5_stacks_of_overheat", () =>
{
    var world = World(Kit(35, gateQuests), Boss(), auto: false);
    Require(!Use(world, "mch.hypercharge").Accepted, "Hypercharge accepted with 0 heat");
    FillHeat(world, 50);
    var before = Res(world, "heat"); Require(before is >= 50 and <= 100, "heat " + before);
    Must(world, "mch.hypercharge");
    Require(Res(world, "heat") == before - 50, $"heat {before} -> {Res(world, "heat")}");
    Require(Active(world, "過熱") && Stacks(world, "過熱") == 5, "過熱 stacks " + Stacks(world, "過熱"));
});
Check("rule_overheat_adds_20_potency_to_single_target_weaponskills_only", () =>
{
    var plain = World(Kit(35, gateQuests), Boss(), auto: false);
    Must(plain, "mch.split_shot");
    var baseline = Damage(Events(plain), "mch.split_shot");
    var world = World(Kit(35, gateQuests), Boss(), auto: false);
    FillHeat(world, 50); Must(world, "mch.hypercharge"); Must(world, "mch.split_shot");
    var boosted = Events(world).Where(e => e.Kind == "damage" && e.AbilityId == "mch.split_shot").Select(e => e.Amount).Last();
    Require(Math.Abs(boosted / (double)baseline - 160.0 / 140) < 0.03, $"split during 過熱 {boosted} vs {baseline}, expected 160/140");
});
Check("rule_heat_blast_5_uses_1_5s_gcd_and_cuts_gauss_round_recast", () =>
{
    var world = World(Kit(35, gateQuests), Boss(), auto: false);   // Lv35: Gauss Round (2 charges), Heat Blast
    Require(!Use(world, "mch.heat_blast").Accepted, "Heat Blast without 過熱");
    FillHeat(world, 50); Must(world, "mch.hypercharge");
    Must(world, "mch.gauss_round"); Must(world, "mch.gauss_round");
    var charges = Me(world).SkillRecasts?.GetValueOrDefault("mch.gauss_round");
    Require(charges is not null && charges.ReadyAt > world.Tick, "both Gauss Round charges should be spent");
    var ticks = new List<long>();
    for (var i = 0; i < 5; i++) { Must(world, "mch.heat_blast"); ticks.Add(world.Tick); }
    Require(!Use(world, "mch.heat_blast", 3).Accepted, "a sixth Heat Blast was accepted");
    Require(!Active(world, "過熱") || Stacks(world, "過熱") == 0, "stacks left after five Heat Blasts");
    for (var i = 1; i < ticks.Count; i++) Require(ticks[i] - ticks[i - 1] >= 89 && ticks[i] - ticks[i - 1] <= 100, $"Heat Blast gap {ticks[i] - ticks[i - 1]} ticks, expected ~90 (1.5 s, web-informed)");
    // Without the reduction the first charge returns 30 s after its use; five Heat Blasts took ~7.5 s and cut 75 s, so both charges are back.
    Require(Use(world, "mch.gauss_round", 1).Accepted && Use(world, "mch.gauss_round", 1).Accepted, "Gauss Round charges not restored by five Heat Blasts (5 x 15 s)");
});
Check("rule_barrel_stabilizer_makes_hypercharge_free_once", () =>
{
    var world = World(Kit(66, gateQuests), Boss(), auto: false);
    Must(world, "mch.heated_split_shot");
    Require(!Use(world, "mch.hypercharge").Accepted, "Hypercharge with 5 heat");
    Must(world, "mch.barrel_stabilizer");
    Require(Active(world, "超荷預備"), "no 超荷預備");
    var heat = Res(world, "heat");
    Must(world, "mch.hypercharge");
    Require(Res(world, "heat") == heat && Stacks(world, "過熱") == 5, "free Hypercharge changed heat or gave no 過熱");
    Require(!Active(world, "超荷預備"), "超荷預備 not consumed");
    world.Advance(11 * CombatWorld.TicksPerSecond);
    Require(!Use(world, "mch.hypercharge", 1).Accepted, "second Hypercharge accepted without heat or 超荷預備");
});
Check("rule_wildfire_counts_weaponskills_and_detonator_pays_per_hit", () =>
{
    var world = World(Kit(45, gateQuests), Boss(), auto: false);
    Must(world, "mch.split_shot");
    var split = Damage(Events(world), "mch.split_shot");
    Must(world, "mch.wildfire");
    Require(Active(world, "野火"), "no 野火 status");
    Must(world, "mch.hot_shot"); Must(world, "mch.slug_shot");
    Must(world, "mch.detonator");
    Require(!Active(world, "野火"), "野火 still active after 起爆");
    var fire = Damage(Events(world), "mch.wildfire");
    // two weaponskills hit during the window x 100 per hit (Lv45; Trait 293 raises it to 240 from Lv78) against Split Shot 140
    Require(fire > 0 && Math.Abs(fire / (double)split - 200.0 / 140) < 0.05, $"wildfire {fire} vs split {split}, expected 200/140");
    Require(!Use(world, "mch.detonator", 1).Accepted, "起爆 accepted without 野火");
});
Check("rule_wildfire_pays_at_expiry_and_240_per_hit_from_lv78", () =>
{
    var world = World(Kit(78, gateQuests), Boss(), auto: false);
    Must(world, "mch.heated_split_shot");
    var split = Damage(Events(world), "mch.heated_split_shot");
    Must(world, "mch.wildfire"); Must(world, "mch.heated_split_shot");
    world.Advance(12 * CombatWorld.TicksPerSecond);
    var fire = Damage(Events(world), "mch.wildfire");
    Require(fire > 0 && Math.Abs(fire / (double)split - 240.0 / 180) < 0.05, $"wildfire {fire} vs heated split {split}, expected 240/180");
});
Check("rule_rook_spends_all_battery_and_strikes_at_expiry_scaled", () =>
{
    var world = World(Kit(40, gateQuests), Boss(), auto: false);
    for (var guard = 0; guard < 30 && Res(world, "battery") < 60; guard++) { Must(world, "mch.hot_shot"); for (var j = 0; j < 3; j++) Must(world, new[] { "mch.split_shot", "mch.slug_shot", "mch.clean_shot" }[j]); world.Advance(40 * 60); }
    var spent = Res(world, "battery"); Require(spent is >= 50 and <= 100, "battery " + spent);
    var split = 0; { var probe = World(Kit(40, gateQuests), Boss(), auto: false); Must(probe, "mch.split_shot"); split = Damage(Events(probe), "mch.split_shot"); }
    Must(world, "mch.rook_autoturret");
    Require(Res(world, "battery") == 0 && Active(world, "車型浮游砲塔"), "rook did not take the whole gauge");
    world.Advance(10 * CombatWorld.TicksPerSecond);
    var strike = Damage(Events(world), "mch.rook_overdrive");
    var expected = 160.0 * (1 + (spent - 50) / 50.0) / 140.0 * split;
    Require(strike > 0 && Math.Abs(strike - expected) / expected < 0.06, $"rook strike {strike}, expected about {expected:F0} for battery {spent} (160..320, INFERRED linear)");
});
Check("rule_overdrive_ends_the_summon_early_with_the_same_strike", () =>
{
    var world = World(Kit(80, gateQuests), Boss(), auto: false);
    for (var guard = 0; guard < 30 && Res(world, "battery") < 50; guard++) { Must(world, "mch.air_anchor"); Must(world, "mch.heated_split_shot"); Must(world, "mch.heated_slug_shot"); Must(world, "mch.heated_clean_shot"); world.Advance(40 * 60); }
    Must(world, "mch.automaton_queen"); Require(Active(world, "后型自走人偶"), "no queen");
    Require(Use(world, "mch.queen_overdrive", 8).Accepted, "Overdrive refused (shared 6 s recast with the summon)");
    Require(!Active(world, "后型自走人偶"), "queen still present after Overdrive");
    var hits = Events(world).Count(e => e.Kind == "damage" && e.AbilityId == "mch.queen_overdrive");
    world.Advance(15 * CombatWorld.TicksPerSecond);
    Require(Events(world).Count(e => e.Kind == "damage" && e.AbilityId == "mch.queen_overdrive") == hits && hits >= 1, "strike fired twice or never");
});
Check("rule_drill_and_bioblaster_share_charges_lv94_two", () =>
{
    var world = World(Kit(94, gateQuests), Boss(), auto: false);
    Must(world, "mch.drill"); Must(world, "mch.drill");
    Require(!Use(world, "mch.drill", 2).Accepted && !Use(world, "mch.bioblaster", 2).Accepted, "a third charge appeared");
    var low = World(Kit(72, gateQuests), Boss(), auto: false);
    Must(low, "mch.drill"); Require(!Use(low, "mch.bioblaster", 3).Accepted, "Bioblaster not sharing Drill's single charge at Lv72");
});
Check("rule_chain_saw_grants_excavator_ready_from_lv96", () =>
{
    var world = World(Kit(96, gateQuests), Boss(), auto: false);
    Require(!Use(world, "mch.excavator", 1).Accepted, "Excavator without 掘地飛輪預備");
    Must(world, "mch.chain_saw"); Require(Active(world, "掘地飛輪預備"), "no 掘地飛輪預備");
    Must(world, "mch.excavator"); Require(!Active(world, "掘地飛輪預備"), "預備 not consumed");
    var low = World(Kit(90, gateQuests), Boss(), auto: false);
    Must(low, "mch.chain_saw"); Require(!Active(low, "掘地飛輪預備"), "預備 before Lv96");
});
Check("rule_full_metal_field_needs_its_ready_status_lv100", () =>
{
    var world = World(Kit(100, gateQuests), Boss(), auto: false);
    Must(world, "mch.heated_split_shot");
    Require(!Use(world, "mch.full_metal_field", 1).Accepted, "FMF without 全金屬爆發預備");
    Must(world, "mch.barrel_stabilizer"); Require(Active(world, "全金屬爆發預備") && Active(world, "超荷預備"), "Barrel Stabilizer at Lv100 gives both");
    Must(world, "mch.full_metal_field"); Require(!Active(world, "全金屬爆發預備"), "not consumed");
    var lv99 = World(Kit(99, gateQuests), Boss(), auto: false);
    Must(lv99, "mch.heated_split_shot"); Must(lv99, "mch.barrel_stabilizer"); Require(!Active(lv99, "全金屬爆發預備"), "FMF ready before Lv100");
});
Check("rule_determinism_two_runs_same_actions", () =>
{
    string[] Run() { var w = World(Kit(100, gateQuests), Boss()); w.Advance(seconds * CombatWorld.TicksPerSecond);
        return Events(w).Where(e => e.ActorId == "mch" && e.Kind is "cast-started" or "utility-used").Select(e => e.AbilityId + "@" + e.Tick).ToArray(); }
    Require(Run().SequenceEqual(Run()), "two identical runs differ");
});

Console.WriteLine($"MCH KIT {passed}/{passed + failed}");
return failed == 0 ? 0 : 1;
