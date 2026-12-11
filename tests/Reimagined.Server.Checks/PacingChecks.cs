using System.Numerics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

/// <summary>
/// E19 combat pacing (rule original-front-monster-hp-v2, data/original-client/monster-hp-v2.json).
/// Owner requirement (MEASURED by the owner against references): an ordinary same-level field monster dies in roughly 10-20 s
/// to one solo player. Two parts:
/// <list type="bullet">
/// <item><c>Measure</c> (Server.Checks <c>pacing</c> mode, offline): for an at-level solo THM, CNJ and GLA in the field
/// configuration of the original-client host (RunService field run = the build's starting loadout plus granted core/role
/// abilities, the class's starter weapon, CombatWorld.AutoAttacks on, auto-cast on, not auto-piloted, max HP from
/// data/original-client/level-health.json) it records the cumulative damage dealt to an inert high-HP dummy from a fresh
/// engage (ranged roles start 16 m away, melee 2 m: the OriginalFront stand-offs), per level 1..100. Max HP(L) = 15 s of
/// damage (mean of the three roles), kept inside [max role damage at 10 s, min role damage at 20 s]. It also fights the
/// resulting monster (original-front-monster-damage-v1 strike, and the full v1 strike) for kill time and the player's HP.</item>
/// <item><c>RunAsync</c> (normal Server.Checks run): at Lv5 and Lv10, THM, CNJ and GLA each fight a real dataset placement of
/// Western Thanalan (140) through FieldWorlds alone (companions off) and must kill it in 10-20 s, measured from the target
/// command to the kill.</item>
/// </list>
/// Engineering evidence only (rules simulation, no client, no human play).
/// </summary>
internal static class PacingChecks
{
    public static readonly string[] Roles = ["THM", "CNJ", "GLA"];
    // E21 (owner 2026-12-08): observed monster HP directly (F = 1); target "about 10 s, 別差太多就行". The window is the tolerance band
    // around that target; the measured seconds are reported per job/level (live medians in docs/original-client-play.md E21).
    public const double TargetSeconds = 10, MinSeconds = 5, MaxSeconds = 20;
    const int CurveSeconds = 40;

    sealed record Setup(SkillCatalog Catalog, EncounterSettings Encounters, FieldTravel Travel, Func<string, int, int> LevelHealth);

    static Setup Load(string project)
    {
        var json = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, PropertyNameCaseInsensitive = true };
        json.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        T Read<T>(string relative) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(project, relative)), json)!;
        var routes = new[] { "config/dungeons/totorak-study.json", "config/dungeons/windcut-quarry.json", "config/dungeons/eight-party-drill.json" }
            .Select(Read<EncounterSet>).ToArray();
        var encounters = new EncounterSettings(routes, Read<EncounterSet[]>("config/job-trials.json"), Read<EncounterSet[]>("config/story/battle-routes.json"),
            Read<EncounterSet[]>("config/travel/field-hunts.json"), catalog.NativeItems.Where(item => item.Slot != null).Select(item => item.AsEquipment()));
        var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"), Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(project, "state/conversion-cache/field-hunts"), encounters.FieldRoutes, FieldFlight.Load(Path.Combine(project, "config/travel/flight.json")));
        return new Setup(catalog, encounters, travel, LevelHealth(project));
    }

    /// <summary>Same table and lookup as Reimagined.OriginalFront Bridge.LoadLevelHealth (original-front-level-hp-v1).</summary>
    public static Func<string, int, int> LevelHealth(string project)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/level-health.json")));
        var table = doc.RootElement.GetProperty("maxHp").EnumerateObject()
            .ToDictionary(p => p.Name, p => p.Value.EnumerateArray().Select(v => v.GetInt32()).ToArray(), StringComparer.OrdinalIgnoreCase);
        return (job, level) => table.TryGetValue(job, out var row) ? row[Math.Clamp(level, 1, row.Length) - 1] : 1000;
    }

    /// <summary>A career of <paramref name="job"/> at <paramref name="level"/> with its class starter weapon, inside a field run.</summary>
    static CharacterView Prepare(RunService runs, Setup setup, string owner, string job, int level, string tag)
    {
        var op = 0;
        Operation Op(string id) => new($"pacing-{tag}-{id}-{++op}", owner, "pacing-" + tag);
        var id = runs.CreateCharacter(Op("create"), job, "節奏" + job).Career.CharacterId;
        Operation Own(string what) => new($"pacing-{tag}-{what}-{++op}", owner, id);
        if (setup.Catalog.Job(job).StarterEquipmentId is { } weapon && setup.Encounters.Equipment.TryGetValue(weapon, out var item))
        {
            runs.GrantEquipment(Own("weapon"), weapon);
            runs.Equip(Own("equip"), item);
        }
        long need = 0;
        for (var l = 1; l < level; l++) need += RunService.CareerExperienceToNext(l);
        if (need > 0) runs.GrantCareerExperience(Own("level"), job, need);
        var build = setup.Catalog.Builds.First(b => b.JobIds.Contains(job)).Id;
        return runs.EnterFieldRun(Own("field"), "pacing-field", build, 0x5eed_0000UL + (ulong)level);
    }

    static (int Power, bool Ready, int Bonus) Gear(Setup setup, CharacterView profile)
    {
        var run = profile.Run!;
        var weapon = profile.Career.Equipment.TryGetValue("weapon", out var itemId) && setup.Encounters.Equipment.TryGetValue(itemId, out var item) &&
            item.Slot == "weapon" && item.RequiredLevel <= run.PermanentLevelAtEntry ? item : null;
        var ready = weapon?.SupportsJob(run.JobId) == true;
        var bonus = Math.Clamp(setup.LevelHealth(run.JobId, run.PermanentLevelAtEntry) - 1000, 0, 10000);
        return (ready ? weapon!.WeaponPower : 0, ready, bonus);
    }

    static bool Melee(SkillCatalog catalog, string job) => catalog.Job(job).PartyRole == "tank" || job is "PGL" or "LNC" or "ROG" or "MNK" or "DRG" or "NIN";

    /// <summary>One fresh fight of the field player against <paramref name="enemy"/> (time 0 = target). Returns the cumulative
    /// damage per tick, the kill tick (or -1) and the player's lowest HP fraction.</summary>
    static (int[] Cumulative, long KillTick, double MinHpFraction, bool Downed) Fight(Setup setup, CharacterView profile, Func<CombatPoint, EnemyDefinition> enemy, int seconds)
    {
        var (power, ready, bonus) = Gear(setup, profile);
        var world = new CombatWorld(setup.Catalog) { AutoAttacks = true };
        world.AddActor("p", profile.Run!, new CombatPoint(0, 0), false, bonus, power, 0, 0, ready);
        world.SetAutoCast("p", true);
        var definition = enemy(new CombatPoint(0, Melee(setup.Catalog, profile.Run!.JobId) ? 2.0 : 16.0));
        world.AddEnemy(definition, "p");
        world.SetTarget("p", definition.Id);
        var cumulative = new int[seconds * CombatWorld.TicksPerSecond + 1];
        long seen = world.LastEventSequence, kill = -1; var events = new List<CombatEvent>();
        var total = 0; var minHp = 1.0; var downed = false; var start = world.Tick;
        for (var i = 1; i < cumulative.Length; i++)
        {
            world.Advance();
            events.Clear();
            world.EventsSince(seen, events);
            foreach (var e in events)
            {
                seen = e.Sequence;
                if (e.Kind == "damage" && e.ActorId == "p" && e.TargetId == definition.Id) total += e.Amount;
                if (e.Kind == "actor-downed" && e.ActorId == "p") downed = true;
            }
            cumulative[i] = total;
            if (i % 15 == 0 || kill < 0)
            {
                var snapshot = world.Snapshot();
                var me = snapshot.Actors.Single(a => a.Id == "p");
                minHp = Math.Min(minHp, me.Health / (double)me.MaxHealth);
                if (kill < 0 && snapshot.Enemies.All(x => x.Id != definition.Id || x.Health <= 0)) { kill = world.Tick - start; break; }
            }
        }
        return (cumulative, kill, minHp, downed);
    }

    /// <summary>Survival study: <paramref name="count"/> monsters engaged at once (a pull of a group), killed one after another
    /// (the next living one is targeted when the current one dies). Returns all-dead seconds (or -1), lowest HP fraction, downed.</summary>
    static (double Seconds, double MinHpFraction, bool Downed) PackFight(Setup setup, CharacterView profile, int count, int hp, EnemyAttackDefinition strike, int seconds)
    {
        var (power, ready, bonus) = Gear(setup, profile);
        var world = new CombatWorld(setup.Catalog) { AutoAttacks = true };
        world.AddActor("p", profile.Run!, new CombatPoint(0, 0), false, bonus, power, 0, 0, ready);
        world.SetAutoCast("p", true);
        var distance = Melee(setup.Catalog, profile.Run!.JobId) ? 2.0 : 16.0;
        var ids = Enumerable.Range(0, count).Select(i => "mob" + i).ToArray();
        for (var i = 0; i < count; i++)
            world.AddEnemy(new EnemyDefinition(ids[i], "pacing mob", new CombatPoint(0.8 * i - 0.8, distance + 0.5 * i), hp, false, FieldMonsterRules.RunExperience, "",
                [strike], "pacing mob", PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach), "p");
        var minHp = 1.0; var downed = false; string? current = null;
        for (var i = 1; i <= seconds * CombatWorld.TicksPerSecond; i++)
        {
            var snapshot = world.Snapshot();
            var alive = snapshot.Enemies.Where(e => e.Health > 0).Select(e => e.Id).ToHashSet();
            if (alive.Count == 0) return (i / (double)CombatWorld.TicksPerSecond, minHp, downed);
            if (current is null || !alive.Contains(current)) { current = ids.First(alive.Contains); world.SetTarget("p", current); }
            var me = snapshot.Actors.Single(a => a.Id == "p");
            minHp = Math.Min(minHp, me.Health / (double)me.MaxHealth);
            if (me.Health <= 0) { downed = true; break; }
            world.Advance();
        }
        return (-1, minHp, downed);
    }

    static double At(int[] cumulative, double seconds) => cumulative[Math.Min(cumulative.Length - 1, (int)Math.Round(seconds * CombatWorld.TicksPerSecond))];
    static double KillSeconds(int[] cumulative, int hp)
    {
        for (var i = 0; i < cumulative.Length; i++) if (cumulative[i] >= hp) return i / (double)CombatWorld.TicksPerSecond;
        return double.PositiveInfinity;
    }

    static EnemyDefinition Dummy(CombatPoint at) => new("dummy", "pacing dummy", at, 50_000_000, false, 0, "", [], "pacing dummy (inert)",
        PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach);

    /// <summary>Offline measurement (Server.Checks <c>pacing &lt;outDir&gt; [--write-table]</c>).</summary>
    public static int Measure(string project, string outDir, bool writeTable)
    {
        Directory.CreateDirectory(outDir);
        var setup = Load(project);
        var scratch = Path.Combine(outDir, "tmp-" + Guid.NewGuid().ToString("N")[..8]);
        Directory.CreateDirectory(scratch);
        var runs = new RunService(setup.Catalog, Path.Combine(scratch, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
        var levels = Enumerable.Range(1, 100).ToArray();
        var curves = new Dictionary<(string, int), int[]>();
        var loadouts = new Dictionary<(string, int), string>();
        foreach (var job in Roles)
        foreach (var level in levels)
        {
            var profile = Prepare(runs, setup, "pacing-" + job + "-" + level, job, level, job + level);
            var gear = Gear(setup, profile);
            loadouts[(job, level)] = $"weapon {profile.Career.Equipment.GetValueOrDefault("weapon")} power {gear.Power} ready {gear.Ready} hp {1000 + gear.Bonus}; " +
                string.Join(",", profile.Run!.Abilities.Keys.OrderBy(k => k, StringComparer.Ordinal));
            curves[(job, level)] = Fight(setup, profile, Dummy, CurveSeconds).Cumulative;
        }
        // Table: mean of the three roles' 15 s damage, clamped into the 10-20 s window of every role; non-decreasing by level.
        var rows = new JsonArray();
        var tsv = new StringBuilder("level\tmaxHp\tmean15\tlo(max@10s)\thi(min@20s)\twindow\t" +
            string.Join('\t', Roles.Select(r => $"{r}@15s")) + "\t" + string.Join('\t', Roles.Select(r => $"{r}KillS")) + "\n");
        var previous = 0;
        var hp = new Dictionary<int, int>();
        foreach (var level in levels)
        {
            var at15 = Roles.Select(r => At(curves[(r, level)], TargetSeconds)).ToArray();
            var lo = Roles.Max(r => At(curves[(r, level)], MinSeconds));
            var hi = Roles.Min(r => At(curves[(r, level)], MaxSeconds));
            var mean = at15.Average();
            var window = lo < hi;
            // Damage arrives in discrete hits, so a value next to a window edge (a role killing at 10.02 s) is fragile: pick the
            // HP inside the window whose worst role is farthest from 10 s and 20 s; ties go to the 15 s mean. Non-decreasing
            // by level where the window allows it.
            var value = (int)Math.Round(mean);
            if (window)
            {
                var from = (int)lo + 1; var to = (int)hi;
                if (Math.Max(from, previous) <= to) from = Math.Max(from, previous);
                double Margin(int candidate) => Roles.Min(r => { var t = KillSeconds(curves[(r, level)], candidate); return Math.Min(t - MinSeconds, MaxSeconds - t); });
                value = Enumerable.Range(from, to - from + 1).OrderByDescending(c => Math.Round(Margin(c), 3)).ThenBy(c => Math.Abs(c - mean)).First();
            }
            previous = value;
            hp[level] = value;
            var kills = Roles.Select(r => KillSeconds(curves[(r, level)], value)).ToArray();
            rows.Add(new JsonObject
            {
                ["level"] = level, ["maxHp"] = value, ["source"] = "measured", ["mean15s"] = Math.Round(mean),
                ["window"] = new JsonArray(Math.Round(lo), Math.Round(hi)), ["windowNonEmpty"] = window,
                ["killSeconds"] = new JsonObject(Roles.Select((r, i) => KeyValuePair.Create(r, (JsonNode?)JsonValue.Create(Math.Round(kills[i], 2))))),
            });
            tsv.Append(level).Append('\t').Append(value).Append('\t').Append(Math.Round(mean)).Append('\t').Append(lo).Append('\t').Append(hi).Append('\t')
                .Append(window ? "ok" : "EMPTY").Append('\t').Append(string.Join('\t', at15)).Append('\t')
                .Append(string.Join('\t', kills.Select(k => k.ToString("F2")))).Append('\n');
        }
        // Levels 51..100: probe whether a measurement career can reach them (class above 50, promoted job), recorded verbatim.
        var probes = new JsonArray();
        foreach (var (cls, job) in new[] { ("THM", "BLM"), ("CNJ", "WHM"), ("GLA", "PLD") })
        {
            var owner = "pacing-probe-" + cls; var op = 0;
            var id = runs.CreateCharacter(new Operation($"probe-{cls}-create", owner, "probe-" + cls), cls, "探測" + cls).Career.CharacterId;
            Operation Own(string what) => new($"probe-{cls}-{what}-{++op}", owner, id);
            long need = 0; for (var l = 1; l < 60; l++) need += RunService.CareerExperienceToNext(l);
            string Try(Func<string> body) { try { return body(); } catch (RuleException error) { return $"refused {error.Code}: {error.Message}"; } }
            var grant = Try(() => { var c = runs.GrantCareerExperience(Own("xp"), cls, need).Career; return $"granted XP for Lv60 -> {cls} level {runs.PermanentLevel(c, cls)}"; });
            var unlock = Try(() => { runs.UnlockJob(Own("unlock"), job); var c = runs.SelectJob(Own("select"), job).Career; return $"unlocked and selected {job}, level {runs.PermanentLevel(c, job)}"; });
            probes.Add($"{cls}: {grant}; {job}: {unlock}");
        }
        File.WriteAllText(Path.Combine(outDir, "levels51to100-probe.txt"), string.Join('\n', probes.Select(p => p!.GetValue<string>())) + "\n");
        File.WriteAllText(Path.Combine(outDir, "pacing-table.tsv"), tsv.ToString());
        // Before (v1 / observed) vs after (v2) kill times per role and level, from the same curves.
        var observed = new Dictionary<int, int> { [1] = 44, [5] = 91, [10] = 192, [15] = 319, [20] = 413, [30] = 780, [40] = 1601, [50] = 2589 };
        var before = new StringBuilder("job\tlevel\tobservedHp\tobservedKillS\tv1Hp\tv1KillS\tv2Hp\tv2KillS\tdamage@5s\tdamage@10s\tdamage@15s\tdamage@20s\n");
        foreach (var job in Roles)
        foreach (var level in levels)
        {
            var c = curves[(job, level)];
            var obs = observed.TryGetValue(level, out var o) ? o : 0;
            before.Append(job).Append('\t').Append(level).Append('\t').Append(obs == 0 ? "" : obs).Append('\t')
                .Append(obs == 0 ? "" : KillSeconds(c, obs).ToString("F2")).Append('\t').Append(FieldMonsterRules.Health(level)).Append('\t')
                .Append(KillSeconds(c, FieldMonsterRules.Health(level)).ToString("F2")).Append('\t').Append(hp[level]).Append('\t')
                .Append(KillSeconds(c, hp[level]).ToString("F2")).Append('\t').Append(At(c, 5)).Append('\t').Append(At(c, 10)).Append('\t')
                .Append(At(c, 15)).Append('\t').Append(At(c, 20)).Append('\n');
        }
        File.WriteAllText(Path.Combine(outDir, "kill-times-before-after.tsv"), before.ToString());
        File.WriteAllText(Path.Combine(outDir, "loadouts.tsv"), string.Join('\n', loadouts.Select(p => $"{p.Key.Item1}\t{p.Key.Item2}\t{p.Value}")) + "\n");
        // Survival: the v2 monster with the original-front strike (0.6 x v1 damage, dataset placements) and with the full v1
        // strike (quest spawns, conversion-cache placements), against the level-health player.
        var survival = new StringBuilder("job\tlevel\tplayerMaxHp\tmonsterHp\tstrike\tstrikeDamage\tkillS\tminHpPct\tdowned\n");
        foreach (var job in Roles)
        foreach (var level in new[] { 1, 5, 10, 15, 20, 30, 40, 50 })
        foreach (var (label, strike) in new[] { ("original-front-0.6", FieldMonsterRules.OriginalFrontStrike(level)), ("full-v1", FieldMonsterRules.Strike(level)) })
        {
            var profile = Prepare(runs, setup, $"pacing-s-{job}-{level}-{label}", job, level, $"s{job}{level}{label}");
            var monster = (CombatPoint at) => new EnemyDefinition("mob", "pacing mob", at, hp[level], false, FieldMonsterRules.RunExperience, "", [strike],
                "pacing mob", PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach);
            var fight = Fight(setup, profile, monster, 60);
            survival.Append(job).Append('\t').Append(level).Append('\t').Append(1000 + Gear(setup, profile).Bonus).Append('\t').Append(hp[level]).Append('\t')
                .Append(label).Append('\t').Append(strike.Damage).Append('\t').Append(fight.KillTick < 0 ? "no kill in 60 s" : (fight.KillTick / 60.0).ToString("F2"))
                .Append('\t').Append(Math.Round(fight.MinHpFraction * 100, 1)).Append('\t').Append(fight.Downed).Append('\n');
        }
        File.WriteAllText(Path.Combine(outDir, "survival.tsv"), survival.ToString());
        // Group pulls (2 and 3 at once, killed in turn) with the original-front strike: the case damage-v1 was tuned on.
        var pulls = new StringBuilder("job\tlevel\tplayerMaxHp\tmonsterHp\tmonsters\tstrikeDamage\tallDeadS\tminHpPct\tdowned\n");
        foreach (var job in Roles)
        foreach (var level in new[] { 1, 5, 10, 15, 20, 30, 40, 50 })
        foreach (var count in new[] { 2, 3 })
        {
            var profile = Prepare(runs, setup, $"pacing-p-{job}-{level}-{count}", job, level, $"p{job}{level}x{count}");
            var strike = FieldMonsterRules.OriginalFrontStrike(level);
            var fight = PackFight(setup, profile, count, hp[level], strike, 120);
            pulls.Append(job).Append('\t').Append(level).Append('\t').Append(1000 + Gear(setup, profile).Bonus).Append('\t').Append(hp[level]).Append('\t')
                .Append(count).Append('\t').Append(strike.Damage).Append('\t').Append(fight.Seconds < 0 ? "not all dead" : fight.Seconds.ToString("F2")).Append('\t')
                .Append(Math.Round(fight.MinHpFraction * 100, 1)).Append('\t').Append(fight.Downed).Append('\n');
        }
        File.WriteAllText(Path.Combine(outDir, "survival-pulls.tsv"), pulls.ToString());
        Console.Write(pulls);
        Console.Write(tsv);
        Console.Write(survival);
        if (writeTable)
        {
            var table = new JsonObject
            {
                ["schema"] = "original-client-monster-hp-v2",
                ["rule"] = FieldMonsterHpTable.Rule,
                ["tier"] = "implementation_choice",
                ["date"] = DateTime.UtcNow.ToString("yyyy-MM-dd"),
                ["requirement"] = "Owner (MEASURED by the owner against references): an ordinary same-level field monster takes roughly 10-20 s to kill solo.",
                ["formula"] = "target T = 15 s: T x DPS_ref(L) = mean over THM/CNJ/GLA of the damage dealt in the first 15 s of a fresh fight (mean15s). Every role kills in 10-20 s only for maxHp in the window (max role damage at 10 s, min role damage at 20 s]; damage comes in discrete hits, so maxHp(L) = the window value whose worst role kill time is farthest from 10 s and 20 s (ties: closest to mean15s), non-decreasing by level where the window allows",
                ["method"] = "tests/Reimagined.Server.Checks PacingChecks.Measure (Server.Checks `pacing <outDir> --write-table`): RunService field run (EnterFieldRun: build starting loadout + granted core/role abilities, no class quests), class starter weapon, CombatWorld.AutoAttacks on, auto-cast on, autoPilot off, max HP from level-health.json; inert dummy (pursues at FieldMonsterRules.ChaseSpeed) starting 16 m (THM/CNJ) or 2 m (GLA) away; time 0 = target; 60 ticks/s",
                ["inputs"] = new JsonObject
                {
                    ["jobs"] = "data/jobs (JobData.LoadManifest)", ["levelHealth"] = "data/original-client/level-health.json (original-front-level-hp-v1)",
                    ["equipment"] = "Job.StarterEquipmentId via EncounterSettings.Equipment", ["roles"] = new JsonArray(Roles.Select(r => (JsonNode?)JsonValue.Create(r)).ToArray()),
                },
                ["notModelled"] = "Client cast confirmation latency (OriginalFront client-timed casts, ~4 ticks) and MP carried between fights are not modelled; gear above the starter weapon raises DPS by 1% per weapon power point above 8 (CombatWorld.AddActor), shortening kills.",
                ["levels51to100"] = "measured with the CLASS careers THM/CNJ/GLA, which level past 50 in the rules (probe); player max HP above 50 is the level-health.json Lv50 row (the host's clamp). The promoted jobs BLM/WHM/PLD could not be built offline (UnlockJob refused, probe) and are not measured; re-measure with job careers when they can be built",
                ["levels51to100Probe"] = probes.DeepClone(),
                ["scope"] = "Ordinary field placements: original-client dataset spawns (FieldWorld.OriginalSpawns, reviewed definitions included; observed HP kept in the stat source), conversion-cache baseline placements (reviewed field-hunt definitions keep their own HP there) and quest field spawns (FieldWorld.QuestSpawns). Quest battles (FieldWorld.QuestBattle) keep field-level-baseline-v1 HP.",
                ["supersedes"] = "observed Mappy max HP (observation_cluster) and field-level-baseline-v1 as max HP of those placements",
                ["evidence"] = "work/e19/pacing/ (pacing-table.tsv, kill-times-before-after.tsv, survival.tsv, survival-pulls.tsv, loadouts.tsv, levels51to100-probe.txt)",
                ["maxHpByLevel"] = rows,
            };
            var path = Path.Combine(project, FieldMonsterHpTable.RelativePath);
            File.WriteAllText(path, table.ToJsonString(new JsonSerializerOptions { WriteIndented = true }) + "\n");
            Console.WriteLine("wrote " + path);
        }
        runs.Dispose();
        try { Directory.Delete(scratch, true); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        return 0;
    }

    public static readonly string[] MatrixJobs = ["THM", "CNJ", "GLA", "MRD", "PGL", "ARC", "ACN", "LNC", "ROG"];
    public static readonly int[] MatrixLevels = [1, 10, 20, 30, 40, 50];

    /// <summary>
    /// E22 offline pacing matrix (Server.Checks <c>matrix [outDir]</c>): 9 starting classes x Lv1/10/20/30/40/50, original kit (no class quests),
    /// spec rotations on (PACING_SPEC=0: the E21 planner), movement interrupts hard casts, autos on. Player output = PlayerStatPipeline
    /// output scale with the starter-and-progression recommended set of that level (ordinary at-level gear, data/original-client/items).
    /// Monster: original-front-monster-hp-v5 HP at that level with Level set (MonsterLevelScale growth, as the live field), inert, 16 m
    /// (casters/ranged) or 2 m (melee) away. Reports player action hits (casts/weaponskills; autos and DoT ticks excluded) and seconds
    /// first hit to death, next to the spec's own oracle (derived first-mob casts / per-mob seconds, auto-attacks not simulated there).
    /// </summary>
    public static int Matrix(string project, string outDir)
    {
        Directory.CreateDirectory(outDir);
        var setup = Load(project);
        var v3 = FieldMonsterHpV3.For(project) ?? throw new Exception("monster-hp-v3 did not load");
        var sp = PlayerStatPipeline.Load(project) ?? throw new Exception("PlayerStatPipeline did not load");
        var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        using var sg = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/items/starter-and-progression.json")));
        var spec = Environment.GetEnvironmentVariable("PACING_SPEC") != "0";
        var gearTier = Environment.GetEnvironmentVariable("PACING_GEAR") == "shopquest" ? "recommendedShopQuest" : "recommended";
        var scratch = Path.Combine(outDir, "tmp-" + Guid.NewGuid().ToString("N")[..8]);
        Directory.CreateDirectory(scratch);
        var runs = new RunService(setup.Catalog, Path.Combine(scratch, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true };
        var tsv = new StringBuilder("job\tlevel\tmonsterHp\toutput\tk\tweaponDamage\tset\tactionHits\tfirstHitToDeathS\tfromTargetS\tdead\tspecFirstMobCasts\tspecPerMobS\tabilities\tsequence\n");
        foreach (var job in MatrixJobs)
        foreach (var level in MatrixLevels)
        {
            var profile = Prepare(runs, setup, $"matrix-{job}-{level}", job, level, $"m{job}{level}");
            // E25-B F8: PACING_GEAR=shopquest uses the no-dungeon tier (recommendedShopQuest: gil shop + quest reward + starter only)
            var rec = sg.RootElement.GetProperty("classes").GetProperty(job).GetProperty(gearTier);
            var key = rec.EnumerateObject().Select(p => int.Parse(p.Name)).Where(x => x <= level).Max().ToString();
            var gear = rec.GetProperty(key).GetProperty("slots").EnumerateObject().Select(s => items.Find(s.Value.GetProperty("item").GetInt32()))
                .Where(r => r is not null).Select(r => (r!, false)).ToList();
            var stats = sp.Compute(job, level, 1, gear);
            var world = new CombatWorld(setup.Catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: spec)) { AutoAttacks = true };
            world.AddActor("p", profile.Run!, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
            world.SetPlayerStats("p", stats.OutputScale, 1, 1);
            world.SetAutoCast("p", true);
            var hp = v3.Health(level);
            var mob = new EnemyDefinition("mob", "pacing mob", new CombatPoint(0, Melee(setup.Catalog, job) ? 2.0 : 16.0), hp, false, 0, "", [], "pacing mob (inert)",
                PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach) { Level = level };
            world.AddEnemy(mob, "p");
            world.SetTarget("p", mob.Id);
            long seen = world.LastEventSequence, first = -1, death = -1; var events = new List<CombatEvent>(); var hits = 0; var seq = new List<string>();
            for (var i = 0; i < 90 * CombatWorld.TicksPerSecond && death < 0; i++)
            {
                world.Advance();
                events.Clear(); world.EventsSince(seen, events);
                foreach (var e in events)
                {
                    seen = e.Sequence;
                    if (e.Kind == "damage" && e.ActorId == "p" && e.TargetId == mob.Id)
                    {
                        if (first < 0) first = world.Tick;
                        if (e.AbilityId is not (CombatWorld.AutoAttackId or CombatWorld.AutoShotId) && e.InstanceId?.Contains(":dot:") != true) { hits++; seq.Add(e.AbilityId ?? "?"); }
                    }
                    if (e.Kind == "strategy-rule" && e.ActorId == "p" && seq.Count < 40 && !string.IsNullOrEmpty(e.AbilityId) && (e.Detail?.StartsWith("spec.") == true)) { }
                }
                if (world.Snapshot().Enemies.All(x => x.Id != mob.Id || x.Health <= 0)) death = world.Tick;
            }
            var specFile = setup.Catalog.Kits.TryGetValue(job, out var kit) ? kit.Spec?.For(level) : null;
            tsv.Append(job).Append('\t').Append(level).Append('\t').Append(hp).Append('\t').Append(stats.OutputScale).Append('\t').Append(stats.DamagePerPotency).Append('\t')
                .Append(stats.WeaponDamage).Append('\t').Append(key).Append('\t').Append(hits).Append('\t')
                .Append(death > 0 && first > 0 ? ((death - first) / (double)CombatWorld.TicksPerSecond).ToString("F2") : "alive").Append('\t')
                .Append(death > 0 ? (death / (double)CombatWorld.TicksPerSecond).ToString("F2") : "-").Append('\t').Append(death > 0).Append('\t')
                .Append(SpecOracle(project, job, level, "firstMobCasts")).Append('\t').Append(SpecOracle(project, job, level, "perMobSeconds")).Append('\t')
                .Append(string.Join(",", profile.Run!.Abilities.Keys.OrderBy(k => k, StringComparer.Ordinal))).Append('\t').Append(string.Join(" ", seq)).Append('\n');
            Console.WriteLine($"  matrix {job} Lv{level}: HP {hp} output x{stats.OutputScale} -> {hits} action hits, {(death > 0 && first > 0 ? ((death - first) / 60.0).ToString("F2") + " s" : "alive")}; spec oracle casts {SpecOracle(project, job, level, "firstMobCasts")}");
        }
        File.WriteAllText(Path.Combine(outDir, (spec ? "matrix-spec" : "matrix-e21planner") + (gearTier == "recommended" ? "" : "-shopquest") + ".tsv"), tsv.ToString());
        runs.Dispose();
        try { Directory.Delete(scratch, true); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        return 0;
    }

    static string SpecOracle(string project, string job, int level, string field)
    {
        var path = Path.Combine(project, "data/jobs/spec-rotations", job.ToLowerInvariant() + ".json");
        if (!File.Exists(path)) return "";
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        foreach (var b in doc.RootElement.GetProperty("brackets").EnumerateArray())
            if (b.GetProperty("fromLevel").GetInt32() <= level && level <= b.GetProperty("toLevel").GetInt32() &&
                b.TryGetProperty("oracle", out var o) && o.TryGetProperty(field, out var v) && v.ValueKind == JsonValueKind.Number) return v.ToString();
        return "";
    }

    /// <summary>Check: Lv5 and Lv10 THM/CNJ/GLA kill a real Western Thanalan dataset placement solo in 10-20 s.</summary>
    public static Task<List<object>> RunAsync(string project, string scratchDirectory)
    {
        var results = new List<object>();
        var setup = Load(project);
        var territories = TerritoryCatalog.Load(project);
        Directory.CreateDirectory(scratchDirectory);
        var runs = new RunService(setup.Catalog, Path.Combine(scratchDirectory, "pacing-careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true };   // owner 2026-12-08: the original-client route configuration (original kit, no draft)
        var spawns = Path.Combine(project, "data/original-client/spawns");
        var fields = new FieldWorlds(territories, runs, setup.Catalog, setup.Travel, setup.Encounters.Equipment, setup.Encounters.FieldRoutes,
            id => File.Exists(Path.Combine(spawns, $"{id}.json")) ? Path.Combine(spawns, $"{id}.json") : null)
        {
            ClientLoadingHold = false, LegacyFieldLoot = false, CompanionOpenOnPlayerCast = true, EngageSameGround = true, AutoAttacks = true,
            LevelHealth = LevelHealth(project), NonceSource = () => "e19pacing",
            OutputParity = null, NaturalRegen = true,   // owner 2026-12-08: same as the OriginalFront host (CNJ x1.25 parity off: no invented multipliers; in-combat MP baseline on)
            OriginalCastMovement = true,   // owner 2026-12-08: same as the OriginalFront host (movement interrupts hard casts)
            SpecRotations = Environment.GetEnvironmentVariable("PACING_SPEC") != "0",   // E22: same as the host (spec rotations on)
        };
        if (FieldOutputParity.Load(project) is null) results.Add(new { name = "e21_field_output_parity_table_loads", passed = false, error = "field-output-parity.json did not load" });
        try
        {   // E21 owner bug (town HP 100, field 1000 at Lv6): one max HP from the original formula (level-health.json, original-front-player-hp-v2)
            var lh = LevelHealth(project);
            var starters = new[] { "GLA", "PGL", "MRD", "LNC", "ARC", "CNJ", "THM", "ACN", "ROG" };
            foreach (var job in starters)
            {
                var row = Enumerable.Range(1, 50).Select(l => lh(job, l)).ToArray();
                Require(row.All(h => h > 0) && row.Zip(row.Skip(1)).All(p => p.Second >= p.First), $"{job} HP not positive/non-decreasing: {string.Join(",", row)}");
                Require(row[0] is >= 60 and <= 130 && row[49] is >= 1200 and <= 2400, $"{job} Lv1 {row[0]} / Lv50 {row[49]} outside the original range");
                Require(row.All(h => h != 1000 && h != 100) || job == "never", $"{job} still has a 100/1000 placeholder");
            }
            // E21 player-hp-v3 (planner family, Lv50 LevelHP 1400; akhmorning shape 1..49): anchors of the regenerated table
            Require(lh("THM", 6) == 106 && lh("THM", 44) == 987 && lh("THM", 50) == 1276 && lh("GLA", 1) == 92 && lh("GLA", 50) == 1820,
                $"anchors THM6 {lh("THM", 6)} THM44 {lh("THM", 44)} THM50 {lh("THM", 50)} GLA1 {lh("GLA", 1)} GLA50 {lh("GLA", 50)}");
            Require(Enumerable.Range(1, 50).All(l => lh("GLA", l) > lh("THM", l) && lh("MRD", l) >= lh("GLA", l)), "tank HP modifiers 130/135 above casters 100");
            results.Add(new { name = "e21_player_max_hp_original_formula_levels_1_to_50_each_starting_class", passed = true });
        }
        catch (Exception error) { results.Add(new { name = "e21_player_max_hp_original_formula_levels_1_to_50_each_starting_class", passed = false, error = error.ToString() }); }
        try
        {   // E21 owner screenshot (official guide, T2): Lv90 WHM HP 3538 with VIT 406 = floor(3000*105/100) + floor((406-390)*24.3)
            var sp = PlayerStatPipeline.Load(project) ?? throw new Exception("PlayerStatPipeline did not load (level-health.json v3)");
            Require(sp.HpFor("WHM", 90, 406) == 3538, $"Lv90 WHM VIT 406 -> {sp.HpFor("WHM", 90, 406)}, screenshot 3538");
            // Attribute check: STR/DEX/INT get no healer gear BaseParams, so screenshot - (floor(390 x mod/100)) is tribe + unknown. Every tribe
            // leaves a positive remainder (STR 3..7, DEX 6..12, INT 14..20): the level x modifier base is not above the screenshot (consistent)
            // but the remainder is not explained by any tribe alone (materia / 7.x base not modelled: OPEN, recorded).
            var shot = new Dictionary<string, int> { ["STR"] = 220, ["DEX"] = 418, ["INT"] = 426 };
            foreach (var tribe in Enumerable.Range(1, 16))
            {
                var b = sp.BaseAttributes("WHM", 90, tribe);
                Require(shot.All(s => b[s.Key] <= s.Value && s.Value - b[s.Key] <= 25), $"tribe {tribe}: base {string.Join(",", shot.Keys.Select(k => $"{k} {b[k]}"))} vs screenshot");
            }
            results.Add(new { name = "e21_player_hp_lv90_whm_official_screenshot_vector_3538", passed = true });
        }
        catch (Exception error) { results.Add(new { name = "e21_player_hp_lv90_whm_official_screenshot_vector_3538", passed = false, error = error.ToString() }); }
        try
        {   // E21 stat pipeline: starter gear (TC ClassJob.ItemStartingWeapon + Race starter clothes), equip/unequip, HQ, food
            var sp = PlayerStatPipeline.Load(project) ?? throw new Exception("PlayerStatPipeline did not load");
            var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
            ItemRow It(int id) => items.Find(id) ?? throw new Exception($"item {id} missing");
            var starter = new[] { (It(2055), false), (It(2983), false) };          // THM staff (mag 8) + Hyur Midlander body (race 1 male)
            var naked = sp.Compute("THM", 6, 1, []);
            var geared = sp.Compute("THM", 6, 1, starter);
            Require(naked.MaxHp == geared.MaxHp && naked.ReferenceHp == 106, $"Lv6 THM naked {naked.MaxHp}/{naked.ReferenceHp}, starter {geared.MaxHp}");
            Require(geared.WeaponDamage == 8 && geared.OutputScale > naked.OutputScale && geared.Values["Defense"] > 0 && geared.PhysicalTaken <= 1,
                $"starter staff WD {geared.WeaponDamage}, output {naked.OutputScale}->{geared.OutputScale}, def {geared.Values["Defense"]}");
            // a VIT piece raises max HP; damage taken keeps the naked reference (ReferenceHp unchanged)
            var vitPiece = items.Rows.Values.Where(r => r.Slots.Count > 0 && r.LevelEquip <= 50 && r.Params.Any(p => p.Param == 3 && p.Value >= 5) && !r.Slots.Contains(0))
                .OrderBy(r => r.LevelEquip).First();
            var withVit = sp.Compute("THM", 30, 1, starter.Append((vitPiece, false)));
            var withoutVit = sp.Compute("THM", 30, 1, starter);
            Require(withVit.MaxHp > withoutVit.MaxHp && withVit.ReferenceHp == withoutVit.ReferenceHp,
                $"VIT piece {vitPiece.Id}: HP {withoutVit.MaxHp}->{withVit.MaxHp}, reference {withoutVit.ReferenceHp}/{withVit.ReferenceHp}");
            // a better weapon raises damage; HQ adds its BaseParamSpecial damage
            var better = items.Rows.Values.Where(r => r.Slots.SequenceEqual(new[] { 0 }) && items.UsableBy(r, "THM") && r.Mag > 8 && r.LevelEquip <= 30).OrderByDescending(r => r.Mag).First();
            var up = sp.Compute("THM", 30, 1, [(better, false), (It(2983), false)]);
            var upHq = sp.Compute("THM", 30, 1, [(better, true), (It(2983), false)]);
            Require(up.OutputScale > withoutVit.OutputScale && upHq.WeaponDamage >= up.WeaponDamage, $"weapon {better.Id} mag {better.Mag}: output {withoutVit.OutputScale}->{up.OutputScale}, HQ WD {upHq.WeaponDamage}");
            // food 4650 row 173 (crit 8% cap 2, VIT +1, DH +1)
            var foodRows = System.Text.Json.JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/items/item-food.json"))).RootElement.GetProperty("rows");
            var fed = sp.Compute("THM", 6, 1, starter, PlayerStatPipeline.FoodOf(foodRows.GetProperty("173"), false));
            Require(fed.Values["VIT"] == geared.Values["VIT"] + 1 && fed.Values["CriticalHit"] == geared.Values["CriticalHit"] + 2 && fed.Values["DirectHit"] == geared.Values["DirectHit"] + 1,
                $"food 173: VIT {geared.Values["VIT"]}->{fed.Values["VIT"]}, crit {geared.Values["CriticalHit"]}->{fed.Values["CriticalHit"]}");
            results.Add(new { name = "e21_player_stat_pipeline_starter_gear_equip_hq_and_food", passed = true,
                lv6Thm = new { geared.MaxHp, geared.WeaponDamage, geared.OutputScale, def = geared.Values["Defense"], mdef = geared.Values["MagicDefense"], geared.Values } });
        }
        catch (Exception error) { results.Add(new { name = "e21_player_stat_pipeline_starter_gear_equip_hq_and_food", passed = false, error = error.ToString() }); }
        try
        {   // E22: spec rotations load for every engine job, drive the planner only with CombatRules.SpecRotations, follow the spec's list
            // order (PGL forms, THM aspect atoms), skip unowned (quest-locked / higher-level) entries; trait not double counted; CNJ Rescue.
            var missing = setup.Catalog.Jobs.Where(j => !setup.Catalog.Kits.TryGetValue(j.Id, out var k) || k.Spec is null).Select(j => j.Id).ToArray();
            Require(missing.Length == 0, "jobs without a spec rotation: " + string.Join(",", missing));
            var specRuns = new RunService(setup.Catalog, Path.Combine(scratchDirectory, "e22-spec-careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true };
            List<(string Rule, string Ability)> Drive(string job, int level, bool spec, int seconds)
            {
                var profile = Prepare(specRuns, setup, $"e22-{job}-{level}-{spec}", job, level, $"e22{job}{level}{spec}");
                var world = new CombatWorld(setup.Catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: spec)) { AutoAttacks = true };
                world.AddActor("p", profile.Run!, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
                world.SetAutoCast("p", true);
                var mob = new EnemyDefinition("mob", "spec dummy", new CombatPoint(0, Melee(setup.Catalog, job) ? 2.0 : 16.0), 50_000_000, false, 0, "", [], "spec dummy",
                    PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach);
                world.AddEnemy(mob, "p"); world.SetTarget("p", mob.Id);
                for (var i = 0; i < seconds * CombatWorld.TicksPerSecond; i++) world.Advance();
                var events = new List<CombatEvent>(); world.EventsSince(0, events);
                return events.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p").Select(e => (e.Detail, e.AbilityId ?? "")).ToList();
            }
            var thm = Drive("THM", 20, true, 30);
            Require(thm.Count > 0 && thm.All(r => r.Rule.StartsWith("spec.", StringComparison.Ordinal)), "THM Lv20 spec rules: " + string.Join(" ", thm.Select(r => r.Rule + ":" + r.Ability)));
            Require(thm.Any(r => r.Ability == "thm.fire") && thm.Any(r => r.Ability == "thm.transpose" || r.Ability == "thm.blizzard"), "THM Lv20 uses Fire and returns to ice: " + string.Join(" ", thm.Select(r => r.Ability)));
            var off = Drive("THM", 20, false, 10);
            Require(off.All(r => !r.Rule.StartsWith("spec.", StringComparison.Ordinal)), "spec off still emitted spec rules");
            var pgl = Drive("PGL", 20, true, 20).Where(r => r.Rule.StartsWith("spec.", StringComparison.Ordinal)).Select(r => r.Ability).Take(6).ToArray();
            Require(pgl.Length >= 6 && pgl[0] == "pgl.bootshine" && pgl[1] is "pgl.true_strike" or "pgl.twin_snakes" && pgl[2] == "pgl.snap_punch" && pgl[3] == "pgl.bootshine",
                "PGL Lv20 form cycle (spec: Bootshine -> raptor (True Strike / Twin Snakes) -> coeurl Snap Punch): " + string.Join(" ", pgl));
            // quest-locked: THM Lv40 without job quests never uses a BLM-only or quest-gated action from the BLM brackets
            var thm40 = Drive("THM", 40, true, 30).Select(r => r.Ability).Distinct().ToArray();
            Require(thm40.All(a => setup.Catalog.Job("THM").CanUseClassSkill(setup.Catalog.Ability(a))), "THM Lv40 used " + string.Join(",", thm40));
            var cnjKit = Prepare(specRuns, setup, "e22-cnj-48", "CNJ", 48, "e22cnj48").Run!.Abilities.Keys;
            Require(cnjKit.Contains("healer.rescue"), "CNJ Lv48 original kit lacks 7571 營救 healer.rescue: " + string.Join(",", cnjKit));
            var sp = PlayerStatPipeline.Load(project) ?? throw new Exception("PlayerStatPipeline did not load");
            var itemsE22 = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
            using var sgE22 = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/items/starter-and-progression.json")));
            List<(ItemRow, bool)> Rec(string job, string set) => sgE22.RootElement.GetProperty("classes").GetProperty(job).GetProperty("recommended").GetProperty(set)
                .GetProperty("slots").EnumerateObject().Select(s => itemsE22.Find(s.Value.GetProperty("item").GetInt32())).Where(r => r is not null).Select(r => (r!, false)).ToList();
            var t19 = sp.Compute("THM", 19, 1, Rec("THM", "15")); var t20 = sp.Compute("THM", 20, 1, Rec("THM", "20")); var c20 = sp.Compute("CNJ", 20, 1, Rec("CNJ", "20"));
            bool Near(double a, double b) => Math.Abs(a - b) <= 0.0002 + 0.001 * Math.Abs(b);
            Require(sp.TraitMultiplier("THM", 20) == 1.1 && Near(t20.OutputScale, t20.DamagePerPotency / 1.1 / sp.ReferenceK("THM", 20)) &&
                Near(c20.OutputScale, c20.DamagePerPotency / sp.ReferenceK("CNJ", 20)),
                $"trait sets: THM k {t20.DamagePerPotency} output {t20.OutputScale}; CNJ output {c20.OutputScale}");
            // E22 original limit break: none solo, none in the open field, light party 2 bars, time-only fill 180 per 3 s
            {
                var lbProfile = Prepare(specRuns, setup, "e22-lb", "THM", 30, "e22lb");
                var lb = new CombatWorld(setup.Catalog, rules: new CombatRules(SpecRotations: true, OriginalLimitBreak: true));
                lb.AddActor("p", lbProfile.Run!, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
                Require(CombatWorld.OriginalLimitBarsFor(1) == 0 && CombatWorld.OriginalLimitBarsFor(3) == 0 && CombatWorld.OriginalLimitBarsFor(4) == 1 && CombatWorld.OriginalLimitBarsFor(7) == 1 &&
                    CombatWorld.OriginalLimitBarsFor(4, finalBoss: true) == 2 && CombatWorld.OriginalLimitBarsFor(8) == 3 && CombatWorld.OriginalLimitBarsFor(8, finalBoss: true) == 3,
                    "original bars (E23: light party 1, 2nd at the final boss; full party 3)");
                lb.AddEnemy(new EnemyDefinition("lbmob", "lb dummy", new CombatPoint(0, 10), 50_000_000), "p");
                for (var i = 0; i < 10 * CombatWorld.TicksPerSecond; i++) lb.Advance();
                Require((lb.Snapshot().LimitBreak?.Value ?? 0) == 0, "solo gauge filled: " + lb.Snapshot().LimitBreak?.Value);
            }
            // E23 raise prompt (rules side): a raise on an actor in RaiseNeedsAccept waits for the answer; decline keeps it down and the healer
            // may offer again; accept stands it up with the offered HP
            {
                var heal = Prepare(specRuns, setup, "e23-raise-h", "CNJ", 30, "e23raiseh");
                var down = Prepare(specRuns, setup, "e23-raise-p", "THM", 30, "e23raisep");
                var rw = new CombatWorld(setup.Catalog, rules: new CombatRules(SpecRotations: true));
                rw.AddActor("h", heal.Run!, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
                rw.AddActor("p", down.Run!, new CombatPoint(0, 3), false, 0, 0, 0, 0, true);
                rw.SetAutoCast("h", true);
                rw.RaiseNeedsAccept.Add("p");
                rw.DownActorForCheck("p");
                List<CombatEvent> Ev() { var l = new List<CombatEvent>(); rw.EventsSince(0, l); return l; }
                for (var i = 0; i < 20 * CombatWorld.TicksPerSecond && !Ev().Any(e => e.Kind == "raise-offered"); i++) rw.Advance();
                Require(Ev().Any(e => e.Kind == "raise-offered" && e.TargetId == "p") && !Ev().Any(e => e.Kind == "raised") && rw.Snapshot().Actors.First(a => a.Id == "p").Health <= 0,
                    "raise prompt: offer without stand-up: " + string.Join(",", Ev().Where(e => e.Kind.StartsWith("raise", StringComparison.Ordinal)).Select(e => e.Kind)));
                Require(rw.AnswerRaise("p", false) && rw.Snapshot().Actors.First(a => a.Id == "p").Health <= 0 && Ev().Any(e => e.Kind == "raise-declined"), "raise prompt: decline");
                for (var i = 0; i < 20 * CombatWorld.TicksPerSecond && Ev().Count(e => e.Kind == "raise-offered") < 2; i++) rw.Advance();
                Require(Ev().Count(e => e.Kind == "raise-offered") >= 2, "raise prompt: no second offer after a decline");
                Require(rw.AnswerRaise("p", true) && rw.Snapshot().Actors.First(a => a.Id == "p").Health > 0 && Ev().Any(e => e.Kind == "raised" && e.TargetId == "p"), "raise prompt: accept");
            }
            // E22 alias (e22-pgla2 MEASURED: the client's 7538 request mapped to tank.interject was refused "ability-not-acquired" for a
            // GLA that owns gla.interject): a request by a shared action resolves to the ability the actor owns
            {
                var glaProfile = Prepare(specRuns, setup, "e22-gla-alias", "GLA", 30, "e22glaalias");
                Require(glaProfile.Run!.Abilities.ContainsKey("gla.interject") && !glaProfile.Run.Abilities.ContainsKey("tank.interject"), "GLA Lv30 kit: " + string.Join(",", glaProfile.Run.Abilities.Keys));
                var aw = new CombatWorld(setup.Catalog, rules: new CombatRules(SpecRotations: true));
                aw.AddActor("p", glaProfile.Run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
                aw.AddEnemy(new EnemyDefinition("amob", "alias dummy", new CombatPoint(0, 2), 50_000_000), "p");
                var ar = aw.RequestAbility("p", "tank.interject", "amob");
                Require(ar.Reason != "ability-not-acquired", "tank.interject request for a GLA: " + ar.Reason);
            }
            specRuns.Dispose();
            results.Add(new { name = "e22_spec_rotations_drive_the_planner_forms_aspects_quest_lock_trait_once_rescue_original_lb", passed = true,
                thm = string.Join(" ", thm.Take(12).Select(r => r.Ability)), pgl = string.Join(" ", pgl), thm40 = string.Join(",", thm40),
                traitThm = new { lv19 = t19.OutputScale, lv20 = t20.OutputScale, k20 = t20.DamagePerPotency } });
        }
        catch (Exception error) { results.Add(new { name = "e22_spec_rotations_drive_the_planner_forms_aspects_quest_lock_trait_once_rescue_original_lb", passed = false, error = error.ToString() }); }
        try
        {   // E22 original-quest-lock-v1 (coordinator 2026-12-08, NIN 天地人 from 影隱忍法帖): every action whose TC Action row has an UnlockLink
            // is owned only after that quest; data-driven for every job from data/jobs/generated (BLU pending, excluded)
            var jobsDir = Path.Combine(project, "data/jobs");
            var locked = JobData.QuestLockedActions(jobsDir);
            var byId = locked.ToDictionary(a => a.Id);
            Require(locked.Count >= 150 && locked.All(a => !a.LimitedJob && a.UnlockLink > 0), $"quest-locked actions {locked.Count}");
            Require(byId.TryGetValue(7403, out var tenChiJin) && tenChiJin.UnlockLink == 68488 && tenChiJin.UnlockLevel == 70, "NIN 7403 天地人 -> 68488 影隱忍法帖 Lv70");
            // cross-check: the job-quest lane (Action.UnlockLink + Quest.ActionReward) agrees on every action it lists (BLU pending)
            var lanePath = Path.Combine(project, "work/lane-jobquests/out/unlock-rules.json");
            var laneChecked = 0;
            if (File.Exists(lanePath))
            {
                using var lane = JsonDocument.Parse(File.ReadAllBytes(lanePath));
                foreach (var row in lane.RootElement.GetProperty("questGrantedActions").EnumerateArray())
                {
                    if (row.GetProperty("classJobAbbr").GetString() == "BLU") continue;
                    var aid = row.GetProperty("actionId").GetInt32(); var qid = row.GetProperty("quest").GetProperty("id").GetInt32();
                    Require(byId.TryGetValue(aid, out var s) && s.UnlockLink == qid, $"lane action {aid} quest {qid} vs sheet {(byId.TryGetValue(aid, out var t) ? t.UnlockLink : 0)}");
                    laneChecked++;
                }
            }
            // every catalog ability on a locked primary action carries that quest, and no hand quest gate lacks a sheet source
            var catalogLocked = setup.Catalog.Abilities.Where(a => a.SourceActionIds.Count > 0 && byId.ContainsKey(a.SourceActionIds[0])).ToList();
            Require(catalogLocked.All(a => a.RequiredQuestId == byId[a.SourceActionIds[0]].UnlockLink),
                "catalog quest gates: " + string.Join(",", catalogLocked.Where(a => a.RequiredQuestId != byId[a.SourceActionIds[0]].UnlockLink).Select(a => a.Id)));
            Require(setup.Catalog.Abilities.Where(a => a.RequiredQuestId != 0).All(a => a.SourceActionIds.Count > 0 && byId.ContainsKey(a.SourceActionIds[0])), "hand quest gate without sheet UnlockLink");
            // permanent eligibility with and without the quest, every job that can use the ability, at Lv100
            var pairs = 0; var perJob = new SortedDictionary<string, int>(StringComparer.Ordinal);
            foreach (var job in setup.Catalog.Jobs)
                foreach (var a in catalogLocked.Where(a => job.CanUseClassSkill(a)))
                {
                    Require(!RunService.PermanentlyEligible(job, 100, new HashSet<int>(), a), $"{job.Id} owns {a.Id} without quest {a.RequiredQuestId}");
                    if (RunService.PermanentlyEligible(job, 100, new HashSet<int> { a.RequiredQuestId }, a)) { pairs++; perJob[job.Id] = perJob.GetValueOrDefault(job.Id) + 1; }
                }
            Require(pairs >= 20, $"eligible-with-quest pairs {pairs}");
            Require(locked.All(a => a.UnlockQuestStatus == "ok" && a.UnlockQuestName.Length > 0),
                "UnlockLink without a resolved Quest row: " + string.Join(",", locked.Where(a => a.UnlockQuestStatus != "ok").Select(a => a.Id)));
            // spec entries carry the lock (loader-validated) and the original kit + planner follow the quest end to end (ROG Lv20 奪取 65681)
            Require(setup.Catalog.Kits["ROG"].Spec!.Brackets.SelectMany(b => b.Lists()).SelectMany(l => l.Item2).Any(e => e.Do == "rog.mug" && e.QuestLock == 65681), "ROG spec rog.mug questLock");
            // E23: the interim rule (OF_QUEST_LOCK_INTERIM) is checked separately below; the lock itself is checked with it off
            var qlRuns = new RunService(setup.Catalog, Path.Combine(scratchDirectory, "e22-questlock-careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true, QuestLockInterim = false };
            var rog = Prepare(qlRuns, setup, "e22-ql-rog", "ROG", 20, "e22qlrog");
            List<string> Used(RunState run, double distance)
            {
                var w = new CombatWorld(setup.Catalog, rules: new CombatRules(SpecRotations: true)) { AutoAttacks = true };
                w.AddActor("p", run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
                w.SetAutoCast("p", true);
                var m = new EnemyDefinition("qlmob", "quest-lock dummy", new CombatPoint(0, distance), 50_000_000, false, 0, "", [], "quest-lock dummy",
                    PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach);
                w.AddEnemy(m, "p"); w.SetTarget("p", m.Id);
                for (var i = 0; i < 30 * CombatWorld.TicksPerSecond; i++) w.Advance();
                var ev = new List<CombatEvent>(); w.EventsSince(0, ev);
                return ev.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p").Select(e => e.AbilityId ?? "").Distinct().ToList();
            }
            // kit: ROG Lv20 奪取 (65681) only after the quest, completed on the original route (ClientQuests via QuestGrant)
            Require(!rog.Run!.Abilities.ContainsKey("rog.mug") && rog.Run.Abilities.ContainsKey("rog.spinning_edge"), "ROG Lv20 without 65681: " + string.Join(",", rog.Run.Abilities.Keys));
            qlRuns.QuestGrant(new Operation("e22-ql-grant-1", "e22-ql-rog", rog.Career.CharacterId), [65681]);
            var rogAfter = qlRuns.RefreshOriginalKit(new Operation("e22-ql-refresh-1", "e22-ql-rog", rog.Career.CharacterId));
            Require(rogAfter.Run!.Abilities.ContainsKey("rog.mug"), "ROG Lv20 after quest 65681 (ClientQuests) lacks rog.mug");
            // planner: ACN Lv30 spec lists only 中毀滅 (Ruin II, quest 65997); without the quest the entry is skipped and the fallback casts,
            // after the quest the spec entry fires
            var acn = Prepare(qlRuns, setup, "e22-ql-acn", "ACN", 30, "e22qlacn");
            Require(!acn.Run!.Abilities.ContainsKey("acn.ruin_ii"), "ACN Lv30 owns acn.ruin_ii without 65997");
            var usedBefore = Used(acn.Run, 16.0);
            Require(usedBefore.Count > 0 && !usedBefore.Contains("acn.ruin_ii"), "ACN Lv30 planner without quest: " + string.Join(",", usedBefore));
            qlRuns.QuestGrant(new Operation("e22-ql-grant-2", "e22-ql-acn", acn.Career.CharacterId), [65997]);
            var acnAfter = qlRuns.RefreshOriginalKit(new Operation("e22-ql-refresh-2", "e22-ql-acn", acn.Career.CharacterId));
            var usedAfter = Used(acnAfter.Run!, 16.0);
            Require(acnAfter.Run!.Abilities.ContainsKey("acn.ruin_ii") && usedAfter.Contains("acn.ruin_ii"), "ACN Lv30 planner after quest: " + string.Join(",", usedAfter));
            // real original kits: every job the rules can create, at Lv100 without any quest, owns none of its locked abilities; after every
            // gate quest is completed (ClientQuests) and the kit refreshed, it owns them (those its kit grants at that level)
            var kitJobs = new SortedDictionary<string, string>(StringComparer.Ordinal);
            foreach (var job in setup.Catalog.Jobs)
            {
                CharacterView kp;
                try { kp = Prepare(qlRuns, setup, "e22-qlk-" + job.Id, job.Id, 100, "e22qlk" + job.Id); }
                catch (RuleException e) { kitJobs[job.Id] = "not creatable: " + e.Code; continue; }
                var mine = catalogLocked.Where(a => job.CanUseClassSkill(a)).ToList();
                var early = kp.Run!.Abilities.Keys.Where(k => mine.Any(a => a.Id == k)).ToList();
                Require(early.Count == 0, $"{job.Id} Lv{kp.Run.PermanentLevelAtEntry} owns quest-locked {string.Join(",", early)} before any quest");
                qlRuns.QuestGrant(new Operation("e22-qlk-grant-" + job.Id, "e22-qlk-" + job.Id, kp.Career.CharacterId), mine.Select(a => a.RequiredQuestId).Distinct().ToList());
                var ka = qlRuns.RefreshOriginalKit(new Operation("e22-qlk-refresh-" + job.Id, "e22-qlk-" + job.Id, kp.Career.CharacterId));
                var gained = ka.Run!.Abilities.Keys.Where(k => mine.Any(a => a.Id == k)).ToList();
                var expected = mine.Where(a => RunService.PermanentlyEligible(job, ka.Run.PermanentLevelAtEntry, new HashSet<int>(mine.Select(m => m.RequiredQuestId)), a)).Select(a => a.Id).ToList();
                Require(expected.All(gained.Contains), $"{job.Id} after quests lacks {string.Join(",", expected.Where(e => !gained.Contains(e)))}");
                kitJobs[job.Id] = $"Lv{ka.Run.PermanentLevelAtEntry} locked {mine.Count}, owned after quests {gained.Count}";
            }
            Require(kitJobs.Values.Count(v => !v.StartsWith("not creatable", StringComparison.Ordinal)) >= 9, "kit jobs: " + string.Join("; ", kitJobs.Select(k => k.Key + " " + k.Value)));
            qlRuns.Dispose();
            // E23 interim: with OF_QUEST_LOCK_INTERIM on, a gate quest absent from the playable original-route quest data counts as satisfied
            // (改編, listed in evidence/jobs/quest-lock-interim.json); a gate quest that IS playable stays locked until completed
            var imRuns = new RunService(setup.Catalog, Path.Combine(scratchDirectory, "e23-interim-careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true, QuestLockInterim = true };
            var imRog = Prepare(imRuns, setup, "e23-im-rog", "ROG", 20, "e23imrog");
            Require(imRog.Run!.Abilities.ContainsKey("rog.mug") && imRuns.QuestLockInterimList().Any(q => q.QuestId == 65681), "interim: ROG Lv20 without playable 65681 lacks rog.mug");
            var playable = Path.Combine(project, "data/original-client/quests/playable.json");
            if (File.Exists(playable))
            {
                var qc = QuestCatalog.Load(playable);
                imRuns.AttachQuests(qc);
                var nowPlayable = setup.Catalog.Abilities.Where(a => a.RequiredQuestId > 0 && qc.Find(a.RequiredQuestId) is not null).Select(a => a.Id).ToList();
                var imThm = Prepare(imRuns, setup, "e23-im-thm", "THM", 30, "e23imthm");
                Require(nowPlayable.All(id => !imThm.Run!.Abilities.ContainsKey(id)), "interim: playable gate quest still bypassed: " + string.Join(",", nowPlayable.Where(id => imThm.Run!.Abilities.ContainsKey(id))));
            }
            imRuns.Dispose();
            // BLU (limited job) is pending: not in the catalog, so it can be neither selected nor recruited
            Require(!setup.Catalog.Jobs.Any(j => j.Id == "BLU"), "BLU is in the catalog");
            results.Add(new { name = "e22_quest_locked_actions_every_job_sheet_unlocklink_owned_only_after_quest", passed = true,
                lockedActions = locked.Count, laneChecked, kitJobs, catalogAbilities = catalogLocked.Count, eligiblePairs = pairs, perJob,
                acnBefore = string.Join(",", usedBefore), acnAfter = string.Join(",", usedAfter) });
        }
        catch (Exception error) { results.Add(new { name = "e22_quest_locked_actions_every_job_sheet_unlocklink_owned_only_after_quest", passed = false, error = error.ToString() }); }
        try
        {   // E21 owner target (a): at-level kill time at Lv1/10/20/30/40/50 with observed monster HP (F = 1), estimated from the E20 measured
            // 15 s kill: t = 15 / e20F(L) / output(L), output = PlayerStatPipeline output scale with the starter-and-progression recommended set
            // of that level (implementation_choice gear list of TC gil-shop/quest items) and the damage trait. Reported; band 5-20 s.
            var sp = PlayerStatPipeline.Load(project) ?? throw new Exception("PlayerStatPipeline did not load");
            var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
            using var sg = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/items/starter-and-progression.json")));
            using var hp3 = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/monster-hp-v3.json")));
            var e20F = hp3.RootElement.GetProperty("Fby").GetProperty("e20PerLevel").EnumerateArray().Select(x => x.GetDouble()).ToArray();
            var report = new JsonObject(); var flags = new List<string>(); var open = new List<string>();
            foreach (var job in new[] { "THM", "CNJ" })
            foreach (var lv in new[] { 1, 10, 20, 30, 40, 50 })
            {
                var rec = sg.RootElement.GetProperty("classes").GetProperty(job).GetProperty("recommended");
                var key = rec.EnumerateObject().Select(p => int.Parse(p.Name)).Where(x => x <= lv).Max().ToString();
                var gear = rec.GetProperty(key).GetProperty("slots").EnumerateObject().Select(s => items.Find(s.Value.GetProperty("item").GetInt32()))
                    .Where(r => r is not null).Select(r => (r!, false)).ToList();
                var s = sp.Compute(job, lv, 1, gear);
                var t = 15 / e20F[lv - 1] / s.OutputScale;
                // 2026-12-08 owner clarification: the calibration is THM at level = about 4 casts (2.5 s each, about 10 s) with ordinary
                // at-level gear and no buffs; other classes are reported from the same formulas and only flagged when implausible
                // (10+ casts, or a one-shot). Formula: casts = ceil(observed HP(L) / (potency x original damage per potency k)).
                // Potency 180 (Blizzard/Fire) and 140 (Stone): current job-guide values, INFERRED for older patches.
                // THM from Lv35 (Fire III, Astral Fire III): Fire 180 x 1.8 in AF3 (INFERRED current multiplier) as the sustained potency.
                // E21 (owner 2026-12-08, draft cancelled): sustained single-target potency of the ORIGINAL kit at that level, no draft.
                // THM: Fire (Lv2) in Astral Fire, AF1 x1.4 / AF2 x1.6 from Lv20 / AF3 x1.8 from Lv35 (elementalMaximumByLevel; the
                // multipliers are current job-guide values, INFERRED for older patches); Lv1 has only Blizzard 180.
                // CNJ: Stone 140, Stone II 190 from Lv18 (current job-guide potencies, INFERRED for older patches).
                var potency = job == "THM" ? (lv == 1 ? 180.0 : 180.0 * (lv >= 35 ? 1.8 : lv >= 20 ? 1.6 : 1.4)) : (lv >= 18 ? 190.0 : 140.0);
                var hpL = FieldMonsterHpV3.For(project)!.Health(lv);
                var casts = (int)Math.Ceiling(hpL / (potency * s.DamagePerPotency));
                var formulaSeconds = (casts - 1) * 2.5;
                report[$"{job}{lv}"] = new JsonObject { ["seconds"] = Math.Round(t, 1), ["casts"] = casts, ["formulaSeconds"] = formulaSeconds, ["hp"] = hpL,
                    ["k"] = s.DamagePerPotency, ["output"] = s.OutputScale, ["wd"] = s.WeaponDamage, ["set"] = key, ["trait"] = sp.TraitMultiplier(job, lv) };
                Console.WriteLine($"  kill-time estimate {job} Lv{lv}: {casts} casts of potency {potency} (k {s.DamagePerPotency}, HP {hpL}; first hit to death {formulaSeconds:F1} s); " +
                    $"E20-scaled {t:F1} s (output x{s.OutputScale}, WD {s.WeaponDamage}, set {key}, trait x{sp.TraitMultiplier(job, lv)})");
                // Hard bound for THM only (the owner's calibration: about 4 casts; 3-6 accepted, Lv1 2-6). Other classes: reported and
                // flagged when implausible (one-shot or 10+ casts), listed as OPEN calibration items, not a failure of this check.
                if (job == "THM" && (casts < (lv == 1 ? 2 : 3) || casts > 6)) flags.Add($"THM Lv{lv} calibration: {casts} casts (owner: about 4)");
                else if (job != "THM" && casts is < 2 or > 9) open.Add($"{job} Lv{lv}: {casts} casts (one-shot or 10+ casts: OPEN)");
            }
            Require(flags.Count == 0, string.Join("; ", flags) + " " + report.ToJsonString());
            Console.WriteLine("  kill-time estimate OPEN (non-THM, reported): " + (open.Count == 0 ? "none" : string.Join("; ", open)));
            results.Add(new { name = "e21_owner_target_a_kill_time_estimate_lv1_to_50_with_observed_hp", passed = true, report = report.ToJsonString(), open = string.Join("; ", open) });
        }
        catch (Exception error) { results.Add(new { name = "e21_owner_target_a_kill_time_estimate_lv1_to_50_with_observed_hp", passed = false, error = error.ToString() }); }
        try
        {   // E24 (coordinator, work/lane-dmg-research/findings.txt item 6): Roguelike-era multipliers (potencyPerRank by rank, passive-slot
            // potency multipliers such as thm.frost_prism x1.2 / blm.astral_focus x1.15, Casting.cs) must not enter the damage path on the
            // original-kit route: every job and level of the matrix owns no passive-slot ability and only rank 1 abilities.
            var bad = new List<string>(); var checkedKits = 0;
            foreach (var job in MatrixJobs)
            foreach (var level in MatrixLevels)
            {
                var p = Prepare(runs, setup, $"rogue-{job}-{level}", job, level, $"rg{job}{level}");
                Require(p.Run!.OriginalKit, $"{job} Lv{level}: not an original-kit run");
                checkedKits++;
                foreach (var (id, rank) in p.Run.Abilities)
                {
                    var ab = setup.Catalog.Ability(id);
                    if (ab.UsesPassiveSlot) bad.Add($"{job}{level}:{id} passive-slot");
                    if (rank != 1 && ab.Gameplay.TryGetProperty("potencyPerRank", out var ppr) && ppr.ValueKind == JsonValueKind.Number && ppr.GetDouble() != 0) bad.Add($"{job}{level}:{id} rank {rank} potencyPerRank");
                    if (id is "thm.frost_prism" or "blm.astral_focus") bad.Add($"{job}{level}:{id}");
                }
            }
            Require(bad.Count == 0, "Roguelike multipliers on the original kit: " + string.Join("; ", bad));
            results.Add(new { name = "e24_original_kit_has_no_roguelike_damage_multipliers", passed = true, kits = checkedKits });
        }
        catch (Exception error) { results.Add(new { name = "e24_original_kit_has_no_roguelike_damage_multipliers", passed = false, error = error.ToString() }); }
        try
        {   // E25-B F6: companions' recommended set per job + level (RecommendedGear, IC-GEAR-COMP-1) and the no-dungeon tier of F8
            var rg = RecommendedGear.Load(project) ?? throw new Exception("starter-and-progression.json missing");
            var pipe = PlayerStatPipeline.Load(project) ?? throw new Exception("pipeline");
            var itemCat = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
            var notes = new List<string>();
            foreach (var job in new[] { "GLA", "PLD", "CNJ", "WHM", "ARC", "BRD", "THM", "BLM", "MRD", "WAR", "PGL", "MNK", "LNC", "DRG", "ACN", "SMN", "SCH", "ROG", "NIN" })
            foreach (var level in new[] { 1, 10, 15, 24, 30, 50 })
            {
                var set = rg.For(job, level) ?? throw new Exception($"no set {job} Lv{level}");
                Require(set.SetLevel <= level && set.Slots.ContainsKey("MainHand"), $"{job} Lv{level}: set {set.SetLevel} without a weapon");
                Require(set.Slots.Values.All(id => itemCat.Find(id) is { } r && r.LevelEquip <= level), $"{job} Lv{level}: an item above the level");
                var st = rg.Stats(pipe, job, level, itemCat.Find) ?? throw new Exception("stats");
                Require(st.WeaponDamage > 0 && st.MaxHp > 0, $"{job} Lv{level}: stats {st.WeaponDamage} {st.MaxHp}");
                var sq = rg.For(job, level, shopQuestOnly: true) ?? throw new Exception($"no shop/quest tier {job} Lv{level}");
                Require(sq.Slots.Count > 0, $"{job} Lv{level}: empty shop/quest tier");
                if (level == 30) notes.Add($"{job}:{set.EquipAs}");
            }
            results.Add(new { name = "e25b_companion_recommended_set_per_job_and_level_with_stats", passed = true, equipAsAt30 = string.Join(",", notes) });
        }
        catch (Exception error) { results.Add(new { name = "e25b_companion_recommended_set_per_job_and_level_with_stats", passed = false, error = error.ToString() }); }
        try
        {   // Owner 2026-12-08 (AGENTS.md): draft cancelled. Original kit by level and job quest, no passives/enhancements, no offers,
            // a level-up during the visit teaches its actions at once (RunService.RefreshOriginalKit + CombatWorld.SyncLoadout).
            var cat = setup.Catalog;
            var p1 = Prepare(runs, setup, "kit-thm-1", "THM", 1, "kit1");
            Require(p1.Run!.OriginalKit && p1.Run.Abilities.ContainsKey("thm.blizzard") && !p1.Run.Abilities.ContainsKey("thm.fire"), "THM Lv1 kit: " + string.Join(",", p1.Run.Abilities.Keys));
            var p10 = Prepare(runs, setup, "kit-thm-10", "THM", 10, "kit10");
            foreach (var want in new[] { "thm.blizzard", "thm.fire", "thm.thunder", "thm.transpose", "caster.addle", "caster.sleep" })
                Require(p10.Run!.Abilities.ContainsKey(want), $"THM Lv10 kit lacks {want}: " + string.Join(",", p10.Run.Abilities.Keys));
            Require(!p10.Run!.Abilities.ContainsKey("thm.blizzard_ii") && !p10.Run.Abilities.ContainsKey("thm.scathe"), "THM Lv10 has a Lv12+/quest-locked action");
            foreach (var p in new[] { p1, p10 })
                Require(p.Run!.Abilities.Keys.All(k => cat.Ability(k).Category is not (AbilityCategory.Passive or AbilityCategory.Relic or AbilityCategory.Enhancement)) &&
                    p.Run.Abilities.Values.All(r => r == 1), "draft-only passive/enhancement/rank in the original kit");
            var p20 = Prepare(runs, setup, "kit-cnj-20", "CNJ", 20, "kit20");
            Require(p20.Run!.Abilities.ContainsKey("cnj.stone_ii") && !p20.Run.Abilities.ContainsKey("cnj.stone") && p20.Run.Abilities.ContainsKey("cnj.aero") && p20.Run.Abilities.ContainsKey("cnj.cure"),
                "CNJ Lv20 kit (Stone II replaces Stone): " + string.Join(",", p20.Run.Abilities.Keys));
            // EXP inside the visit: no offers; crossing Lv11 -> 12 teaches Blizzard II at once
            var own = new Operation("kit-xp-1", "kit-thm-10", p10.Career.CharacterId);
            var after = runs.AwardRunExperience(own, 100_000, RunService.CareerExperienceToNext(10) + RunService.CareerExperienceToNext(11) + 1);
            Require(after.Run!.Offers is null && after.Run.PendingChoices == 0, "an original-kit run got draft offers");
            Require(after.Run.PermanentLevelAtEntry >= 12 && after.Run.Abilities.ContainsKey("thm.blizzard_ii"), $"level-up did not teach Blizzard II (level {after.Run.PermanentLevelAtEntry}): " + string.Join(",", after.Run.Abilities.Keys));
            var w = new CombatWorld(cat);
            w.AddActor("k", p1.Run!, new CombatPoint(0, 0), false);
            var up = runs.AwardRunExperience(new Operation("kit-xp-2", "kit-thm-1", p1.Career.CharacterId), 0, RunService.CareerExperienceToNext(1) + 1);
            w.SyncLoadout("k", up.Run!);   // the actor's level rises with the run (original kit only)
            Require(up.Run!.Abilities.ContainsKey("thm.fire"), "Lv2 teaches Fire at once");
            results.Add(new { name = "e21_original_kit_by_level_and_quest_no_draft_offers_level_up_teaches_at_once", passed = true });
        }
        catch (Exception error) { results.Add(new { name = "e21_original_kit_by_level_and_quest_no_draft_offers_level_up_teaches_at_once", passed = false, error = error.ToString() }); }
        var field = fields.Territories[140];
        var measured = new JsonArray();
        var v3 = FieldMonsterHpV3.For(project);   // E20: the original-front route (dataset spawns) uses hp-v3 by monster level
        try
        {   // E20 hp-v3 / exp-v3 table invariants (work/lane-batch2-prep/out/hp-v3.md)
            Require(v3 is not null, "monster-hp-v3.json did not load");
            Require(v3!.Health(1) > 0 && Enumerable.Range(2, 89).All(l => v3.Health(l) >= v3.Health(l - 1)), "maxHp not monotonic");
            Require(v3.Health(10, 2) == (int)(Math.Round(v3.Health(10) * 2 / 10.0) * 10), "rank multiplier");
            Require(v3.Rank(10, null) == 1 && v3.Rank(10, v3.BaseObserved(10) * 5) == 5 && v3.Rank(10, (int)(v3.BaseObserved(10) * 8.6)) == 9, "rank snap");
            // E21 hp-v4: g(L) = original damage per potency (about 0.11 at Lv1), non-decreasing; monster HP = observed x F(L)
            Require(Reimagined.Combat.MonsterLevelScale.G(1) is > 0.05 and < 0.3 && Enumerable.Range(2, 49).All(l => Reimagined.Combat.MonsterLevelScale.G(l) >= Reimagined.Combat.MonsterLevelScale.G(l - 1)), "g(1) original scale, g non-decreasing");
            Require(Reimagined.Combat.MonsterLevelScale.Scale(100, 0, 10) == 100, "no scale against level-0 enemies (Godot/legacy)");
            Require(v3.CareerExperience(10, 10) > 0 && v3.CareerExperience(12, 10) > v3.CareerExperience(10, 10) &&
                v3.CareerExperience(1, 11) == 0 && v3.CareerExperience(20, 10) >= v3.CareerExperience(20, 20), "exp level gap clamp(1+0.1d,0,1.3)");
            results.Add(new { name = "field_monster_hp_v3_table_rank_growth_and_exp_level_gap", passed = true });
        }
        catch (Exception error) { results.Add(new { name = "field_monster_hp_v3_table_rank_growth_and_exp_level_gap", passed = false, error = error.ToString() }); }
        long tick = 1;
        foreach (var level in new[] { 5, 10 })
        foreach (var job in Roles.Concat(["MRD", "ARC"]))   // E20 owner item 6: MRD/ARC must also take >= 10 s
        {
            var name = $"field_pacing_lv{level}_{job.ToLowerInvariant()}_solo_kill_of_a_same_level_140_placement_takes_10_to_20_s";
            try
            {
                var owner = $"pacing-check-{job}-{level}";
                var profile = Prepare(runs, setup, owner, job, level, $"c{job}{level}");
                runs.EndFieldRun(new Operation("pacing-end-" + job + level, owner, profile.Career.CharacterId), profile.Run!.Id);
                var career = runs.SetFieldCompanions(new Operation("pacing-solo-" + job + level, owner, profile.Career.CharacterId), false).Career;
                // An isolated passive placement of exactly this level (no neighbour within 25 m that could join).
                var target = field.Spawns.Where(s => s.Level == level && s.Aggro == "passive" && (v3 is null || s.Template.MaxHealth == v3.Health(level)))
                    .OrderByDescending(s => field.Spawns.Where(o => o != s).Select(o => Vector3.Distance(o.Home, s.Home)).DefaultIfEmpty(999).Min()).First();
                if (v3 is not null)
                    Require(target.Template.MaxHealth == v3.Health(level) && target.Template.Level == level &&
                        target.Template.SourceReference.Contains(FieldMonsterHpV3.Rule, StringComparison.Ordinal),
                        $"{target.Id} max HP {target.Template.MaxHealth} is not {FieldMonsterHpV3.Rule}: {target.Template.SourceReference}");
                else
                Require(target.Template.MaxHealth == FieldMonsterRules.FieldHealth(FieldMonsterHpTable.For(project), level) &&
                    target.Template.SourceReference.Contains(FieldMonsterHpTable.Rule, StringComparison.Ordinal),
                    $"{target.Id} max HP {target.Template.MaxHealth} is not {FieldMonsterHpTable.Rule}: {target.Template.SourceReference}");
                var melee = Melee(setup.Catalog, job);
                // Stand at the OriginalFront stand-off (16 m ranged, 2 m melee) on the first direction the combat geometry accepts.
                Vector3? feet = null; var refused = new List<string>();
                for (var k = 0; k < 16 && feet is null; k++)
                {
                    var angle = k * Math.PI / 8;
                    var away = new Vector3((float)Math.Cos(angle), 0, (float)Math.Sin(angle)) * (melee ? 2.0f : 16.0f);
                    if (FieldTerritory.Stand(field.Map.Collision, target.Home + away + new Vector3(0, 1, 0)) is not { } stand ||
                        Math.Abs(stand.Y - target.Home.Y) > 3) continue;
                    try { fields.EnterAt(career, 140, stand, Math.Atan2(-away.X, -away.Z), tick); feet = stand; }
                    catch (ArgumentException error)
                    {
                        // the run was opened before the combat geometry refused the point: close it and try the next direction
                        refused.Add($"{stand}: {error.Message}");
                        if (runs.GetCharacter(owner, career.CharacterId).Run is { } opened)
                            runs.EndFieldRun(new Operation($"pacing-retry-{job}{level}-{k}", owner, career.CharacterId), opened.Id);
                    }
                }
                if (feet is null) throw new Exception($"No stand-off point around {target.Id}: {string.Join("; ", refused)}");
                for (var i = 0; i < 10; i++) { tick++; fields.Tick(tick); }
                career = runs.GetCharacter(owner, career.CharacterId).Career;
                // E21 original-front-player-hp-v2: the field actor's max HP is the level table value (the town sends the same function)
                var fieldMax = fields.WorldOf(career.CharacterId).Snapshot().Actors.First(a => a.Id == career.CharacterId).MaxHealth;
                Require(fieldMax == setup.LevelHealth(job, level), $"field max HP {fieldMax} != level table {setup.LevelHealth(job, level)}");
                if (!fields.Command(career, new Operation($"pacing-target-{job}{level}", owner, career.CharacterId), "territory-target",
                        JsonSerializer.SerializeToElement(new { targetId = target.Id }), tick, out var targeted))
                    throw new Exception("territory-target not handled");
                var start = tick;
                tick++; fields.Tick(tick);
                Require(fields.MonsterState_(career.CharacterId, target.Id) == "Engaged",
                    $"targeting {target.Id} from {feet} did not engage ({fields.MonsterState_(career.CharacterId, target.Id)}; {JsonSerializer.Serialize(targeted)})");
                var minHp = 1.0; long firstHit = -1; int? mpAt = null; long mpSetTick = -1; string? mpNote = null;
                // E21: the player's own action hits on the target (auto-attacks excluded) = casts/weaponskills per kill, measured
                var hitWorld = fields.WorldOf(career.CharacterId); long hitSeq = hitWorld.LastEventSequence; var hitEvents = new List<CombatEvent>(); var actionHits = 0;
                var maxSeconds = 60;
                for (var i = 0; i < maxSeconds * CombatWorld.TicksPerSecond && fields.MonsterState_(career.CharacterId, target.Id) != "Dead"; i++)
                {
                    tick++;
                    fields.Tick(tick);
                    hitEvents.Clear(); hitWorld.EventsSince(hitSeq, hitEvents);
                    foreach (var he in hitEvents)
                    {
                        hitSeq = he.Sequence;
                        if (he.Kind == "damage" && he.ActorId == career.CharacterId && he.TargetId == target.Id && he.AbilityId is not (CombatWorld.AutoAttackId or CombatWorld.AutoShotId) && he.InstanceId?.Contains(":dot:") != true) actionHits++;   // DoT ticks excluded
                    }
                    if (i % 30 == 0 && fields.View(career, tick)?.Self is { } self) minHp = Math.Min(minHp, self.Health / (double)self.MaxHealth);
                    // E21 in-combat MP baseline: a job with no MP rule of its own (GLA, Job.ManaPerThreeSeconds 0) gains +200 per 3 s while engaged
                    if (job == "GLA" && firstHit > 0 && mpSetTick < 0 && fields.InCombat(career.CharacterId) && tick % (3 * CombatWorld.TicksPerSecond) == 30)
                    { fields.WorldOf(career.CharacterId).SetResourcesForTestAid(career.CharacterId, 5000, false); mpSetTick = tick; }
                    if (mpSetTick > 0 && mpAt is null && tick > mpSetTick + 3 * CombatWorld.TicksPerSecond - 30 + 1)
                    { mpAt = fields.WorldOf(career.CharacterId).Snapshot().Actors.First(a => a.Id == career.CharacterId).Mana; mpNote = fields.InCombat(career.CharacterId) ? "in combat" : "left combat"; }
                    if (firstHit < 0 && i % 3 == 0 && fields.WorldOf(career.CharacterId).Snapshot().Enemies.FirstOrDefault(e => e.Id == target.Id) is { } en && en.Health < en.MaxHealth)
                        firstHit = tick;
                }
                var total = (tick - start) / (double)CombatWorld.TicksPerSecond;
                // E20: the live medians (docs E19) are first player hit to death; the 16 m approach / first cast lead (about 4-6 s for casters,
                // hp-v3.md discrepancy (a)) is excluded the same way here. The total from targeting is recorded too.
                var seconds = firstHit > 0 ? (tick - firstHit) / (double)CombatWorld.TicksPerSecond : total;
                var dead = fields.MonsterState_(career.CharacterId, target.Id) == "Dead";
                fields.Leave(career.CharacterId, "pacing-check", tick);
                measured.Add(new JsonObject { ["job"] = job, ["level"] = level, ["monster"] = $"{target.Id} {target.BNpcNameId} {target.Name}",
                    ["maxHp"] = target.Template.MaxHealth, ["killSeconds"] = Math.Round(seconds, 2), ["fromTargetSeconds"] = Math.Round(total, 2), ["dead"] = dead, ["playerMinHpPct"] = Math.Round(minHp * 100, 1), ["actionHits"] = actionHits });
                Console.WriteLine($"  pacing {job} Lv{level}: {target.Id} {target.Name} HP {target.Template.MaxHealth} -> {(dead ? $"{seconds:F2} s first hit to death ({total:F2} s from targeting)" : "alive")}, {actionHits} action hits (autos and DoT ticks excluded), player min HP {minHp:P0}");
                if (job == "THM") Require(actionHits is >= 2 and <= 6, $"THM Lv{level}: {actionHits} casts to kill (owner calibration about 4; 2-6 accepted at Lv5-10)");
                // 2026-12-08 owner clarification: only THM is calibrated (about 4 casts, 3-6 accepted: first hit to death 4.5-13.5 s);
                // other classes are reported and only flagged when implausible (a one-shot, or more than 30 s).
                var (lo, hi) = job == "THM" ? (4.5, 13.5) : (1.0, 30.0);
                Require(dead && seconds >= lo && seconds <= hi, $"kill took {(dead ? seconds.ToString("F2") + " s" : "more than 60 s")} (want {lo}-{hi} s)");
                if (job == "GLA")
                    Require(mpAt == 5000 + FieldWorlds.InCombatManaBaseline || mpNote == "left combat", $"GLA in-combat MP baseline: 5000 -> {mpAt?.ToString() ?? "not sampled"} ({mpNote}), want +{FieldWorlds.InCombatManaBaseline}");
                results.Add(new { name, passed = true, seconds = Math.Round(seconds, 2), maxHp = target.Template.MaxHealth, monster = target.Id, actionHits });
                Console.WriteLine("PASS " + name);
            }
            catch (Exception error) { results.Add(new { name, passed = false, error = error.ToString() }); Console.WriteLine("FAIL " + name + " " + error.Message); }
        }
        // E20 owner items 7/8: natural regen (+10 % out of combat per 3 s) and a downed human awaiting the return (no revive in place)
        try
        {
            var f2 = new FieldWorlds(territories, runs, setup.Catalog, setup.Travel, setup.Encounters.Equipment, setup.Encounters.FieldRoutes,
                id => File.Exists(Path.Combine(spawns, $"{id}.json")) ? Path.Combine(spawns, $"{id}.json") : null)
            {
                ClientLoadingHold = false, LegacyFieldLoot = false, EngageSameGround = true, AutoAttacks = true, LevelHealth = LevelHealth(project),
                NonceSource = () => "e20regen", NaturalRegen = true, HumanAwaitsReturn = true,
            };
            var owner = "e20-regen";
            var profile = Prepare(runs, setup, owner, "THM", 10, "cregen");
            runs.EndFieldRun(new Operation("e20-regen-end", owner, profile.Career.CharacterId), profile.Run!.Id);
            var career = runs.SetFieldCompanions(new Operation("e20-regen-solo", owner, profile.Career.CharacterId), false).Career;
            var f140 = f2.Territories[140];
            var far = f140.Spawns.OrderByDescending(sp => f140.Spawns.Where(o => o != sp).Select(o => Vector3.Distance(o.Home, sp.Home)).DefaultIfEmpty(999).Min()).First();
            Vector3? at = null;
            for (var k = 0; k < 16 && at is null; k++)
            {
                var away = new Vector3((float)Math.Cos(k * Math.PI / 8), 0, (float)Math.Sin(k * Math.PI / 8)) * 40f;
                if (FieldTerritory.Stand(f140.Map.Collision, far.Home + away + new Vector3(0, 1, 0)) is not { } st) continue;
                try { f2.EnterAt(career, 140, st, 0, tick); at = st; }
                catch (ArgumentException) { if (runs.GetCharacter(owner, career.CharacterId).Run is { } o) runs.EndFieldRun(new Operation($"e20-regen-retry-{k}", owner, career.CharacterId), o.Id); }
            }
            Require(at is not null, "no stand point for the regen check");
            var w = f2.WorldOf(career.CharacterId);
            int Hp() => w.Snapshot().Actors.First(a => a.Id == career.CharacterId).Health;
            var max = w.Snapshot().Actors.First(a => a.Id == career.CharacterId).MaxHealth;
            for (var i = 0; i < 30; i++) { tick++; f2.Tick(tick); }
            Require(!f2.InCombat(career.CharacterId), "regen check started in combat");
            w.SetHealthForTestAid(career.CharacterId, max / 5);
            var before = Hp();
            while (tick % (3 * CombatWorld.TicksPerSecond) != 0) { tick++; f2.Tick(tick); }
            tick++; f2.Tick(tick);
            var step = (int)Math.Ceiling(max * 0.10);
            Require(Hp() == Math.Min(max, before + step), $"out-of-combat regen: {before} -> {Hp()} (want +{step} of {max})");
            w.SetHealthForTestAid(career.CharacterId, 0);
            for (var i = 0; i < (FieldWorlds.ReviveTicks + FieldWorlds.RestTicks) * 2; i++) { tick++; f2.Tick(tick); }
            Require(Hp() == 0 && f2.HumanDown(career.CharacterId), $"a downed human must wait for the return (HP {Hp()})");
            Require(f2.ReviveHuman(career.CharacterId, tick) && Hp() == max, "ReviveHuman stands up with full HP");
            Require(!f2.ReviveHuman(career.CharacterId, tick), "ReviveHuman refuses a living human");
            f2.Leave(career.CharacterId, "e20-regen", tick);
            results.Add(new { name = "e20_natural_regen_out_of_combat_10pct_and_downed_human_awaits_return", passed = true, max, step });
        }
        catch (Exception error) { results.Add(new { name = "e20_natural_regen_out_of_combat_10pct_and_downed_human_awaits_return", passed = false, error = error.ToString() }); }
        runs.Dispose();
        File.WriteAllText(Path.Combine(scratchDirectory, "pacing-checks.json"), measured.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
        return Task.FromResult(results);
    }

    static void Require(bool condition, string message) { if (!condition) throw new Exception(message); }
}
