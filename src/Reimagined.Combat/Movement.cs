namespace Reimagined.Combat;

/// <summary>Per-agent route cache for AI movement over <see cref="ICombatGeometry3D"/>.</summary>
internal sealed class NavState
{
    public List<CombatPoint> Path { get; } = [];
    public int Index { get; set; }
    public CombatPoint Goal { get; set; } = new(double.NaN, double.NaN);
    public long NextCheck { get; set; }
    public bool Direct { get; set; } = true;
    public long Replans { get; set; }
    // No-progress handling: the walk graph validates edges with 0.2 m substeps, so a few-centimetre steep sliver can
    // dead-stop the per-tick mover on a graph route. A stuck agent sidesteps briefly (alternating sides) and replans.
    public CombatPoint LastFrom { get; set; } = new(double.NaN, double.NaN);
    public long LastTick { get; set; } = -1;
    public int StuckTicks { get; set; }
    public long SidestepUntil { get; set; }
    public bool SidestepLeft { get; set; }
    public long Unsticks { get; set; }
    public long PreferPathUntil { get; set; }
    public void Reset()
    {
        Path.Clear(); Index = 0; Goal = new(double.NaN, double.NaN); NextCheck = 0; Direct = true;
        LastFrom = new(double.NaN, double.NaN); LastTick = -1; StuckTicks = 0; SidestepUntil = 0; PreferPathUntil = 0;
    }
}

public sealed partial class CombatWorld
{
    /// <summary>On-foot speed shared by combat and (server) town movement, metres per second.</summary>
    public const double OnFootSpeed = 4.5;
    private const double DirectProbeMeters = 6, WaypointReached = 0.35, ReplanGoalShift = 1.5, OffPath = 2.5;
    private const int NavCheckTicks = 10, StuckLimitTicks = 6, SidestepTicks = 8, FailedSearchBackoffTicks = 60;

    /// <summary>Total A* path searches run by AI agents (test/perf observation).</summary>
    public long PathSearches { get; private set; }
    /// <summary>Times an AI agent was dead-stopped on its route and sidestepped (test/perf observation).</summary>
    public long Unsticks { get; private set; }

    /// <summary>Ground a configured or computed point when the geometry knows the floor; otherwise unchanged.</summary>
    private CombatPoint Grounded(CombatPoint point) => terrain is not null && terrain.TryGround(point, out var ground) ? ground : point;

    /// <summary>
    /// Move a grounded body by (dx,dz). 3D geometry: the shared character mover (slide, steps, ground follow).
    /// Flat geometry: the legacy all-or-nothing step, retried per axis when the geometry opts into a slide.
    /// </summary>
    private bool TryStep(CombatPoint from, double dx, double dz, out CombatPoint next) => TryStep(from, dx, dz, out next, out _);

    private bool TryStep(CombatPoint from, double dx, double dz, out CombatPoint next, out bool dropped)
    {
        dropped = false;
        if (terrain is not null)
        {
            var move = terrain.Move(from, dx, dz);
            next = move.Position;
            dropped = move.Dropped;
            return move.Moved;
        }
        next = new CombatPoint(from.X + dx, from.Z + dz, from.Y);
        if (geometry.CanStand(next) && geometry.HasLineOfSight(from, next)) return true;
        if (geometry is IPerAxisSlideGeometry && dx != 0 && dz != 0)
        {
            // Diagonal into a bound: keep the component that is still free (larger one first, deterministic).
            var axes = Math.Abs(dx) >= Math.Abs(dz)
                ? new[] { new CombatPoint(from.X + dx, from.Z, from.Y), new CombatPoint(from.X, from.Z + dz, from.Y) }
                : new[] { new CombatPoint(from.X, from.Z + dz, from.Y), new CombatPoint(from.X + dx, from.Z, from.Y) };
            foreach (var candidate in axes)
                if (geometry.CanStand(candidate) && geometry.HasLineOfSight(from, candidate)) { next = candidate; return true; }
        }
        next = from;
        return false;
    }

    /// <summary>
    /// Direction an AI agent should walk to reach a destination. Flat geometry: straight line (unchanged rule).
    /// 3D geometry: straight while a short probe walk is clear, otherwise along an A* route on the derived walk graph.
    /// Routes are cached per agent and re-checked every few ticks, so the per-tick cost stays a few mover calls.
    /// </summary>
    private CombatPoint SteerDirection(NavState nav, string agentId, CombatPoint from, CombatPoint to)
    {
        if (terrain is null) return Direction(from, to);
        // Consecutive steering ticks without any movement: sidestep off the snag, then replan from there.
        if (nav.LastTick == Tick - 1 && from.Distance(nav.LastFrom) < 0.002 && from.Distance(to) > WaypointReached) nav.StuckTicks++;
        else nav.StuckTicks = 0;
        nav.LastTick = Tick; nav.LastFrom = from;
        if (nav.StuckTicks >= StuckLimitTicks)
        {
            nav.StuckTicks = 0;
            nav.SidestepLeft = !nav.SidestepLeft;
            nav.SidestepUntil = Tick + SidestepTicks;
            nav.NextCheck = nav.SidestepUntil;
            nav.Direct = true; // forces a fresh search at the next check
            nav.PreferPathUntil = Tick + SidestepTicks + 120; // the coarse straight probe missed this snag: follow the graph for 2 s
            nav.Unsticks++; Unsticks++;
        }
        if (Tick < nav.SidestepUntil)
        {
            var heading = !nav.Direct && nav.Index < nav.Path.Count ? Direction(from, nav.Path[nav.Index]) : Direction(from, to);
            return nav.SidestepLeft ? new CombatPoint(-heading.Z, heading.X) : new CombatPoint(heading.Z, -heading.X);
        }
        var goalShift = double.IsNaN(nav.Goal.X) ? double.PositiveInfinity : nav.Goal.Distance(to);
        var exhausted = !nav.Direct && nav.Index >= nav.Path.Count;
        var lost = !nav.Direct && nav.Index < nav.Path.Count && from.Distance(nav.Path[nav.Index]) > OffPath;
        if (Tick >= nav.NextCheck || goalShift > ReplanGoalShift || exhausted || lost)
        {
            nav.NextCheck = Tick + NavCheckTicks + (int)(StableHash(agentId) % 5);
            var wasDirect = nav.Direct;
            nav.Direct = Tick >= nav.PreferPathUntil && DirectlyWalkable(from, to);
            if (!nav.Direct && (wasDirect || goalShift > ReplanGoalShift || exhausted || lost))
            {
                nav.Goal = to;
                nav.Index = 0;
                PathSearches++;
                nav.Replans++;
                if (!terrain.TryFindPath(from, to, nav.Path))
                {
                    // No known route (graph not built yet, or goal off the graph): walk straight, retry later.
                    nav.Path.Clear(); nav.Direct = true;
                    nav.NextCheck = Tick + FailedSearchBackoffTicks;
                }
            }
            else if (nav.Direct) { nav.Path.Clear(); nav.Index = 0; nav.Goal = to; }
        }
        if (nav.Direct) return Direction(from, to);
        while (nav.Index < nav.Path.Count && from.Distance(nav.Path[nav.Index]) < WaypointReached) nav.Index++;
        return nav.Index < nav.Path.Count ? Direction(from, nav.Path[nav.Index]) : Direction(from, to);
    }

    /// <summary>A probe walk toward the goal (at most a few metres) meets no wall, ledge or dead stop.</summary>
    private bool DirectlyWalkable(CombatPoint from, CombatPoint to)
    {
        var distance = from.Distance(to);
        if (distance < 0.05) return true;
        var direction = Direction(from, to);
        var remaining = Math.Min(distance, DirectProbeMeters);
        var position = from;
        while (remaining > 1e-6)
        {
            var step = Math.Min(remaining, 1.0);
            var move = terrain!.Move(position, direction.X * step, direction.Z * step);
            if (!move.Moved || move.Blocked || move.Dropped) return false;
            position = move.Position;
            remaining -= step;
        }
        return true;
    }

    private static uint StableHash(string value)
    {
        var hash = 2166136261u;
        foreach (var character in value) hash = (hash ^ character) * 16777619;
        return hash;
    }
}
