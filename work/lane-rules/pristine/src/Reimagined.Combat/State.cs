using Reimagined.Runs;

namespace Reimagined.Combat;

internal sealed class ActorState
{
    public required string Id { get; init; }
    public int PartySlot { get; init; }
    public required string RunId { get; init; }
    public required string JobId { get; init; }
    public required string BuildId { get; set; }
    public int PermanentLevel { get; set; }
    /// <summary>Completed ability/trait gate quests at run entry (RunState.AbilityQuestsAtEntry).</summary>
    public IReadOnlySet<int> GateQuests { get; set; } = new HashSet<int>();
    public CombatPoint Position { get; set; }
    public long? JumpStartedAt { get; set; }
    public CombatPoint MoveInput { get; set; }
    public long LastMovedAt { get; set; } = -1;
    public NavState Nav { get; } = new();
    public Dictionary<string, PoisonState> Poisons { get; } = new(StringComparer.Ordinal);
    public StatusSnapshot? Bind { get; set; }
    public StatusSnapshot? PaeanWard { get; set; }
    public AbilityDefinition? PaeanWardAbility { get; set; }
    public int Health { get; set; } = 1000;
    public double WeaponMultiplier { get; init; } = 1;
    public bool JobWeaponReady { get; init; }
    public double ArmorMultiplier { get; init; } = 1;
    public double MagicArmorMultiplier { get; init; } = 1;
    public int MaxHealth { get; set; } = 1000;
    public int Mana { get; set; } = 10000;
    public int MaxMana { get; set; } = 10000;
    /// <summary>Generic job resources (gauges and stacks) by resource id; BLM's elements are views on this store.</summary>
    public SortedDictionary<string, int> Gauges { get; } = new(StringComparer.Ordinal);
    public int Gauge(string id) => Gauges.GetValueOrDefault(id);
    public void SetGauge(string id, int value) { if (value == 0) Gauges.Remove(id); else Gauges[id] = value; }
    public int AstralFire { get => Gauge("astralFire"); set => SetGauge("astralFire", value); }
    public int UmbralIce { get => Gauge("umbralIce"); set => SetGauge("umbralIce", value); }
    public int UmbralHearts { get => Gauge("umbralHearts"); set => SetGauge("umbralHearts", value); }
    public int Polyglot { get => Gauge("polyglot"); set => SetGauge("polyglot", value); }
    public int AstralSoul { get => Gauge("astralSoul"); set => SetGauge("astralSoul", value); }
    public bool Paradox { get => Gauge("paradox") > 0; set => SetGauge("paradox", value ? 1 : 0); }
    /// <summary>Generic statuses on this actor (buffs, HoTs, shields, stacks), keyed by status id.</summary>
    public SortedDictionary<string, KitStatus> Statuses { get; } = new(StringComparer.Ordinal);
    /// <summary>oGCD animation lock: no other action may start before this tick.</summary>
    public long AnimationLockUntil { get; set; }
    /// <summary>Charge pools by cooldown key (ability id or cooldown group): the tick at which every charge is back.</summary>
    public Dictionary<string, long> ChargesFullAt { get; } = new(StringComparer.Ordinal);
    /// <summary>Next periodic gauge generation tick per kit resource (data: generationSeconds).</summary>
    public Dictionary<string, long> GaugeGenerationAt { get; } = new(StringComparer.Ordinal);
    public string? LucidAbilityId { get; set; }
    public int LucidSourceAction { get; set; }
    public bool Thunderhead { get; set; }
    public bool Firestarter { get; set; }
    public StatusSnapshot? HawksEye { get; set; }
    public StatusSnapshot? RagingStrikes { get; set; }
    public double RagingStrikesMultiplier { get; set; } = 1;
    public BalladState? Song { get; set; }
    public long ArrowFullyRestoredAt { get; set; }
    public long ArrowAnimationLockUntil { get; set; }
    public int InstantCharges { get; set; }
    public long InstantUntil { get; set; }
    public long MovementGraceUntil { get; set; }
    public long SurecastUntil { get; set; }
    public long LucidUntil { get; set; }
    public long LucidNextTick { get; set; }
    public uint RandomState { get; set; } = 2166136261;
    public long PolyglotTicks { get; set; }
    public long NextCastAt { get; set; }
    public long HasteUntil { get; set; }
    public double HasteMultiplier { get; set; } = 1;
    public int Barrier { get; set; }
    public long BarrierUntil { get; set; }
    public double StanceEnmityMultiplier { get; set; } = 1;
    public double DamageReduction { get; set; }
    public long MitigationUntil { get; set; }
    public string? LastWeaponskill { get; set; }
    public long ComboUntil { get; set; }
    public long LeyLinesUntil { get; set; }
    public long LeyLinesStartedAt { get; set; }
    public CombatPoint LeyLinesPosition { get; set; }
    public bool AutoCast { get; set; } = true;
    /// <summary>Career setting (RunState.AutoLimitBreak, default on): this member may fire the party limit break automatically.</summary>
    public bool AutoLimitBreak { get; set; } = true;
    public bool AutoPilot { get; set; }
    public string BurstPolicy { get; set; } = "situational";
    public string? TargetId { get; set; }
    public string? PreferredTargetId { get; set; }
    public string? PullTargetId { get; set; }
    public long PullDeadline { get; set; }
    public long RegroupUntil { get; set; }
    public PendingCast? Cast { get; set; }
    public SortedDictionary<string, int> Abilities { get; set; } = new(StringComparer.Ordinal);
    public Dictionary<string, long> Cooldowns { get; } = new(StringComparer.Ordinal);
    public Dictionary<string, long> CooldownStarts { get; } = new(StringComparer.Ordinal);
    public long SharedRecastStartedAt { get; set; }

    public void StartCooldown(string abilityId, long tick, long duration)
    {
        CooldownStarts[abilityId] = tick;
        Cooldowns[abilityId] = tick + duration;
    }
    public long CastCounter { get; set; }
    /// <summary>Damage of this actor's most recent hit on any enemy (time-to-kill volley estimate).</summary>
    public int LastHitDamage { get; set; }
    /// <summary>E8 (ClientTimed.cs): automatic decisions become intents; the cast starts when the client's own request arrives.</summary>
    public bool ClientTimed { get; set; }
    public CastIntent? Intent { get; set; }
    public long IntentCounter { get; set; }
    /// <summary>E9 (ClientTimed.cs): per ability, consecutive client refusals and the tick until which the ability is not offered
    /// to the client again.</summary>
    public Dictionary<string, (int Count, long BlockedUntil)> ClientRefusals { get; } = new(StringComparer.Ordinal);
    /// <summary>E8 (AutoAttack.cs): next automatic auto-attack tick; 0 = not swinging.</summary>
    public long NextAutoAttackAt { get; set; }
}

/// <summary>E8: one automatic decision waiting for the client's request (ClientTimed.cs).</summary>
internal sealed record CastIntent(string Id, AbilityDefinition Ability, string? TargetId, long DecidedAt, long ExpiresAt);

internal sealed record PendingCast(string Id, AbilityDefinition Ability, string? TargetId,
    long StartedAt, long CompletesAt, int ManaCost, bool ConsumesHeart, bool Instant, bool UsesInstantCharge,
    CombatPoint StartPosition, CombatPoint? Destination, bool Manual);
/// <summary>A data-defined status instance; <see cref="Definition"/> is the applyStatus object from the ability data.</summary>
internal sealed class KitStatus
{
    public required string Id { get; init; }
    public required string SourceId { get; init; }
    public required string AbilityId { get; init; }
    public required System.Text.Json.JsonElement Definition { get; init; }
    public long StartedAt { get; init; }
    public long ExpiresAt { get; set; }
    public int Stacks { get; set; }
    public long NextTickAt { get; set; }
    public int TickPotency { get; init; }
}
internal sealed record DotState(string ActorId, string AbilityId, int Potency, long ExpiresAt, long NextTickAt);
internal sealed record PoisonState(string SourceId, PoisonEffectDefinition Definition, long ExpiresAt, long NextTickAt);
internal sealed class AreaState
{
    public required string Id { get; init; }
    public required string SourceEnemyId { get; init; }
    public required AreaEffectDefinition Definition { get; init; }
    public CombatPoint Origin { get; init; }
    public long StartedAt { get; init; }
    public long ExpiresAt { get; init; }
    public long NextTickAt { get; set; }
}

internal sealed class EnemyState
{
    public required EnemyDefinition Definition { get; init; }
    public bool Attackable => Health>0 && Definition.Targetable;
    public CombatPoint Position { get; set; }
    public NavState Nav { get; } = new();
    public int Health { get; set; }
    public long NextAttackAt { get; set; }
    public int AttackCounter { get; set; }
    public TelegraphSnapshot? Telegraph { get; set; }
    public EnemyAttackDefinition? PendingAttack { get; set; }
    public CombatPoint PendingTargetPosition { get; set; }
    public string? AttackTargetId { get; set; }
    public long FrozenUntil { get; set; }
    public long ControlImmuneUntil { get; set; }
    public int IceHits { get; set; }
    public long AddleUntil { get; set; }
    /// <summary>Reprisal (雪仇, TC Action 7535): this enemy deals 10% less damage until this tick.</summary>
    public long ReprisalUntil { get; set; }
    public long SleepUntil { get; set; }
    public Dictionary<string, int> IceHitsByActor { get; } = new(StringComparer.Ordinal);
    public Dictionary<string, long> BrittleByActor { get; } = new(StringComparer.Ordinal);
    public HashSet<string> TriggeredPhases { get; } = new(StringComparer.Ordinal);
    public IReadOnlyList<EnemyAttackDefinition>? AttackOverride { get; set; }
    public long VulnerableUntil { get; set; }
    public double DamageTakenMultiplier { get; set; } = 1;
    public Dictionary<string, DotState> Dots { get; } = new(StringComparer.Ordinal);
    /// <summary>Generic statuses on this enemy (DoTs, vulnerability), keyed by source actor and status id.</summary>
    public SortedDictionary<string, KitStatus> Statuses { get; } = new(StringComparer.Ordinal);
    public Dictionary<string, double> Enmity { get; } = new(StringComparer.Ordinal);
    /// <summary>Recent friendly damage (tick, HP removed) for the rolling time-to-kill estimate.</summary>
    public Queue<(long Tick, int Amount)> DamageSamples { get; } = new();
}
