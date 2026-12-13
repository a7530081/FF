using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Geometry;

/// <summary>Synthetic checks of FastMode / WallPlane (new file; hooked after Synthetic.Run, see HOOKS.md hook 3).</summary>
static class FastModeChecks
{
    public static void Run(Action<bool, string, string> check)
    {
        // WallPlane.Sides on a vertical face (z=0, 10 m x 5 m) equals the centre-plane distance; on a face leaning 8 degrees
        // away at the top, sampled 5 m below the centre, waist-height distance of a body 0.4 m from the face at its feet is 0.4 + lean (centre plane: 1.10 = 0.56 too far).
        foreach (var lean in new[] { 0f, MathF.Tan(8f * MathF.PI / 180f) })
        {
            // quad x 0..20, y 0..20, z = y * lean (face tilts toward +z going up); stand side z < face
            var bld = new List<float>(); var mat = new List<ulong>();
            void Tri(Vector3 p0, Vector3 p1, Vector3 p2) { foreach (var q in new[] { p0, p1, p2 }) { bld.Add(q.X); bld.Add(q.Y); bld.Add(q.Z); } mat.Add(0x7004); }
            Vector3 V(float x, float y) => new(x, y, y * lean);
            Tri(V(0, 0), V(0, 20), V(20, 20)); Tri(V(0, 0), V(20, 20), V(20, 0));
            var w = new CollisionWorld(new CollisionPack(bld.ToArray(), mat.ToArray(), new uint[mat.Count], [new CollisionSource(CollisionSourceKind.Tile, "synthetic")]));
            var centre = V(10, 10); var feet = new Vector3(10, 5, 5 * lean - 0.4f);
            var (before, after) = WallPlane.Sides(w, feet, feet + new Vector3(0, 0, 0.3f), new Vector3(0, 0, 1), -1f, centre);
            // nrm = +z, side = -1: the standing side is -z and the probe goes along +z
            check(MathF.Abs(before - (0.4f + lean)) < 0.02f && MathF.Abs(after - (0.1f + lean)) < 0.02f, $"wall sample distances are measured from the face at the probe (lean {lean:F2})", $"before {before:F3} after {after:F3}; centre-plane before {Vector3.Dot(feet - centre, new Vector3(0, 0, 1)) * -1f:F3}");
        }
        var starts = new List<Vector3> { new(0, 0, 0), new(500, 0, 0), new(0, 0, 900) };
        JsonObject Exit(float x, float z) => new() { ["matrix"] = new JsonArray(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, 0, z, 1) };
        var (sel, r) = FastMode.Select(starts, new JsonArray(Exit(30, 40), Exit(520, 10)));
        check(sel.Count == 3 && sel.Contains(starts[0]) && sel.Contains(starts[1]) && sel.Contains(starts[2]) && MathF.Abs(r - 90f) < 1e-3f, "fast flood phase 2 picks the three nearest starts per exit and nearest-start distance + margin as radius", $"{sel.Count} starts, radius {r:F1}");
        var (_, rmin) = FastMode.Select(starts, new JsonArray(Exit(3, 4)));
        check(rmin == 60f, "fast flood radius never below 60 m", $"{rmin}");
    }
}
