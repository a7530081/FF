using System.Text.Json.Serialization;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// A combat position in metres. X/Z are the horizontal plane; Y (up) is additive: it is the feet height in the same
/// frame when the geometry provides ground (<see cref="ICombatGeometry3D"/>) and 0 for flat arenas. Every range,
/// reach and area rule keeps using the planar <see cref="Distance"/>.
/// </summary>
public readonly record struct CombatPoint(double X, double Z, double Y = 0)
{
    public double Distance(CombatPoint other) => Math.Sqrt((X - other.X) * (X - other.X) + (Z - other.Z) * (Z - other.Z));
    public double Distance3D(CombatPoint other) =>
        Math.Sqrt((X - other.X) * (X - other.X) + (Y - other.Y) * (Y - other.Y) + (Z - other.Z) * (Z - other.Z));
    public bool IsFinite => double.IsFinite(X) && double.IsFinite(Z) && double.IsFinite(Y);
}

public sealed record EnemyAttackDefinition(string Id, string Shape = "circle", double TelegraphSeconds = 1.5,
    double Radius = 2.5, double InnerRadius = 0, double AngleDegrees = 70, int Damage = 110,
    double RecoverySeconds = 2.5, bool TargetsPlayerPosition = true,
    string DamageKind = "physical", double KnockbackMeters = 0, bool InterruptsCast = false,
    PoisonEffectDefinition? Poison = null, AreaEffectDefinition? PersistentArea = null,
    EnemyDefinition? SpawnOnResolve = null, bool SpawnAtTarget = false, bool RandomTarget = false,
    bool DespawnOnResolve = false, string? PresentationId = null, bool AvoidableGroundWarning = true,
    double BindSeconds = 0, int SourceBindStatusId = 0, bool? Interruptible = null,
    // E25 original-front-monster-skills-v1 (data/original-client/monster-skills.json; all optional, old encounters unchanged):
    // ActionId = TC Action row shown by the client (ActorCast / Effect); CooldownSeconds/FirstUseSeconds/HealthBelow switch the enemy to
    // cooldown selection (auto-attack fallback = IsAuto); DamagePercent = percent of the target's max HP (replaces Damage when > 0).
    int ActionId = 0, double CooldownSeconds = 0, double FirstUseSeconds = 0, bool IsAuto = false, double HealthBelow = 0,
    double DamagePercent = 0, IReadOnlyList<AfflictionDefinition>? Afflictions = null)
{
    // Per-cast cover must be explicit. Navigation walls and other actors do not
    // block a raid-wide effect just because they obstruct ordinary movement.
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public IReadOnlyList<CombatCover>? Cover { get; init; }
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public bool Once { get; init; }
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string? AfterResolved { get; init; }
    // Zero keeps legacy chase behaviour. Only ordinary data-backed actors
    // receive a start range. A target circle's effect radius is not its range.
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)]
    public double FieldStartRange { get; init; }
}
public sealed record CombatCover(CombatPoint Center, double Radius, double Height = 4);
/// <summary>E25: a status a monster action inflicts (TC Status id; 18 poison ticks, 2/3/1 stun/sleep/petrify incapacitate, 7 silence).</summary>
public sealed record AfflictionDefinition(int StatusId, string Name, double Seconds);
public sealed record PoisonEffectDefinition(string Id, int DamagePerTick = 30, double DurationSeconds = 15, double TickSeconds = 3,
    bool Removable = false, int StatusId = 0);
public sealed record AreaEffectDefinition(string Id, double DurationSeconds = 15, double Radius = 3,
    int DamagePerTick = 0, double TickSeconds = 3, double SlowMultiplier = 1, PoisonEffectDefinition? Poison = null);
public sealed record EnemyDefeatEffect(string? TargetEnemyId = null, double StunSeconds = 0,
    double VulnerabilitySeconds = 0, double DamageTakenMultiplier = 1, AreaEffectDefinition? Area = null);
public sealed record EnemyPhaseDefinition(string Id, double HealthFraction, IReadOnlyList<EnemyDefinition> Spawns,
    IReadOnlyList<EnemyAttackDefinition>? ReplaceAttacks = null);
public sealed record EnemyDefinition(string Id, string Name, CombatPoint Position, int MaxHealth = 600,
    bool IsBoss = false, int ExperienceReward = 30,
    string NativeModelPath = "chara/monster/m0001/obj/body/b0001/model/m0001b0001.mdl",
    IReadOnlyList<EnemyAttackDefinition>? Attacks = null, string SourceReference = "Original visual model; attack logic reconstructed.",
    IReadOnlyList<EnemyPhaseDefinition>? Phases = null, EnemyDefeatEffect? OnDefeat = null,
    string? ParentEnemyId = null, bool DespawnWithParent = false, int TargetPriority = 0,
    int NativeMaterialVariant = 1, double ModelScale = 1, double PursuitSpeed = 0, double MeleeReach = 1,
    bool Targetable = true, int Level = 0);
public sealed record EncounterDefinition(string Id, string Name, IReadOnlyList<EnemyDefinition> Enemies, int RecommendedRunLevel = 1,
    IReadOnlyList<PartyMechanicWave>? PartyMechanicWaves = null);

public sealed record CastSnapshot(string InstanceId, string AbilityId, string? TargetId,
    long StartedAt, long CompletesAt, int SourceActionId);
public sealed record ActorSnapshot(string Id, string RunId, string JobId, CombatPoint Position,
    int Health, int MaxHealth, int Mana, int MaxMana, int AstralFire, int UmbralIce, int UmbralHearts,
    int Polyglot, int AstralSoul, bool Paradox, bool Thunderhead, bool AutoCast, bool AutoPilot,
    string BurstPolicy, string? TargetId, CastSnapshot? Cast, IReadOnlyDictionary<string, int> Abilities,
    int Barrier, IReadOnlyList<string> UnsupportedAbilities, double MovementMultiplier = 1,
    IReadOnlyList<StatusSnapshot>? Statuses = null, long PolyglotProgressTicks = 0, int PolyglotMaximum = 1,
    int InstantCharges = 0, long MovementGraceUntil = 0, long LeyLinesUntil = 0, bool Firestarter = false,
    IReadOnlyDictionary<string, long>? AbilityCooldowns = null, long InstantUntil = 0,
    long SurecastUntil = 0, long LucidUntil = 0, long NextCastAt = 0,
    int ElementalMaximum = 0, bool EnochianEligible = false, bool EnochianActive = false,
    int UmbralHeartsMaximum = 0, int AstralSoulMaximum = 0, bool ParadoxEligible = false,
    bool TankStanceActive = false, long MitigationUntil = 0,
    IReadOnlyDictionary<string, RecastSnapshot>? SkillRecasts = null,
    CombatPoint? LeyLinesPosition = null, long? LeyLinesStartedAt = null,JumpSnapshot? Jump = null,
    bool JobWeaponReady = true, IReadOnlyDictionary<string, int>? SkillManaCosts = null,
    BardSongSnapshot? BardSong = null, ArrowChargeSnapshot? ArrowCharges = null,
    IReadOnlyDictionary<string, ResourceSnapshot>? Resources = null, IReadOnlyList<KitStatusSnapshot>? EffectStatuses = null,
    long AnimationLockUntil = 0, string? ComboLast = null, long ComboUntil = 0);
/// <summary>A generic job resource (gauge, stacks, marker) in the snapshot "resources" view.</summary>
public sealed record ResourceSnapshot(int Value, int Maximum);
/// <summary>A data-defined status (buff, debuff, DoT, HoT, shield) with its verbatim TC status name and id where known.</summary>
public sealed record KitStatusSnapshot(string Id, string Name, string SourceId, string AbilityId, long StartedAt, long ExpiresAt,
    int Stacks, int SourceStatusId, string TargetId);
public sealed record BardSongSnapshot(string AbilityId, long StartedAt, long ExpiresAt, long? LastRepertoireAt);
public sealed record ArrowChargeSnapshot(int Group, int Available, int Maximum, long NextChargeAt);
public sealed record RecastSnapshot(long StartedAt, long ReadyAt, bool Shared);
public sealed record StatusSnapshot(string Id, string SourceId, long ExpiresAt, int DamagePerTick, long NextTickAt,
    int? SourceStatusId = null, long? StartedAt = null);
public sealed record AreaSnapshot(string InstanceId, string SourceEnemyId, string EffectId, CombatPoint Origin,
    double Radius, long StartedAt, long ExpiresAt, int DamagePerTick, double SlowMultiplier);
public sealed record TelegraphSnapshot(string InstanceId, string EnemyId, string AttackId, string Shape,
    CombatPoint Origin, CombatPoint Direction, double Radius, double InnerRadius, double AngleDegrees,
    long StartedAt, long ResolvesAt)
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public IReadOnlyList<CombatCover>? Cover { get; init; }
}
public sealed record EnemySnapshot(string Id, string Name, CombatPoint Position, int Health, int MaxHealth,
    bool IsBoss, int ExperienceReward, string NativeModelPath, TelegraphSnapshot? Telegraph,
    string? ParentEnemyId = null, int TargetPriority = 0, long StunnedUntil = 0,
    long VulnerableUntil = 0, double DamageTakenMultiplier = 1,
    int NativeMaterialVariant = 1, double ModelScale = 1, string? EnmityTargetId = null, string? AttackTargetId = null,
    IReadOnlyDictionary<string, double>? EnmityByActor = null,bool Targetable = true);
public sealed record CombatEvent(long Sequence, long Tick, string Kind, string ActorId, string? TargetId,
    string? AbilityId, int Amount, int SourceActionId, string? InstanceId, string Detail = "",
    CombatPoint? Origin = null, CombatPoint? TargetPosition = null, long? CastStartedAt = null, long? ResolvesAt = null,
    TelegraphSnapshot? AttackFootprint = null, string? PresentationId = null);
public sealed record CombatSnapshot(long Tick, string EncounterId, IReadOnlyList<ActorSnapshot> Actors,
    IReadOnlyList<EnemySnapshot> Enemies, IReadOnlyList<CombatEvent> Events, bool EncounterComplete,
    IReadOnlyList<AreaSnapshot>? Areas = null, IReadOnlyList<PartyMechanicSnapshot>? PartyMechanics = null,
    LimitGaugeSnapshot? LimitBreak = null);
/// <summary>
/// The party limit gauge of this combat world (project balance rule, see LimitBreak.cs): <see cref="Value"/> units of
/// <see cref="UnitsPerBar"/> per bar, <see cref="Bars"/> bars for the party size, <see cref="BarsFilled"/> full bars.
/// <see cref="Abilities"/> lists each living member's limit breaks (TC Action rows) and whether each can fire now.
/// </summary>
public sealed record LimitGaugeSnapshot(int Value, int Maximum, int UnitsPerBar, int Bars, int BarsFilled, bool InCombat,
    IReadOnlyList<LimitAbilitySnapshot> Abilities, IReadOnlyList<string> AutoActorIds, string? LastUsedBy, string? LastAbilityId,
    long LastUsedAt);
public sealed record LimitAbilitySnapshot(string ActorId, string AbilityId, int Tier, int SourceActionId, bool Ready,
    double CastSeconds, double RangeMeters, double RadiusMeters, int Potency);
public sealed record CombatCommandResult(bool Accepted, string Reason);
/// <summary>SpecRotations (E22): the planner takes its damage choices from the job's spec rotation (data/jobs/spec-rotations) when one covers the level.</summary>
public sealed record CombatRules(double CastingMovementMultiplier = 0.45, bool MovementInterruptsHardcasts = false, bool SpecRotations = false,
    bool OriginalLimitBreak = false);

public interface ICombatGeometry
{
    bool CanStand(CombatPoint position);
    bool HasLineOfSight(CombatPoint from, CombatPoint to);
}

/// <summary>Result of one ground move: the new feet position (with Y), whether a wall stopped or deflected it, and whether it dropped off a ledge.</summary>
public readonly record struct CombatMove(CombatPoint Position, bool Moved, bool Blocked, bool Dropped);

/// <summary>
/// Geometry with ground height, walls with slide and paths (original PCB collision through <see cref="PcbCombatGeometry"/>).
/// CombatWorld uses it for every movement when present; plain <see cref="ICombatGeometry"/> keeps the flat 2D rule.
/// </summary>
public interface ICombatGeometry3D : ICombatGeometry
{
    /// <summary>Highest standable ground near the point: from 1 m above its Y down to 6 m below. Returns the point with that Y.</summary>
    bool TryGround(CombatPoint near, out CombatPoint grounded);
    /// <summary>Walk a grounded character horizontally by (dx,dz) metres: slides along walls, climbs steps, follows ground, may drop off ledges.</summary>
    CombatMove Move(CombatPoint from, double dx, double dz);
    /// <summary>Waypoints (excluding the start, ending near the goal) of a walkable route, or false when none is known.</summary>
    bool TryFindPath(CombatPoint from, CombatPoint to, List<CombatPoint> waypoints);
}

/// <summary>Marker: a flat 2D geometry that wants a blocked diagonal step retried along each axis (wall slide) instead of a dead stop.</summary>
public interface IPerAxisSlideGeometry : ICombatGeometry { }

public sealed class OpenCombatGeometry : ICombatGeometry
{
    public bool CanStand(CombatPoint position) => position.IsFinite && Math.Abs(position.X) < 10000 && Math.Abs(position.Z) < 10000;
    public bool HasLineOfSight(CombatPoint from, CombatPoint to) => CanStand(from) && CanStand(to);
}
