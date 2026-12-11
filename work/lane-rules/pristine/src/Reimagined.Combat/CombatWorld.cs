using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>Serial authoritative combat simulation. The host owns sessions, progression and persistence.</summary>
public sealed partial class CombatWorld
{
    public const int TicksPerSecond = 60;
    private readonly SkillCatalog catalog;
    private readonly ICombatGeometry geometry;
    private readonly ICombatGeometry3D? terrain;
    private readonly CombatRules rules;
    private readonly SortedDictionary<string, ActorState> actors = new(StringComparer.Ordinal);
    private readonly SortedDictionary<string, EnemyState> enemies = new(StringComparer.Ordinal);
    private readonly List<CombatEvent> events = [];
    private long sequence;
    private string encounterId = "";

    public CombatWorld(SkillCatalog catalog, EncounterDefinition? encounter = null, ICombatGeometry? geometry = null,
        CombatRules? rules = null)
    {
        this.catalog = catalog;
        this.geometry = geometry ?? new OpenCombatGeometry();
        terrain = this.geometry as ICombatGeometry3D;
        this.rules = rules ?? new CombatRules();
        if (!double.IsFinite(this.rules.CastingMovementMultiplier) || this.rules.CastingMovementMultiplier <= 0 ||
            this.rules.CastingMovementMultiplier > 1) throw new ArgumentException("Invalid casting movement policy.");
        if (encounter is not null) SpawnEncounter(encounter);
    }

    public long Tick { get; private set; }
    public int NextPartySlot => Enumerable.Range(0,actors.Count+1).Except(actors.Values.Select(a=>a.PartySlot)).First();

    public void AddActor(string actorId, RunState run, CombatPoint position, bool autoPilot = false, int bonusHealth = 0,
        int weaponPower=0,int physicalDefense=0,int magicalDefense=0,bool jobWeaponReady=true)
    {
        if (string.IsNullOrWhiteSpace(actorId) || actors.ContainsKey(actorId)) throw new ArgumentException("Duplicate or empty actor ID.");
        if (run.Phase != RunPhase.Active || !geometry.CanStand(position) || bonusHealth is < 0 or > 10000 || weaponPower is <0 or >1000 ||
            physicalDefense<0 || magicalDefense<0)
            throw new ArgumentException("Invalid active run, spawn point or health bonus.");
        var build = catalog.Build(run.BuildId);
        var actor = new ActorState
        {
            Id = actorId, RunId = run.Id, JobId = run.JobId, BuildId = run.BuildId, JobWeaponReady=jobWeaponReady,
            PartySlot = NextPartySlot,
            PermanentLevel = run.PermanentLevelAtEntry, GateQuests = run.AbilityQuestsAtEntry, Position = Grounded(position),
            AutoPilot = autoPilot, BurstPolicy = NormalizeBurstPolicy(build.BurstPolicy), AutoLimitBreak = run.AutoLimitBreak ?? true,
            Health = 1000 + bonusHealth, MaxHealth = 1000 + bonusHealth,
            WeaponMultiplier = 1.0+Math.Max(0,weaponPower-8)*0.01,
            ArmorMultiplier=1-Math.Min(0.4,physicalDefense/(1000.0+physicalDefense)),
            MagicArmorMultiplier=1-Math.Min(0.4,magicalDefense/(1000.0+magicalDefense))
        };
        foreach (var character in run.Id + ":" + actorId) actor.RandomState = (actor.RandomState ^ character) * 16777619;
        if (actor.RandomState == 0) actor.RandomState = 1;
        actors.Add(actorId, actor);
        SyncLoadout(actorId, run);
        if (actor.JobWeaponReady)
            actor.StanceEnmityMultiplier = Acquired(actor).Select(skill => Gameplay.Number(skill, "stanceEnmityMultiplier", 1)).DefaultIfEmpty(1).Max();
        Emit("actor-added", actorId, null, null, 0, 0, null);
    }

    public void SyncLoadout(string actorId, RunState run)
    {
        var actor = RequireActor(actorId);
        if (actor.RunId != run.Id || actor.JobId != run.JobId || actor.PermanentLevel != run.PermanentLevelAtEntry)
            throw new ArgumentException("A loadout update cannot replace the actor's permanent job or run.");
        foreach (var (id, rank) in run.Abilities)
        {
            var ability = catalog.Ability(id);
            if (ability.MinPermanentLevel > actor.PermanentLevel || rank < 1 || rank > ability.MaxRank ||
                (ability.RequiredQuestId != 0 && !run.AbilityQuestsAtEntry.Contains(ability.RequiredQuestId)) ||
                !catalog.Job(actor.JobId).CanUseClassSkill(ability))
                throw new ArgumentException($"Illegal acquired ability {id}.");
        }
        actor.Abilities = new SortedDictionary<string, int>(run.Abilities, StringComparer.Ordinal);
        // A limit break is a party action outside the loadout: a draft during its cast does not interrupt it.
        if (actor.Cast is not null && actor.Cast.Ability.Category != AbilityCategory.Limit &&
            !actor.Abilities.ContainsKey(actor.Cast.Ability.Id)) CancelCast(actor, "loadout-changed");
        Emit("loadout-updated", actorId, null, null, actor.Abilities.Count, 0, null);
    }

    public void RemoveActor(string actorId)
    {
        var actor = RequireActor(actorId);
        CancelCast(actor, "actor-removed");
        actors.Remove(actorId);
        foreach (var enemy in enemies.Values)
        {
            enemy.Dots.Remove(actorId);
            enemy.Enmity.Remove(actorId);
            enemy.IceHitsByActor.Remove(actorId);
            enemy.BrittleByActor.Remove(actorId);
        }
        Emit("actor-removed", actorId, null, null, 0, 0, null);
    }

    public void SetAutoPilot(string actorId, bool enabled)
    {
        var actor = RequireActor(actorId);
        if (actor.AutoPilot && !enabled)
        {
            actor.PullTargetId = null;
            actor.RegroupUntil = 0;
            actor.MoveInput = default;
        }
        actor.AutoPilot = enabled;
    }
    public void SetAutoCast(string actorId, bool enabled) => RequireActor(actorId).AutoCast = enabled;
    public void SetBurstPolicy(string actorId, string policy) => RequireActor(actorId).BurstPolicy = NormalizeBurstPolicy(policy);

    public CombatCommandResult SetTarget(string actorId, string? targetId)
    {
        var actor = RequireActor(actorId);
        if (targetId is not null && (!enemies.TryGetValue(targetId, out var target) || !target.Attackable))
            return new(false, "invalid-living-target");
        actor.PreferredTargetId = targetId;
        actor.TargetId = targetId;
        Emit("target-selected", actorId, targetId, null, 0, 0, null);
        return new(true, "accepted");
    }

    public void SetMoveInput(string actorId, double x, double z)
    {
        if (!double.IsFinite(x) || !double.IsFinite(z)) throw new ArgumentException("Movement must be finite.");
        var length = Math.Sqrt(x * x + z * z);
        RequireActor(actorId).MoveInput = new CombatPoint(x / Math.Max(1, length), z / Math.Max(1, length));
    }

    public CombatCommandResult Jump(string actorId)
    {
        var actor=RequireActor(actorId);
        if(actor.Health<=0) return new(false,"actor-defeated");
        if(IsBound(actor)) return new(false,"bound");
        if(FootJump.Airborne(actor.JumpStartedAt,Tick)) return new(false,"already-airborne");
        actor.JumpStartedAt=Tick;
        return new(true,"accepted");
    }

    public void EndJumps()
    {
        foreach(var actor in actors.Values) actor.JumpStartedAt=null;
    }

    public void SpawnEncounter(EncounterDefinition encounter)
    {
        if (string.IsNullOrWhiteSpace(encounter.Id) || encounter.Enemies.Count == 0) throw new ArgumentException("An encounter needs enemies.");
        if (encounter.Enemies.Select(enemy => enemy.Id).Distinct(StringComparer.Ordinal).Count() != encounter.Enemies.Count)
            throw new ArgumentException("Duplicate enemy IDs.");
        var reservedIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var definition in encounter.Enemies) ValidateEnemyDefinition(definition, 0, reservedIds);
        foreach (var definition in encounter.Enemies)
        {
            if (definition.MaxHealth <= 0 || definition.ExperienceReward < 0 || !geometry.CanStand(definition.Position))
                throw new ArgumentException("Invalid enemy data.");
            foreach (var attack in definition.Attacks ?? [])
                if (attack.TelegraphSeconds <= 0 || attack.RecoverySeconds <= 0 || attack.Radius <= 0 ||
                    attack.Damage < 0 || attack.InnerRadius < 0 || attack.InnerRadius >= attack.Radius ||
                    !double.IsFinite(attack.KnockbackMeters) || attack.KnockbackMeters < 0 ||
                    !new[] { "physical", "magical" }.Contains(attack.DamageKind) ||
                    !new[] { "circle", "cone", "donut", "line", "single" }.Contains(attack.Shape))
                    throw new ArgumentException("Invalid readable attack definition.");
        }
        ResetPartyMechanics(encounter);
        foreach (var actor in actors.Values) CancelCast(actor, "encounter-changed");
        enemies.Clear();
        foreach (var actor in actors.Values)
        {
            actor.PreferredTargetId = null;
            actor.TargetId = null;
            actor.PullTargetId = null;
            actor.RegroupUntil = 0;
            actor.Nav.Reset();
        }
        areas.Clear();
        encounterId = encounter.Id;
        foreach (var definition in encounter.Enemies) SpawnEnemy(definition);
        Emit("encounter-started", "world", null, null, enemies.Count, 0, encounter.Id);
    }

    public CombatCommandResult RequestAbility(string actorId, string abilityId, string? targetId = null,
        CombatPoint? destination = null)
    {
        var actor = RequireActor(actorId);
        if (!actor.Abilities.ContainsKey(abilityId)) return new(false, "ability-not-acquired");
        var ability = catalog.Ability(abilityId);
        return BeginAbility(actor, ability, targetId, destination, true);
    }

    public void Advance(int ticks = 1)
    {
        if (ticks < 0 || ticks > 36000) throw new ArgumentOutOfRangeException(nameof(ticks));
        for (var count = 0; count < ticks; count++)
        {
            Tick++;
            UpdatePartyAssignments();
            foreach (var actor in actors.Values)
            {
                if (actor.Health <= 0) continue;
                if (actor.AutoPilot) ThinkMovement(actor);
                Move(actor);
                UpdateResources(actor);
                UpdateSong(actor);
                UpdatePoisons(actor);
                if (actor.Health <= 0) continue;
                if (actor.Cast is not null && actor.Cast.CompletesAt <= Tick) ResolveCast(actor);
                if (actor.Intent is not null) ExpireIntent(actor);                  // E8 ClientTimed.cs
                UpdateAutoAttack(actor);                                             // E8 AutoAttack.cs (opt-in, off by default)
                if (actor.AutoCast && actor.JobWeaponReady && actor.Intent is null)
                {
                    AutoDecide(() =>
                    {
                        ProtectAgainstWarnings(actor);
                        if (actor.Cast is null && actor.NextCastAt <= Tick && !TryAutoLimitBreak(actor)) PlanCast(actor);
                        return true;
                    });
                }
            }
            ResolvePartyMechanics();
            UpdateLimitGauge();
            UpdateAreas();
            foreach (var enemy in enemies.Values.ToArray())
            {
                if (enemy.Health <= 0) continue;
                UpdateDots(enemy);
                if (enemy.Health > 0) UpdateEnemy(enemy);
            }
        }
    }

    public CombatSnapshot Snapshot() => new(Tick, encounterId,
        actors.Values.Select(actor => new ActorSnapshot(actor.Id, actor.RunId, actor.JobId, actor.Position,
            actor.Health, actor.MaxHealth, actor.Mana, actor.MaxMana, actor.AstralFire, actor.UmbralIce,
            actor.UmbralHearts, actor.Polyglot, actor.AstralSoul, actor.Paradox, actor.Thunderhead,
            actor.AutoCast, actor.AutoPilot, actor.BurstPolicy, actor.TargetId,
            actor.Cast is null ? null : new CastSnapshot(actor.Cast.Id, actor.Cast.Ability.Id, actor.Cast.TargetId,
                actor.Cast.StartedAt, actor.Cast.CompletesAt, SourceAction(actor.Cast.Ability)),
            new SortedDictionary<string, int>(actor.Abilities, StringComparer.Ordinal), actor.Barrier,
            actor.Abilities.Keys.Where(id => !Gameplay.Supported(catalog.Ability(id))).ToArray(), MovementMultiplier(actor),
            ActorStatuses(actor),
            actor.PolyglotTicks, PolyglotMaximum(actor), actor.InstantCharges, actor.MovementGraceUntil,
            actor.LeyLinesUntil, actor.Firestarter, new SortedDictionary<string, long>(actor.Cooldowns, StringComparer.Ordinal),
            actor.InstantUntil, actor.SurecastUntil, actor.LucidUntil, actor.NextCastAt, ElementalMaximum(actor),
            EnochianEligible(actor), EnochianActive(actor), HeartsMaximum(actor), SoulMaximum(actor), ParadoxEligible(actor),
            actor.StanceEnmityMultiplier > 1, actor.MitigationUntil, SkillRecasts(actor),
            actor.LeyLinesUntil > Tick ? actor.LeyLinesPosition : null,
            actor.LeyLinesUntil > Tick ? actor.LeyLinesStartedAt : null,
            actor.Health>0 ? FootJump.At(actor.JumpStartedAt,Tick) : null,actor.JobWeaponReady,SkillManaCosts(actor),
            SongView(actor), ArrowView(actor),
            /* job-engine hook: generic resources, statuses, weaving and combo state */
            ResourceView(actor), EffectStatusView(actor), actor.AnimationLockUntil, actor.LastWeaponskill, actor.ComboUntil)).ToArray(),
        enemies.Values.Select(SnapshotEnemy).ToArray(), events.ToArray(),
        enemies.Count > 0 && enemies.Values.All(enemy => enemy.Health <= 0) && pendingWaves.Count == 0 && activeObligations.Count == 0 &&
        (!hasPartyMechanics || actors.Values.Any(a=>a.Health>0)),
        areas.Values.Select(area => new AreaSnapshot(area.Id, area.SourceEnemyId, area.Definition.Id, area.Origin,
            area.Definition.Radius, area.StartedAt, area.ExpiresAt, area.Definition.DamagePerTick, area.Definition.SlowMultiplier)).ToArray(),
        PartyMechanicSnapshots(), LimitView());

    private EnemySnapshot SnapshotEnemy(EnemyState enemy)
    {
        var leader = enemy.Definition.Targetable ? EnmityTarget(enemy) : null;
        var enmity = leader == null ? null : actors.Values.Where(actor => actor.Health > 0)
            .ToDictionary(actor => actor.Id, actor => enemy.Enmity.GetValueOrDefault(actor.Id), StringComparer.Ordinal);
        return new EnemySnapshot(enemy.Definition.Id, enemy.Definition.Name, enemy.Position,
            enemy.Health, enemy.Definition.MaxHealth, enemy.Definition.IsBoss, enemy.Definition.ExperienceReward,
            enemy.Definition.NativeModelPath, enemy.Telegraph, enemy.Definition.ParentEnemyId, enemy.Definition.TargetPriority,
            enemy.FrozenUntil, enemy.VulnerableUntil, enemy.VulnerableUntil > Tick ? enemy.DamageTakenMultiplier : 1,
            enemy.Definition.NativeMaterialVariant, enemy.Definition.ModelScale, leader?.Id,
            enemy.Attackable && enemy.Telegraph != null ? enemy.AttackTargetId : null, enmity, enemy.Definition.Targetable);
    }

    private ActorState RequireActor(string id) => actors.GetValueOrDefault(id) ?? throw new ArgumentException("Unknown combat actor.");

    private bool IsBound(ActorState actor) => actor.Health > 0 && actor.Bind?.ExpiresAt > Tick;

    private IReadOnlyList<StatusSnapshot> ActorStatuses(ActorState actor)
    {
        var poisons = actor.Poisons.Values.Select(poison => new StatusSnapshot(poison.Definition.Id, poison.SourceId,
            poison.ExpiresAt, poison.Definition.DamagePerTick, poison.NextTickAt));
        var statuses = poisons.ToList();
        if (IsBound(actor)) statuses.Add(actor.Bind!);
        if (actor.Health > 0 && actor.PaeanWard is { } ward && ward.ExpiresAt > Tick) statuses.Add(ward);
        if (actor.HawksEye is { } eye && eye.ExpiresAt > Tick) statuses.Add(eye);
        if (actor.RagingStrikes is { } raging && raging.ExpiresAt > Tick) statuses.Add(raging);
        if (SongAura(actor) is { } singer)
        {
            var song = singer.Song!;
            statuses.Add(new("mages-ballad",singer.Id,song.ExpiresAt,0,0,(int)Gameplay.Number(song.Ability,"sourceStatusId"),song.StartedAt));
        }
        return statuses;
    }

    private Dictionary<string, RecastSnapshot> SkillRecasts(ActorState actor)
    {
        var result = new Dictionary<string, RecastSnapshot>(StringComparer.Ordinal);
        foreach (var ability in Acquired(actor))
        {
            var shared = Gameplay.UsesSharedRecast(ability);
            if (!Gameplay.Supported(ability)) continue;
            if (!shared && !ability.UsesActiveSlot && ability.Category != AbilityCategory.Tactical) continue;
            var personalEnd = actor.Cooldowns.GetValueOrDefault(ability.Id);
            if (Gameplay.Number(ability,"arrowChargeGroup") > 0)
            {
                var charges = ArrowPool(actor,ability);
                result[ability.Id] = charges.Available > 0 ? new(0,0,false) :
                    new(charges.NextChargeAt-Seconds(Gameplay.Number(ability,"chargeSeconds")),charges.NextChargeAt,false);
                continue;
            }
            result[ability.Id] = shared && actor.NextCastAt >= personalEnd
                ? new(actor.SharedRecastStartedAt, actor.NextCastAt, true)
                : new(actor.CooldownStarts.GetValueOrDefault(ability.Id), personalEnd, false);
        }
        return result;
    }

    private void Emit(string kind, string actor, string? target, string? ability, int amount,
        int sourceAction, string? instance, string detail = "", long? castStartedAt = null, long? resolvesAt = null,
        TelegraphSnapshot? attackFootprint = null, string? presentationId = null)
    {
        CombatPoint? Position(string? id) => id is not null && actors.TryGetValue(id, out var person) ? person.Position :
            id is not null && enemies.TryGetValue(id, out var enemy) ? enemy.Position : null;
        if (kind == "cast-started" && actors.TryGetValue(actor, out var caster) && caster.Cast is { } cast)
        { castStartedAt = cast.StartedAt; resolvesAt = cast.CompletesAt; }
        events.Add(new CombatEvent(++sequence, Tick, kind, actor, target, ability, amount, sourceAction, instance, detail,
            Position(actor), Position(target), castStartedAt, resolvesAt, attackFootprint, presentationId));
        if (events.Count > 1024) events.RemoveRange(0, events.Count - 1024);
    }

    private static string NormalizeBurstPolicy(string policy) => policy.ToLowerInvariant() switch
    {
        "cd" or "cooldown" or "immediate" => "cooldown",
        "manual" => "manual",
        "situational" or "contextual" => "situational",
        _ => throw new ArgumentException("Unknown burst policy.")
    };

    private static int SourceAction(AbilityDefinition ability) => ability.SourceActionIds.FirstOrDefault();
    private static CombatPoint Direction(CombatPoint from, CombatPoint to)
    {
        var distance = from.Distance(to);
        return distance < 0.0001 ? new(1, 0) : new((to.X - from.X) / distance, (to.Z - from.Z) / distance);
    }

    private void Move(ActorState actor)
    {
        var input = actor.MoveInput;
        if (input.X == 0 && input.Z == 0) return;
        var speed = OnFootSpeed * MovementMultiplier(actor);
        if (speed == 0) return;
        if (!TryStep(actor.Position, input.X * speed / TicksPerSecond, input.Z * speed / TicksPerSecond, out var next)) return;
        actor.Position = next;
        actor.LastMovedAt = Tick;
        if (actor.Cast is not null && !actor.Cast.Instant && actor.MovementGraceUntil <= Tick &&
            (rules.MovementInterruptsHardcasts || Gameplay.Flag(actor.Cast.Ability, "requiresStationaryCast"))) CancelCast(actor, "movement");
    }

    private void CancelCast(ActorState actor, string reason)
    {
        if (actor.Cast is null) return;
        var cast = actor.Cast;
        actor.Cast = null;
        actor.NextCastAt = Math.Min(actor.NextCastAt, Tick + 6);
        Emit("cast-cancelled", actor.Id, cast.TargetId, cast.Ability.Id, 0, SourceAction(cast.Ability), cast.Id, reason,
            cast.StartedAt, cast.CompletesAt);
    }

    private void UpdateResources(ActorState actor)
    {
        if (Tick % (3 * TicksPerSecond) == 0 && actor.Mana < actor.MaxMana)
            actor.Mana = Math.Min(actor.MaxMana, actor.Mana + catalog.Job(actor.JobId).ManaPerThreeSeconds);
        if (actor.BarrierUntil <= Tick) actor.Barrier = 0;
        if (actor.InstantUntil <= Tick) actor.InstantCharges = 0;
        if (actor.LucidUntil >= Tick && actor.LucidNextTick > 0 && actor.LucidNextTick <= Tick)
        {
            actor.LucidNextTick = Tick + 180;
            if (actor.AstralFire == 0)
            {
                actor.Mana = Math.Min(actor.MaxMana, actor.Mana + 550);
                Emit("resource-gained", actor.Id, null, actor.LucidAbilityId, 550, actor.LucidSourceAction, null); // job-engine: no ids in code
            }
        }
        if (actor.Polyglot < PolyglotMaximum(actor) && EnochianActive(actor))
        {
            actor.PolyglotTicks++;
            var polyglot = ResourceAbility(actor, "polyglot")!; // job-engine: resource from data
            var interval = (long)(Gameplay.Number(polyglot, "generationSeconds", 30) * TicksPerSecond);
            if (actor.PolyglotTicks >= interval)
            {
                actor.PolyglotTicks -= interval;
                actor.Polyglot++;
                Emit("resource-gained", actor.Id, null, polyglot.Id, 1, 0, null);
            }
        }
        UpdateKit(actor); // job-engine hook: generic statuses, HoTs/DoTs, charges
    }

    private void DamageEnemy(EnemyState enemy, ActorState actor, AbilityDefinition ability, int damage, string instance,
        long? castStartedAt = null, long? resolvesAt = null)
    {
        if (!enemy.Attackable) return;
        damage = Math.Max(0, damage);
        if (enemy.VulnerableUntil > Tick) damage = (int)Math.Min(int.MaxValue, Math.Round(damage * enemy.DamageTakenMultiplier));
        if (damage > 0) enemy.SleepUntil = 0;
        enemy.Enmity[actor.Id] = enemy.Enmity.GetValueOrDefault(actor.Id) +
            damage * actor.StanceEnmityMultiplier * Gameplay.Number(ability, "enmityMultiplier", 1);
        var dealt = Math.Min(enemy.Health, damage);
        enemy.Health = Math.Max(0, enemy.Health - damage);
        RecordDamageSample(enemy, actor, dealt);
        if (ability.Category != AbilityCategory.Limit) FillLimitFromDamageDealt(enemy, dealt);
        Emit("damage", actor.Id, enemy.Definition.Id, ability.Id, damage, SourceAction(ability), instance,
            castStartedAt: castStartedAt, resolvesAt: resolvesAt);
        if (enemy.Health != 0) { CheckPhases(enemy); return; }
        enemy.Telegraph = null;
        enemy.PendingAttack = null;
        enemy.Dots.Clear();
        Emit("enemy-defeated", actor.Id, enemy.Definition.Id, ability.Id,
            enemy.Definition.ExperienceReward, SourceAction(ability), instance, enemy.Definition.IsBoss ? "boss" : "enemy");
        OnEnemyDefeated(enemy);
    }
}
