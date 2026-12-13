using System.Numerics;

namespace Reimagined.Geometry;

/// <summary>
/// Walk graph DERIVED FROM PCB collision (not an original navmesh): nodes are standable 0.5 m cells
/// (one per floor level), edges are moves that <see cref="CharacterMover"/> accepts between neighbouring
/// cell centres, so AI pathing and the reachability gate use exactly the player movement rule.
/// Edges are directed (dropping off a ledge is one-way).
/// </summary>
public sealed class PcbDerivedWalkGraph
{
    public const string Provenance = "derived from PCB collision by flood fill under CharacterMover; not an original navmesh";
    public float CellSize { get; }
    public float OriginX { get; }
    public float OriginZ { get; }
    public int NodeCount => nodeY.Length;
    public bool Truncated { get; }
    private readonly int[] nodeCx, nodeCz;
    private readonly float[] nodeY;
    private readonly int[] edgeStart, edgeTarget;
    private readonly Dictionary<long, int[]> byCell;   // build-time lookup, read-only afterwards

    private static readonly (int dx, int dz)[] Neighbours =
        [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)];

    private PcbDerivedWalkGraph(float cell, float ox, float oz, List<int> cx, List<int> cz, List<float> y, List<List<int>> edges, bool truncated)
    {
        CellSize = cell; OriginX = ox; OriginZ = oz; Truncated = truncated;
        nodeCx = cx.ToArray(); nodeCz = cz.ToArray(); nodeY = y.ToArray();
        edgeStart = new int[nodeY.Length + 1];
        for (var i = 0; i < nodeY.Length; i++) edgeStart[i + 1] = edgeStart[i] + edges[i].Count;
        edgeTarget = new int[edgeStart[^1]];
        for (var i = 0; i < nodeY.Length; i++) edges[i].CopyTo(edgeTarget, edgeStart[i]);
        byCell = new Dictionary<long, int[]>();
        var tmp = new Dictionary<long, List<int>>();
        for (var i = 0; i < nodeY.Length; i++)
        {
            var k = Key(nodeCx[i], nodeCz[i]);
            if (!tmp.TryGetValue(k, out var l)) tmp[k] = l = new List<int>();
            l.Add(i);
        }
        foreach (var (k, l) in tmp) byCell[k] = l.ToArray();
    }

    private static long Key(int cx, int cz) => ((long)cx << 32) ^ (uint)cz;

    public Vector3 NodePosition(int node) =>
        new(OriginX + (nodeCx[node] + 0.5f) * CellSize, nodeY[node], OriginZ + (nodeCz[node] + 0.5f) * CellSize);

    public ReadOnlySpan<int> Successors(int node) => new(edgeTarget, edgeStart[node], edgeStart[node + 1] - edgeStart[node]);

    /// <summary>Standable-cell query: node in the cell containing (x,z) whose floor is nearest to y within maxDy.</summary>
    public int FindNode(Vector3 p, float maxDy = 1f)
    {
        var cx = (int)MathF.Floor((p.X - OriginX) / CellSize); var cz = (int)MathF.Floor((p.Z - OriginZ) / CellSize);
        if (!byCell.TryGetValue(Key(cx, cz), out var nodes)) return -1;
        var best = -1; var bestD = maxDy;
        foreach (var n in nodes)
        {
            var d = MathF.Abs(nodeY[n] - p.Y);
            if (d <= bestD) { best = n; bestD = d; }
        }
        return best;
    }

    public bool IsStandable(Vector3 p, float maxDy = 1f) => FindNode(p, maxDy) >= 0;

    /// <summary>Nodes reachable from the given start nodes (BFS over directed edges).</summary>
    public bool[] Reachable(ReadOnlySpan<int> starts)
    {
        var seen = new bool[NodeCount];
        var queue = new int[NodeCount]; int head = 0, tail = 0;
        foreach (var s in starts) if (s >= 0 && !seen[s]) { seen[s] = true; queue[tail++] = s; }
        while (head < tail)
        {
            var n = queue[head++];
            foreach (var m in Successors(n)) if (!seen[m]) { seen[m] = true; queue[tail++] = m; }
        }
        return seen;
    }

    /// <summary>A* path between nodes (octile heuristic, deterministic tie-break). Returns null when unreachable.</summary>
    public int[]? FindPath(int from, int to)
    {
        if (from < 0 || to < 0) return null;
        var g = new float[NodeCount]; Array.Fill(g, float.PositiveInfinity);
        var parent = new int[NodeCount]; Array.Fill(parent, -1);
        var open = new PriorityQueue<int, (float, int)>();
        var goal = NodePosition(to);
        g[from] = 0; open.Enqueue(from, (Vector3.Distance(NodePosition(from), goal), from));
        while (open.TryDequeue(out var n, out var pr))
        {
            if (n == to) break;
            if (pr.Item1 - Vector3.Distance(NodePosition(n), goal) > g[n] + 1e-3f) continue; // stale entry
            var pn = NodePosition(n);
            foreach (var m in Successors(n))
            {
                var c = g[n] + Vector3.Distance(pn, NodePosition(m));
                if (c >= g[m]) continue;
                g[m] = c; parent[m] = n;
                open.Enqueue(m, (c + Vector3.Distance(NodePosition(m), goal), m));
            }
        }
        if (parent[to] < 0 && from != to) return null;
        var path = new List<int>();
        for (var n = to; n >= 0; n = parent[n]) { path.Add(n); if (n == from) break; }
        path.Reverse();
        return path.ToArray();
    }

    /// <summary>
    /// A* like <see cref="FindPath(int,int)"/> but with caller-owned scratch buffers (no per-query allocation once
    /// warm) and a bound on expanded nodes. Writes the node path (from..to) into <paramref name="path"/> and returns
    /// false when unreachable or the bound is hit. Same costs, heuristic and tie-break, so results are deterministic.
    /// </summary>
    public bool TryFindPath(int from, int to, PathScratch scratch, List<int> path, int maxExpanded = 40_000)
    {
        path.Clear();
        if (from < 0 || to < 0 || from >= NodeCount || to >= NodeCount) return false;
        if (from == to) { path.Add(from); return true; }
        scratch.Begin(NodeCount);
        var open = scratch.Open;
        var goal = NodePosition(to);
        scratch.Set(from, 0, -1);
        open.Enqueue(from, (Vector3.Distance(NodePosition(from), goal), from));
        var expanded = 0;
        var found = false;
        while (open.TryDequeue(out var n, out var pr))
        {
            if (n == to) { found = true; break; }
            var gn = scratch.G(n);
            var pn = NodePosition(n);
            if (pr.Item1 - Vector3.Distance(pn, goal) > gn + 1e-3f) continue; // stale entry
            if (++expanded > maxExpanded) break;
            foreach (var m in Successors(n))
            {
                var pm = NodePosition(m);
                var c = gn + Vector3.Distance(pn, pm);
                if (c >= scratch.G(m)) continue;
                scratch.Set(m, c, n);
                open.Enqueue(m, (c + Vector3.Distance(pm, goal), m));
            }
        }
        open.Clear();
        if (!found) return false;
        for (var n = to; n >= 0; n = scratch.Parent(n)) { path.Add(n); if (n == from) break; }
        path.Reverse();
        return path.Count > 0 && path[0] == from;
    }

    /// <summary>Reusable A* buffers. Not thread-safe: use one per simulation thread or world.</summary>
    public sealed class PathScratch
    {
        private float[] g = [];
        private int[] parent = [];
        private int[] stamp = [];
        private int generation;
        internal PriorityQueue<int, (float, int)> Open { get; } = new();
        internal void Begin(int count)
        {
            if (stamp.Length < count) { g = new float[count]; parent = new int[count]; stamp = new int[count]; generation = 0; }
            if (++generation == int.MaxValue) { Array.Clear(stamp); generation = 1; }
        }
        internal float G(int n) => stamp[n] == generation ? g[n] : float.PositiveInfinity;
        internal int Parent(int n) => stamp[n] == generation ? parent[n] : -1;
        internal void Set(int n, float cost, int from) { stamp[n] = generation; g[n] = cost; parent[n] = from; }
    }

    /// <summary>
    /// Per-tick step lengths every edge is also walked at before it is accepted: on foot at 4.5 m/s and 60 Hz (0.075 m)
    /// a mid step (0.05 m) and a slow walk (0.02 m: casting at 45 %, pursuing monsters). Graph routes therefore never dead-stop a
    /// character that follows them tick by tick, even where the mover is not fully step-size invariant.
    /// </summary>
    public static readonly float[] PlayValidationSteps = [0.075f, 0.05f, 0.02f];

    /// <summary>True when walking from a to b in fixed increments of <paramref name="step"/> arrives (within 2 cm).</summary>
    public static bool WalksInSteps(CharacterMover mover, Vector3 a, Vector3 b, float step)
    {
        var p = a;
        for (var i = 0; i < 200; i++)
        {
            float rx = b.X - p.X, rz = b.Z - p.Z;
            var rest = MathF.Sqrt(rx * rx + rz * rz);
            if (rest < 0.02f) return true;
            var len = MathF.Min(step, rest);
            var r = mover.Move(p, new Vector3(rx / rest * len, 0, rz / rest * len));
            if (MathF.Abs(r.Position.X - p.X) + MathF.Abs(r.Position.Z - p.Z) < 1e-5f) return false;
            p = r.Position;
        }
        return false;
    }

    /// <summary>
    /// Flood fill from start points over 0.5 m cells under the mover's rule. Each start is snapped to the
    /// ground and walked to its own cell centre. maxNodes bounds the work. When maxRadius is finite, cells whose
    /// centre lies farther than maxRadius (horizontally) from every snapped start are not added, so a large level
    /// can be flooded only around the area that is actually used (for example a boss arena).
    /// </summary>
    public static PcbDerivedWalkGraph Flood(CharacterMover mover, IReadOnlyList<Vector3> starts, out int[] startNodes,
        float cellSize = 0.5f, int maxNodes = 3_000_000, float maxRadius = float.PositiveInfinity, IReadOnlyList<float>? validateSteps = null, int workers = 1)
    {
        var steps = validateSteps ?? PlayValidationSteps;
        var world = mover.World;
        // Graph edges use the strict substep rule: the stop fallback (shortened pieces, axis slide; 2026-12-05) is a
        // player-input convenience and would accept edges that a route walker following the nodes cannot replay.
        // Node heights are ground heights, so the continuous step-down (DescentSlope, mid-air feet) is off here too.
        if (mover.Settings.SubstepFallback || mover.Settings.DescentSlope > 0)
            mover = new CharacterMover(world, mover.Settings with { SubstepFallback = false, DescentSlope = 0 });
        var ox = MathF.Floor(world.OriginX / cellSize) * cellSize;
        var oz = MathF.Floor(world.OriginZ / cellSize) * cellSize;
        var cx = new List<int>(); var cz = new List<int>(); var ys = new List<float>(); var edges = new List<List<int>>();
        var index = new Dictionary<(int, int, int), int>();
        var queue = new Queue<int>();
        var truncated = false;
        int NodeFor(int x, int z, float y)
        {
            var key = (x, z, (int)MathF.Round(y * 20));
            if (index.TryGetValue(key, out var id)) return id;
            if (ys.Count >= maxNodes) { truncated = true; return -1; }
            id = ys.Count; index[key] = id;
            cx.Add(x); cz.Add(z); ys.Add(y); edges.Add(new List<int>(4));
            queue.Enqueue(id);
            return id;
        }
        Vector3 Centre(int x, int z, float y) => new(ox + (x + 0.5f) * cellSize, y, oz + (z + 0.5f) * cellSize);
        var anchors = new List<Vector3>();
        var r2 = maxRadius * maxRadius;
        bool Inside(int x, int z)
        {
            if (float.IsPositiveInfinity(maxRadius)) return true;
            var c = Centre(x, z, 0);
            foreach (var a in anchors)
                if ((c.X - a.X) * (c.X - a.X) + (c.Z - a.Z) * (c.Z - a.Z) <= r2) return true;
            return false;
        }
        startNodes = new int[starts.Count];
        for (var i = 0; i < starts.Count; i++)
        {
            startNodes[i] = -1;
            if (!mover.TrySnapToGround(starts[i], out var feet)) continue;
            anchors.Add(feet);
            var sx = (int)MathF.Floor((feet.X - ox) / cellSize); var sz = (int)MathF.Floor((feet.Z - oz) / cellSize);
            foreach (var (dx, dz) in ((int, int)[])[(0, 0), .. Neighbours])
            {
                var target = Centre(sx + dx, sz + dz, feet.Y);
                var r = mover.Move(feet, target - feet);
                if (MathF.Abs(r.Position.X - target.X) + MathF.Abs(r.Position.Z - target.Z) > 0.02f) continue;
                startNodes[i] = NodeFor(sx + dx, sz + dz, r.Position.Y);
                break;
            }
        }
        if (workers <= 1 || Environment.ProcessorCount == 1)
        {
            while (queue.Count > 0)
            {
                var n = queue.Dequeue();
                var from = Centre(cx[n], cz[n], ys[n]);
                foreach (var (dx, dz) in Neighbours)
                {
                    if (!Inside(cx[n] + dx, cz[n] + dz)) continue;
                    var target = Centre(cx[n] + dx, cz[n] + dz, from.Y);
                    var r = mover.Move(from, target - from);
                    if (MathF.Abs(r.Position.X - target.X) + MathF.Abs(r.Position.Z - target.Z) > 0.02f) continue;
                    // Every edge is re-walked: a flat-edge shortcut (|dy| <= 5 mm) was measured to let 1-3 snagging edges through.
                    var walkable = true;
                    foreach (var step in steps) if (!WalksInSteps(mover, from, target, step)) { walkable = false; break; }
                    if (!walkable) continue;
                    var m = NodeFor(cx[n] + dx, cz[n] + dz, r.Position.Y);
                    if (m >= 0 && m != n) edges[n].Add(m);
                }
            }
        }
        else
        {
            // Workers read only the current FIFO batch. Commit in the original node and neighbour
            // order so equal-height collisions, node ids, ties in path searches and truncation stay deterministic.
            var width = Neighbours.Length;
            var degree = Math.Clamp(workers, 1, Math.Min(4, Environment.ProcessorCount));
            var options = new ParallelOptions { MaxDegreeOfParallelism = degree };
            var batch = new int[256];
            var heights = new float?[batch.Length * width];
            void Probe(int slot)
            {
                var n = batch[slot];
                var from = Centre(cx[n], cz[n], ys[n]);
                for (var i = 0; i < width; i++)
                {
                    var (dx, dz) = Neighbours[i];
                    heights[slot * width + i] = null;
                    if (!Inside(cx[n] + dx, cz[n] + dz)) continue;
                    var target = Centre(cx[n] + dx, cz[n] + dz, from.Y);
                    var r = mover.Move(from, target - from);
                    if (MathF.Abs(r.Position.X - target.X) + MathF.Abs(r.Position.Z - target.Z) > 0.02f) continue;
                    // Every edge is re-walked, even on apparently flat terrain.
                    var walkable = true;
                    foreach (var step in steps) if (!WalksInSteps(mover, from, target, step)) { walkable = false; break; }
                    if (walkable) heights[slot * width + i] = r.Position.Y;
                }
            }
            while (queue.Count > 0)
            {
                var count = Math.Min(queue.Count, batch.Length);
                for (var slot = 0; slot < count; slot++) batch[slot] = queue.Dequeue();
                if (count < 8)
                    for (var slot = 0; slot < count; slot++) Probe(slot);
                else Parallel.For(0, count, options, Probe);
                for (var slot = 0; slot < count; slot++)
                {
                    var n = batch[slot];
                    for (var i = 0; i < width; i++)
                    {
                        if (heights[slot * width + i] is not { } height) continue;
                        var (dx, dz) = Neighbours[i];
                        var m = NodeFor(cx[n] + dx, cz[n] + dz, height);
                        if (m >= 0 && m != n) edges[n].Add(m);
                    }
                }
            }
        }
        return new PcbDerivedWalkGraph(cellSize, ox, oz, cx, cz, ys, edges, truncated);
    }
}
