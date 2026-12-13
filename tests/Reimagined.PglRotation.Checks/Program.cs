using Reimagined.Combat;
using Reimagined.Runs;

// E27 lane rotation-PGL: automatic rotation checks for PGL 格鬥士 / MNK 武僧 Lv1-50 under the E22 spec rotation
// (CombatRules.SpecRotations = true, as OriginalFront Program.cs sets it by default). Kits come from the real grant path
// (RunService.OriginalKitRuns + EnterRun, quest gates as completed job-quest flags, OF_QUEST_LOCK_INTERIM off so a gate
// quest counts only when it is really done). Headless engineering checks only: nothing here is client or human-play evidence.
// Usage: Reimagined.PglRotation.Checks <project root>
var project = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var failed = 0;
var passed = 0;
// Patch 02 (engine keys) is detected from the data so the same checks run on patch 01 alone.
var fury = catalog.Kits["PGL"].Resources.Any(r => r.Id == "raptorFury");
var prepull = catalog.Abilities.Any(a => a.Id == "pgl.steeled_meditation");
Console.WriteLine($"mode: {(fury ? "patch 02 (功力 + 鐵山鬥氣)" : "patch 01 (data only)")}");

void Check(string name, Action body)
{
    try { body(); passed++; Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + " " + e.Message); }
}
void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }

const string QuestSteelPeak = "66094";      // 鬥魂不再 (Action 25761/36940 UnlockLink)
const string QuestMonk = "66597";           // 亡國的雷鳴 (MNK job quest, Action 70 UnlockLink)
const string QuestFourPointFury = "66600";  // Action 16473 四面腳 UnlockLink

RunState Kit(string job, int level, params string[] quests)
{
    var temp = Directory.CreateTempSubdirectory("pgl-rotation-");
    try
    {
        var service = new RunService(catalog, Path.Combine(temp.FullName, "save.json")) { OriginalKitRuns = true, QuestLockInterim = false };
        Operation Op() => new(Guid.NewGuid().ToString("N"), "owner", "pgl");
        service.CreateCharacter(Op(), "PGL");
        var experience = Enumerable.Range(1, level - 1).Sum(l => RunService.CareerExperienceToNext(l));
        if (experience > 0) service.GrantCareerExperience(Op(), "PGL", experience);
        foreach (var quest in quests) service.GrantUnlockFlag(Op(), "jobquest." + quest);
        if (job == "MNK") { service.UnlockJob(Op(), "MNK"); service.SelectJob(Op(), "MNK"); }
        var run = service.EnterRun(Op(), new DungeonDefinition("pgl-rotation", 1, ["boss"]), job == "MNK" ? "mnk.foundation" : "pgl.foundation", 1).Run!;
        Require(run.PermanentLevelAtEntry == level && run.JobId == job, $"kit {job} Lv{run.PermanentLevelAtEntry}, wanted Lv{level}");
        return run;
    }
    finally { temp.Delete(true); }
}

EncounterDefinition Boss() => new("pgl-boss", "PGL rotation dummy",
    [new EnemyDefinition("boss", "Rotation dummy", new CombatPoint(0, 8), 5_000_000, true, 100, Attacks: [])]);
EncounterDefinition Pack() => new("pgl-pack", "PGL rotation pack",
    [.. new[] { (0.0, 8.0), (0.8, 8.0), (-0.8, 8.0), (0.0, 8.8) }.Select((p, i) =>
        new EnemyDefinition("mob-" + i, "Rotation mob", new CombatPoint(p.Item1, p.Item2), 5_000_000, false, 10, Attacks: []))]);

CombatWorld World(RunState run, EncounterDefinition? encounter)
{
    var world = new CombatWorld(catalog, encounter, rules: new CombatRules(SpecRotations: true));
    world.AddActor("pgl", run, new CombatPoint(0, 5.5));
    return world;
}
List<CombatEvent> Events(CombatWorld world) { var list = new List<CombatEvent>(); world.EventsSince(0, list); return list; }
bool OffGlobal(string id) => catalog.Ability(id).Gameplay.TryGetProperty("ogcd", out var v) && v.ValueKind == System.Text.Json.JsonValueKind.True;
List<CombatEvent> Gcds(List<CombatEvent> events) =>
    events.Where(e => e.ActorId == "pgl" && e.Kind == "cast-started" && e.AbilityId is { } id && !OffGlobal(id)).OrderBy(e => e.Tick).ToList();
List<CombatEvent> Run(RunState run, EncounterDefinition encounter, int seconds)
{
    var world = World(run, encounter);
    world.Advance(seconds * CombatWorld.TicksPerSecond);
    return Events(world);
}
string Seq(IEnumerable<CombatEvent> gcds, int n) => string.Join(",", gcds.Take(n).Select(e => e.AbilityId!.Split('.')[1]));
int Damage(List<CombatEvent> events, string ability) =>
    events.Where(e => e.Kind == "damage" && e.ActorId == "pgl" && e.AbilityId == ability).Select(e => e.Amount).DefaultIfEmpty(0).Max();
void Interval(List<CombatEvent> gcds, long expected, string label)
{
    var gaps = gcds.Zip(gcds.Skip(1), (a, b) => b.Tick - a.Tick).Distinct().ToArray();
    Require(gaps.Length == 1 && gaps[0] == expected, $"{label}: GCD gaps {string.Join("/", gaps)} ticks, expected {expected}");
}

// ---------- band Lv1-15 ----------
Check("band_01_15_lv1_only_bootshine", () =>
{
    var gcds = Gcds(Run(Kit("PGL", 1), Boss(), 30));
    Require(gcds.Count >= 10 && gcds.All(e => e.AbilityId == "pgl.bootshine"), "Lv1: " + Seq(gcds, 12));
});
Check("band_01_15_lv4_bootshine_true_strike_alternate", () =>
{
    var gcds = Gcds(Run(Kit("PGL", 4), Boss(), 30));
    Require(Seq(gcds, 6) == "bootshine,true_strike,bootshine,true_strike,bootshine,true_strike", "Lv4: " + Seq(gcds, 6));
});
Check("band_01_15_lv6_form_cycle_and_trait_364_gcd", () =>
{
    var gcds = Gcds(Run(Kit("PGL", 6), Boss(), 40));
    Require(Seq(gcds, 6) == "bootshine,true_strike,snap_punch,bootshine,true_strike,snap_punch", "Lv6: " + Seq(gcds, 6));
    // TC Trait 364 疾風迅雷 (Lv1) 5%: 2.5 s x 0.95 = 2.375 s = 142.5 ticks; Math.Round to even gives 142 (rounding INFERRED).
    Interval(gcds, 142, "Lv6 疾風迅雷");
});
Check("band_01_15_lv15_steel_peak_needs_quest_66094", () =>
{
    var without = Kit("PGL", 15);
    var with = Kit("PGL", 15, QuestSteelPeak);
    Require(!without.Abilities.ContainsKey("pgl.steel_peak"), "Lv15 without 66094 owns 鐵山靠");
    Require(with.Abilities.ContainsKey("pgl.steel_peak"), "Lv15 with 66094 does not own 鐵山靠");
    Require(!Kit("PGL", 14, QuestSteelPeak).Abilities.ContainsKey("pgl.steel_peak"), "Lv14 owns 鐵山靠");
    if (prepull) Require(with.Abilities.ContainsKey("pgl.steeled_meditation") && !without.Abilities.ContainsKey("pgl.steeled_meditation"),
        "鐵山鬥氣 not gated by 66094");
});
Check("band_01_15_lv15_steel_peak_weaves_only_with_five_chakra", () =>
{
    var run = Kit("PGL", 15, QuestSteelPeak);
    if (!prepull)
    {
        // Patch 01: nothing fills 鬥氣 (no in-combat generation below MNK Lv38, no pre-pull 鐵山鬥氣), so 鐵山靠 never fires.
        var events = Run(run, Boss(), 60);
        Require(Damage(events, "pgl.steel_peak") == 0, "鐵山靠 fired without 5 鬥氣");
        return;
    }
    // Patch 02: alone (no enemy) the actor uses 鐵山鬥氣 out of combat (tooltip: 5 stacks at once), then weaves 鐵山靠 once after the pull.
    var world = World(run, null);
    world.Advance(10 * CombatWorld.TicksPerSecond);
    var chakra = world.Snapshot().Actors.Single(a => a.Id == "pgl").Resources!.GetValueOrDefault("chakra")?.Value ?? 0;
    Require(chakra == 5, "鬥氣 after 10 s out of combat: " + chakra);
    var meditations = Events(world).Count(e => e.ActorId == "pgl" && e.Kind == "utility-used" && e.AbilityId == "pgl.steeled_meditation");
    Require(meditations == 1, "鐵山鬥氣 used " + meditations + " times out of combat (5 stacks at once, then full)");
    world.AddEnemy(new EnemyDefinition("boss", "Rotation dummy", new CombatPoint(0, 8), 5_000_000, true, 100, Attacks: []), "pgl");
    world.Advance(30 * CombatWorld.TicksPerSecond);
    var all = Events(world);
    var peaks = all.Where(e => e.Kind == "damage" && e.AbilityId == "pgl.steel_peak").ToList();
    Require(peaks.Count == 1, "鐵山靠 hits after the pull: " + peaks.Count);
    Require(!all.Any(e => e.Tick > peaks[0].Tick && e.AbilityId == "pgl.steeled_meditation"), "鐵山鬥氣 used in combat (in-combat gain is OPEN, kept closed)");
    var after = world.Snapshot().Actors.Single(a => a.Id == "pgl").Resources!.GetValueOrDefault("chakra")?.Value ?? 0;
    Require(after == 0, "鬥氣 after 鐵山靠: " + after);
    var boot = Damage(all, "pgl.bootshine");
    Require(boot > 0 && Math.Abs(Damage(all, "pgl.steel_peak") - boot) <= 1, $"鐵山靠 potency 180 should equal 連擊 180: {Damage(all, "pgl.steel_peak")} vs {boot}");
});

// ---------- band Lv16-30 ----------
Check("band_16_30_lv18_twin_snakes_and_raptor_fury", () =>
{
    var events = Run(Kit("PGL", 18, QuestSteelPeak), Boss(), 40);
    var gcds = Gcds(events);
    if (!fury)
    {
        // Patch 01: 盜龍功力 is assumed absent (spec translator), so 雙掌打 takes every 盜龍身形 slot.
        Require(Seq(gcds, 6) == "bootshine,twin_snakes,snap_punch,bootshine,twin_snakes,snap_punch", "Lv18: " + Seq(gcds, 6));
        return;
    }
    // Patch 02: 雙掌打 grants 盜龍功力, the next 盜龍身形 slot is 正拳 at 260 + 200 = 460 (TC Action 54 [18-100]「盜龍功力狀態中威力：460」).
    Require(Seq(gcds, 6) == "bootshine,twin_snakes,snap_punch,bootshine,true_strike,snap_punch", "Lv18: " + Seq(gcds, 6));
    var ratio = Damage(events, "pgl.true_strike") / (double)Damage(events, "pgl.bootshine");
    Require(Math.Abs(ratio - 460.0 / 180) < 0.02, $"正拳/連擊 damage ratio {ratio:F3}, expected 460/180");
});
Check("band_16_30_lv20_trait_365_gcd", () =>
{
    var gcds = Gcds(Run(Kit("PGL", 20, QuestSteelPeak), Boss(), 30));
    // TC Trait 365 疾風迅雷效果提高 (Lv20) 10%: 2.5 s x 0.90 = 2.25 s = 135 ticks.
    Interval(gcds, 135, "Lv20 疾風迅雷效果提高");
});
Check("band_16_30_lv26_pack_uses_arm_of_the_destroyer", () =>
{
    var packEvents = Run(Kit("PGL", 26, QuestSteelPeak), Pack(), 30);
    var gcds = Gcds(packEvents);
    Require(gcds.Count >= 10 && gcds.All(e => e.AbilityId == "pgl.arm_of_destroyer"), "Lv26 pack: " + Seq(gcds, 10) + " ticks " + string.Join(",", gcds.Select(e => e.Tick)));
    var single = Gcds(Run(Kit("PGL", 25, QuestSteelPeak), Pack(), 30));
    Require(!single.Any(e => e.AbilityId == "pgl.arm_of_destroyer"), "Lv25 used 破壞神衝 (TC unlock Lv26)");
});
Check("band_16_30_lv30_demolish_and_coeurl_fury", () =>
{
    var events = Run(Kit("PGL", 30, QuestSteelPeak), Boss(), 50);
    var gcds = Gcds(events);
    if (!fury)
    {
        Require(Seq(gcds, 6) == "bootshine,twin_snakes,demolish,bootshine,twin_snakes,demolish", "Lv30: " + Seq(gcds, 6));
        return;
    }
    // Patch 02: 破碎拳 grants 2階猛虎功力 (TC Action 66), each 崩拳 spends one for +150 (Action 56 [30-100]「猛虎功力狀態中威力：380」).
    Require(Seq(gcds, 9) == "bootshine,twin_snakes,demolish,bootshine,true_strike,snap_punch,bootshine,twin_snakes,snap_punch", "Lv30: " + Seq(gcds, 9));
    var snaps = events.Where(e => e.Kind == "damage" && e.AbilityId == "pgl.snap_punch").Select(e => e.Amount).Distinct().ToArray();
    var boot = Damage(events, "pgl.bootshine");
    Require(snaps.All(s => Math.Abs(s / (double)boot - 380.0 / 180) < 0.02 || Math.Abs(s / (double)boot - 440.0 / 180) < 0.02),
        $"崩拳 damage {string.Join("/", snaps)} vs 連擊 {boot}: expected 380 or 440 (flank) potency");
});

// ---------- band Lv31-50 ----------
Check("band_31_50_mnk_needs_quest_66597", () =>
{
    var refused = false;
    try { Kit("MNK", 30); } catch (RuleException) { refused = true; }
    Require(refused, "MNK unlocked at Lv30 without 66597");
    var mnk = Kit("MNK", 30, QuestSteelPeak, QuestMonk);
    Require(mnk.Abilities.ContainsKey("mnk.rockbreaker") && mnk.Abilities.ContainsKey("pgl.steel_peak"), "MNK Lv30 kit: " + string.Join(",", mnk.Abilities.Keys));
});
Check("band_31_50_mnk_lv40_trait_366_gcd", () =>
{
    var gcds = Gcds(Run(Kit("MNK", 40, QuestSteelPeak, QuestMonk), Boss(), 30));
    // TC Trait 366 疾風迅雷效果提高II (MNK Lv40) 15%: 2.5 s x 0.85 = 2.125 s = 127.5 ticks; Math.Round to even gives 128 (rounding INFERRED).
    Interval(gcds, 128, "MNK Lv40 疾風迅雷效果提高II");
    var pgl = Gcds(Run(Kit("PGL", 40, QuestSteelPeak), Boss(), 30));
    Interval(pgl, 135, "PGL Lv40 (trait 366 is MNK only)");
});
Check("band_31_50_mnk_lv45_four_point_fury_needs_quest_66600", () =>
{
    var without = Kit("MNK", 45, QuestSteelPeak, QuestMonk);
    Require(!without.Abilities.ContainsKey("mnk.four_point_fury"), "四面腳 owned without 66600");
    var gcds = Gcds(Run(Kit("MNK", 45, QuestSteelPeak, QuestMonk, QuestFourPointFury), Pack(), 40));
    var used = gcds.Select(e => e.AbilityId).ToHashSet();
    Require(used.SetEquals(["pgl.arm_of_destroyer", "mnk.four_point_fury", "mnk.rockbreaker"]), "MNK Lv45 pack: " + Seq(gcds, 9));
});
Check("band_31_50_mnk_lv50_dragon_kick_and_opo_fury", () =>
{
    var events = Run(Kit("MNK", 50, QuestSteelPeak, QuestMonk, QuestFourPointFury), Boss(), 60);
    var gcds = Gcds(events);
    Require(gcds.First().AbilityId == "pgl.dragon_kick", "MNK Lv50 opener: " + Seq(gcds, 6));
    if (!fury)
    {
        Require(!gcds.Any(e => e.AbilityId == "pgl.bootshine"), "Lv50 patch 01: 連擊 entry needs 魔猿功力 (dropped), got " + Seq(gcds, 9));
        return;
    }
    // Patch 02: 雙龍腳 in 魔猿身形 grants 魔猿功力; 連擊 then spends it at 180 + 200 = 380 (TC Action 53 [50-100]).
    var boots = events.Where(e => e.Kind == "damage" && e.AbilityId == "pgl.bootshine").Select(e => e.Amount).ToArray();
    var dragon = Damage(events, "pgl.dragon_kick");
    Require(boots.Length > 0 && boots.All(b => Math.Abs(b / (double)dragon - 380.0 / 240) < 0.02),
        $"連擊 damage {string.Join("/", boots.Distinct())} vs 雙龍腳 {dragon}: expected 380/240");
});

Console.WriteLine($"pgl-rotation: {passed} passed, {failed} failed");
return failed == 0 ? 0 : 1;
