namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private readonly SortedDictionary<string, AreaState> areas = new(StringComparer.Ordinal);
    private long areaSequence;
    private uint encounterRandom = 0x9E3779B9;

    private void SpawnEnemy(EnemyDefinition definition, string spawnEvent = "enemy-spawned")
    {
        if (enemies.ContainsKey(definition.Id)) throw new ArgumentException("Duplicate dynamic enemy ID: " + definition.Id);
        if (!geometry.CanStand(definition.Position))
        {
            Emit("enemy-spawn-rejected", "world", definition.Id, null, 0, 0, null, "invalid-geometry");
            return;
        }
        enemies.Add(definition.Id, new EnemyState { Definition = definition, Position = Grounded(definition.Position),
            Health = definition.MaxHealth, NextAttackAt = Tick + 90 + enemies.Count * 13 });
        Emit(spawnEvent, "world", definition.Id, null, 0, 0, definition.Id, definition.ParentEnemyId ?? "");
    }

    private void CheckPhases(EnemyState enemy)
    {
        if (enemy.Health <= 0) return;
        foreach (var phase in (enemy.Definition.Phases ?? []).OrderByDescending(phase => phase.HealthFraction))
        {
            if (enemy.Health > enemy.Definition.MaxHealth * phase.HealthFraction || !enemy.TriggeredPhases.Add(phase.Id)) continue;
            foreach (var definition in phase.Spawns) SpawnEnemy(definition);
            if (phase.ReplaceAttacks is not null)
            {
                // Preserve an uninterrupted skill's clock and once-only status.
                // A newly introduced action (including a reused key with a different
                // action row) gets its own first-use delay, never a stale completion.
                var previous = enemy.AttackOverride ?? enemy.Definition.Attacks;
                if (enemy.SkillReadyAt.Count != 0 && SkillMode(phase.ReplaceAttacks))
                    foreach (var next in phase.ReplaceAttacks)
                    {
                        if (next.IsAuto) continue;
                        if (previous?.Any(old => !old.IsAuto && old.Id == next.Id &&
                            old.ActionId == next.ActionId && old.Once == next.Once) == true &&
                            enemy.SkillReadyAt.ContainsKey(next.Id)) continue;
                        enemy.SkillReadyAt[next.Id] = FirstSkillTick(next);
                    }
                enemy.AttackOverride = phase.ReplaceAttacks;
                enemy.AttackCounter = 0;
            }
            Emit("enemy-phase", enemy.Definition.Id, null, phase.Id, enemy.Health, 0, null);
        }
    }

    private void OnEnemyDefeated(EnemyState enemy)
    {
        if (enemy.Definition.OnDefeat is { } effect)
        {
            if (effect.TargetEnemyId is { } id && enemies.TryGetValue(id, out var target) && target.Health > 0)
            {
                target.FrozenUntil = Math.Max(target.FrozenUntil, Tick + Seconds(effect.StunSeconds));
                target.VulnerableUntil = Tick + Seconds(effect.VulnerabilitySeconds);
                target.DamageTakenMultiplier = effect.DamageTakenMultiplier;
                if (effect.StunSeconds > 0)
                {
                    castTrace?.Capture(this,target,"interrupt","linked-stun");
                    target.Telegraph = null; target.PendingAttack = null;
                    target.NextAttackAt = Math.Max(target.NextAttackAt, target.FrozenUntil);
                }
                Emit("enemy-linked-defeat", enemy.Definition.Id, target.Definition.Id, null, 0, 0, null, "stun-and-vulnerability");
            }
            if (effect.Area is { } area) CreateArea(enemy.Definition.Id, enemy.Position, area);
        }
        DespawnDependants(enemy.Definition.Id);
    }

    private void DespawnDependants(string parentId)
    {
        foreach (var child in enemies.Values.Where(child => child.Health > 0 && child.Definition.DespawnWithParent &&
                     child.Definition.ParentEnemyId == parentId).ToArray())
        {
            castTrace?.Capture(this,child,"removed","parent-defeated");
            child.Health = 0; child.Telegraph = null; child.PendingAttack = null; child.Dots.Clear();
            Emit("enemy-despawned", parentId, child.Definition.Id, null, 0, 0, null, "parent-defeated");
            DespawnDependants(child.Definition.Id);
        }
    }

    private static EnemyDefinition InstantiateSpawn(EnemyDefinition template, string scope, CombatPoint position, string ownerId)
    {
        var names = new Dictionary<string, string>(StringComparer.Ordinal);
        void Collect(EnemyDefinition enemy)
        {
            names[enemy.Id] = enemy.Id + ":" + scope;
            foreach (var phase in enemy.Phases ?? []) foreach (var child in phase.Spawns) Collect(child);
        }
        Collect(template);
        string? Map(string? id) => id is not null && names.TryGetValue(id, out var scoped) ? scoped : id;
        EnemyAttackDefinition CloneAttack(EnemyAttackDefinition attack) => attack with
        { SpawnOnResolve = attack.SpawnOnResolve is { } child ? Clone(child) : null };
        EnemyDefinition Clone(EnemyDefinition enemy) => enemy with
        {
            Id = Map(enemy.Id)!, ParentEnemyId = Map(enemy.ParentEnemyId),
            OnDefeat = enemy.OnDefeat is { } effect ? effect with { TargetEnemyId = Map(effect.TargetEnemyId) } : null,
            Phases = enemy.Phases?.Select(phase => phase with
            {
                Spawns = phase.Spawns.Select(Clone).ToArray(),
                ReplaceAttacks = phase.ReplaceAttacks?.Select(CloneAttack).ToArray()
            }).ToArray(),
            Attacks = enemy.Attacks?.Select(CloneAttack).ToArray()
        };
        var result = Clone(template);
        return result with { Position = position,
            ParentEnemyId = result.ParentEnemyId ?? (result.DespawnWithParent ? ownerId : null) };
    }

    private void CreateArea(string sourceEnemyId, CombatPoint origin, AreaEffectDefinition definition)
    {
        var id = encounterId + ":area:" + ++areaSequence;
        areas.Add(id, new AreaState { Id = id, SourceEnemyId = sourceEnemyId, Origin = origin, Definition = definition,
            StartedAt = Tick, ExpiresAt = Tick + Seconds(definition.DurationSeconds), NextTickAt = Tick + Seconds(definition.TickSeconds) });
        Emit("area-created", sourceEnemyId, null, definition.Id, 0, 0, id);
    }

    private void ApplyPoison(ActorState actor, string source, PoisonEffectDefinition definition)
    {
        if (definition.Removable && ConsumePaeanWard(actor,definition.Id)) return;
        var key = source + ":" + definition.Id;
        var next = actor.Poisons.TryGetValue(key, out var current) ? current.NextTickAt : Tick + Seconds(definition.TickSeconds);
        actor.Poisons[key] = new PoisonState(source, definition, Tick + Seconds(definition.DurationSeconds), next);
    }

    private void HurtActor(ActorState actor, string source, string effect, int amount, string instance, string eventKind = "status-hit")
    {
        if (actor.Health <= 0) return;
        amount = MitigatedDamage(actor, amount);
        var blocked = Math.Min(actor.Barrier, amount);
        actor.Barrier -= blocked;
        if (blocked > 0 && actor.Barrier == 0 && OptionalSage()) SageShieldBroken(actor);
        var damage = ClampToHealthFloor(actor, amount - blocked);
        FillLimitFromDamageTaken(actor, Math.Min(actor.Health, damage));
        actor.Health = Math.Max(0, actor.Health - damage);
        Emit(eventKind, source, actor.Id, effect, damage, 0, instance);
        if (actor.Health != 0) return;
        CancelCast(actor, "actor-downed"); actor.MoveInput = default;
        Emit("actor-downed", actor.Id, null, null, 0, 0, instance);
    }

    private int MitigatedDamage(ActorState actor,int amount,long? at=null,string? damageKind=null,bool basedOnMaxHp=false)
    {
        var armor=damageKind switch {"physical"=>actor.ArmorMultiplier*actor.PhysicalTaken,"magical"=>actor.MagicArmorMultiplier*actor.MagicalTaken,
            _=>(actor.ArmorMultiplier*actor.PhysicalTaken+actor.MagicArmorMultiplier*actor.MagicalTaken)*.5};
        var scaled = amount*(basedOnMaxHp ? 1 : actor.HealthScale)*armor*(actor.MitigationUntil>(at ?? Tick) ? 1-actor.DamageReduction : 1)*IncomingStatusFactor(actor,at ?? Tick);
        return scaled >= int.MaxValue ? int.MaxValue : (int)Math.Ceiling(scaled);
    }

    private void UpdatePoisons(ActorState actor)
    {
        foreach (var (id, poison) in actor.Poisons.ToArray())
        {
            if (poison.ExpiresAt < Tick) { actor.Poisons.Remove(id); continue; }
            if (poison.NextTickAt > Tick) continue;
            HurtActor(actor, poison.SourceId, poison.Definition.Id, poison.Definition.DamagePerTick, id + ":" + Tick);
            actor.Poisons[id] = poison with { NextTickAt = Tick + Seconds(poison.Definition.TickSeconds) };
        }
    }

    private void UpdateAreas()
    {
        foreach (var area in areas.Values.ToArray())
        {
            if (area.ExpiresAt < Tick)
            {
                areas.Remove(area.Id);
                Emit("area-expired", area.SourceEnemyId, null, area.Definition.Id, 0, 0, area.Id);
                continue;
            }
            foreach (var actor in actors.Values.Where(actor => actor.Health > 0 && actor.Position.Distance(area.Origin) <= area.Definition.Radius))
            {
                if (area.Definition.Poison is { } poison) ApplyPoison(actor, area.SourceEnemyId, poison);
                if (area.NextTickAt <= Tick && area.Definition.DamagePerTick > 0)
                    HurtActor(actor, area.SourceEnemyId, area.Definition.Id, area.Definition.DamagePerTick, area.Id + ":" + Tick);
            }
            if (area.NextTickAt <= Tick) area.NextTickAt = Tick + Seconds(area.Definition.TickSeconds);
        }
    }

    private double MovementMultiplier(ActorState actor)
    {
        if (IsBound(actor)) return 0;
        var terrain = areas.Values.Where(area => area.ExpiresAt >= Tick && actor.Position.Distance(area.Origin) <= area.Definition.Radius)
            .Select(area => area.Definition.SlowMultiplier).DefaultIfEmpty(1).Min();
        if (actor.Cast is null || actor.Cast.Instant || actor.MovementGraceUntil > Tick) return terrain;
        var coreMultiplier = actor.Abilities.Keys.Select(catalog.Ability)
            .Where(ability => ability.Category == Reimagined.Runs.AbilityCategory.Innate)
            .Select(ability => Gameplay.Number(ability, "castingMovementMultiplier"))
            .Where(multiplier => multiplier > 0)
            .DefaultIfEmpty(rules.CastingMovementMultiplier).Min();
        var casting = Gameplay.Number(actor.Cast.Ability, "castingMovementMultiplier", coreMultiplier);
        foreach (var id in actor.Abilities.Keys)
        {
            var passive = catalog.Ability(id);
            if (passive.UsesPassiveSlot) casting += Gameplay.Number(passive, "castingMovementMultiplierBonus");
        }
        return terrain * Math.Clamp(casting, 0.05, 1);
    }

    private int RandomIndex(int count)
    {
        encounterRandom ^= encounterRandom << 13; encounterRandom ^= encounterRandom >> 17; encounterRandom ^= encounterRandom << 5;
        return (int)(encounterRandom % count);
    }
    private static long Seconds(double value) => (long)Math.Ceiling(value * TicksPerSecond);
}
