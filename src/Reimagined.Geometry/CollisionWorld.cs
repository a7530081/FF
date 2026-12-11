using System.Numerics;

namespace Reimagined.Geometry;

/// <summary>
/// Spatial index over a <see cref="CollisionPack"/>: a uniform XZ grid in CSR layout (cell -> triangle
/// indices, fixed order). All queries are allocation-free, deterministic and safe to call from several
/// threads at once (the world is immutable after construction).
/// </summary>
public sealed class CollisionWorld
{
    public CollisionPack Pack { get; }
    public MaterialPolicy Policy { get; }
    public float CellSize { get; }
    public float OriginX { get; }
    public float OriginZ { get; }
    public int CellsX { get; }
    public int CellsZ { get; }

    internal readonly float[] V;          // 9 per triangle
    internal readonly float[] N;          // unit normal, 3 per triangle
    internal readonly float[] MinY, MaxY;
    internal readonly bool[] Solid;       // collides under the policy
    internal readonly bool[] StandMaterial;
    private readonly int[] cellStart;
    private readonly int[] cellTris;

    public CollisionWorld(CollisionPack pack, MaterialPolicy? policy = null, float cellSize = 2f)
    {
        if (!(cellSize > 0)) throw new ArgumentOutOfRangeException(nameof(cellSize));
        Pack = pack; Policy = policy ?? MaterialPolicy.Default; CellSize = cellSize;
        var n = pack.TriangleCount;
        V = pack.Vertices; N = new float[n * 3]; MinY = new float[n]; MaxY = new float[n];
        Solid = new bool[n]; StandMaterial = new bool[n];
        OriginX = MathF.Floor(pack.BoundsMin.X / cellSize) * cellSize - cellSize;
        OriginZ = MathF.Floor(pack.BoundsMin.Z / cellSize) * cellSize - cellSize;
        CellsX = Math.Max(1, (int)MathF.Ceiling((pack.BoundsMax.X - OriginX) / cellSize) + 2);
        CellsZ = Math.Max(1, (int)MathF.Ceiling((pack.BoundsMax.Z - OriginZ) / cellSize) + 2);
        var counts = new int[CellsX * CellsZ + 1];
        for (var t = 0; t < n; t++)
        {
            var o = t * 9;
            var a = new Vector3(V[o], V[o + 1], V[o + 2]);
            var e1 = new Vector3(V[o + 3], V[o + 4], V[o + 5]) - a;
            var e2 = new Vector3(V[o + 6], V[o + 7], V[o + 8]) - a;
            var nn = Vector3.Cross(e1, e2);
            var len = nn.Length();
            nn = len > 1e-12f ? nn / len : Vector3.Zero;
            N[t * 3] = nn.X; N[t * 3 + 1] = nn.Y; N[t * 3 + 2] = nn.Z;
            MinY[t] = MathF.Min(V[o + 1], MathF.Min(V[o + 4], V[o + 7]));
            MaxY[t] = MathF.Max(V[o + 1], MathF.Max(V[o + 4], V[o + 7]));
            Solid[t] = len > 1e-12f && Policy.Collides(pack.Materials[t]);
            StandMaterial[t] = Policy.MayStand(pack.Materials[t]);
            if (!Solid[t]) continue;
            TriangleCells(t, out var x0, out var z0, out var x1, out var z1);
            for (var z = z0; z <= z1; z++) for (var x = x0; x <= x1; x++) counts[z * CellsX + x]++;
        }
        cellStart = new int[CellsX * CellsZ + 1];
        for (var i = 0; i < CellsX * CellsZ; i++) cellStart[i + 1] = cellStart[i] + counts[i];
        cellTris = new int[cellStart[^1]];
        var fill = new int[CellsX * CellsZ];
        for (var t = 0; t < n; t++)
        {
            if (!Solid[t]) continue;
            TriangleCells(t, out var x0, out var z0, out var x1, out var z1);
            for (var z = z0; z <= z1; z++) for (var x = x0; x <= x1; x++)
            {
                var c = z * CellsX + x;
                cellTris[cellStart[c] + fill[c]++] = t;
            }
        }
    }

    public int TriangleCount => Pack.TriangleCount;
    public float NormalY(int triangle) => N[triangle * 3 + 1];
    public bool IsSolid(int triangle) => Solid[triangle];

    private void TriangleCells(int t, out int x0, out int z0, out int x1, out int z1)
    {
        var o = t * 9;
        var minX = MathF.Min(V[o], MathF.Min(V[o + 3], V[o + 6]));
        var maxX = MathF.Max(V[o], MathF.Max(V[o + 3], V[o + 6]));
        var minZ = MathF.Min(V[o + 2], MathF.Min(V[o + 5], V[o + 8]));
        var maxZ = MathF.Max(V[o + 2], MathF.Max(V[o + 5], V[o + 8]));
        CellRange(minX, minZ, maxX, maxZ, out x0, out z0, out x1, out z1);
    }

    public void CellRange(float minX, float minZ, float maxX, float maxZ, out int x0, out int z0, out int x1, out int z1)
    {
        x0 = Math.Clamp((int)MathF.Floor((minX - OriginX) / CellSize), 0, CellsX - 1);
        x1 = Math.Clamp((int)MathF.Floor((maxX - OriginX) / CellSize), 0, CellsX - 1);
        z0 = Math.Clamp((int)MathF.Floor((minZ - OriginZ) / CellSize), 0, CellsZ - 1);
        z1 = Math.Clamp((int)MathF.Floor((maxZ - OriginZ) / CellSize), 0, CellsZ - 1);
    }

    public ReadOnlySpan<int> CellTriangles(int cx, int cz)
    {
        var c = cz * CellsX + cx;
        return new ReadOnlySpan<int>(cellTris, cellStart[c], cellStart[c + 1] - cellStart[c]);
    }

    public bool InsideGrid(float x, float z) =>
        x >= OriginX && z >= OriginZ && x < OriginX + CellsX * CellSize && z < OriginZ + CellsZ * CellSize;

    /// <summary>Height of a triangle's plane above (x,z) if (x,z) lies inside its XZ projection.</summary>
    public bool HeightAt(int t, float x, float z, out float y)
    {
        var o = t * 9;
        float ax = V[o], ay = V[o + 1], az = V[o + 2];
        float ux = V[o + 3] - ax, uy = V[o + 4] - ay, uz = V[o + 5] - az;
        float vx = V[o + 6] - ax, vy = V[o + 7] - ay, vz = V[o + 8] - az;
        var den = ux * vz - uz * vx;
        y = 0;
        if (MathF.Abs(den) < 1e-9f) return false;
        float ox = x - ax, oz = z - az;
        var p = (ox * vz - oz * vx) / den;
        var q = (ux * oz - uz * ox) / den;
        const float eps = 1e-5f;
        if (p < -eps || q < -eps || p + q > 1 + eps) return false;
        y = ay + p * uy + q * vy;
        return true;
    }

    /// <summary>
    /// Multi-level ground query: the highest standable surface at (x,z) whose height lies in
    /// [yBottom, yTop]. Standable = solid, material allows standing, face normal Y >= minNormalY.
    /// </summary>
    public bool TryGetGround(float x, float z, float yTop, float yBottom, float minNormalY, out float groundY, out int triangle)
    {
        groundY = float.NegativeInfinity; triangle = -1;
        if (!InsideGrid(x, z)) return false;
        var cx = (int)MathF.Floor((x - OriginX) / CellSize);
        var cz = (int)MathF.Floor((z - OriginZ) / CellSize);
        foreach (var t in CellTriangles(cx, cz))
        {
            if (N[t * 3 + 1] < minNormalY || !StandMaterial[t] || MinY[t] > yTop || MaxY[t] < yBottom) continue;
            if (!HeightAt(t, x, z, out var h) || h > yTop || h < yBottom) continue;
            if (h > groundY || (h == groundY && t < triangle)) { groundY = h; triangle = t; }
        }
        return triangle >= 0;
    }

    /// <summary>Any solid surface (standable or not) whose height at (x,z) lies within tolerance of y.</summary>
    public bool TryGetNearestSurface(float x, float y, float z, float tolerance, out float surfaceY, out int triangle)
    {
        surfaceY = 0; triangle = -1;
        if (!InsideGrid(x, z)) return false;
        var cx = (int)MathF.Floor((x - OriginX) / CellSize);
        var cz = (int)MathF.Floor((z - OriginZ) / CellSize);
        var best = float.PositiveInfinity;
        foreach (var t in CellTriangles(cx, cz))
        {
            if (MinY[t] > y + tolerance || MaxY[t] < y - tolerance) continue;
            if (!HeightAt(t, x, z, out var h)) continue;
            var d = MathF.Abs(h - y);
            if (d <= tolerance && (d < best || (d == best && t < triangle))) { best = d; surfaceY = h; triangle = t; }
        }
        return triangle >= 0;
    }

    /// <summary>First solid triangle hit by the segment a->b (Moller-Trumbore, both faces), cells walked in order.</summary>
    public bool Raycast(Vector3 a, Vector3 b, out float fraction, out int triangle, ulong requireAnyMaterial = 0)
    {
        fraction = 1; triangle = -1;
        var d = b - a;
        // walk grid cells along the XZ projection (Amanatides-Woo)
        var x = (a.X - OriginX) / CellSize; var z = (a.Z - OriginZ) / CellSize;
        var ex = (b.X - OriginX) / CellSize; var ez = (b.Z - OriginZ) / CellSize;
        int cx = (int)MathF.Floor(x), cz = (int)MathF.Floor(z), tx = (int)MathF.Floor(ex), tz = (int)MathF.Floor(ez);
        var dx = ex - x; var dz = ez - z;
        int sx = dx > 0 ? 1 : -1, sz = dz > 0 ? 1 : -1;
        var tDeltaX = dx != 0 ? MathF.Abs(1 / dx) : float.PositiveInfinity;
        var tDeltaZ = dz != 0 ? MathF.Abs(1 / dz) : float.PositiveInfinity;
        var tMaxX = dx != 0 ? ((sx > 0 ? cx + 1 - x : x - cx) * tDeltaX) : float.PositiveInfinity;
        var tMaxZ = dz != 0 ? ((sz > 0 ? cz + 1 - z : z - cz) * tDeltaZ) : float.PositiveInfinity;
        var best = float.PositiveInfinity; var bestTri = -1;
        var guard = Math.Abs(tx - cx) + Math.Abs(tz - cz) + 2;
        float tCellStart = 0;
        while (guard-- > 0)
        {
            if (cx >= 0 && cz >= 0 && cx < CellsX && cz < CellsZ)
            {
                foreach (var t in CellTriangles(cx, cz))
                    if ((requireAnyMaterial == 0 || (Pack.Materials[t] & requireAnyMaterial) != 0) && SegmentTriangle(a, d, t, out var f) && (f < best || (f == best && t < bestTri))) { best = f; bestTri = t; }
            }
            var tCellEnd = MathF.Min(MathF.Min(tMaxX, tMaxZ), 1f);
            if (bestTri >= 0 && best <= tCellEnd + 1e-6f) break; // hit lies inside cells already visited
            if (cx == tx && cz == tz) break;
            if (tMaxX < tMaxZ) { tCellStart = tMaxX; tMaxX += tDeltaX; cx += sx; }
            else { tCellStart = tMaxZ; tMaxZ += tDeltaZ; cz += sz; }
            if (tCellStart > 1) break;
        }
        if (bestTri < 0) return false;
        fraction = best; triangle = bestTri;
        return true;
    }

    /// <summary>Line of sight: blocked only by faces carrying a bit of <see cref="MaterialPolicy.SightRequireAnyMask"/> (0x4000 by default).</summary>
    public bool HasLineOfSight(Vector3 from, Vector3 to) => !Raycast(from, to, out _, out _, Policy.SightRequireAnyMask);

    private bool SegmentTriangle(Vector3 origin, Vector3 dir, int t, out float f)
    {
        f = 0;
        var o = t * 9;
        var v0 = new Vector3(V[o], V[o + 1], V[o + 2]);
        var e1 = new Vector3(V[o + 3], V[o + 4], V[o + 5]) - v0;
        var e2 = new Vector3(V[o + 6], V[o + 7], V[o + 8]) - v0;
        var p = Vector3.Cross(dir, e2);
        var det = Vector3.Dot(e1, p);
        if (MathF.Abs(det) < 1e-12f) return false;
        var inv = 1 / det;
        var s = origin - v0;
        var u = Vector3.Dot(s, p) * inv;
        if (u < 0 || u > 1) return false;
        var q = Vector3.Cross(s, e1);
        var v = Vector3.Dot(dir, q) * inv;
        if (v < 0 || u + v > 1) return false;
        f = Vector3.Dot(e2, q) * inv;
        return f >= 0 && f <= 1;
    }
}
