using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// E28 lane kit-PCT: legality checks for the 繪靈法師 kit and its automatic rotation. Drives the path the original-client rules host uses:
// RunService { OriginalKitRuns } kit grant -> CombatWorld(SpecRotations: true) with AutoCast on (the E22 spec planner, SpecRotation.cs), both as an
// AI companion (rules-timed) and as the client-timed player of tools/suite/tests/route_rotation (intent + immediate confirm, MovementInterruptsHardcasts,
// auto-attacks). PCT is not a starting class, so route_rotation itself does not iterate it. Engineering checks only: nothing here is client or
// human-play evidence. Requires the kit installed in <project>/data/jobs and the engine hooks applied (tools/e28/pct_install.py).
// Usage: Reimagined.PctKit.Checks <project root>   env PCT_SECONDS (default 60)
var project = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
var seconds = int.TryParse(Environment.GetEnvironmentVariable("PCT_SECONDS"), out var s0) && s0 > 0 ? s0 : 60;
var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var inventory = JsonDocument.Parse(File.ReadAllText(Path.Combine(project, "data/jobs/e28-kits/PCT/kit-inventory.json"))).RootElement;
var sheetRows = inventory.GetProperty("actions").EnumerateArray().ToDictionary(a => a.GetProperty("id").GetInt32(), a => a);
var failed = 0; var passed = 0;
var only = Environment.GetEnvironmentVariable("PCT_ONLY");   // optional name filter (comma separated substrings) for quick reruns
void Check(string name, Action body)
{
    if (!string.IsNullOrEmpty(only) && !only.Split(',').Any(name.Contains)) return;
    try { body(); passed++; Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + " :: " + e.Message); }
}
void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
const int T = CombatWorld.TicksPerSecond;
const string Me_ = "pct";

RunState Kit(int level)
{
    var temp = Directory.CreateTempSubdirectory("pct-kit-");
    try
    {
        var service = new RunService(catalog, Path.Combine(temp.FullName, "save.json")) { OriginalKitRuns = true, QuestLockInterim = false };
        Operation Op() => new(Guid.NewGuid().ToString("N"), "owner", "pct");
        service.CreateCharacter(Op(), "THM");
        service.GrantCareerExperience(Op(), "THM", Enumerable.Range(1, 79).Sum(l => RunService.CareerExperienceToNext(l)));   // ClassJob 42 needs Lv80
        service.GrantUnlockFlag(Op(), "jobquest." + inventory.GetProperty("unlockQuestId").GetInt32());
        service.UnlockJob(Op(), "PCT");
        service.SelectJob(Op(), "PCT");
        if (level > 1) service.GrantCareerExperience(Op(), "PCT", Enumerable.Range(1, level - 1).Sum(l => RunService.CareerExperienceToNext(l)));
        var run = service.EnterRun(Op(), new DungeonDefinition("pct-kit", 1, ["boss"]), "pct.foundation", 1).Run!;
        Require(run.PermanentLevelAtEntry == level && run.JobId == "PCT", $"kit PCT Lv{run.PermanentLevelAtEntry}, wanted Lv{level}");
        return run;
    }
    finally { temp.Delete(true); }
}
EncounterDefinition Boss() => new("pct-boss", "PCT dummy", [new EnemyDefinition("boss", "Dummy", new CombatPoint(0, 12), 50_000_000, true, 100, Attacks: [])]);
EncounterDefinition Pack() => new("pct-pack", "PCT pack",
    [.. new[] { (0.0, 12.0), (0.8, 12.0), (-0.8, 12.0), (0.0, 12.8) }.Select((p, i) =>
        new EnemyDefinition(i == 0 ? "boss" : "mob-" + i, "Dummy mob", new CombatPoint(p.Item1, p.Item2), 50_000_000, false, 10, Attacks: []))]);
CombatWorld World(RunState run, EncounterDefinition? encounter, bool auto = true, CombatRules? rules = null)
{
    var world = new CombatWorld(catalog, encounter, rules: rules ?? new CombatRules(SpecRotations: true));
    world.AddActor(Me_, run, new CombatPoint(0, 0));
    world.SetAutoCast(Me_, auto);
    return world;
}
List<CombatEvent> Events(CombatWorld world) { var list = new List<CombatEvent>(); world.EventsSince(0, list); return list; }
ActorSnapshot Me(CombatWorld world) => world.Snapshot().Actors.Single(a => a.Id == Me_);
int ResOf(ActorSnapshot me, string id) => me.Resources?.GetValueOrDefault(id)?.Value ?? 0;
int Res(CombatWorld world, string id) => ResOf(Me(world), id);
KitStatusSnapshot? StatusOf(ActorSnapshot me, long tick, string name) =>
    me.EffectStatuses?.FirstOrDefault(s => s.Name == name && s.TargetId == Me_ && s.ExpiresAt > tick && s.Stacks > 0);
bool Active(CombatWorld world, string name) => StatusOf(Me(world), world.Tick, name) is not null;
int Stacks(CombatWorld world, string name) => StatusOf(Me(world), world.Tick, name)?.Stacks ?? 0;
JsonElement G(string id) => catalog.Ability(id).Gameplay;
bool Flag(string id, string key) => G(id).TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.True;
double Num(string id, string key, double fallback = 0) => G(id).TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : fallback;
bool OffGlobal(string id) => Flag(id, "ogcd");

CombatCommandResult Use(CombatWorld world, string ability, int patienceSeconds = 5, string? target = "boss")
{
    CombatCommandResult last = new(false, "never-tried");
    for (var i = 0; i < patienceSeconds * T; i++)
    {
        last = world.RequestAbility(Me_, ability, target);
        if (last.Accepted) return last;
        if (last.Reason is not ("actor-busy" or "animation-locked" or "cooldown")) return last;
        world.Advance(1);
    }
    return last;
}
void Settle(CombatWorld world) { for (var i = 0; i < 8 * T && (Me(world).Cast is not null); i++) world.Advance(1); }
/// <summary>Request until accepted (timing refusals wait), then let a hard cast finish so its effects are visible.</summary>
void Must(CombatWorld world, string ability, string? target = "boss")
{
    var r = Use(world, ability, 8, target);
    Require(r.Accepted, $"{ability} refused: {r.Reason}");
    Settle(world);
}
string Refusal(CombatWorld world, string ability) { var r = Use(world, ability, 6); Require(!r.Accepted, ability + " was accepted"); return r.Reason; }

// ---------- 1. data and ownership ----------
var levels = new[] { 1, 5, 10, 15, 20, 25, 30, 35, 45, 50, 54, 60, 70, 74, 80, 82, 84, 86, 88, 90, 92, 94, 96, 98, 100 };
var placeholders = new HashSet<int>(inventory.GetProperty("actions").EnumerateArray().Where(a => a.GetProperty("placeholder").GetBoolean()).Select(a => a.GetProperty("id").GetInt32()));
Check("data_job_and_spec_cover_1_to_100", () =>
{
    var job = catalog.Job("PCT");
    Require(job.PromotionLevel == 80 && job.BaseJobId is null && job.PartyRole == "damage", "job shape (ClassJob 42 StartingLevel 80)");
    Require(catalog.Kits.TryGetValue("PCT", out var kit) && kit.Spec is not null, "no kit/spec loaded");
    for (var l = 1; l <= 100; l++) Require(kit!.Spec!.For(l) is not null, "no spec bracket at Lv" + l);
    Require(kit!.Resources.Select(r => r.Id).OrderBy(x => x, StringComparer.Ordinal)
        .SequenceEqual(new[] { "creatureCanvas", "creatureNext", "landscapeCanvas", "paint", "palette", "portrait", "weaponCanvas" }), "gauges");
    Require(placeholders.SetEquals([34689, 35347, 34690, 35348, 34691, 35349]), "hotbar containers");
});
Check("data_every_sheet_action_has_a_catalog_ability_or_a_reason", () =>
{
    foreach (var a in inventory.GetProperty("actions").EnumerateArray())
    {
        var id = a.GetProperty("id").GetInt32();
        var mapped = a.GetProperty("catalogAbility").ValueKind == JsonValueKind.String;
        var lb = a.GetProperty("limitBreakTier").ValueKind == JsonValueKind.Number;
        Require(mapped || lb || placeholders.Contains(id), $"Action {id} {a.GetProperty("name").GetString()} has neither an ability nor a recorded reason");
        if (!mapped) continue;
        var ability = catalog.Ability(a.GetProperty("catalogAbility").GetString()!);
        Require(ability.Name == a.GetProperty("name").GetString(), $"name {ability.Name} != sheet");
        Require(ability.MinPermanentLevel == Math.Max(1, a.GetProperty("unlockLevel").GetInt32()), $"{ability.Id} grant level");
        Require(ability.RequiredQuestId == 0, $"{ability.Id} has a quest gate the sheet does not have");
        var g = ability.Gameplay;
        Require(Math.Abs((g.TryGetProperty("castSeconds", out var c) ? c.GetDouble() : 0) - a.GetProperty("castSeconds").GetDouble()) < 1e-6, ability.Id + " cast");
        if (a.GetProperty("gcd").GetBoolean()) Require(Math.Abs(Num(ability.Id, "gcdSeconds", 2.5) - a.GetProperty("recastSeconds").GetDouble()) < 1e-6, ability.Id + " gcd recast");
        else Require(OffGlobal(ability.Id), ability.Id + " should be oGCD");
        var element = g.TryGetProperty("element", out var e) ? e.GetString() : null;
        Require(element is not ("fire" or "ice" or "thunder"), ability.Id + " uses a BLM element string");
    }
});
HashSet<string> Expected(int level) => inventory.GetProperty("actions").EnumerateArray()
    .Where(a => a.GetProperty("catalogAbility").ValueKind == JsonValueKind.String && Math.Max(1, a.GetProperty("unlockLevel").GetInt32()) <= level)
    .Select(a => a.GetProperty("catalogAbility").GetString()!).ToHashSet();
foreach (var level in levels)
    Check($"owned_lv{level}_matches_sheet_levels", () =>
    {
        var owned = Kit(level).Abilities.Keys.ToHashSet();
        var expected = Expected(level);
        Require(owned.SetEquals(expected), $"missing [{string.Join(",", expected.Except(owned))}] extra [{string.Join(",", owned.Except(expected))}]");
    });

// ---------- 2. automatic rotation legality, per level, ST and AoE, rules-timed (AI companion) ----------
string? Illegal(string id, ActorSnapshot prev, long tick, int level)
{
    bool Has(string n) => StatusOf(prev, tick, n) is not null;
    int Gauge(string n) => ResOf(prev, n);
    var sub = Has("減色混合"); var h1 = Has("乙太色調"); var h2 = Has("乙太色調II");
    switch (id.Replace("pct.", ""))
    {
        case "fire_in_red": return sub || level >= 5 && h1 || level >= 15 && h2 ? "fire while hue/subtractive" : null;
        case "fire_ii_in_red": return sub || level >= 35 && h1 || level >= 45 && h2 ? "fire II while hue/subtractive" : null;
        case "aero_in_green" or "aero_ii_in_green": return !h1 || sub ? "aero without 乙太色調" : null;
        case "water_in_blue" or "water_ii_in_blue": return !h2 || sub ? "water without 乙太色調II" : null;
        case "blizzard_in_cyan" or "blizzard_ii_in_cyan": return !sub || h1 || h2 ? "blizzard outside a fresh 減色混合" : null;
        case "stone_in_yellow" or "stone_ii_in_yellow": return !sub || !h1 ? "stone without 減色混合+乙太色調" : null;
        case "thunder_in_magenta" or "thunder_ii_in_magenta": return !sub || !h2 ? "thunder without 減色混合+乙太色調II" : null;
        case "holy_in_white": return Gauge("paint") < 1 || Has("色調反轉") ? "holy without white paint" : null;
        case "comet_in_black": return Gauge("paint") < 1 || !Has("色調反轉") ? "comet without black paint" : null;
        case "subtractive_palette": return sub || Gauge("palette") < 50 && !Has("減色混合預備") ? "subtractive without 50 palette/預備" : null;
        case "pom_motif": return Gauge("creatureCanvas") != 0 || Gauge("creatureNext") != 0 ? "pom motif out of order" : null;
        case "wing_motif": return Gauge("creatureCanvas") != 0 || Gauge("creatureNext") != 1 ? "wing motif out of order" : null;
        case "claw_motif": return Gauge("creatureCanvas") != 0 || Gauge("creatureNext") != 2 ? "claw motif out of order" : null;
        case "maw_motif": return Gauge("creatureCanvas") != 0 || Gauge("creatureNext") != 3 ? "maw motif out of order" : null;
        case "hammer_motif": return Gauge("weaponCanvas") != 0 || Has("重錘連擊") ? "hammer motif on a full canvas" : null;
        case "starry_sky_motif": return Gauge("landscapeCanvas") != 0 || Has("星空構想") ? "starry motif on a full canvas" : null;
        case "pom_muse": return Gauge("creatureCanvas") != 1 ? "pom muse without pom" : null;
        case "winged_muse": return Gauge("creatureCanvas") != 2 ? "winged muse without wing" : null;
        case "clawed_muse": return Gauge("creatureCanvas") != 3 ? "clawed muse without claw" : null;
        case "fanged_muse": return Gauge("creatureCanvas") != 4 ? "fanged muse without maw" : null;
        case "striking_muse": return Gauge("weaponCanvas") != 1 ? "striking muse without hammer" : null;
        case "starry_muse": return Gauge("landscapeCanvas") != 1 ? "starry muse without starry sky" : null;
        case "mog_of_the_ages": return Gauge("portrait") != 1 ? "mog without moogle portrait" : null;
        case "retribution_of_the_madeen": return Gauge("portrait") != 2 ? "madeen without madeen portrait" : null;
        case "hammer_stamp": return !Has("重錘連擊") || level >= 86 && StatusOf(prev, tick, "重錘連擊")!.Stacks != 3 ? "stamp out of order" : null;
        case "hammer_brush": return !Has("重錘連擊") || StatusOf(prev, tick, "重錘連擊")!.Stacks != 2 ? "brush out of order" : null;
        case "polishing_hammer": return !Has("重錘連擊") || StatusOf(prev, tick, "重錘連擊")!.Stacks != 1 ? "polishing out of order" : null;
        case "star_prism": return !Has("天星棱光預備") ? "star prism without 天星棱光預備" : null;
        case "tempera_grassa": return !Has("坦培拉塗層") ? "grassa without coat" : null;
        default: return null;
    }
}
List<CombatEvent> Legality(int level, EncounterDefinition encounter, string label, int secs)
{
    var run = Kit(level);
    var world = World(run, encounter);
    var owned = run.Abilities.Keys.ToHashSet();
    var prev = Me(world);
    long seq = 0;
    var buffer = new List<CombatEvent>();
    var mine = new List<CombatEvent>();
    var hyperAt = new HashSet<long>();      // ticks of GCD starts that ran under 繪靈幻景 (shortened recast is legal there)
    for (var t = 0; t < secs * T; t++)
    {
        world.Advance(1);
        buffer.Clear(); world.EventsSince(seq, buffer);
        if (buffer.Count > 0) seq = buffer.Max(e => e.Sequence);
        var now = Me(world);
        foreach (var e in buffer.Where(e => e.ActorId == Me_))
        {
            mine.Add(e);
            if (e.Kind is not ("cast-started" or "utility-used") || e.AbilityId is null) continue;
            Require(owned.Contains(e.AbilityId), $"{label}: used {e.AbilityId} that Lv{level} does not own");
            Require(catalog.Ability(e.AbilityId).MinPermanentLevel <= level, $"{label}: {e.AbilityId} above level");
            if (Illegal(e.AbilityId, prev, e.Tick - 1, level) is { } why) throw new InvalidOperationException($"{label}: tick {e.Tick} {e.AbilityId}: {why}");
            if (StatusOf(prev, e.Tick - 1, "繪靈幻景") is not null && StatusOf(prev, e.Tick - 1, "星空構想") is not null && Flag(e.AbilityId, "pctHyperphantasia")) hyperAt.Add(e.Tick);
        }
        foreach (var (id, r) in now.Resources ?? new Dictionary<string, ResourceSnapshot>())
            Require(r.Value >= 0 && (r.Maximum == 0 || r.Value <= r.Maximum), $"{label}: resource {id} {r.Value}/{r.Maximum} at tick {world.Tick}");
        Require(now.AstralFire == 0 && now.UmbralIce == 0 && now.UmbralHearts == 0 && now.AstralSoul == 0 && now.Polyglot == 0 && !now.Thunderhead,
            $"{label}: BLM element state appeared on a PCT at tick {world.Tick}");
        Require(now.Mana >= 0 && now.Mana <= now.MaxMana && now.Health > 0, $"{label}: MP/HP out of range");
        prev = now;
    }
    Require(!mine.Any(e => e.Kind is "cast-cancelled" or "cast-fizzled"), $"{label}: cancelled " + string.Join(",", mine.Where(e => e.Kind == "cast-cancelled").Select(e => e.AbilityId + ":" + e.Detail)));
    var uses = mine.Where(e => e.Kind is "cast-started" or "utility-used").ToList();
    Require(uses.Count >= secs / 4, $"{label}: only {uses.Count} actions in {secs}s");
    var lastQuarter = uses.Count(u => u.Tick >= secs * T * 3 / 4);
    Require(lastQuarter >= secs / 16, $"{label}: the rotation stalled: {lastQuarter} actions in the last quarter of {secs}s");
    // GCD cadence: next GCD start >= the previous GCD's sheet recast (x0.75 when it ran under 繪靈幻景), minus one tick
    var gcds = uses.Where(u => u.Kind == "cast-started" && !OffGlobal(u.AbilityId!)).OrderBy(u => u.Tick).ToList();
    for (var i = 1; i < gcds.Count; i++)
    {
        var p = gcds[i - 1].AbilityId!;
        var floor = Num(p, "gcdSeconds", 2.5) * (hyperAt.Contains(gcds[i - 1].Tick) ? 0.75 : 1);
        Require(gcds[i].Tick - gcds[i - 1].Tick >= Math.Floor(floor * T) - 1, $"{label}: GCD gap {gcds[i].Tick - gcds[i - 1].Tick} after {p} at tick {gcds[i].Tick} (floor {floor}s)");
    }
    // oGCD groups: uses <= charges + elapsed / recast
    foreach (var group in uses.Where(u => OffGlobal(u.AbilityId!)).GroupBy(u => G(u.AbilityId!).TryGetProperty("cooldownGroup", out var cg) ? cg.GetString()! : u.AbilityId!))
    {
        var a = group.First().AbilityId!;
        var recast = Num(a, "cooldownSeconds");
        if (G(a).TryGetProperty("cooldownByPermanentLevel", out var cbl)) foreach (var p in cbl.EnumerateObject()) if (level >= int.Parse(p.Name)) recast = p.Value.GetDouble();
        if (recast <= 0) continue;
        var charges = group.Select(u => u.AbilityId!).Distinct().Max(id =>
        {
            var c = Num(id, "maxCharges", 1);
            if (G(id).TryGetProperty("chargesByPermanentLevel", out var tb)) foreach (var p in tb.EnumerateObject()) if (level >= int.Parse(p.Name)) c = p.Value.GetDouble();
            return c;
        });
        var allowed = charges + Math.Floor(secs / recast);
        Require(group.Count() <= allowed, $"{label}: group {group.Key} used {group.Count()} times, at most {allowed} legal (charges {charges}, recast {recast}s)");
    }
    int Count(params string[] ids) => uses.Count(u => ids.Contains(u.AbilityId!));
    Require(Count("pct.hammer_stamp", "pct.hammer_brush", "pct.polishing_hammer") <= 3 * Count("pct.striking_muse"), $"{label}: more hammers than 3 x 重錘構想");
    Require(Count("pct.blizzard_in_cyan", "pct.stone_in_yellow", "pct.thunder_in_magenta", "pct.blizzard_ii_in_cyan", "pct.stone_ii_in_yellow", "pct.thunder_ii_in_magenta")
        <= 3 * Count("pct.subtractive_palette"), $"{label}: more subtractive spells than 3 x 減色混合");
    Require(Count("pct.comet_in_black") <= Count("pct.subtractive_palette"), $"{label}: more 隕星之黑 than 色調反轉");
    Require(Count("pct.star_prism") <= Count("pct.starry_muse"), $"{label}: more 天星棱光 than 星空構想");
    return mine;
}
foreach (var level in levels)
{
    Check($"auto_lv{level}_single_target_legal", () => Legality(level, Boss(), $"Lv{level} ST", seconds));
    Check($"auto_lv{level}_aoe_legal", () => Legality(level, Pack(), $"Lv{level} AoE", seconds));
}

// ---------- 2b. the client-timed player path of route_rotation (intent + confirm, MovementInterruptsHardcasts, auto-attacks) ----------
foreach (var level in new[] { 30, 60, 80, 90, 100 })
    Check($"client_timed_lv{level}_confirms_never_refused_or_cancelled", () =>
    {
        var run = Kit(level);
        var world = new CombatWorld(catalog, Boss(), rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true))
        { AutoAttacks = true, LimitBreakArea = false };
        world.AddActor(Me_, run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
        world.SetAutoCast(Me_, true);
        world.SetClientTimed(Me_, true);
        world.SetTarget(Me_, "boss");
        var confirmed = 0;
        for (var t = 0; t < seconds * T; t++)
        {
            world.Advance();
            if (world.PendingIntent(Me_) is not { } intent) continue;
            var (result, _) = world.ConfirmIntent(Me_, intent.AbilityId, intent.TargetId);
            Require(result.Accepted, $"confirm of {intent.AbilityId} refused: {result.Reason} at tick {world.Tick}");
            Require(run.Abilities.ContainsKey(intent.AbilityId), $"intent {intent.AbilityId} not owned");
            confirmed++;
        }
        var events = Events(world).Where(e => e.ActorId == Me_).ToList();
        Require(!events.Any(e => e.Kind == "cast-cancelled"), "cancelled: " + string.Join(",", events.Where(e => e.Kind == "cast-cancelled").Select(e => e.AbilityId + ":" + e.Detail)));
        Require(confirmed >= seconds / 4, $"only {confirmed} confirms");
    });

// ---------- 3. rotation shape per bracket ----------
List<string> UsesOf(int level, EncounterDefinition encounter, int secs)
{
    var world = World(Kit(level), encounter);
    world.Advance(secs * T);
    return Events(world).Where(e => e.ActorId == Me_ && e.Kind is "cast-started" or "utility-used").OrderBy(e => e.Sequence).Select(e => e.AbilityId!.Replace("pct.", "")).ToList();
}
Check("shape_lv1_fire_in_red_only", () => { var u = UsesOf(1, Boss(), 20); Require(u.Count >= 6 && u.All(x => x == "fire_in_red"), string.Join(",", u)); });
Check("shape_lv15_fire_aero_water_chain", () =>
{
    var u = UsesOf(15, Boss(), 20).Where(x => x is "fire_in_red" or "aero_in_green" or "water_in_blue").Take(6).ToList();
    Require(u.SequenceEqual(["fire_in_red", "aero_in_green", "water_in_blue", "fire_in_red", "aero_in_green", "water_in_blue"]), string.Join(",", u));
});
Check("shape_lv50_prepull_motifs_then_muses_and_hammers", () =>
{
    var world = World(Kit(50), Boss());
    world.Advance(40 * T);
    var ev = Events(world).Where(e => e.ActorId == Me_).ToList();
    var starts = ev.Where(e => e.Kind == "cast-started").OrderBy(e => e.Sequence).ToList();
    Require(starts.Count >= 2 && starts.Take(2).All(e => e.AbilityId is "pct.pom_motif" or "pct.hammer_motif"), string.Join(",", starts.Take(4).Select(e => e.AbilityId)));
    foreach (var m in starts.Take(2))
        Require(ev.Any(c => c.Kind == "cast-completed" && c.AbilityId == m.AbilityId && c.Tick == m.Tick), m.AbilityId + " was not instant before the pull");
    var used = ev.Where(e => e.Kind is "cast-started" or "utility-used").Select(e => e.AbilityId).ToHashSet();
    foreach (var a in new[] { "pct.pom_muse", "pct.striking_muse", "pct.hammer_stamp", "pct.wing_motif", "pct.winged_muse", "pct.mog_of_the_ages" })
        Require(used.Contains(a), a + " never used in 40 s at Lv50: " + string.Join(",", ev.Where(e => e.Kind is "cast-started" or "utility-used").Select(e => e.AbilityId!.Replace("pct.", ""))));
});
Check("shape_lv80_starry_muse_subtractive_and_holy_no_comet", () =>
{
    var u = UsesOf(80, Boss(), 90).ToHashSet();
    foreach (var a in new[] { "starry_sky_motif", "starry_muse", "subtractive_palette", "blizzard_in_cyan", "stone_in_yellow", "thunder_in_magenta" }) Require(u.Contains(a), a + " missing: " + string.Join(",", u));
    Require(!u.Contains("comet_in_black") && !u.Contains("rainbow_drip") && !u.Contains("star_prism"), "Lv90+ actions at Lv80");
});
Check("shape_lv86_hammer_combo_order", () =>
{
    var u = UsesOf(86, Boss(), 40).Where(x => x.Contains("hammer") && !x.Contains("motif")).Take(4).ToList();
    Require(u.Count >= 3 && u.Take(3).SequenceEqual(["hammer_stamp", "hammer_brush", "polishing_hammer"]), string.Join(",", u));
});
Check("shape_lv90_comet_in_black", () => Require(UsesOf(90, Boss(), 90).Contains("comet_in_black"), "no comet in 90 s"));
Check("shape_lv92_rainbow_drip_after_hyperphantasia", () => Require(UsesOf(92, Boss(), 60).Contains("rainbow_drip"), "no rainbow drip in 60 s"));
Check("shape_lv96_four_creatures_and_madeen", () =>
{
    var u = UsesOf(96, Boss(), 120);
    foreach (var a in new[] { "claw_motif", "maw_motif", "clawed_muse", "fanged_muse", "retribution_of_the_madeen" }) Require(u.Contains(a), a + " missing: " + string.Join(",", u));
});
Check("shape_lv100_star_prism_and_full_burst", () =>
{
    var u = UsesOf(100, Boss(), 120);
    foreach (var a in new[] { "starry_muse", "star_prism", "rainbow_drip", "comet_in_black", "polishing_hammer" }) Require(u.Contains(a), a + " missing: " + string.Join(",", u));
    Require(u.IndexOf("starry_muse") < u.IndexOf("star_prism"), "star prism before starry muse");
});
Check("shape_aoe_uses_area_chain_from_lv25", () =>
{
    var u = UsesOf(30, Pack(), 20);
    Require(u.Contains("fire_ii_in_red") && !u.Contains("fire_in_red"), string.Join(",", u));
    var v = UsesOf(90, Pack(), 60);
    Require(v.Contains("blizzard_ii_in_cyan") && v.Contains("holy_in_white"), string.Join(",", v));
});

// ---------- 4. gauge and status rules, driven by hand ----------
Check("rule_hue_chain_and_lv4_fire_repeat", () =>
{
    var w = World(Kit(15), Boss(), auto: false);
    Must(w, "pct.fire_in_red"); Require(Active(w, "乙太色調"), "no 乙太色調");
    Require(Refusal(w, "pct.fire_in_red") == "forbidden-while-乙太色調", "fire under 乙太色調 at Lv15");
    Require(!Use(w, "pct.water_in_blue").Accepted, "water before aero");
    Must(w, "pct.aero_in_green"); Require(!Active(w, "乙太色調") && Active(w, "乙太色調II"), "aero did not move the hue");
    Must(w, "pct.water_in_blue"); Require(!Active(w, "乙太色調II"), "water kept the hue");
    Must(w, "pct.fire_in_red");
    var low = World(Kit(4), Boss(), auto: false);
    Must(low, "pct.fire_in_red"); Must(low, "pct.fire_in_red");    // 勁風之綠 not learnt: the button stays 火焰之紅
});
void Cycle(CombatWorld w, string suffix = "") { Must(w, "pct.fire" + suffix + "_in_red"); Must(w, "pct.aero" + suffix + "_in_green"); Must(w, "pct.water" + suffix + "_in_blue"); }
Check("rule_palette_from_lv60_paint_from_lv80", () =>
{
    var w59 = World(Kit(59), Boss(), auto: false); Cycle(w59); Settle(w59); Require(Res(w59, "palette") == 0, "palette below Lv60");
    var w60 = World(Kit(60), Boss(), auto: false); Cycle(w60); Settle(w60); Require(Res(w60, "palette") == 25 && Res(w60, "paint") == 0, $"Lv60 palette {Res(w60, "palette")} paint {Res(w60, "paint")}");
    var w80 = World(Kit(80), Boss(), auto: false); Cycle(w80); Settle(w80); Require(Res(w80, "palette") == 25 && Res(w80, "paint") == 1, $"Lv80 palette {Res(w80, "palette")} paint {Res(w80, "paint")}");
});
Check("rule_subtractive_palette_costs_50_and_gives_three_subtractive_spells", () =>
{
    var w = World(Kit(60), Boss(), auto: false);
    Cycle(w); Settle(w);
    Require(Refusal(w, "pct.subtractive_palette") == "insufficient-palette", "subtractive at 25 palette");
    Cycle(w); Settle(w); Require(Res(w, "palette") == 50, "palette " + Res(w, "palette"));
    Must(w, "pct.subtractive_palette");
    Require(Res(w, "palette") == 0 && Stacks(w, "減色混合") == 3, $"palette {Res(w, "palette")} stacks {Stacks(w, "減色混合")}");
    Require(Refusal(w, "pct.fire_in_red") == "forbidden-while-減色混合", "fire under 減色混合");
    Require(!Use(w, "pct.subtractive_palette").Accepted, "second subtractive while active");
    Must(w, "pct.blizzard_in_cyan"); Must(w, "pct.stone_in_yellow"); Must(w, "pct.thunder_in_magenta"); Settle(w);
    Require(!Active(w, "減色混合"), "減色混合 left after three spells");
    Must(w, "pct.fire_in_red");
});
Check("rule_subtractive_spells_cost_400_mp_palette_spells_300", () =>
{
    var w = World(Kit(60), Boss(), auto: false);
    Cycle(w); Cycle(w); Settle(w); Must(w, "pct.subtractive_palette"); Must(w, "pct.blizzard_in_cyan"); Settle(w);
    var done = Events(w).Where(e => e.Kind == "cast-completed").GroupBy(e => e.AbilityId!).ToDictionary(g => g.Key, g => g.First().Amount);
    Require(done["pct.fire_in_red"] == 300 && done["pct.water_in_blue"] == 300 && done["pct.blizzard_in_cyan"] == 400, string.Join(",", done.Select(p => p.Key + "=" + p.Value)));
});
Check("rule_motif_instant_out_of_combat_3s_cast_4s_gcd_in_combat", () =>
{
    var w = World(Kit(30), Boss(), auto: false);
    Must(w, "pct.pom_motif");
    var ev = Events(w);
    var start = ev.Single(e => e.Kind == "cast-started" && e.AbilityId == "pct.pom_motif").Tick;
    Require(ev.Any(e => e.Kind == "cast-completed" && e.AbilityId == "pct.pom_motif" && e.Tick == start), "motif not instant out of combat");
    Require(Res(w, "creatureCanvas") == 1 && Me(w).NextCastAt - start >= 4 * T - 1, $"canvas {Res(w, "creatureCanvas")} gcd {Me(w).NextCastAt - start}");
    Must(w, "pct.pom_muse"); Require(Res(w, "creatureCanvas") == 0 && Res(w, "creatureNext") == 1, "pom muse did not clear the canvas");
    Must(w, "pct.fire_in_red"); Settle(w);   // in combat now
    Must(w, "pct.wing_motif");
    var started = Events(w).Last(e => e.Kind == "cast-started" && e.AbilityId == "pct.wing_motif").Tick;
    Settle(w);
    var completed = Events(w).Last(e => e.Kind == "cast-completed" && e.AbilityId == "pct.wing_motif").Tick;
    Require(completed - started >= 3 * T - 1 && completed - started <= 3 * T + 1, $"wing motif cast {completed - started} ticks, sheet 3.0 s");
    Require(Res(w, "creatureCanvas") == 2, "wing not painted");
});
Check("rule_creature_cycle_moogle_lv30_and_madeen_lv96", () =>
{
    var w = World(Kit(30), Boss(), auto: false);
    Require(!Use(w, "pct.wing_motif").Accepted, "wing before pom");
    Must(w, "pct.pom_motif"); Must(w, "pct.pom_muse"); Must(w, "pct.wing_motif"); Must(w, "pct.winged_muse");
    Require(Res(w, "portrait") == 1 && Res(w, "creatureNext") == 0, $"portrait {Res(w, "portrait")} next {Res(w, "creatureNext")}");
    Must(w, "pct.mog_of_the_ages"); Require(Res(w, "portrait") == 0, "moogle not spent");
    Require(!Use(w, "pct.mog_of_the_ages", 1).Accepted, "mog without portrait");
    var h = World(Kit(96), Boss(), auto: false);
    Must(h, "pct.pom_motif"); Must(h, "pct.pom_muse"); Must(h, "pct.wing_motif"); Must(h, "pct.winged_muse");
    Require(Res(h, "creatureNext") == 2 && !Use(h, "pct.pom_motif", 1).Accepted, "Lv96 cycle should continue with claw");
    Must(h, "pct.mog_of_the_ages");
    Must(h, "pct.claw_motif"); Must(h, "pct.clawed_muse"); Must(h, "pct.maw_motif");
    h.Advance(40 * T);   // the three Lv96 charges are spent: one recharges after 40 s (Action 34673 recast 40)
    Must(h, "pct.fanged_muse", "boss");
    Require(Res(h, "portrait") == 2 && Res(h, "creatureNext") == 0, $"madeen portrait {Res(h, "portrait")}");
    Require(!Use(h, "pct.mog_of_the_ages", 1).Accepted, "mog with the madeen portrait");
    Must(h, "pct.retribution_of_the_madeen", "boss"); Require(Res(h, "portrait") == 0, "madeen not spent");
});
Check("rule_living_muse_charges_2_then_3_from_lv96", () =>
{
    int Spent(int level)
    {
        var w = World(Kit(level), Boss(), auto: false);
        var n = 0;
        foreach (var (motif, muse) in new[] { ("pct.pom_motif", "pct.pom_muse"), ("pct.wing_motif", "pct.winged_muse"), (level >= 96 ? "pct.claw_motif" : "pct.pom_motif", level >= 96 ? "pct.clawed_muse" : "pct.pom_muse") })
        { Must(w, motif); if (Use(w, muse, 2).Accepted) n++; }
        return n;
    }
    Require(Spent(95) == 2 && Spent(96) == 3, $"charges Lv95 {Spent(95)} Lv96 {Spent(96)}");
});
Check("rule_hammer_time_combat_only_three_stacks_and_lv86_order", () =>
{
    var w = World(Kit(86), Boss(), auto: false);
    Must(w, "pct.hammer_motif");
    Require(Refusal(w, "pct.striking_muse") == "requires-combat", "striking muse out of combat");
    Must(w, "pct.fire_in_red"); Settle(w);
    Must(w, "pct.striking_muse"); Require(Stacks(w, "重錘連擊") == 3 && Res(w, "weaponCanvas") == 0, "重錘連擊 3 stacks");
    Require(!Use(w, "pct.hammer_brush", 1).Accepted && !Use(w, "pct.polishing_hammer", 1).Accepted, "brush/polishing before stamp");
    Must(w, "pct.hammer_stamp"); Require(!Use(w, "pct.hammer_stamp", 1).Accepted, "second stamp at Lv86");
    Must(w, "pct.hammer_brush"); Must(w, "pct.polishing_hammer"); Require(!Active(w, "重錘連擊"), "stacks left");
    Must(w, "pct.hammer_motif"); Require(Use(w, "pct.striking_muse", 2).Accepted, "second 重錘構想 charge at Lv86");
    var low = World(Kit(85), Boss(), auto: false);
    Must(low, "pct.hammer_motif"); Must(low, "pct.fire_in_red"); Settle(low); Must(low, "pct.striking_muse");
    Must(low, "pct.hammer_stamp"); Must(low, "pct.hammer_stamp"); Must(low, "pct.hammer_stamp"); Require(!Active(low, "重錘連擊"), "Lv85 three stamps");
    Must(low, "pct.hammer_motif"); Require(Use(low, "pct.striking_muse", 2) is { Accepted: false, Reason: "cooldown" }, "a second charge at Lv85");
});
Check("rule_starry_muse_lv100_buffs_free_subtractive_hyperphantasia_rainbow_and_star_prism", () =>
{
    var w = World(Kit(100), Boss(), auto: false);
    Must(w, "pct.starry_sky_motif");
    Must(w, "pct.fire_in_red"); Settle(w);
    var plain = Events(w).Where(e => e.Kind == "damage" && e.AbilityId == "pct.fire_in_red").Select(e => e.Amount).First();
    Must(w, "pct.aero_in_green"); Must(w, "pct.water_in_blue"); Settle(w);
    Must(w, "pct.starry_muse");
    foreach (var s in new[] { "星空構想", "減色混合預備", "天星棱光預備" }) Require(Active(w, s), "no " + s);
    Require(Stacks(w, "繪靈幻景") == 5, "繪靈幻景 stacks " + Stacks(w, "繪靈幻景"));
    var palette = Res(w, "palette");
    Must(w, "pct.subtractive_palette"); Require(Res(w, "palette") == palette && !Active(w, "減色混合預備"), "subtractive not free with 減色混合預備");
    Must(w, "pct.blizzard_in_cyan");
    var b = Events(w).Last(e => e.Kind == "cast-started" && e.AbilityId == "pct.blizzard_in_cyan").Tick;
    Require(Me(w).NextCastAt - b >= (long)Math.Floor(3.3 * 0.75 * T) - 1 && Me(w).NextCastAt - b <= (long)Math.Ceiling(3.3 * 0.75 * T) + 1, $"blizzard GCD {Me(w).NextCastAt - b} ticks under 繪靈幻景");
    Settle(w);
    var cast = Events(w).Last(e => e.Kind == "cast-completed" && e.AbilityId == "pct.blizzard_in_cyan").Tick - b;
    Require(Math.Abs(cast - 2.3 * 0.75 * T) <= 2, $"blizzard cast {cast} ticks, expected {2.3 * 0.75 * T}");
    Require(Stacks(w, "繪靈幻景") == 4, "a stack was not spent");
    Must(w, "pct.stone_in_yellow"); Must(w, "pct.thunder_in_magenta"); Must(w, "pct.fire_in_red"); Must(w, "pct.aero_in_green"); Settle(w);
    Require(!Active(w, "繪靈幻景") && Active(w, "彩虹點滴效果提高"), "five spells did not grant 彩虹點滴效果提高");
    var boosted = Events(w).Where(e => e.Kind == "damage" && e.AbilityId == "pct.fire_in_red").Select(e => e.Amount).Last();
    Require(Math.Abs(boosted / (double)plain - 1.05) < 0.01, $"星空構想 fire {boosted} vs {plain}, expected x1.05");
    Must(w, "pct.rainbow_drip");
    var r = Events(w).Last(e => e.Kind == "cast-started" && e.AbilityId == "pct.rainbow_drip").Tick;
    Require(Events(w).Any(e => e.Kind == "cast-completed" && e.AbilityId == "pct.rainbow_drip" && e.Tick == r), "rainbow drip not instant with 彩虹點滴效果提高");
    Require(!Active(w, "彩虹點滴效果提高"), "彩虹點滴效果提高 not consumed");
    Must(w, "pct.star_prism"); Settle(w);
    Require(!Active(w, "天星棱光預備") && Events(w).Any(e => e.Kind == "damage" && e.AbilityId == "pct.star_prism"), "star prism did not resolve");
    Require(!Use(w, "pct.star_prism", 1).Accepted, "second star prism");
});
Check("rule_hyperphantasia_needs_lv82_and_rainbow_bright_needs_lv92", () =>
{
    var w81 = World(Kit(81), Boss(), auto: false); Must(w81, "pct.starry_sky_motif"); Must(w81, "pct.fire_in_red"); Settle(w81); Must(w81, "pct.starry_muse");
    Require(!Active(w81, "繪靈幻景") && Active(w81, "減色混合預備") && !Active(w81, "天星棱光預備"), "Lv81 starry muse statuses");
    var w91 = World(Kit(91), Boss(), auto: false); Must(w91, "pct.starry_sky_motif"); Must(w91, "pct.fire_in_red"); Settle(w91); Must(w91, "pct.starry_muse");
    Require(Stacks(w91, "繪靈幻景") == 5, "Lv91 繪靈幻景");
    Must(w91, "pct.aero_in_green"); Must(w91, "pct.water_in_blue"); Must(w91, "pct.fire_in_red"); Must(w91, "pct.aero_in_green"); Must(w91, "pct.water_in_blue"); Settle(w91);
    Require(!Active(w91, "繪靈幻景") && !Active(w91, "彩虹點滴效果提高"), "彩虹點滴效果提高 before Lv92");
    Require(!Use(w91, "pct.rainbow_drip", 1).Accepted, "Lv91 does not own 彩虹點滴");
});
Check("rule_monochrome_tones_lv90_holy_and_comet_are_exclusive", () =>
{
    var w = World(Kit(90), Boss(), auto: false);
    Cycle(w); Cycle(w); Settle(w); Require(Res(w, "paint") == 2 && Res(w, "palette") == 50, "paint/palette");
    Must(w, "pct.subtractive_palette"); Require(Active(w, "色調反轉"), "no 色調反轉 at Lv90");
    Require(Refusal(w, "pct.holy_in_white") == "forbidden-while-色調反轉", "holy under 色調反轉");
    Must(w, "pct.comet_in_black"); Require(Res(w, "paint") == 1 && !Active(w, "色調反轉"), "comet did not spend the black paint");
    Must(w, "pct.holy_in_white"); Require(Res(w, "paint") == 0, "holy did not spend white paint");
    Require(!Use(w, "pct.holy_in_white", 1).Accepted, "holy without paint");
    var w89 = World(Kit(89), Boss(), auto: false); Cycle(w89); Cycle(w89); Settle(w89); Must(w89, "pct.subtractive_palette");
    Require(!Active(w89, "色調反轉"), "色調反轉 before Lv90");
});
Check("rule_tempera_coat_and_grassa", () =>
{
    var w = World(Kit(88), Boss(), auto: false);
    Require(!Use(w, "pct.tempera_grassa", 1).Accepted, "grassa without coat");
    Must(w, "pct.tempera_coat");
    var me = Me(w); Require(Active(w, "坦培拉塗層") && Math.Abs(me.Barrier - me.MaxHealth * 0.2) <= 1, $"coat barrier {me.Barrier} of {me.MaxHealth}");
    Must(w, "pct.tempera_grassa"); Require(!Active(w, "坦培拉塗層") && Active(w, "油性坦培拉塗層"), "grassa did not replace the coat");
});
Check("rule_smudge_dashes_15m", () =>
{
    var w = World(Kit(20), new EncounterDefinition("far", "far", [new EnemyDefinition("boss", "Dummy", new CombatPoint(0, 40), 50_000_000, true, 100, Attacks: [])]), auto: false);
    w.SetTarget(Me_, "boss");
    var before = Me(w).Position;
    Must(w, "pct.smudge");
    Require(Math.Abs(Me(w).Position.Distance(before) - 15) < 0.01, "smudge moved " + Me(w).Position.Distance(before));
    var w84 = World(Kit(84), Boss(), auto: false); Must(w84, "pct.smudge"); Require(Active(w84, "速塗"), "no 速塗 at Lv84");
});
Check("rule_determinism_two_runs_same_actions", () =>
{
    string[] Run() { var w = World(Kit(100), Boss()); w.Advance(seconds * T);
        return Events(w).Where(e => e.ActorId == Me_ && e.Kind is "cast-started" or "utility-used").Select(e => e.AbilityId + "@" + e.Tick).ToArray(); }
    Require(Run().SequenceEqual(Run()), "two identical runs differ");
});

Console.WriteLine($"PCT KIT {passed}/{passed + failed}");
return failed == 0 ? 0 : 1;
