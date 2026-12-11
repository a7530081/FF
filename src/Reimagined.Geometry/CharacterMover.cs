using System.Numerics;

namespace Reimagined.Geometry;

public enum LedgePolicy
{
    /// <summary>Walking off a ledge higher than the snap-down distance is refused.</summary>
    Block,
    /// <summary>The character drops to the floor below (up to MaxDrop), as players can walk off ledges.</summary>
    Drop,
}

/// <summary>Vertical-cylinder character and movement rule. Defaults are the tuned values (see docs/territory-pipeline.md).</summary>
public sealed record MoveSettings
{
    public float Radius { get; init; } = 0.4f;
    public float Height { get; init; } = 1.8f;
    /// <summary>Highest rise a walking character climbs without jumping (stairs, kerbs).</summary>
    public float StepHeight { get; init; } = 0.5f;
    /// <summary>Steepest standable face.</summary>
    public float MaxSlopeDegrees { get; init; } = 50f;
    /// <summary>Longest horizontal advance per substep; must stay below the radius so thin walls cannot be skipped.</summary>
    public float MaxSubstep { get; init; } = 0.2f;
    /// <summary>How far below the feet the ground is followed while walking (stairs and ramps down).</summary>
    public float SnapDown { get; init; } = 0.6f;
    public LedgePolicy Ledge { get; init; } = LedgePolicy.Drop;
    public float MaxDrop { get; init; } = 40f;
    /// <summary>A step-up only counts when the higher surface continues this far along the move (rejects railings and thin walls).</summary>
    public float StepDepth { get; init; } = 0.15f;
    /// <summary>
    /// Rises up to this height (kerbs, roots, lips) are climbed without the <see cref="StepDepth"/> rule, so a narrow
    /// raised strip is crossed the same way whatever the per-tick step size. Higher rises still need StepDepth.
    /// </summary>
    public float LipHeight { get; init; } = 0.3f;
    /// <summary>
    /// When no standable face lies under the body centre, ground found within this distance of the centre (8 samples)
    /// still supports the body: steep slivers and cracks narrower than about twice this are bridged. Also used to hold the
    /// current level while the body is still over a ledge it is stepping down from.
    /// </summary>
    public float SupportRadius { get; init; } = 0.15f;
    /// <summary>Before a dead stop, retry a refused substep in shorter pieces and as an axis slide (2026-12-05). Off = the old rule.</summary>
    public bool SubstepFallback { get; init; } = true;
    /// <summary>Part of the fallback: after the shortened retries fail, try the refused substep's axis components (slide).</summary>
    public bool SubstepSlide { get; init; } = true;
    /// <summary>
    /// Continuous step-down (2026-12-05, 130 stair landing): a substep may lower the feet by at most this much per metre of
    /// horizontal advance; the rest of a drop is spread over the following substeps with the feet above the ground
    /// (<see cref="MoveResult.Grounded"/> false). 2 (63 degrees) is steeper than any standable slope (tan 50 = 1.19), so ramp
    /// following is unchanged, and steeper than a ballistic fall at 4.5 m/s for the first 4 m (slope g·t/v reaches 2 after
    /// 0.92 s), so the descent is never slower than falling. 0 = off (instant step-down, the rule before 2026-12-05).
    /// </summary>
    public float DescentSlope { get; init; } = 2f;
    /// <summary>Drops deeper than this (below the feet) are still taken in one substep, as before (falls off high ledges).</summary>
    public float DescentMaxDrop { get; init; } = 1.5f;
    public float MinStandNormalY => MathF.Cos(MaxSlopeDegrees * MathF.PI / 180f);
}

/// <summary>Grounded is false when the feet end above the ground in the middle of a continuous step-down (see
/// <see cref="MoveSettings.DescentSlope"/>); the caller should keep calling <see cref="CharacterMover.Settle"/> (or Move) until it
/// is true again.</summary>
public readonly record struct MoveResult(Vector3 Position, bool Grounded, bool Blocked, bool Dropped, int Substeps);

/// <summary>
/// Kinematic character movement against PCB collision: vertical cylinder, substepped so no substep
/// exceeds half the radius (no tunnelling through zero-thickness walls), depenetration with slide
/// along walls, step-up with headroom and depth checks, slope limit, ground following on stairs and
/// ramps, and a ledge policy. Deterministic and allocation-free (stack scratch only).
/// </summary>
public sealed class CharacterMover
{
    public CollisionWorld World { get; }
    public MoveSettings Settings { get; }
    private readonly float minNormalY;
    /// <summary>Faces reaching exactly step height do not block (they are climbed).</summary>
    private const float SlabEpsilon = 0.01f;
    /// <summary>Spacing of the swept step-up samples inside one substep (metres).</summary>
    public const float ProfileSpacing = 0.05f;

    public CharacterMover(CollisionWorld world, MoveSettings? settings = null)
    {
        World = world;
        Settings = settings ?? new MoveSettings();
        if (Settings.MaxSubstep > Settings.Radius * 0.5f + 1e-6f)
            throw new ArgumentException("MaxSubstep must not exceed half the radius.");
        minNormalY = Settings.MinStandNormalY;
    }

    /// <summary>Find the ground at or just below a point (within step height above, up to MaxDrop below).</summary>
    public bool TrySnapToGround(Vector3 point, out Vector3 feet)
    {
        feet = point;
        if (!TryGetSupport(point.X, point.Z, point.Y + Settings.StepHeight, point.Y - Settings.MaxDrop, out var y))
            return false;
        feet = new Vector3(point.X, y, point.Z);
        return true;
    }

    private static readonly (float X, float Z)[] SupportRing =
        [(1, 0), (-1, 0), (0, 1), (0, -1), (0.70710677f, 0.70710677f), (0.70710677f, -0.70710677f), (-0.70710677f, 0.70710677f), (-0.70710677f, -0.70710677f)];

    /// <summary>
    /// The ground a body standing at (x,z) rests on, height within [yBottom, yTop]: the standable face under the centre,
    /// otherwise the highest standable face under any of 8 points at <see cref="MoveSettings.SupportRadius"/>. Every
    /// movement and standing query uses this one rule (callers placing characters should use it too).
    /// </summary>
    public bool TryGetSupport(float x, float z, float yTop, float yBottom, out float y)
    {
        if (World.TryGetGround(x, z, yTop, yBottom, minNormalY, out y, out _)) return true;
        var r = Settings.SupportRadius;
        var found = false; y = float.NegativeInfinity;
        if (!(r > 0)) return false;
        foreach (var (ux, uz) in SupportRing)
            if (World.TryGetGround(x + ux * r, z + uz * r, yTop, yBottom, minNormalY, out var h, out _) && h > y) { y = h; found = true; }
        return found;
    }

    /// <summary>True when a character can stand with its feet at this point without penetrating walls.</summary>
    public bool CanStandAt(Vector3 feet, float tolerance = 0.1f)
    {
        if (!TryGetSupport(feet.X, feet.Z, feet.Y + tolerance, feet.Y - tolerance, out _)) return false;
        Span<float> scratch = stackalloc float[48];
        return !Penetrates(feet.X, feet.Z, feet.Y, scratch);
    }

    /// <summary>Move a grounded character by a horizontal displacement (Y of delta ignored).</summary>
    public MoveResult Move(Vector3 feet, Vector3 delta)
    {
        var len = MathF.Sqrt(delta.X * delta.X + delta.Z * delta.Z);
        // No input: unchanged (mid-descent feet report Grounded false; use Settle to continue the descent).
        if (!(len > 1e-6f) || !float.IsFinite(len))
            return new MoveResult(feet, Settings.DescentSlope <= 0 || TryGetSupport(feet.X, feet.Z, feet.Y + 0.02f, feet.Y - 0.02f, out _), false, false, 0);
        var steps = Math.Max(1, (int)MathF.Ceiling(len / Settings.MaxSubstep));
        var sx = delta.X / steps; var sz = delta.Z / steps;
        Span<float> scratch = stackalloc float[48];
        var blocked = false; var dropped = false; var airborne = false;
        var p = feet;
        for (var i = 0; i < steps; i++)
        {
            var r = Substep(p, sx, sz, scratch, out var next, out var drop, out _, out var glide);
            if (!r)
            {
                // Fallback before a dead stop (2026-12-05, field client run on w1f1 slopes): the same displacement in
                // shorter substeps (halved up to FallbackDepth times), then the larger of its two axis components (a
                // slide). Only when all of these fail does the character stop.
                blocked = true;
                if (Settings.SubstepFallback && Advance(p, sx, sz, FallbackDepth, scratch, out next, ref dropped) ||
                    Settings.SubstepFallback && Settings.SubstepSlide &&
                    SlideAxis(p, sx, sz, scratch, out next, ref dropped))
                {
                    p = next;
                    airborne = Settings.DescentSlope > 0; // a fallback piece may have glided: checked below
                    continue;
                }
                if (Settings.DescentSlope > 0)
                {
                    // Stopped mid-descent (e.g. against a rail at the foot of a ledge): the descent still goes on in place.
                    var s = Settle(p, MathF.Sqrt(sx * sx + sz * sz) * (steps - i) * Settings.DescentSlope);
                    p = s.Position; airborne = !s.Grounded;
                }
                break;
            }
            dropped |= drop;
            airborne = glide;
            if (MathF.Abs(next.X - (p.X + sx)) + MathF.Abs(next.Z - (p.Z + sz)) > 1e-4f) blocked = true; // slid
            p = next;
        }
        // After a continuous step-down substep the feet may be above the ground (MoveResult.Grounded false).
        var grounded = !airborne || TryGetSupport(p.X, p.Z, p.Y + 0.02f, p.Y - 0.02f, out _);
        return new MoveResult(p, grounded, blocked, dropped, steps);
    }

    /// <summary>How many times a refused substep is halved before the move gives up (0.075 m → 0.0375 → 0.019 → 0.009).</summary>
    public const int FallbackDepth = 3;

    /// <summary>Move by (dx,dz) in one substep or, if refused, in two halves (recursively). True when any progress was made.
    /// A fallback piece never drops off a ledge: a slide or shortened step that would fall is refused (the player stops at the
    /// edge as before; only a move along the original heading can drop).</summary>
    private bool Advance(Vector3 from, float dx, float dz, int depth, Span<float> scratch, out Vector3 result, ref bool dropped)
    {
        // ... nor climbs: a piece may rise at most as a standable slope would over its length (no stepping onto a lip or rail
        // in tiny pieces that the full substep's StepDepth rule refused).
        if (Substep(from, dx, dz, scratch, out result, out var drop, out _, out _) && !drop &&
            result.Y - from.Y <= MathF.Sqrt(dx * dx + dz * dz) * MathF.Tan(Settings.MaxSlopeDegrees * MathF.PI / 180f) + 0.01f) return true;
        result = from;
        if (depth <= 0) return false;
        if (!Advance(from, dx * 0.5f, dz * 0.5f, depth - 1, scratch, out var mid, ref dropped)) return false;
        result = mid;
        if (Advance(mid, dx * 0.5f, dz * 0.5f, depth - 1, scratch, out var end, ref dropped)) result = end;
        return true;
    }

    /// <summary>Slide: try the dominant then the other axis component of a refused substep (each must be at least 20 % of it).</summary>
    private bool SlideAxis(Vector3 from, float dx, float dz, Span<float> scratch, out Vector3 result, ref bool dropped)
    {
        result = from;
        var len = MathF.Sqrt(dx * dx + dz * dz);
        var first = MathF.Abs(dx) >= MathF.Abs(dz);
        for (var k = 0; k < 2; k++, first = !first)
        {
            var ax = first ? dx : 0; var az = first ? 0 : dz;
            if (MathF.Abs(ax) + MathF.Abs(az) < 0.2f * len) continue;
            if (Advance(from, ax, az, 1, scratch, out result, ref dropped)) return true;
        }
        result = from;
        return false;
    }

    /// <summary>Why a single substep refused to move (diagnostics; see <see cref="ProbeSubstep"/>).</summary>
    public enum StepFailure { None, WallResolve, NoProgress, StepUpNoDepth, NoGround, Headroom, DownResolve, DownPushTooFar, DownNoFloor, DownPenetrates }

    /// <summary>Run one substep from a grounded point and report the outcome (diagnostics and checks).</summary>
    public StepFailure ProbeSubstep(Vector3 from, float dx, float dz, out Vector3 result)
    {
        Span<float> scratch = stackalloc float[48];
        Substep(from, dx, dz, scratch, out result, out _, out var why, out _);
        return why;
    }

    private bool Substep(Vector3 from, float dx, float dz, Span<float> scratch, out Vector3 result, out bool dropped, out StepFailure why, out bool glided)
    {
        result = from; dropped = false; why = StepFailure.None; glided = false;
        var px = from.X + dx; var pz = from.Z + dz;
        if (!Resolve(from.X, from.Z, ref px, ref pz, from.Y, scratch)) { why = StepFailure.WallResolve; return false; }
        var moveX = px - from.X; var moveZ = pz - from.Z;
        var moved = MathF.Sqrt(moveX * moveX + moveZ * moveZ);
        if (moved < 1e-5f) { why = StepFailure.NoProgress; return false; }
        var feetY = from.Y;
        // Swept step-up rule: a substep may not pass over a raised strip (higher than LipHeight) that a shorter step
        // would have to climb and could not (StepDepth). Sampled every ProfileSpacing so the outcome does not depend
        // on where the substep happens to end.
        var ux = moveX / moved; var uz = moveZ / moved;
        var samples = (int)MathF.Ceiling(moved / ProfileSpacing) - 1;
        for (var i = 1; i <= samples; i++)
        {
            var f = (float)i / (samples + 1);
            var sx = from.X + moveX * f; var sz = from.Z + moveZ * f;
            if (!World.TryGetGround(sx, sz, feetY + Settings.StepHeight, feetY + Settings.LipHeight + 1e-3f, minNormalY, out var h, out _)) continue;
            if (RaisedStripBlocks(sx, sz, ux, uz, h)) { why = StepFailure.StepUpNoDepth; return false; }
        }
        var grounded = TryGetSupport(px, pz, feetY + Settings.StepHeight, feetY - Settings.SnapDown, out var g);
        if (grounded && g > feetY + Settings.LipHeight && !HasStepDepth(px, pz, ux, uz, g))
        {
            // Step up: the higher surface must continue along the move (not a rail top or wall edge). A raised sliver
            // thinner than ThinStrip is not a rail: the body passes over it at the level it walks on.
            if (!IsThinStrip(px, pz, ux, uz, g)) { why = StepFailure.StepUpNoDepth; return false; }
            grounded = TryGetSupport(px, pz, feetY + Settings.LipHeight, feetY - Settings.SnapDown, out g);
        }
        if (!grounded)
        {
            if (Settings.Ledge == LedgePolicy.Drop &&
                World.TryGetGround(px, pz, feetY - Settings.SnapDown, feetY - Settings.MaxDrop, minNormalY, out g, out _))
                dropped = true;
            else { why = StepFailure.NoGround; return false; }
        }
        if (g > feetY && Penetrates(px, pz, g, scratch)) { why = StepFailure.Headroom; return false; } // headroom / walls at the stepped-up height
        // Continuous step-down (DescentSlope): a drop larger than this substep's share is spread over the next substeps.
        // A drop counts as "dropped" only on the substep that leaves support; the following mid-air substeps do not.
        if (dropped && Settings.DescentSlope > 0 && !TryGetSupport(from.X, from.Z, feetY + 0.02f, feetY - 0.02f, out _)) dropped = false;
        var descent = moved * Settings.DescentSlope;
        if (descent > 0 && g < feetY - descent && feetY - g <= Settings.DescentMaxDrop &&
            TryDescend(px, pz, feetY, g, descent, moved, scratch, out result))
        {
            glided = result.Y > g + 1e-4f;
            return true;
        }
        if (g < feetY && Penetrates(px, pz, g, scratch))
        {
            // Going down beside a face (cliff below a ledge, stair riser): push away from it on the side we are
            // already on, by at most one radius, and require floor there at the same level.
            var down = TryLand(px, pz, g, scratch, out var rx, out var rz, out var g2);
            if (down == StepFailure.None) { px = rx; pz = rz; g = g2; }
            else if (!dropped && TryGetSupport(px, pz, feetY + 0.05f, feetY - 0.05f, out var level) && !Penetrates(px, pz, level, scratch))
                g = level; // the body is still over the level it is leaving: keep that level until it clears the face below
            else if (Settings.DescentSlope > 0 && !TryGetSupport(from.X, from.Z, feetY + 0.02f, feetY - 0.02f, out _))
            {
                // Mid-descent (feet above the ground) where the instant rule would hold the level it is leaving: take a level at
                // most LipHeight above the feet (the edge being left, e.g. across a narrow groove), else keep the feet height.
                if (TryGetSupport(px, pz, feetY + Settings.LipHeight, feetY - 0.05f, out level) && level >= feetY - 0.05f && !Penetrates(px, pz, level, scratch)) g = level;
                else if (!Penetrates(px, pz, feetY, scratch)) { g = feetY; glided = true; }
                else { why = down; return false; }
            }
            else { why = down; return false; }
        }
        result = new Vector3(px, g, pz);
        return true;
    }

    /// <summary>
    /// Landing rule for going down beside a face (unchanged from the instant step-down): from (px,pz) at ground g, push away
    /// from the faces by at most one radius and require floor at the same level (within 0.1 m) without penetration there.
    /// </summary>
    private StepFailure TryLand(float px, float pz, float g, Span<float> scratch, out float rx, out float rz, out float g2)
    {
        rx = px; rz = pz; g2 = g;
        if (!Resolve(px, pz, ref rx, ref rz, g, scratch)) return StepFailure.DownResolve;
        if ((rx - px) * (rx - px) + (rz - pz) * (rz - pz) > Settings.Radius * Settings.Radius * 1.01f) return StepFailure.DownPushTooFar;
        if (!TryGetSupport(rx, rz, g + Settings.StepHeight, g - Settings.SnapDown, out g2) || g2 > g + 0.1f) return StepFailure.DownNoFloor;
        if (Penetrates(rx, rz, g2, scratch)) return StepFailure.DownPenetrates;
        return StepFailure.None;
    }

    /// <summary>
    /// One piece of a continuous step-down from feet height feetY at (px,pz) toward ground g. Only a descent the instant rule
    /// would land (<see cref="TryLand"/>) is spread out; otherwise false and the caller applies the instant rule. The feet go
    /// down by at most maxDescent, never into a face (a body beside the ledge it leaves stays high enough for the face to
    /// pass under its step-height slab), and move toward the landing point by at most maxPush when the face is still in the
    /// way. (px,pz) must be clear at feetY.
    /// </summary>
    private bool TryDescend(float px, float pz, float feetY, float g, float maxDescent, float maxPush, Span<float> scratch, out Vector3 result)
    {
        result = new Vector3(px, feetY, pz);
        float rx = px, rz = pz, g2 = g;
        if (Penetrates(px, pz, g, scratch) && TryLand(px, pz, g, scratch, out rx, out rz, out g2) != StepFailure.None) return false;
        var y = MathF.Max(g2, feetY - maxDescent);
        if (!Penetrates(px, pz, y, scratch)) { result = new Vector3(px, y, pz); return true; }
        float qx = px, qz = pz;
        var ddx = rx - px; var ddz = rz - pz; var dl = MathF.Sqrt(ddx * ddx + ddz * ddz);
        if (dl > 1e-6f)
        {
            var s = MathF.Min(1f, maxPush / dl);
            qx = px + ddx * s; qz = pz + ddz * s;
            if (!Penetrates(qx, qz, y, scratch)) { result = new Vector3(qx, y, qz); return true; }
            if (Penetrates(qx, qz, feetY, scratch)) { qx = px; qz = pz; }
        }
        // Lowest clear height between y (penetrates) and feetY (clear), to 4 mm.
        float lo = y, hi = feetY;
        for (var i = 0; i < 8; i++)
        {
            var mid = (lo + hi) * 0.5f;
            if (Penetrates(qx, qz, mid, scratch)) lo = mid; else hi = mid;
        }
        result = new Vector3(qx, hi, qz);
        return true;
    }

    /// <summary>
    /// Continue a step-down with no movement input (call every tick while <see cref="MoveResult.Grounded"/> is false):
    /// the feet go down by at most maxDescent (e.g. DescentSlope × the on-foot step) and move toward the landing point by at most
    /// maxDescent / DescentSlope. Grounded feet, or feet with no ground within DescentMaxDrop below, are returned unchanged
    /// (Grounded true in the first case).
    /// </summary>
    public MoveResult Settle(Vector3 feet, float maxDescent)
    {
        if (TryGetSupport(feet.X, feet.Z, feet.Y + 0.02f, feet.Y - 0.02f, out _)) return new MoveResult(feet, true, false, false, 0);
        if (!(maxDescent > 0) || !TryGetSupport(feet.X, feet.Z, feet.Y, feet.Y - Settings.DescentMaxDrop, out var g)) return new MoveResult(feet, false, false, false, 0);
        Span<float> scratch = stackalloc float[48];
        var slope = Settings.DescentSlope > 0 ? Settings.DescentSlope : 2f;
        Vector3 p;
        if (!TryDescend(feet.X, feet.Z, feet.Y, g, maxDescent, maxDescent / slope, scratch, out p))
        {
            if (Penetrates(feet.X, feet.Z, g, scratch)) return new MoveResult(feet, false, true, false, 0);
            p = new Vector3(feet.X, g, feet.Z);
        }
        var grounded = TryGetSupport(p.X, p.Z, p.Y + 0.02f, p.Y - 0.02f, out _);
        return new MoveResult(p, grounded, false, false, 1);
    }

    /// <summary>Raised strips at most this wide (along the move) are slivers, not rails.</summary>
    public const float ThinStrip = 0.025f;

    private bool HasStepDepth(float x, float z, float ux, float uz, float h) =>
        World.TryGetGround(x + ux * Settings.StepDepth, z + uz * Settings.StepDepth, h + Settings.StepHeight, h - 0.1f, minNormalY, out _, out _);

    private bool IsThinStrip(float x, float z, float ux, float uz, float h) =>
        !World.TryGetGround(x + ux * ThinStrip, z + uz * ThinStrip, h + 0.1f, h - 0.1f, minNormalY, out _, out _) &&
        !World.TryGetGround(x - ux * ThinStrip, z - uz * ThinStrip, h + 0.1f, h - 0.1f, minNormalY, out _, out _);

    /// <summary>A raised surface (above LipHeight) at a swept sample blocks unless it is deep enough to climb or a thin sliver.</summary>
    private bool RaisedStripBlocks(float x, float z, float ux, float uz, float h) => !HasStepDepth(x, z, ux, uz, h) && !IsThinStrip(x, z, ux, uz, h);

    private bool Blocker(int t) => World.Solid[t] && !(World.N[t * 3 + 1] >= minNormalY && World.StandMaterial[t]);

    /// <summary>Push (px,pz) out of every blocking face in the body slab, preferring the side of the previous position.</summary>
    private bool Resolve(float prevX, float prevZ, ref float px, ref float pz, float feetY, Span<float> scratch)
    {
        var r = Settings.Radius;
        var lo = feetY + Settings.StepHeight + SlabEpsilon; var hi = feetY + Settings.Height;
        for (var iter = 0; iter < 8; iter++)
        {
            var any = false;
            World.CellRange(px - r, pz - r, px + r, pz + r, out var x0, out var z0, out var x1, out var z1);
            for (var cz = z0; cz <= z1; cz++)
            for (var cx = x0; cx <= x1; cx++)
            foreach (var t in World.CellTriangles(cx, cz))
            {
                if (!Blocker(t) || World.MaxY[t] < lo || World.MinY[t] > hi) continue;
                if (!Contact(t, px, pz, lo, hi, prevX, prevZ, scratch, out var nx, out var nz, out var push)) continue;
                px += nx * push; pz += nz * push; any = true;
            }
            if (!any) return true;
        }
        return !Penetrates(px, pz, feetY, scratch);
    }

    private bool Penetrates(float px, float pz, float feetY, Span<float> scratch)
    {
        var r = Settings.Radius - 2e-3f;
        var lo = feetY + Settings.StepHeight + SlabEpsilon; var hi = feetY + Settings.Height;
        World.CellRange(px - r, pz - r, px + r, pz + r, out var x0, out var z0, out var x1, out var z1);
        for (var cz = z0; cz <= z1; cz++)
        for (var cx = x0; cx <= x1; cx++)
        foreach (var t in World.CellTriangles(cx, cz))
        {
            if (!Blocker(t) || World.MaxY[t] < lo || World.MinY[t] > hi) continue;
            var count = ClipToSlab(t, lo, hi, scratch);
            if (count < 2) continue;
            Closest(scratch, count, px, pz, out _, out _, out var d, out var inside);
            if (inside || d < r) return true;
        }
        return false;
    }

    /// <summary>Contact of the body circle at (px,pz) with face t clipped to [lo,hi]. Returns push direction and distance.</summary>
    private bool Contact(int t, float px, float pz, float lo, float hi, float prevX, float prevZ, Span<float> poly,
        out float nx, out float nz, out float push)
    {
        nx = nz = push = 0;
        var r = Settings.Radius;
        var count = ClipToSlab(t, lo, hi, poly);
        if (count < 2) return false;
        Closest(poly, count, px, pz, out var cx, out var cz, out var d, out var inside);
        if (!inside && d >= r - 1e-4f) return false;
        if (inside || d < 1e-6f)
        {
            // Centre inside the projection (sloped or horizontal blocker): leave along the face's horizontal normal toward the previous side.
            nx = World.N[t * 3]; nz = World.N[t * 3 + 2];
            var hl = MathF.Sqrt(nx * nx + nz * nz);
            if (hl < 1e-4f) { nx = prevX - px; nz = prevZ - pz; hl = MathF.Sqrt(nx * nx + nz * nz); if (hl < 1e-6f) return false; }
            nx /= hl; nz /= hl;
            if ((prevX - px) * nx + (prevZ - pz) * nz < 0) { nx = -nx; nz = -nz; }
            var exit = float.NegativeInfinity;
            for (var k = 0; k < count; k++) exit = MathF.Max(exit, (poly[k * 3] - px) * nx + (poly[k * 3 + 2] - pz) * nz);
            push = MathF.Max(0, exit) + r;
            return true;
        }
        nx = (px - cx) / d; nz = (pz - cz) / d;
        if ((prevX - cx) * nx + (prevZ - cz) * nz < -1e-6f)
        {
            // Crossed a zero-thickness face during this substep: push back to the side we came from.
            nx = -nx; nz = -nz; push = d + r;
        }
        else push = r - d;
        return true;
    }

    /// <summary>Clip triangle t to lo &lt;= y &lt;= hi. Writes up to 5 xyz vertices into the first 24 floats of buf.</summary>
    private int ClipToSlab(int t, float lo, float hi, Span<float> buf)
    {
        var a = buf[..24]; var b = buf.Slice(24, 24);
        var o = t * 9;
        for (var i = 0; i < 9; i++) a[i] = World.V[o + i];
        var n = ClipPlane(a, 3, b, lo, true);
        if (n == 0) return 0;
        n = ClipPlane(b, n, a, hi, false);
        return n;
    }

    private static int ClipPlane(Span<float> src, int count, Span<float> dst, float level, bool keepAbove)
    {
        var n = 0;
        for (var i = 0; i < count; i++)
        {
            var j = (i + 1) % count;
            float ay = src[i * 3 + 1], by = src[j * 3 + 1];
            var ain = keepAbove ? ay >= level : ay <= level;
            var bin = keepAbove ? by >= level : by <= level;
            if (ain) { dst[n * 3] = src[i * 3]; dst[n * 3 + 1] = ay; dst[n * 3 + 2] = src[i * 3 + 2]; n++; }
            if (ain != bin && n < 8)
            {
                var f = (level - ay) / (by - ay);
                dst[n * 3] = src[i * 3] + f * (src[j * 3] - src[i * 3]);
                dst[n * 3 + 1] = level;
                dst[n * 3 + 2] = src[i * 3 + 2] + f * (src[j * 3 + 2] - src[i * 3 + 2]);
                n++;
            }
        }
        return n;
    }

    /// <summary>Closest XZ point of a convex polygon (or degenerate segment) to (px,pz).</summary>
    private static void Closest(Span<float> poly, int count, float px, float pz, out float cx, out float cz, out float dist, out bool inside)
    {
        var best = float.PositiveInfinity; cx = poly[0]; cz = poly[2];
        var area = 0f; var pos = 0; var neg = 0;
        for (var i = 0; i < count; i++)
        {
            var j = (i + 1) % count;
            float ax = poly[i * 3], az = poly[i * 3 + 2], bx = poly[j * 3], bz = poly[j * 3 + 2];
            float ex = bx - ax, ez = bz - az;
            var l2 = ex * ex + ez * ez;
            var f = l2 > 1e-12f ? Math.Clamp(((px - ax) * ex + (pz - az) * ez) / l2, 0, 1) : 0;
            float qx = ax + f * ex, qz = az + f * ez;
            var d2 = (px - qx) * (px - qx) + (pz - qz) * (pz - qz);
            if (d2 < best) { best = d2; cx = qx; cz = qz; }
            var cross = ex * (pz - az) - ez * (px - ax);
            area += ax * bz - bx * az;
            if (cross > 1e-7f) pos++; else if (cross < -1e-7f) neg++;
        }
        dist = MathF.Sqrt(best);
        inside = MathF.Abs(area) > 1e-5f && (pos == 0 || neg == 0) && dist > 1e-6f;
    }
}
