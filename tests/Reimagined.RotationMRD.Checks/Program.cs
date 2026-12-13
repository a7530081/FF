// E27 lane rotation-MRD: MRD 斧術士 / WAR 戰士 automatic rotation Lv1-50 against the class spec (data/jobs/spec-rotations-class).
// Usage: Reimagined.RotationMRD.Checks <project root> [class spec dir]. Engineering check only: combat-world rules, no client.
// The class spec is swapped into the loaded kits here, so the check runs whether or not the JobData hook is registered.
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

Console.OutputEncoding = System.Text.Encoding.UTF8;
var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var classDir = args.Length > 1 ? Path.GetFullPath(args[1]) : Path.Combine(project, "data/jobs/spec-rotations-class");
var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var generated = new Dictionary<string, SpecRotationFile?>();
foreach (var job in new[] { "MRD", "WAR" })
{
    // the generated spec straight from its file (also after the JobData hook makes the kit load the class spec)
    var generatedSpec = StrategyConditions.ReadSpec(Path.Combine(project, "data/jobs/spec-rotations", job.ToLowerInvariant() + ".json"));
    if (StrategyConditions.ValidateSpec(catalog, catalog.Job(job), generatedSpec) is { Count: > 0 } generatedErrors) { Console.Error.WriteLine(job + " generated spec: " + string.Join("; ", generatedErrors)); return 2; }
    generated[job] = generatedSpec;
    var spec = StrategyConditions.ReadSpec(Path.Combine(classDir, job.ToLowerInvariant() + ".json"));
    var errors = StrategyConditions.ValidateSpec(catalog, catalog.Job(job), spec);
    if (errors.Count > 0) { Console.Error.WriteLine(job + " class spec: " + string.Join("; ", errors)); return 2; }
    catalog.Kits[job].Spec = spec;
}

var results = new List<(string Band, string Name, bool Passed, string Detail)>();
void Check(string band, string name, Func<string> body)
{
    try { results.Add((band, name, true, body())); }
    catch (Exception e) { results.Add((band, name, false, e.Message)); }
}
void Require(bool condition, string detail) { if (!condition) throw new InvalidOperationException(detail); }

// The original kit as RunService.GrantOriginalKit builds it: core / role grants plus every Active / Evolution ability with an Action
// source that is permanently eligible (level, gate quest, job kit). No Evolution at Lv1-50 replaces an MRD/WAR action.
HashSet<int> AllGateQuests() => catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();
RunState Kit(string job, int level, IEnumerable<int> quests, string id)
{
    var definition = catalog.Job(job);
    var run = new RunState { Id = "mrd-" + id, CharacterId = "mrd-" + id, JobId = job, BuildId = job == "WAR" ? "war.foundation" : "mrd.foundation",
        PermanentLevelAtEntry = level, AbilityQuestsAtEntry = quests.ToHashSet(), OriginalKit = true };
    foreach (var a in catalog.Abilities)
    {
        var granted = definition.CoreAbilityIds.Contains(a.Id) || definition.RequiredRoleAbilityIds.Contains(a.Id);
        var original = a.Category is AbilityCategory.Active or AbilityCategory.Evolution && a.SourceActionIds.Count > 0;
        if ((granted || original) && RunService.PermanentlyEligible(definition, level, run.AbilityQuestsAtEntry, a)) run.Abilities[a.Id] = 1;
    }
    return run;
}

// One actor, one target at 2 m (melee), extra enemies clustered around the target; spec rule events of the actor (every rule with specOnly false).
List<(long Tick, string Rule, string Ability)> Drive(RunState run, int extra, int seconds, int addExtraAtSecond = 0, bool specOnly = true)
{
    var world = new CombatWorld(catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true)) { AutoAttacks = true };
    world.AddActor("p", run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
    world.SetAutoCast("p", true);
    var target = new EnemyDefinition("t0", "class spec dummy", new CombatPoint(0, 2), 50_000_000, false, 0);
    world.AddEnemy(target, "p");
    world.SetTarget("p", target.Id);
    var offsets = new[] { new CombatPoint(1.2, 2.6), new CombatPoint(-1.2, 2.6), new CombatPoint(0, 3.4), new CombatPoint(1.5, 1.4) };
    void AddExtras() { for (var i = 0; i < extra; i++) world.AddEnemy(new EnemyDefinition("t" + (i + 1), "class spec dummy", offsets[i], 50_000_000, false, 0), "p"); }
    if (addExtraAtSecond == 0) AddExtras();
    for (var i = 0; i < seconds * CombatWorld.TicksPerSecond; i++)
    {
        if (addExtraAtSecond > 0 && i == addExtraAtSecond * CombatWorld.TicksPerSecond) AddExtras();
        world.Advance();
    }
    var events = new List<CombatEvent>(); world.EventsSince(0, events);
    return events.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p" && (!specOnly || e.Detail.StartsWith("spec.", StringComparison.Ordinal)))
        .Select(e => (e.Tick, e.Detail, e.AbilityId ?? "")).ToList();
}
string Show(IEnumerable<(long Tick, string Rule, string Ability)> used, int take = 14) =>
    string.Join(" ", used.Take(take).Select(u => u.Rule.Replace("spec.", "") + ":" + u.Ability.Split('.').Last()));
bool OnGcd(string ability) => !(catalog.Ability(ability).Gameplay is { ValueKind: JsonValueKind.Object } g && g.TryGetProperty("ogcd", out var o) && o.ValueKind == JsonValueKind.True);
List<string> Gcds(List<(long Tick, string Rule, string Ability)> used) => used.Where(u => OnGcd(u.Ability)).Select(u => u.Ability).ToList();

var all = AllGateQuests();

// ---------- data: the class spec against the original grants ----------
Check("data", "per-level original grants: every MRD/WAR action of progression/MRD.json byLevel is in the Lv kit, none early, quest gates hold", () =>
{
    using var progression = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/progression/MRD.json")));
    var actions = progression.RootElement.GetProperty("actions").EnumerateArray().ToDictionary(a => a.GetProperty("actionId").GetInt32());
    var checkedPairs = 0;
    foreach (var job in new[] { "MRD", "WAR" })
        for (var level = job == "WAR" ? 30 : 1; level <= 50; level++)
        {
            var kit = Kit(job, level, all, $"grant-{job}-{level}").Abilities.Keys.ToHashSet();
            foreach (var (actionId, row) in actions)
            {
                var usable = row.GetProperty("usableBy").EnumerateArray().Any(u => u.GetString() == job);
                var rowLevel = row.GetProperty("level").GetInt32();
                var abilities = row.GetProperty("rulesAbilities").EnumerateArray().Select(x => x.GetString()!).Where(a => catalog.Job(job).CanUseClassSkill(catalog.Ability(a))).ToList();
                if (!usable || abilities.Count == 0) continue;
                var owned = abilities.Any(kit.Contains);
                Require(owned == (rowLevel <= level), $"{job} Lv{level}: action {actionId} {row.GetProperty("name").GetString()} (Lv{rowLevel}) owned={owned}");
                checkedPairs++;
            }
        }
    foreach (var (job, actionId, quest, level) in new[] { ("MRD", 46, 65852, 15), ("MRD", 40, 65855, 30), ("WAR", 49, 66586, 35), ("WAR", 16462, 66587, 40), ("WAR", 51, 66589, 45), ("WAR", 52, 66590, 50) })
    {
        var ability = catalog.Abilities.First(a => a.SourceActionIds.Count > 0 && a.SourceActionIds[0] == actionId && catalog.Job(job).CanUseClassSkill(a));
        Require(ability.RequiredQuestId == quest, $"{ability.Id} quest {ability.RequiredQuestId} != Action.UnlockLink {quest}");
        Require(!Kit(job, 50, all.Where(q => q != quest), "q" + actionId).Abilities.ContainsKey(ability.Id), $"{job} owns {ability.Id} without quest {quest}");
        Require(!Kit(job, level - 1, all, "l" + actionId).Abilities.ContainsKey(ability.Id), $"{job} owns {ability.Id} below Lv{level}");
    }
    return $"{checkedPairs} (job, level, action) pairs; 6 quest gates";
});
Check("data", "class spec validates, keeps every bracket above Lv50 unchanged and changes only the documented Lv1-50 lists", () =>
{
    var notes = new List<string>();
    foreach (var job in new[] { "MRD", "WAR" })
    {
        var old = generated[job]!; var now = catalog.Kits[job].Spec!;
        Require(old.Brackets.Count == now.Brackets.Count, $"{job} bracket count {old.Brackets.Count} -> {now.Brackets.Count}");
        foreach (var (a, b) in old.Brackets.Zip(now.Brackets))
        {
            Require(a.FromLevel == b.FromLevel && a.ToLevel == b.ToLevel, $"{job} bracket {a.FromLevel}-{a.ToLevel} moved");
            string Flat(SpecBracket x) => string.Join("|", x.Lists().Select(l => l.Item1 + "=" + string.Join(",", l.Item2.Select(e => e.Do + "?" + string.Join("&", e.When))))) + "#" + x.AoeMinTargets;
            if (a.FromLevel > 50) Require(Flat(a) == Flat(b), $"{job} Lv{a.FromLevel} changed above Lv50");
            else
            {
                Require(Flat(new SpecBracket { St = a.St, Ogcd = a.Ogcd }) == Flat(new SpecBracket { St = b.St, Ogcd = b.Ogcd }), $"{job} Lv{a.FromLevel} st/ogcd changed");
                if (Flat(a) != Flat(b)) notes.Add($"{job}{a.FromLevel}");
            }
        }
    }
    return "changed brackets: " + string.Join(",", notes);
});

// ---------- band 1-15 ----------
Check("1-15", "MRD Lv3 single target: 重劈 only", () =>
{
    var used = Gcds(Drive(Kit("MRD", 3, all, "l3"), 0, 15));
    Require(used.Count >= 4 && used.All(a => a == "mrd.heavy_swing"), "Lv3: " + string.Join(",", used));
    return string.Join(",", used.Take(6));
});
Check("1-15", "MRD Lv5 alone (solo list dropped): 重劈 -> 凶殘裂 combo, not 重劈 only", () =>
{
    var used = Gcds(Drive(Kit("MRD", 5, all, "l5"), 0, 20));
    Require(used.Take(6).SequenceEqual(new[] { "mrd.heavy_swing", "mrd.maim", "mrd.heavy_swing", "mrd.maim", "mrd.heavy_swing", "mrd.maim" }), "Lv5 solo: " + string.Join(",", used));
    Require(generated["MRD"]!.For(5)!.Solo is { Count: > 0 } s && s.All(e => e.Do == "mrd.heavy_swing"), "generated Lv4-5 solo list no longer 重劈-only (re-check the class spec)");
    return string.Join(",", used.Take(6));
});
Check("1-15", "MRD Lv8 狂暴 is woven at once, 狂暴 never takes a GCD slot", () =>
{
    var used = Drive(Kit("MRD", 8, all, "l8"), 0, 20);
    Require(used.Any(u => u.Ability == "mrd.berserk" && u.Rule.StartsWith("spec.ogcd", StringComparison.Ordinal)), "Lv8: " + Show(used));
    return Show(used, 8);
});
Check("1-15", "MRD Lv12 two enemies: 超壓斧 (2 x 110 > combo average 200); one enemy: no 超壓斧", () =>
{
    var pair = Drive(Kit("MRD", 12, all, "l12p"), 1, 15);
    var gp = Gcds(pair);
    Require(gp.Count >= 4 && gp.All(a => a == "mrd.overpower") && pair.Where(u => OnGcd(u.Ability)).All(u => u.Rule == "spec.aoe"), "Lv12 pair: " + Show(pair));
    var single = Gcds(Drive(Kit("MRD", 12, all, "l12s"), 0, 15));
    Require(!single.Contains("mrd.overpower") && single.Contains("mrd.maim"), "Lv12 single: " + string.Join(",", single));
    // generated spec needed 3 (regression marker for the change)
    Require(generated["MRD"]!.For(12)!.AoeMinTargets == 3, "generated Lv12 aoeMinTargets changed");
    return "pair " + string.Join(",", gp.Take(4)) + " / single " + string.Join(",", single.Take(4));
});
Check("1-15", "MRD Lv15 飛斧 only with quest 65852 斧刃之聲", () =>
{
    Require(Kit("MRD", 15, all, "l15q").Abilities.ContainsKey("mrd.tomahawk"), "Lv15 with 65852 lacks 飛斧");
    Require(!Kit("MRD", 15, all.Where(q => q != 65852), "l15n").Abilities.ContainsKey("mrd.tomahawk"), "Lv15 without 65852 owns 飛斧");
    Require(!Kit("MRD", 14, all, "l14").Abilities.ContainsKey("mrd.tomahawk"), "Lv14 owns 飛斧");
    return "gated";
});

// ---------- band 16-30 ----------
Check("16-30", "MRD Lv28 single target: 重劈 -> 凶殘裂 -> 暴風斬", () =>
{
    var used = Gcds(Drive(Kit("MRD", 28, all, "l28"), 0, 20));
    Require(used.Take(6).SequenceEqual(new[] { "mrd.heavy_swing", "mrd.maim", "war.storm_path", "mrd.heavy_swing", "mrd.maim", "war.storm_path" }), "Lv28: " + string.Join(",", used));
    return string.Join(",", used.Take(6));
});
Check("16-30", "MRD Lv28 two enemies keep the combo (2 x 110 < 260); three enemies: 超壓斧", () =>
{
    var two = Gcds(Drive(Kit("MRD", 28, all, "l28two"), 1, 15));
    Require(!two.Contains("mrd.overpower") && two.Contains("war.storm_path"), "Lv28 two: " + string.Join(",", two));
    var three = Drive(Kit("MRD", 28, all, "l28three"), 2, 15);
    Require(Gcds(three).Count >= 4 && Gcds(three).All(a => a == "mrd.overpower"), "Lv28 three: " + Show(three));
    return "two " + string.Join(",", two.Take(3)) + " / three " + string.Join(",", Gcds(three).Take(3));
});
Check("16-30", "MRD Lv28 three enemies joining after 凶殘裂: 暴風斬 (380) finishes the combo before 超壓斧 (330)", () =>
{
    // GCDs at 0, 2.5, 5.0 s: extras join at 4 s, after 凶殘裂 at 2.5 s
    var used = Gcds(Drive(Kit("MRD", 28, all, "l28join"), 2, 15, addExtraAtSecond: 4));
    Require(used.Take(4).SequenceEqual(new[] { "mrd.heavy_swing", "mrd.maim", "war.storm_path", "mrd.overpower" }), "Lv28 join: " + string.Join(",", used));
    return string.Join(",", used.Take(5));
});
Check("16-30", "Lv30 MRD/WAR 戰慄 only with quest 65855; WAR Lv30 rotation equals MRD Lv30", () =>
{
    Require(Kit("MRD", 30, all, "l30").Abilities.ContainsKey("mrd.thrill_of_battle") && !Kit("MRD", 30, all.Where(q => q != 65855), "l30n").Abilities.ContainsKey("mrd.thrill_of_battle"), "戰慄 gate");
    var m = Gcds(Drive(Kit("MRD", 30, all, "m30"), 0, 15)); var w = Gcds(Drive(Kit("WAR", 30, all, "w30"), 0, 15));
    Require(m.SequenceEqual(w), "MRD " + string.Join(",", m) + " / WAR " + string.Join(",", w));
    return string.Join(",", m.Take(6));
});

// ---------- band 31-50 ----------
Check("31-50", "WAR Lv38 原初之魂 only with quest 66586, spent from gauge (never by MRD)", () =>
{
    var with = Gcds(Drive(Kit("WAR", 38, all, "w38"), 0, 60));
    Require(with.Contains("war.inner_beast"), "WAR Lv38 with 66586: " + string.Join(",", with));
    var without = Gcds(Drive(Kit("WAR", 38, all.Where(q => q != 66586), "w38n"), 0, 60));
    Require(!without.Contains("war.inner_beast"), "WAR Lv38 without 66586 used 原初之魂");
    var mrd = Gcds(Drive(Kit("MRD", 45, all, "m45"), 0, 60));
    Require(mrd.All(a => !a.StartsWith("war.", StringComparison.Ordinal) || a == "war.storm_path"), "MRD Lv45 used a WAR-only action: " + string.Join(",", mrd.Distinct()));
    return $"with {with.Count(a => a == "war.inner_beast")} 原初之魂 in 60 s";
});
Check("31-50", "WAR Lv42 two enemies: 超壓斧 -> 秘銀暴風 with quest 66587; without it the pair keeps the combo", () =>
{
    var with = Gcds(Drive(Kit("WAR", 42, all, "w42"), 1, 15));
    Require(with.Take(4).SequenceEqual(new[] { "mrd.overpower", "war.mythril_tempest", "mrd.overpower", "war.mythril_tempest" }), "WAR Lv42 pair with 66587: " + string.Join(",", with));
    var without = Gcds(Drive(Kit("WAR", 42, all.Where(q => q != 66587), "w42n"), 1, 15));
    Require(!without.Contains("mrd.overpower") && without.Take(3).SequenceEqual(new[] { "mrd.heavy_swing", "mrd.maim", "war.storm_path" }), "WAR Lv42 pair without 66587: " + string.Join(",", without));
    return "with " + string.Join(",", with.Take(4)) + " / without " + string.Join(",", without.Take(3));
});
Check("31-50", "WAR Lv46 gauge from the single-target chain, three enemies join: 鋼鐵旋風 with quest 66589, none without", () =>
{
    var with = Drive(Kit("WAR", 46, all, "w46"), 2, 40, addExtraAtSecond: 20);
    Require(with.Any(u => u.Ability == "war.steel_cyclone" && u.Tick >= 20 * CombatWorld.TicksPerSecond), "WAR Lv46 with 66589: " + Show(with.Where(u => u.Tick >= 20 * CombatWorld.TicksPerSecond), 12));
    var without = Drive(Kit("WAR", 46, all.Where(q => q != 66589), "w46n"), 2, 40, addExtraAtSecond: 20);
    Require(!without.Any(u => u.Ability == "war.steel_cyclone"), "WAR Lv46 without 66589 used 鋼鐵旋風");
    Require(generated["WAR"]!.For(46)!.Aoe.All(e => e.Do != "war.steel_cyclone"), "generated Lv45-47 AoE now lists 鋼鐵旋風 (re-check the class spec)");
    return Show(with.Where(u => u.Tick >= 20 * CombatWorld.TicksPerSecond), 8);
});
Check("31-50", "Lv50 暴風碎 keeps 戰場風暴 (MRD and WAR); WAR 戰嚎 only with quest 66590", () =>
{
    var mrd = Gcds(Drive(Kit("MRD", 50, all, "m50"), 0, 40));
    Require(mrd.Contains("mrd.storm_eye") && mrd.Contains("war.storm_path"), "MRD Lv50: " + string.Join(",", mrd));
    // 戰嚎 may come from the spec oGCD list or from the tank gauge-generator rule (RoleRotation.cs), so every rule counts here.
    var war = Drive(Kit("WAR", 50, all, "w50"), 0, 40, specOnly: false);
    Require(Gcds(war).Contains("mrd.storm_eye") && war.Any(u => u.Ability == "war.infuriate"), "WAR Lv50: " + Show(war, 20));
    var without = Drive(Kit("WAR", 50, all.Where(q => q != 66590), "w50n"), 0, 40, specOnly: false);
    Require(!without.Any(u => u.Ability == "war.infuriate"), "WAR Lv50 without 66590 used 戰嚎");
    return "MRD " + string.Join(",", mrd.Take(7)) + " / WAR 戰嚎 by " + string.Join(",", war.Where(u => u.Ability == "war.infuriate").Select(u => u.Rule).Distinct());
});
Check("31-50", "WAR Lv50 two enemies keep the 戰場風暴 chain (275 < 286); MRD Lv45 two enemies too", () =>
{
    var war = Gcds(Drive(Kit("WAR", 50, all, "w50two"), 1, 15));
    Require(!war.Contains("mrd.overpower"), "WAR Lv50 two: " + string.Join(",", war));
    var mrd = Gcds(Drive(Kit("MRD", 45, all, "m45two"), 1, 15));
    Require(!mrd.Contains("mrd.overpower"), "MRD Lv45 two: " + string.Join(",", mrd));
    return string.Join(",", war.Take(4));
});

var failed = results.Count(r => !r.Passed);
foreach (var r in results) Console.WriteLine($"{(r.Passed ? "PASS" : "FAIL")} [{r.Band}] {r.Name} :: {r.Detail}");
Console.WriteLine($"rotation-MRD checks: {results.Count - failed}/{results.Count} passed");
return failed == 0 ? 0 : 1;
