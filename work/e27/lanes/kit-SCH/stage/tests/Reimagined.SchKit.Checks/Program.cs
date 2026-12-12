// E28 kit lane SCH 學者 (work/e27/lanes/kit-SCH). Engineering check only: nothing here is client or human-play evidence.
// Drives the automatic casting on the path the original-client rules host uses (as tools/suite/tests/route_rotation):
//   catalog = JobData.LoadManifest + ScholarKitOverlay.Apply (forced; the host applies it with OF_E28_KIT_SCH=1 through hook H0);
//   kit     = RunService { OriginalKitRuns = true } + host quest data; ACN career -> exp to the level -> jobquest.66633 -> UnlockJob/SelectJob SCH
//             -> EnterFieldRun with the SCH build (the original kit by level and quest);
//   rules   = CombatRules(MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak), AutoAttacks on, client-timed intents confirmed at once.
// Quest modes: interim (host default OF_QUEST_LOCK_INTERIM), strict-none (QuestLockInterim off, only 66633 done), strict-all (every gate quest done).
// Checks per case: R1 owned, R2 sheet unlock level / quest, R3 MP and resources within [0, max], R4 GCD spacing and oGCD recast, R5 confirm never
// refused / no cancel, R6 acts, R7 off-GCD damage only from the bracket, R8 deterministic; SCH rules S1-S12 (see Sch()).
// Usage: Reimagined.SchKit.Checks <project-root> [<result.json>]
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? Path.GetFullPath(args[0]) : throw new ArgumentException("project root required");
var resultPath = args.Length > 1 ? args[1] : null;
var jobsDir = Path.Combine(project, "data/jobs");
var catalog = JobData.LoadManifest(jobsDir);
var appliedByHook = catalog.Abilities.Any(a => a.Id == "sch.broil");
if (!appliedByHook) ScholarKitOverlay.Apply(catalog, jobsDir);
var quests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json"));
var gen = GeneratedJob.Read(Path.Combine(jobsDir, "generated/sch/actions.json"));
var results = new List<(string Name, bool Ok, string Detail)>();
void Check(string name, bool ok, string detail = "") { results.Add((name, ok, detail)); Console.WriteLine((ok ? "PASS " : "FAIL ") + name + (detail.Length > 0 ? " :: " + detail : "")); }
static double Num(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;
static bool Flag(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.True;

// ---------- static: the overlay against the local sheet export ----------
{
    var sch = catalog.Job("SCH");
    var bad = new List<string>();
    foreach (var a in catalog.Abilities.Where(a => a.JobIds.SequenceEqual(["SCH"])))
    {
        if (!gen.Actions.TryGetValue(a.SourceActionIds[0], out var rec)) { bad.Add($"{a.Id}: Action {a.SourceActionIds[0]} not in the SCH export"); continue; }
        if (a.Name != rec.Name) bad.Add($"{a.Id}: name {a.Name} != {rec.Name}");
        if (a.MinPermanentLevel != Math.Max(1, rec.UnlockLevel)) bad.Add($"{a.Id}: Lv{a.MinPermanentLevel} != {rec.UnlockLevel}");
        if (a.RequiredQuestId != rec.UnlockLink) bad.Add($"{a.Id}: quest {a.RequiredQuestId} != UnlockLink {rec.UnlockLink}");
        if (Flag(a, "ogcd") && Math.Abs(Num(a, "cooldownSeconds") - rec.RecastSeconds) > 1e-6) bad.Add($"{a.Id}: recast {Num(a, "cooldownSeconds")} != {rec.RecastSeconds}");
        if (rec.Gcd == Flag(a, "ogcd")) bad.Add($"{a.Id}: ogcd flag {Flag(a, "ogcd")} but sheet gcd {rec.Gcd}");
    }
    Check("static_overlay_abilities_match_the_sheet_export", bad.Count == 0, string.Join("; ", bad.Take(8)));
    var spec = catalog.Kits["SCH"].Spec!;
    var covered = Enumerable.Range(1, 100).All(l => spec.Brackets.Count(b => b.FromLevel <= l && l <= b.ToLevel) == 1);
    Check("static_spec_brackets_cover_1_to_100_once", covered);
    var cuts = new[] { 30, 50, 60, 70, 80, 90, 100 };
    Check("static_brackets_start_at_30_50_60_70_80_90_100", cuts.All(c => spec.Brackets.Any(b => b.FromLevel == c)));
    var gaugeKit = catalog.Kits["SCH"].Resources.ToDictionary(r => r.Id);
    Check("static_gauges_aetherflow3_lv45_fairy100_lv70", gaugeKit["aetherflow"].MaximumAt(44) == 0 && gaugeKit["aetherflow"].MaximumAt(45) == 3 &&
        gaugeKit["fairyGauge"].MaximumAt(69) == 0 && gaugeKit["fairyGauge"].MaximumAt(70) == 100);
    var succor = catalog.Ability("sch.succor"); var conc = catalog.Ability("sch.concitation");
    Check("static_succor_35_concitation_96_replaces", succor.MinPermanentLevel == 35 && conc.MinPermanentLevel == 96 && conc.Replaces.Contains("sch.succor") &&
        sch.AllowedSkillIds.Contains("sch.succor") && sch.AllowedSkillIds.Contains("sch.concitation"));
    Check("static_no_acn_damage_in_sch_allowed_list", !sch.AllowedSkillIds.Any(id => id.StartsWith("acn.") && id != "acn.resurrection"));
}

// ---------- dynamic ----------
var tmp = Path.Combine(Path.GetTempPath(), "schkit-" + Guid.NewGuid().ToString("N")[..8]);
Directory.CreateDirectory(tmp);
var gateQuests = catalog.Abilities.Where(a => a.JobIds.SequenceEqual(["SCH"]) && a.RequiredQuestId > 0).Select(a => a.RequiredQuestId).Distinct().ToArray();
try
{
    var levels = (Environment.GetEnvironmentVariable("SCHKIT_LEVELS") ?? "30,38,45,46,50,52,54,60,64,66,70,72,80,82,90,92,96,100")
        .Split(',', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
    var cases = levels.SelectMany(l => new[] { "boss", "solo", "pack" }.Select(s => (Level: l, Mode: "interim", Shape: s)))
        .Concat(new[] { 38, 100 }.Select(l => (Level: l, Mode: "interim", Shape: "move")))
        .Concat(new[] { 52, 70, 100 }.Select(l => (Level: l, Mode: "interim", Shape: "hurt")))
        .Concat(new[] { "strict-none", "strict-all" }.SelectMany(m => new[] { 54, 60, 70, 100 }.Select(l => (Level: l, Mode: m, Shape: "solo")))).ToList();
    var done = new System.Collections.Concurrent.ConcurrentDictionary<int, CaseResult>();
    Parallel.ForEach(Enumerable.Range(0, cases.Count), new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Environment.ProcessorCount / 2) }, i =>
    {
        var c = cases[i];
        CaseResult a;
        try
        {
            a = Case(c.Level, c.Mode, c.Shape, "a");
            if (c.Shape == "boss" && !a.Uses.SequenceEqual(Case(c.Level, c.Mode, c.Shape, "b").Uses)) a.Fail.Add("R8 two runs differ");
        }
        catch (Exception e) { a = new CaseResult { Level = c.Level, Mode = c.Mode, Shape = c.Shape }; a.Fail.Add("exception " + e.GetType().Name + ": " + e.Message.Split('\n')[0]); }
        done[i] = a;
    });
    for (var i = 0; i < cases.Count; i++) Report(done[i]);
}
finally { try { Directory.Delete(tmp, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }

var failed = results.Count(r => !r.Ok);
Console.WriteLine($"SCH KIT {results.Count - failed}/{results.Count}");
if (resultPath is not null)
    File.WriteAllText(resultPath, JsonSerializer.Serialize(results.Select(r => new { r.Name, r.Ok, r.Detail }), new JsonSerializerOptions { WriteIndented = true }));
return failed == 0 ? 0 : 1;

void Report(CaseResult r)
{
    var head = $"case_{r.Mode}_{r.Shape}_lv{r.Level}";
    Check(head, r.Fail.Count == 0, (r.Fail.Count > 0 ? string.Join("; ", r.Fail.Take(5)) + " | " : "") +
        $"owned {r.Owned}, uses {r.Uses.Count}{(r.Heals.Length > 0 ? ", heals " + r.Heals : "")}{(r.Shape == "move" ? ", movement cancels " + r.MoveCancels : "")}, first {string.Join(" ", r.Uses.Take(8).Select(u => u.Split('@')[0]))}");
}

CaseResult Case(int level, string mode, string shape, string tag)
{
    var r = new CaseResult { Level = level, Mode = mode, Shape = shape };
    var dir = Path.Combine(tmp, $"{level}-{mode}-{shape}-{tag}");
    Directory.CreateDirectory(dir);
    var n = 0;
    const string owner = "schkit-owner";
    using var runs = new RunService(catalog, Path.Combine(dir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true };
    runs.AttachQuests(quests, shops);
    if (mode != "interim") runs.QuestLockInterim = false;
    var id = runs.CreateCharacter(new Operation("create-" + ++n, owner, "schkit"), "ACN", "Suite").Career.CharacterId;
    Operation Op(string what) => new(what + "-" + ++n, owner, id);
    runs.GrantCareerExperience(Op("exp"), "ACN", 50L * level * (level - 1));
    runs.GrantUnlockFlag(Op("unlock"), "jobquest.66633");
    if (mode == "strict-all") foreach (var q in gateQuests) runs.GrantUnlockFlag(Op("q"), "jobquest." + q);
    runs.UnlockJob(Op("unlock-job"), "SCH");
    runs.SelectJob(Op("select"), "SCH");
    var build = catalog.Builds.First(b => b.JobIds.Contains("SCH")).Id;
    var view = runs.EnterFieldRun(Op("field"), "field.schkit", build, 0x5eed1234UL);
    var run = view.Run!;
    if (run.PermanentLevelAtEntry != level || run.JobId != "SCH") r.Fail.Add($"setup: level {run.PermanentLevelAtEntry} job {run.JobId}");
    var owned = run.Abilities.Keys.ToHashSet(StringComparer.Ordinal);
    r.Owned = owned.Count;
    var done = mode == "strict-all" ? gateQuests.Append(66633).ToHashSet() : mode == "strict-none" ? new HashSet<int> { 66633 } : null;
    foreach (var abilityId in owned)
    {
        var ability = catalog.Ability(abilityId);
        if (ability.MinPermanentLevel > level) r.Fail.Add($"R2 owned {abilityId} Lv{ability.MinPermanentLevel}");
        if (done is not null && ability.RequiredQuestId > 0 && !done.Contains(ability.RequiredQuestId)) r.Fail.Add($"R2 owned {abilityId} without quest {ability.RequiredQuestId}");
    }
    // S1 kit by level: the best owned filler, the DoT line and the area line are each single (replacements removed)
    var fillers = owned.Where(i => i is "sch.ruin" or "sch.broil" or "sch.broil_ii" or "sch.broil_iii" or "sch.broil_iv").ToArray();
    if (fillers.Length != 1 && !(fillers.Length == 2 && fillers.Contains("sch.ruin") && !owned.Contains("sch.broil"))) r.Fail.Add("S1 fillers " + string.Join(",", fillers));
    if (owned.Count(i => i is "sch.bio" or "sch.bio_ii" or "sch.biolysis") != 1) r.Fail.Add("S1 DoT line " + string.Join(",", owned.Where(i => i.Contains("bio"))));
    if (level >= 30 && !owned.Contains("sch.adloquium") && (done is null || done.Contains(66633))) r.Fail.Add("S1 鼓舞激勵之策 not owned");
    if (done is null || done.Contains(66634))
    {
        if (level is >= 35 and < 96 && (!owned.Contains("sch.succor") || owned.Contains("sch.concitation"))) r.Fail.Add("S1 士氣高揚之策 line at Lv" + level);
        if (level >= 96 && (!owned.Contains("sch.concitation") || owned.Contains("sch.succor"))) r.Fail.Add("S1 意氣軒昂之策 does not replace 士氣高揚之策");
    }
    if (mode == "strict-none" && level >= 54 && owned.Contains("sch.broil")) r.Fail.Add("S9 氣炎法 without 67209");
    if (mode == "strict-all" && level >= 54 && level < 64 && !owned.Contains("sch.broil")) r.Fail.Add("S9 氣炎法 missing with 67209");

    var rules = new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true);
    var boss = shape == "boss";
    var defs = shape == "pack"
        ? new[] { new EnemyDefinition("e1", "Suite dummy", new CombatPoint(0, 10), 50_000_000, false, 100, Attacks: []),
                  new EnemyDefinition("e2", "Suite dummy", new CombatPoint(1.5, 10.5), 50_000_000, false, 100, Attacks: []),
                  new EnemyDefinition("e3", "Suite dummy", new CombatPoint(-1.5, 10.5), 50_000_000, false, 100, Attacks: []) }
        : new[] { new EnemyDefinition("e1", "Suite dummy", new CombatPoint(0, 10), 50_000_000, boss, 100, Attacks: []) };
    var world = new CombatWorld(catalog, new EncounterDefinition("schkit", "SCH kit", defs), rules: rules) { AutoAttacks = true, LimitBreakArea = false };
    var standOff = shape == "pack" ? 3 : Bridge.RangeForJob(catalog, "SCH").StandOff;
    world.AddActor("sch", run, new CombatPoint(0, 10 - standOff), false, 0, 0, 0, 0, true);
    world.SetAutoCast("sch", view.Career.AutoBattle);
    world.SetClientTimed("sch", true);
    world.SetTarget("sch", "e1");
    var bracket = catalog.Kits["SCH"].Spec!.For(level)!;
    var specIds = bracket.Lists().SelectMany(l => l.Item2).Select(e => e.Do).ToHashSet(StringComparer.Ordinal);
    long seen = 0, lastGcd = -1, lastGcdRecast = 0, chainAt = -1;
    var lastUse = new Dictionary<int, long>();
    var counts = new Dictionary<string, int>(StringComparer.Ordinal);
    var fairyDuringDissipation = new List<int>();
    var seconds = int.TryParse(Environment.GetEnvironmentVariable("SCHKIT_SECONDS"), out var s0) && s0 > 0 ? s0 : 120;
    string? firstGcd = null;
    var hurtEvents = 0;
    for (var t = 0; t < seconds * CombatWorld.TicksPerSecond; t++)
    {
        if (shape == "move") { var phase = t / (4 * CombatWorld.TicksPerSecond) % 4; world.SetMoveInput("sch", phase == 1 ? 1 : phase == 3 ? -1 : 0, 0); }
        if (shape == "hurt" && t % (8 * CombatWorld.TicksPerSecond) == 0 && t > 0)
        { var me = world.Snapshot().Actors.Single(a => a.Id == "sch"); world.SetHealthForTestAid("sch", me.MaxHealth * 45 / 100); hurtEvents++; }
        world.Advance();
        if (t % 6 != 0 && world.PendingIntent("sch") is null) continue;   // every 0.1 s, and at every decision
        var snap = world.Snapshot();
        var self = snap.Actors.Single(a => a.Id == "sch");
        foreach (var e in snap.Events.Where(e => e.Sequence > seen))
        {
            seen = e.Sequence;
            if (e.ActorId == "sch" && e.Kind == "cast-cancelled" && shape != "move") r.Fail.Add($"R5 {e.AbilityId} cancelled {e.Detail}");
            if (e.ActorId == "sch" && e.Kind == "cast-cancelled" && shape == "move") { lastGcd = -1; r.MoveCancels++; }   // the test's own movement cut a hardcast: its GCD is returned
        }
        if (self.Mana < 0 || self.Mana > self.MaxMana) r.Fail.Add($"R3 MP {self.Mana}");
        var res = self.Resources ?? new Dictionary<string, ResourceSnapshot>();
        foreach (var (name, v) in res) if (v.Value < 0 || v.Maximum > 0 && v.Value > v.Maximum) r.Fail.Add($"R3 {name} {v.Value}/{v.Maximum}");
        int G(string g) => res.TryGetValue(g, out var v) ? v.Value : 0;
        if (level < 70 && G("fairyGauge") != 0) r.Fail.Add("S2 異想乙太 below Lv70");
        if (level < 45 && G("aetherflow") != 0) r.Fail.Add("S2 乙太超流 below Lv45");
        var statuses = self.EffectStatuses ?? [];
        if (statuses.Any(s => s.Id == "dissipation" && s.TargetId == "sch")) fairyDuringDissipation.Add(G("fairyGauge"));
        if (world.PendingIntent("sch") is not { } intent) continue;
        var ability = catalog.Ability(intent.AbilityId);
        var cost = self.SkillManaCosts?.GetValueOrDefault(intent.AbilityId) ?? 0;
        var mpBefore = self.Mana;
        var afBefore = G("aetherflow");
        var dotLeft = statuses.Where(s => s.TargetId == "e1" && s.Id is "bio" or "biolysis").Select(s => s.ExpiresAt - snap.Tick).DefaultIfEmpty(0).Max();
        var imminent = statuses.Any(s => s.Id == "impact_imminent" && s.ExpiresAt > snap.Tick);
        var (result, _) = world.ConfirmIntent("sch", intent.AbilityId, intent.TargetId);
        if (!result.Accepted) { r.Fail.Add($"R5 {intent.AbilityId} refused {result.Reason}"); continue; }
        r.Uses.Add(intent.AbilityId + "@" + snap.Tick);
        counts[intent.AbilityId] = counts.GetValueOrDefault(intent.AbilityId) + 1;
        if (!owned.Contains(intent.AbilityId)) r.Fail.Add($"R1 {intent.AbilityId} not owned");
        if (cost > mpBefore) r.Fail.Add($"R3 {intent.AbilityId} MP {mpBefore} < {cost}");
        var actionId = ability.SourceActionIds[0];
        var sheet = gen.Actions.GetValueOrDefault(actionId);
        if (sheet is not null)
        {
            if (sheet.UnlockLevel > level) r.Fail.Add($"R2 {intent.AbilityId} Lv{sheet.UnlockLevel}");
            var recast = (long)Math.Round(sheet.RecastSeconds * CombatWorld.TicksPerSecond);
            if (sheet.Gcd)
            {
                firstGcd ??= intent.AbilityId;
                if (lastGcd >= 0 && snap.Tick - lastGcd < lastGcdRecast - 1) r.Fail.Add($"R4 GCD {intent.AbilityId} {snap.Tick - lastGcd} ticks after the previous");
                lastGcd = snap.Tick; lastGcdRecast = recast;
            }
            else if (sheet.MaxCharges <= 1 && recast > 0 && lastUse.TryGetValue(actionId, out var prev) && snap.Tick - prev < recast - 1)
                r.Fail.Add($"R4 oGCD {intent.AbilityId} reused after {snap.Tick - prev} ticks");
            lastUse[actionId] = snap.Tick;
            if (!sheet.Gcd && Num(ability, "potency") > 0 && !specIds.Contains(intent.AbilityId)) r.Fail.Add($"R7 {intent.AbilityId} not in the Lv{level} bracket");
        }
        // SCH rules on the decision itself
        if (intent.AbilityId == "sch.energy_drain" && afBefore < 1) r.Fail.Add("S3 吸取能量 without 乙太超流");
        if (intent.AbilityId == "sch.dissipation" && afBefore != 0) r.Fail.Add($"S4 轉化 with {afBefore} stacks");
        if (intent.AbilityId is "sch.bio" or "sch.bio_ii" or "sch.biolysis" && dotLeft > 3 * CombatWorld.TicksPerSecond + 1) r.Fail.Add($"S5 DoT refreshed with {dotLeft} ticks left");
        if (intent.AbilityId == "sch.ruin_ii" && shape != "move") r.Fail.Add("S6 中毀滅 while standing still");
        if (intent.AbilityId == "sch.chain_stratagem") chainAt = snap.Tick;
        if (intent.AbilityId == "sch.baneful_impaction" && !imminent) r.Fail.Add("S7 埋伏之毒 without 埋伏之毒預備");
        if (sheet is { Gcd: true } && fillers.Contains(intent.AbilityId) && fillers.Length == 2 && intent.AbilityId == "sch.ruin" && owned.Contains("sch.broil_ii"))
            r.Fail.Add("S1 毀滅 while a higher filler is owned");
        var after = world.Snapshot().Actors.Single(a => a.Id == "sch");
        if (intent.AbilityId == "sch.aetherflow" && after.Mana < Math.Min(after.MaxMana, mpBefore + (int)Math.Round(after.MaxMana * 0.2)) - 1)
            r.Fail.Add($"S8 乙太超流 MP {mpBefore} -> {after.Mana} (hook H2 missing?)");
        if (intent.AbilityId == "sch.chain_stratagem" && !(after.EffectStatuses ?? []).Any(s => s.Id == "chain_stratagem" && s.TargetId == "e1"))
            r.Fail.Add("S10 連環計 not on the enemy (hook H3 missing?)");
        if (intent.AbilityId == "sch.chain_stratagem" && level >= 92 && !(after.EffectStatuses ?? []).Any(s => s.Id == "impact_imminent" && s.SourceStatusId == 3882))
            r.Fail.Add("S7 連環計 at Lv92+ gave no 埋伏之毒預備 (hook H2 missing?)");
    }
    var gcdOwned = owned.Where(i => i is "sch.bio" or "sch.bio_ii" or "sch.biolysis").ToArray();
    if (shape is "boss" or "solo" && gcdOwned.Length > 0 && firstGcd != gcdOwned[0]) r.Fail.Add($"S5 opener GCD {firstGcd}, not the DoT {gcdOwned[0]}");
    var best = fillers.OrderByDescending(f => catalog.Ability(f).MinPermanentLevel).First();
    if (shape is "boss" or "solo" && counts.GetValueOrDefault(best) == 0) r.Fail.Add($"S1 best filler {best} never used");
    var aow = owned.FirstOrDefault(i => i is "sch.art_of_war" or "sch.art_of_war_ii");
    if (shape == "pack" && aow is not null && counts.GetValueOrDefault(aow) == 0) r.Fail.Add($"S11 {aow} unused on a pack of 3");
    if (shape != "pack" && aow is not null && counts.GetValueOrDefault(aow) > 0) r.Fail.Add($"S11 {aow} on one target");
    if (level >= 45 && counts.GetValueOrDefault("sch.aetherflow") == 0) r.Fail.Add("S3 乙太超流 never used in 120 s of combat");
    if (shape == "solo" && level >= 45 && counts.GetValueOrDefault("sch.energy_drain") < 3) r.Fail.Add($"S3 solo spent {counts.GetValueOrDefault("sch.energy_drain")} stacks");
    if (shape == "solo" && owned.Contains("sch.dissipation") && counts.GetValueOrDefault("sch.dissipation") == 0) r.Fail.Add("S4 轉化 never used solo");
    if (fairyDuringDissipation.Count > 1 && fairyDuringDissipation.Zip(fairyDuringDissipation.Skip(1)).Any(p => p.Second > p.First))
        r.Fail.Add("S12 異想乙太 rose during 轉化 (hook H1 missing?)");
    if (level >= 70 && shape == "solo" && !r.Uses.Any(u => u.StartsWith("sch.energy_drain"))) r.Fail.Add("S12 no 異想乙太 source used");
    if (level >= 66 && shape != "pack" && counts.GetValueOrDefault("sch.chain_stratagem") == 0) r.Fail.Add("S10 連環計 never used");
    if (level >= 92 && shape != "pack" && counts.GetValueOrDefault("sch.baneful_impaction") == 0) r.Fail.Add("S7 埋伏之毒 never used after 連環計");
    if (shape == "move" && counts.GetValueOrDefault("sch.ruin_ii") == 0) r.Fail.Add("S6 中毀滅 never used while moving");
    if (shape == "hurt")
    {
        var heals = r.Uses.Select(u => u.Split('@')[0]).Where(u => catalog.Ability(u).Gameplay.TryGetProperty("healPotency", out _) || u is "sch.sacred_soil" or "sch.protraction" or "sch.seraphism").ToList();
        if (heals.Count == 0) r.Fail.Add($"H1 no heal in {hurtEvents} injuries");
        if (!heals.Any(h => h is "sch.lustrate" or "sch.indomitability" or "sch.sacred_soil")) r.Fail.Add("H2 no 乙太超流 heal (生命活性法/不屈不撓之策/野戰治療陣) used");
        r.Heals = string.Join(",", heals.GroupBy(h => h).Select(g => g.Key.Replace("sch.", "") + "x" + g.Count()));
    }
    if (r.Uses.Count == 0) r.Fail.Add("R6 no action");
    return r;
}

sealed class CaseResult
{
    public int Level { get; init; }
    public string Mode { get; init; } = "";
    public string Shape { get; init; } = "";
    public int Owned { get; set; }
    public string Heals { get; set; } = "";
    public int MoveCancels { get; set; }
    public List<string> Uses { get; } = [];
    public List<string> Fail { get; } = [];
}
