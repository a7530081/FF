using System.Diagnostics;
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Geometry;

// Reimagined.Geometry checks.
//   (no args)                     synthetic cases + real-data cases for every baked pack that has gate-input.json
//   --report <input> <output>     gate report for tools/territory/check_collision.py (flood fill, exits, Level points)
var root = FindRoot();
if (args.Length == 3 && args[0] == "--report") return GateReport.Run(args[1], args[2]);
//   --export-vectors / --export-routes   client-port reference data (ClientVectorExport.cs; additive)
if (args.Length >= 3 && args[0] is "--export-vectors" or "--export-routes") return ClientVectorExport.Run(args);
// "--no-glide" (any diagnostic mode) turns the continuous step-down off: MoveSettings.DescentSlope = 0, the instant rule (A/B).
var glideSlope = args.Contains("--no-glide") ? 0f : new MoveSettings().DescentSlope;
void Print(bool ok, string name, string detail) => Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {name}  {detail}");
if (args.Length >= 1 && args[0] == "--snags")
{
    // Diagnostic: per-tick walks over the known snag regions; writes the report to args[1] when given.
    var snagReports = new JsonArray();
    foreach (var region in SnagChecks.KnownRegions(root))
        foreach (var validated in new[] { false, true })
            snagReports.Add(SnagChecks.Run(region, Print, 40, require: true, playValidated: validated, settings: new MoveSettings { DescentSlope = glideSlope }));
    var text = snagReports.ToJsonString(new JsonSerializerOptions { WriteIndented = true });
    if (args.Length >= 2 && !args[1].StartsWith("--")) File.WriteAllText(args[1], text); else Console.WriteLine(text);
    return 0;
}
if (args.Length >= 2 && args[0] == "--real")
{
    // Diagnostic: the real-data checks of one gate-input.json; "--no-fallback" uses the pre-2026-12-05 mover rule (A/B).
    var noFallback = args.Contains("--no-fallback");
    RealData.Run(args[1], Print, new MoveSettings { SubstepFallback = !noFallback, SubstepSlide = !args.Contains("--no-slide"), DescentSlope = glideSlope });
    return 0;
}
if (args.Length >= 1 && args[0] == "--stairs")
{
    // Diagnostic: continuous step-down walks on w1t1 (rule vs instant), JSON to args[1] when given.
    var rep = StairChecks.RunW1t1(root, Print, glideSlope > 0);
    var text = rep?.ToJsonString(new JsonSerializerOptions { WriteIndented = true }) ?? "{}";
    if (args.Length >= 2 && !args[1].StartsWith("--")) File.WriteAllText(args[1], text); else Console.WriteLine(text);
    return 0;
}
if (args.Length >= 1 && args[0] == "--synthetic")
{
    // Synthetic cases only (writes no evidence).
    var bad = 0;
    Synthetic.Run((ok, name, detail) => { Print(ok, name, detail); if (!ok) bad++; });
    FastModeChecks.Run((ok, name, detail) => { Print(ok, name, detail); if (!ok) bad++; });
    Console.WriteLine(bad == 0 ? "SYNTHETIC PASSED" : $"{bad} SYNTHETIC FAILED");
    return bad == 0 ? 0 : 1;
}
if (args.Length == 7 && args[0] == "--debug-move")
{
    var w = new CollisionWorld(CollisionPack.Load(args[1])); var mv = new CharacterMover(w);
    var p = new Vector3(float.Parse(args[2]), float.Parse(args[3]), float.Parse(args[4]));
    var dir = new Vector3(float.Parse(args[5]), 0, float.Parse(args[6]));
    for (var i = 0; i < 24; i++) { var r = mv.Move(p, dir * 0.1f); Console.WriteLine($"{r.Position.X:F3} {r.Position.Y:F3} {r.Position.Z:F3} blocked={r.Blocked} dropped={r.Dropped}"); p = r.Position; }
    return 0;
}

var failures = 0;
void Check(bool condition, string name, string detail = "")
{
    Console.WriteLine($"{(condition ? "PASS" : "FAIL")} {name}{(detail.Length > 0 ? "  " + detail : "")}");
    if (!condition) failures++;
}

Synthetic.Run(Check);
FastModeChecks.Run(Check);
var realReports = new JsonArray();
foreach (var input in Directory.Exists(Path.Combine(root, "state/conversion-cache/territories"))
             ? Directory.GetFiles(Path.Combine(root, "state/conversion-cache/territories"), "gate-input.json", SearchOption.AllDirectories).OrderBy(x => x, StringComparer.Ordinal).ToArray()
             : Array.Empty<string>())
    realReports.Add(RealData.Run(input, Check));
// Step-size invariance on the recorded snag regions (Toto-Rak combat graph, Ul'dah 130 spot).
var snagEvidence = new JsonArray();
foreach (var region in SnagChecks.KnownRegions(root))
    foreach (var validated in new[] { false, true })
        snagEvidence.Add(SnagChecks.Run(region, Check, 12, require: true, playValidated: validated));
if (snagEvidence.Count > 0)
{
    var snagFile = Path.Combine(root, "evidence/territories/mover-step-invariance.json");
    Directory.CreateDirectory(Path.GetDirectoryName(snagFile)!);
    File.WriteAllText(snagFile, new JsonObject
    {
        ["tool"] = "tests/Reimagined.Geometry.Checks",
        ["ranUtc"] = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
        ["regions"] = snagEvidence,
        ["note"] = "Engineering check: graph edges re-walked at per-tick steps with the real mover. Not rendered-client evidence.",
    }.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
}
// Continuous step-down on the 130 stair landing and every descending w1t1 graph edge (StairChecks).
var stairReport = StairChecks.RunW1t1(root, Check);
if (stairReport != null)
    File.WriteAllText(Path.Combine(root, "evidence/territories/w1t1/stair-descent.json"), new JsonObject
    {
        ["tool"] = "tests/Reimagined.Geometry.Checks --stairs",
        ["ranUtc"] = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
        ["report"] = stairReport,
        ["note"] = "Engineering check of the continuous step-down rule on the baked w1t1 pack. Not rendered-client evidence.",
    }.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
foreach (var rep in realReports)
{
    var evidence = Path.Combine(root, "evidence/territories", rep!["bg"]!.GetValue<string>(), "collision-checks.json");
    Directory.CreateDirectory(Path.GetDirectoryName(evidence)!);
    File.WriteAllText(evidence, new JsonObject
    {
        ["tool"] = "tests/Reimagined.Geometry.Checks",
        ["ranUtc"] = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"),
        ["failuresAllPacks"] = failures,
        ["synthetic"] = Synthetic.Summary.DeepClone(),
        ["realData"] = rep.DeepClone(),
        ["note"] = "Engineering checks of the movement rule against baked PCB packs. Not rendered-client or human playtest evidence.",
    }.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
}
Console.WriteLine(failures == 0 ? "ALL GEOMETRY CHECKS PASSED" : $"{failures} GEOMETRY CHECK(S) FAILED");
return failures == 0 ? 0 : 1;

static string FindRoot()
{
    var dir = AppContext.BaseDirectory;
    while (dir != null && !File.Exists(Path.Combine(dir, "AGENTS.md"))) dir = Path.GetDirectoryName(dir);
    return dir ?? Directory.GetCurrentDirectory();
}

/// <summary>Synthetic geometry built from quads and boxes.</summary>
static class Synthetic
{
    public static JsonObject Summary { get; } = new();
    private sealed class Builder
    {
        public readonly List<float> V = new(); public readonly List<ulong> M = new();
        public Builder Tri(Vector3 a, Vector3 b, Vector3 c, ulong mat = 0x7004)
        { foreach (var p in new[] { a, b, c }) { V.Add(p.X); V.Add(p.Y); V.Add(p.Z); } M.Add(mat); return this; }
        public Builder Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, ulong mat = 0x7004) => Tri(a, b, c, mat).Tri(a, c, d, mat);
        public Builder Floor(float x0, float z0, float x1, float z1, float y, ulong mat = 0x7004) =>
            Quad(new(x0, y, z0), new(x0, y, z1), new(x1, y, z1), new(x1, y, z0), mat);
        /// <summary>Axis-aligned box with all six faces.</summary>
        public Builder Box(Vector3 min, Vector3 max, ulong mat = 0x7004)
        {
            Vector3 P(int i) => new((i & 1) != 0 ? max.X : min.X, (i & 2) != 0 ? max.Y : min.Y, (i & 4) != 0 ? max.Z : min.Z);
            int[][] f = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]];
            foreach (var q in f) Quad(P(q[0]), P(q[1]), P(q[2]), P(q[3]), mat);
            return this;
        }
        public CollisionWorld World(MaterialPolicy? policy = null) => new(new CollisionPack(V.ToArray(), M.ToArray(),
            new uint[M.Count], [new CollisionSource(CollisionSourceKind.Tile, "synthetic")]), policy);
    }

    private static MoveResult Walk(CharacterMover mover, ref Vector3 p, Vector3 dir, float speed, int ticks, Action<MoveResult>? each = null)
    {
        var d = Vector3.Normalize(dir) * speed / 30f;
        MoveResult r = default;
        for (var i = 0; i < ticks; i++) { r = mover.Move(p, d); p = r.Position; each?.Invoke(r); }
        return r;
    }

    public static void Run(Action<bool, string, string> check)
    {
        var settings = new MoveSettings();
        // 1. wall slide
        {
            var w = new Builder().Floor(-10, -10, 10, 10, 0).Quad(new(2, 0, -10), new(2, 3, -10), new(2, 3, 10), new(2, 0, 10)).World();
            var m = new CharacterMover(w, settings); var p = Vector3.Zero;
            Walk(m, ref p, new(1, 0, 1), 4.5f, 30);
            check(p.X <= 2 - settings.Radius + 1e-3f && p.X > 1.5f && p.Z > 2.5f, "synthetic wall slide keeps moving along the wall", $"end=({p.X:F3},{p.Z:F3})");
        }
        // 2. concave corner
        {
            var w = new Builder().Floor(-10, -10, 10, 10, 0)
                .Quad(new(2, 0, -10), new(2, 3, -10), new(2, 3, 10), new(2, 0, 10))
                .Quad(new(-10, 0, 2), new(10, 0, 2), new(10, 3, 2), new(-10, 3, 2)).World();
            var m = new CharacterMover(w, settings); var p = Vector3.Zero;
            Walk(m, ref p, new(1, 0, 1), 4.5f, 60);
            check(MathF.Abs(p.X - 1.6f) < 0.01f && MathF.Abs(p.Z - 1.6f) < 0.01f && m.CanStandAt(p), "synthetic corner settles at radius from both walls", $"end=({p.X:F3},{p.Z:F3})");
        }
        // 3. stairs up and down: 10 steps, 0.3 m rise, 0.4 m tread, closed risers
        {
            var b = new Builder().Floor(-5, -2, 0, 2, 0);
            for (var i = 0; i < 10; i++)
            {
                float x0 = i * 0.4f, y = (i + 1) * 0.3f;
                b.Quad(new(x0, y - 0.3f, -2), new(x0, y, -2), new(x0, y, 2), new(x0, y - 0.3f, 2));
                b.Floor(x0, -2, x0 + 0.4f, 2, y);
            }
            b.Floor(4, -2, 9, 2, 3f);
            var w = b.World(); var m = new CharacterMover(w, settings); var p = new Vector3(-2, 0, 0);
            var maxJump = 0f; var prevY = p.Y;
            Walk(m, ref p, new(1, 0, 0), 4.5f, 60, r => { maxJump = MathF.Max(maxJump, MathF.Abs(r.Position.Y - prevY)); prevY = r.Position.Y; });
            check(p.X > 6 && MathF.Abs(p.Y - 3) < 1e-3f, "synthetic stairs up (0.3 m rise)", $"end=({p.X:F2},{p.Y:F2})");
            var dropped = false; var lowestAboveFloor = float.MaxValue;
            Walk(m, ref p, new(-1, 0, 0), 4.5f, 60, r => { dropped |= r.Dropped; });
            check(p.X < -1 && MathF.Abs(p.Y) < 1e-3f && !dropped, "synthetic stairs down stay grounded (no drop)", $"end=({p.X:F2},{p.Y:F2}) maxTickRise={maxJump:F2}");
            _ = lowestAboveFloor;
        }
        // 4. ledge: drop vs block
        {
            var w = new Builder().Floor(-5, -5, 5, 5, 0).Floor(5, -5, 15, 5, -3)
                .Quad(new(5, -3, -5), new(5, 0, -5), new(5, 0, 5), new(5, -3, 5)).World();
            var p = Vector3.Zero; var r = Walk(new CharacterMover(w, settings), ref p, new(1, 0, 0), 4.5f, 60);
            check(p.X > 9 && MathF.Abs(p.Y + 3) < 1e-3f, "synthetic ledge drop policy lands on the lower floor", $"end=({p.X:F2},{p.Y:F2})");
            p = Vector3.Zero; Walk(new CharacterMover(w, settings with { Ledge = LedgePolicy.Block }), ref p, new(1, 0, 0), 4.5f, 60);
            // Feet are supported while any sample of the SupportRadius foot disc is on the floor, so Block stops with the
            // centre at most SupportRadius past the edge (it was exactly at the edge before the step-size fix).
            check(p.X <= 5.001f + settings.SupportRadius && p.X > 4.7f && p.Y == 0, "synthetic ledge block policy stops at the edge (within the foot support radius)", $"end=({p.X:F2},{p.Y:F2})");
        }
        // 5. slopes: 40 deg climbs, 60 deg refused
        foreach (var (deg, climbable) in new[] { (40f, true), (60f, false) })
        {
            var rise = MathF.Tan(deg * MathF.PI / 180) * 5;
            var w = new Builder().Floor(-5, -3, 0, 3, 0).Quad(new(0, 0, -3), new(0, 0, 3), new(5, rise, 3), new(5, rise, -3))
                .Floor(5, -3, 10, 3, rise).World();
            var p = new Vector3(-2, 0, 0); Walk(new CharacterMover(w, settings), ref p, new(1, 0, 0), 4.5f, 60);
            check(climbable ? p.X > 6 && MathF.Abs(p.Y - rise) < 1e-3f : p.X < 0.5f && p.Y < settings.StepHeight + 1e-3f,
                $"synthetic {deg} degree slope {(climbable ? "climbs" : "is refused")}", $"end=({p.X:F2},{p.Y:F2})");
        }
        // 6. thin walls at mount speed: zero-thickness and 2 cm box, 20 m/s at 30 Hz
        foreach (var thick in new[] { 0f, 0.02f })
        {
            var b = new Builder().Floor(-10, -10, 10, 10, 0);
            if (thick == 0) b.Quad(new(1, 0, -10), new(1, 3, -10), new(1, 3, 10), new(1, 0, 10));
            else b.Box(new(1, 0, -10), new(1 + thick, 3, 10));
            foreach (var dir in new[] { new Vector3(1, 0, 0), new Vector3(1, 0, 0.3f), new Vector3(-1, 0, 0) })
            {
                var start = dir.X > 0 ? new Vector3(0, 0, 0) : new Vector3(2.5f, 0, 0);
                var p = start; var crossed = false;
                Walk(new CharacterMover(b.World(), settings), ref p, dir, 20f, 30, r => crossed |= (r.Position.X > 1) != (start.X > 1));
                check(!crossed, $"synthetic no tunnelling through {(thick == 0 ? "zero-thickness" : "2 cm")} wall at 20 m/s dir=({dir.X},{dir.Z})", $"end=({p.X:F3},{p.Z:F2})");
            }
        }
        // 7. stacked floors (second storey over the first)
        {
            var w = new Builder().Floor(-10, -10, 10, 10, 0).Floor(-10, -10, 10, 10, 4).World();
            var m = new CharacterMover(w, settings);
            var lower = Vector3.Zero; var upper = new Vector3(0, 4, 0);
            Walk(m, ref lower, new(1, 0, 0.5f), 4.5f, 30); Walk(m, ref upper, new(1, 0, 0.5f), 4.5f, 30);
            var ok1 = w.TryGetGround(3, 3, 2.5f, -1, 0.6f, out var g1, out _); var ok2 = w.TryGetGround(3, 3, 4.5f, -1, 0.6f, out var g2, out _);
            check(lower.Y == 0 && upper.Y == 4 && ok1 && ok2 && g1 == 0 && g2 == 4, "synthetic stacked floors keep each level; ground query picks floor at or below", $"lower={lower.Y} upper={upper.Y}");
        }
        // 8. railing 0.5 m high, 0.1 m thick blocks (drops enabled); a deep 0.5 m platform is climbed
        {
            var w = new Builder().Floor(-10, -10, 10, 10, 0).Box(new(1, 0, -10), new(1.1f, 0.45f, 10)).World();
            var p = Vector3.Zero; Walk(new CharacterMover(w, settings), ref p, new(1, 0, 0), 4.5f, 60);
            check(p.X < 1, "synthetic 0.45 m railing (0.1 m thick) blocks walking (step-up depth rule)", $"end=({p.X:F2},{p.Y:F2})");
            var w2 = new Builder().Floor(-10, -10, 10, 10, 0).Box(new(1, 0, -10), new(4, 0.45f, 10)).World();
            p = Vector3.Zero; Walk(new CharacterMover(w2, settings), ref p, new(1, 0, 0), 4.5f, 20);
            check(p.X > 1.5f && MathF.Abs(p.Y - 0.45f) < 1e-3f, "synthetic 0.45 m deep platform is stepped onto", $"end=({p.X:F2},{p.Y:F2})");
        }
        // 9. low beam (headroom) blocks; high beam does not
        foreach (var (bottom, blocks) in new[] { (1.2f, true), (2.2f, false) })
        {
            var w = new Builder().Floor(-10, -10, 10, 10, 0).Box(new(2, bottom, -10), new(2.5f, bottom + 0.3f, 10)).World();
            var p = Vector3.Zero; Walk(new CharacterMover(w, settings), ref p, new(1, 0, 0), 4.5f, 40);
            check(blocks ? p.X < 2 : p.X > 4, $"synthetic beam at {bottom} m {(blocks ? "blocks" : "passes overhead")}", $"end=({p.X:F2})");
        }
        // 10. line of sight
        {
            var w = new Builder().Floor(-10, -10, 10, 10, 0).Quad(new(2, 0, -1), new(2, 3, -1), new(2, 3, 1), new(2, 0, 1)).World();
            check(!w.HasLineOfSight(new(0, 1, 0), new(5, 1, 0)) && w.HasLineOfSight(new(0, 1, 3), new(5, 1, 3)) && w.HasLineOfSight(new(0, 4, 0), new(5, 4, 0)),
                "synthetic line of sight blocked by wall, clear beside and above it", "");
        }
        // 12. continuous step-down (DescentSlope): 0.5 m and 1 m ledges with closed faces, walked off at 75 mm per tick
        foreach (var h in new[] { 0.5f, 1.0f })
        {
            CollisionWorld Ledge(float? railAt = null, float railTop = 0.45f)
            {
                var b = new Builder().Floor(-5, -5, 5, 5, h).Floor(5, -5, 15, 5, 0).Quad(new(5, 0, -5), new(5, h, -5), new(5, h, 5), new(5, 0, 5));
                if (railAt is { } x) b.Box(new(5 + x, 0, -5), new(5 + x + 0.1f, railTop, 5));
                return b.World();
            }
            var w = Ledge();
            var on = new CharacterMover(w, settings); var off = new CharacterMover(w, settings with { DescentSlope = 0 });
            float maxDown = 0, maxAcross = 0, offDown = 0; var air = 0; var p = new Vector3(4, h, 0); var q = p;
            var midAir = new List<Vector3>();
            for (var i = 0; i < 40; i++)
            {
                var r = on.Move(p, new Vector3(0.075f, 0, 0)); maxDown = MathF.Max(maxDown, p.Y - r.Position.Y); maxAcross = MathF.Max(maxAcross, r.Position.X - p.X); if (!r.Grounded) { air++; midAir.Add(r.Position); } p = r.Position;
                var r2 = off.Move(q, new Vector3(0.075f, 0, 0)); offDown = MathF.Max(offDown, q.Y - r2.Position.Y); q = r2.Position;
            }
            check(maxDown <= 0.161f && maxAcross <= 0.161f && p.Y == 0 && q.Y == 0 && MathF.Abs(p.X - q.X) <= settings.Radius,
                $"synthetic {h} m ledge: step-down is continuous (<= 0.16 m down and across per 75 mm tick) and lands within a radius of where the instant rule lands",
                $"rule: down {maxDown:F3} across {maxAcross:F3} airborne {air} end ({p.X:F3},{p.Y:F3}); instant: down {offDown:F3} end ({q.X:F3},{q.Y:F3})");
            // Stopping at any mid-air tick: Settle (0.15 m per call, as the server would call it each tick) lands on the
            // lower floor within the per-call limits and a bounded number of calls.
            {
                var worst = 0; var ok = midAir.Count > 0; float sDown = 0, sAcross = 0;
                foreach (var start in midAir)
                {
                    var s = start; var calls = -1;
                    for (var i = 0; i < 30 && calls < 0; i++)
                    {
                        var r = on.Settle(s, 0.15f);
                        sDown = MathF.Max(sDown, s.Y - r.Position.Y); sAcross = MathF.Max(sAcross, MathF.Abs(r.Position.X - s.X) + MathF.Abs(r.Position.Z - s.Z));
                        s = r.Position; if (r.Grounded && MathF.Abs(s.Y) < 1e-3f) calls = i + 1;
                    }
                    ok &= calls > 0; worst = Math.Max(worst, calls < 0 ? 99 : calls);
                }
                var bound = (int)MathF.Ceiling(h / 0.15f) + (int)MathF.Ceiling(settings.Radius / 0.075f) + 1;
                check(ok && worst <= bound && sDown <= 0.151f && sAcross <= 0.076f,
                    $"synthetic {h} m ledge: Settle from every mid-air tick lands within {bound} calls (<= 0.15 m down, <= 0.075 m across per call)",
                    $"{midAir.Count} starts, worst {worst} calls, max down {sDown:F3} across {sAcross:F3}");
            }
            // A 0.1 m thick rail 0.2-0.4 m past the edge, 0.45 m above the lower floor or 0.45 m above the upper one: the mid-air
            // feet never carry the body over a rail the instant rule stops at. (Measured 2026-12-05: the instant rule itself
            // crosses the 1.45 m rail 0.2-0.3 m past the 1 m ledge, a pre-existing gap of the down-push landing; not changed here.)
            foreach (var top in new[] { 0.45f, h + 0.45f })
            foreach (var at in new[] { 0.2f, 0.3f, 0.4f })
            {
                var wr = Ledge(at, top); var pr = new Vector3(4, h, 0); var qr = pr;
                var mr = new CharacterMover(wr, settings); var mo = new CharacterMover(wr, settings with { DescentSlope = 0 });
                for (var i = 0; i < 60; i++) { pr = mr.Move(pr, new Vector3(0.075f, 0, 0)).Position; qr = mo.Move(qr, new Vector3(0.075f, 0, 0)).Position; }
                var instantBlocks = qr.X < 5 + at;
                check(!instantBlocks || pr.X < 5 + at,
                    $"synthetic {h} m ledge with a rail (top {top:F2} m) {at} m past the edge: blocks whenever the instant rule blocks",
                    $"rule end ({pr.X:F3},{pr.Y:F3}) instant end ({qr.X:F3},{qr.Y:F3})");
            }
            // Walking parallel to the ledge with the body over the edge reaches the lower floor in bounded ticks.
            {
                var pp = new Vector3(5.2f, h, -3); var ticks = -1;
                for (var i = 0; i < 40 && ticks < 0; i++) { var r = on.Move(pp, new Vector3(0, 0, 0.075f)); pp = r.Position; if (r.Grounded && pp.Y == 0) ticks = i + 1; }
                check(ticks > 0 && ticks <= 20, $"synthetic {h} m ledge: walking along the face with the body over the edge lands within 20 ticks", $"ticks {ticks} end ({pp.X:F3},{pp.Y:F3},{pp.Z:F3})");
            }
            // Mid-air start (e.g. after a knockback): moving and settling both land; the drop is not reported again.
            {
                var mid = new Vector3(8, h * 0.8f, 0); var landedMove = -1; var landedSettle = -1; var reportedDrop = false; var pm = mid; var ps = mid;
                for (var i = 0; i < 20; i++)
                {
                    var r = on.Move(pm, new Vector3(0.075f, 0, 0)); reportedDrop |= r.Dropped; pm = r.Position; if (landedMove < 0 && r.Grounded && pm.Y == 0) landedMove = i + 1;
                    var s = on.Settle(ps, 0.15f); ps = s.Position; if (landedSettle < 0 && s.Grounded && ps.Y == 0) landedSettle = i + 1;
                }
                var expect = (int)MathF.Ceiling(h * 0.8f / 0.15f);
                check(landedMove > 0 && landedMove <= expect && landedSettle > 0 && landedSettle <= expect && !reportedDrop,
                    $"synthetic mid-air feet {h * 0.8f:F1} m up: Move and Settle land within {expect} ticks without reporting a drop", $"move {landedMove} settle {landedSettle} dropped {reportedDrop}");
            }
        }
        // 11. determinism + timing on a cluttered synthetic field
        {
            var b = new Builder().Floor(-50, -50, 50, 50, 0);
            var rng = new Random(7);
            for (var i = 0; i < 400; i++) { var c = new Vector3(rng.NextSingle() * 90 - 45, 0, rng.NextSingle() * 90 - 45); b.Box(c, c + new Vector3(0.5f + rng.NextSingle(), 1 + rng.NextSingle() * 2, 0.5f + rng.NextSingle())); }
            var w = b.World(); var m = new CharacterMover(w, settings);
            Vector3 Run()
            {
                var p = new Vector3(0.1f, 0, 0.1f); var r2 = new Random(11);
                for (var i = 0; i < 3000; i++) p = m.Move(p, new Vector3(r2.NextSingle() - 0.5f, 0, r2.NextSingle() - 0.5f) * 0.4f).Position;
                return p;
            }
            var a = Run(); var sw = Stopwatch.StartNew(); var c2 = Run(); sw.Stop();
            check(a == c2 && m.CanStandAt(a), "synthetic deterministic random walk among 400 boxes", $"end=({a.X:F4},{a.Z:F4}) {sw.Elapsed.TotalMicroseconds / 3000:F2} us/move");
            Summary["clutteredMoveMicroseconds"] = Math.Round(sw.Elapsed.TotalMicroseconds / 3000, 2);
        }
    }
}

/// <summary>Real-data cases on a baked pack, using the gate input written by check_collision.py.</summary>
static class RealData
{
    public static JsonObject Run(string inputPath, Action<bool, string, string> check, MoveSettings? settings = null)
    {
        var input = JsonNode.Parse(File.ReadAllText(inputPath))!.AsObject();
        var name = input["bgName"]!.GetValue<string>();
        var sw = Stopwatch.StartNew();
        var pack = CollisionPack.Load(input["pack"]!.GetValue<string>());
        var world = new CollisionWorld(pack);
        var mover = new CharacterMover(world, settings ?? new MoveSettings());
        var load = sw.Elapsed.TotalMilliseconds;
        var starts = GateReport.Points(input["starts"]!.AsArray());
        var graph = FastMode.Flood(mover, starts, out var startNodes, input); // reachability: raw edges (play-step validation is checked by SnagChecks)
        var report = new JsonObject { ["bg"] = name, ["triangles"] = pack.TriangleCount, ["loadAndIndexMs"] = Math.Round(load, 1), ["graphNodes"] = graph.NodeCount };
        // Scripted routes: path from the first usable spawn to each exit, walked at 30 Hz / 6 m/s with the real mover.
        var exits = input["exits"]!.AsArray();
        var reach = graph.Reachable(startNodes);
        var spawn = startNodes.FirstOrDefault(n => n >= 0, -1);
        long moves = 0; double moveMicros = 0; var routes = new JsonArray();
        foreach (var exitNode in exits)
        {
            var exit = exitNode!.AsObject();
            var goal = GateReport.NodesInExit(graph, exit, reach, 1f).FirstOrDefault(-1);
            var path = goal >= 0 ? graph.FindPath(spawn, goal) : null;
            // the graph is a union over all spawns; route from whichever spawn reaches the exit
            if (path == null && goal >= 0)
                foreach (var s in startNodes) { if (s >= 0 && (path = graph.FindPath(s, goal)) != null) break; }
            if (path == null) { check(false, $"{name} route to exit {exit["id"]}", "no path"); routes.Add(new JsonObject { ["exit"] = exit["id"]!.DeepClone(), ["ok"] = false }); continue; }
            var p = graph.NodePosition(path[0]); var ok = true; var walked = 0f; var stuck = "";
            foreach (var node in path.Skip(1))
            {
                var target = graph.NodePosition(node);
                for (var guard = 0; guard < 20 && Vector3.Distance(new(p.X, 0, p.Z), new(target.X, 0, target.Z)) > 0.01f; guard++)
                {
                    var d = target - p; d.Y = 0; var len = d.Length(); var stepLen = MathF.Min(len, 6f / 30f);
                    var t0 = Stopwatch.GetTimestamp();
                    var r = mover.Move(p, d / len * stepLen);
                    moveMicros += Stopwatch.GetElapsedTime(t0).TotalMicroseconds; moves++;
                    walked += Vector3.Distance(p, r.Position); p = r.Position;
                }
                if (Environment.GetEnvironmentVariable("FFXIV_WALK_TRACE") is { Length: > 0 } trace)
                    File.AppendAllText(trace, $"{exit["id"]!.GetValue<string>().Split('/').Last()} {p.X:F3} {p.Y:F3} {p.Z:F3}" + Environment.NewLine);
                if (Vector3.Distance(new(p.X, 0, p.Z), new(target.X, 0, target.Z)) > 0.05f)
                { ok = false; stuck = $", stopped at ({p.X:F2},{p.Y:F2},{p.Z:F2}) short of node ({target.X:F2},{target.Y:F2},{target.Z:F2})"; break; }
            }
            var inside = ok && GateReport.InsideExit(exit, p, 1f);
            check(inside, $"{name} scripted walk spawn -> exit {exit["territoryType"]} ({exit["id"]!.GetValue<string>().Split('/').Last()})", $"{path.Length} nodes, {walked:F0} m walked{stuck}");
            routes.Add(new JsonObject { ["exit"] = exit["id"]!.DeepClone(), ["territoryType"] = exit["territoryType"]!.DeepClone(), ["ok"] = inside, ["nodes"] = path.Length, ["metres"] = Math.Round(walked, 1) });
        }
        // mount-speed timing: 20 m/s at 60 Hz (0.333 m, 2 substeps) and 30 Hz (0.667 m, 4 substeps) from every graph node sample
        check(graph.NodeCount > 0, $"{name} walk graph floods from the PopRange starts", $"{graph.NodeCount} nodes");
        foreach (var hz in graph.NodeCount == 0 ? [] : new[] { 60, 30, 60, 30 }) // first pass warms up JIT and caches; the second pass is recorded
        {
            var stepM = 20f / hz; long n = 0; var t0m = Stopwatch.GetTimestamp(); var rngM = new Random(5);
            for (var i = 0; i < 20000; i++)
            {
                var node = rngM.Next(graph.NodeCount); var ang = rngM.NextSingle() * MathF.Tau;
                mover.Move(graph.NodePosition(node), new Vector3(MathF.Cos(ang), 0, MathF.Sin(ang)) * stepM); n++;
            }
            report[$"microsecondsPerMove20mps{hz}Hz"] = Math.Round(Stopwatch.GetElapsedTime(t0m).TotalMicroseconds / n, 2);
        }
        report["routes"] = routes;
        report["moveQueries"] = moves;
        report["microsecondsPerMove"] = moves > 0 ? Math.Round(moveMicros / moves, 2) : null;
        // NPC positions (Level Type 8) that have a floor are standable.
        var npcs = input["levelPoints"]!.AsArray().Where(x => x!["type"]!.GetValue<int>() == 8).ToList();
        if (npcs.Count > 0)
        {
            int withFloor = 0, standable = 0; double groundMicros = 0;
            foreach (var n in npcs)
            {
                var pt = GateReport.Vec(n!["position"]!.AsArray());
                var t0 = Stopwatch.GetTimestamp();
                var g = world.TryGetGround(pt.X, pt.Z, pt.Y + 0.1f, pt.Y - 0.1f, mover.Settings.MinStandNormalY, out var gy, out _);
                groundMicros += Stopwatch.GetElapsedTime(t0).TotalMicroseconds;
                if (!g) continue;
                withFloor++;
                if (mover.CanStandAt(new Vector3(pt.X, gy, pt.Z))) standable++;
            }
            check(standable >= withFloor * 0.9, $"{name} NPC positions with a floor are standable (>=90%)", $"{standable}/{withFloor} of {npcs.Count}");
            report["npcRows"] = npcs.Count; report["npcWithFloor"] = withFloor; report["npcStandable"] = standable;
            report["microsecondsPerGroundQuery"] = Math.Round(groundMicros / npcs.Count, 2);
        }
        // Known walls: tall vertical tile faces with standable floor in front; walking straight into them must not cross.
        var rng = new Random(3); int tested = 0, held = 0, failuresShown = 0; var losMicros = 0.0; var losCount = 0;
        for (var tries = 0; tries < 3000000 && tested < 300; tries++)
        {
            var t = rng.Next(pack.TriangleCount);
            if (pack.Sources[pack.SourceIndex[t]].Kind is not (CollisionSourceKind.Tile or CollisionSourceKind.MeshInstance) || MathF.Abs(world.NormalY(t)) > 0.15f || !world.IsSolid(t) || (pack.Materials[t] & 0x4000) == 0) continue;
            var o = t * 9;
            var a = new Vector3(pack.Vertices[o], pack.Vertices[o + 1], pack.Vertices[o + 2]);
            var b = new Vector3(pack.Vertices[o + 3], pack.Vertices[o + 4], pack.Vertices[o + 5]);
            var c = new Vector3(pack.Vertices[o + 6], pack.Vertices[o + 7], pack.Vertices[o + 8]);
            var centre = (a + b + c) / 3; var minY = MathF.Min(a.Y, MathF.Min(b.Y, c.Y)); var maxY = MathF.Max(a.Y, MathF.Max(b.Y, c.Y));
            if (maxY - minY < 3) continue;
            var span = MathF.Max(Vector3.Distance(new(a.X, 0, a.Z), new(b.X, 0, b.Z)), MathF.Max(Vector3.Distance(new(a.X, 0, a.Z), new(c.X, 0, c.Z)), Vector3.Distance(new(b.X, 0, b.Z), new(c.X, 0, c.Z))));
            if (span < 1.5f) continue; // narrow faces (pillar sides, door-frame edges) can be walked around
            var nrm = Vector3.Normalize(Vector3.Cross(b - a, c - a)); nrm.Y = 0; if (nrm.LengthSquared() < 0.5f) continue; nrm = Vector3.Normalize(nrm);
            foreach (var side in new[] { 1f, -1f })
            {
                var probe = centre + nrm * side * 1.2f;
                if (!world.TryGetGround(probe.X, probe.Z, minY + 0.6f, minY - 0.6f, mover.Settings.MinStandNormalY, out var fy, out _)) continue;
                var feet = new Vector3(probe.X, fy, probe.Z);
                if (feet.Y + 0.6f < minY || feet.Y + 1.8f > maxY || !mover.CanStandAt(feet)) continue;
                // the face must actually cover the body at this spot (a slanted wall triangle may only span the lintel above a doorway)
                var waist = feet + new Vector3(0, 1.0f, 0);
                if (!world.Raycast(waist, waist - nrm * side * 2.4f, out _, out var hitTri, 0) || hitTri != t) continue;
                // and the wall must be wider than the body: a sliver (door-frame edge) beside an opening is not a wall sample
                var tangent = Vector3.Normalize(Vector3.Cross(nrm, Vector3.UnitY)) * 0.6f;
                if (!world.Raycast(waist + tangent, waist + tangent - nrm * side * 2.4f, out _, out _, 0) ||
                    !world.Raycast(waist - tangent, waist - tangent - nrm * side * 2.4f, out _, out _, 0)) continue;
                tested++;
                var end = mover.Move(feet, -nrm * side * 2.4f).Position;
                var (before, after) = WallPlane.Sides(world, feet, end, nrm, side, centre);
                if (end.Y + 1.8f < minY) after = before; // fell off a ledge and passed below the face: not a crossing
                var t0 = Stopwatch.GetTimestamp();
                var los = world.HasLineOfSight(waist, waist - nrm * side * 2.4f);
                losMicros += Stopwatch.GetElapsedTime(t0).TotalMicroseconds; losCount++;
                if (after > 0 && before > 0 && !los) held++; // the wall must block walking and sight
                else if (failuresShown++ < 5) Console.WriteLine($"   wall fail: tri {t} {pack.Sources[pack.SourceIndex[t]].Label} feet=({feet.X:F2},{feet.Y:F2},{feet.Z:F2}) end=({end.X:F2},{end.Y:F2},{end.Z:F2}) crossed={after <= 0} sight={los} mat=0x{pack.Materials[t]:x}");
                break;
            }
        }
        check(tested >= 50 && held == tested, $"{name} tall wide walls (tile and instance faces) block walking and sight", $"{held}/{tested}");
        report["wallsTested"] = tested; report["wallsHeld"] = held;
        report["microsecondsPerLineOfSight"] = losCount > 0 ? Math.Round(losMicros / losCount, 2) : null;
        report["totalMs"] = Math.Round(sw.Elapsed.TotalMilliseconds);
        return report;
    }
}
