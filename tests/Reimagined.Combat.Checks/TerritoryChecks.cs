using System.Diagnostics;
using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Geometry;
using Reimagined.Runs;

/// <summary>
/// Original-collision movement checks: slide, ground Y in snapshots, Toto-Rak (f1r1) placement validity, AI routes around
/// walls and the 60 Hz tick cost with the pack loaded. Headless engineering evidence only (no rendered client).
/// </summary>
internal static class TerritoryChecks
{
    /// <summary>Measured values added to the report (tick cost, graph build, placements).</summary>
    public static Dictionary<string, object> Measurements { get; } = new();
    /// <summary>E27: timing samples of the Toto-Rak tick check (see territory_totorak_four_player_tick_stays_well_under_two_ms).</summary>
    private const int MeasureAttempts = 3, SearchRepeats = 5;
    /// <summary>An attempt whose thread got less than this share of the wall time was preempted (machine busy).</summary>
    private const double UncontendedCpuShare = 0.9;

    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    private static extern IntPtr GetCurrentThread();
    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    private static extern bool GetThreadTimes(IntPtr thread, out long creation, out long exit, out long kernel, out long user);
    /// <summary>CPU time of the calling thread in ms (Windows; NaN elsewhere, which disables the contention control).</summary>
    private static double ThreadCpuMs()
    {
        if (!OperatingSystem.IsWindows()) return double.NaN;
        return GetThreadTimes(GetCurrentThread(), out _, out _, out var kernel, out var user) ? (kernel + user) / 10_000.0 : double.NaN;
    }

    public static void Register(SkillCatalog catalog, string project, Action<string, Action> check)
    {
        void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
        RunState Run(string job, string build, params string[] abilities)
        {
            var run = new RunState { Id = "run-" + job, CharacterId = "c-" + job, JobId = job, BuildId = build, PermanentLevelAtEntry = 15,
                AbilityQuestsAtEntry = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet() };
            foreach (var ability in catalog.Abilities.Where(a => a.Category == AbilityCategory.Innate && a.MinPermanentLevel <= 15 && a.JobIds.Contains(job)))
                run.Abilities[ability.Id] = 1;
            foreach (var id in abilities) run.Abilities[id] = 1;
            return run;
        }
        var harmless = new EnemyAttackDefinition("nudge", "single", 1, Damage: 0, RecoverySeconds: 1);

        // ---- synthetic 3D: floor, a wall at x=2 and a 1 m high platform reached by a ramp ----
        check("territory_3d_move_slides_along_wall_and_follows_ramp_height", () =>
        {
            var world = new SyntheticWorld().Floor(-10, -10, 10, 10, 0)
                .Quad(new(2, 0, -10), new(2, 3, -10), new(2, 3, 10), new(2, 0, 10))
                .Quad(new(-10, 0, 4), new(-10, 1, 7), new(1, 1, 7), new(1, 0, 4)) // ramp up toward +Z
                .Floor(-10, 7, 1, 10, 1).World();
            var geometry = new PcbCombatGeometry(TerritoryCollision.FromWorld(world, "synthetic"), Vector3.Zero);
            var combat = new CombatWorld(catalog, new("t", "t", [new EnemyDefinition("e", "e", new(-8, -8), 1000, Attacks: [])]), geometry);
            combat.AddActor("p", Run("THM", "thm.foundation", "thm.blizzard"), new(0, -6, 5)); // stale Y is grounded on entry
            combat.SetAutoCast("p", false);
            Require(Math.Abs(combat.Snapshot().Actors[0].Position.Y) < 1e-3, "Spawn was not grounded to the floor.");
            combat.SetMoveInput("p", 1, 1);
            combat.Advance(90);
            var slid = combat.Snapshot().Actors[0].Position;
            Require(slid.X <= 2 - 0.4 + 1e-3 && slid.X > 1.5 && slid.Z > -2, $"Diagonal into the wall did not slide (it meets the wall near z=-4.4): {slid}.");
            combat.SetMoveInput("p", 0, 0);
            combat.Advance();
            // Walk up the ramp onto the platform: Y must follow the ground.
            var climber = new CombatWorld(catalog, new("t", "t", [new EnemyDefinition("e", "e", new(-8, -8), 1000, Attacks: [])]), geometry);
            climber.AddActor("p", Run("THM", "thm.foundation", "thm.blizzard"), new(-4, 2));
            climber.SetAutoCast("p", false);
            climber.SetMoveInput("p", 0, 1);
            var maxStep = 0.0; var lastY = 0.0;
            for (var i = 0; i < 100; i++)
            {
                climber.Advance();
                var y = climber.Snapshot().Actors[0].Position.Y;
                maxStep = Math.Max(maxStep, Math.Abs(y - lastY)); lastY = y;
            }
            var top = climber.Snapshot().Actors[0].Position;
            Require(top.Z > 7.5 && Math.Abs(top.Y - 1) < 1e-3 && maxStep < 0.1, $"Ramp walk did not follow the ground: {top} maxStep={maxStep:F3}.");
            Measurements["syntheticSlideEnd"] = new { slid.X, slid.Z, slid.Y };
        });

        check("territory_flat_arena_slide_is_opt_in_per_axis", () =>
        {
            var enemy = new EncounterDefinition("t", "t", [new EnemyDefinition("e", "e", new(0, -20), 1000, Attacks: [])]);
            CombatPoint Walk(ICombatGeometry geometry)
            {
                var world = new CombatWorld(catalog, enemy, geometry);
                world.AddActor("p", Run("THM", "thm.foundation", "thm.blizzard"), new(0, 0));
                world.SetAutoCast("p", false);
                world.SetMoveInput("p", 1, 1);
                world.Advance(120);
                return world.Snapshot().Actors[0].Position;
            }
            var slid = Walk(BoxArena.Create(3, true));
            var stopped = Walk(BoxArena.Create(3, false));
            Require(slid.X <= 3 && slid.X > 2.8 && slid.Z > 6 && slid.Y == 0, $"Per-axis arena did not slide: {slid}.");
            Require(stopped.X <= 3 && stopped.X > 2.8 && Math.Abs(stopped.X - stopped.Z) < 1e-9,
                $"A geometry that did not opt in changed behaviour: {stopped}.");
        });

        // ---- Toto-Rak (f1r1) with the original baked collision ----
        var packPath = Path.Combine(project, "state/conversion-cache/territories/f1r1/collision/collision.rcol");
        if (!File.Exists(packPath))
        {
            check("territory_totorak_pack_present", () => throw new InvalidOperationException("Missing local pack " + packPath));
            return;
        }
        var scene = CombatScenes.TotoRak;
        var collision = TerritoryCollision.Load(packPath, scene.BgName);
        var route = JsonDocument.Parse(File.ReadAllText(Path.Combine(project, "config/dungeons/totorak-study.json"))).RootElement;
        var spawns = route.GetProperty("actorSpawns").EnumerateArray()
            .Select(p => new CombatPoint(p.GetProperty("x").GetDouble(), p.GetProperty("z").GetDouble())).ToArray();
        var json = new JsonSerializerOptions(JsonSerializerDefaults.Web);
        var stages = route.GetProperty("stages").EnumerateArray().Select(stage => (
            Id: stage.GetProperty("id").GetString()!,
            Enemies: stage.GetProperty("enemies").Deserialize<EnemyDefinition[]>(json)!)).ToArray();
        // The graph is flooded from the first party spawn only, so "on the graph" means reachable on foot from the party.
        var graphWatch = Stopwatch.StartNew();
        var origin = scene.Origin;
        collision.BuildWalkGraph([new Vector3((float)spawns[0].X + origin.X, origin.Y + 0.5f, (float)spawns[0].Z + origin.Z)], CombatScenes.GraphRadius);
        Measurements["totorakPackLoadMs"] = Math.Round(collision.LoadTime.TotalMilliseconds, 1);
        Measurements["totorakGraphBuildMs"] = Math.Round(graphWatch.Elapsed.TotalMilliseconds, 1);
        Measurements["totorakGraphNodes"] = collision.WalkGraph!.NodeCount;

        check("territory_totorak_stage_spawns_are_standable_and_mutually_reachable", () =>
        {
            var geometry = new PcbCombatGeometry(collision, origin);
            var problems = new List<string>();
            var placements = new List<(string Label, CombatPoint Point)>();
            for (var i = 0; i < spawns.Length; i++) placements.Add(($"actorSpawns[{i}]", spawns[i]));
            IEnumerable<EnemyDefinition> Expand(EnemyDefinition e) => new[] { e }
                .Concat((e.Phases ?? []).SelectMany(p => p.Spawns).SelectMany(Expand))
                .Concat((e.Attacks ?? []).Where(a => a.SpawnOnResolve is not null && !a.SpawnAtTarget).SelectMany(a => Expand(a.SpawnOnResolve!)));
            foreach (var stage in stages)
                foreach (var enemy in stage.Enemies.SelectMany(Expand))
                    placements.Add(($"{stage.Id}/{enemy.Id}", enemy.Position));
            var path = new List<CombatPoint>();
            var grounded = new List<object>();
            foreach (var (label, point) in placements)
            {
                if (!geometry.TryGround(point, out var feet) || !geometry.CanStand(feet)) { problems.Add($"{label} local({point.X},{point.Z}) is not standable."); continue; }
                if (!geometry.TryFindPath(spawns[0], feet, path)) problems.Add($"{label} local({point.X},{point.Z}) y={feet.Y} is not reachable from the party spawn.");
                grounded.Add(new { label, feet.X, feet.Y, feet.Z });
            }
            Measurements["totorakPlacements"] = grounded;
            Require(problems.Count == 0, string.Join(" ", problems));
            Require(placements.Count >= 4 + stages.Length, "Too few placements read from the route.");
        });

        // A fixed f1r1 pair where a pillar blocks the straight line (found by scanning the pack; see docs/server-v31.md).
        var near = new CombatPoint(-30, -10);
        var far = new CombatPoint(-20, -16);
        check("territory_totorak_companion_and_enemy_path_around_a_wall", () =>
        {
            var geometry = new PcbCombatGeometry(collision, origin);
            var groundedA = geometry.TryGround(near, out var a); var groundedB = geometry.TryGround(far, out var b);
            Require(groundedA && groundedB, "Test pair is not on the ground.");
            Require(!geometry.HasLineOfSight(a, b), "The test pair is no longer occluded.");
            var straight = a; var direction = new CombatPoint((b.X - a.X) / a.Distance(b), (b.Z - a.Z) / a.Distance(b));
            for (var i = 0; i < 200; i++) straight = geometry.Move(straight, direction.X * .075, direction.Z * .075).Position;
            Require(straight.Distance(b) > 2, $"A straight walk is no longer blocked: {straight}.");

            // Enemy pursuit: a pursuing enemy walks around the pillar to a stationary player.
            var pursuer = new CombatWorld(catalog, new("t", "t", [new EnemyDefinition("hunter", "hunter", b, 100000,
                Attacks: [harmless], PursuitSpeed: 3, MeleeReach: 1)]), geometry);
            pursuer.AddActor("mage", Run("THM", "thm.foundation", "thm.blizzard"), a);
            pursuer.SetAutoCast("mage", false);
            var reachedAt = -1L;
            for (var i = 0; i < 600 && reachedAt < 0; i++)
            {
                pursuer.Advance();
                var s = pursuer.Snapshot();
                if (s.Enemies[0].Position.Distance(s.Actors[0].Position) <= 1.3) reachedAt = s.Tick;
            }
            Require(reachedAt > 0 && pursuer.PathSearches > 0, $"Enemy did not route around the wall (searches={pursuer.PathSearches}).");
            Require(geometry.CanStand(pursuer.Snapshot().Enemies[0].Position), "Enemy ended off the walkable ground.");

            // Companion: an AUTO marauder walks around the pillar to a stationary enemy and lands melee hits.
            var companion = new CombatWorld(catalog, new("t", "t", [new EnemyDefinition("target", "target", b, 100000, Attacks: [harmless])]), geometry);
            companion.AddActor("tank", Run("MRD", "mrd.foundation", "mrd.heavy_swing", "mrd.tomahawk"), a, autoPilot: true);
            var hitAt = -1L;
            for (var i = 0; i < 900 && hitAt < 0; i++)
            {
                companion.Advance();
                var hit = companion.Snapshot().Events.FirstOrDefault(e => e.Kind == "damage" && e.ActorId == "tank" && e.AbilityId == "mrd.heavy_swing");
                if (hit is not null) hitAt = hit.Tick;
            }
            var end = companion.Snapshot().Actors[0].Position;
            Require(hitAt > 0 && companion.PathSearches > 0, $"Companion did not reach melee around the wall: end={end} searches={companion.PathSearches}.");

            // Control: the same pursuit without a walk graph presses into the pillar (slide only) and does not arrive in time.
            var bare = new PcbCombatGeometry(TerritoryCollision.FromWorld(collision.World, "f1r1-no-graph"), origin);
            var control = new CombatWorld(catalog, new("t", "t", [new EnemyDefinition("hunter", "hunter", b, 100000,
                Attacks: [harmless], PursuitSpeed: 3, MeleeReach: 1)]), bare);
            control.AddActor("mage", Run("THM", "thm.foundation", "thm.blizzard"), a);
            control.SetAutoCast("mage", false);
            control.Advance((int)reachedAt);
            var controlGap = control.Snapshot().Enemies[0].Position.Distance(control.Snapshot().Actors[0].Position);
            Measurements["wallPathing"] = new { enemyReachedTick = reachedAt, companionHitTick = hitAt, pursuitSearches = pursuer.PathSearches,
                companionSearches = companion.PathSearches, controlGapAtSameTick = Math.Round(controlGap, 2) };
            Require(controlGap > 1.3, $"Control without a graph also arrived (gap {controlGap:F2}); the pair no longer exercises pathing.");
        });

        check("territory_totorak_graph_routes_walk_at_per_tick_steps_and_ai_recovers_any_snag", () =>
        {
            // Before the mover fix the graph accepted edges with one 0.2 m-substep move and per-tick steps (0.075 m)
            // dead-stopped on 148 f1r1 edges. Edges are now re-walked at play steps (PcbDerivedWalkGraph.PlayValidationSteps),
            // so no graph edge may snag; the AI sidestep recovery is still exercised on any edge that does.
            var graph = collision.WalkGraph!;
            var mover = collision.Mover;
            int edges = 0, snagged = 0, tried = 0, reached = 0, recoveredWithUnstick = 0;
            var failures = new List<string>();
            CombatPoint? sampleStart = null, sampleGoal = null;
            for (var n = 0; n < graph.NodeCount; n++)
            {
                var a = graph.NodePosition(n);
                var counted = false;
                foreach (var s in graph.Successors(n))
                {
                    edges++;
                    var b = graph.NodePosition(s);
                    var p = a; var stuck = false;
                    for (var i = 0; i < 40; i++)
                    {
                        var rest = new Vector2(b.X - p.X, b.Z - p.Z); if (rest.Length() < 0.02f) break;
                        var d = Vector2.Normalize(rest) * MathF.Min(4.5f / 60, rest.Length());
                        var r = mover.Move(p, new Vector3(d.X, 0, d.Y));
                        if (MathF.Abs(r.Position.X - p.X) + MathF.Abs(r.Position.Z - p.Z) < 1e-5f) { stuck = true; break; }
                        p = r.Position;
                    }
                    if (!stuck) continue;
                    snagged++;
                    if (counted) continue;
                    counted = true;
                    // An AUTO marauder starting on the snagged edge must still reach a target 5 m along it.
                    var geometry = new PcbCombatGeometry(collision, origin);
                    var start = geometry.ToLocal(a);
                    var dir = Vector2.Normalize(new Vector2(b.X - a.X, b.Z - a.Z));
                    if (!geometry.TryGround(new CombatPoint(start.X + dir.X * 5, start.Z + dir.Y * 5, start.Y + 1), out var goal) || !geometry.CanStand(goal)) continue;
                    tried++;
                    var world = new CombatWorld(catalog, new("t", "t", [new EnemyDefinition("e", "e", goal, 100000, Attacks: [harmless])]), geometry);
                    world.AddActor("tank", Run("MRD", "mrd.foundation", "mrd.heavy_swing"), start, autoPilot: true);
                    var hit = false;
                    for (var i = 0; i < 900 && !hit; i++)
                    {
                        world.Advance();
                        hit = world.Snapshot().Events.Any(e => e.Kind == "damage" && e.ActorId == "tank");
                    }
                    if (hit) { reached++; if (world.Unsticks > 0) { recoveredWithUnstick++; sampleStart ??= start; sampleGoal ??= goal; } }
                    else failures.Add($"local({start.X},{start.Z},{start.Y})->({Math.Round(goal.X, 2)},{Math.Round(goal.Z, 2)}) end={world.Snapshot().Actors[0].Position}");
                }
            }
            Measurements["perTickSnags"] = new { graphEdges = edges, snaggedEdges = snagged, aiTrials = tried, aiReached = reached,
                aiReachedAfterSidestep = recoveredWithUnstick, unresolved = failures };
            Console.WriteLine($"SNAGS f1r1 edges={edges} snagged={snagged} aiTrials={tried} reached={reached} viaSidestep={recoveredWithUnstick}");
            Require(snagged == 0, $"{snagged}/{edges} play-validated graph edges still snag at 75 mm per tick.");
            Require(reached >= tried * 0.8, $"AI recovered on only {reached}/{tried} snagged edges: {string.Join("; ", failures.Take(5))}");
        });

        check("territory_totorak_snapshot_carries_ground_y_for_actors_and_enemies", () =>
        {
            var geometry = new PcbCombatGeometry(collision, origin);
            var stage = stages[0].Enemies;
            var world = new CombatWorld(catalog, new(stages[0].Id, "t", stage), geometry);
            foreach (var (spawn, i) in spawns.Select((s, i) => (s, i)))
                world.AddActor("p" + i, Run("THM", "thm.foundation", "thm.blizzard"), spawn);
            world.Advance();
            var snapshot = world.Snapshot();
            foreach (var actor in snapshot.Actors)
            {
                Require(geometry.TryGround(actor.Position with { Y = actor.Position.Y + 0.5 }, out var g) && Math.Abs(g.Y - actor.Position.Y) < 0.02,
                    $"{actor.Id} Y {actor.Position.Y} is not the ground height.");
            }
            Require(snapshot.Actors.Any(a => Math.Abs(a.Position.Y) > 1e-3) || snapshot.Enemies.Any(e => Math.Abs(e.Position.Y) > 1e-3),
                "No non-zero ground Y reached the snapshot (expected sloped Toto-Rak floor).");
            foreach (var enemy in snapshot.Enemies)
                Require(geometry.TryGround(enemy.Position with { Y = enemy.Position.Y + 0.5 }, out var g) && Math.Abs(g.Y - enemy.Position.Y) < 0.02,
                    $"{enemy.Id} Y {enemy.Position.Y} is not the ground height.");
            var serialized = JsonSerializer.Serialize(snapshot.Actors[0].Position, json);
            Require(serialized.Contains("\"y\":") && serialized.Contains("\"x\":") && serialized.Contains("\"z\":"), "CombatPoint JSON lacks x/y/z: " + serialized);
        });

        check("territory_totorak_four_player_tick_stays_well_under_two_ms", () =>
        {
            (double Mean, double P99, double Max, long Searches, double CpuMean, double CpuShare) Measure(ICombatGeometry geometry)
            {
                var enemies = stages[0].Enemies.Select(e => e with { MaxHealth = 5_000_000, PursuitSpeed = 3 })
                    .Append(new EnemyDefinition("add", "add", far, 5_000_000, Attacks: [harmless], PursuitSpeed: 3)).ToArray();
                var world = new CombatWorld(catalog, new("perf", "perf", enemies), geometry);
                world.AddActor("thm", Run("THM", "thm.foundation", "thm.blizzard"), spawns[0], autoPilot: true, bonusHealth: 10000);
                world.AddActor("blm", Run("THM", "thm.foundation", "thm.blizzard"), spawns[1], autoPilot: true, bonusHealth: 10000);
                world.AddActor("mrd", Run("MRD", "mrd.foundation", "mrd.heavy_swing", "mrd.tomahawk"), near, autoPilot: true, bonusHealth: 10000);
                world.AddActor("cnj", Run("CNJ", "cnj.foundation", "cnj.stone", "cnj.cure"), spawns[3], autoPilot: true, bonusHealth: 10000);
                world.Advance(60); // warm-up (JIT)
                var samples = new double[1800];
                var watch = new Stopwatch();
                var cpuBefore = ThreadCpuMs();
                for (var i = 0; i < samples.Length; i++)
                {
                    watch.Restart();
                    world.Advance();
                    samples[i] = watch.Elapsed.TotalMilliseconds;
                }
                var cpu = ThreadCpuMs() - cpuBefore;
                var wall = samples.Sum();
                Array.Sort(samples);
                return (samples.Average(), samples[(int)(samples.Length * 0.99)], samples[^1], world.PathSearches,
                    cpu / samples.Length, wall > 0 ? cpu / wall : double.NaN);
            }
            // Worst single A* search on this graph (the search repeats per agent at most every 10-14 ticks; failed ones back off 1 s).
            var probe = new PcbCombatGeometry(collision, origin);
            var waypoints = new List<CombatPoint>();
            var worstSearch = 0.0; var searches = 0;
            var searchWatch = new Stopwatch();
            var worstIndex = -1; var worstFound = false; var worstCold = 0.0;
            probe.TryFindPath(spawns[0], probe.ToLocal(collision.WalkGraph!.NodePosition(0)), waypoints); // JIT warm-up, not timed
            for (var n = 0; n < collision.WalkGraph!.NodeCount; n += 97)
            {
                var target = probe.ToLocal(collision.WalkGraph.NodePosition(n));
                // Cold (first) time and the best of three: a one-off pause (GC, cache) shows in the cold time only.
                var found = false; var best = double.MaxValue;
                for (var repeat = 0; repeat < SearchRepeats; repeat++)
                {
                    searchWatch.Restart();
                    found = probe.TryFindPath(spawns[0], target, waypoints);
                    var ms = searchWatch.Elapsed.TotalMilliseconds;
                    if (repeat == 0) worstCold = Math.Max(worstCold, ms);
                    best = Math.Min(best, ms);
                }
                if (best > worstSearch) { worstSearch = best; worstIndex = searches; worstFound = found; }
                searches++;
            }
            var unreachableWatch = Stopwatch.StartNew();
            var foundUnreachable = probe.TryFindPath(spawns[0], new CombatPoint(400, 400), waypoints);
            var unreachableMs = unreachableWatch.Elapsed.TotalMilliseconds;
            // E27: wall-clock samples on a machine shared with other suites (run-suites.sh starts them side by side) include time
            // the measuring thread spent preempted, which only ever adds. Each attempt also records the thread's own CPU time
            // (GetThreadTimes): CPU / wall is the share of the wall time the thread actually ran. Attempts with a share of at
            // least UncontendedCpuShare are judged on wall-clock mean and p99 exactly as before (lowest p99 of up to
            // MeasureAttempts fresh worlds; a tick that is really too slow stays over budget in every attempt). When every
            // attempt was preempted, the wall-clock p99 is not a measurement of the tick: the mean is then judged on CPU time
            // and the p99 is reported as not judged (tickCost.packJudgedOn = "cpu-mean-only"), never as passed.
            (double Mean, double P99, double Max, long Searches, double CpuMean, double CpuShare)? Best(Func<ICombatGeometry> geometry,
                List<object> attempts, out (double Mean, double P99, double Max, long Searches, double CpuMean, double CpuShare) last)
            {
                (double Mean, double P99, double Max, long Searches, double CpuMean, double CpuShare)? best = null;
                last = default;
                for (var attempt = 0; attempt < MeasureAttempts; attempt++)
                {
                    GC.Collect(); GC.WaitForPendingFinalizers();
                    var result = Measure(geometry());
                    last = result;
                    var uncontended = double.IsNaN(result.CpuShare) || result.CpuShare >= UncontendedCpuShare;
                    attempts.Add(new { p99Ms = Math.Round(result.P99, 4), meanMs = Math.Round(result.Mean, 4), cpuMeanMs = Math.Round(result.CpuMean, 4),
                        cpuShare = Math.Round(result.CpuShare, 3), uncontended });
                    if (uncontended && (best is null || result.P99 < best.Value.P99)) best = result;
                    if (best is { Mean: < 0.5, P99: < 1.0 }) break;
                }
                return best;
            }
            var flatAttempts = new List<object>();
            var packAttempts = new List<object>();
            var flatBest = Best(() => new OpenCombatGeometry(), flatAttempts, out var flatLast);
            var packBest = Best(() => new PcbCombatGeometry(collision, origin), packAttempts, out var packLast);
            var flat = flatBest ?? flatLast;
            var pack = packBest ?? packLast;
            var packJudgedOn = packBest is null ? "cpu-mean-only" : "wall-mean-and-p99";
            Measurements["tickCost"] = new
            {
                ticks = 1800, players = 4, budgetMs = 2.0,
                pack = new { meanMs = Math.Round(pack.Mean, 4), p99Ms = Math.Round(pack.P99, 4), maxMs = Math.Round(pack.Max, 4), pathSearches = pack.Searches },
                open = new { meanMs = Math.Round(flat.Mean, 4), p99Ms = Math.Round(flat.P99, 4), maxMs = Math.Round(flat.Max, 4) },
                packJudgedOn, packAttempts, openAttempts = flatAttempts, searchRepeats = SearchRepeats,
                worstSingleSearchMs = Math.Round(worstSearch, 4), worstColdSearchMs = Math.Round(worstCold, 4), searchesSampled = searches, offGraphSearchMs = Math.Round(unreachableMs, 4)
            };
            Require(!foundUnreachable, "A path was found to a point off the graph.");
            Require(worstSearch < 2, $"A single A* search took {worstSearch:F3} ms (sample {worstIndex} of {searches}, path found: {worstFound}).");
            Console.WriteLine($"TICK toto-rak 4p pack mean={pack.Mean:F4}ms p99={pack.P99:F4}ms max={pack.Max:F4}ms searches={pack.Searches}; open mean={flat.Mean:F4}ms p99={flat.P99:F4}ms; worst search {worstSearch:F4}ms");
            if (packBest is null)
            {
                Console.WriteLine($"TICK toto-rak 4p: every attempt was preempted (CPU share {pack.CpuShare:F2} < {UncontendedCpuShare}); p99 not judged, mean judged on CPU time {pack.CpuMean:F4} ms.");
                Require(pack.CpuMean < 0.5, $"Tick cost too high: CPU mean {pack.CpuMean:F3} ms (every attempt preempted; budget: well under 2 ms).");
            }
            else
                Require(pack.Mean < 0.5 && pack.P99 < 1.0, $"Tick cost too high: mean {pack.Mean:F3} ms, p99 {pack.P99:F3} ms (budget: well under 2 ms).");
        });
    }

    /// <summary>Square flat arena |x|,|z| &lt;= half (optionally opting into the per-axis slide).</summary>
    private sealed class BoxArena(double half) : ICombatGeometry
    {
        public bool CanStand(CombatPoint p) => Math.Abs(p.X) <= half + 1e-9 && Math.Abs(p.Z) <= 1000;
        public bool HasLineOfSight(CombatPoint from, CombatPoint to) => CanStand(from) && CanStand(to);
        public static ICombatGeometry Create(double half, bool slide) => slide ? new Sliding(half) : new BoxArena(half);
        private sealed class Sliding(double half) : IPerAxisSlideGeometry
        {
            public bool CanStand(CombatPoint p) => Math.Abs(p.X) <= half + 1e-9 && Math.Abs(p.Z) <= 1000;
            public bool HasLineOfSight(CombatPoint from, CombatPoint to) => CanStand(from) && CanStand(to);
        }
    }

    /// <summary>Synthetic collision from quads (same triangle layout as the geometry checks).</summary>
    private sealed class SyntheticWorld
    {
        private readonly List<float> vertices = []; private readonly List<ulong> materials = [];
        public SyntheticWorld Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d) => Tri(a, b, c).Tri(a, c, d);
        public SyntheticWorld Floor(float x0, float z0, float x1, float z1, float y) =>
            Quad(new(x0, y, z0), new(x0, y, z1), new(x1, y, z1), new(x1, y, z0));
        private SyntheticWorld Tri(Vector3 a, Vector3 b, Vector3 c)
        {
            foreach (var p in new[] { a, b, c }) { vertices.Add(p.X); vertices.Add(p.Y); vertices.Add(p.Z); }
            materials.Add(0x7004);
            return this;
        }
        public CollisionWorld World() => new(new CollisionPack(vertices.ToArray(), materials.ToArray(), new uint[materials.Count],
            [new CollisionSource(CollisionSourceKind.Tile, "synthetic")]));
    }
}
