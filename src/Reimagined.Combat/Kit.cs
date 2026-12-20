using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// Generic, data-driven job mechanics: per-level values, GCD/oGCD timing with animation lock, charges and shared cooldown
/// groups, combo chains, gauges, statuses (buffs, debuffs, DoTs, HoTs, shields, stacks), positionals, procs, tank/healer
/// duties (provoke, shirk, interrupt, stun, raise). Every rule reads gameplay keys; no ability ids appear here.
/// Legacy data that does not use these keys behaves exactly as before (verified by the golden trace comparison).
/// </summary>
public sealed partial class CombatWorld
{
    // ---------- per-level values ----------

    /// <summary>A gameplay number at the actor's level: the job's TC level table when bound, else the flat catalog value.</summary>
    private double Value(ActorState actor, AbilityDefinition ability, string key, double fallback = 0) =>
        catalog.TryLevelValue(actor.JobId, ability.Id, key, actor.PermanentLevel, out var value) ? value : Gameplay.Number(ability, key, fallback);

    // ---------- timing ----------

    private static bool IsOffGlobal(AbilityDefinition ability) => Gameplay.Flag(ability, "ogcd");

    /// <summary>The GCD this action starts, in ticks (TC recast 2.5 s unless the data says otherwise).</summary>
    private long GcdTicks(ActorState actor, AbilityDefinition ability)
    {
        var seconds = Gameplay.Number(ability, "gcdSeconds", 2.5);
        foreach (var effect in TraitEffects(actor, ability, "gcdSeconds")) seconds = effect.Value;
        if (OptionalActor(actor, "MCH")) seconds = MachinistGcdSeconds(actor, ability, seconds);
        if (OptionalViper(actor)) seconds *= VprGcdMultiplier(actor);
        if (OptionalActor(actor, "PCT")) seconds = PctGcdSeconds(actor, ability, seconds);
        var scaled = SpeedScaled(actor, seconds);
        if (OptionalActor(actor, "SAM")) scaled = SamuraiSpeed(actor, scaled);
        return (long)Math.Round(scaled * TicksPerSecond);
    }

    /// <summary>
    /// Animation lock after an instant action: ability value, else the job kit value, else <see cref="DefaultAnimationLockSeconds"/>
    /// for every job that has a kit when the action comes from the automatic planner (plan step 2). A human command keeps the
    /// explicit values only: the player's own client owns its lock (design 3.8). Catalogs without kits (the legacy golden
    /// catalog) keep no lock.
    /// </summary>
    private long AnimationLockTicks(ActorState actor, AbilityDefinition ability)
    {
        var seconds = Gameplay.Number(ability, "animationLockSeconds", -1);
        if (seconds < 0 && catalog.Kits.TryGetValue(actor.JobId, out var kit))
            seconds = kit.AdditionalData is { } extra && extra.TryGetValue("animationLockSeconds", out var lockValue) &&
                lockValue.ValueKind == JsonValueKind.Number ? lockValue.GetDouble() : autoDeciding ? DefaultAnimationLockSeconds : -1;
        return seconds <= 0 ? 0 : (long)Math.Round(seconds * TicksPerSecond);
    }

    private string CooldownKey(AbilityDefinition ability) => Gameplay.Text(ability, "cooldownGroup", ability.Id);

    private int MaxCharges(ActorState actor, AbilityDefinition ability)
    {
        var charges = (int)Gameplay.Number(ability, "maxCharges", 1);
        charges = (int)Gameplay.AtLevel(ability, "chargesByPermanentLevel", actor.PermanentLevel, charges);
        return Math.Max(1, charges);
    }

    /// <summary>Charges available now for a charged or grouped cooldown.</summary>
    private int ChargesAvailable(ActorState actor, AbilityDefinition ability)
    {
        var maximum = MaxCharges(actor, ability);
        var recast = Seconds(Value(actor, ability, "cooldownSeconds", 0));
        var full = actor.ChargesFullAt.GetValueOrDefault(CooldownKey(ability));
        if (full <= Tick || recast <= 0) return maximum;
        return Math.Max(0, maximum - (int)Math.Ceiling((full - Tick) / (double)recast));
    }

    /// <summary>Spends one charge and publishes the ready tick on every owned ability that shares the cooldown key.</summary>
    private void SpendCharge(ActorState actor, AbilityDefinition ability)
    {
        var key = CooldownKey(ability);
        var recast = Seconds(Gameplay.AtLevel(ability, "cooldownByPermanentLevel", actor.PermanentLevel, Value(actor, ability, "cooldownSeconds", 0)));
        foreach (var effect in TraitEffects(actor, ability, "cooldownSeconds")) recast = Seconds(effect.Value);
        var maximum = MaxCharges(actor, ability);
        var full = Math.Max(actor.ChargesFullAt.GetValueOrDefault(key), Tick) + recast;
        actor.ChargesFullAt[key] = full;
        var available = Math.Max(0, maximum - (int)Math.Ceiling((full - Tick) / (double)Math.Max(1, recast)));
        var readyAt = available > 0 ? Tick : full - (maximum - 1) * recast;
        foreach (var owned in Acquired(actor).Where(a => CooldownKey(a) == key))
        {
            if (readyAt > Tick) actor.StartCooldown(owned.Id, Tick, readyAt - Tick);
            else { actor.Cooldowns.Remove(owned.Id); actor.CooldownStarts[owned.Id] = Tick; }
        }
    }

    // ---------- traits ----------

    /// <summary>Kit traits reached at the actor's level that modify a key of this ability (by id or tag).</summary>
    private IEnumerable<TraitEffect> TraitEffects(ActorState actor, AbilityDefinition ability, string key)
    {
        if (!catalog.Kits.TryGetValue(actor.JobId, out var kit)) yield break;
        foreach (var trait in kit.Traits.Where(t => t.Level <= actor.PermanentLevel && (t.RequiredQuestId == 0 || actor.GateQuests.Contains(t.RequiredQuestId))).OrderBy(t => t.Level))
            foreach (var effect in trait.Effects)
                if (effect.Key == key && (effect.AbilityId == ability.Id || effect.Tag is { } tag && (tag == "*" || ability.Tags.Contains(tag))))
                    yield return effect;
    }

    // ---------- combo ----------

    private static IEnumerable<string> ComboPredecessors(AbilityDefinition ability)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty("comboAfter", out var after)) yield break;
        if (after.ValueKind == JsonValueKind.String) yield return after.GetString()!;
        else if (after.ValueKind == JsonValueKind.Array)
            foreach (var item in after.EnumerateArray()) if (item.ValueKind == JsonValueKind.String) yield return item.GetString()!;
    }

    private bool ComboReady(ActorState actor, AbilityDefinition ability) =>
        actor.LastWeaponskill is { } last && Tick < actor.ComboUntil && ComboPredecessors(ability).Contains(last) ||
        OptionalActor(actor, "SAM") && SamuraiMeikyo(actor, ability);

    private bool HasComboAfter(AbilityDefinition ability) => ComboPredecessors(ability).Any();

    // ---------- statuses ----------

    private static IEnumerable<JsonElement> StatusDefinitions(AbilityDefinition ability, string key)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty(key, out var value)) yield break;
        if (value.ValueKind == JsonValueKind.Object) yield return value;
        else if (value.ValueKind == JsonValueKind.Array) foreach (var item in value.EnumerateArray()) yield return item;
    }

    private static double Prop(JsonElement e, string key, double fallback = 0) =>
        e.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : fallback;
    private static string PropText(JsonElement e, string key, string fallback = "") =>
        e.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? fallback : fallback;

    private bool HasStatus(ActorState actor, string id) => actor.Statuses.TryGetValue(id, out var s) && s.ExpiresAt > Tick && s.Stacks > 0;

    private KitStatus? ActiveStatus(ActorState actor, string idOrName) =>
        actor.Statuses.Values.FirstOrDefault(s => s.ExpiresAt > Tick && s.Stacks > 0 &&
            (s.Id == idOrName || PropText(s.Definition, "name") == idOrName));

    private KitStatus? EnemyStatus(EnemyState enemy, string sourceId, string idOrName) =>
        enemy.Statuses.Values.FirstOrDefault(s => s.ExpiresAt > Tick && s.SourceId == sourceId &&
            (s.Id == idOrName || PropText(s.Definition, "name") == idOrName));

    /// <summary>Multiplier from active statuses on an actor (product of a numeric status property).</summary>
    private double ActorStatusProduct(ActorState actor, string property, long? at = null)
    {
        var result = 1.0;
        foreach (var s in actor.Statuses.Values)
            if (s.ExpiresAt > (at ?? Tick) && s.Stacks > 0) result *= Prop(s.Definition, property, 1);
        return result;
    }

    /// <summary>Multiplier from active party statuses applied by allies (stored on the receiving actor).</summary>
    private double OutgoingMultiplier(ActorState actor, AbilityDefinition ability)
    {
        var result = TraitMultiplier(actor, ability, "damageMultiplier");
        foreach (var s in actor.Statuses.Values)
        {
            if (s.ExpiresAt <= Tick || s.Stacks <= 0) continue;
            var filter = PropText(s.Definition, "appliesTo");
            if (filter == "weaponskill" && !Gameplay.Flag(ability, "weaponskill")) continue;
            if (filter == "spell" && Gameplay.Flag(ability, "weaponskill")) continue;
            result *= Prop(s.Definition, "damageDealtMultiplier", 1);
        }
        if (OptionalActor(actor, "SAM")) result *= SamuraiOutgoing(actor);
        return result;
    }

    private double EnemyTakenMultiplier(EnemyState enemy)
    {
        var result = 1.0;
        foreach (var s in enemy.Statuses.Values)
            if (s.ExpiresAt > Tick) result *= Prop(s.Definition, "damageTakenMultiplier", 1);
        return result;
    }

    /// <summary>Applies every status an ability declares. Targets: self, target (enemy), ally, party (allies in radius).</summary>
    private void ApplyStatuses(ActorState actor, AbilityDefinition ability, string key, EnemyState? enemy, ActorState? ally, string instance,
        bool? enemyScope = null)
    {
        foreach (var definition in StatusDefinitions(ability, key))
        {
            var id = PropText(definition, "id");
            if (id.Length == 0) continue;
            if (OptionalActor(actor, "GNB") && !StatusReachedLevel(actor, definition)) continue;
            if (OptionalActor(actor, "RPR") && !StatusLevelWindow(actor, definition)) continue;
            if (enemyScope is { } scope && scope != (PropText(definition, "target", "self") == "target")) continue;
            if (OptionalActor(actor, "DNC") && !DancerStatusGate(actor, definition)) continue;
            var seconds = Prop(definition, "seconds");
            foreach (var effect in TraitEffects(actor, ability, "statusSeconds:" + id)) seconds = effect.Value;
            var until = Tick + Seconds(seconds);
            var stacks = (int)Prop(definition, "stacks", 1);
            var target = PropText(definition, "target", "self");
            if (target == "target" && enemy is { Attackable: true })
            {
                if (OptionalActor(actor, "RPR")) until = ExtendTargetUntil(actor, enemy, id, definition, until);
                var dot = Prop(definition, "dotPotency");
                if (catalog.TryLevelValue(actor.JobId, ability.Id, "dotPotency", actor.PermanentLevel, out var leveled) && dot > 0) dot = leveled;
                enemy.Statuses[actor.Id + "|" + id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition,
                    StartedAt = Tick, ExpiresAt = until, Stacks = stacks, NextTickAt = Tick + 3 * TicksPerSecond,
                    TickPotency = (int)Math.Round(dot * actor.WeaponMultiplier * OutgoingMultiplier(actor, ability)) };
                Emit("status-applied", actor.Id, enemy.Definition.Id, ability.Id, (int)seconds, SourceAction(ability), instance, id);
                continue;
            }
            var recipients = target switch
            {
                "party" => actors.Values.Where(a => a.Health > 0 && a.Position.Distance(actor.Position) <= Prop(definition, "radiusMeters", 30)).ToArray(),
                "ally" => ally is { Health: > 0 } ? new[] { ally } : [],
                _ => new[] { actor }
            };
            foreach (var recipient in recipients)
            {
                var hot = Prop(definition, "hotPotency");
                if (catalog.TryLevelValue(actor.JobId, ability.Id, "hotPotency", actor.PermanentLevel, out var leveledHot) && hot > 0) hot = leveledHot;
                var expires = until;
                // Stacking duration (for example 戰場風暴: +30 s on an active buff, at most 60 s).
                if (definition.TryGetProperty("extendExisting", out var extendFlag) && extendFlag.ValueKind == JsonValueKind.True &&
                    recipient.Statuses.TryGetValue(id, out var existing) && existing.ExpiresAt > Tick)
                    expires = Math.Min(Tick + Seconds(Prop(definition, "maxSeconds", seconds)), existing.ExpiresAt + Seconds(seconds));
                recipient.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition,
                    StartedAt = Tick, ExpiresAt = expires, Stacks = stacks, NextTickAt = Tick + 3 * TicksPerSecond,
                    TickPotency = (int)Math.Round(hot * actor.WeaponMultiplier) };
                OnStatusApplied(actor, recipient, ability, definition, instance);
                var shield = Prop(definition, "shieldFraction") * recipient.MaxHealth + Prop(definition, "shieldPotency") * actor.WeaponMultiplier * recipient.HealthScale;
                if (shield > 0)
                {
                    if ((int)shield >= recipient.Barrier && OptionalSage()) TrackSageShield(actor, recipient, recipient.Statuses[id]);
                    recipient.Barrier = Math.Max(recipient.Barrier, (int)shield);
                    recipient.BarrierUntil = Math.Max(recipient.BarrierUntil, until);
                }
                Emit("status-applied", actor.Id, recipient.Id, ability.Id, (int)seconds, SourceAction(ability), instance, id);
            }
        }
    }

    /// <summary>One status stack is consumed by each matching action (for example a weaponskill buff with three stacks).</summary>
    private void ConsumeStacks(ActorState actor, AbilityDefinition ability)
    {
        foreach (var s in actor.Statuses.Values.ToArray())
        {
            if (s.ExpiresAt <= Tick) continue;
            if (OptionalActor(actor, "GNB") && ConsumeSkipped(s)) continue;
            var consumedBy = PropText(s.Definition, "consumedBy");
            if (consumedBy.Length == 0) continue;
            if (consumedBy == "weaponskill" && !Gameplay.Flag(ability, "weaponskill")) continue;
            if (consumedBy == "spell" && Gameplay.Flag(ability, "weaponskill")) continue;
            if (consumedBy == "heal" && !Gameplay.IsHeal(ability)) continue;
            if (--s.Stacks <= 0) actor.Statuses.Remove(s.Id);
        }
    }

    private IReadOnlyList<KitStatusSnapshot> EffectStatusView(ActorState actor)
    {
        var list = new List<KitStatusSnapshot>();
        foreach (var s in actor.Statuses.Values.Where(s => s.ExpiresAt > Tick))
            list.Add(new(s.Id, PropText(s.Definition, "name"), s.SourceId, s.AbilityId, s.StartedAt, s.ExpiresAt, s.Stacks,
                (int)Prop(s.Definition, "sourceStatusId"), actor.Id));
        foreach (var enemy in enemies.Values)
            foreach (var s in enemy.Statuses.Values.Where(s => s.SourceId == actor.Id && s.ExpiresAt > Tick))
                list.Add(new(s.Id, PropText(s.Definition, "name"), s.SourceId, s.AbilityId, s.StartedAt, s.ExpiresAt, s.Stacks,
                    (int)Prop(s.Definition, "sourceStatusId"), enemy.Definition.Id));
        return list;
    }

    /// <summary>Per-tick upkeep: expire statuses, tick HoTs on the actor and the actor's DoTs on enemies every 3 s.</summary>
    private void UpdateKit(ActorState actor)
    {
        if (catalog.RoleActionsLoaded) RoleActionTick(actor);
        if (OptionalActor(actor, "MCH")) MachinistUpkeep(actor);
        SyncMaxHealth(actor);
        if (OptionalActor(actor, "DRK")) DarkKnightTick(actor);
        GenerateGauges(actor);
        if (OptionalActor(actor, "SAM")) SamuraiUpkeep(actor);
        if (OptionalActor(actor, "RPR")) ExpireBoundGauges(actor);
        if (OptionalActor(actor, "DNC")) ExpireDance(actor);
        PlanWeave(actor);
        foreach (var s in actor.Statuses.Values.ToArray())
        {
            if (s.ExpiresAt <= Tick) { actor.Statuses.Remove(s.Id); continue; }
            if (s.TickPotency > 0 && s.NextTickAt <= Tick && actors.TryGetValue(s.SourceId, out var healer))
            {
                s.NextTickAt += 3 * TicksPerSecond;
                var restored = RestoreHealth(healer, actor, s.TickPotency);
                if (restored > 0) Emit("healed", healer.Id, actor.Id, s.AbilityId, restored, 0, null, "hot:" + s.Id);
            }
        }
        foreach (var enemy in enemies.Values)
        {
            if (enemy.Statuses.Count == 0) continue;
            foreach (var (key, s) in enemy.Statuses.ToArray())
            {
                if (s.SourceId != actor.Id) continue;
                if (s.ExpiresAt <= Tick || !enemy.Attackable) { enemy.Statuses.Remove(key); continue; }
                if (s.TickPotency > 0 && s.NextTickAt <= Tick)
                {
                    s.NextTickAt += 3 * TicksPerSecond;
                    DamageEnemy(enemy, actor, catalog.Ability(s.AbilityId), (int)Math.Round(s.TickPotency * EnemyTakenMultiplier(enemy)),
                        actor.Id + ":dot:" + s.Id);
                }
            }
        }
    }

    /// <summary>Kit resources with generationSeconds fill on a timer (in combat only unless the data says otherwise).</summary>
    private void GenerateGauges(ActorState actor)
    {
        if (!catalog.Kits.TryGetValue(actor.JobId, out var kit) || actor.Health <= 0) return;
        foreach (var resource in kit.Resources)
        {
            if (resource.GenerationSeconds <= 0 || GaugeMaximum(actor, resource.Id) <= 0) continue;
            var engaged = enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0);
            if (resource.GenerationInCombatOnly && !engaged) { actor.GaugeGenerationAt.Remove(resource.Id); continue; }
            var interval = Seconds(resource.GenerationSeconds);
            if (!actor.GaugeGenerationAt.TryGetValue(resource.Id, out var at)) { actor.GaugeGenerationAt[resource.Id] = Tick + interval; continue; }
            if (at > Tick) continue;
            actor.GaugeGenerationAt[resource.Id] = at + interval;
            var before = actor.Gauge(resource.Id);
            AddGauge(actor, resource.Id, resource.GenerationAmount);
            if (actor.Gauge(resource.Id) > before) Emit("resource-gained", actor.Id, null, null, actor.Gauge(resource.Id) - before, 0, null, resource.Id);
        }
    }

    /// <summary>The value of the highest-level trait reached that sets this multiplier (traits replace, they do not stack).</summary>
    private double TraitMultiplier(ActorState actor, AbilityDefinition ability, string key)
    {
        var result = 1.0;
        foreach (var effect in TraitEffects(actor, ability, key)) result = effect.Value;
        return result;
    }

    // ---------- positionals ----------

    /// <summary>Rear/flank from the enemy's facing (it faces its current enmity target, else its attack target).</summary>
    private bool PositionalMet(ActorState actor, EnemyState enemy, string positional)
    {
        if (catalog.RoleActionsLoaded && RoleActionIgnoresPositionals(actor)) return true;
        var facingTarget = EnmityTarget(enemy)?.Position ?? (enemy.AttackTargetId is { } t && actors.TryGetValue(t, out var a) ? a.Position : (CombatPoint?)null);
        if (facingTarget is null) return true; // an idle enemy has no defined facing: treat as met
        var facing = Direction(enemy.Position, facingTarget.Value);
        var toActor = Direction(enemy.Position, actor.Position);
        var angle = Math.Acos(Math.Clamp(facing.X * toActor.X + facing.Z * toActor.Z, -1, 1)) * 180 / Math.PI;
        return positional switch { "rear" => angle >= 135, "flank" => angle is >= 45 and < 135, _ => true };
    }

    // ---------- duties ----------

    /// <summary>Tank, healer and control effects. Returns null when the ability has none of these keys.</summary>
    private CombatCommandResult? UseDuty(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        EnemyState? Enemy() => targetId is not null ? enemies.GetValueOrDefault(targetId) : NearestEnemy(actor);
        bool InReach(CombatPoint p) => actor.Position.Distance(p) <= Gameplay.Number(ability, "rangeMeters", 25) && geometry.HasLineOfSight(actor.Position, p);
        if (Gameplay.Flag(ability, "provoke"))
        {
            var enemy = Enemy();
            if (enemy is not { Attackable: true } || !InReach(enemy.Position)) return new(false, "invalid-role-target");
            var top = enemy.Enmity.Values.DefaultIfEmpty(0).Max();
            enemy.Enmity[actor.Id] = top + Math.Max(1, top * 0.1);
            return Done(actor, ability, enemy.Definition.Id);
        }
        if (Gameplay.Flag(ability, "shirk"))
        {
            var ally = targetId is null ? null : actors.GetValueOrDefault(targetId);
            if (ally is null || ally == actor || ally.Health <= 0 || !InReach(ally.Position)) return new(false, "invalid-ally-target");
            foreach (var enemy in enemies.Values.Where(e => e.Enmity.ContainsKey(actor.Id)))
            {
                var moved = enemy.Enmity[actor.Id] * 0.25;
                enemy.Enmity[actor.Id] -= moved;
                enemy.Enmity[ally.Id] = enemy.Enmity.GetValueOrDefault(ally.Id) + moved;
            }
            return Done(actor, ability, ally.Id);
        }
        if (Gameplay.Flag(ability, "interrupt") || Gameplay.Number(ability, "stunSeconds") > 0)
        {
            var enemy = Enemy();
            if (enemy is not { Attackable: true } || !InReach(enemy.Position)) return new(false, "invalid-role-target");
            if (Gameplay.Flag(ability, "interrupt"))
            {
                if (!CastInterruptible(enemy)) return new(false, "nothing-to-interrupt");
                castTrace?.Capture(this,enemy,"interrupt","interrupt",SourceAction(ability));
                enemy.Telegraph = null; enemy.PendingAttack = null;
                enemy.NextAttackAt = Math.Max(enemy.NextAttackAt, Tick + 3 * TicksPerSecond);
            }
            else
            {
                if (enemy.Definition.IsBoss || enemy.ControlImmuneUntil > Tick) return new(false, "target-control-immune");
                enemy.FrozenUntil = Math.Max(enemy.FrozenUntil, Tick + Seconds(Gameplay.Number(ability, "stunSeconds")));
                enemy.ControlImmuneUntil = Tick + 4 * Seconds(Gameplay.Number(ability, "stunSeconds"));
                castTrace?.Capture(this,enemy,"interrupt","stun",SourceAction(ability));
                enemy.Telegraph = null; enemy.PendingAttack = null;
            }
            return Done(actor, ability, enemy.Definition.Id);
        }
        return null;
    }

    private void ExtendStatuses(ActorState actor, AbilityDefinition ability)
    {
        foreach (var definition in StatusDefinitions(ability, "extendsStatus"))
            if (actor.PermanentLevel >= Prop(definition, "fromLevel", 1) && actor.Statuses.TryGetValue(PropText(definition, "id"), out var s) && s.ExpiresAt > Tick)
                s.ExpiresAt = Math.Min(Tick + Seconds(Prop(definition, "maxSeconds", 60)), s.ExpiresAt + Seconds(Prop(definition, "seconds")));
    }

    private CombatCommandResult Done(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        FinishUtility(actor, ability, targetId);
        return new(true, "accepted");
    }

    /// <summary>Apply utility effects once. Spells already have a cast event and shared recast.</summary>
    private void FinishUtility(ActorState actor, AbilityDefinition ability, string? targetId, PendingCast? cast = null)
    {
        var instance = cast?.Id ?? actor.Id + ":utility:" + ++actor.CastCounter;
        E28MonkAfterUtility(actor, ability);   // E27 kit-MNK hook
        GaugeTransactions(actor, ability, false);
        if (Gameplay.Number(ability, "grantsHawksEyeSeconds") is var eye and > 0)
            actor.HawksEye = new("hawks-eye", actor.Id, Tick + Seconds(eye), 0, 0, 3861, Tick);
        ApplyStatuses(actor, ability, "applyStatus", targetId is not null ? enemies.GetValueOrDefault(targetId) : null,
            targetId is not null ? actors.GetValueOrDefault(targetId) : null, instance);
        ExtendStatuses(actor, ability);
        if (cast is not null)
        {
            // Group 58 is already running. Only a longer personal recast needs a separate timer.
            var personal = Value(actor, ability, "cooldownSeconds");
            if (personal > Gameplay.Number(ability, "gcdSeconds", 2.5))
                actor.StartCooldown(ability.Id, cast.StartedAt, (long)(personal * TicksPerSecond));
            return;
        }
        if (MaxCharges(actor, ability) > 1 || Gameplay.Text(ability, "cooldownGroup").Length > 0) SpendCharge(actor, ability);
        else
        {
            var baseCooldown = Value(actor, ability, "cooldownSeconds",
                DancerGcdAction(ability) ? Gameplay.Number(ability, "gcdSeconds") : Gameplay.Flag(ability, "useOutsideCombat") ? 2.5 : 10);
            var cooldown = Gameplay.AtLevel(ability, "cooldownByPermanentLevel", actor.PermanentLevel, baseCooldown);
            foreach (var effect in TraitEffects(actor, ability, "cooldownSeconds")) cooldown = effect.Value;
            actor.StartCooldown(ability.Id, Tick, (long)(cooldown * TicksPerSecond));
        }
        var lockTicks = AnimationLockTicks(actor, ability);
        if (lockTicks > 0) actor.AnimationLockUntil = Tick + lockTicks;
        if (OptionalActor(actor, "DNC")) DancerStartGcd(actor, ability);
        Emit("utility-used", actor.Id, targetId, ability.Id, 0, SourceAction(ability), instance, castStartedAt: Tick, resolvesAt: Tick);
    }

    // ---------- gauges ----------

    private IEnumerable<(string Id, int Amount)> GaugeMap(AbilityDefinition ability, string key)
    {
        if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty(key, out var map) ||
            map.ValueKind != JsonValueKind.Object) yield break;
        foreach (var p in map.EnumerateObject()) if (p.Value.ValueKind == JsonValueKind.Number) yield return (p.Name, (int)p.Value.GetDouble());
    }

    private string? GaugeRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (E28MonkRestriction(actor, ability) is { } e28Monk) return e28Monk;   // E27 kit-MNK hook
        if (OptionalActor(actor, "DRK") && DarkKnightRestriction(actor, ability, out var drk)) return drk;
        if (OptionalViper(actor) && VprRestriction(actor, ability) is { } vpr) return vpr;
        if (GapCloserRestriction(actor, ability) is { } gap) return gap;
        if (OptionalActor(actor, "DNC") && DancerRestriction(actor, ability) is { } dance) return dance;
        if (OptionalActor(actor, "PCT") && PctRestriction(actor, ability) is { } canvas) return canvas;
        if (actor.JobId == "WAR" && WarKitRestriction(actor, ability) is { } waived) return waived.Length == 0 ? null : waived;   // E28 kit-WAR hook
        foreach (var (id, amount) in GaugeCosts(actor, ability))
            if (actor.Gauge(id) < amount) return "insufficient-" + id;
        foreach (var (id, amount) in GaugeMap(ability, "requiresGauge"))
            if (actor.Gauge(id) < amount) return "insufficient-" + id;
        var required = Gameplay.Text(ability, "requiresStatus");
        if (required.Length > 0 && ActiveStatus(actor, required) is null && !E28MonkFormFree(actor, ability)) return "requires-" + required;   // E27 kit-MNK hook
        if (Gameplay.Flag(ability, "requiresCombat") && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0)) return "requires-combat";
        if (OptionalActor(actor, "AST")) return AstGaugeRestriction(actor, ability);
        if (OptionalActor(actor, "SAM")) return SamuraiRestriction(actor, ability);
        return null;
    }

    /// <summary>Spends costs, then adds gains; combo gains only when the combo condition was met.</summary>
    private void GaugeTransactions(ActorState actor, AbilityDefinition ability, bool combo)
    {
        if (actor.JobId == "WAR" && WarKitTransactions(actor, ability, combo)) return;   // E28 kit-WAR hook
        if (OptionalActor(actor, "DRK") && DarkKnightTransactions(actor, ability, combo)) return;
        if (OptionalActor(actor, "DNC")) DancerUse(actor, ability);
        if (OptionalActor(actor, "PCT")) PctUse(actor, ability);
        if (OptionalViper(actor)) VprSpend(actor, ability);
        var cost = GaugeCosts(actor, ability); // Resolve the MCH waiver before its one-use preparation status is consumed.
        if (OptionalActor(actor, "MCH")) MachinistUse(actor, ability);
        foreach (var (id, amount) in cost) actor.SetGauge(id, Math.Max(0, actor.Gauge(id) - amount));
        foreach (var (id, amount) in GaugeMap(ability, "gaugeGain")) AddGauge(actor, id, amount);
        GaugeGainInStatus(actor, ability);   // E27 rotation-PGL hook (PugilistGauges.cs): 雙龍腳 in 魔猿身形
        // comboGaugeGainFromLevel: the gain is a trait-level addition (E24 gauge diff, T1 tooltip 16462 [74-100]「獲得20點獸魂」).
        if (combo && actor.PermanentLevel >= Gameplay.Number(ability, "comboGaugeGainFromLevel"))
            foreach (var (id, amount) in GaugeMap(ability, "comboGaugeGain")) AddGauge(actor, id, amount);
        var consumed = Gameplay.Text(ability, "consumesStatus");
        if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } status) actor.Statuses.Remove(status.Id);
        if (OptionalActor(actor, "AST")) AstGaugeRules(actor, ability);
        if (OptionalActor(actor, "SAM")) SamuraiTransactions(actor, ability, combo);
        if (OptionalActor(actor, "RPR")) ReaperTransactions(actor, ability);
    }

    private void RollProc(ActorState actor, AbilityDefinition ability, string instance)
    {
        foreach (var definition in StatusDefinitions(ability, "procStatus"))
        {
            if (actor.PermanentLevel < Prop(definition, "fromLevel", 1)) continue;
            if (!Roll(actor, Prop(definition, "chance", 1))) continue;
            var id = PropText(definition, "id");
            actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition,
                StartedAt = Tick, ExpiresAt = Tick + Seconds(Prop(definition, "seconds", 30)), Stacks = 1 };
            Emit("proc", actor.Id, actor.Id, ability.Id, 0, SourceAction(ability), instance, id);
        }
    }

    // ---------- raise ----------

    private static bool TriggeredBy(AbilityDefinition passive, int sourceAction) =>
        passive.Gameplay.TryGetProperty("triggerActionIds", out var ids) && ids.ValueKind == JsonValueKind.Array &&
        ids.EnumerateArray().Any(id => id.ValueKind == JsonValueKind.Number && id.GetInt32() == sourceAction);

    private bool Raises(AbilityDefinition ability) => Gameplay.Flag(ability, "raise");

    private void Revive(ActorState caster, ActorState ally, AbilityDefinition ability, string instance)
    {
        if (ally.Health > 0) return;
        var hp = Math.Max(1, (int)(ally.MaxHealth * Gameplay.Number(ability, "raiseHealthFraction", 0.1)));
        if (RaiseNeedsAccept.Contains(ally.Id))
        {   // E23 original raise prompt: the raised player decides (accept / decline / expiry); nothing changes until then
            if (ally.PendingRaiseHealth > 0) return;
            ally.PendingRaiseHealth = hp; ally.PendingRaiseBy = caster.Id; ally.PendingRaiseAbility = ability.Id;
            Emit("raise-offered", caster.Id, ally.Id, ability.Id, hp, SourceAction(ability), instance);
            return;
        }
        ally.Health = hp;
        Emit("raised", caster.Id, ally.Id, ability.Id, ally.Health, SourceAction(ability), instance);
    }

    /// <summary>E23: actors whose raise waits for their own accept (the human player when OF_RAISE_PROMPT is on). AI companions accept at once.</summary>
    public HashSet<string> RaiseNeedsAccept { get; } = new(StringComparer.Ordinal);

    /// <summary>E23: the player's answer to a pending raise. Accept stands the actor up with the offered HP ("raised"); decline or expiry drops the
    /// offer ("raise-declined") and the actor stays down (the client's return dialog is the way out). Returns false when nothing was pending.</summary>
    public bool AnswerRaise(string actorId, bool accepted)
    {
        if (!actors.TryGetValue(actorId, out var ally) || ally.PendingRaiseHealth <= 0) return false;
        var hp = ally.PendingRaiseHealth; var by = ally.PendingRaiseBy ?? ""; var ability = ally.PendingRaiseAbility;
        ally.PendingRaiseHealth = 0; ally.PendingRaiseBy = null; ally.PendingRaiseAbility = null;
        if (accepted && ally.Health <= 0)
        {
            ally.Health = Math.Min(ally.MaxHealth, hp);
            Emit("raised", by, ally.Id, ability, ally.Health, ability is null ? 0 : SourceAction(catalog.Ability(ability)), ally.Id + ":raise-accept");
        }
        else Emit("raise-declined", ally.Id, ally.Id, ability, 0, 0, ally.Id + ":raise-decline");
        return true;
    }
}
