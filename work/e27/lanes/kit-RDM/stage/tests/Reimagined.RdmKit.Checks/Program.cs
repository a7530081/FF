// E28 kit-RDM checks. Engineering check only: nothing here is client or human-play evidence.
//
// Drives the Red Mage kit (data/jobs/e28-kits/RDM) on the path the original-client rules host uses (same as tools/suite/tests/route_rotation):
//   RunService { OriginalKitRuns = true } with the host's quest data, CreateCharacter (THM) + GrantCareerExperience + the 68112 job unlock,
//   EnterFieldRun (GrantOriginalKit), CombatRules(MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak), AutoAttacks on,
//   LimitBreakArea off. Two actors: "player" (client-timed, every cast-intent confirmed at once) and "ai" (rules decide directly, as an AI
//   companion). Single target (one dummy) and AoE (four dummies within 5 m). Quest lock interim ON (host default) and OFF.
// Assertions use only facts from the local sheet export (data/jobs/generated/rdm, plus sheet-supplement.json for Action 37006) and the kit data:
//   K1 owned set at the level == the sheet ownership (unlock level, quest lock, evolutions replace their predecessor), nothing else;
//   K2 every used action is owned, unlocks at or below the level, is not a limit break, and a quest-locked action is not used while its quest is open;
//   K3 gauges whiteMana/blackMana stay in [0,100], manaStacks in [0,3] and 0 below Lv68, whiteLower mirrors white<black; MP/HP in range;
//   K4 GCDs are at least the sheet recast apart; an oGCD is not reused before its sheet recast (charged actions exempt);
//   K5 gauge rules: every completed action changes white/black/stacks exactly by its sheet gain and enchanted cost (waived only by a 魔法劍術 stack),
//      finishers spend 3 stacks, nothing else changes them;
//   K6 follow-ups: Scorch only right after Verflare/Verholy, Resolution only right after Scorch, Verfire/Verstone only with their ready status,
//      Verflare/Verholy only at 3 stacks, Vice of Thorns / Prefulgence / Grand Impact only with their ready status, Dualcast status == instant charge;
//   K7 the confirm is never refused and no cast is cancelled; at least one action in the window;
//   K8 every off-GCD damage action used is in the spec bracket; the same scenario twice gives the same sequence;
//   K9 coverage (Lv100, 150 s): every damage action of the single-target kit and of the AoE kit is used.
// Usage: Reimagined.RdmKit.Checks <project-root> [<result.json>]   env RDM_SECONDS (default 60), RDM_LEVELS (default below), RDM_KIT_INSTALLED=1
using System.Collections.Concurrent;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? Path.GetFullPath(args[0]) : FindUp(AppContext.BaseDirectory);
var resultPath = args.Length > 1 ? args[1] : null;
var seconds = int.TryParse(Environment.GetEnvironmentVariable("RDM_SECONDS"), out var s0) && s0 > 0 ? s0 : 60;
var levels = (Environment.GetEnvironmentVariable("RDM_LEVELS") ?? "50,51,52,54,56,58,60,62,64,66,68,70,72,74,76,78,80,82,84,86,88,90,92,94,96,98,100").Split(',', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
var installed = Environment.GetEnvironmentVariable("RDM_KIT_INSTALLED") == "1";
var tmpRoot = Path.Combine(Path.GetTempPath(), "rdm-kit-checks-" + Guid.NewGuid().ToString("N")[..8]);
Directory.CreateDirectory(tmpRoot);

// ---- overlay: data/jobs + the RDM kit files (the integrator's install step, done in a temp copy)
var jobsDir = Path.Combine(tmpRoot, "jobs");
CopyDir(Path.Combine(project, "data/jobs"), jobsDir, skip: ["e28-kits"]);
var kitDir = Path.Combine(project, "data/jobs/e28-kits/RDM");
if (!installed)
{
    Directory.CreateDirectory(Path.Combine(jobsDir, "e28-kits/RDM"));
    File.Copy(Path.Combine(kitDir, "rdm-catalog.json"), Path.Combine(jobsDir, "e28-kits/RDM/rdm-catalog.json"), true);   // the manifest path of HOOKS D1
    File.Copy(Path.Combine(kitDir, "curated/rdm.json"), Path.Combine(jobsDir, "curated/rdm.json"), true);
    File.Copy(Path.Combine(kitDir, "curated/rdm.kit.json"), Path.Combine(jobsDir, "curated/rdm.kit.json"), true);
    File.Copy(Path.Combine(kitDir, "strategies/rdm.json"), Path.Combine(jobsDir, "strategies/rdm.json"), true);
    File.Copy(Path.Combine(kitDir, "spec-rotations/rdm.json"), Path.Combine(jobsDir, "spec-rotations/rdm.json"), true);
    var manifestPath = Path.Combine(jobsDir, "catalog-manifest.json");
    var manifest = JsonSerializer.Deserialize<CatalogManifest>(File.ReadAllText(manifestPath), new JsonSerializerOptions { PropertyNameCaseInsensitive = true })!;
    if (!manifest.Files.Contains("e28-kits/RDM/rdm-catalog.json"))
        File.WriteAllText(manifestPath, JsonSerializer.Serialize(new { schemaVersion = 1, files = manifest.Files.Append("e28-kits/RDM/rdm-catalog.json").ToArray() }));
}
var catalog = JobData.LoadManifest(jobsDir);       // throws JobDataException listing every loader error (E-disp-*, E-spec-*, E-pool-*, ...)
var quests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json"));
var sheet = GeneratedJob.Read(Path.Combine(jobsDir, "generated/rdm/actions.json"));
var specDoc = JsonDocument.Parse(File.ReadAllText(Path.Combine(jobsDir, "spec-rotations/rdm.json")));
var supplement = JsonDocument.Parse(File.ReadAllText(Path.Combine(kitDir, "sheet-supplement.json"))).RootElement.GetProperty("actions").EnumerateArray().ToDictionary(a => a.GetProperty("id").GetInt32());

static double Num(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;
static bool Flag(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.True;
static int Gain(AbilityDefinition a, string gauge) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty("gaugeGain", out var g) && g.ValueKind == JsonValueKind.Object && g.TryGetProperty(gauge, out var v) ? (int)v.GetDouble() : 0;
static (int White, int Black, bool Any, bool Free, int StackFrom) Enchanted(AbilityDefinition a)
{
    if (a.Gameplay.ValueKind != JsonValueKind.Object || !a.Gameplay.TryGetProperty("rdmEnchanted", out var e)) return (0, 0, false, false, 0);
    var c = e.GetProperty("cost");
    return (c.TryGetProperty("whiteMana", out var w) ? (int)w.GetDouble() : 0, c.TryGetProperty("blackMana", out var b) ? (int)b.GetDouble() : 0, true,
        e.TryGetProperty("freeWith", out _), e.TryGetProperty("stackFromLevel", out var s) ? (int)s.GetDouble() : 0);
}
// the effective value of a level table ({"74": 35}: from Lv74) -- the trait-driven recast and charge changes of the sheet text
static double AtLevel(AbilityDefinition a, string key, int level, double fallback)
{
    if (a.Gameplay.ValueKind != JsonValueKind.Object || !a.Gameplay.TryGetProperty(key, out var t) || t.ValueKind != JsonValueKind.Object) return fallback;
    var v = fallback;
    foreach (var p in t.EnumerateObject().OrderBy(p => int.Parse(p.Name))) if (int.Parse(p.Name) <= level && p.Value.ValueKind == JsonValueKind.Number) v = p.Value.GetDouble();
    return v;
}
// Independent gauge facts typed from the TC action texts (追加效果：獲得N點黑魔元與N點白魔元 / 發動條件：黑魔元、白魔元各N點), NOT read from the kit data,
// so a wrong catalog value fails K1/K5. {actionId: (white gain, black gain)}; enchanted cost per gauge; finisher stack cost 3 (Verflare 7525, Verholy 7526).
var SheetGain = new Dictionary<int, (int W, int B)>()
{
    [7503] = (2, 2), [7524] = (2, 2), [37004] = (2, 2), [7505] = (0, 6), [25855] = (0, 6), [7507] = (6, 0), [25856] = (6, 0), [16524] = (0, 7), [16525] = (7, 0),
    [7510] = (0, 5), [7511] = (5, 0), [7509] = (3, 3), [16526] = (3, 3), [7525] = (0, 11), [7526] = (11, 0), [16530] = (4, 4), [25858] = (4, 4), [37006] = (3, 3),
};
var SheetEnchantedCost = new Dictionary<int, int>() { [7527] = 20, [7528] = 15, [7529] = 15, [7530] = 20, [37002] = 15, [37003] = 15, [16528] = 5 };
static int SheetAction(AbilityDefinition a) => a.SourceActionIds.FirstOrDefault();
static int StackCost(AbilityDefinition a) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty("gaugeCost", out var g) && g.ValueKind == JsonValueKind.Object && g.TryGetProperty("manaStacks", out var v) ? (int)v.GetDouble() : 0;
HashSet<string> SpecSet(int level)
{
    var set = new HashSet<string>(StringComparer.Ordinal);
    foreach (var b in specDoc.RootElement.GetProperty("brackets").EnumerateArray())
    {
        if (b.GetProperty("fromLevel").GetInt32() > level || b.GetProperty("toLevel").GetInt32() < level) continue;
        foreach (var key in new[] { "st", "ogcd", "aoe" })
            if (b.TryGetProperty(key, out var list) && list.ValueKind == JsonValueKind.Array)
                foreach (var e in list.EnumerateArray()) set.Add(e.GetProperty("do").GetString()!);
    }
    return set;
}
var rdmAbilities = catalog.Abilities.Where(a => a.JobIds.Contains("RDM")).ToList();
var StKeys = new[] { "enchanted_riposte", "enchanted_zwerchhau", "enchanted_redoublement", "scorch", "resolution", "grand_impact", "verthunder_iii", "veraero_iii", "verfire", "verstone",
    "jolt_iii", "fleche", "contre_sixte", "engagement", "corps_a_corps", "vice_of_thorns", "prefulgence", "manafication", "embolden", "acceleration" };
var AoeKeys = new[] { "enchanted_moulinet", "enchanted_moulinet_ii", "enchanted_moulinet_iii", "impact", "verthunder_ii", "veraero_ii", "fleche", "contre_sixte" };

// "far": the human stands 15 m from the target (caster range; the build's approachDistance is 12) instead of the melee stand-off
var farLevels = new HashSet<int> { 50, 52, 60, 68, 76, 82, 90, 100 };
var cases = levels.SelectMany(l => new[] { (l, "player", false, true), (l, "player", true, true), (l, "ai", false, true), (l, "player", false, false) }
    .Concat(farLevels.Contains(l) ? new[] { (l, "far", false, true), (l, "far", true, true) } : [])).ToList();
var results = new ConcurrentDictionary<string, CaseResult>();
try
{
    Parallel.ForEach(cases, new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Environment.ProcessorCount / 2) }, c =>
    {
        var key = $"L{c.Item1} {(c.Item2 == "far" ? "player-15m" : c.Item2)} {(c.Item3 ? "aoe" : "st")} {(c.Item4 ? "interim" : "locked")}";
        CaseResult r;
        try
        {
            var a = RunCase(c.Item1, c.Item2, c.Item3, c.Item4, "a");
            var b = RunCase(c.Item1, c.Item2, c.Item3, c.Item4, "b");
            r = a;
            if (!a.Uses.SequenceEqual(b.Uses)) r.Bad($"K8 not deterministic: run 1 {a.Uses.Count} uses, run 2 {b.Uses.Count}; first difference at #{a.Uses.Zip(b.Uses).TakeWhile(p => p.First == p.Second).Count()}");
        }
        catch (Exception e) { r = new CaseResult { Level = c.Item1 }; r.Bad("exception: " + e.GetType().Name + ": " + e.Message.Split('\n')[0]); }
        results[key] = r;
    });
}
finally { try { Directory.Delete(tmpRoot, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }

var failed = 0;
foreach (var (key, r) in results.OrderBy(p => p.Key, StringComparer.Ordinal))
{
    var head = $"{key}: owned {r.Owned}, actions {r.Uses.Count} (gcd {r.Gcds}, ogcd {r.Ogcds}), first {string.Join(" ", r.Uses.Take(6).Select(u => u.Split('@')[0].Replace("rdm.", "")))}";
    if (r.Fail.Count == 0) Console.WriteLine("PASS " + head);
    else { failed++; Console.WriteLine("FAIL " + head); foreach (var f in r.Fail.Take(6)) Console.WriteLine("     " + f); }
    foreach (var i in r.Info.Take(2)) Console.WriteLine("     INFO " + i);
}
Console.WriteLine($"RDM KIT {results.Count - failed}/{results.Count}");
if (resultPath is not null)
{
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(resultPath))!);
    File.WriteAllText(resultPath, JsonSerializer.Serialize(new { seconds, levels, passed = results.Count - failed, failed,
        cases = results.OrderBy(p => p.Key, StringComparer.Ordinal).Select(p => new { p.Key, p.Value.Owned, p.Value.Gcds, p.Value.Ogcds, uses = p.Value.Uses, fail = p.Value.Fail, info = p.Value.Info }) },
        new JsonSerializerOptions { WriteIndented = true }));
}
return failed == 0 ? 0 : 1;

CaseResult RunCase(int level, string who, bool aoe, bool interim, string tag)
{
    var r = new CaseResult { Level = level };
    var dir = Path.Combine(tmpRoot, $"{who}-{level}-{aoe}-{interim}-{tag}");
    Directory.CreateDirectory(dir);
    var n = 0;
    const string owner = "rdm-owner", id = "rdm-kit";
    Operation Op(string what) => new(what + "-" + ++n, owner, id);
    using var runs = new RunService(catalog, Path.Combine(dir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true, QuestLockInterim = interim };
    runs.AttachQuests(quests, shops);
    runs.CreateCharacter(Op("create"), "THM", "Rdm");
    runs.GrantCareerExperience(Op("exp-thm"), "THM", 50L * 50 * 49);               // Lv50 (RDM starting level, quest 68112 requiredLevel 50)
    runs.GrantUnlockFlag(Op("flag"), "jobquest.68112");                            // 成為赤魔道士
    runs.UnlockJob(Op("unlock"), "RDM");
    if (level > 1) runs.GrantCareerExperience(Op("exp"), "RDM", 50L * level * (level - 1));
    runs.SelectJob(Op("select"), "RDM");
    var build = catalog.Builds.First(b => b.JobIds.Contains("RDM")).Id;
    var view = runs.EnterFieldRun(Op("field"), "field.suite", build, 0x5eed1234UL);
    var run = view.Run!;
    if (runs.PermanentLevel(view.Career, "RDM") != level || run.PermanentLevelAtEntry != level)
        r.Bad($"setup: career level {runs.PermanentLevel(view.Career, "RDM")}, run level {run.PermanentLevelAtEntry}, wanted {level}");
    if (!run.OriginalKit) r.Bad("setup: the run does not carry the original kit");
    var owned = run.Abilities.Keys.ToHashSet(StringComparer.Ordinal);
    r.Owned = owned.Count;

    // K1 ownership == sheet
    var expected = new HashSet<string>(StringComparer.Ordinal);
    foreach (var a in rdmAbilities)
    {
        if (a.MinPermanentLevel > level) continue;
        if (a.RequiredQuestId > 0 && !(interim && !runs.QuestPlayable(a.RequiredQuestId))) continue;
        if (a.Category is AbilityCategory.Active or AbilityCategory.Evolution or AbilityCategory.Tactical) expected.Add(a.Id);
    }
    foreach (var a in rdmAbilities.Where(a => a.Category == AbilityCategory.Evolution && expected.Contains(a.Id))) foreach (var rep in a.Replaces) expected.Remove(rep);
    foreach (var x in expected.Except(owned)) r.Bad($"K1 {x} should be owned at Lv{level}");
    foreach (var x in owned.Except(expected)) r.Bad($"K1 {x} is owned at Lv{level} but the sheet/quest rule says it is not");
    foreach (var (sid, rec) in sheet.Actions)
    {
        if (rec.LimitBreakTier is not null || rec.UnlockLevel > level) continue;
        var impl = rdmAbilities.FirstOrDefault(a => a.SourceActionIds.Contains(sid));
        if (impl is null) { r.Bad($"K1 sheet action {sid} {rec.Name} (Lv{rec.UnlockLevel}) has no engine ability"); continue; }
        if (impl.MinPermanentLevel != rec.UnlockLevel) r.Bad($"K1 {impl.Id} granted at Lv{impl.MinPermanentLevel}, sheet Lv{rec.UnlockLevel}");
        if (rec.UnlockLink != impl.RequiredQuestId) r.Bad($"K1 {impl.Id} quest {impl.RequiredQuestId}, sheet UnlockLink {rec.UnlockLink}");
    }
    foreach (var (sid, row) in supplement)          // Action rows the generated export lacks (37006), checked against the supplement read from the sheet
    {
        var impl = rdmAbilities.FirstOrDefault(a => a.SourceActionIds.Contains(sid));
        if (impl is null) { r.Bad($"K1 supplement action {sid} has no engine ability"); continue; }
        if (impl.MinPermanentLevel != row.GetProperty("unlockLevel").GetInt32()) r.Bad($"K1 {impl.Id} granted at Lv{impl.MinPermanentLevel}, sheet Lv{row.GetProperty("unlockLevel").GetInt32()}");
        if (Math.Abs(Num(impl, "potency") - row.GetProperty("potency").GetDouble()) > 0.01) r.Bad($"K1 {impl.Id} potency {Num(impl, "potency")}, sheet {row.GetProperty("potency").GetDouble()}");
        if (Math.Abs(Num(impl, "manaCost") - row.GetProperty("primaryCost").GetProperty("value").GetInt32() * 100) > 0.01) r.Bad($"K1 {impl.Id} mana cost {Num(impl, "manaCost")}");
        // independent literals from the one-off sheet re-read (Action 37006: ClassJobLevel 96, Recast100ms 25, PrimaryCost 4 -> 400 MP, text potency 600)
        if (sid == 37006 && (impl.MinPermanentLevel != 96 || Num(impl, "manaCost") != 400 || Num(impl, "potency") != 600 || row.GetProperty("recastSeconds").GetDouble() != 2.5 || row.GetProperty("iconId").GetInt32() != 3243))
            r.Bad("K1 Action 37006 differs from the sheet re-read literals (Lv96, 400 MP, potency 600, recast 2.5, icon 3243)");
    }

    foreach (var a in rdmAbilities)
    {
        var sid = SheetAction(a);
        var (gw, gb) = SheetGain.GetValueOrDefault(sid);
        if (Gain(a, "whiteMana") != gw || Gain(a, "blackMana") != gb) r.Bad($"K1 {a.Id} gauge gain {Gain(a, "whiteMana")}/{Gain(a, "blackMana")}, sheet text {gw}/{gb}");
        var ench = Enchanted(a);
        if (SheetEnchantedCost.TryGetValue(sid, out var cost) != ench.Any || ench.Any && (ench.White != cost || ench.Black != cost))
            r.Bad($"K1 {a.Id} enchanted cost {ench.White}/{ench.Black}, sheet text {(SheetEnchantedCost.TryGetValue(sid, out var c2) ? c2 : 0)}");
        if (StackCost(a) != (sid is 7525 or 7526 ? 3 : 0)) r.Bad($"K1 {a.Id} manaStacks cost {StackCost(a)}");
        if (ench.Any && (ench.Free != (sid != 16528) || (ench.StackFrom == 68) != (sid != 16528))) r.Bad($"K1 {a.Id} enchanted flags free {ench.Free} stackFrom {ench.StackFrom}");
    }

    var rules = new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true);
    var dummies = new List<EnemyDefinition> { new("dummy", "Suite dummy", new CombatPoint(0, 10), 50_000_000, true, 100, Attacks: []) };
    if (aoe) foreach (var (i, p) in new[] { (1, new CombatPoint(1.5, 10)), (2, new CombatPoint(-1.5, 10)), (3, new CombatPoint(0, 11.5)) })
        dummies.Add(new($"dummy{i}", "Suite dummy", p, 50_000_000, false, 100, Attacks: []));
    var world = new CombatWorld(catalog, new EncounterDefinition("rdm-kit", "RDM dummy", dummies), rules: rules) { AutoAttacks = true, LimitBreakArea = false };
    var (standOff, _, _) = Bridge.RangeForJob(catalog, "RDM");
    var actorId = who == "ai" ? "ai-rdm" : id;
    var far = who == "far";
    if (far) who = "player";
    world.AddActor(actorId, run, new CombatPoint(0, far ? 10 - 15 : 10 - standOff), false, 0, 0, 0, 0, true);
    world.SetAutoCast(actorId, true);
    if (who == "player") world.SetClientTimed(actorId, true);
    world.SetTarget(actorId, "dummy");
    var spec = SpecSet(level);
    var maxStacks = level >= 68 ? 3 : 0;
    var window = level == 100 && who == "player" && interim && !far ? Math.Max(seconds, 150) : seconds;

    long seen = 0, lastGcd = -1, lastGcdRecast = 0;
    var lastUse = new Dictionary<int, long>();
    var chargeUses = new Dictionary<int, List<long>>();
    var counts = new Dictionary<string, int>(StringComparer.Ordinal);
    int Count(string k) => counts.GetValueOrDefault("rdm." + k);
    int pw = 0, pb = 0, ps = 0, psword = 0; HashSet<string> pstat = [];
    string? lastGcdAbility = null;
    for (var t = 0; t < window * CombatWorld.TicksPerSecond; t++)
    {
        world.Advance();
        var snap = world.Snapshot();
        var self = snap.Actors.Single(a => a.Id == actorId);
        int G(string k) => self.Resources is { } rs && rs.TryGetValue(k, out var x) ? x.Value : 0;
        ResourceSnapshot RS(string k) => self.Resources is { } rs && rs.TryGetValue(k, out var x) ? x : new ResourceSnapshot(0, 0);
        int Stacks(string statusId) => self.EffectStatuses?.Where(s => s.Id == statusId && s.ExpiresAt > snap.Tick).Select(s => s.Stacks).DefaultIfEmpty(0).Max() ?? 0;
        var w = G("whiteMana"); var b = G("blackMana"); var st = G("manaStacks");
        if (w < 0 || w > 100 || b < 0 || b > 100) r.Bad($"K3 tick {snap.Tick} white {w} black {b} outside 0..100");
        if (st < 0 || st > maxStacks) r.Bad($"K3 tick {snap.Tick} manaStacks {st} outside 0..{maxStacks}");
        if (t == 0 && (RS("whiteMana").Maximum != 100 || RS("manaStacks").Maximum != maxStacks)) r.Bad($"K3 gauge maxima {RS("whiteMana").Maximum}/{RS("manaStacks").Maximum} at Lv{level}");
        if (G("whiteLower") != (w < b ? 1 : 0) && snap.Tick > 1) r.Bad($"K3 tick {snap.Tick} whiteLower {G("whiteLower")} but white {w} black {b}");
        if (self.Mana < 0 || self.Mana > self.MaxMana) r.Bad($"K3 tick {snap.Tick} MP {self.Mana}/{self.MaxMana}");
        if (self.Health < 0 || self.Health > self.MaxHealth) r.Bad($"K3 tick {snap.Tick} HP {self.Health}/{self.MaxHealth}");
        foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
            if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) r.Bad($"K3 tick {snap.Tick} resource {name} {res.Value}/{res.Maximum}");
        if (Stacks("dualcast") > 0 && self.InstantCharges == 0) r.Bad($"K6 tick {snap.Tick} dualcast status without an instant charge");
        var cur = (self.EffectStatuses ?? []).Where(s => s.ExpiresAt > snap.Tick).Select(s => s.Id).ToHashSet(StringComparer.Ordinal);

        // actions of this tick; completed actions of this snapshot drive the K5 gauge model
        var used = new List<(string Ability, long Tick)>();
        var completed = new List<AbilityDefinition>();
        foreach (var e in snap.Events.Where(e => e.Sequence > seen))
        {
            seen = e.Sequence;
            if (e.ActorId != actorId) continue;
            if (e.Kind == "cast-cancelled") r.Bad($"K7 tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}");
            if (e.Kind == "limit-break-used") r.Bad($"K2 tick {e.Tick} limit break {e.AbilityId} in the open field");
            if (e.Kind is "cast-completed" or "utility-used" && e.AbilityId is { } done && done.StartsWith("rdm.", StringComparison.Ordinal)) completed.Add(catalog.Ability(done));
            if (who == "ai" && e.Kind is "cast-started" or "utility-used" && e.AbilityId is { } ai && ai.StartsWith("rdm.", StringComparison.Ordinal)) used.Add((ai, snap.Tick));
        }
        if (snap.Tick > 1 && (completed.Count > 0 || w != pw || b != pb || st != ps))
        {
            // K5: replay the completed actions in order on the previous gauges
            int sw = pw, sb = pb, ss = ps, sword = psword;
            foreach (var ab in completed)
            {
                var sidm = SheetAction(ab);
                if (sidm == 7521) sword = 3;
                if (SheetEnchantedCost.TryGetValue(sidm, out var ecost))
                {
                    if (sidm != 16528 && sword > 0) sword--;                  // 魔法劍術: no gauge cost (not for 魔續斬)
                    else { sw = Math.Max(0, sw - ecost); sb = Math.Max(0, sb - ecost); }
                    if (sidm != 16528 && level >= 68) ss = Math.Min(maxStacks, ss + 1);   // Trait 482 (Lv68): each enchanted melee hit adds one 魔元集
                }
                if (sidm is 7525 or 7526) ss = Math.Max(0, ss - 3);
                var (mw, mb) = SheetGain.GetValueOrDefault(sidm);
                sw = Math.Min(100, sw + mw); sb = Math.Min(100, sb + mb);
            }
            if (sw != w || sb != b || ss != st)
                r.Bad($"K5 tick {snap.Tick} gauges white {pw}->{w} black {pb}->{b} stacks {ps}->{st}, model after [{string.Join(",", completed.Select(c => c.Id.Replace("rdm.", "")))}] gives {sw}/{sb}/{ss}");
            var swordNow = Stacks("magicked_swordplay");
            if (swordNow > sword) r.Bad($"K5 tick {snap.Tick} 魔法劍術 stacks {swordNow} exceed the model {sword}");
        }
        if (who == "player" && world.PendingIntent(actorId) is { } intent)
        {
            var (result, _) = world.ConfirmIntent(actorId, intent.AbilityId, intent.TargetId);
            if (!result.Accepted) { r.Bad($"K7 tick {snap.Tick} confirm of {intent.AbilityId} refused: {result.Reason}"); pw = w; pb = b; ps = st; psword = Stacks("magicked_swordplay"); pstat = cur; continue; }
            if (result.Reason == "fizzled") { pw = w; pb = b; ps = st; psword = Stacks("magicked_swordplay"); pstat = cur; continue; }
            used.Add((intent.AbilityId, snap.Tick));
        }
        foreach (var (abilityId, tick) in used)
        {
            var ability = catalog.Ability(abilityId);
            r.Uses.Add(abilityId + "@" + tick);
            counts[abilityId] = counts.GetValueOrDefault(abilityId) + 1;
            if (!owned.Contains(abilityId)) r.Bad($"K2 tick {tick} {abilityId} is not owned");
            if (ability.Category == AbilityCategory.Limit) r.Bad($"K2 tick {tick} limit break {abilityId}");
            var actionId = ability.SourceActionIds.FirstOrDefault();
            var isGcdUse = false;
            if (!sheet.Actions.TryGetValue(actionId, out var rec))
            {
                // Action 37006 (supplement row): GCD with recast 2.5 s, Lv96
                if (supplement.TryGetValue(actionId, out var sup))
                {
                    isGcdUse = true; r.Gcds++;
                    if (sup.GetProperty("unlockLevel").GetInt32() > level) r.Bad($"K2 tick {tick} {abilityId} unlocks above Lv{level}");
                    var recast = (long)Math.Round(sup.GetProperty("recastSeconds").GetDouble() * CombatWorld.TicksPerSecond);
                    if (lastGcd >= 0 && tick - lastGcd < lastGcdRecast - 1) r.Bad($"K4 tick {tick} GCD {abilityId} {tick - lastGcd} ticks after the previous GCD (recast {lastGcdRecast})");
                    lastGcd = tick; lastGcdRecast = Math.Min(recast, 150);
                }
                else r.Info.Add($"{abilityId}: no sheet row");
            }
            else
            {
                if (rec.UnlockLevel > level) r.Bad($"K2 tick {tick} {abilityId} (Action {actionId}) unlocks at Lv{rec.UnlockLevel} > {level}");
                if (rec.UnlockLink > 0 && !interim) r.Bad($"K2 tick {tick} {abilityId} needs quest {rec.UnlockLink}, not completed");
                var recast = (long)Math.Round(rec.RecastSeconds * CombatWorld.TicksPerSecond);
                if (rec.Gcd)
                {
                    isGcdUse = true; r.Gcds++;
                    if (lastGcd >= 0 && tick - lastGcd < lastGcdRecast - 1) r.Bad($"K4 tick {tick} GCD {abilityId} {tick - lastGcd} ticks after the previous GCD (recast {lastGcdRecast})");
                    lastGcd = tick; lastGcdRecast = Math.Min(recast, 150);
                }
                else
                {
                    r.Ogcds++;
                    var charged = Num(ability, "maxCharges") > 1 || AtLevel(ability, "chargesByPermanentLevel", level, 1) > 1 || Flag(ability, "gapCloser") || rec.MaxCharges > 1;
                    recast = (long)Math.Round(AtLevel(ability, "cooldownByPermanentLevel", level, rec.RecastSeconds) * CombatWorld.TicksPerSecond);
                    if (!charged && recast > 0 && lastUse.TryGetValue(actionId, out var prev) && tick - prev < recast - 1)
                        r.Bad($"K4 tick {tick} oGCD {abilityId} reused after {tick - prev} ticks (sheet recast {recast})");
                    if (charged && recast > 0)
                    {   // at most `charges` uses inside any recast-long window
                        var maxCharges = (int)Math.Max(Math.Max(Num(ability, "maxCharges"), AtLevel(ability, "chargesByPermanentLevel", level, 1)), Math.Max(rec.MaxCharges, 1));
                        var hist = chargeUses.TryGetValue(actionId, out var h) ? h : chargeUses[actionId] = [];
                        hist.Add(tick);
                        if (hist.Count > maxCharges && hist[^1] - hist[^(maxCharges + 1)] < recast - 1)
                            r.Bad($"K4 tick {tick} {abilityId}: {maxCharges + 1} uses within {hist[^1] - hist[^(maxCharges + 1)]} ticks (recast {recast}, {maxCharges} charges)");
                    }
                }
                lastUse[actionId] = tick;
            }
            if (Num(ability, "potency") > 0 && !spec.Contains(abilityId))
            {
                if (Flag(ability, "ogcd")) r.Bad($"K8 tick {tick} off-GCD damage action {abilityId} is not in the spec bracket for Lv{level}");
                else r.Info.Add("GCD outside the spec bracket (documented fallback): " + abilityId);
            }
            // K6 rule bookkeeping against the state before this action (previous snapshot)
            var key = abilityId.Replace("rdm.", "");
            if (key is "verflare" or "verholy" && (ps < 3 || level < 68)) r.Bad($"K6 tick {tick} {key} used at {ps} 魔元集");
            if (key == "scorch" && lastGcdAbility is not ("rdm.verflare" or "rdm.verholy")) r.Bad($"K6 tick {tick} scorch after {lastGcdAbility}");
            if (key == "resolution" && lastGcdAbility != "rdm.scorch") r.Bad($"K6 tick {tick} resolution after {lastGcdAbility}");
            if (key == "verfire" && !pstat.Contains("verfire_ready")) r.Bad($"K6 tick {tick} verfire without 赤火焰預備");
            if (key == "verstone" && !pstat.Contains("verstone_ready")) r.Bad($"K6 tick {tick} verstone without 赤巨岩預備");
            if (key == "grand_impact" && !pstat.Contains("grand_impact_ready")) r.Bad($"K6 tick {tick} grand_impact without 顯貴衝擊預備");
            if (key == "vice_of_thorns" && !pstat.Contains("vice_of_thorns_ready")) r.Bad($"K6 tick {tick} vice_of_thorns without 荊棘環繞預備");
            if (key == "prefulgence" && !pstat.Contains("prefulgence_ready")) r.Bad($"K6 tick {tick} prefulgence without 光芒四射預備");
            if (isGcdUse) lastGcdAbility = abilityId;
        }
        pw = w; pb = b; ps = st; psword = Stacks("magicked_swordplay"); pstat = cur;
    }
    if (r.Uses.Count == 0) r.Bad($"K7 no action in {window} s");
    if (level == 100 && who == "player" && interim && !far && window >= 150)
        foreach (var k in aoe ? AoeKeys : StKeys) if (Count(k) == 0) r.Bad($"K9 {k} never used in {window} s at Lv100 ({(aoe ? "aoe" : "st")})");
    if (who == "player" && !aoe && interim && !far && level == 100 && Count("verflare") + Count("verholy") == 0) r.Bad("K9 no finisher used at Lv100");
    return r;
}

static void CopyDir(string from, string to, string[] skip)
{
    Directory.CreateDirectory(to);
    foreach (var f in Directory.GetFiles(from)) File.Copy(f, Path.Combine(to, Path.GetFileName(f)), true);
    foreach (var d in Directory.GetDirectories(from))
        if (!skip.Contains(Path.GetFileName(d))) CopyDir(d, Path.Combine(to, Path.GetFileName(d)), skip);
}

static string FindUp(string from)
{
    for (var d = new DirectoryInfo(from); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, "docs", "MASTER-SPEC-V3.1.md"))) return d.FullName;
    throw new InvalidOperationException("project root not found above " + from);
}

sealed class CaseResult
{
    public int Level { get; init; }
    public int Owned { get; set; }
    public int Gcds { get; set; }
    public int Ogcds { get; set; }
    public List<string> Uses { get; } = [];
    public List<string> Fail { get; } = [];
    public List<string> Info { get; } = [];
    public void Bad(string m) { if (Fail.Count < 40) Fail.Add(m); }
}
