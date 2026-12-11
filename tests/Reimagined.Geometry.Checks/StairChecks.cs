using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Geometry;

/// <summary>
/// Continuous step-down (MoveSettings.DescentSlope, 2026-12-05). Straight per-tick descents on the real w1t1 (130) pack and
/// synthetic ledges, measured with the rule on and off. Continuity bound per tick: descent &lt;= DescentSlope × step + 1 cm
/// (2 × 0.075 = 0.15 m at the on-foot run step; steeper than any standable ramp, tan 50 = 1.19, and than a ballistic fall
/// at 4.5 m/s for the first 4 m), horizontal advance &lt;= 2 × step + 1 cm (the request plus at most one step of push away
/// from the ledge face), and no tick without progress. Engineering check only, not rendered-client evidence.
/// </summary>
static class StairChecks
{
    public sealed record Walk(string Name, Vector3 Start, Vector2 Dir, int Ticks);

    public static IEnumerable<Walk> W1t1Walks() =>
    [
        // The landing below the route station: the 5.0 platform's 1 m face (t62168/t62170), walked off as the client run did.
        new("w1t1 stair landing 1 m face", new(-48.2f, 5.0f, -144.6f), new(0.04f, 1f), 40),
        // The ramp (stair collision) beside it: must be unchanged by the rule.
        new("w1t1 stair ramp", new(-47f, 5.0f, -146f), new(-1f, 0f), 80),
        // Stepped flight of 0.3/0.45 m drops near (-166.6, 15 -> 14).
        new("w1t1 stepped flight", new(-166.755f, 14.70f, 53.33f), new(0f, -1f), 60),
        // Box top 0.49 m above the street beside the first PopRange.
        new("w1t1 0.49 m box edge", new(-15.75f, 10.49f, -68.0f), new(1f, 0f), 40),
    ];

    public static readonly float[] Steps = [0.075f, 0.05f, 0.02f, 0.1f, 0.125f];

    public sealed record Trace(float MaxDescent, float MaxRise, float MaxDxz, int StallTicks, int HoldThenDrop, int AirborneTicks, Vector3 End, List<float> Ys, List<Vector3> MidAir);

    public static Trace Run(CharacterMover mover, Vector3 start, Vector2 dir, float step, int ticks)
    {
        dir = Vector2.Normalize(dir);
        if (mover.TrySnapToGround(start + new Vector3(0, 0.05f, 0), out var snapped)) start = snapped;
        var p = start; float maxDown = 0, maxUp = 0, maxDxz = 0; int stall = 0, hold = 0, air = 0; var prevDy = 1f; var ys = new List<float> { p.Y }; var midAir = new List<Vector3>();
        var limit = mover.Settings.DescentSlope > 0 ? mover.Settings.DescentSlope * step + 0.01f : 2 * step + 0.01f;
        for (var i = 0; i < ticks; i++)
        {
            var r = mover.Move(p, new Vector3(dir.X * step, 0, dir.Y * step));
            var dy = r.Position.Y - p.Y; var dxz = new Vector2(r.Position.X - p.X, r.Position.Z - p.Z).Length();
            maxDown = MathF.Max(maxDown, -dy); maxUp = MathF.Max(maxUp, dy); maxDxz = MathF.Max(maxDxz, dxz);
            if (dxz < 0.1f * step) stall++;
            if (MathF.Abs(prevDy) < 0.005f && -dy > limit) hold++;
            if (!r.Grounded) { air++; midAir.Add(r.Position); }
            prevDy = dy; p = r.Position; ys.Add(p.Y);
        }
        return new(maxDown, maxUp, maxDxz, stall, hold, air, p, ys, midAir);
    }

    private static JsonObject Json(Trace t) => new()
    {
        ["maxDescentPerTick"] = Math.Round(t.MaxDescent, 3), ["maxRisePerTick"] = Math.Round(t.MaxRise, 3), ["maxHorizontalPerTick"] = Math.Round(t.MaxDxz, 3),
        ["stallTicks"] = t.StallTicks, ["holdThenDropTicks"] = t.HoldThenDrop, ["airborneTicks"] = t.AirborneTicks,
        ["end"] = new JsonArray(Math.Round(t.End.X, 3), Math.Round(t.End.Y, 3), Math.Round(t.End.Z, 3)),
    };

    /// <summary>Real-pack walks and the all-edges sweep on w1t1; null when the pack is not baked.</summary>
    public static JsonObject? RunW1t1(string root, Action<bool, string, string> check, bool glide = true)
    {
        var input = Path.Combine(root, "state/conversion-cache/territories/w1t1/collision/gate-input.json");
        if (!File.Exists(input)) return null;
        var json = JsonNode.Parse(File.ReadAllText(input))!.AsObject();
        var world = new CollisionWorld(CollisionPack.Load(json["pack"]!.GetValue<string>()));
        var on = new CharacterMover(world, new MoveSettings { DescentSlope = glide ? new MoveSettings().DescentSlope : 0 });
        var off = new CharacterMover(world, new MoveSettings { DescentSlope = 0 });
        var report = new JsonObject { ["rule"] = glide ? "DescentSlope " + on.Settings.DescentSlope : "off (instant step-down)" };
        var walks = new JsonArray();
        foreach (var w in W1t1Walks())
        foreach (var step in Steps)
        {
            var a = Run(on, w.Start, w.Dir, step, (int)MathF.Ceiling(w.Ticks * 0.075f / step));
            var b = Run(off, w.Start, w.Dir, step, (int)MathF.Ceiling(w.Ticks * 0.075f / step));
            var bound = new MoveSettings().DescentSlope * step + 0.01f;
            walks.Add(new JsonObject { ["walk"] = w.Name, ["stepM"] = step, ["rule"] = Json(a), ["off"] = Json(b) });
            if (!glide) continue;
            var label = $"{w.Name} at {step * 1000:F0} mm/tick";
            if (w.Name.Contains("ramp"))
            {
                check(a.Ys.SequenceEqual(b.Ys), $"{label}: ramp descent identical with the rule on and off", $"maxDescent {a.MaxDescent:F3} m/tick");
                continue;
            }
            check(a.MaxDescent <= bound && a.MaxDxz <= 2 * step + 0.01f && a.StallTicks == 0 && MathF.Abs(a.End.Y - b.End.Y) < 0.02f,
                $"{label}: continuous descent (<= {bound:F3} m down, <= {2 * step + 0.01f:F3} m across per tick, no stall, same floor)",
                $"rule: down {a.MaxDescent:F3} across {a.MaxDxz:F3} stall {a.StallTicks} air {a.AirborneTicks} endY {a.End.Y:F3}; off: down {b.MaxDescent:F3} across {b.MaxDxz:F3} hold-then-drop {b.HoldThenDrop} endY {b.End.Y:F3}");
            if (MathF.Abs(step - 0.075f) > 1e-4f || a.MidAir.Count == 0) continue;
            // Input stops at any mid-air tick: Settle at the on-foot share (0.15 m per tick) lands on the same floor.
            int worst = 0; var settled = true; float sDown = 0, sAcross = 0;
            foreach (var s0 in a.MidAir)
            {
                var s = s0; var calls = -1;
                for (var i = 0; i < 30 && calls < 0; i++)
                {
                    var r = on.Settle(s, 0.15f);
                    sDown = MathF.Max(sDown, s.Y - r.Position.Y); sAcross = MathF.Max(sAcross, new Vector2(r.Position.X - s.X, r.Position.Z - s.Z).Length());
                    s = r.Position; if (r.Grounded) calls = i + 1;
                }
                settled &= calls > 0 && s.Y < s0.Y; worst = Math.Max(worst, calls < 0 ? 99 : calls);
            }
            check(settled && worst <= 20 && sDown <= 0.151f && sAcross <= 0.076f, $"{w.Name}: Settle from every mid-air tick lands on the floor below (<= 20 calls, <= 0.15 m down, <= 0.075 m across per call)",
                $"{a.MidAir.Count} starts, worst {worst} calls, max down {sDown:F3} across {sAcross:F3}");
        }
        report["walks"] = walks;
        // Every descending raw walk-graph edge (strict flood), walked node to node at 75 mm per tick, with each rule.
        var starts = GateReport.Points(json["starts"]!.AsArray());
        var graph = PcbDerivedWalkGraph.Flood(on, starts, out _, validateSteps: []);
        var edges = new JsonObject();
        foreach (var (label, mover) in new[] { ("rule", on), ("off", off) })
        {
            int descending = 0, jumps = 0, holdDrop = 0, stalls = 0, deep = 0; float worst = 0; var worstAt = "";
            for (var n = 0; n < graph.NodeCount; n++)
            {
                var a = graph.NodePosition(n);
                foreach (var m in graph.Successors(n))
                {
                    var b = graph.NodePosition(m);
                    if (b.Y - a.Y > -0.02f) continue;
                    descending++;
                    if (a.Y - b.Y > mover.Settings.DescentMaxDrop) { deep++; continue; }
                    var p = a; var prevDy = 1f; float mx = 0; var stalled = false; var hd = false;
                    for (var i = 0; i < 40; i++)
                    {
                        var rest = new Vector2(b.X - p.X, b.Z - p.Z); var rl = rest.Length();
                        if (rl < 0.005f) break;
                        var s = MathF.Min(0.075f, rl);
                        var r = mover.Move(p, new Vector3(rest.X / rl * s, 0, rest.Y / rl * s));
                        var dy = r.Position.Y - p.Y;
                        if (MathF.Abs(r.Position.X - p.X) + MathF.Abs(r.Position.Z - p.Z) < 1e-5f) { stalled = true; break; }
                        if (MathF.Abs(prevDy) < 0.005f && -dy > 0.16f) hd = true;
                        mx = MathF.Max(mx, -dy); prevDy = dy; p = r.Position;
                    }
                    if (mx > 0.16f) jumps++;
                    if (hd) holdDrop++;
                    if (stalled) stalls++;
                    if (mx > worst) { worst = mx; worstAt = $"({a.X:F2},{a.Y:F2},{a.Z:F2})->({b.X:F2},{b.Y:F2},{b.Z:F2})"; }
                }
            }
            edges[label] = new JsonObject { ["descendingEdges"] = descending, ["deeperThanDescentMaxDrop"] = deep, ["edgesWithTickDescentOver0.16m"] = jumps, ["holdThenDrop"] = holdDrop, ["stalled"] = stalls, ["worstTickDescent"] = Math.Round(worst, 3), ["worstEdge"] = worstAt };
        }
        report["graphEdges75mm"] = edges;
        if (glide)
        {
            var r = edges["rule"]!.AsObject(); var o = edges["off"]!.AsObject();
            var rj = r["edgesWithTickDescentOver0.16m"]!.GetValue<int>(); var oj = o["edgesWithTickDescentOver0.16m"]!.GetValue<int>();
            var rs = r["stalled"]!.GetValue<int>(); var os = o["stalled"]!.GetValue<int>();
            // Residual: drops the instant landing rule refuses keep the old instant behaviour (allowed up to 2 % of the old count).
            check(rj <= Math.Ceiling(oj * 0.02) && rs <= os, "w1t1 descending walk-graph edges at 75 mm/tick: no tick descends more than 0.16 m (residual <= 2 % of the instant rule), no new stalls",
                $"rule {rj} edges / {rs} stalled, off {oj} / {os} of {r["descendingEdges"]} descending (deeper than {on.Settings.DescentMaxDrop} m skipped: {r["deeperThanDescentMaxDrop"]}); worst {r["worstTickDescent"]} at {r["worstEdge"]}");
        }
        return report;
    }
}
