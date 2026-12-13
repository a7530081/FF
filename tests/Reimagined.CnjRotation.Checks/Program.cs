using System.Text.Json;
using System.Text.RegularExpressions;
using Reimagined.Combat;
using Reimagined.Runs;

// E27 rotation-CNJ lane checks: CNJ 幻術士 / WHM 白魔道士 automatic damage rotation Lv1-50 with the spec overlay
// (data/jobs/spec-overlays, CnjSpecOverlay.cs). Headless rules checks of the server planner; they say nothing about the client.
// Usage: dotnet run -- <project root>   (the folder that holds data/jobs)
var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var jobsDirectory = Path.Combine(project, "data", "jobs");
var catalog = JobData.LoadManifest(jobsDirectory);
var generatedLv4 = catalog.Kits["CNJ"].Spec!.For(4)!;
var changed = CnjSpecOverlay.Apply(catalog, jobsDirectory);
var failed = 0;
var results = new List<object>();
const int Tps = CombatWorld.TicksPerSecond;
var allQuests = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();

void Require(bool condition, string detail) { if (!condition) throw new InvalidOperationException(detail); }
void Check(string name, Action test)
{
    try { test(); results.Add(new { name, passed = true }); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; results.Add(new { name, passed = false, error = e.Message }); Console.WriteLine("FAIL " + name + " " + e.Message); }
}

// The original kit at a level and quest set: the same rule as RunService.GrantOriginalKit (Active/Evolution abilities with a TC Action
// row that are permanently eligible; an Evolution removes what it replaces unless originalKeepsReplaced).
RunState Kit(string jobId, int level, IEnumerable<int>? quests = null, string id = "cnj")
{
    var job = catalog.Job(jobId);
    var questSet = (quests ?? allQuests).ToHashSet();
    var run = new RunState { Id = "lane-" + id, CharacterId = "lane-" + id, JobId = jobId, BuildId = catalog.Builds.First(b => b.JobIds.Contains(jobId)).Id,
        PermanentLevelAtEntry = level, AbilityQuestsAtEntry = questSet };
    foreach (var a in catalog.Abilities.Where(a => a.Category is AbilityCategory.Active or AbilityCategory.Evolution && a.SourceActionIds.Count > 0 &&
                 RunService.PermanentlyEligible(job, level, questSet, a)))
        run.Abilities[a.Id] = 1;
    foreach (var a in catalog.Abilities.Where(a => a.Category == AbilityCategory.Evolution && run.Abilities.ContainsKey(a.Id)).ToArray())
    {
        var keeps = a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty("originalKeepsReplaced", out var k) && k.ValueKind == JsonValueKind.True;
        if (!keeps) foreach (var r in a.Replaces) run.Abilities.Remove(r);
    }
    // RunService.ReconcileGrantedAbilities: core and required role abilities (e.g. 神速詠唱, 醒夢) when permanently eligible.
    foreach (var a in job.CoreAbilityIds.Concat(job.RequiredRoleAbilityIds).Distinct(StringComparer.Ordinal).Select(catalog.Ability))
        if (RunService.PermanentlyEligible(job, level, questSet, a)) run.Abilities[a.Id] = 1;
    return run;
}

EnemyDefinition Enemy(string id, CombatPoint at, int health, bool boss) => new(id, "Lane dummy", at, health, boss, 30, Attacks: []);
CombatWorld World(params EnemyDefinition[] foes) =>
    new(catalog, new EncounterDefinition("lane-cnj", "rotation-CNJ", foes), rules: new CombatRules(SpecRotations: true, MovementInterruptsHardcasts: true));
// A living ally out of every range keeps the CNJ out of the solo list (SpecRotation.SpecSolo) without healing or damage.
void AddIdleAlly(CombatWorld w) => w.AddActor("ally", Kit("CNJ", 1, id: "ally"), new CombatPoint(0, -60));
CombatEvent[] Casts(CombatWorld w, string actor = "cnj") =>
    w.Snapshot().Events.Where(e => e.ActorId == actor && e.Kind == "cast-started" && e.AbilityId is not null).ToArray();
CombatEvent[] Utilities(CombatWorld w, string actor = "cnj") =>
    w.Snapshot().Events.Where(e => e.ActorId == actor && e.Kind == "utility-used").ToArray();
string Seq(IEnumerable<CombatEvent> e) => string.Join(",", e.Take(14).Select(x => x.AbilityId));
bool IsDot(string? id) => id is "cnj.aero" or "cnj.aero_ii";

// Ticks the world one tick at a time and records the planner's TTK view of the target on the tick each DoT cast starts.
List<(long Tick, double Ttk, string Ability)> DotCastsWithTtk(CombatWorld w, string enemyId, int seconds)
{
    var seen = 0;
    var list = new List<(long, double, string)>();
    for (var t = 0; t < seconds * Tps; t++)
    {
        var before = w.EstimateTimeToKill(enemyId);
        w.Advance(1);
        var casts = Casts(w);
        for (; seen < casts.Length; seen++)
            if (IsDot(casts[seen].AbilityId)) list.Add((casts[seen].Tick, before, casts[seen].AbilityId!));
    }
    return list;
}

// One Stone-family hit at this level (damage event Amount), measured against a large non-boss.
int FillerHit(int level)
{
    var w = World(Enemy("probe", new CombatPoint(0, 8), 2_000_000, false));
    w.AddActor("cnj", Kit("CNJ", level), new CombatPoint(0, 0));
    w.Advance(8 * Tps);
    var hit = w.Snapshot().Events.FirstOrDefault(e => e.Kind == "damage" && e.ActorId == "cnj" && e.AbilityId is "cnj.stone" or "cnj.stone_ii");
    Require(hit is not null && hit.Amount > 0, $"Lv{level}: no Stone hit measured.");
    return hit!.Amount;
}

int Threshold(SpecEntry e) => e.When.Select(w => Regex.Match(w, @"^target\.ttk>=([0-9]+)$")).Where(m => m.Success).Select(m => int.Parse(m.Groups[1].Value)).Single();
double G(string id, string key) => catalog.Ability(id).Gameplay.GetProperty(key).GetDouble();

// ---------- overlay ----------
Check("overlay_is_inert_until_applied_and_then_replaces_cnj_and_whm", () =>
{
    Require(changed.SequenceEqual(["CNJ", "WHM"]), "Overlay changed: " + string.Join(",", changed));
    Require(generatedLv4.St.All(e => !e.When.Any(w => w.StartsWith("target.ttk", StringComparison.Ordinal))), "Generated Lv4 already TTK-gated.");
    Require(catalog.Kits["CNJ"].Spec!.For(4)!.St[0].When.Contains("target.ttk>=12"), "Applied Lv4 list is not the overlay.");
    foreach (var job in new[] { "CNJ", "WHM" })
    {
        var spec = catalog.Kits[job].Spec!;
        var expect = spec.Brackets.Min(b => b.FromLevel);
        foreach (var b in spec.Brackets.OrderBy(b => b.FromLevel)) { Require(b.FromLevel == expect, $"{job}: gap/overlap at Lv{b.FromLevel}"); expect = b.ToLevel + 1; }
        Require(spec.For(51) is not null && spec.For(100) is not null, $"{job}: generated brackets above Lv50 lost.");
    }
});

Check("overlay_ttk_gates_equal_the_sheet_potency_break_even", () =>
{
    // ticks n so that direct + n * tick > filler; engine tick period 3 s.
    int Be(string dot, string filler) => 3 * ((int)((G(filler, "potency") - G(dot, "potency")) / G(dot, "dotPotency")) + 1);
    var expected = new Dictionary<int, int> { [4] = Be("cnj.aero", "cnj.stone"), [18] = Be("cnj.aero", "cnj.stone_ii"), [46] = Be("cnj.aero_ii", "cnj.stone_ii") };
    Require(expected[4] == 12 && expected[18] == 15 && expected[46] == 9, "Break-even moved: " + string.Join(",", expected));
    foreach (var job in new[] { "CNJ", "WHM" })
        foreach (var b in catalog.Kits[job].Spec!.Brackets.Where(b => b.FromLevel <= 50 && b.ToLevel >= Math.Max(4, catalog.Job(job).PromotionLevel)))
        {
            var key = b.FromLevel >= 46 ? 46 : b.FromLevel >= 18 ? 18 : 4;
            Require(Threshold(b.St[0]) == expected[key] && Threshold(b.Solo![0]) == expected[key], $"{job} Lv{b.FromLevel}: gate {Threshold(b.St[0])} != {expected[key]}");
        }
    Require(G("whm.holy", "radiusMeters") == 8 && 2 * G("whm.holy", "potency") > G("cnj.stone_ii", "potency") && G("whm.holy", "potency") < G("cnj.stone_ii", "potency"),
        "Holy break-even is no longer 2 targets.");
});

// ---------- band Lv1-15 ----------
Check("band_1_15_lv1_party_casts_only_stone", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("CNJ", 1), new CombatPoint(0, 0));
    w.Advance(30 * Tps);
    var c = Casts(w);
    Require(c.Length >= 8 && c.All(e => e.AbilityId == "cnj.stone"), "Lv1: " + Seq(c));
});

Check("band_1_15_lv4_party_opens_aero_and_never_clips_its_own_dot", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("CNJ", 4), new CombatPoint(0, 0));
    w.Advance(70 * Tps);
    var c = Casts(w);
    Require(c[0].AbilityId == "cnj.aero", "Lv4 opener: " + Seq(c));
    var aeros = c.Where(e => e.AbilityId == "cnj.aero").Select(e => e.Tick).ToArray();
    Require(aeros.Length >= 2, "Aero never reapplied: " + aeros.Length);
    foreach (var (a, b) in aeros.Zip(aeros.Skip(1))) Require(b - a >= 30 * Tps, $"Aero clipped its 30 s DoT ({a} -> {b}).");
    Require(c.Count(e => e.AbilityId == "cnj.stone") > aeros.Length * 5, "Stone is not the filler: " + Seq(c));
});

Check("band_1_15_lv10_solo_aero_only_with_a_known_ttk_of_at_least_12s", () =>
{
    var hit = FillerHit(10);
    // Short field monster: about 4 Stones. Aero never pays (needs >= 12 s left).
    var w = World(Enemy("mob", new CombatPoint(0, 8), hit * 4, false));
    w.AddActor("cnj", Kit("CNJ", 10), new CombatPoint(0, 0));
    var dots = DotCastsWithTtk(w, "mob", 20);
    Require(dots.Count == 0, "Aero on a short mob: " + string.Join(",", dots));
    Require(Casts(w).Count(e => e.AbilityId == "cnj.stone") >= 3, "Short mob was not killed with Stone.");
    // Long field monster (~16 Stones, ~40 s): Aero once the estimator knows the target lives long enough.
    var l = World(Enemy("mob", new CombatPoint(0, 8), hit * 16, false));
    l.AddActor("cnj", Kit("CNJ", 10), new CombatPoint(0, 0));
    var long_ = DotCastsWithTtk(l, "mob", 60);
    Require(long_.Count >= 1, "Aero never used on a long solo mob: " + Seq(Casts(l)));
    Require(long_.All(d => d.Ttk >= 12 && d.Ttk < 999), "Solo Aero outside its gate: " + string.Join(",", long_));
    Require(Casts(l)[0].AbilityId == "cnj.stone", "Solo opener must wait for the estimator: " + Seq(Casts(l)));
});

Check("band_1_15_lv15_kit_has_no_lv18_action", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("CNJ", 15), new CombatPoint(0, 0));
    w.Advance(40 * Tps);
    var c = Casts(w);
    Require(c.All(e => e.AbilityId is "cnj.stone" or "cnj.aero"), "Lv15 cast outside Stone/Aero: " + Seq(c));
});

// ---------- band Lv16-30 ----------
Check("band_16_30_lv18_stone_ii_replaces_stone_and_aero_stays", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("CNJ", 18), new CombatPoint(0, 0));
    w.Advance(40 * Tps);
    var c = Casts(w);
    Require(c[0].AbilityId == "cnj.aero" && c.Any(e => e.AbilityId == "cnj.stone_ii") && c.All(e => e.AbilityId != "cnj.stone"), "Lv18: " + Seq(c));
});

Check("band_16_30_lv20_solo_aero_gate_is_15s", () =>
{
    var hit = FillerHit(20);
    var w = World(Enemy("mob", new CombatPoint(0, 8), hit * 6, false));   // ~15 s at 2.5 s per Stone II: stays mostly below 15 s once known
    w.AddActor("cnj", Kit("CNJ", 20), new CombatPoint(0, 0));
    var dots = DotCastsWithTtk(w, "mob", 30);
    Require(dots.All(d => d.Ttk >= 15 && d.Ttk < 999), "Lv20 solo Aero below 15 s: " + string.Join(",", dots));
    var l = World(Enemy("mob", new CombatPoint(0, 8), hit * 20, false));
    l.AddActor("cnj", Kit("CNJ", 20), new CombatPoint(0, 0));
    var long_ = DotCastsWithTtk(l, "mob", 70);
    Require(long_.Count >= 1 && long_.All(d => d.Ttk >= 15 && d.Ttk < 999), "Lv20 long mob: " + string.Join(",", long_) + " / " + Seq(Casts(l)));
});

Check("band_16_30_moving_uses_the_instant_dot_instead_of_a_refused_hard_cast", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("CNJ", 22), new CombatPoint(0, 0));
    w.Advance(10 * Tps);
    var before = Casts(w).Length;
    w.SetMoveInput("cnj", 1, 0);
    w.Advance(6 * Tps);
    w.SetMoveInput("cnj", 0, 0);
    var moving = Casts(w).Skip(before).ToArray();
    Require(moving.Length >= 1 && moving.All(e => e.AbilityId == "cnj.aero"), "While moving: " + Seq(moving));
});

Check("band_16_30_whm_lv30_presence_of_mind_needs_quest_66615", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("WHM", 30), new CombatPoint(0, 0));
    w.Advance(30 * Tps);
    Require(Utilities(w).Any(e => e.AbilityId == "whm.presence"), "WHM Lv30 never used 神速詠唱.");
    var n = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(n);
    n.AddActor("cnj", Kit("WHM", 30, allQuests.Where(q => q != 66615)), new CombatPoint(0, 0));
    n.Advance(30 * Tps);
    Require(!Utilities(n).Any(e => e.AbilityId == "whm.presence") && Casts(n).Any(), "神速詠唱 without quest 66615.");
});

Check("band_16_30_cnj_class_lv30_never_uses_whm_actions", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 3), 2_000_000, true), Enemy("add", new CombatPoint(1, 3), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("CNJ", 30), new CombatPoint(0, 0));
    w.Advance(30 * Tps);
    var all = Casts(w).Concat(Utilities(w)).ToArray();
    Require(all.Length > 0 && all.All(e => !e.AbilityId!.StartsWith("whm.", StringComparison.Ordinal)), "CNJ used: " + Seq(all));
});

// ---------- band Lv31-50 ----------
Check("band_31_50_whm_lv45_holy_at_two_enemies_around_the_caster_only", () =>
{
    var w = World(Enemy("a", new CombatPoint(0, 4), 2_000_000, true), Enemy("b", new CombatPoint(1, 4), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("WHM", 45), new CombatPoint(0, 0));
    w.Advance(20 * Tps);
    Require(Casts(w).Count(e => e.AbilityId == "whm.holy") >= 3, "Two enemies within 8 m: " + Seq(Casts(w)));
    var one = World(Enemy("a", new CombatPoint(0, 4), 2_000_000, true)); AddIdleAlly(one);
    one.AddActor("cnj", Kit("WHM", 45), new CombatPoint(0, 0));
    one.Advance(20 * Tps);
    Require(Casts(one).All(e => e.AbilityId != "whm.holy"), "Holy on one enemy: " + Seq(Casts(one)));
    // Two enemies close together but 20 m from the caster: Holy (8 m around the caster) would hit nothing.
    var far = World(Enemy("a", new CombatPoint(0, 20), 2_000_000, true), Enemy("b", new CombatPoint(1, 20), 2_000_000, true)); AddIdleAlly(far);
    far.AddActor("cnj", Kit("WHM", 45), new CombatPoint(0, 0));
    far.Advance(20 * Tps);
    Require(Casts(far).All(e => e.AbilityId != "whm.holy") && Casts(far).Any(e => e.AbilityId == "cnj.stone_ii"), "Far pack: " + Seq(Casts(far)));
    var noQuest = World(Enemy("a", new CombatPoint(0, 4), 2_000_000, true), Enemy("b", new CombatPoint(1, 4), 2_000_000, true)); AddIdleAlly(noQuest);
    noQuest.AddActor("cnj", Kit("WHM", 45, allQuests.Where(q => q != 66619)), new CombatPoint(0, 0));
    noQuest.Advance(20 * Tps);
    Require(Casts(noQuest).All(e => e.AbilityId != "whm.holy") && Casts(noQuest).Any(), "Holy without quest 66619.");
});

Check("band_31_50_lv46_aero_ii_replaces_aero", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("CNJ", 46), new CombatPoint(0, 0));
    w.Advance(40 * Tps);
    var c = Casts(w);
    Require(c[0].AbilityId == "cnj.aero_ii" && c.All(e => e.AbilityId is "cnj.aero_ii" or "cnj.stone_ii"), "Lv46: " + Seq(c));
});

Check("band_31_50_lv50_solo_aero_ii_gate_is_9s_and_cnj_class_stays_cnj", () =>
{
    var hit = FillerHit(50);
    var l = World(Enemy("mob", new CombatPoint(0, 8), hit * 12, false));
    l.AddActor("cnj", Kit("CNJ", 50), new CombatPoint(0, 0));
    var dots = DotCastsWithTtk(l, "mob", 50);
    Require(dots.Count >= 1 && dots.All(d => d.Ttk >= 9 && d.Ttk < 999 && d.Ability == "cnj.aero_ii"), "Lv50 solo: " + string.Join(",", dots) + " / " + Seq(Casts(l)));
    Require(Casts(l).All(e => !e.AbilityId!.StartsWith("whm.", StringComparison.Ordinal)), "CNJ Lv50 used a WHM action.");
});

Check("band_31_50_whm_lv50_party_rotation", () =>
{
    var w = World(Enemy("boss", new CombatPoint(0, 8), 2_000_000, true)); AddIdleAlly(w);
    w.AddActor("cnj", Kit("WHM", 50), new CombatPoint(0, 0));
    w.Advance(60 * Tps);
    var c = Casts(w);
    Require(c[0].AbilityId == "cnj.aero_ii" && c.Count(e => e.AbilityId == "cnj.stone_ii") >= 15 && c.All(e => e.AbilityId != "whm.holy"), "WHM Lv50: " + Seq(c));
    Require(Utilities(w).Any(e => e.AbilityId == "whm.presence"), "WHM Lv50 never used 神速詠唱.");
});

Console.WriteLine($"{results.Count - failed}/{results.Count} passed");
return failed == 0 ? 0 : 1;
