using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

try
{
    var root = Path.GetFullPath(args.Single());
    string Local(string path) => Path.Combine(root, path);
    var output = new DirectoryInfo(Environment.CurrentDirectory);
    if (output.Parent?.FullName != Path.GetFullPath(Local("work/e27/suite/results")) ||
        !output.Name.StartsWith("post50-stats-", StringComparison.Ordinal) ||
        !Guid.TryParseExact(output.Name["post50-stats-".Length..], "N", out _) ||
        output.Attributes.HasFlag(FileAttributes.ReparsePoint))
        throw new InvalidDataException("Run check.ps1 with a fresh output directory");
    int checks = 0, serial = 0;
    void Need(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException(label);
        ++checks;
    }
    string Fresh(string name)
    {
        var path = Path.Combine(output.FullName, name);
        Need(!Directory.Exists(path) && !File.Exists(path), "reused fixture");
        return Directory.CreateDirectory(path).FullName;
    }

    var baseline = PlayerStatPipeline.Load(root)!;
    var stats = PlayerStatPipeline.LoadForOriginalHost(root, Console.WriteLine)!;
    var health = Bridge.LoadLevelHealth(root)!;
    var recommended = RecommendedGear.Load(root)!;
    var skills = JobData.LoadManifest(Local("data/jobs"));
    Need(stats.PlayableLevelCap == 100 && stats.StatLevel(0) == 1 && stats.StatLevel(101) == 100 &&
        !stats.Knows("THM", 101) && !stats.Knows("UNKNOWN", 51) && health("UNKNOWN", 51) == 1000, "supported range");
    var hpData = JsonNode.Parse(File.ReadAllBytes(Local("data/original-client/level-health.json")))!;
    foreach (var (job, rows) in hpData["maxHp"]!.AsObject())
        for (int level = 1; level <= 50; level++)
        {
            Need(health(job, level) == (int)rows![level - 1]!, $"fallback {job}/{level}");
            Need(JsonSerializer.Serialize(baseline.Compute(job, level, 0, [])) ==
                JsonSerializer.Serialize(stats.Compute(job, level, 0, [])), $"regression {job}/{level}");
        }
    var param = JsonNode.Parse(File.ReadAllBytes(Local("data/original-client/e27-level-cap/paramgrow.json")))!["rows"]!;
    for (int level = 51; level <= 100; level++)
    {
        var row = param[level - 1]!;
        var plain = stats.Compute("THM", level, 0, []);
        var sped = stats.Compute("THM", level, 0, [], [new FoodBonus(46, 250, 0, false)]);
        Need(plain.Values["SpellSpeed"] == (int)row["BaseSpeed"]! &&
            sped.GcdFactor == (1000 - 32500 / (int)row["LevelModifier"]!) / 1000.0, $"ParamGrow {level}");
        Need(plain.MaxHp == health("THM", level) && plain.MaxHp == plain.ReferenceHp &&
            stats.ReferenceK("THM", level) == baseline.ReferenceK("THM", 50), $"reference {level}");
        Need(plain.OutputScale != 1 && plain.OutputScale > 0, $"output {level}");
    }
    Need(stats.HpFor("WHM", 90, 406) == 3538, "Lv90 HP reference");
    foreach (var (level, main, hp, oth, tank) in new (int, int, int, double, double)[]
        { (51, 204, 1410, 78.9, 59.5), (55, 210, 1450, 94.5, 73.5), (60, 218, 1500, 114, 91),
          (70, 292, 1700, 125, 105), (80, 340, 2000, 165, 115), (90, 390, 3000, 195, 156), (100, 440, 4000, 237, 190) })
    {
        Need(stats.Compute("THM", level, 0, []).Values["Determination"] == main &&
            stats.HpFor("THM", level, main) == hp && stats.HpFor("GLA", level, main) == hp * 13 / 10, $"anchor {level}");
        foreach (var (job, stat, paramId, modifier, slope) in new[] { ("THM","INT",4,105,oth), ("GLA","STR",1,95,tank) })
        {
            var result = stats.Compute(job, level, 0, [], [new FoodBonus(paramId, 150, 0, false)]);
            var fAtk = 100 + Math.Floor(slope * (main * modifier / 100 + 150 - main) / main);
            var k = fAtk / 100 * (main * modifier / 1000) / 100 * stats.TraitMultiplier(job, level);
            Need(result.Values[stat] == main * modifier / 100 + 150 && Math.Abs(result.DamagePerPotency - k) < 0.000051,
                $"attack slope {job}/{level}");
        }
    }
    Console.WriteLine("CHECK original levels and HP, all 50 ParamGrow rows, tank and caster growth");

    // Missing, truncated, bad order, conflicting and partial references must never activate a partial range.
    var fixture = Fresh("bad-table");
    var data = Directory.CreateDirectory(Path.Combine(fixture, "data/original-client")).FullName;
    foreach (var name in new[] { "thm-progression.json", "level-health.json" })
        File.Copy(Local("data/original-client/" + name), Path.Combine(data, name));
    var table = Path.Combine(Directory.CreateDirectory(Path.Combine(data, "e27-level-cap")).FullName, "level-mods.json");
    void Fallback(string label)
    {
        var diagnostics = new List<string>();
        var fallback = PlayerStatPipeline.LoadForOriginalHost(fixture, diagnostics.Add)!;
        Need(fallback.StatLevel(90) == 50 && !fallback.Knows("THM", 51) &&
            fallback.ReferenceK("THM", 51) == 0 && Bridge.LoadLevelHealth(fixture)!("THM", 51) == health("THM", 50) &&
            diagnostics.Single().Contains("retaining Lv1-50", StringComparison.Ordinal), "fallback " + label);
    }
    Fallback("absent");
    File.WriteAllText(table, "{");
    Fallback("truncated");
    var source = File.ReadAllBytes(Local("data/original-client/e27-level-cap/level-mods.json"));
    foreach (var (index, key, value) in new[] { (50,"level",50), (89,"main",1), (87,"main",1), (99,"kOther",0), (72,"div",0) })
    {
        var edited = JsonNode.Parse(source)!;
        edited["levels"]![index]![key] = value;
        File.WriteAllText(table, edited.ToJsonString());
        Fallback(key);
    }
    Console.WriteLine("CHECK invalid extension falls back to original 1-50");

    const BindingFlags Hidden = BindingFlags.NonPublic | BindingFlags.Instance;
    T Read<T>(Bridge bridge, string name) => (T)typeof(Bridge).GetField(name, Hidden)!.GetValue(bridge)!;
    foreach (var (job, level, territory) in new[] {
        ("THM",49,138), ("THM",50,138), ("THM",51,138), ("GLA",51,138),
        ("THM",60,138), ("THM",100,138), ("THM",51,130) })
    {
        string actor = $"stats-{job.ToLowerInvariant()}-{level}-{territory}";
        var state = Fresh(actor);
        Operation Op() => new("stats-prepare-" + ++serial, Bridge.Owner, actor);
        using (var setup = new RunService(skills, Path.Combine(state, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true })
        {
            setup.CreateCharacter(Op(), job);
            setup.GrantCareerExperience(Op(), job, Enumerable.Range(1, level - 1).Sum(RunService.CareerExperienceToNext));
            Need(setup.PermanentLevel(setup.GetCharacter(Bridge.Owner, actor).Career, job) == level, "new role " + actor);
        }
        var config = new Args(root, state, 0, territory, false, 0, false, "Stat check", false) { ExplicitTerritory = true };
        int passes = level == 51 && territory == 138 && job == "THM" ? 2 : 1;
        for (int pass = 0; pass < passes; pass++)
        {
            using var bridge = new Bridge(config);
            bridge.Load();
            bridge.Drain();
            var fields = Read<FieldWorlds>(bridge, "fields");
            var runs = Read<RunService>(bridge, "runs");
            Need(bridge.CharacterId == actor && fields.Present(actor) == (territory == 138), "role/field " + actor);
            int CheckEntry(int expected)
            {
                bridge.Handle(new JsonObject { ["type"] = "hello" });
                var reply = bridge.Drain().Select(line => JsonNode.Parse(line)!.AsObject()).ToArray();
                var entered = reply.Single(x => (string?)x["type"] == "entered");
                var changes = reply.Single(x => (string?)x["type"] == "stats");
                var (gear, tribe) = runs.EquippedGear(Bridge.Owner, actor);
                var rows = gear.Where(g => g.Condition > 0).Select(g => (Row: runs.FindItem(g.ItemId), g.Hq))
                    .Where(g => g.Row != null).Select(g => (g.Row!, g.Hq));
                var reference = stats.Compute(job, expected, tribe, rows);
                Need((int)entered["territory"]! == territory && (int)entered["level"]! == level &&
                     (int)changes["level"]! == expected && (string?)changes["jobId"] == job, "identity " + actor);
                Need((int)entered["hpMax"]! == reference.MaxHp &&
                     JsonNode.DeepEquals(changes["values"], JsonSerializer.SerializeToNode(reference.Values)), "emitted values " + actor);
                var profile = runs.GetCharacter(Bridge.Owner, actor);
                Need(runs.PermanentLevel(profile.Career, job) == level, "unchanged career " + actor);
                if (territory == 138)
                    Need(profile.Run!.PermanentLevelAtEntry == expected &&
                        bridge.StudySnapshot()!.Actors.Single(x => x.Id == actor).MaxHealth == reference.MaxHp, "field actor " + actor);
                else Need((int)entered["hp"]! == reference.MaxHp, "town HP");
                Console.WriteLine($"CHECK {actor} pass={pass} effective={expected} hp={reference.MaxHp} naked={reference.ReferenceHp} det={reference.Values["Determination"]} speed={reference.Values["SpellSpeed"]}");
                return reference.MaxHp;
            }
            int startingHp = CheckEntry(level);
            if (pass > 0 || territory != 138 || job != "THM" || level is not (51 or 100)) continue;
            void Ally(int expected)
            {
                bridge.Handle(new JsonObject { ["type"]="command", ["name"]="recruit gla" });
                bridge.Drain();
                CheckEntry(expected);
                var ally = bridge.StudySnapshot()!.Actors.Single(s => s.Id.StartsWith("companion-", StringComparison.Ordinal));
                var want = recommended.Stats(stats, ally.JobId, expected, runs.FindItem)!;
                Need(ally.MaxHealth == want.MaxHp, $"ally {expected} got {ally.MaxHealth} want {want.MaxHp}");
                bridge.Handle(new JsonObject { ["type"]="command", ["name"]="disband" });
                bridge.Drain();
                Console.WriteLine($"CHECK ally {ally.JobId} level={expected} hp={ally.MaxHealth}");
            }
            Ally(level);
            // The test only supplies a territory cap. Normal leave and entry create the new RunState.
            var feet = bridge.StudyPlayerFeet()!.Value;
            foreach (int cap in new[] { 50, 18, 60, 0 })
            {
                long tick = Read<long>(bridge, "tick");
                fields.Leave(actor, "post50-check", tick);
                if (cap == 0) fields.LevelSync.Remove(territory); else fields.LevelSync[territory] = cap;
                fields.EnterAt(runs.GetCharacter(Bridge.Owner, actor).Career, territory, feet, 0, tick);
                int effective = cap == 0 ? level : Math.Min(level, cap);
                int changed = CheckEntry(effective);
                if (cap == 50 || cap == 60) Ally(effective);
                if (cap == 0) Need(changed == startingHp, "restore after sync");
            }
            // Isolate the old food-only fallback by supplying the status, not changing a real inventory.
            Environment.SetEnvironmentVariable("OF_PLAYER_STATS", "0");
            try
            {
                long now = Read<long>(bridge, "tick");
                typeof(Bridge).GetField("foodRow", Hidden)!.SetValue(bridge, 9);
                typeof(Bridge).GetMethod("AddEventStatus", Hidden)!.Invoke(bridge, [actor, 48, now + 10, actor]);
                var apply = typeof(Bridge).GetMethod("ApplyPlayerStats", Hidden)!;
                apply.Invoke(bridge, [now]);
                int nakedVit = stats.BaseAttributes(job, level, 0)["VIT"];
                Need(bridge.StudySnapshot()!.Actors.Single(x => x.Id == actor).MaxHealth == stats.HpFor(job, level, nakedVit + 12), "active food");
                apply.Invoke(bridge, [now + 10]);
                Need(bridge.StudySnapshot()!.Actors.Single(x => x.Id == actor).MaxHealth == health(job, level), "expired food");
                Console.WriteLine($"CHECK food Lv{level} active and expired");
            }
            finally { Environment.SetEnvironmentVariable("OF_PLAYER_STATS", null); }
        }
    }
    Console.WriteLine($"PASS {checks} checks, fresh in-process Bridge only");
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine("FAILED " + error);
    return 1;
}
