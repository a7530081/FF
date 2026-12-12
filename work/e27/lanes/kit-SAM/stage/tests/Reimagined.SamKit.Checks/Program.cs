using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// E28 lane kit-SAM: SAM 武士 kit legality and gauge checks on the path the rules host uses for automatic casting:
// CombatRules { MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak }, AutoAttacks on, client-timed actor, every cast intent
// confirmed at once (ConfirmIntent), as tools/suite/tests/route_rotation does. The run's kit is built with the same eligibility rule as
// RunService.GrantOriginalKit (RunService.PermanentlyEligible + Evolution replacement). SAM has no base class and the RunService level
// path was not used (career experience tables stop at the 50 cap, lane blk-level-cap), so the RunState is built directly.
// Engineering checks only: nothing here is client behaviour or human play.
// Usage: Reimagined.SamKit.Checks <project root> [<result.json>]
var project = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
var resultPath = args.Length > 1 ? args[1] : null;
var jobsSrc = Path.Combine(project, "data/jobs");
var fails = new List<string>();
var passes = 0;
void Check(string name, Action body)
{
    try { body(); passes++; Console.WriteLine("PASS " + name); }
    catch (Exception e) { fails.Add(name + ": " + e.Message); Console.WriteLine("FAIL " + name + " " + e.Message); }
}
void Require(bool ok, string message) { if (!ok) throw new InvalidOperationException(message); }

// ---- preconditions: the hooks must be in place; nothing is skipped silently ----
if (!GameplayKeys.Known("iaijutsuSen")) { Console.WriteLine("FAIL hook H1 missing: GameplayKeys does not know iaijutsuSen (apply work/e27/lanes/kit-SAM/HOOKS.md)"); return 2; }
// ---- overlay: use the repo catalogue when the integrator has registered SAM, else a temp copy with the lane overlay ----
var tmp = Path.Combine(Path.GetTempPath(), "sam-kit-" + Guid.NewGuid().ToString("N")[..8]);
var kitDir = Path.Combine(jobsSrc, "e28-kits/SAM");
var manifestFiles = JsonDocument.Parse(File.ReadAllText(Path.Combine(jobsSrc, "catalog-manifest.json"))).RootElement.GetProperty("files").EnumerateArray().Select(f => f.GetString()!).ToList();
var jobsDir = jobsSrc;
if (!manifestFiles.Any(f => f.Contains("sam", StringComparison.OrdinalIgnoreCase)))
{
    jobsDir = Path.Combine(tmp, "jobs");
    foreach (var dir in Directory.GetDirectories(jobsSrc, "*", SearchOption.AllDirectories).Where(d => !d.Contains("e28-kits")).Append(jobsSrc))
        Directory.CreateDirectory(Path.Combine(jobsDir, Path.GetRelativePath(jobsSrc, dir)));
    foreach (var file in Directory.GetFiles(jobsSrc, "*", SearchOption.AllDirectories).Where(f => !f.Contains("e28-kits")))
        File.Copy(file, Path.Combine(jobsDir, Path.GetRelativePath(jobsSrc, file)));
    foreach (var rel in new[] { "curated/sam.json", "curated/sam.kit.json", "strategies/sam.json", "spec-rotations/sam.json" })
        File.Copy(Path.Combine(kitDir, rel), Path.Combine(jobsDir, rel), true);
    File.Copy(Path.Combine(kitDir, "catalog.sam.json"), Path.Combine(jobsDir, "e28-sam-catalog.json"));
    manifestFiles.Add("e28-sam-catalog.json");
    File.WriteAllText(Path.Combine(jobsDir, "catalog-manifest.json"), JsonSerializer.Serialize(new { schemaVersion = 1, files = manifestFiles }));
    Console.WriteLine("overlay: temp copy " + jobsDir);
}
SkillCatalog catalog;
try { catalog = JobData.LoadManifest(jobsDir); }
catch (JobDataException e) { Console.WriteLine("FAIL catalogue load:\n" + e.Message); return 1; }
var sam = catalog.Job("SAM");
var sheet = catalog.Kits["SAM"].Generated!.Actions;
// 劍氣 costs: Action cost type 39 from the lane inventory (read from the local sheet export)
var KenkiCost = JsonDocument.Parse(File.ReadAllText(Path.Combine(kitDir, "kit-inventory.json"))).RootElement.GetProperty("actions").EnumerateArray()
    .Where(a => a.GetProperty("cost").ValueKind == JsonValueKind.Object && a.GetProperty("cost").GetProperty("type").GetInt32() == 39)
    .ToDictionary(a => a.GetProperty("actionId").GetInt32(), a => a.GetProperty("cost").GetProperty("value").GetInt32());

const int QMeditate = 68101, QGuren = 68106;
EnemyDefinition Boss() => new("boss", "Rotation dummy", new CombatPoint(0, 8), 50_000_000, true, 100, Attacks: []);
EncounterDefinition BossFight() => new("sam-boss", "SAM dummy", [Boss()]);
EncounterDefinition PackFight() => new("sam-pack", "SAM pack",
    [.. new[] { (0.0, 8.0), (0.8, 8.0), (-0.8, 8.0), (0.0, 8.8) }.Select((p, i) =>
        new EnemyDefinition("mob-" + i, "Rotation mob", new CombatPoint(p.Item1, p.Item2), 50_000_000, false, 10, Attacks: []))]);

RunState MakeRun(int level, params int[] quests)
{
    var q = new HashSet<int>(quests);
    var run = new RunState { Id = "sam-" + level, CharacterId = "sam", JobId = "SAM", BuildId = "sam.foundation", DungeonId = "field.sam",
        PermanentLevelAtEntry = level, Mode = RunMode.Field, OriginalKit = true, AbilityQuestsAtEntry = q, RandomState = 0x5eed1234UL };
    foreach (var a in catalog.Abilities.Where(a => a.Category is AbilityCategory.Active or AbilityCategory.Evolution && a.SourceActionIds.Count > 0 &&
                 RunService.PermanentlyEligible(sam, level, q, a)).OrderBy(a => a.MinPermanentLevel).ThenBy(a => a.Id, StringComparer.Ordinal))
        run.Abilities[a.Id] = 1;
    foreach (var e in catalog.Abilities.Where(a => a.Category == AbilityCategory.Evolution && run.Abilities.ContainsKey(a.Id)))
        foreach (var r in e.Replaces) run.Abilities.Remove(r);
    return run;
}

// ---- simulation (host path) ----

Sim Run(RunState run, EncounterDefinition fight, int seconds)
{
    var rules = new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true);
    var world = new CombatWorld(catalog, fight, rules: rules) { AutoAttacks = true, LimitBreakArea = false };
    const string id = "sam";
    world.AddActor(id, run, new CombatPoint(0, 8 - 2.5), false, 0, 0, 0, 0, true);
    world.SetAutoCast(id, true);
    world.SetClientTimed(id, true);
    world.SetTarget(id, fight.Enemies[0].Id);
    var sim = new Sim();
    for (var t = 0; t < seconds * CombatWorld.TicksPerSecond; t++)
    {
        world.Advance();
        var pending = world.PendingIntent(id);
        if (pending is null && t % 30 != 0) continue;   // Snapshot() is the expensive call: sample it every 0.5 s and at every cast intent
        var snap = world.Snapshot();
        var self = snap.Actors.Single(a => a.Id == id);
        foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
        {
            if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) sim.Bad.Add($"tick {snap.Tick} resource {name} {res.Value}/{res.Maximum}");
            sim.MaxSeen[name] = Math.Max(sim.MaxSeen.GetValueOrDefault(name), res.Value);
        }
        int R(string n) => self.Resources is { } r && r.TryGetValue(n, out var v) ? v.Value : 0;
        if (R("sen") != R("setsu") + R("getsu") + R("ka")) sim.Bad.Add($"tick {snap.Tick} sen {R("sen")} != {R("setsu")}+{R("getsu")}+{R("ka")}");
        if (pending is not { } intent) continue;
        var status = (self.EffectStatuses ?? []).Where(s => s.ExpiresAt > snap.Tick).Select(s => s.Id).ToHashSet();
        var use = new Rec(snap.Tick, intent.AbilityId, R("sen"), R("kenki"), R("meditation"), status);
        var (result, _) = world.ConfirmIntent(id, intent.AbilityId, intent.TargetId);
        if (!result.Accepted) { sim.Bad.Add($"tick {snap.Tick} confirm of {intent.AbilityId} refused: {result.Reason}"); continue; }
        if (result.Reason == "fizzled") continue;
        sim.Uses.Add(use);
    }
    var events = new List<CombatEvent>();
    world.EventsSince(0, events);
    foreach (var e in events.Where(e => e.ActorId == id && e.Kind == "cast-cancelled")) sim.Bad.Add($"tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}");
    return sim;
}

// ---- legality (pure function over the recorded uses, so the mutation case can feed it forged records) ----
var SenNeed = new Dictionary<string, int>()
{ ["sam.higanbana"] = 1, ["sam.tenka_goken"] = 2, ["sam.tendo_goken"] = 2, ["sam.midare_setsugekka"] = 3, ["sam.tendo_setsugekka"] = 3 };
var Kaeshi = new Dictionary<string, string>()
{ ["sam.kaeshi_goken"] = "sam.tenka_goken", ["sam.kaeshi_setsugekka"] = "sam.midare_setsugekka",
  ["sam.tendo_kaeshi_goken"] = "sam.tendo_goken", ["sam.tendo_kaeshi_setsugekka"] = "sam.tendo_setsugekka" };

List<string> Legal(IReadOnlyList<Rec> uses, RunState run, int level, HashSet<int> quests)
{
    var bad = new List<string>();
    var lastGcd = -1L; var gcdFloor = 0L;
    var lastUse = new Dictionary<string, long>();
    var lastIai = new Dictionary<string, long>();
    var meikyoUses = new List<long>();
    foreach (var u in uses)
    {
        var a = catalog.Ability(u.Id);
        if (!run.Abilities.ContainsKey(u.Id)) bad.Add($"{u.Tick} {u.Id} not owned");
        if (a.MinPermanentLevel > level) bad.Add($"{u.Tick} {u.Id} needs Lv{a.MinPermanentLevel} > {level}");
        var src = a.SourceActionIds.FirstOrDefault();
        sheet.TryGetValue(src, out var row);
        if (row is { UnlockLink: > 0 } && !quests.Contains(row.UnlockLink)) bad.Add($"{u.Tick} {u.Id} needs quest {row.UnlockLink}");
        if (row is { Gcd: true })
        {
            // the shortest legal GCD: 2.5 s x 風花 (-10 %, -13 % from Lv78), TC floors to 10 ms; 1 tick tolerance
            var factor = level >= 78 ? 0.87 : level >= 18 ? 0.90 : 1.0;
            var min = (long)Math.Round(Math.Floor(row.RecastSeconds * factor * 100 + 1e-9) / 100 * CombatWorld.TicksPerSecond) - 1;
            if (lastGcd >= 0 && u.Tick - lastGcd < gcdFloor) bad.Add($"{u.Tick} GCD {u.Id} {u.Tick - lastGcd} ticks after the previous GCD (floor {gcdFloor})");
            lastGcd = u.Tick; gcdFloor = min;
        }
        else if (row is not null && row.MaxCharges <= 1 && u.Id != "sam.meikyo_shisui")
        {
            var recast = row.RecastSeconds;
            if (u.Id is "sam.guren" or "sam.senei" && level >= 94) recast = 60;   // Trait 591
            var group = u.Id is "sam.guren" or "sam.senei" ? "sam.senei" : u.Id;
            var need = (long)Math.Round(recast * CombatWorld.TicksPerSecond) - 1;
            if (lastUse.TryGetValue(group, out var prev) && u.Tick - prev < need) bad.Add($"{u.Tick} oGCD {u.Id} reused after {u.Tick - prev} ticks (recast {recast} s)");
            lastUse[group] = u.Tick;
        }
        if (SenNeed.TryGetValue(u.Id, out var sen) && u.Sen != sen) bad.Add($"{u.Tick} {u.Id} with {u.Sen} 閃, needs {sen}");
        if (SenNeed.ContainsKey(u.Id)) lastIai[u.Id] = u.Tick;
        if (Kaeshi.TryGetValue(u.Id, out var from))
        {
            if (level < 74) bad.Add($"{u.Tick} {u.Id} below Lv74");
            if (!lastIai.TryGetValue(from, out var at) || u.Tick - at > 30 * CombatWorld.TicksPerSecond) bad.Add($"{u.Tick} {u.Id} without {from} in the last 30 s");
            else lastIai.Remove(from);
        }
        if (KenkiCost.TryGetValue(src, out var kcost) && u.Kenki < kcost) bad.Add($"{u.Tick} {u.Id} with {u.Kenki} 劍氣, costs {kcost}");
        if (u.Id == "sam.shoha" && u.Meditation < 3) bad.Add($"{u.Tick} shoha with {u.Meditation} 劍壓");
        if (u.Id == "sam.zanshin" && !u.Status.Contains("sam.zanshin_ready")) bad.Add($"{u.Tick} zanshin without 殘心預備");
        if (u.Id == "sam.ogi_namikiri" && !u.Status.Contains("sam.ogi_ready")) bad.Add($"{u.Tick} ogi namikiri without 奧義斬浪預備");
        if (u.Id == "sam.kaeshi_namikiri" && !u.Status.Contains("sam.kaeshi_namikiri_ready")) bad.Add($"{u.Tick} kaeshi namikiri without its ready status");
        if (u.Id.StartsWith("sam.tendo_") && !u.Id.Contains("kaeshi") && !u.Status.Contains("sam.tendo")) bad.Add($"{u.Tick} {u.Id} without 天道");
        if (u.Id is "sam.midare_setsugekka" or "sam.tenka_goken" && u.Status.Contains("sam.tendo")) bad.Add($"{u.Tick} {u.Id} while 天道 is active (morphs to the tendo version)");
        if (u.Id == "sam.meikyo_shisui") meikyoUses.Add(u.Tick);
    }
    // 明鏡止水: 1 charge (2 from Lv76), 55 s per charge
    var charges = level >= 76 ? 2 : 1;
    for (var i = 0; i < meikyoUses.Count; i++)
    {
        var window = meikyoUses.Where(t => t <= meikyoUses[i]).ToList();
        var allowed = charges + (int)((meikyoUses[i] - window[0]) / (55L * CombatWorld.TicksPerSecond));
        if (window.Count > allowed) bad.Add($"{meikyoUses[i]} 明鏡止水 used {window.Count} times, only {allowed} charges available");
    }
    return bad;
}

var cases = new (int Level, int[] Quests)[]
{
    (50, []), (52, []), (54, []), (56, []), (60, [QMeditate]), (62, [QMeditate]), (66, [QMeditate]), (68, [QMeditate]),
    (70, [QMeditate, QGuren]), (72, [QMeditate, QGuren]), (74, [QMeditate, QGuren]), (76, [QMeditate, QGuren]), (78, [QMeditate, QGuren]),
    (80, [QMeditate, QGuren]), (84, [QMeditate, QGuren]), (86, [QMeditate, QGuren]), (90, [QMeditate, QGuren]), (92, [QMeditate, QGuren]),
    (94, [QMeditate, QGuren]), (96, [QMeditate, QGuren]), (100, [QMeditate, QGuren]),
};
var results = new Dictionary<string, (Sim A, List<string> Legal)>();
foreach (var (level, quests) in cases)
    foreach (var (tag, fight) in new[] { ("boss", BossFight()), ("pack", PackFight()) })
    {
        if (tag == "pack" && level is not (50 or 56 or 66 or 78 or 84 or 96 or 100)) continue;
        var run = MakeRun(level, quests);
        var seconds = tag == "boss" ? 100 : 60;
        Sim a, b;
        try { a = Run(run, fight, seconds); b = level is 50 or 74 or 100 ? Run(MakeRun(level, quests), fight, seconds) : a; }
        catch (Exception e) { fails.Add($"{tag} L{level}: exception {e.GetType().Name}: {e.Message}"); Console.WriteLine($"FAIL {tag} L{level} exception {e.Message}"); continue; }
        var legal = Legal(a.Uses, run, level, [.. quests]);
        legal.AddRange(a.Bad);
        if (!a.Uses.Select(u => u.Id + "@" + u.Tick).SequenceEqual(b.Uses.Select(u => u.Id + "@" + u.Tick))) legal.Add("not deterministic");
        if (a.Uses.Count == 0) legal.Add("no action in " + seconds + " s");
        results[tag + " L" + level] = (a, legal);
        var counts = string.Join(" ", a.Uses.GroupBy(u => u.Id).OrderByDescending(g => g.Count()).Select(g => g.Key[4..] + "x" + g.Count()));
        var head = $"{tag} L{level}: owned {run.Abilities.Count}, uses {a.Uses.Count}  [{counts}]";
        if (legal.Count == 0) { passes++; Console.WriteLine("PASS legal " + head); }
        else { fails.Add($"{tag} L{level}: " + string.Join("; ", legal.Take(4))); Console.WriteLine("FAIL legal " + head + "\n     " + string.Join("\n     ", legal.Take(5))); }
    }

int Count(string key, string id) => results.TryGetValue(key, out var r) ? r.A.Uses.Count(u => u.Id == id) : -1;
string Opening(string key, int n) => string.Join(",", results[key].A.Uses.Take(n).Select(u => u.Id[4..]));

// ---- per-bracket behaviour (each asserts what the data/spec promises at that level) ----
Check("ownership_by_level_and_quest", () =>
{
    Require(!MakeRun(50).Abilities.ContainsKey("sam.shinten"), "Lv50 owns 震天 (Lv52)");
    Require(MakeRun(52).Abilities.ContainsKey("sam.shinten"), "Lv52 lacks 震天");
    Require(!MakeRun(60).Abilities.ContainsKey("sam.meditate") && MakeRun(60, QMeditate).Abilities.ContainsKey("sam.meditate"), "默想 must need quest 68101");
    Require(!MakeRun(70, QMeditate).Abilities.ContainsKey("sam.guren") && MakeRun(70, QMeditate, QGuren).Abilities.ContainsKey("sam.guren"), "紅蓮 must need quest 68106");
    var r92 = MakeRun(92, QMeditate, QGuren);
    Require(r92.Abilities.ContainsKey("sam.gyofu") && !r92.Abilities.ContainsKey("sam.hakaze"), "Lv92: 曉風 replaces 刃風");
    Require(MakeRun(86).Abilities.ContainsKey("sam.fuko") && !MakeRun(86).Abilities.ContainsKey("sam.fuga"), "Lv86: 風光 replaces 風雅");
    Require(MakeRun(82).Abilities.ContainsKey("sam.tengentsu") && !MakeRun(82).Abilities.ContainsKey("sam.third_eye"), "Lv82: 天眼通 replaces 心眼");
    Require(!MakeRun(99).Abilities.ContainsKey("sam.tendo_setsugekka") && MakeRun(100).Abilities.ContainsKey("sam.tendo_setsugekka"), "天道雪月花 is Lv100");
});
Check("oracle_openers_per_bracket", () =>
{
    var spec = JsonDocument.Parse(File.ReadAllText(Path.Combine(jobsDir, "spec-rotations/sam.json"))).RootElement.GetProperty("brackets");
    var n = 0;
    foreach (var b in spec.EnumerateArray())
    {
        var o = b.GetProperty("oracle"); var lvl = o.GetProperty("level").GetInt32();
        foreach (var (kind, prop) in new[] { ("boss", "opener"), ("pack", "openerAoe") })
        {
            if (!results.TryGetValue(kind + " L" + lvl, out var r)) continue;
            Require(o.GetProperty(prop).ValueKind == JsonValueKind.Array, $"{kind} L{lvl} oracle missing (run the builder with result.json)");
            var want = o.GetProperty(prop).EnumerateArray().Select(x => x.GetString()!).ToList();
            var got = r.A.Uses.Take(want.Count).Select(u => catalog.Ability(u.Id).Name).ToList();
            Require(want.Count >= 10 && want.SequenceEqual(got), $"{kind} L{lvl} opener drifted: want {string.Join(",", want)} got {string.Join(",", got)}"); n++;
        }
    }
    Require(n >= 11, "only " + n + " oracle openers compared");
});
Check("lv50_start_bracket_midare_cycle", () =>
{
    Require(Count("boss L50", "sam.midare_setsugekka") >= 3, "Lv50 midare count " + Count("boss L50", "sam.midare_setsugekka"));
    Require(results["boss L50"].A.MaxSeen.GetValueOrDefault("kenki") == 0, "Lv50 has no 劍氣 (Lv52)");
});
Check("lv52_61_kenki_spenders_and_gain_by_level", () =>
{
    Require(Count("boss L52", "sam.shinten") >= 1, "Lv52 never spent 劍氣 on 震天");
    Require(Count("boss L56", "sam.yaten") == 0 && Count("boss L56", "sam.gyoten") == 0, "movement oGCDs are not in the spec");
    Require(results["boss L62"].A.MaxSeen["kenki"] > 0 && results["boss L52"].A.MaxSeen["kenki"] <= 100, "kenki range");
});
Check("lv60_69_meditation_stays_manual_and_quest_gated", () =>
{
    Require(Count("boss L60", "sam.meditate") == 0, "the automatic rotation never meditates (no downtime concept)");
    Require(Count("boss L62", "sam.kyuten") == 0 && Count("pack L66", "sam.kyuten") >= 1, "九天 only against a pack: boss " + Count("boss L62", "sam.kyuten") + " pack " + Count("pack L66", "sam.kyuten"));
});
Check("lv70_79_guren_senei_tsubame", () =>
{
    Require(Count("boss L70", "sam.guren") >= 1, "Lv70 with quest 68106 never used 紅蓮");
    Require(Count("boss L72", "sam.senei") >= 1 && Count("boss L72", "sam.guren") == 0, "Lv72 boss: 閃影 instead of 紅蓮");
    Require(Count("boss L74", "sam.kaeshi_setsugekka") >= 1, "Lv74 never used 回返雪月花");
    Require(Count("boss L72", "sam.kaeshi_setsugekka") == 0, "Lv72 used 回返雪月花 before Lv74");
    Require(Count("pack L78", "sam.kaeshi_goken") >= 1, "Lv74 pack never used 回返五劍");
});
Check("lv80_89_shoha_and_kenpu", () =>
{
    Require(Count("boss L80", "sam.shoha") >= 1, "Lv80 never used 照破");
    Require(results["boss L78"].A.MaxSeen.GetValueOrDefault("meditation") == 0, "劍壓 before Lv80");
    Require(Count("pack L96", "sam.fuko") >= 1 && Count("pack L96", "sam.fuga") == 0, "Lv96 pack uses 風光, not 風雅");
});
Check("lv90_99_ikishoten_namikiri_zanshin", () =>
{
    Require(Count("boss L90", "sam.ikishoten") >= 1 && Count("boss L90", "sam.ogi_namikiri") >= 1 && Count("boss L90", "sam.kaeshi_namikiri") >= 1, "Lv90 burst chain missing");
    Require(Count("boss L92", "sam.gyofu") >= 1 && Count("boss L92", "sam.hakaze") == 0, "Lv92 combo starter is 曉風");
    Require(Count("boss L94", "sam.zanshin") == 0 && Count("boss L96", "sam.zanshin") >= 1, "殘心 is Lv96");
});
Check("lv100_tendo", () =>
{
    Require(Count("boss L100", "sam.tendo_setsugekka") >= 1 && Count("boss L100", "sam.tendo_kaeshi_setsugekka") >= 1, "Lv100 never used 天道雪月花 / its 回返");
    Require(Count("boss L100", "sam.tendo_setsugekka") <= Count("boss L100", "sam.meikyo_shisui"), "天道 consumed once per 明鏡止水 window");
});

// ---- direct rule checks (no planner) ----
CombatWorld Direct(int level, params int[] quests)
{
    var run = MakeRun(level, quests);
    var world = new CombatWorld(catalog, BossFight(), rules: new CombatRules(SpecRotations: true)) { AutoAttacks = false };
    world.AddActor("sam", run, new CombatPoint(0, 5.5), false, 0, 0, 0, 0, true);
    world.SetAutoCast("sam", false);
    world.SetTarget("sam", "boss");
    return world;
}
int Res(CombatWorld w, string n) => w.Snapshot().Actors.Single().Resources!.GetValueOrDefault(n)?.Value ?? 0;
List<CombatEvent> Ev(CombatWorld w) { var l = new List<CombatEvent>(); w.EventsSince(0, l); return l; }
void Use(CombatWorld w, string id, int waitTicks = 200)
{
    var r = w.RequestAbility("sam", id, id is "sam.meikyo_shisui" or "sam.ikishoten" or "sam.hagakure" or "sam.meditate" ? "sam" : "boss");
    Require(r.Accepted, $"{id} refused: {r.Reason}");
    w.Advance(waitTicks);
}
Check("gauge_kenki_gain_by_level_and_combo", () =>
{
    var w = Direct(62);
    Use(w, "sam.hakaze"); Require(Res(w, "kenki") == 5, "Lv62 刃風 kenki " + Res(w, "kenki"));
    Use(w, "sam.yukikaze"); Require(Res(w, "kenki") == 20 && Res(w, "setsu") == 1 && Res(w, "sen") == 1, $"Lv62 雪風 kenki {Res(w, "kenki")} setsu {Res(w, "setsu")}");
    var w52 = Direct(52);
    Use(w52, "sam.hakaze"); Require(Res(w52, "kenki") == 0, "Lv52 刃風 gives no 劍氣 before Lv62");
    Use(w52, "sam.yukikaze"); Require(Res(w52, "kenki") == 10, "Lv52 雪風 kenki " + Res(w52, "kenki"));
});
Check("gauge_sen_never_stacks_and_iaijutsu_consumes_all", () =>
{
    var w = Direct(62);
    foreach (var step in new[] { "hakaze", "yukikaze", "hakaze", "yukikaze" }) Use(w, "sam." + step);
    Require(Res(w, "setsu") == 1 && Res(w, "sen") == 1, "雪之閃 stacked: " + Res(w, "setsu"));
    var refused = w.RequestAbility("sam", "sam.midare_setsugekka", "boss");
    Require(!refused.Accepted && refused.Reason == "requires-sen", "紛亂雪月花 with one 閃: " + refused.Reason);
    Use(w, "sam.higanbana", 300); Require(Res(w, "sen") == 0 && Res(w, "setsu") == 0, "彼岸花 must spend every 閃");
});
Check("combo_potency_positional_and_fugetsu", () =>
{
    var w = Direct(62);
    foreach (var s in new[] { "hakaze", "jinpu", "gekko" }) Use(w, "sam." + s);
    var dmg = Ev(w).Where(e => e.Kind == "damage").ToDictionary(e => e.AbilityId!, e => (double)e.Amount);
    var basis = dmg["sam.hakaze"] / 180.0;
    Require(Math.Abs(dmg["sam.jinpu"] / basis - 260) < 6, $"陣風 combo potency {dmg["sam.jinpu"] / basis:F0}, TC 260");
    Require(Math.Abs(dmg["sam.gekko"] / basis / 1.10 - 360) < 8, $"月光 combo+rear x 風月 {dmg["sam.gekko"] / basis / 1.10:F0}, TC 360 x 1.10");
    var w78 = Direct(78);
    foreach (var s in new[] { "hakaze", "jinpu", "gekko" }) Use(w78, "sam." + s);
    var d78 = Ev(w78).Where(e => e.Kind == "damage").ToDictionary(e => e.AbilityId!, e => (double)e.Amount);
    Require(Math.Abs(d78["sam.gekko"] / (d78["sam.hakaze"] / 200.0) / 1.13 - 360) < 8, "Lv78 風月 must be 13 %: " + d78["sam.gekko"] / (d78["sam.hakaze"] / 200.0) / 1.13);
});
Check("fuka_shortens_gcd_and_cast", () =>
{
    var w = Direct(62);
    foreach (var s in new[] { "hakaze", "shifu" }) Use(w, "sam." + s);
    var before = w.Snapshot().Tick;
    var r = w.RequestAbility("sam", "sam.hakaze", "boss"); Require(r.Accepted, r.Reason);
    var gcd = w.Snapshot().Actors.Single().NextCastAt - w.Snapshot().Tick;
    Require(gcd == 135, $"風花 Lv62 GCD {gcd} ticks (2.25 s = 135)");
    var w78 = Direct(78);
    foreach (var s in new[] { "hakaze", "shifu" }) Use(w78, "sam." + s);
    w78.RequestAbility("sam", "sam.hakaze", "boss");
    var g78 = w78.Snapshot().Actors.Single().NextCastAt - w78.Snapshot().Tick;
    Require(g78 is 130 or 131, $"風花 Lv78 GCD {g78} ticks (2.17 s)");
});
Check("meikyo_comboless_weaponskills_three_stacks_and_charges", () =>
{
    var w = Direct(76);
    Use(w, "sam.meikyo_shisui", 70);
    foreach (var s in new[] { "gekko", "kasha", "yukikaze" }) Use(w, "sam." + s);
    Require(Res(w, "sen") == 3, "明鏡止水 3 weaponskills should give 3 閃: " + Res(w, "sen"));
    var r = w.RequestAbility("sam", "sam.hakaze", "boss");
    w.Advance(200);
    var second = w.RequestAbility("sam", "sam.meikyo_shisui", "sam");
    Require(second.Accepted, "second charge at Lv76: " + second.Reason);
    w.Advance(70);
    var third = w.RequestAbility("sam", "sam.meikyo_shisui", "sam");
    Require(!third.Accepted, "a third 明鏡止水 without 55 s");
    var w50 = Direct(50);
    Use(w50, "sam.meikyo_shisui", 70);
    w50.Advance(70);
    Require(!w50.RequestAbility("sam", "sam.meikyo_shisui", "sam").Accepted, "Lv50 has one charge");
});
Check("iaijutsu_cast_1_8_then_1_3_and_tsubame_ready", () =>
{
    var w = Direct(74);
    Use(w, "sam.meikyo_shisui", 70);
    foreach (var s in new[] { "gekko", "kasha", "yukikaze" }) Use(w, "sam." + s);
    var before = w.Snapshot().Tick;
    var r = w.RequestAbility("sam", "sam.midare_setsugekka", "boss"); Require(r.Accepted, r.Reason);
    w.Advance(300);
    var started = Ev(w).Single(e => e.Kind == "cast-started" && e.AbilityId == "sam.midare_setsugekka");
    var done = Ev(w).Single(e => e.Kind == "cast-completed" && e.AbilityId == "sam.midare_setsugekka");
    Require(Math.Abs((done.Tick - started.Tick) - 68) <= 4, "cast ticks " + (done.Tick - started.Tick) + ", want ~68 (1.3 s x 風花 0.87 = 1.13 s, trait 277)");
    Require(w.Snapshot().Actors.Single().EffectStatuses!.Any(s => s.Id == "sam.tsubame_setsugekka"), "no 燕回返預備 after 紛亂雪月花 at Lv74");
    var k = w.RequestAbility("sam", "sam.kaeshi_setsugekka", "boss"); Require(k.Accepted, "回返雪月花 " + k.Reason);
    w.Advance(200);
    Require(!w.RequestAbility("sam", "sam.kaeshi_setsugekka", "boss").Accepted, "回返雪月花 twice");
    var w73 = Direct(73);
    Use(w73, "sam.meikyo_shisui", 70);
    foreach (var s in new[] { "gekko", "kasha", "yukikaze" }) Use(w73, "sam." + s);
    w73.RequestAbility("sam", "sam.midare_setsugekka", "boss");
    w73.Advance(300);
    var s73 = Ev(w73).Single(e => e.Kind == "cast-started" && e.AbilityId == "sam.midare_setsugekka");
    var d73 = Ev(w73).Single(e => e.Kind == "cast-completed" && e.AbilityId == "sam.midare_setsugekka");
    Require(Math.Abs((d73.Tick - s73.Tick) - 97) <= 4, "Lv73 cast ticks " + (d73.Tick - s73.Tick) + ", want ~97 (1.8 s x 風花 0.90 = 1.62 s)");
});
Check("hagakure_converts_sen_to_kenki", () =>
{
    var w = Direct(68);
    Use(w, "sam.hakaze"); Use(w, "sam.yukikaze");
    var k = Res(w, "kenki");
    Use(w, "sam.hagakure", 30);
    Require(Res(w, "sen") == 0 && Res(w, "kenki") == k + 10, $"葉隱: sen {Res(w, "sen")} kenki {k}->{Res(w, "kenki")}");
});
Check("ikishoten_gives_50_kenki_and_level_statuses", () =>
{
    var w = Direct(96, QMeditate, QGuren);
    Use(w, "sam.gyofu"); // enter combat
    Use(w, "sam.ikishoten", 30);
    var statuses = w.Snapshot().Actors.Single().EffectStatuses!.Select(s => s.Id).ToHashSet();
    Require(Res(w, "kenki") >= 50 && statuses.Contains("sam.ogi_ready") && statuses.Contains("sam.zanshin_ready"), $"Lv96 意氣衝天: kenki {Res(w, "kenki")} {string.Join(",", statuses)}");
    var w90 = Direct(90);
    Use(w90, "sam.hakaze"); Use(w90, "sam.ikishoten", 30);
    var s90 = w90.Snapshot().Actors.Single().EffectStatuses!.Select(s => s.Id).ToHashSet();
    Require(s90.Contains("sam.ogi_ready") && !s90.Contains("sam.zanshin_ready"), "Lv90 must grant only 奧義斬浪預備: " + string.Join(",", s90));
});
Check("meditate_ticks_in_combat_and_breaks_on_action", () =>
{
    var w = Direct(80, QMeditate);
    Use(w, "sam.hakaze");
    Use(w, "sam.meditate", 0);
    w.Advance(380);
    var k = Res(w, "kenki"); var m = Res(w, "meditation");
    Require(k >= 25 && m >= 2, $"默想 ticks: kenki {k} 劍壓 {m} (per-tick numbers are OPEN: 10 kenki, 1 stack)");
    Use(w, "sam.hakaze", 10);
    var k2 = Res(w, "kenki"); w.Advance(200);
    Require(Res(w, "kenki") <= k2 + 5, "默想 must end when another action is used");
});
Check("mutation_checker_bites", () =>
{
    var run = MakeRun(74, QMeditate, QGuren);
    var qs = new HashSet<int> { QMeditate, QGuren };
    Rec U(string id, long t, int sen = 0, int kenki = 0, int med = 0, params string[] st) => new(t, id, sen, kenki, med, [.. st]);
    Require(Legal([U("sam.midare_setsugekka", 100, sen: 2)], run, 74, qs).Any(x => x.Contains("閃")), "midare with 2 閃 not caught");
    Require(Legal([U("sam.kaeshi_setsugekka", 100)], run, 74, qs).Any(x => x.Contains("without")), "kaeshi without iaijutsu not caught");
    Require(Legal([U("sam.shinten", 100, kenki: 10)], run, 74, qs).Any(x => x.Contains("劍氣")), "shinten without kenki not caught");
    Require(Legal([U("sam.hakaze", 100), U("sam.jinpu", 120)], run, 74, qs).Any(x => x.Contains("GCD")), "GCD too fast not caught");
    Require(Legal([U("sam.shoha", 100, med: 2)], run, 74, qs).Any(x => x.Contains("劍壓")), "shoha with 2 stacks not caught");
    Require(Legal([U("sam.zanshin", 100, kenki: 50)], run, 74, qs).Any(x => x.Contains("殘心")), "zanshin without ready not caught");
    Require(Legal([U("sam.guren", 100, kenki: 50)], MakeRun(74, QMeditate), 74, new HashSet<int> { QMeditate }).Any(x => x.Contains("not owned") || x.Contains("quest")), "guren without quest not caught");
    Require(Legal([U("sam.meikyo_shisui", 100), U("sam.meikyo_shisui", 160), U("sam.meikyo_shisui", 220)], run, 74, qs).Any(x => x.Contains("charges")), "third meikyo not caught");
    Require(Legal([U("sam.guren", 100, kenki: 50), U("sam.senei", 200, kenki: 50)], run, 74, qs).Any(x => x.Contains("reused")), "shared 紅蓮/閃影 recast not caught");
});

if (Directory.Exists(tmp)) try { Directory.Delete(tmp, true); } catch (IOException) { }
Console.WriteLine($"SAM KIT {passes} passed, {fails.Count} failed");
if (resultPath is not null)
    File.WriteAllText(resultPath, JsonSerializer.Serialize(new { passes, failed = fails.Count, fails,
        cases = results.Select(p => new { key = p.Key, uses = p.Value.A.Uses.Count, fail = p.Value.Legal, opening = string.Join(",", p.Value.A.Uses.Take(14).Select(u => u.Id[4..])) }) },
        new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
return fails.Count == 0 ? 0 : 1;

sealed record Rec(long Tick, string Id, int Sen, int Kenki, int Meditation, HashSet<string> Status);
sealed class Sim { public List<Rec> Uses = []; public List<string> Bad = []; public Dictionary<string, int> MaxSeen = []; public bool Pack; }
