// tools/suite route-rotation checks (work/e27/suite/README.md). Engineering check only: nothing here is client or human-play evidence.
//
// Why: the JobSim rotation/roles/starters goldens use Golden.FullKit and the default CombatRules (SpecRotations=false), so they freeze the
// E21 planner, not the automatic casting the original-client rules host runs (work/e27/test-audit.md 3.2). This program drives the host's
// path instead, for every starting class the catalogue allows (RunService.CreateCharacter rule) at a few levels:
//   * kit:    RunService { OriginalKitRuns = true } with the host's quest data attached (QuestLockInterim default as in the host),
//             CreateCharacter + GrantCareerExperience to the level + EnterFieldRun with the first build of the job (FieldWorld.BuildFor);
//   * rules:  new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true), AutoAttacks on,
//             LimitBreakArea off (FieldWorld.Start in the open field, Program.cs defaults: OF_MOVING_HARDCAST!=1, OF_SPEC_ROTATION!=0);
//   * player: AutoCast = Career.AutoBattle, client-timed (Bridge turns it on for the player); every cast-intent is confirmed at once with
//             ConfirmIntent (a zero-latency client), stand-off from Bridge.RangeForJob; one stationary non-attacking dummy.
// Assertions use only facts from local data and the existing rules (no invented best rotation):
//   R1 every confirmed action is owned by the run (run.Abilities) and is not a limit break (no LB in the open field);
//   R2 its TC Action row (data/jobs/generated/<job>/actions.json, the local sheet export) unlocks at or below the level, and a quest-locked
//      row (UnlockLink) is used only while that quest is not reachable on this route (the host's interim rule; no quest is completed here);
//   R3 MP at the confirm is at least the action's MP cost (snapshot SkillManaCosts); MP, HP, element/heart/soul/polyglot counters and every
//      generic resource stay within [0, maximum] on every tick;
//   R4 enforce the TC global interval (including PGL leveled traits), separately from ACN 25800's personal cooldown
//      and single-charge oGCD recasts. Allow one tick of tolerance on each clock;
//   R5 the confirm is never refused (an intent the rules offered must be startable) and no cast is cancelled;
//   R6 at least one action in the window (the automatic casting acts against a dummy in reach);
//   R7 where data/jobs/spec-rotations/<job>.json has a bracket for the level, every off-GCD damage action used is one of that bracket's
//      entries (SpecRotation.cs: "the spec owns burst and oGCD damage when it covers the level"); this fails when SpecRotations does not
//      drive the choice (SUITE_ROTATION_SPEC=0 shows ACN Fester). A GCD outside the bracket is the documented fallback ("when no GCD entry
//      fires the previous planner runs") and is reported as INFO with its count, not as a failure;
//   R8 the same scenario run twice gives the same action sequence (deterministic rules).
// Usage: Reimagined.RouteRotation <project-root> [<result.json>]   env SUITE_ROTATION_SECONDS (default 40), SUITE_ROTATION_LEVELS (default 1,10,20,30,50)
using System.Collections.Concurrent;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? Path.GetFullPath(args[0]) : FindUp(AppContext.BaseDirectory);
var resultPath = args.Length > 1 ? args[1] : null;
var seconds = int.TryParse(Environment.GetEnvironmentVariable("SUITE_ROTATION_SECONDS"), out var s0) && s0 > 0 ? s0 : 40;
var levels = (Environment.GetEnvironmentVariable("SUITE_ROTATION_LEVELS") ?? "1,10,20,30,50").Split(',', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
var jobsDir = Path.Combine(project, "data/jobs");
var catalog = JobData.LoadManifest(jobsDir);
var questData = Path.Combine(project, "data/original-client/quests/playable.json");
var quests = QuestCatalog.Load(questData);
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json"));

// the local sheet export, per job folder
var sheets = new Dictionary<string, GeneratedJob>(StringComparer.OrdinalIgnoreCase);
foreach (var dir in Directory.GetDirectories(Path.Combine(jobsDir, "generated")))
    if (File.Exists(Path.Combine(dir, "actions.json"))) sheets[Path.GetFileName(dir)] = GeneratedJob.Read(Path.Combine(dir, "actions.json"));
GeneratedAction? Sheet(JobDefinition job, int actionId)
{
    foreach (var j in new[] { job.Id, job.BaseJobId }.OfType<string>())
        if (sheets.TryGetValue(j, out var g) && g.Actions.TryGetValue(actionId, out var a)) return a;
    foreach (var g in sheets.Values) if (g.Actions.TryGetValue(actionId, out var a)) return a;   // role actions live in every job file
    return null;
}
static double Num(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;

// spec brackets: (job, level) -> set of ability ids the bracket may choose
HashSet<string>? SpecSet(string jobId, int level)
{
    var path = Path.Combine(jobsDir, "spec-rotations", jobId.ToLowerInvariant() + ".json");
    if (!File.Exists(path)) return null;
    using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
    foreach (var b in doc.RootElement.GetProperty("brackets").EnumerateArray())
    {
        if (b.GetProperty("fromLevel").GetInt32() > level || b.GetProperty("toLevel").GetInt32() < level) continue;
        var set = new HashSet<string>(StringComparer.Ordinal);
        foreach (var key in new[] { "st", "solo", "aoe", "ogcd", "soloOgcd" })
            if (b.TryGetProperty(key, out var list) && list.ValueKind == JsonValueKind.Array)
                foreach (var e in list.EnumerateArray())
                    if (e.TryGetProperty("do", out var d) && d.GetString() is { } id) set.Add(id);
        return set;
    }
    return null;
}

// Read TC directly: GeneratedAction does not carry the category or both cooldown groups.
// Keep these expectations independent from the combat kit, planner and curated overrides.
using var pglTraits = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobsDir, "generated/pgl/traits.json")));
var speed = pglTraits.RootElement.GetProperty("traits").EnumerateArray()
    .Where(t => t.GetProperty("id").GetInt32() is 364 or 365)
    .ToDictionary(t => t.GetProperty("id").GetInt32(), t =>
    {
        var row = t.GetProperty("sheet");
        if (row.GetProperty("classJobId").GetInt32() != 2 || row.GetProperty("quest").ValueKind != JsonValueKind.Null)
            throw new InvalidDataException("R4 PGL speed trait class/quest changed");
        var effect = t.GetProperty("parsed").GetProperty("items").EnumerateArray().Single(x => x.GetProperty("kind").GetString() == "percentEffect");
        return (Level: row.GetProperty("level").GetInt32(), Percent: effect.GetProperty("percent").GetInt32());
    });
if (speed[364] != (1, 5) || speed[365] != (20, 10))
    throw new InvalidDataException("R4 review TC PGL traits 364/365");
using var pglActions = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobsDir, "generated/pgl/actions.json")));
var weaponskills = pglActions.RootElement.GetProperty("actions").EnumerateArray()
    .Where(a => a.GetProperty("sheet").GetProperty("gcd").GetBoolean() &&
                a.GetProperty("sheet").GetProperty("actionCategory").GetProperty("id").GetInt32() == 3)
    .ToDictionary(a => a.GetProperty("id").GetInt32(), a => a.GetProperty("sheet").GetProperty("recastSeconds").GetDecimal());

using var acnActions = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobsDir, "generated/acn/actions.json")));
var spells = acnActions.RootElement.GetProperty("actions").EnumerateArray()
    .Where(a => a.GetProperty("id").GetInt32() is 163 or 25798 or 25800)
    .ToDictionary(a => a.GetProperty("id").GetInt32(), a => a.GetProperty("sheet"));
foreach (var (id, name) in new[] { (25798, "acn.summon_carbuncle"), (25800, "acn.aethercharge") })
    if (catalog.Ability(name).SourceActionIds.FirstOrDefault() != id)
        throw new InvalidDataException($"R4 {name} must point to TC Action {id}");
foreach (var id in new[] { 163, 25798, 25800 })
{
    var row = spells[id];
    if (!row.GetProperty("gcd").GetBoolean() || row.GetProperty("actionCategory").GetProperty("id").GetInt32() != 2 ||
        row.GetProperty("cooldownGroup").GetInt32() != (id == 25800 ? 10 : 58) ||
        (id == 25800 ? row.GetProperty("additionalCooldownGroup").GetInt32() != 58 : row.GetProperty("additionalCooldownGroup").ValueKind != JsonValueKind.Null) ||
        row.GetProperty("recastSeconds").GetDecimal() != (id == 25800 ? 60m : 2.5m) || row.GetProperty("maxCharges").GetInt32() > 1)
        throw new InvalidDataException($"R4 review TC ACN Action {id} cooldown groups");
}
long Ticks(JsonElement row) => (long)Math.Round(row.GetProperty("recastSeconds").GetDecimal() * CombatWorld.TicksPerSecond);
var acnGlobal = Ticks(spells[25798]); // group 58, cross-checked against Ruin; 25800's own recast belongs to group 10
var acnPersonal = Ticks(spells[25800]);

long GlobalTicks(string job, int level, int action, long raw)
{
    if (job == "ACN" && action is 25798 or 25800) return acnGlobal;
    if (job != "PGL" || !weaponskills.TryGetValue(action, out var secondsBase)) return raw;
    // Trait 365 replaces 364; MNK's next tier does not apply to PGL.
    var reduction = speed.Values.Where(x => x.Level <= level).OrderBy(x => x.Level).LastOrDefault().Percent;
    return (long)Math.Round(secondsBase * CombatWorld.TicksPerSecond * (100 - reduction) / 100m, MidpointRounding.ToEven);
}

static bool Early(long elapsed, long required) => elapsed < required - 1;
foreach (var (lv, expected) in new[] { (19, 142), (20, 135), (40, 135) })
{
    var ticks = GlobalTicks("PGL", lv, 53, 150);
    if (ticks != expected || !Early(expected - 2, ticks) || Early(expected - 1, ticks) || GlobalTicks("PGL", lv, 36940, 60) != 60)
        throw new InvalidDataException($"R4 PGL L{lv} speed/tolerance boundary failed");
}
if (GlobalTicks("ACN", 10, 25798, 150) != 150 || GlobalTicks("ACN", 10, 25800, acnPersonal) != 150 ||
    !Early(148, acnGlobal) || Early(149, acnGlobal) || acnPersonal != 3600 || !Early(3598, acnPersonal) || Early(3599, acnPersonal))
    throw new InvalidDataException("R4 ACN shared/personal cooldown boundary failed");
Console.WriteLine("R4 TC checks passed: PGL L19/20/40, ACN 25798/25800 shared and personal clocks, -2 rejected/-1 allowed");

var starting = catalog.Jobs.Where(j => j.BaseJobId is null && j.PromotionLevel <= 1 && j.RequiredUnlocks.Count == 0)
    .Select(j => j.Id).OrderBy(x => x, StringComparer.Ordinal).ToList();
Console.WriteLine($"route-rotation: starting classes (RunService.CreateCharacter rule) {string.Join(",", starting)}; levels {string.Join(",", levels)}; {seconds} s each, twice");
var cases = starting.SelectMany(j => levels.Select(l => (Job: j, Level: l))).ToList();
var results = new ConcurrentDictionary<string, CaseResult>();
var tmpRoot = Path.Combine(Path.GetTempPath(), "suite-route-rotation-" + Guid.NewGuid().ToString("N")[..8]);
Directory.CreateDirectory(tmpRoot);
try
{
    Parallel.ForEach(cases, new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Environment.ProcessorCount / 2) }, c =>
    {
        CaseResult r;
        try
        {
            var a = RunCase(c.Job, c.Level, "a");
            var b = RunCase(c.Job, c.Level, "b");
            r = a;
            if (!a.Uses.SequenceEqual(b.Uses)) r.Bad($"R8 not deterministic: run 1 {a.Uses.Count} uses, run 2 {b.Uses.Count}; first difference at #{a.Uses.Zip(b.Uses).TakeWhile(p => p.First == p.Second).Count()}");
        }
        catch (Exception e) { r = new CaseResult { Job = c.Job, Level = c.Level }; r.Bad("exception: " + e.GetType().Name + ": " + e.Message.Split('\n')[0]); }
        results[c.Job + " L" + c.Level] = r;
    });
}
finally { try { Directory.Delete(tmpRoot, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }

var failed = 0;
foreach (var c in cases)
{
    var r = results[c.Job + " L" + c.Level];
    var head = $"{c.Job} L{c.Level}: owned {r.Owned}, actions {r.Uses.Count} (gcd {r.Gcds}), spec {(r.SpecCovered ? "bracket" : "none")}, ogcd {r.Ogcds}, first {string.Join(" ", r.Uses.Take(6).Select(u => u.Split('@')[0]))}";
    if (r.Fail.Count == 0) Console.WriteLine("PASS " + head);
    else { failed++; Console.WriteLine("FAIL " + head); foreach (var f in r.Fail.Take(6)) Console.WriteLine("     " + f); }
    foreach (var i in r.Info.Take(3)) Console.WriteLine("     INFO " + i);
}
Console.WriteLine($"ROUTE ROTATION {cases.Count - failed}/{cases.Count}");
if (resultPath is not null)
{
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(resultPath))!);
    File.WriteAllText(resultPath, JsonSerializer.Serialize(new
    {
        seconds, levels, starting, passed = cases.Count - failed, failed,
        cases = cases.Select(c => results[c.Job + " L" + c.Level]).Select(r => new { r.Job, r.Level, r.Owned, r.SpecCovered, r.Gcds, r.Ogcds, uses = r.Uses, fail = r.Fail, info = r.Info })
    }, new JsonSerializerOptions { WriteIndented = true }));
}
return failed == 0 ? 0 : 1;

CaseResult RunCase(string jobId, int level, string tag)
{
    var r = new CaseResult { Job = jobId, Level = level };
    var job = catalog.Job(jobId);
    var dir = Path.Combine(tmpRoot, $"{jobId}-{level}-{tag}");
    Directory.CreateDirectory(dir);
    var n = 0;
    const string owner = "suite-owner", id = "suite-rotation";
    Operation Op(string what) => new(what + "-" + ++n, owner, id);
    using var runs = new RunService(catalog, Path.Combine(dir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true };
    runs.AttachQuests(quests, shops);
    runs.CreateCharacter(Op("create"), jobId, "Suite");
    if (level > 1) runs.GrantCareerExperience(Op("exp"), jobId, 50L * level * (level - 1));   // sum of CareerExperienceToNext(1..level-1)
    var build = catalog.Builds.First(b => b.JobIds.Contains(jobId)).Id;                     // FieldWorld.BuildFor without a remembered build
    var view = runs.EnterFieldRun(Op("field"), "field.suite", build, 0x5eed1234UL);
    var run = view.Run!;
    if (runs.PermanentLevel(view.Career, jobId) != level || run.PermanentLevelAtEntry != level)
        r.Bad($"setup: career level {runs.PermanentLevel(view.Career, jobId)}, run level {run.PermanentLevelAtEntry}, wanted {level}");
    if (!run.OriginalKit) r.Bad("setup: the run does not carry the original kit");
    r.Owned = run.Abilities.Count;
    var owned = run.Abilities.Keys.ToHashSet(StringComparer.Ordinal);
    // R2 on the owned set itself (independent of what the planner chose)
    foreach (var abilityId in owned)
    {
        var ability = catalog.Ability(abilityId);
        foreach (var actionId in ability.SourceActionIds.Take(1))
        {
            var sheet = Sheet(job, actionId);
            if (sheet is null) { r.Info.Add($"owned {abilityId}: Action {actionId} not in the local sheet export"); continue; }
            if (sheet.UnlockLevel > level) r.Bad($"R2 owned {abilityId} (Action {actionId}) unlocks at Lv{sheet.UnlockLevel} > {level}");
            if (sheet.UnlockLink > 0 && runs.QuestPlayable(sheet.UnlockLink)) r.Bad($"R2 owned {abilityId} needs quest {sheet.UnlockLink}, reachable on this route and not completed");
        }
        if (ability.Category == AbilityCategory.Limit) r.Bad($"R1 owned limit break {abilityId}");
    }

    // SUITE_ROTATION_SPEC=0 (evidence only, never in a tier): the E21 planner instead, to show that R7 tells the two apart
    var rules = new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: Environment.GetEnvironmentVariable("SUITE_ROTATION_SPEC") != "0", OriginalLimitBreak: true);
    var dummy = new EncounterDefinition("suite-route-rotation", "Suite dummy",
        [new EnemyDefinition("dummy", "Suite dummy", new CombatPoint(0, 10), 50_000_000, true, 100, Attacks: [])]);
    var world = new CombatWorld(catalog, dummy, rules: rules) { AutoAttacks = true, LimitBreakArea = false };
    var (standOff, _, _) = Bridge.RangeForJob(catalog, jobId);
    world.AddActor(id, run, new CombatPoint(0, 10 - standOff), false, 0, 0, 0, 0, true);
    world.SetAutoCast(id, view.Career.AutoBattle);
    world.SetClientTimed(id, true);
    world.SetTarget(id, "dummy");
    var spec = SpecSet(jobId, level);
    r.SpecCovered = spec is not null;

    long seen = 0, lastGcd = -1, lastGcdRecast = 0;
    var lastUse = new Dictionary<int, long>();
    var fallback = new Dictionary<string, int>(StringComparer.Ordinal);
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
            if (e.Kind == "limit-break-used") r.Bad($"R1 tick {e.Tick} limit break {e.AbilityId} in the open field");
        }
        if (self.Mana < 0 || self.Mana > self.MaxMana) r.Bad($"R3 tick {snap.Tick} MP {self.Mana}/{self.MaxMana}");
        if (self.Health < 0 || self.Health > self.MaxHealth) r.Bad($"R3 tick {snap.Tick} HP {self.Health}/{self.MaxHealth}");
        if (self.AstralFire < 0 || self.UmbralIce < 0 || self.UmbralHearts < 0 || self.Polyglot < 0 || self.AstralSoul < 0)
            r.Bad($"R3 tick {snap.Tick} negative element state {self.AstralFire}/{self.UmbralIce}/{self.UmbralHearts}/{self.Polyglot}/{self.AstralSoul}");
        foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
            if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) r.Bad($"R3 tick {snap.Tick} resource {name} {res.Value}/{res.Maximum}");
        if (world.PendingIntent(id) is not { } intent) continue;
        var ability = catalog.Ability(intent.AbilityId);
        var cost = self.SkillManaCosts?.GetValueOrDefault(intent.AbilityId) ?? 0;
        var mpBefore = self.Mana;
        var (result, _) = world.ConfirmIntent(id, intent.AbilityId, intent.TargetId);
        if (!result.Accepted) { r.Bad($"R5 tick {snap.Tick} confirm of {intent.AbilityId} refused: {result.Reason}"); continue; }
        if (result.Reason == "fizzled") { r.Info.Add($"tick {snap.Tick} {intent.AbilityId} fizzled (target gone)"); continue; }
        r.Uses.Add(intent.AbilityId + "@" + snap.Tick);
        if (!owned.Contains(intent.AbilityId)) r.Bad($"R1 tick {snap.Tick} {intent.AbilityId} is not owned by the run");
        if (ability.Category == AbilityCategory.Limit) r.Bad($"R1 tick {snap.Tick} limit break {intent.AbilityId}");
        if (cost > mpBefore) r.Bad($"R3 tick {snap.Tick} {intent.AbilityId} confirmed with {mpBefore} MP below its cost {cost}");
        var actionId = ability.SourceActionIds.FirstOrDefault();
        var sheet = actionId > 0 ? Sheet(job, actionId) : null;
        if (jobId == "ACN" && actionId is 25798 or 25800 && sheet is not { Gcd: true })
            r.Bad($"R4 ACN Action {actionId} missing GCD row");
        if (sheet is null) { r.Info.Add($"{intent.AbilityId}: no sheet row, R2/R4 not checked"); }
        else
        {
            if (sheet.UnlockLevel > level) r.Bad($"R2 tick {snap.Tick} {intent.AbilityId} (Action {actionId}) unlocks at Lv{sheet.UnlockLevel} > {level}");
            if (sheet.UnlockLink > 0 && runs.QuestPlayable(sheet.UnlockLink)) r.Bad($"R2 tick {snap.Tick} {intent.AbilityId} needs quest {sheet.UnlockLink} (not completed)");
            var recast = (long)Math.Round(sheet.RecastSeconds * CombatWorld.TicksPerSecond);
            if (sheet.Gcd)
            {
                r.Gcds++;
                if (lastGcd >= 0 && Early(snap.Tick - lastGcd, lastGcdRecast))
                    r.Bad($"R4 tick {snap.Tick} GCD {intent.AbilityId} {snap.Tick - lastGcd} ticks after the previous GCD (TC global interval {lastGcdRecast} ticks)");
                lastGcd = snap.Tick;
                lastGcdRecast = GlobalTicks(jobId, level, actionId, recast);
                if (jobId == "ACN" && actionId == 25800 && lastUse.TryGetValue(actionId, out var previousCharge) &&
                    Early(snap.Tick - previousCharge, acnPersonal))
                    r.Bad($"R4 tick {snap.Tick} ACN 25800 reused after {snap.Tick - previousCharge} ticks (TC group 10 recast {acnPersonal})");
            }
            else
            {
                r.Ogcds++;
                if (sheet.MaxCharges <= 1 && recast > 0 && lastUse.TryGetValue(actionId, out var prev) && snap.Tick - prev < recast - 1)
                    r.Bad($"R4 tick {snap.Tick} oGCD {intent.AbilityId} reused after {snap.Tick - prev} ticks (sheet recast {recast})");
            }
            lastUse[actionId] = snap.Tick;
        }
        if (spec is not null && Num(ability, "potency") > 0 && !spec.Contains(intent.AbilityId))
        {
            if (sheet is { Gcd: false }) r.Bad($"R7 tick {snap.Tick} off-GCD damage action {intent.AbilityId} is not in the spec bracket for Lv{level} ({string.Join(",", spec.Order())})");
            else fallback[intent.AbilityId] = fallback.GetValueOrDefault(intent.AbilityId) + 1;
        }
    }
    foreach (var (fid, count) in fallback.OrderBy(p => p.Key, StringComparer.Ordinal))
        r.Info.Add($"R7 GCD fallback outside the spec bracket (documented previous-planner fallback): {fid} x{count}");
    if (r.Uses.Count == 0) r.Bad($"R6 no action in {seconds} s against a dummy at {standOff} m");
    return r;
}

static string FindUp(string from)
{
    for (var d = new DirectoryInfo(from); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, "docs", "MASTER-SPEC-V3.1.md"))) return d.FullName;
    throw new InvalidOperationException("project root not found above " + from);
}

sealed class CaseResult
{
    public string Job { get; init; } = "";
    public int Level { get; init; }
    public int Owned { get; set; }
    public bool SpecCovered { get; set; }
    public int Gcds { get; set; }
    public int Ogcds { get; set; }
    public List<string> Uses { get; } = [];
    public List<string> Fail { get; } = [];
    public List<string> Info { get; } = [];
    public int FailCount { get; private set; }
    public void Bad(string m) { FailCount++; if (Fail.Count < 40) Fail.Add(m); }
}
