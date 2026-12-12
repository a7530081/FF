using System.Text.Json;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// E28 lane kit-NIN: legality checks for ROG 雙劍士 Lv1-50 / NIN 忍者 Lv30-100 under the kit in data/jobs/e28-kits/NIN.
// The data hooks (HOOKS.md D1-D6) are applied here in a temp copy of data/jobs; the engine hooks (HOOKS.md C1-C3) must already be in
// the build (detected via GameplayKeys.Known, exit 2 when missing). Path = the rules host's: RunService { OriginalKitRuns = true }
// with QuestLockInterim off (quests only count when granted as jobquest.N flags), EnterFieldRun, CombatRules(MovementInterruptsHardcasts,
// SpecRotations, OriginalLimitBreak), AutoAttacks on, client-timed intents confirmed at once (as tools/suite/tests/route_rotation).
// Engineering checks only: nothing here is client or human-play evidence.
// Usage: Reimagined.NinKit.Checks <project root> [<result.json>]
var project = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
var resultPath = args.Length > 1 ? args[1] : null;
if (!GameplayKeys.Known("spendGaugeForPotency") || !GameplayKeys.Known("clearsGauge"))
{
    Console.WriteLine("HOOKS MISSING: GameplayKeys.cs row C3 (and Casting.cs C1 / Kit.cs C2) of work/e27/lanes/kit-NIN/HOOKS.md are not in this build");
    return 2;
}
var kitDir = Path.Combine(project, "data/jobs/e28-kits/NIN");
var temp = Directory.CreateTempSubdirectory("nin-kit-");
var passed = 0; var failed = 0;
var report = new List<object>();
try
{
    var jobs = Path.Combine(temp.FullName, "jobs");
    CopyDir(Path.Combine(project, "data/jobs"), jobs, skip: "e28-kits");
    CopyDir(Path.Combine(kitDir, "overlay"), jobs, skip: null);   // HOOKS.md D1-D6, applied in the copy only
    var catalog = JobData.LoadManifest(jobs);
    var table = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(kitDir, "kit-table.json"))).RootElement;
    var sheets = new Dictionary<int, GeneratedAction>();
    foreach (var j in new[] { "rog", "nin" })
        foreach (var (id, a) in GeneratedJob.Read(Path.Combine(jobs, "generated", j, "actions.json")).Actions) sheets.TryAdd(id, a);
    int[] mudraRows = [2259, 2261, 2263];
    string[] allQuests = ["65680", "65681", "65748", "65750", "65752", "65768", "65770", "67220", "67221", "67222", "68488"];

    void Check(string name, Action body)
    {
        try { body(); passed++; Console.WriteLine("PASS " + name); }
        catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + " " + e.Message); }
    }
    void Require(bool ok, string message) { if (!ok) throw new InvalidOperationException(message); }

    RunState Kit(string job, int level, IEnumerable<string> quests)
    {
        var dir = Directory.CreateDirectory(Path.Combine(temp.FullName, "runs", Guid.NewGuid().ToString("N")));
        {
            using var service = new RunService(catalog, Path.Combine(dir.FullName, "save.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true, QuestLockInterim = false };
            var n = 0;
            Operation Op() => new("op-" + ++n, "owner", "nin-kit");
            service.CreateCharacter(Op(), "ROG", "Suite");
            var xp = Enumerable.Range(1, level - 1).Sum(l => RunService.CareerExperienceToNext(l));
            if (xp > 0) service.GrantCareerExperience(Op(), "ROG", xp);
            foreach (var q in quests) service.GrantUnlockFlag(Op(), "jobquest." + q);
            if (job == "NIN") { service.UnlockJob(Op(), "NIN"); service.SelectJob(Op(), "NIN"); }
            var view = service.EnterFieldRun(Op(), "field.nin-kit", job == "NIN" ? "nin.foundation" : "rog.foundation", 0x5eed1234UL);
            var run = view.Run!;
            Require(run.JobId == job && run.PermanentLevelAtEntry == level && run.OriginalKit, $"kit {run.JobId} Lv{run.PermanentLevelAtEntry} original={run.OriginalKit}, wanted {job} Lv{level}");
            return run;
        }
    }
    IEnumerable<string> QuestsUpTo(int level) => allQuests.Where(q => sheets.Values.Any(a => a.UnlockLink == int.Parse(q) && a.UnlockLevel <= level));

    // ------------------------------------------------------------- one scenario on the host path, legality asserted every tick
    Scenario Play(string job, int level, int enemies, int seconds, IEnumerable<string>? quests = null)
    {
        var granted = (quests ?? QuestsUpTo(level)).ToHashSet();
        var run = Kit(job, level, granted);
        var sc = new Scenario { Job = job, Level = level, Enemies = enemies, Owned = run.Abilities.Keys.Order().ToList() };
        var owned = run.Abilities.Keys.ToHashSet();
        var defs = Enumerable.Range(0, enemies).Select(i => new EnemyDefinition("mob-" + i, "Kit dummy",
            new CombatPoint(i == 0 ? 0 : 0.8 * Math.Cos(i * 2.1), 10 + (i == 0 ? 0 : 0.8 * Math.Sin(i * 2.1))), 50_000_000, enemies == 1, 100, Attacks: [])).ToList();
        var world = new CombatWorld(catalog, new EncounterDefinition("nin-kit", "Kit dummy", defs),
            rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true)) { AutoAttacks = true, LimitBreakArea = false };
        var (standOff, _, _) = Bridge.RangeForJob(catalog, job);
        world.AddActor("nin", run, new CombatPoint(0, 10 - standOff), false, 0, 0, 0, 0, true);
        world.SetAutoCast("nin", true);
        world.SetClientTimed("nin", true);
        world.SetTarget("nin", "mob-0");
        long seen = 0, lastGcd = -1, lastGcdTicks = 0;
        var lastUse = new Dictionary<string, long>();
        double charges = 2; long chargeClock = 0;   // independent mudra-charge model: 2 charges, 20 s sequential recharge (sheet 2259)
        const long recharge = 20 * CombatWorld.TicksPerSecond;
        long tcjUntil = -1;
        for (var t = 0; t < seconds * CombatWorld.TicksPerSecond; t++)
        {
            world.Advance();
            var snap = world.Snapshot();
            var self = snap.Actors.Single(a => a.Id == "nin");
            foreach (var e in snap.Events.Where(e => e.Sequence > seen))
            {
                seen = e.Sequence;
                if (e.ActorId == "nin" && e.Kind == "cast-cancelled") sc.Bad($"L5 tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}");
                if (e.ActorId == "nin" && e.Kind == "strategy-rule" && e.AbilityId is { } ra) sc.Rules.Add($"{ra.Split('.')[1]}<{e.Detail}");
                if (e.ActorId == "nin" && e.Kind == "damage" && e.AbilityId is { } da) sc.Damage[da] = Math.Max(sc.Damage.GetValueOrDefault(da), e.Amount);
            }
            foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
            {
                if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) sc.Bad($"L3 tick {snap.Tick} {name} {res.Value}/{res.Maximum}");
                sc.MaxGauge[name] = Math.Max(sc.MaxGauge.GetValueOrDefault(name), res.Value);
            }
            if (chargeClock > 0 && snap.Tick >= chargeClock) { charges++; chargeClock = charges < 2 ? snap.Tick + recharge : 0; }
            if (world.PendingIntent("nin") is not { } intent) continue;
            var ability = catalog.Ability(intent.AbilityId);
            var before = (self.Resources ?? new Dictionary<string, ResourceSnapshot>()).ToDictionary(p => p.Key, p => p.Value.Value);
            var (result, _) = world.ConfirmIntent("nin", intent.AbilityId, intent.TargetId);
            if (!result.Accepted) { sc.Bad($"L5 tick {snap.Tick} confirm of {intent.AbilityId} refused: {result.Reason}"); continue; }
            if (result.Reason == "fizzled") continue;
            var tick = snap.Tick;
            sc.Uses.Add((tick, intent.AbilityId));
            // L1 owned; L2 sheet level and every quest of every source row granted (a kassatsu/TCJ variant names its parent row too)
            if (!owned.Contains(intent.AbilityId)) sc.Bad($"L1 tick {tick} {intent.AbilityId} not owned");
            foreach (var src in ability.SourceActionIds)
                if (sheets.TryGetValue(src, out var row))
                {
                    if (row.UnlockLevel > level) sc.Bad($"L2 tick {tick} {intent.AbilityId}: row {src} unlocks Lv{row.UnlockLevel} > {level}");
                    if (row.UnlockLink > 0 && !granted.Contains(row.UnlockLink.ToString())) sc.Bad($"L2 tick {tick} {intent.AbilityId}: row {src} needs quest {row.UnlockLink}");
                }
            // L3 spender only with the gauge paid
            if (ability.Gameplay.TryGetProperty("gaugeCost", out var cost))
                foreach (var p in cost.EnumerateObject())
                    if (before.GetValueOrDefault(p.Name) < p.Value.GetInt32()) sc.Bad($"L3 tick {tick} {intent.AbilityId} with {p.Name} {before.GetValueOrDefault(p.Name)} < {p.Value.GetInt32()}");
            // L6 天地人: nothing but the three steps while it runs (TC 7403「效果時間內無法發動忍術之外的技能」)
            if (intent.AbilityId == "nin.ten_chi_jin") tcjUntil = tick + 6 * CombatWorld.TicksPerSecond;
            if (tcjUntil > tick && intent.AbilityId != "nin.ten_chi_jin" && !intent.AbilityId.StartsWith("nin.tcj_")) sc.Bad($"L6 tick {tick} {intent.AbilityId} inside 天地人");
            if (intent.AbilityId == "nin.tcj_suiton") tcjUntil = -1;
            var src0 = sheets.GetValueOrDefault(ability.SourceActionIds[0]);
            var isGcd = !(ability.Gameplay.TryGetProperty("ogcd", out var og) && og.ValueKind == JsonValueKind.True);
            if (isGcd)
            {
                sc.Gcds++;
                if (lastGcd >= 0 && tick - lastGcd < lastGcdTicks - 1) sc.Bad($"L4 tick {tick} GCD {intent.AbilityId} {tick - lastGcd} ticks after the previous GCD (expected {lastGcdTicks})");
                lastGcd = tick;
                var ws = ability.Gameplay.TryGetProperty("weaponskill", out var w) && w.ValueKind == JsonValueKind.True;
                var seconds2 = ws ? (src0?.RecastSeconds ?? 2.5) * (job == "NIN" && level >= 45 ? 0.85 : 1)            // Trait 584 (NIN Lv45) 15%
                                  : (src0?.RecastSeconds ?? 1.5) + 0.5 * ability.SourceActionIds.Count(mudraRows.Contains); // ninjutsu row + OPEN 0.5 s per press
                lastGcdTicks = (long)Math.Round(seconds2 * CombatWorld.TicksPerSecond);
                if (ability.Gameplay.TryGetProperty("cooldownGroup", out var grp) && grp.GetString() == "nin.mudra")
                {
                    if (charges < 1) sc.Bad($"L4 tick {tick} {intent.AbilityId} with no mudra charge (independent 2 x 20 s model)");
                    charges--; if (chargeClock == 0) chargeClock = tick + recharge;
                    sc.Jutsu++;
                }
            }
            else if (src0 is { RecastSeconds: > 0 } && src0.MaxCharges <= 1)
            {
                var key = ability.Gameplay.TryGetProperty("cooldownGroup", out var g2) ? g2.GetString()! : intent.AbilityId;
                if (lastUse.TryGetValue(key, out var prev) && tick - prev < (long)(src0.RecastSeconds * CombatWorld.TicksPerSecond) - 1)
                    sc.Bad($"L4 tick {tick} oGCD {intent.AbilityId} after {tick - prev} ticks (sheet recast {src0.RecastSeconds} s)");
                lastUse[key] = tick;
            }
        }
        if (sc.Uses.Count == 0) sc.Bad("L7 no action");
        return sc;
    }

    // ------------------------------------------------------------- K: kit table equals the local sheets (no hand-typed value)
    Check("kit_table_matches_generated_sheets", () =>
    {
        foreach (var a in table.GetProperty("actions").EnumerateArray())
        {
            var id = a.GetProperty("actionId").GetInt32();
            Require(sheets.TryGetValue(id, out var s), $"action {id} not in generated");
            Require(s!.Name == a.GetProperty("name").GetString(), $"action {id} name {a.GetProperty("name").GetString()} != {s.Name}");
            Require(s.UnlockLevel == a.GetProperty("unlockLevel").GetInt32(), $"action {id} level");
            Require(Math.Abs(s.RecastSeconds - a.GetProperty("recastSeconds").GetDouble()) < 1e-9 && s.MaxCharges == a.GetProperty("maxCharges").GetInt32(), $"action {id} recast/charges");
            var q = a.GetProperty("unlockQuest");
            Require((q.ValueKind == JsonValueKind.Null ? 0 : q.GetProperty("questId").GetInt32()) == s.UnlockLink, $"action {id} quest");
        }
        foreach (var ab in catalog.Abilities.Where(x => x.Id.StartsWith("rog.") || x.Id.StartsWith("nin.")))
        {
            var row = sheets[ab.SourceActionIds[0]];
            Require(ab.Name == row.Name, $"{ab.Id} name {ab.Name} != sheet {row.Name}");
            if (ab.Gameplay.TryGetProperty("potency", out var p) && ab.Id != "nin.dream_within_a_dream")
                Require(row.Brackets.Any(b => b.Values.TryGetValue("potency", out var v) && Math.Abs(v - p.GetDouble()) < 1e-9), $"{ab.Id} potency {p} not a sheet bracket value");
        }
    });
    Check("kit_table_levels_cover_engine_kit", () =>
    {
        foreach (var (job, level) in new[] { ("ROG", 1), ("ROG", 30), ("ROG", 50), ("NIN", 30), ("NIN", 50), ("NIN", 70), ("NIN", 90), ("NIN", 100) })
        {
            var run = Kit(job, level, QuestsUpTo(level));
            var row = table.GetProperty("levels").EnumerateArray().Single(r => r.GetProperty("job").GetString() == job && r.GetProperty("level").GetInt32() == level);
            var actions = row.GetProperty("actions").EnumerateArray().Select(x => x.GetInt32()).ToHashSet();
            foreach (var id in run.Abilities.Keys)
                foreach (var src in catalog.Ability(id).SourceActionIds)
                    Require(actions.Contains(src), $"{job} Lv{level}: engine owns {id} (row {src}) not in the kit-table level row");
        }
    });

    // ------------------------------------------------------------- Q: quest gates both ways
    Check("quest_gates_both_ways", () =>
    {
        var refused = false;
        try { Kit("NIN", 30, []); } catch (RuleException) { refused = true; }
        Require(refused, "NIN unlocked without 65748 月與影");
        Require(!Kit("NIN", 35, ["65748"]).Abilities.ContainsKey("nin.raiton"), "雷遁 without 65750");
        Require(Kit("NIN", 35, ["65748", "65750"]).Abilities.ContainsKey("nin.raiton"), "雷遁 missing with 65750");
        Require(!Kit("NIN", 70, QuestsUpTo(70).Where(q => q != "68488")).Abilities.ContainsKey("nin.ten_chi_jin"), "天地人 without 68488");
        Require(Kit("NIN", 70, QuestsUpTo(70)).Abilities.ContainsKey("nin.ten_chi_jin"), "天地人 missing with 68488");
        var no56 = Kit("NIN", 56, QuestsUpTo(56).Where(q => q != "67222"));
        var yes56 = Kit("NIN", 56, QuestsUpTo(56));
        Require(no56.Abilities.ContainsKey("nin.assassinate") && !no56.Abilities.ContainsKey("nin.dream_within_a_dream"), "Lv56 without 67222: " + string.Join(",", no56.Abilities.Keys));
        Require(!yes56.Abilities.ContainsKey("nin.assassinate") && yes56.Abilities.ContainsKey("nin.dream_within_a_dream"), "Lv56 with 67222: 斷絕 must be replaced");
        Require(!Kit("ROG", 15, []).Abilities.ContainsKey("rog.throwing_dagger"), "飛刀 without 65680");
        Require(Kit("NIN", 66, QuestsUpTo(66)).Abilities.ContainsKey("nin.dokumori") && !Kit("NIN", 66, QuestsUpTo(66)).Abilities.ContainsKey("rog.mug"), "Lv66 介毒之術 replaces 奪取");
        Require(Kit("NIN", 92, QuestsUpTo(92)).Abilities.ContainsKey("nin.kunais_bane") && !Kit("NIN", 92, QuestsUpTo(92)).Abilities.ContainsKey("rog.trick_attack"), "Lv92 百雷銃 replaces 攻其不備");
        Require(!Kit("ROG", 50, QuestsUpTo(50)).Abilities.Keys.Any(k => k.StartsWith("nin.")), "ROG owns a NIN row");
    });

    // ------------------------------------------------------------- B: each bracket, single target and pack
    var expect = new (string Job, int Level, int Enemies, string[] Must)[]
    {
        ("ROG", 1, 1, ["rog.spinning_edge"]), ("ROG", 4, 1, ["rog.gust_slash"]), ("ROG", 15, 1, ["rog.mug"]),
        ("ROG", 26, 1, ["rog.aeolian_edge"]), ("ROG", 38, 4, ["rog.death_blossom"]), ("ROG", 50, 1, ["rog.aeolian_edge", "rog.mug"]),
        ("NIN", 30, 1, ["nin.fuma_shuriken", "rog.aeolian_edge"]), ("NIN", 35, 1, ["nin.raiton"]), ("NIN", 40, 1, ["nin.assassinate"]),
        ("NIN", 45, 1, ["nin.suiton", "rog.trick_attack"]), ("NIN", 50, 1, ["nin.kassatsu", "nin.kassatsu_raiton"]),
        ("NIN", 52, 4, ["nin.hakke_mujinsatsu", "nin.katon"]), ("NIN", 54, 1, ["nin.armor_crush", "rog.aeolian_edge"]),
        ("NIN", 56, 1, ["nin.dream_within_a_dream"]), ("NIN", 60, 1, ["nin.armor_crush"]), ("NIN", 62, 4, ["nin.hellfrog_medium"]),
        ("NIN", 66, 1, ["nin.dokumori"]), ("NIN", 68, 1, ["nin.bhavacakra"]), ("NIN", 70, 1, ["nin.ten_chi_jin", "nin.tcj_fuma_shuriken", "nin.tcj_raiton", "nin.tcj_suiton"]),
        ("NIN", 72, 1, ["nin.meisui"]), ("NIN", 76, 1, ["nin.hyosho_ranryu"]), ("NIN", 76, 4, ["nin.goka_mekkyaku"]),
        ("NIN", 80, 1, ["nin.bunshin"]), ("NIN", 82, 1, ["nin.phantom_kamaitachi"]), ("NIN", 88, 1, ["nin.meisui", "nin.bhavacakra"]),
        ("NIN", 90, 1, ["nin.fleeting_raiju"]), ("NIN", 92, 1, ["nin.kunais_bane"]), ("NIN", 92, 4, ["nin.kunais_bane", "nin.huton"]),
        ("NIN", 96, 1, ["nin.zesho_meppo"]), ("NIN", 96, 4, ["nin.deathfrog_medium"]), ("NIN", 100, 1, ["nin.tenri_jindo", "nin.fleeting_raiju", "nin.zesho_meppo"]),
        ("NIN", 100, 4, ["nin.tenri_jindo", "nin.goka_mekkyaku"]),
    };
    var seconds = int.TryParse(Environment.GetEnvironmentVariable("NIN_KIT_SECONDS"), out var s0) && s0 > 0 ? s0 : 90;
    var played = new System.Collections.Concurrent.ConcurrentDictionary<string, (Scenario A, Scenario B)>();
    var only = Environment.GetEnvironmentVariable("NIN_KIT_ONLY");
    if (only is { Length: > 0 }) expect = expect.Where(c => $"{c.Job}{c.Level}x{c.Enemies}" == only).ToArray();
    Parallel.ForEach(expect, new ParallelOptions { MaxDegreeOfParallelism = Math.Max(1, Environment.ProcessorCount / 2) }, c =>
    {
        try { played[$"{c.Job}{c.Level}x{c.Enemies}"] = (Play(c.Job, c.Level, c.Enemies, seconds), Play(c.Job, c.Level, c.Enemies, seconds)); }
        catch (Exception e) { var bad = new Scenario { Job = c.Job, Level = c.Level }; bad.Bad("exception " + e.Message.Split('\n')[0]); played[$"{c.Job}{c.Level}x{c.Enemies}"] = (bad, bad); }
    });
    foreach (var (job, level, enemies, must) in expect)
        Check($"bracket_{job}_{level}_{(enemies == 1 ? "st" : "aoe")}", () =>
        {
            var (a, b) = played[$"{job}{level}x{enemies}"];
            report.Add(new { a.Job, a.Level, a.Enemies, owned = a.Owned, gcds = a.Gcds, jutsu = a.Jutsu, maxGauge = a.MaxGauge,
                opener = a.Uses.Take(16).Select(u => u.Id), rules = a.Rules.Take(24), fail = a.Fail });
            Require(a.Fail.Count == 0, string.Join(" | ", a.Fail.Take(4)));
            Require(a.Uses.Select(u => u.Id + "@" + u.Tick).SequenceEqual(b.Uses.Select(u => u.Id + "@" + u.Tick)), "not deterministic");
            var used = a.Uses.Select(u => u.Id).ToHashSet();
            var missing = must.Where(m => !used.Contains(m)).ToArray();
            Require(missing.Length == 0, "never used: " + string.Join(",", missing) + "; opener " + string.Join(" ", a.Uses.Take(14).Select(u => u.Id.Split('.')[1])));
            Console.WriteLine($"     {job} L{level} x{enemies}: gcd {a.Gcds} jutsu {a.Jutsu} gauges {string.Join(",", a.MaxGauge.Where(p => p.Key is "ninki" or "kazematoi" or "raiju").Select(p => p.Key + "<=" + p.Value))}; opener {string.Join(" ", a.Uses.Take(12).Select(u => u.Id.Split('.')[1]))}");
        });

    // ------------------------------------------------------------- G: gauge rules
    Check("gauge_tcj_order_fuma_raiton_suiton", () =>
    {
        var a = played["NIN70x1"].A;
        var seq = a.Uses.Select(u => u.Id).ToList();
        var i = seq.IndexOf("nin.ten_chi_jin");
        Require(i >= 0 && seq.Skip(i + 1).Take(3).SequenceEqual(["nin.tcj_fuma_shuriken", "nin.tcj_raiton", "nin.tcj_suiton"]), "after 天地人: " + string.Join(",", seq.Skip(i + 1).Take(3)));
    });
    Check("gauge_kazematoi_bonus_and_ninki_cap", () =>
    {
        var a = played["NIN100x1"].A;
        Require(a.MaxGauge.GetValueOrDefault("kazematoi") is > 0 and <= 5, "風纏 max " + a.MaxGauge.GetValueOrDefault("kazematoi"));
        Require(a.MaxGauge.GetValueOrDefault("ninki") is > 0 and <= 100, "忍氣 max " + a.MaxGauge.GetValueOrDefault("ninki"));
        Require(a.MaxGauge.GetValueOrDefault("raiju") is > 0 and <= 3, "月影雷獸預備 max " + a.MaxGauge.GetValueOrDefault("raiju"));
        var low = Play("NIN", 61, 1, 60);
        Require(low.MaxGauge.GetValueOrDefault("ninki") == 0, "忍氣 before Lv62 (Trait 165): " + low.MaxGauge.GetValueOrDefault("ninki"));
        var rog = Play("ROG", 50, 1, 60);
        Require(!rog.MaxGauge.Keys.Any(k => k is "ninki" or "kazematoi" or "raiju"), "ROG shows a NIN gauge: " + string.Join(",", rog.MaxGauge.Keys));
    });
    Check("gauge_trait584_gcd_and_mudra_charges", () =>
    {
        var nin = Play("NIN", 45, 1, 60);
        var rog = Play("ROG", 45, 1, 60);
        bool Ws(string id) => catalog.Ability(id).Gameplay.TryGetProperty("weaponskill", out var w) && w.ValueKind == JsonValueKind.True;
        bool Gcd(string id) => !(catalog.Ability(id).Gameplay.TryGetProperty("ogcd", out var o) && o.ValueKind == JsonValueKind.True);
        long wsGap(Scenario s)
        {
            var g = s.Uses.Where(u => Gcd(u.Id)).ToList();
            return g.Zip(g.Skip(1), (x, y) => Ws(x.Id) && Ws(y.Id) ? y.Tick - x.Tick : long.MaxValue).DefaultIfEmpty(long.MaxValue).Min();
        }
        Require(wsGap(rog) >= 149 && wsGap(nin) >= 127, $"weaponskill gaps NIN {wsGap(nin)} ROG {wsGap(rog)}");
        Require(nin.Jutsu <= 2 + 60 / 20 + 1, "ninjutsu " + nin.Jutsu + " in 60 s exceed 2 charges + 20 s recharge");
    });
}
finally { try { temp.Delete(true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
Console.WriteLine($"nin-kit: {passed} passed, {failed} failed");
if (resultPath is not null) File.WriteAllText(resultPath, JsonSerializer.Serialize(new { passed, failed, scenarios = report }, new JsonSerializerOptions { WriteIndented = true }));
return failed == 0 ? 0 : 1;

static void CopyDir(string from, string to, string? skip)
{
    Directory.CreateDirectory(to);
    foreach (var f in Directory.GetFiles(from)) File.Copy(f, Path.Combine(to, Path.GetFileName(f)), true);
    foreach (var d in Directory.GetDirectories(from))
        if (Path.GetFileName(d) != skip) CopyDir(d, Path.Combine(to, Path.GetFileName(d)), skip);
}

sealed class Scenario
{
    public string Job { get; init; } = "";
    public int Level { get; init; }
    public int Enemies { get; init; }
    public List<string> Owned { get; init; } = [];
    public List<(long Tick, string Id)> Uses { get; } = [];
    public Dictionary<string, int> MaxGauge { get; } = [];
    public List<string> Rules { get; } = [];
    public Dictionary<string, int> Damage { get; } = [];
    public int Gcds { get; set; }
    public int Jutsu { get; set; }
    public List<string> Fail { get; } = [];
    public void Bad(string m) { if (Fail.Count < 30) Fail.Add(m); }
}
