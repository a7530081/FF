using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// LNC 槍術士 / DRG 龍騎士 automatic rotation checks, Lv1-50 (lane e27 rotation-LNC).
// Engineering evidence only: the planner's choices against stationary dummies in an offline CombatWorld, plus catalog values
// against the generated TC Action rows (data/jobs/generated/{lnc,drg}/actions.json). Nothing here shows client behaviour.
// Usage: dotnet run --project tests/Reimagined.LancerRotation.Checks -- <project root>
var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var dataDir = Path.Combine(project, "data/jobs");
var catalog = JobData.LoadManifest(dataDir);
var scratch = Path.Combine(Path.GetTempPath(), "lancer-rotation-checks-" + Environment.ProcessId);
Directory.CreateDirectory(scratch);
var failed = 0;
var passed = 0;

void Require(bool condition, string detail) { if (!condition) throw new InvalidOperationException(detail); }
void Check(string name, Action test)
{
    try { test(); passed++; Console.WriteLine("PASS " + name); }
    catch (Exception error) { failed++; Console.WriteLine("FAIL " + name + ": " + error.Message); }
}

// ---------- careers and fights ----------
var serial = 0;
// interim: RunService.QuestLockInterim (OF_QUEST_LOCK_INTERIM). Off = a gate quest counts only when its jobquest.N flag is granted.
RunState Career(string job, int level, bool interim, params int[] quests)
{
    var tag = $"{job}-{level}-{++serial}";
    var runs = new RunService(catalog, Path.Combine(scratch, tag + ".json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred)
        { OriginalKitRuns = true, QuestLockInterim = interim };
    var op = 0;
    var owner = "lancer-" + tag;
    var baseJob = catalog.Job(job).BaseJobId ?? job;
    var id = runs.CreateCharacter(new Operation($"{tag}-create", owner, "lancer-" + tag), baseJob, "槍" + serial).Career.CharacterId;
    Operation Own(string what) => new($"{tag}-{what}-{++op}", owner, id);
    long need = 0;
    for (var l = 1; l < level; l++) need += RunService.CareerExperienceToNext(l);
    if (need > 0) runs.GrantCareerExperience(Own("level"), baseJob, need);
    foreach (var q in quests) runs.GrantUnlockFlag(Own("quest"), "jobquest." + q);
    if (job != baseJob)
    {
        runs.UnlockJob(Own("unlock"), job);
        runs.SelectJob(Own("select"), job);
    }
    var build = catalog.Builds.First(b => b.JobIds.Contains(job)).Id;
    var run = runs.EnterFieldRun(Own("field"), "lancer-field", build, 0x1a4c_0000UL + (ulong)level).Run!;
    Require(run.JobId == job && run.PermanentLevelAtEntry == level, $"career {job} Lv{run.PermanentLevelAtEntry} job {run.JobId}");
    return run;
}

// boss: a boss dummy selects the party single-target lists (SpecRotation.cs SpecSolo is false for bosses); a field dummy alone the solo lists.
Fight Drive(RunState run, bool spec, int seconds, double distance = 2.0, int extraEnemies = 0, bool boss = false)
{
    var world = new CombatWorld(catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: spec)) { AutoAttacks = true };
    world.AddActor("p", run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
    world.SetAutoCast("p", true);
    var mob = new EnemyDefinition("mob", "lancer dummy", new CombatPoint(0, distance), 50_000_000, boss, 0, "", [], "lancer dummy (inert)");
    world.AddEnemy(mob, "p");
    for (var i = 0; i < extraEnemies; i++)
        world.AddEnemy(new EnemyDefinition("add" + i, "lancer dummy", new CombatPoint(0.8 * (i + 1), distance), 50_000_000, false, 0, "", [], "lancer dummy (inert)"), "p");
    world.SetTarget("p", mob.Id);
    var fight = new Fight([], [], []);
    long seen = world.LastEventSequence;
    var buffer = new List<CombatEvent>();
    for (var i = 0; i < seconds * CombatWorld.TicksPerSecond; i++)
    {
        world.Advance();
        world.EventsSince(seen, buffer);
        foreach (var e in buffer)
        {
            seen = e.Sequence;
            if (e.ActorId != "p") continue;
            if (e.Kind == "strategy-rule") fight.Rules.Add((e.Tick, e.Detail, e.AbilityId ?? ""));
            else if (e.Kind == "damage" && e.AbilityId is { } a && a != CombatWorld.AutoAttackId && e.InstanceId?.Contains(":dot:") != true) fight.Hits.Add((e.Tick, a, e.Amount));
            else if (e.Kind == "status-applied") fight.Statuses.Add((e.Tick, e.Detail));
        }
    }
    return fight;
}

string Seq(Fight f, int n = 14) => string.Join(" ", f.Rules.Take(n).Select(r => r.Ability.Replace("lnc.", "").Replace("drg.", "") + "[" + r.Rule + "]"));
List<string> Gcds(Fight f) => f.Rules.Where(r => catalog.Ability(r.Ability).Gameplay.TryGetProperty("weaponskill", out var w) && w.ValueKind == JsonValueKind.True)
    .Select(r => r.Ability).ToList();
bool Used(Fight f, string ability) => f.Rules.Any(r => r.Ability == ability);

// ---------- data: catalog values equal the TC sheet rows ----------
Dictionary<int, JsonElement> Sheet(string job) => JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dataDir, "generated", job, "actions.json")))
    .RootElement.GetProperty("actions").EnumerateArray().ToDictionary(a => a.GetProperty("id").GetInt32(), a => a.Clone());
var lncSheet = Sheet("lnc");
var drgSheet = Sheet("drg");

Check("data: every LNC/DRG catalog ability up to Lv50 matches its TC Action row (name, level, recast, cast, potency, combo potency, DoT, rear positional, combo predecessor)", () =>
{
    var lancer = catalog.Abilities.Where(a => a.Id.StartsWith("lnc.") || a.Id.StartsWith("drg.")).ToArray();
    Require(lancer.Length >= 11, "lancer abilities: " + lancer.Length);
    foreach (var a in lancer.Where(a => a.MinPermanentLevel <= 50))
    {
        var row = drgSheet.TryGetValue(a.SourceActionIds[0], out var d) ? d : lncSheet[a.SourceActionIds[0]];
        var sheet = row.GetProperty("sheet");
        Require(a.MinPermanentLevel == sheet.GetProperty("unlockLevel").GetInt32(), $"{a.Id} level {a.MinPermanentLevel}");
        Require(a.Name == row.GetProperty("name").GetString(), $"{a.Id} name {a.Name} != {row.GetProperty("name").GetString()}");
        double G(string key) => a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : -1;
        if (!sheet.GetProperty("gcd").GetBoolean()) Require(G("cooldownSeconds") == sheet.GetProperty("recastSeconds").GetDouble(), $"{a.Id} recast {G("cooldownSeconds")}");
        Require(G("castSeconds") == sheet.GetProperty("castSeconds").GetDouble(), $"{a.Id} cast {G("castSeconds")}");
        var bracket = row.GetProperty("parsed").GetProperty("levelBrackets").EnumerateArray()
            .First(b => b.GetProperty("fromLevel").GetInt32() <= a.MinPermanentLevel && a.MinPermanentLevel <= b.GetProperty("toLevel").GetInt32());
        foreach (var key in new[] { "potency", "comboPotency", "dotPotency" })
            if (bracket.GetProperty("values").TryGetProperty(key, out var v) && (key != "dotPotency" || a.Gameplay.TryGetProperty("comboApplyStatus", out _)))
            {
                var flat = key == "dotPotency" ? a.Gameplay.GetProperty("comboApplyStatus").GetProperty("dotPotency").GetDouble() : G(key);
                Require(flat == v.GetProperty("value").GetDouble(), $"{a.Id} {key} {flat} != TC {v.GetProperty("value").GetDouble()}");
            }
        if (bracket.GetProperty("values").TryGetProperty("positionalPotency.rear", out var rear))
            Require(a.Gameplay.TryGetProperty("positional", out var p) && p.GetString() == "rear" && G("positionalPotency") == rear.GetProperty("value").GetDouble(), $"{a.Id} rear positional");
        if (sheet.GetProperty("comboPredecessor") is { ValueKind: JsonValueKind.Object } pred)
        {
            var after = a.Gameplay.GetProperty("comboAfter").GetString()!;
            Require(catalog.Ability(after).SourceActionIds[0] == pred.GetProperty("id").GetInt32(), $"{a.Id} comboAfter {after}");
        }
    }
    var surge = catalog.Ability("lnc.life_surge");
    var status = surge.Gameplay.GetProperty("applyStatus");
    Require(status.GetProperty("seconds").GetDouble() == 5 && status.GetProperty("consumedBy").GetString() == "weaponskill" &&
        !status.TryGetProperty("damageDealtMultiplier", out _), "龍劍 status: 5 s (TC text 持續時間：5秒), consumed by one weaponskill, no invented multiplier");
    Require(catalog.Job("LNC").AllowedSkillIds.Contains("lnc.life_surge") && catalog.Job("DRG").AllowedSkillIds.Contains("lnc.life_surge"), "龍劍 allowed for LNC and DRG");
});

Check("data: quest gates come from Action.UnlockLink (貫穿尖 65591, 猛槍 65975, 跳躍 66603, 死天槍 66605, 龍炎衝 66608; 龍劍 none)", () =>
{
    foreach (var (ability, quest) in new[] { ("lnc.piercing_talon", 65591), ("lnc.lance_charge", 65975), ("drg.jump", 66603), ("drg.doom_spike", 66605),
                 ("drg.dragonfire_dive", 66608), ("lnc.life_surge", 0), ("lnc.true_thrust", 0) })
        Require(catalog.Ability(ability).RequiredQuestId == quest, $"{ability} quest {catalog.Ability(ability).RequiredQuestId} != {quest}");
});

// ---------- band Lv1-15 ----------
Check("Lv1-3: 精準刺 only (spec.st)", () =>
{
    var f = Drive(Career("LNC", 3, false), true, 15);
    Require(Gcds(f).Count >= 4 && Gcds(f).All(a => a == "lnc.true_thrust") && f.Rules.All(r => r.Rule.StartsWith("spec.")), Seq(f));
});
Check("Lv4-5: 精準刺 -> 貫通刺 combo, no 龍劍 before Lv6", () =>
{
    var f = Drive(Career("LNC", 5, false), true, 15, boss: true);
    var g = Gcds(f);
    Require(g.Count >= 4 && g[0] == "lnc.true_thrust" && g[1] == "lnc.vorpal_thrust" && g[2] == "lnc.true_thrust" && g[3] == "lnc.vorpal_thrust", Seq(f));
    Require(!Used(f, "lnc.life_surge"), "龍劍 used at Lv5: " + Seq(f));
});
Check("Lv6 party list (boss dummy): 龍劍 is woven after 精準刺 and before 貫通刺, then waits its 40 s recast", () =>
{
    var f = Drive(Career("LNC", 6, false), true, 60, boss: true);
    var i = f.Rules.FindIndex(r => r.Ability == "lnc.life_surge");
    Require(i > 0 && f.Rules[i].Rule == "spec.ogcd" && f.Rules[i - 1].Ability == "lnc.true_thrust" && f.Rules[i + 1].Ability == "lnc.vorpal_thrust", Seq(f));
    var uses = f.Rules.Where(r => r.Ability == "lnc.life_surge").Select(r => r.Tick).ToArray();
    Require(uses.Length >= 2 && uses.Zip(uses.Skip(1), (a, b) => b - a).All(d => d >= 40 * CombatWorld.TicksPerSecond), "龍劍 ticks " + string.Join(",", uses));
    Require(f.Statuses.Any(s => s.Status == "life_surge"), "龍劍 status not applied");
});
Check("Lv6-17 solo list (field dummy, alone): the derived solo oGCD list is empty, so 龍劍 is held (derive LNC.L6-L15 solo_ogcd_priority [])", () =>
{
    var f = Drive(Career("LNC", 10, false), true, 30);
    Require(Gcds(f).Count >= 8 && !Used(f, "lnc.life_surge"), Seq(f));
});
Check("Lv15 without 實力的證明 (65591, interim off): 貫穿尖 is not owned; out of reach the lancer does not throw it", () =>
{
    var run = Career("LNC", 15, false);
    Require(!run.Abilities.ContainsKey("lnc.piercing_talon"), "talon owned without quest");
    var f = Drive(run, true, 10, distance: 12);
    Require(!Used(f, "lnc.piercing_talon"), Seq(f));
});
Check("Lv15 with 65591: 貫穿尖 only when the target is out of melee reach (ranged.uptime fallback), never in melee", () =>
{
    var run = Career("LNC", 15, false, 65591);
    Require(run.Abilities.ContainsKey("lnc.piercing_talon"), "talon not owned with quest");
    var far = Drive(run, true, 10, distance: 12);
    Require(Gcds(far).Count >= 3 && Gcds(far).All(a => a == "lnc.piercing_talon") && far.Rules.Any(r => r.Rule == "ranged.uptime"), Seq(far));
    var near = Drive(Career("LNC", 15, false, 65591), true, 20, boss: true);
    Require(!Used(near, "lnc.piercing_talon") && Used(near, "lnc.life_surge"), Seq(near));
});
Check("Lv15 interim (default on, gate quest not playable here): 貫穿尖 owned as before (OF_QUEST_LOCK_INTERIM adaptation)", () =>
    Require(Career("LNC", 15, true).Abilities.ContainsKey("lnc.piercing_talon"), "interim did not grant talon"));

// ---------- band Lv16-30 ----------
Check("Lv18-25: 開膛槍 when 龍槍 is down, else 貫通刺; 龍劍 not in the spec (generator drop, OPEN)", () =>
{
    var f = Drive(Career("LNC", 20, false), true, 40, boss: true);
    var g = Gcds(f);
    Require(g.Take(2).SequenceEqual(["lnc.true_thrust", "lnc.disembowel"]) && g.Contains("lnc.vorpal_thrust"), Seq(f));
    Require(f.Statuses.Any(s => s.Status == "power_surge"), "龍槍 not applied");
    Console.WriteLine("  INFO Lv20 龍劍 used: " + Used(f, "lnc.life_surge") + " (spec LNC.L18/L22 ogcd entry dropped by the generator: combo.step.hit2 on an oGCD)");
});
Check("Lv26-29: 精準刺 -> 貫通刺 -> 直刺, 龍劍 woven after 貫通刺 (before 直刺)", () =>
{
    var f = Drive(Career("LNC", 26, false), true, 60, boss: true);
    var g = Gcds(f);
    Require(g.Contains("lnc.full_thrust") && g.Contains("lnc.disembowel"), Seq(f, 20));
    var i = f.Rules.FindIndex(r => r.Ability == "lnc.life_surge");
    Require(i > 0 && f.Rules[i - 1].Ability == "lnc.vorpal_thrust" && f.Rules[i + 1].Ability == "lnc.full_thrust", Seq(f, 20));
    foreach (var (a, idx) in g.Select((a, idx) => (a, idx)).Where(x => x.a == "lnc.full_thrust")) Require(idx > 0 && g[idx - 1] == "lnc.vorpal_thrust", "直刺 outside its combo: " + Seq(f, 20));
});
Check("Lv30 LNC: 猛槍 only with 勇氣的證明 (65975); spec off still attacks without spec rules", () =>
{
    var without = Drive(Career("LNC", 30, false), true, 40, boss: true);
    Require(!Used(without, "lnc.lance_charge"), "猛槍 without quest: " + Seq(without));
    var with = Drive(Career("LNC", 30, false, 65975), true, 40, boss: true);
    Require(with.Rules.Any(r => r.Ability == "lnc.lance_charge" && r.Rule == "spec.ogcd") && Used(with, "lnc.life_surge"), Seq(with, 20));
    Require(!with.Rules.Any(r => r.Ability.StartsWith("drg.")), "LNC used a DRG action: " + Seq(with, 20));
    var off = Drive(Career("LNC", 30, false, 65975), false, 20, boss: true);
    Require(off.Hits.Count > 0 && off.Rules.All(r => !r.Rule.StartsWith("spec.")), "spec off: " + Seq(off));
});

// ---------- band Lv31-50 ----------
Check("DRG Lv40 (龍眼 66603, 65975): 猛槍, 跳躍 and 龍劍 woven; single target keeps the 直刺 / 開膛槍 combos", () =>
{
    var f = Drive(Career("DRG", 40, false, 66603, 65975), true, 60, boss: true);
    Require(Used(f, "lnc.lance_charge") && Used(f, "drg.jump") && Used(f, "lnc.life_surge"), Seq(f, 20));
    Require(Gcds(f).Contains("lnc.full_thrust") && !Used(f, "drg.doom_spike"), Seq(f, 20));
});
Check("DRG Lv40 with 無法抹消的爪痕 (66605), 3 targets: 死天槍 from the AoE list; without the quest never", () =>
{
    var f = Drive(Career("DRG", 40, false, 66603, 65975, 66605), true, 20, extraEnemies: 2);
    Require(f.Rules.Any(r => r.Ability == "drg.doom_spike" && r.Rule == "spec.aoe"), Seq(f, 20));
    var locked = Drive(Career("DRG", 40, false, 66603, 65975), true, 20, extraEnemies: 2);
    Require(!Used(locked, "drg.doom_spike"), Seq(locked, 20));
});
Check("DRG Lv50 (66608): 櫻花怒放 after 開膛槍, 龍炎衝 woven; LNC Lv50 without the job never uses DRG actions", () =>
{
    var f = Drive(Career("DRG", 50, false, 66603, 65975, 66608), true, 60, boss: true);
    var g = Gcds(f);
    Require(g.Contains("lnc.chaos_thrust") && Used(f, "drg.dragonfire_dive"), Seq(f, 24));
    foreach (var idx in g.Select((a, idx) => (a, idx)).Where(x => x.a == "lnc.chaos_thrust").Select(x => x.idx)) Require(g[idx - 1] == "lnc.disembowel", "櫻花怒放 outside its combo");
    Require(f.Statuses.Any(s => s.Status == "chaos_thrust"), "櫻花怒放 DoT not applied");
    var lnc = Drive(Career("LNC", 50, true), true, 40, boss: true);
    Require(!lnc.Rules.Any(r => r.Ability.StartsWith("drg.")) && Gcds(lnc).Contains("lnc.chaos_thrust"), Seq(lnc, 20));
});

Console.WriteLine($"lancer rotation checks: {passed} passed, {failed} failed");
try { Directory.Delete(scratch, true); } catch (IOException) { } catch (UnauthorizedAccessException) { }
return failed == 0 ? 0 : 1;

sealed record Fight(List<(long Tick, string Rule, string Ability)> Rules, List<(long Tick, string Ability, int Amount)> Hits,
    List<(long Tick, string Status)> Statuses);
