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
    /// <summary>E23 raise prompt: a raise cast on an actor in CombatWorld.RaiseNeedsAccept waits here (HP to give, raiser, ability) for the accept.</summary>
    public int PendingRaiseHealth { get; set; }
    public string? PendingRaiseBy { get; set; }
    public string? PendingRaiseAbility { get; set; }
    /// <summary>Completed ability/trait gate quests at run entry (RunState.AbilityQuestsAtEntry).</summary>
    public IReadOnlySet<int> GateQuests { get; set; } = new HashSet<int>();
    public CombatPoint Position { get; set; }
    public long? JumpStartedAt { get; set; }
    public CombatPoint MoveInput { get; set; }
    /// <summary>E22 (S152 review P7): this walk refuses a terrain step that drops more than <see cref="CombatWorld.NoDropFall"/> m (field companions).</summary>
    public bool NoDrop { get; set; }
    public long LastMovedAt { get; set; } = -1;
    public NavState Nav { get; } = new();
    public Dictionary<string, PoisonState> Poisons { get; } = new(StringComparer.Ordinal);
    public StatusSnapshot? Bind { get; set; }
    /// <summary>E25 monster-skill statuses by TC Status id (stun/sleep/petrify/silence/slow/heavy/blind/paralysis/accuracy down).</summary>
    public Dictionary<int, StatusSnapshot> Afflictions { get; } = new();
    public StatusSnapshot? PaeanWard { get; set; }
    public AbilityDefinition? PaeanWardAbility { get; set; }
    public int Health { get; set; } = 1000;
    /// <summary>Weapon power multiplier (gear). <see cref="WeaponMultiplier"/> is what every damage/heal site reads.</summary>
    public double BaseWeaponMultiplier { get; init; } = 1;
    /// <summary>E21 original-front-class-output-parity-v1 (implementation_choice): per-job field output factor (data/original-client/field-output-parity.json).</summary>
    public double ParityScale { get; set; } = 1;
    /// <summary>E21 original-front-weakness-output-v1 (implementation_choice): 衰弱 43 = 0.75, 瀕死 44 = 0.5 of damage and heal output.</summary>
    public double ConditionScale { get; set; } = 1;
    /// <summary>E21 original-front-player-stats-v1: the player's gear/attribute output relative to the at-level reference (PlayerStatPipeline).</summary>
    public double StatScale { get; set; } = 1;
    /// <summary>E21 original-front-player-stats-v1: incoming physical / magical damage factor from Defense / Magic Defense (1 = none).</summary>
    public double PhysicalTaken { get; set; } = 1;
    public double MagicalTaken { get; set; } = 1;
    /// <summary>E21: the max HP the content was tuned against (1000 + gear), fixed at the first <see cref="CombatWorld.SetRealMaxHealth"/>.</summary>
    public double TunedMaxHealth { get; set; }
    public double WeaponMultiplier => BaseWeaponMultiplier * ParityScale * ConditionScale * StatScale;
    public bool JobWeaponReady { get; init; }
    public double ArmorMultiplier { get; init; } = 1;
    public double MagicArmorMultiplier { get; init; } = 1;
    public int MaxHealth { get; set; } = 1000;
    /// <summary>
    /// E21 original-front-player-hp-v2: the actor's real (original-formula) max HP over the max HP the content was tuned against
    /// (1000 + gear). Every incoming damage and every potency heal is multiplied by it, so content tuned for the old scale keeps
    /// its hits-to-down while the numbers shown are the original scale. 1 = unchanged (all older paths).
    /// </summary>
    public double HealthScale { get; set; } = 1;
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
    public long LastHitAt { get; set; } = -1;          // E19 elemental-overkill-guard-v3
    public long OverkillHeldSince { get; set; } = -1;   // E19 elemental-overkill-guard-v3
    /// <summary>E8 (ClientTimed.cs): automatic decisions become intents; the cast starts when the client's own request arrives.</summary>
    public bool ClientTimed { get; set; }
    /// <summary>E24 timing audit item 5: the run carries the original kit (no Roguelike passives touch cast times), copied in SyncLoadout.</summary>
    public bool OriginalKit { get; set; }
    /// <summary>E24 timing audit item 5: the spell/skill-speed GCD factor (PlayerStatPipeline, (1000 - floor(130 (speed - SUB) / DIV)) / 1000)
    /// applied to GCD and cast lengths; 1 when no stats were sent (AI companions at level-typical substats).</summary>
    public double SpeedFactor { get; set; } = 1;
    public CastIntent? Intent { get; set; }
    public long IntentCounter { get; set; }
    /// <summary>E9 (ClientTimed.cs): per ability, consecutive client refusals and the tick until which the ability is not offered
    /// to the client again.</summary>
    public Dictionary<string, (int Count, long BlockedUntil)> ClientRefusals { get; } = new(StringComparer.Ordinal);
    /// <summary>E10 (ClientTimed.cs, rule client-refusal-lockout-v2): the same per enemy target (the client's 「看不到目標。」 is
    /// about the target, not the ability).</summary>
    public Dictionary<string, (int Count, long BlockedUntil)> ClientTargetRefusals { get; } = new(StringComparer.Ordinal);
    /// <summary>E10 (rule client-cast-retarget-v1): the running client-timed cast lost its target and resolves without effect.</summary>
    public bool CastFizzles { get; set; }
    /// <summary>E11 (rule original-front-manual-move-v1, client-timed actors only): the human walks by itself (its own client's
    /// position reports); until this tick the planners treat the actor as moving (instants only, no hard-cast intent).</summary>
    public long ClientWalkUntil { get; set; }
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
    /// <summary>E25 cooldown selection: next tick each skill (by attack id) may start; filled when the enemy first acts.</summary>
    public Dictionary<string, long> SkillReadyAt { get; } = new(StringComparer.Ordinal);
    public TelegraphSnapshot? Telegraph { get; set; }
    public bool UsesFieldRange(EnemyAttackDefinition attack) =>
        AttackOverride == null && !Definition.IsBoss && Definition.PursuitSpeed > 0 &&
        attack.FieldStartRange is > 0 and <= 60 && attack.ActionId > 0 && !attack.IsAuto && !attack.RandomTarget;

    // Capture the rules of this cast, not those of a new phase installed during windup.
    // Every interruption or completion clears PendingAttack and its range together.
    private EnemyAttackDefinition? pendingAttack;
    public double PendingFieldRange { get; private set; }
    public EnemyAttackDefinition? PendingAttack
    {
        get => pendingAttack;
        set
        {
            pendingAttack = value;
            PendingFieldRange = value is not null && UsesFieldRange(value) ? value.FieldStartRange : 0;
        }
    }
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
