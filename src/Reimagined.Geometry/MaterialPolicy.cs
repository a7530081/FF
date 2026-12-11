namespace Reimagined.Geometry;

/// <summary>
/// How per-triangle PCB material values affect character movement. Bit meanings are only partly
/// identified (docs/territory-pipeline.md, Collision): unknown bits are solid by default.
/// </summary>
public sealed record MaterialPolicy
{
    /// <summary>Triangles with any of these bits are ignored entirely for characters.</summary>
    public ulong IgnoreAnyMask { get; init; }
    /// <summary>When non-zero, only triangles with at least one of these bits collide (e.g. 0x2000 hypothesis).</summary>
    public ulong RequireAnyMask { get; init; }
    /// <summary>Triangles with any of these bits are solid but never standable.
    /// 0x2000000: "force unwalkable" (vnavmesh empirical comment).</summary>
    public ulong NoStandAnyMask { get; init; } = 0x2000000;
    /// <summary>Low five bits equal to 0x11 mark zone-boundary invisible walls (vnavmesh empirical comment): never standable.</summary>
    public bool BoundaryPatternNoStand { get; init; } = true;

    /// <summary>Faces that block line of sight. 0x4000: the FFXIVClientStructs raycast helpers filter with mask/value
    /// 0x4000 and BossMod's line-of-sight code tests the same bit (source-backed; see docs). 0 = every solid face.</summary>
    public ulong SightRequireAnyMask { get; init; } = 0x4000;

    public static MaterialPolicy Default { get; } = new();

    public bool Collides(ulong material) =>
        (material & IgnoreAnyMask) == 0 && (RequireAnyMask == 0 || (material & RequireAnyMask) != 0);

    public bool MayStand(ulong material) =>
        (material & NoStandAnyMask) == 0 && !(BoundaryPatternNoStand && (material & 0x1F) == 0x11);
}
