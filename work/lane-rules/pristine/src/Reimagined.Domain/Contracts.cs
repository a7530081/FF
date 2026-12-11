namespace Reimagined.Domain;

public enum WorldMode { Offline, Multiplayer }
public enum Job { Enemy = 0, Paladin = 19, Dragoon = 22, WhiteMage = 24, BlackMage = 25 }
public enum AttackKind { Ordinary, Ground, Aerial, Vertical, Heavy }
public enum FieldKind { Fire, Water, Protection }

public readonly record struct Point(int X, int Z)
{
    public long DistanceSquared(Point other)
    {
        long x = X - (long)other.X;
        long z = Z - (long)other.Z;
        return x * x + z * z;
    }

    public bool InRange(Point other, int millimeters) => DistanceSquared(other) <= (long)millimeters * millimeters;
    public bool WithinBounds => Math.Abs((long)X) <= 1_000_000 && Math.Abs((long)Z) <= 1_000_000;
}

public interface IWorldGeometry
{
    bool CanStand(Point point);
    bool HasLineOfSight(Point from, Point to);
    bool HasPath(Point from, Point to);
}

public sealed class OpenGeometry : IWorldGeometry
{
    public bool CanStand(Point point) => point.WithinBounds;
    public bool HasLineOfSight(Point from, Point to) => from.WithinBounds && to.WithinBounds;
    public bool HasPath(Point from, Point to) => from.WithinBounds && to.WithinBounds;
}

public sealed record ActorSeed(string Id, string Owner, int Team, Job Job, Point Position,
    int Health = 100, int Mana = 100, int Stamina = 100, bool AutoPilot = false,
    Point Facing = default);

public sealed record Command(string Id, string ActorId, string Ability, string? TargetId = null, Point? Destination = null);
public sealed record CommandResult(bool Accepted, string Reason, string? ActionId = null);

// The authoritative simulation supplies attacks. A network adapter must never accept raw attacks from clients.
public sealed record Attack(string InstanceId, int EventIndex, string SourceId, string TargetId,
    int Damage, AttackKind Kind = AttackKind.Ordinary, bool Blockable = true, bool Interrupts = false);
public sealed record AttackResult(bool Applied, string Reason, int Damage = 0, bool Blocked = false);

public sealed record ActorView(string Id, int Team, Job Job, Point Position, int Health, int Mana,
    int ReservedMana, int Stamina, int ReservedStamina, bool Guarding, long GuardBrokenUntil,
    bool Airborne, int AirBudget, int Heat, int Armor, int Stagger, string? CounterTarget,
    long CounterUntil, string? Action, int Anchors, bool AutoPilot);

public sealed record FieldView(string Id, string OwnerId, int Team, FieldKind Kind, Point Position, int Radius, long ExpiresAt);
public sealed record RuleEvent(long Tick, string Kind, string ActorId, string? TargetId, string Detail);

internal sealed record Ability(Job Job, int Mana, int Stamina, int Commit, int Impact, int Recovery, int Range = 0);

internal static class Abilities
{
    internal static readonly IReadOnlyDictionary<string, Ability> All = new Dictionary<string, Ability>(StringComparer.Ordinal)
    {
        ["pld.counter"] = new(Job.Paladin, 0, 0, 12, 18, 30, 3000),
        ["pld.intercept"] = new(Job.Paladin, 0, 20, 6, 6, 132, 5000),
        ["drg.jump"] = new(Job.Dragoon, 0, 0, 6, 6, 6),
        ["drg.air_shift"] = new(Job.Dragoon, 0, 0, 0, 0, 0, 2000),
        ["drg.dive"] = new(Job.Dragoon, 0, 0, 12, 30, 48, 6000),
        ["blm.fire"] = new(Job.BlackMage, 25, 0, 24, 42, 60, 8000),
        ["blm.stabilize"] = new(Job.BlackMage, 0, 0, 60, 60, 60),
        ["blm.ice"] = new(Job.BlackMage, 20, 0, 18, 30, 48, 8000),
        ["blm.thunder"] = new(Job.BlackMage, 20, 0, 18, 30, 48, 8000),
        ["whm.heal"] = new(Job.WhiteMage, 20, 0, 18, 30, 42, 8000),
        ["whm.protect"] = new(Job.WhiteMage, 15, 0, 12, 18, 30, 8000),
        ["whm.rescue"] = new(Job.WhiteMage, 35, 0, 60, 90, 108, 6000)
    };
}
