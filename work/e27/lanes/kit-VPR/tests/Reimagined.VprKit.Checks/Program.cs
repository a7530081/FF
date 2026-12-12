// E28 lane kit-VPR checks (engineering only: nothing here is client behaviour or human play).
//
// Drives the planner path the original-client rules host uses (same as tools/suite/tests/route_rotation): RunService { OriginalKitRuns = true } with the
// host's quest data, CombatRules { MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak }, AutoAttacks on, client-timed intents confirmed at
// once, one stationary dummy (single target) or a pack of four (AoE). The VPR data under data/jobs/e28-kits/VPR is overlaid onto a temporary copy of
// data/jobs (nothing in the repo is written): vpr-starter.tier<A|B>.json is appended to the manifest, curated/strategies/spec files go to their
// loader positions. TIER A = unmodified engine; TIER B needs the hooks of HOOKS.md (env VPR_TIER=B).
// Assertions, per level in VPR_LEVELS (default: every bracket start and the bracket ends) and per scenario (single, pack), run twice:
//   L0  the shipped catalog (promotionLevel 80, requiredUnlocks jobquest.70384) and every shipped file load with no error
//   R1  every confirmed action is owned by the run and is not a limit break
//   R2  its sheet row unlocks at or below the level; no VPR row has an UnlockLink quest (so none may be skipped)
//   R3  HP/MP and every generic resource stay within [0, maximum] on every tick; the VPR gauge maxima equal the sheet-derived table per level
//   R4  GCD spacing >= sheet recast (x0.85 while 疾速 is up, tier B); oGCD recast per cooldown group; charged groups never exceed their charges in one recast
//   R5  the confirm is never refused; no cast is cancelled
//   R6  at least one action; R8 deterministic (two runs, same sequence)
//   R7  every off-GCD damage action is in the spec bracket; no GCD outside the bracket (the spec is complete); pack: an AoE-list action is used
//   R9  combo legality: an action with comboAfter follows one of its predecessors as the previous non-combo-preserving weaponskill; gaugeCost paid from a
//       resource that held it; tier B: 疾速 shortens the GCD, 祖靈降臨 is paid by 50 靈力值 or by 祖靈降臨預備
using System.Collections.Concurrent;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? Path.GetFullPath(args[0]) : FindUp(AppContext.BaseDirectory);
var resultPath = args.Length > 1 ? args[1] : null;
var tier = (Environment.GetEnvironmentVariable("VPR_TIER") ?? "A").ToUpperInvariant();
var seconds = int.TryParse(Environment.GetEnvironmentVariable("VPR_SECONDS"), out var s0) && s0 > 0 ? s0 : 70;
var levels = (Environment.GetEnvironmentVariable("VPR_LEVELS") ??
    "1,5,10,15,20,25,29,30,34,35,40,45,49,50,54,55,59,60,64,65,69,70,73,74,75,79,80,81,82,83,84,85,86,87,88,89,90,91,92,95,96,99,100")
    .Split(',', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
var kitDir = Path.Combine(project, "data/jobs/e28-kits/VPR");
var tmpRoot = Path.Combine(Path.GetTempPath(), "vpr-kit-checks-" + Guid.NewGuid().ToString("N")[..8]);
Directory.CreateDirectory(tmpRoot);
var failures = new List<string>();

string BuildJobsDir(string name, bool testVariant)
{
    var dir = Path.Combine(tmpRoot, name);
    CopyDir(Path.Combine(project, "data/jobs"), dir);
    var starter = JsonNode.Parse(File.ReadAllText(Path.Combine(kitDir, $"vpr-starter.tier{tier}.json")))!;
    if (testVariant)
    {   // test-only: a job that CreateCharacter accepts (the shipped job needs the 70384 quest flag and a Lv80 start, which RunService.UnlockJob cannot give)
        var job = starter["jobs"]![0]!.AsObject();
        job["promotionLevel"] = 1;
        job["requiredUnlocks"] = new JsonArray();
    }
    Directory.CreateDirectory(Path.Combine(dir, "e28-kits/VPR"));
    File.WriteAllText(Path.Combine(dir, "e28-kits/VPR", $"vpr-starter.tier{tier}.json"), starter.ToJsonString());   // the literal path of HOOKS.md step 1
    var manifestPath = Path.Combine(dir, "catalog-manifest.json");
    var manifest = JsonNode.Parse(File.ReadAllText(manifestPath))!;
    manifest["files"]!.AsArray().Add($"e28-kits/VPR/vpr-starter.tier{tier}.json");
    File.WriteAllText(manifestPath, manifest.ToJsonString());
    File.Copy(Path.Combine(kitDir, "curated.vpr.json"), Path.Combine(dir, "curated/vpr.json"), true);
    File.Copy(Path.Combine(kitDir, "curated.vpr.kit.json"), Path.Combine(dir, "curated/vpr.kit.json"), true);
    File.Copy(Path.Combine(kitDir, testVariant ? "strategies.vpr.from-lv1.json" : "strategies.vpr.json"), Path.Combine(dir, "strategies/vpr.json"), true);
    File.Copy(Path.Combine(kitDir, "spec-rotations.vpr.json"), Path.Combine(dir, "spec-rotations/vpr.json"), true);
    return dir;
}
static void CopyDir(string from, string to)
{
    Directory.CreateDirectory(to);
    foreach (var f in Directory.GetFiles(from)) File.Copy(f, Path.Combine(to, Path.GetFileName(f)), true);
    foreach (var d in Directory.GetDirectories(from)) CopyDir(d, Path.Combine(to, Path.GetFileName(d)));
}

Console.WriteLine($"vpr-kit-checks: tier {tier}, {levels.Length} levels, {seconds} s per run, project {project}");
// ---- L0: the shipped catalog loads
try
{
    var real = JobData.LoadManifest(BuildJobsDir("real", false));
    var vpr = real.Job("VPR");
    Console.WriteLine($"PASS L0 shipped catalog loads: VPR promotionLevel {vpr.PromotionLevel}, requiredUnlocks [{string.Join(",", vpr.RequiredUnlocks)}], {vpr.AllowedSkillIds.Count} abilities");
}
catch (Exception e)
{
    failures.Add("L0 " + e.GetType().Name + ": " + e.Message.Split('\n')[0]);
    Console.WriteLine("FAIL L0 " + failures[^1]);
    foreach (var err in (e as JobDataException)?.Errors.Take(60) ?? []) Console.WriteLine("     " + err);
    Finish(); return 1;
}

var jobsDir = BuildJobsDir("test", true);
var catalog = JobData.LoadManifest(jobsDir);
var quests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json"));
var sheet = GeneratedJob.Read(Path.Combine(project, "data/jobs/generated/vpr/actions.json"));
var job = catalog.Job("VPR");
var sheetLevels = sheet.Actions.Values.Where(a => a.UnlockLevel > 0).Select(a => a.UnlockLevel).ToArray();

// sheet-derived gauge maxima (TC tooltips: Action 34620 追加效果：飛蛇之魂 最大階數 2 / 3, Action 34626 追加效果：4階 / 5階祖靈力, 靈力值50點 cost)
(int Offering, int Coil, int Tribute) Expected(int level) => (level >= 90 ? 100 : 0, level >= 88 ? 3 : level >= 82 ? 2 : 0, level >= 96 ? 5 : level >= 90 ? 4 : 0);

SpecBracketInfo? Spec(int level)
{
    using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobsDir, "spec-rotations/vpr.json")));
    foreach (var b in doc.RootElement.GetProperty("brackets").EnumerateArray())
    {
        if (b.GetProperty("fromLevel").GetInt32() > level || b.GetProperty("toLevel").GetInt32() < level) continue;
        var info = new SpecBracketInfo();
        foreach (var key in new[] { "st", "ogcd", "aoe" })
            if (b.TryGetProperty(key, out var list) && list.ValueKind == JsonValueKind.Array)
                foreach (var e in list.EnumerateArray()) { var id = e.GetProperty("do").GetString()!; info.All.Add(id); if (key == "aoe") info.Aoe.Add(id); }
        return info;
    }
    return null;
}

var cases = levels.SelectMany(l => new[] { (Level: l, Pack: false) }.Concat(l >= 25 ? new[] { (Level: l, Pack: true) } : [])).ToList();
var results = new ConcurrentDictionary<string, CaseResult>();
Parallel.ForEach(cases, new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Environment.ProcessorCount / 2) }, c =>
{
    CaseResult r;
    try
    {
        var a = RunCase(c.Level, c.Pack, "a");
        var b = RunCase(c.Level, c.Pack, "b");
        r = a;
        if (!a.Uses.SequenceEqual(b.Uses)) r.Bad($"R8 not deterministic: {a.Uses.Count} vs {b.Uses.Count} uses");
    }
    catch (Exception e) { r = new CaseResult { Level = c.Level, Pack = c.Pack }; r.Bad("exception: " + e.GetType().Name + ": " + e.Message.Split('\n')[0]); }
    results[(c.Pack ? "pack " : "single ") + "L" + c.Level] = r;
});
var failed = 0;
foreach (var c in cases)
{
    var r = results[(c.Pack ? "pack " : "single ") + "L" + c.Level];
    var head = $"{(c.Pack ? "pack  " : "single")} L{c.Level}: owned {r.Owned}, actions {r.Uses.Count} (gcd {r.Gcds}, ogcd {r.Ogcds}), first {string.Join(" ", r.Uses.Take(5).Select(u => u.Split('@')[0].Replace("vpr.", "")))}";
    if (r.Fail.Count == 0) Console.WriteLine("PASS " + head); else { failed++; Console.WriteLine("FAIL " + head); foreach (var f in r.Fail.Take(6)) Console.WriteLine("     " + f); }
    foreach (var i in r.Info.Take(2)) Console.WriteLine("     INFO " + i);
}
Console.WriteLine($"VPR KIT tier {tier}: {cases.Count - failed}/{cases.Count} cases");
if (resultPath is not null)
{
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(resultPath))!);
    File.WriteAllText(resultPath, JsonSerializer.Serialize(new
    {
        tier, seconds, levels, passed = cases.Count - failed, failed,
        cases = cases.Select(c => results[(c.Pack ? "pack " : "single ") + "L" + c.Level]).Select(r => new { r.Level, r.Pack, r.Owned, r.Gcds, r.Ogcds, uses = r.Uses, names = r.Names, fail = r.Fail, info = r.Info })
    }, new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
}
Finish();
return failed == 0 ? 0 : 1;

void Finish() { try { Directory.Delete(tmpRoot, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }

CaseResult RunCase(int level, bool pack, string tag)
{
    var r = new CaseResult { Level = level, Pack = pack };
    var dir = Path.Combine(tmpRoot, $"run-{level}-{(pack ? "p" : "s")}-{tag}");
    Directory.CreateDirectory(dir);
    var n = 0;
    const string owner = "vpr-owner", id = "vpr-actor";
    Operation Op(string what) => new(what + "-" + ++n, owner, id);
    using var runs = new RunService(catalog, Path.Combine(dir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true };
    runs.AttachQuests(quests, shops);
    runs.CreateCharacter(Op("create"), "VPR", "Vpr");
    if (level > 1) runs.GrantCareerExperience(Op("exp"), "VPR", 50L * level * (level - 1));
    var build = catalog.Builds.First(b => b.JobIds.Contains("VPR")).Id;
    var view = runs.EnterFieldRun(Op("field"), "field.vpr", build, 0x5eed1234UL);
    var run = view.Run!;
    if (runs.PermanentLevel(view.Career, "VPR") != level || run.PermanentLevelAtEntry != level) r.Bad($"setup: career {runs.PermanentLevel(view.Career, "VPR")}, run {run.PermanentLevelAtEntry}, wanted {level}");
    r.Owned = run.Abilities.Count;
    var owned = run.Abilities.Keys.ToHashSet(StringComparer.Ordinal);
    foreach (var abilityId in owned)
    {
        var ability = catalog.Ability(abilityId);
        var src = ability.SourceActionIds.FirstOrDefault();
        if (src > 0 && sheet.Actions.TryGetValue(src, out var row))
        {
            if (row.UnlockLevel > level) r.Bad($"R2 owned {abilityId} (Action {src}) unlocks at Lv{row.UnlockLevel} > {level}");
            if (row.UnlockLink > 0) r.Bad($"R2 owned {abilityId} has UnlockLink {row.UnlockLink}");
        }
    }
    // every sheet row of the job at or below the level that the catalog implements must be owned (nothing silently missing)
    foreach (var ab in catalog.Abilities.Where(a => a.JobIds.Contains("VPR") && a.MinPermanentLevel <= level))
        if (!owned.Contains(ab.Id)) r.Bad($"R1b {ab.Id} (Lv{ab.MinPermanentLevel}) is implemented but not in the original kit at Lv{level}");

    var rules = new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true);
    var enemies = new List<EnemyDefinition>();
    var spots = pack ? new[] { (0.0, 10.0), (1.5, 10.0), (-1.5, 10.0), (0.0, 11.5) } : new[] { (0.0, 10.0) };
    for (var i = 0; i < spots.Length; i++)
        enemies.Add(new EnemyDefinition("dummy" + i, "Suite dummy " + i, new CombatPoint(spots[i].Item1, spots[i].Item2), 50_000_000, true, 100, Attacks: []));
    var world = new CombatWorld(catalog, new EncounterDefinition("vpr-kit", "VPR dummy", enemies), rules: rules) { AutoAttacks = true, LimitBreakArea = false };
    var (standOff, _, _) = Bridge.RangeForJob(catalog, "VPR");
    world.AddActor(id, run, new CombatPoint(0, 10 - standOff), false, 0, 0, 0, 0, true);
    world.SetAutoCast(id, view.Career.AutoBattle);
    world.SetClientTimed(id, true);
    world.SetTarget(id, "dummy0");
    var spec = Spec(level);
    if (spec is null) r.Bad("no spec bracket for the level");

    long seen = 0, lastGcd = -1; double lastGcdRecast = 0;
    var lastGroupUse = new Dictionary<int, long>();
    var groupUses = new Dictionary<int, List<long>>();
    string? prevCombo = null; long comboUntil = 0;
    var aoeUsed = false;
    var boostNow = new Dictionary<string, bool>(StringComparer.Ordinal);
    var hitsBoosted = new Dictionary<string, List<int>>(StringComparer.Ordinal);
    var hitsPlain = new Dictionary<string, List<int>>(StringComparer.Ordinal);
    var fallback = new Dictionary<string, int>(StringComparer.Ordinal);
    var exp = Expected(level);
    for (var t = 0; t < seconds * CombatWorld.TicksPerSecond; t++)
    {
        world.Advance();
        var snap = world.Snapshot();
        var self = snap.Actors.Single(a => a.Id == id);
        foreach (var e in snap.Events.Where(e => e.Sequence > seen))
        {
            seen = e.Sequence;
            if (e.ActorId != id) continue;
            if (e.Kind == "cast-cancelled") r.Bad($"R5 tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}");
            if (e.Kind == "limit-break-used") r.Bad($"R1 tick {e.Tick} limit break {e.AbilityId}");
            if (e.Kind == "damage" && e.AbilityId is { } hitAbility && e.TargetId == "dummy0" && boostNow.TryGetValue(hitAbility, out var wasBoosted))
                (wasBoosted ? hitsBoosted : hitsPlain).TryAdd(hitAbility, []);
            if (e.Kind == "damage" && e.AbilityId is { } hitAbility2 && e.TargetId == "dummy0" && boostNow.TryGetValue(hitAbility2, out var wb2))
                (wb2 ? hitsBoosted : hitsPlain)[hitAbility2].Add(e.Amount);
        }
        if (self.Mana < 0 || self.Mana > self.MaxMana) r.Bad($"R3 tick {snap.Tick} MP {self.Mana}/{self.MaxMana}");
        if (self.Health < 0 || self.Health > self.MaxHealth) r.Bad($"R3 tick {snap.Tick} HP {self.Health}/{self.MaxHealth}");
        foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
            if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) r.Bad($"R3 tick {snap.Tick} resource {name} {res.Value}/{res.Maximum}");
        if (t == 5)
        {
            var res = self.Resources ?? new Dictionary<string, ResourceSnapshot>();
            int Max(string k) => res.TryGetValue(k, out var v) ? v.Maximum : 0;
            if (Max("vpr_offering") != exp.Offering || Max("vpr_coil") != exp.Coil || Max("vpr_tribute") != exp.Tribute)
                r.Bad($"R3 gauge maxima 靈力值/飛蛇之魂/祖靈力 {Max("vpr_offering")}/{Max("vpr_coil")}/{Max("vpr_tribute")} != sheet table {exp.Offering}/{exp.Coil}/{exp.Tribute} at Lv{level}");
        }
        if (world.PendingIntent(id) is not { } intent) continue;
        var ability = catalog.Ability(intent.AbilityId);
        var actionId = ability.SourceActionIds.FirstOrDefault();
        var row = actionId > 0 && sheet.Actions.TryGetValue(actionId, out var rr) ? rr : null;
        var before = (self.Resources ?? new Dictionary<string, ResourceSnapshot>()).ToDictionary(p => p.Key, p => p.Value.Value);
        var swift = self.EffectStatuses?.Any(s => s.Id == "vpr_swiftscaled") == true;
        var readyReawaken = self.EffectStatuses?.Any(s => s.Id == "vpr_ready_reawaken") == true;
        if (ability.Gameplay.TryGetProperty("vprBoostStatus", out var boostStatus))
            boostNow[intent.AbilityId] = self.EffectStatuses?.Any(s => s.Id == boostStatus.GetString()) == true;
        if (ability.Gameplay.TryGetProperty("requiresStatus", out var reqSt) && reqSt.ValueKind == JsonValueKind.String
            && self.EffectStatuses?.Any(s => s.Id == reqSt.GetString() || s.Name == reqSt.GetString()) != true)
            r.Bad($"R9 tick {snap.Tick} {intent.AbilityId} confirmed without its requiresStatus {reqSt.GetString()}");
        var (result, _) = world.ConfirmIntent(id, intent.AbilityId, intent.TargetId);
        if (!result.Accepted) { r.Bad($"R5 tick {snap.Tick} confirm of {intent.AbilityId} refused: {result.Reason}"); continue; }
        if (result.Reason == "fizzled") continue;
        r.Uses.Add(intent.AbilityId + "@" + snap.Tick);
        r.Names.Add(ability.Name);
        if (!owned.Contains(intent.AbilityId)) r.Bad($"R1 tick {snap.Tick} {intent.AbilityId} is not owned by the run");
        if (ability.Category == AbilityCategory.Limit) r.Bad($"R1 tick {snap.Tick} limit break {intent.AbilityId}");
        if (row is null) { r.Info.Add($"{intent.AbilityId}: no sheet row"); continue; }
        if (row.UnlockLevel > level) r.Bad($"R2 tick {snap.Tick} {intent.AbilityId} unlocks at Lv{row.UnlockLevel} > {level}");
        // R9 gaugeCost
        if (ability.Gameplay.TryGetProperty("gaugeCost", out var cost))
            foreach (var p in cost.EnumerateObject())
                if (before.GetValueOrDefault(p.Name) < p.Value.GetInt32()) r.Bad($"R9 tick {snap.Tick} {intent.AbilityId} paid {p.Value.GetInt32()} {p.Name} with {before.GetValueOrDefault(p.Name)}");
        if (tier == "B" && ability.Gameplay.TryGetProperty("vprCostWaiver", out var waiver))
        {
            var g = waiver.GetProperty("gauge").GetString()!;
            if (!readyReawaken && before.GetValueOrDefault(g) < waiver.GetProperty("amount").GetInt32()) r.Bad($"R9 tick {snap.Tick} {intent.AbilityId} without {waiver.GetProperty("amount").GetInt32()} {g} or the ready status");
        }
        // R9 combo legality (the engine's native combo: previous non-preserving weaponskill inside the window)
        if (ability.Gameplay.TryGetProperty("comboAfter", out var after))
        {
            var preds = after.ValueKind == JsonValueKind.Array ? after.EnumerateArray().Select(x => x.GetString()!).ToArray() : [after.GetString()!];
            if (prevCombo is null || snap.Tick > comboUntil || !preds.Contains(prevCombo)) r.Bad($"R9 tick {snap.Tick} {intent.AbilityId} after {prevCombo ?? "nothing"} (needs {string.Join("/", preds)})");
        }
        if (row.Gcd && ability.Gameplay.TryGetProperty("weaponskill", out _) && !row.PreservesCombo) { prevCombo = intent.AbilityId; comboUntil = snap.Tick + 30 * CombatWorld.TicksPerSecond; }
        // R4
        if (row.Gcd)
        {
            r.Gcds++;
            var recast = (row.MaxCharges > 1 ? 2.5 : row.RecastSeconds) * (tier == "B" && swift ? 0.85 : 1.0);   // a charged GCD's sheet recast (40 s) is the charge time; the GCD length itself is not in the sheet: engine default 2.5 s (INFERRED, STATUS.md)
            if (lastGcd >= 0 && snap.Tick - lastGcd < Math.Round(lastGcdRecast * CombatWorld.TicksPerSecond) - 1)
                r.Bad($"R4 tick {snap.Tick} GCD {intent.AbilityId} {snap.Tick - lastGcd} ticks after the previous GCD (expected {Math.Round(lastGcdRecast * CombatWorld.TicksPerSecond)})");
            lastGcd = snap.Tick; lastGcdRecast = recast;
            if (row.MaxCharges > 1 && row.CooldownGroup > 0) Charged(row, snap.Tick, r, groupUses);
        }
        else
        {
            r.Ogcds++;
            var recast = (long)Math.Round(row.RecastSeconds * CombatWorld.TicksPerSecond);
            if (row.MaxCharges > 1) Charged(row, snap.Tick, r, groupUses);
            else if (row.CooldownGroup > 0 && recast > 0)
            {
                if (lastGroupUse.TryGetValue(row.CooldownGroup, out var prev) && snap.Tick - prev < recast - 1)
                    r.Bad($"R4 tick {snap.Tick} oGCD {intent.AbilityId} reused group {row.CooldownGroup} after {snap.Tick - prev} ticks (recast {recast})");
                lastGroupUse[row.CooldownGroup] = snap.Tick;
            }
        }
        // R7
        if (spec is not null)
        {
            if (spec.Aoe.Contains(intent.AbilityId) && pack) aoeUsed = true;
            if (!spec.All.Contains(intent.AbilityId))
            {
                if (!row.Gcd && ability.Gameplay.TryGetProperty("potency", out _)) r.Bad($"R7 tick {snap.Tick} off-GCD damage action {intent.AbilityId} is not in the spec bracket for Lv{level}");
                else if (row.Gcd) fallback[intent.AbilityId] = fallback.GetValueOrDefault(intent.AbilityId) + 1;
            }
        }
    }
    if (tier == "B")
        foreach (var (aid, plain) in hitsPlain.Where(p => hitsBoosted.ContainsKey(p.Key)))
        {   // R10 the boost raises the hit: boosted/plain damage >= 0.8 x (potency + bonus) / potency (positional and 猛襲 noise stay below that margin)
            var ab = catalog.Ability(aid);
            var pot = Num(ab, "potency"); var bonus = Num(ab, "vprBoostBonus");
            double Median(List<int> l) { var o = l.OrderBy(x => x).ToList(); return o[o.Count / 2]; }
            var ratio = Median(hitsBoosted[aid]) / Median(plain);
            if (pot > 0 && ratio < 0.8 * (pot + bonus) / pot) r.Bad($"R10 {aid}: boosted/plain damage {ratio:F2} < {0.8 * (pot + bonus) / pot:F2} (potency {pot}, bonus {bonus})");
            else r.Info.Add($"R10 {aid}: boosted/plain {ratio:F2} (potency {pot} +{bonus})");
        }
    foreach (var (fid, count) in fallback) r.Bad($"R7 GCD {fid} x{count} used outside the spec bracket (the previous-planner fallback fired)");
    if (r.Uses.Count == 0) r.Bad($"R6 no action in {seconds} s");
    if (pack && spec is { Aoe.Count: > 0 } && !aoeUsed) r.Bad("R7 pack: no AoE-list action was used against four targets within 5 m");
    return r;
}

static double Num(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;

// R4 charged groups: at most MaxCharges uses inside one full recast window (the sheet recast is the time to regain one charge)
static void Charged(GeneratedAction row, long tick, CaseResult r, Dictionary<int, List<long>> groupUses)
{
    var list = groupUses.TryGetValue(row.CooldownGroup, out var l) ? l : groupUses[row.CooldownGroup] = [];
    list.Add(tick);
    var window = (long)Math.Round(row.RecastSeconds * CombatWorld.TicksPerSecond) * row.MaxCharges;
    // uses of the shared group inside any window of (charges x recast) are at most charges + 1 only when the first use started with full charges: count strictly
    var recent = list.Count(u => tick - u < (long)Math.Round(row.RecastSeconds * CombatWorld.TicksPerSecond));
    if (recent > row.MaxCharges) r.Bad($"R4 tick {tick} charged group {row.CooldownGroup}: {recent} uses inside one recast of {row.RecastSeconds} s (charges {row.MaxCharges})");
}

static string FindUp(string from)
{
    for (var d = new DirectoryInfo(from); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, "docs", "MASTER-SPEC-V3.1.md"))) return d.FullName;
    throw new InvalidOperationException("project root not found above " + from);
}

sealed class SpecBracketInfo { public HashSet<string> All { get; } = new(StringComparer.Ordinal); public HashSet<string> Aoe { get; } = new(StringComparer.Ordinal); }

sealed class CaseResult
{
    public int Level { get; init; }
    public bool Pack { get; init; }
    public int Owned { get; set; }
    public int Gcds { get; set; }
    public int Ogcds { get; set; }
    public List<string> Uses { get; } = [];
    public List<string> Names { get; } = [];
    public List<string> Fail { get; } = [];
    public List<string> Info { get; } = [];
    public void Bad(string m) { if (Fail.Count < 40) Fail.Add(m); }
}
