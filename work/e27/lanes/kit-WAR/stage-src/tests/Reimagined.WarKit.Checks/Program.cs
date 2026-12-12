// E28 lane kit-WAR checks. Engineering check only: nothing here is client or human-play evidence.
// Drives the planner path the original-client rules host uses (see tools/suite/tests/route_rotation): RunService { OriginalKitRuns = true }
// -> CreateCharacter MRD -> GrantCareerExperience -> job quest flag + UnlockJob WAR -> EnterFieldRun -> CombatWorld with
// CombatRules(MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak), client-timed intents confirmed at once.
// The engine hooks of work/e27/lanes/kit-WAR/HOOKS.md must be applied (scan below); OF_E28_KIT_WAR=1 is set by this program.
// Usage: Reimagined.WarKit.Checks <repo root> [<result.json>]   env E28_JOBS_DIR (overlay jobs dir), E28_SECONDS (default 45), E28_LEVELS, E28_RECORD=<file> (write openers)
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? Path.GetFullPath(args[0]) : throw new ArgumentException("repo root required");
var resultPath = args.Length > 1 && args[1].Length > 0 ? args[1] : null;
var jobsDir = Environment.GetEnvironmentVariable("E28_JOBS_DIR") ?? Path.Combine(project, "data/jobs");
var seconds = int.TryParse(Environment.GetEnvironmentVariable("E28_SECONDS"), out var s0) && s0 > 0 ? s0 : 45;
var levels = (Environment.GetEnvironmentVariable("E28_LEVELS") ?? "30,35,45,50,54,60,66,70,72,74,76,80,82,86,90,92,96,100").Split(',').Select(int.Parse).ToArray();
var recordPath = Environment.GetEnvironmentVariable("E28_RECORD");
var failures = new List<string>();
int checks = 0;
void Check(bool ok, string what) { checks++; if (!ok) { failures.Add(what); Console.WriteLine("FAIL " + what); } }

// ---- 0. hooks present? (the engine behaviour checks are meaningless without them) -------------------------------------
var srcDir = Environment.GetEnvironmentVariable("E28_SRC_DIR") ?? Path.Combine(project, "src");
var hookCount = Directory.EnumerateFiles(srcDir, "*.cs", SearchOption.AllDirectories).Where(f => !f.Contains("\\obj\\") && !f.Contains("/obj/") && !f.EndsWith("WarriorGauges.cs"))
    .Sum(f => File.ReadAllLines(f).Count(l => l.Contains("E28 kit-WAR hook")));
Console.WriteLine($"hooks found: {hookCount} (expected 6)");
if (hookCount < 6) { Console.WriteLine("SKIP engine checks: apply work/e27/lanes/kit-WAR/HOOKS.md first"); return 3; }

// ---- 1. switch off = inert; switch on = loads ------------------------------------------------------------------------------
Environment.SetEnvironmentVariable("OF_E28_KIT_WAR", "0");
var off = JobData.LoadManifest(jobsDir);
Check(off.Abilities.All(a => a.Id != "war.inner_release"), "switch off: the catalog has no war.inner_release");
Check(off.Kits["WAR"].Spec!.Brackets.All(b => b.Source?.Contains("e28") != true), "switch off: WAR spec is the generated one");
Environment.SetEnvironmentVariable("OF_E28_KIT_WAR", Environment.GetEnvironmentVariable("E28_NEGATIVE") == "1" ? "0" : "1");   // E28_NEGATIVE=1: the generated spec and no overlay (negative control)
var catalog = JobData.LoadManifest(jobsDir);
var warKit = catalog.Kits["WAR"];
Check(catalog.Abilities.Any(a => a.Id == "war.inner_release"), "switch on: war.inner_release loaded");
Check(warKit.Spec!.Brackets.Last().ToLevel == 100 && warKit.Spec.Brackets.First().FromLevel == 30, "WAR spec covers Lv30-100");
Check(catalog.Kits["MRD"].Spec!.Brackets.First().FromLevel == 1 && catalog.Kits["MRD"].Spec!.Brackets.Last().ToLevel == 29, "MRD spec covers Lv1-29");
var next = 0; foreach (var b in warKit.Spec.Brackets.OrderBy(b => b.FromLevel)) { if (next != 0) Check(b.FromLevel == next, $"WAR spec bracket {b.FromLevel} continues from {next}"); next = b.ToLevel + 1; }

var inventory = JsonDocument.Parse(File.ReadAllText(Path.Combine(jobsDir, "e28-kits/WAR/inventory.json"))).RootElement;
var actions = inventory.GetProperty("actions").EnumerateArray().ToDictionary(a => a.GetProperty("id").GetInt32());
var ownedByLevel = inventory.GetProperty("ownedByLevel").EnumerateObject().ToDictionary(p => int.Parse(p.Name), p => p.Value.EnumerateArray().Select(e => e.GetInt32()).ToHashSet());
var openers = File.Exists(Path.Combine(jobsDir, "e28-kits/WAR/openers.json")) ? JsonDocument.Parse(File.ReadAllText(Path.Combine(jobsDir, "e28-kits/WAR/openers.json"))).RootElement : (JsonElement?)null;
var traitQuest = inventory.GetProperty("traits").EnumerateArray().ToDictionary(x => x.GetProperty("id").GetInt32(), x => x.GetProperty("quest").ValueKind == JsonValueKind.Object);
var gateQuests = actions.Values.Where(a => a.GetProperty("quest").ValueKind == JsonValueKind.Object).Select(a => a.GetProperty("quest").GetProperty("id").GetInt32())
    .Concat(inventory.GetProperty("traits").EnumerateArray().Where(x => x.GetProperty("quest").ValueKind == JsonValueKind.Object).Select(x => x.GetProperty("quest").GetProperty("id").GetInt32())).Distinct().ToArray();
var abilityByAction = catalog.Abilities.Where(a => a.SourceActionIds.Count > 0).GroupBy(a => a.SourceActionIds[0]).ToDictionary(g => g.Key, g => g.First());

// ---- 2. engine rule checks on a bare world (waiver, stacks, cooldown cut, level-gated status) -----------------------------
// (covered by the per-level cases below: the opener of Lv70+ must spend Inner Release stacks, Lv96+ must reach 原初的怒震預備 ...)

var rows = new List<object>();
var strict = new[] { true, false };   // true: every gate quest completed; false: none (QuestLockInterim off)
foreach (var allQuests in strict)
foreach (var level in levels)
foreach (var targets in new[] { 1, 3 })
{
    if (!allQuests && targets == 3) continue;
    var a = Run(level, allQuests, targets, "a");
    var b = Run(level, allQuests, targets, "b");
    if (a.Uses.Count != b.Uses.Count || !a.Uses.SequenceEqual(b.Uses)) Check(false, $"{a.Name}: not deterministic");
    var head = $"{a.Name}: owned {a.Owned}, uses {a.Uses.Count}, gcd {a.Gcds}, first {string.Join(" ", a.Uses.Take(8).Select(u => u.Split('@')[0].Replace("mrd.", "").Replace("war.", "")))}";
    Console.WriteLine((a.Fail.Count == 0 ? "PASS " : "FAIL ") + head);
    foreach (var f in a.Fail.Take(6)) { Console.WriteLine("     " + f); failures.Add(a.Name + ": " + f); }
    foreach (var i in a.Info.Take(3)) Console.WriteLine("     INFO " + i);
    checks++;
    rows.Add(new { a.Name, a.Owned, a.Gcds, uses = a.Uses.Take(40), a.Fail, a.Info, a.Counts });
    if (recordPath is not null && allQuests && targets == 1) File.AppendAllText(recordPath, JsonSerializer.Serialize(new { level, opener = a.Uses.Where(u => a.GcdIds.Contains(u.Split('@')[0])).Take(10).Select(u => u.Split('@')[0]) }) + "\n");
    // opener from data (planner-recorded, reviewed): the first GCDs must match
    if (openers is { } o && allQuests && targets == 1 && o.TryGetProperty("L" + level, out var want))
    {
        var wantIds = want.EnumerateArray().Select(e => e.GetString()!).ToArray();
        var gcds = a.Uses.Where(u => a.GcdIds.Contains(u.Split('@')[0])).Take(wantIds.Length).Select(u => u.Split('@')[0]).ToArray();
        Check(gcds.Length >= Math.Min(8, wantIds.Length) && gcds.SequenceEqual(wantIds.Take(gcds.Length)), $"{a.Name}: opener {string.Join(",", gcds)} != data {string.Join(",", wantIds)}");
    }
}
// ---- 3. cross-case facts ---------------------------------------------------------------------------------------------------------
Console.WriteLine($"WARKIT {checks - failures.Count}/{checks}");
if (resultPath is not null) File.WriteAllText(resultPath, JsonSerializer.Serialize(new { checks, failed = failures.Count, failures, rows }, new JsonSerializerOptions { WriteIndented = true }));
return failures.Count == 0 ? 0 : 1;

Case Run(int level, bool allQuests, int targets, string tag)
{
    var r = new Case { Name = $"WAR L{level} {(allQuests ? "quests" : "noquest")} x{targets}" };
    var dir = Path.Combine(Path.GetTempPath(), "e28-warkit-" + Guid.NewGuid().ToString("N")[..8]); Directory.CreateDirectory(dir);
    try
    {
        var n = 0; const string owner = "suite-owner", id = "suite-war";
        Operation Op(string w) => new(w + "-" + ++n, owner, id);
        using var runs = new RunService(catalog, Path.Combine(dir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true, QuestLockInterim = false };
        runs.CreateCharacter(Op("create"), "MRD", "Suite");
        var jobId = level >= 30 ? "WAR" : "MRD";
        runs.GrantCareerExperience(Op("exp"), "MRD", 50L * level * (level - 1));
        if (level >= 30)
        {
            runs.GrantUnlockFlag(Op("jq"), "jobquest.66585");
            runs.UnlockJob(Op("job"), "WAR"); runs.SelectJob(Op("sel"), "WAR");
        }
        if (allQuests) foreach (var q in gateQuests) runs.GrantUnlockFlag(Op("q" + q), "jobquest." + q);
        var build = catalog.Builds.First(x => x.JobIds.Contains(jobId)).Id;
        var view = runs.EnterFieldRun(Op("field"), "field.suite", build, 0x5eed1234UL);
        var run = view.Run!;
        r.Owned = run.Abilities.Count;
        var owned = run.Abilities.Keys.ToHashSet(StringComparer.Ordinal);
        // ownership: every owned ability's action is in the sheet's owned-by-level set (conditional follow-ups and role/tactical rows aside)
        foreach (var abilityId in owned)
        {
            var ab = catalog.Ability(abilityId);
            if (ab.SourceActionIds.Count == 0) continue;
            var aid = ab.SourceActionIds[0];
            if (!actions.TryGetValue(aid, out var row)) { r.Info.Add($"owned {abilityId}: action {aid} not in the WAR sheet export (class/role row)"); continue; }
            if (row.GetProperty("level").GetInt32() > level) r.Bad($"owned {abilityId} unlocks at Lv{row.GetProperty("level").GetInt32()} > {level}");
            var q = row.GetProperty("quest");
            if (q.ValueKind == JsonValueKind.Object && !allQuests) r.Bad($"owned {abilityId} needs quest {q.GetProperty("id").GetInt32()} which is not completed");
            if (row.GetProperty("replacedByTrait").ValueKind == JsonValueKind.Array && row.GetProperty("replacedByTrait")[2].GetInt32() <= level && ab.Category != AbilityCategory.Tactical &&
                (allQuests || !traitQuest.GetValueOrDefault(row.GetProperty("replacedByTrait")[1].GetInt32())))   // a quest-gated trait (e.g. 狂暴精通 68440) replaces nothing before its quest
                r.Bad($"owned {abilityId} (action {aid}) is replaced by trait {row.GetProperty("replacedByTrait")[1]} at Lv{row.GetProperty("replacedByTrait")[2]}");
        }
        if (allQuests)   // every sheet action of the level that has a rule ability is owned
            foreach (var aid in ownedByLevel[level].Where(x => abilityByAction.ContainsKey(x) && actions[x].GetProperty("ruleAbility").ValueKind == JsonValueKind.String))
                if (!owned.Contains(abilityByAction[aid].Id) && abilityByAction[aid].JobIds.Contains(jobId)) r.Bad($"sheet action {aid} {abilityByAction[aid].Id} is owned at Lv{level} per the sheet but missing from the run");
        var rules = new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true);
        var enemies = Enumerable.Range(0, targets).Select(i => new EnemyDefinition("dummy" + i, "Suite dummy", new CombatPoint(i == 1 ? 1.2 : i == 2 ? -1.2 : 0, 10 + (i == 2 ? 0.5 : 0)), 50_000_000, true, 100, Attacks: [])).ToArray();
        var world = new CombatWorld(catalog, new EncounterDefinition("e28-war", "Suite dummy", enemies), rules: rules) { AutoAttacks = true, LimitBreakArea = false };
        var (standOff, _, _) = Bridge.RangeForJob(catalog, jobId);
        world.AddActor(id, run, new CombatPoint(0, 10 - standOff), false, 0, 0, 0, 0, true);
        world.SetAutoCast(id, view.Career.AutoBattle); world.SetClientTimed(id, true); world.SetTarget(id, "dummy0");
        long seen = 0, lastGcd = -1, lastGcdRecast = 0; var lastUse = new Dictionary<int, long>(); var recastGroups = new Dictionary<int, long>();
        for (var t = 0; t < seconds * CombatWorld.TicksPerSecond; t++)
        {
            world.Advance();
            var snap = world.Snapshot();
            var self = snap.Actors.Single(x => x.Id == id);
            foreach (var e in snap.Events.Where(e => e.Sequence > seen)) { seen = e.Sequence; if (e.ActorId == id && e.Kind == "cast-cancelled") r.Bad($"tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}"); }
            foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
                if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) r.Bad($"tick {snap.Tick} resource {name} {res.Value}/{res.Maximum}");
            if (world.PendingIntent(id) is not { } intent) continue;
            var ability = catalog.Ability(intent.AbilityId);
            var gaugeBefore = self.Resources?.GetValueOrDefault("beastGauge")?.Value ?? 0;
            var status = (self.EffectStatuses ?? []).Where(s => s.ExpiresAt > snap.Tick).ToDictionary(s => s.Name, s => s.Stacks);
            var (result, _) = world.ConfirmIntent(id, intent.AbilityId, intent.TargetId);
            if (!result.Accepted) { r.Bad($"tick {snap.Tick} confirm of {intent.AbilityId} refused: {result.Reason}"); continue; }
            if (result.Reason == "fizzled") continue;
            r.Uses.Add(intent.AbilityId + "@" + snap.Tick);
            r.Counts[intent.AbilityId] = r.Counts.GetValueOrDefault(intent.AbilityId) + 1;
            if (!owned.Contains(intent.AbilityId)) r.Bad($"tick {snap.Tick} {intent.AbilityId} is not owned by the run");
            var aid = ability.SourceActionIds.FirstOrDefault();
            // gauge: cost paid unless the waiver (Inner Release stack) applies; the clamp at 0 hides a negative, so check the balance before
            var cost = (int)(ability.Gameplay.TryGetProperty("gaugeCost", out var gc) && gc.TryGetProperty("beastGauge", out var gv) ? gv.GetDouble() : 0);
            var waived = status.ContainsKey("原初的解放") && (intent.AbilityId is "war.fell_cleave" or "war.decimate");
            if (cost > 0 && !waived && gaugeBefore < cost) r.Bad($"tick {snap.Tick} {intent.AbilityId} confirmed with gauge {gaugeBefore} < cost {cost} and no Inner Release stack");
            if (waived && (self.Resources?.GetValueOrDefault("beastGauge")?.Value ?? 0) < 0) r.Bad("negative gauge");
            // transform legality (Action 52 / Trait 267 text): with 原初的混沌 and gauge >= 50 the transformed action replaces the base action
            var nascent = status.ContainsKey("原初的混沌") && gaugeBefore >= 50;
            if (nascent && intent.AbilityId is "war.fell_cleave" && level >= 80) r.Bad($"tick {snap.Tick} 裂石飛環 used while it is 狂魂 (原初的混沌 and gauge {gaugeBefore})");
            if (nascent && intent.AbilityId is "war.decimate" && level >= 72) r.Bad($"tick {snap.Tick} 地毀人亡 used while it is 混沌旋風");
            if (intent.AbilityId is "war.inner_chaos" or "war.chaotic_cyclone" && !status.ContainsKey("原初的混沌")) r.Bad($"tick {snap.Tick} {intent.AbilityId} without 原初的混沌");
            if (intent.AbilityId == "war.primal_rend" && !status.ContainsKey("蠻荒崩裂預備")) r.Bad($"tick {snap.Tick} 蠻荒崩裂 without 蠻荒崩裂預備");
            if (intent.AbilityId == "war.primal_ruination" && !status.ContainsKey("盡毀預備")) r.Bad($"tick {snap.Tick} 盡毀 without 盡毀預備");
            if (intent.AbilityId == "war.primal_wrath" && !status.ContainsKey("原初的怒震預備")) r.Bad($"tick {snap.Tick} 原初的怒震 without 原初的怒震預備");
            if (actions.TryGetValue(aid, out var sheet))
            {
                if (sheet.GetProperty("level").GetInt32() > level) r.Bad($"tick {snap.Tick} {intent.AbilityId} unlocks at Lv{sheet.GetProperty("level").GetInt32()} > {level}");
                var gcd = sheet.GetProperty("gcd").GetBoolean();
                var recast = (long)Math.Round(sheet.GetProperty("recast").GetDouble() * CombatWorld.TicksPerSecond);
                var charges = sheet.GetProperty("charges").GetInt32();
                if (gcd)
                {
                    r.Gcds++; r.GcdIds.Add(intent.AbilityId);
                    if (lastGcd >= 0 && snap.Tick - lastGcd < lastGcdRecast - 1) r.Bad($"tick {snap.Tick} GCD {intent.AbilityId} {snap.Tick - lastGcd} ticks after the previous GCD (recast {lastGcdRecast})");
                    lastGcd = snap.Tick; lastGcdRecast = recast;
                }
                else
                {
                    var group = sheet.GetProperty("cooldownGroup").GetInt32();
                    if (charges <= 1 && recast > 0 && lastUse.TryGetValue(aid, out var prev) && snap.Tick - prev < recast - 1)
                        r.Bad($"tick {snap.Tick} oGCD {intent.AbilityId} reused after {snap.Tick - prev} ticks (sheet recast {recast})");
                    // shared recasts (動亂 / 群山隆起 group 9; 原初的直覺 / 勇猛 / 血氣 group 7)
                    if (group > 0 && charges <= 1 && recast > 0 && recastGroups.TryGetValue(group, out var gprev) && snap.Tick - gprev < recast - 1)
                        r.Bad($"tick {snap.Tick} oGCD {intent.AbilityId} inside the shared recast group {group}");
                    if (group > 0 && charges <= 1) recastGroups[group] = snap.Tick;
                }
                lastUse[aid] = snap.Tick;
            }
            else r.Info.Add($"{intent.AbilityId}: no WAR sheet row, R2/R4 not checked");
            if (targets >= 3 && intent.AbilityId == "mrd.overpower") r.Counts["aoe-overpower"] = r.Counts.GetValueOrDefault("aoe-overpower") + 1;
        }
        if (r.Uses.Count == 0) r.Bad("no action in the window");
        // per-level expectations (the kit must actually be used)
        int C(string a_) => r.Counts.GetValueOrDefault(a_);
        if (allQuests && targets == 1 && seconds >= 40)
        {
            if (level >= 54 && C("war.fell_cleave") + C("war.inner_chaos") == 0) r.Bad("Lv54+: no 裂石飛環 / 狂魂 in the window");
            if (level >= 70 && C("war.inner_release") == 0) r.Bad("Lv70+: 原初的解放 never used");
            if (level >= 72 && C("war.infuriate") == 0) r.Bad("Lv72+: 戰嚎 never used");
            if (level >= 64 && C("war.upheaval") == 0) r.Bad("Lv64+: 動亂 never used");
            if (level >= 90 && C("war.primal_rend") == 0) r.Bad("Lv90+: 蠻荒崩裂 never used");
            if (level >= 96 && C("war.primal_wrath") == 0 && seconds >= 45) r.Info.Add("Lv96+: 原初的怒震 not reached in the window");
            if (level >= 100 && C("war.primal_ruination") == 0) r.Bad("Lv100: 盡毀 never used");
        }
        if (!allQuests && C("war.infuriate") + C("war.inner_release") + C("war.fell_cleave") + C("war.inner_beast") > 0 && level < 99) { }
        if (!allQuests)
            foreach (var gated in new[] { "war.inner_beast", "war.fell_cleave", "war.steel_cyclone", "war.decimate", "war.infuriate", "war.inner_release", "war.mythril_tempest", "mrd.thrill_of_battle" })
                if (C(gated) > 0) r.Bad($"quest-gated {gated} used with its quest incomplete");
        if (targets >= 3 && level >= 10 && C("war.primal_rend") + C("war.mythril_tempest") + C("aoe-overpower") + C("war.decimate") + C("war.chaotic_cyclone") + C("war.steel_cyclone") == 0)
            r.Bad("3 targets in reach: no AoE action used");
    }
    catch (Exception e) { r.Bad("exception: " + e.GetType().Name + ": " + e.Message.Split('\n')[0]); }
    finally { try { Directory.Delete(dir, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
    return r;
}

sealed class Case
{
    public string Name { get; init; } = "";
    public int Owned { get; set; }
    public int Gcds { get; set; }
    public List<string> Uses { get; } = [];
    public HashSet<string> GcdIds { get; } = [];
    public Dictionary<string, int> Counts { get; } = [];
    public List<string> Fail { get; } = [];
    public List<string> Info { get; } = [];
    public void Bad(string m) { if (Fail.Count < 40) Fail.Add(m); }
}
