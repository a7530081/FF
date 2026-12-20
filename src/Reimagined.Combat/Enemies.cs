namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    /// <summary>Reprisal (雪仇, TC Action 7535): enemy outgoing damage x0.9 (Action description "10%"). Hook only, not yet reachable.</summary>
    public const double ReprisalFactor = 0.9;

    private void UpdateDots(EnemyState enemy)
    {
        foreach (var (owner, dot) in enemy.Dots.ToArray())
        {
            if (dot.ExpiresAt < Tick || !actors.TryGetValue(owner, out var actor))
            {
                enemy.Dots.Remove(owner);
                continue;
            }
            if (dot.NextTickAt > Tick) continue;
            DamageEnemy(enemy, actor, catalog.Ability(dot.AbilityId), dot.Potency,
                owner + ":dot:" + enemy.Definition.Id + ":" + Tick);
            Conduct(actor, enemy, dot.Potency, owner + ":dot:" + enemy.Definition.Id + ":" + Tick);
            if (enemy.Health > 0) enemy.Dots[owner] = dot with { NextTickAt = Tick + 180 };
        }
    }

    private static bool CanThreatenParty(EnemyState enemy) =>
        enemy.Health > 0 && (enemy.AttackOverride ?? enemy.Definition.Attacks) is not { Count: 0 };

    private ActorState? EnmityTarget(EnemyState enemy)
    {
        if (!CanThreatenParty(enemy)) return null;
        return actors.Values.Where(a=>a.Health>0).OrderByDescending(a=>enemy.Enmity.GetValueOrDefault(a.Id))
            .ThenBy(a=>enemy.Position.Distance(a.Position)).ThenBy(a=>a.Id,StringComparer.Ordinal).FirstOrDefault();
    }

    // Evaluate the announced effect, independent of any one recipient's mitigation or immunity.
    internal static bool IsGroundHazard(EnemyAttackDefinition attack) =>
        attack.AvoidableGroundWarning && !attack.IsAuto && attack.Shape != "single" &&
        (attack.Damage > 0 || attack.DamagePercent > 0 || attack.Poison is { DamagePerTick: > 0 } ||
         attack.KnockbackMeters > 0 || attack.InterruptsCast || attack.BindSeconds > 0 ||
         attack.Afflictions?.Any(a => a.StatusId > 0 && a.Seconds > 0) == true ||
         attack.PersistentArea is { DamagePerTick: > 0 } or { SlowMultiplier: < 1 } or { Poison.DamagePerTick: > 0 });

    private void UpdateEnemy(EnemyState enemy)
    {
        if (enemy.FrozenUntil > Tick || enemy.SleepUntil > Tick) return;
        if (enemy.Telegraph is not null)
        {
            if (enemy.Telegraph.ResolvesAt > Tick) return;
            var warning = enemy.Telegraph;
            var attack = enemy.PendingAttack!;
            var targetAtImpact = enemy.AttackTargetId is {} id ? actors.GetValueOrDefault(id) : null;
            var hitIds = new List<string>();
            var fatalJudgment = protectedWave != null && ResolveProtectedWave(enemy, attack);
            var power = LinkedPower(enemy);
            foreach (var actor in actors.Values)
            {
                if (actor.Health <= 0 || !fatalJudgment && !(warning.Shape=="single" ? actor==targetAtImpact : InTelegraph(actor.Position,warning))) continue;
                // Range limits a tracked target. Locked areas retain their own footprint and
                // check current sight and height independently for each recipient.
                if (enemy.PendingFieldRange > 0 &&
                    (!VisibleForFieldSkill(enemy.Position, actor.Position) ||
                     warning.Shape == "single" && enemy.Position.Distance(actor.Position) > enemy.PendingFieldRange)) continue;
                hitIds.Add(actor.Id);
                var incoming = IncomingAttack(enemy, actor, attack, Tick, power);
                var blocked = Math.Min(actor.Barrier, incoming);
                actor.Barrier -= blocked;
                if (blocked > 0 && actor.Barrier == 0 && OptionalSage()) SageShieldBroken(actor);
                var damage = fatalJudgment ? actor.Health : ClampToHealthFloor(actor, incoming - blocked);
                FillLimitFromDamageTaken(actor, Math.Min(actor.Health, damage));
                actor.Health = Math.Max(0, actor.Health - damage);
                if (actor.Health > 0 && attack.Poison is { } poison) ApplyPoison(actor, enemy.Definition.Id, poison);
                if (damage > 0) actor.Afflictions.Remove(3);                                 // E25: damage wakes a sleeper (睡眠 3)
                if (actor.Health > 0 && attack.Afflictions is { Count: > 0 } afflictions) Afflict(actor, enemy, attack, afflictions);
                if (actor.Health > 0 && attack.BindSeconds > 0 &&
                    !(attack.SourceBindStatusId == 13 && ConsumePaeanWard(actor,"bind")))
                {
                    var expiresAt = Tick + Seconds(attack.BindSeconds);
                    if (actor.Bind == null || expiresAt > actor.Bind.ExpiresAt)
                        actor.Bind = new StatusSnapshot("bind", enemy.Definition.Id, expiresAt, 0, 0, attack.SourceBindStatusId, Tick);
                }
                if (actor.SurecastUntil <= Tick)
                {
                    if (attack.InterruptsCast) CancelCast(actor, "enemy-interruption");
                    if (attack.KnockbackMeters > 0)
                    {
                        var away = Direction(enemy.Position, actor.Position);
                        if (terrain is not null)
                        {
                            // Real walls stop (or deflect) the push instead of cancelling it outright.
                            var push = terrain.Move(actor.Position, away.X * attack.KnockbackMeters, away.Z * attack.KnockbackMeters);
                            if (push.Moved)
                            {
                                actor.Position = push.Position;
                                CancelCast(actor, "knockback");
                            }
                        }
                        else
                        {
                            var destination = new CombatPoint(actor.Position.X + away.X * attack.KnockbackMeters,
                                actor.Position.Z + away.Z * attack.KnockbackMeters, actor.Position.Y);
                            if (geometry.CanStand(destination) && geometry.HasLineOfSight(actor.Position, destination))
                            {
                                actor.Position = destination;
                                CancelCast(actor, "knockback");
                            }
                        }
                    }
                }
                var avoidable = IsGroundHazard(attack);
                Emit("enemy-hit", enemy.Definition.Id, actor.Id, attack.Id, damage, attack.ActionId, warning.InstanceId,
                    avoidable ? "avoidable-ground" : "", attackFootprint: warning);
                if (actor.Health == 0)
                {
                    CancelCast(actor, "actor-downed");
                    actor.MoveInput = default;
                    Emit("actor-downed", actor.Id, null, null, 0, 0, warning.InstanceId);
                }
            }
            // Only a completed effect advances a chain. Interruptions leave the
            // prerequisite unresolved. One-shot skills reuse their own cooldown key.
            if (attack.Once && (enemy.AttackOverride is null ||
                enemy.AttackOverride.Any(a => a.Once && a.Id == attack.Id && a.ActionId == attack.ActionId)))
                enemy.SkillReadyAt[attack.Id] = long.MaxValue;
            enemy.Telegraph = null;
            enemy.PendingAttack = null;
            enemy.AttackTargetId = null;
            enemy.NextAttackAt = Tick + (long)(attack.RecoverySeconds * TicksPerSecond);
            if (attack.PersistentArea is { } area) CreateArea(enemy.Definition.Id, warning.Origin, area);
            if (attack.SpawnOnResolve is { } spawn && (warning.Shape!="single" || targetAtImpact is {Health:>0}))
                SpawnEnemy(InstantiateSpawn(spawn, warning.InstanceId,
                    !attack.SpawnAtTarget ? spawn.Position : warning.Shape=="single" ? targetAtImpact!.Position : enemy.PendingTargetPosition,
                    enemy.Definition.Id));
            if (attack.DespawnOnResolve)
            {
                enemy.Health = 0; enemy.Dots.Clear();
                Emit("enemy-despawned", enemy.Definition.Id, enemy.Definition.Id, attack.Id, 0, 0, warning.InstanceId, "one-shot-resolved");
            }
            Emit("enemy-attack-resolved", enemy.Definition.Id, null, attack.Id, 0, attack.ActionId, warning.InstanceId,
                attack.ActionId > 0 ? "hit:" + string.Join(",", hitIds) : "", attackFootprint: warning, presentationId: attack.PresentationId);
            return;
        }
        var pursuing=enemy.Definition.PursuitSpeed>0;
        if (!pursuing && enemy.NextAttackAt > Tick) return;
        var attacks = enemy.AttackOverride ?? enemy.Definition.Attacks ?? [new EnemyAttackDefinition("tail-strike")];
        if (attacks.Count == 0) return;
        var target=EnmityTarget(enemy);
        if (target==null) return;
        // E25 original-front-monster-skills-v1: data kits (TC action ids) pick by cooldown/HP condition with the auto-attack as fallback;
        // every other definition keeps the round robin.
        var attackDefinition = SkillMode(attacks) ? PickSkill(enemy, attacks, target) : attacks[enemy.AttackCounter % attacks.Count];
        if (attackDefinition == null) return;
        if (attackDefinition.RandomTarget)
        {
            var candidates=actors.Values.Where(a=>a.Health>0).OrderBy(a=>enemy.Position.Distance(a.Position))
                .ThenBy(a=>a.Id,StringComparer.Ordinal).ToArray();
            target=candidates[RandomIndex(candidates.Length)];
        }
        if(pursuing)
        {
            var distance=enemy.Position.Distance(target.Position)-enemy.Definition.MeleeReach;
            // A ready, visible, in-range field skill does not require reaching
            // melee first. While recovering, movement continues as before.
            var canCast = enemy.NextAttackAt <= Tick && enemy.UsesFieldRange(attackDefinition);
            if(distance>0.001 && !canCast)
            {
                var step=Math.Min(distance,enemy.Definition.PursuitSpeed/TicksPerSecond);
                if (catalog.RoleActionsLoaded) step = RoleActionPursuitStep(enemy, step);
                if(terrain is not null)
                {
                    // Walls: walk around them on the derived walk graph instead of pressing into them.
                    var heading=SteerDirection(enemy.Nav,enemy.Definition.Id,enemy.Position,target.Position);
                    if(TryStep(enemy.Position,heading.X*step,heading.Z*step,out var stepped)) enemy.Position=stepped;
                    return;
                }
                var direction=Direction(enemy.Position,target.Position);
                var next=new CombatPoint(enemy.Position.X+direction.X*step,enemy.Position.Z+direction.Z*step,enemy.Position.Y);
                if(geometry.CanStand(next) && geometry.HasLineOfSight(enemy.Position,next)) enemy.Position=next;
                return;
            }
            if(enemy.NextAttackAt>Tick) return;
        }
        enemy.AttackCounter++;
        if (attackDefinition.CooldownSeconds > 0) enemy.SkillReadyAt[attackDefinition.Id] = Tick + Seconds(attackDefinition.CooldownSeconds);
        enemy.PendingTargetPosition = target.Position;
        enemy.AttackTargetId = target.Id;
        var origin = attackDefinition.TargetsPlayerPosition ? target.Position : enemy.Position;
        var instance = encounterId + ":" + enemy.Definition.Id + ":" + enemy.AttackCounter;
        enemy.PendingAttack = attackDefinition;
        enemy.Telegraph = new TelegraphSnapshot(instance, enemy.Definition.Id, attackDefinition.Id,
            attackDefinition.Shape, origin, Direction(enemy.Position, target.Position), attackDefinition.Radius,
            attackDefinition.InnerRadius, attackDefinition.AngleDegrees, Tick,
            Tick + (long)(attackDefinition.TelegraphSeconds * TicksPerSecond))
            { Cover = attackDefinition.Cover };
        Emit("enemy-telegraph", enemy.Definition.Id, target.Id, attackDefinition.Id, 0, attackDefinition.ActionId, instance, attackDefinition.Shape,
            attackFootprint: enemy.Telegraph, presentationId: attackDefinition.PresentationId);
    }

    private static bool SkillMode(IReadOnlyList<EnemyAttackDefinition> attacks) => attacks.Any(a => a.ActionId > 0 || a.IsAuto);

    /// <summary>E25: first ready skill in list order (HP condition, single-target range), else the auto-attack. Skill clocks start when the
    /// enemy first acts: FirstUseSeconds, else half the cooldown clamped to 4..12 s (implementation_choice).</summary>
    private long FirstSkillTick(EnemyAttackDefinition a) =>
        Tick + Seconds(a.FirstUseSeconds > 0 ? a.FirstUseSeconds : Math.Clamp(a.CooldownSeconds / 2, 4, 12));

    private bool VisibleForFieldSkill(CombatPoint origin, CombatPoint target) =>
        origin.IsFinite && target.IsFinite && Math.Abs(origin.Y - target.Y) <= 6 &&
        geometry.HasLineOfSight(origin, target);

    private EnemyAttackDefinition? PickSkill(EnemyState enemy, IReadOnlyList<EnemyAttackDefinition> attacks, ActorState target)
    {
        if (enemy.SkillReadyAt.Count == 0)
            foreach (var a in attacks.Where(a => !a.IsAuto))
                enemy.SkillReadyAt[a.Id] = FirstSkillTick(a);
        var fraction = enemy.Health / (double)Math.Max(1, enemy.Definition.MaxHealth);
        foreach (var a in attacks)
        {
            if (a.IsAuto || a.HealthBelow > 0 && fraction > a.HealthBelow || enemy.SkillReadyAt.GetValueOrDefault(a.Id) > Tick) continue;
            if (a.AfterResolved is { } prerequisite && enemy.SkillReadyAt.GetValueOrDefault(prerequisite) != long.MaxValue) continue;
            if (enemy.UsesFieldRange(a))
            {
                if (enemy.NextAttackAt > Tick || enemy.Position.Distance(target.Position) > a.FieldStartRange ||
                    !VisibleForFieldSkill(enemy.Position, target.Position)) continue;
            }
            else if (a.Shape == "single" && enemy.Position.Distance(target.Position) > a.Radius + enemy.Definition.MeleeReach + 0.5) continue;
            return a;
        }
        return attacks.FirstOrDefault(a => a.IsAuto);
    }

    /// <summary>E25 original-front-monster-damage-v3 (implementation_choice, work/lane-mobdata/monster-damage-reference.md): percent of the
    /// target's max HP, times a level factor (target more than 2 levels above: -10 % per level, floor 0.1; below: +5 % per level, cap 1.5).
    /// OF_MOB_DAMAGE_SCALE (host) multiplies all of it.</summary>
    public static double MobDamageScale { get; set; } =
        double.TryParse(Environment.GetEnvironmentVariable("OF_MOB_DAMAGE_SCALE"), System.Globalization.NumberStyles.Float,
            System.Globalization.CultureInfo.InvariantCulture, out var f) && f >= 0 ? f : 1;
    // Forecast and impact must agree. Only fixed amounts need conversion from tuned HP.
    private int IncomingAttack(EnemyState enemy, ActorState actor, EnemyAttackDefinition attack, long at, double? power = null)
    {
        bool percent = attack.DamagePercent > 0;
        int amount = percent ? MonsterSkillDamage(enemy, actor, attack) : attack.Damage;
        amount = LinkedDamage(power ?? LinkedPower(enemy), amount);
        if (enemy.AddleUntil > at)
            amount = (int)Math.Ceiling(amount * (attack.DamageKind == "magical" ? 0.9 : 0.95));
        if (enemy.ReprisalUntil > at) amount = (int)Math.Ceiling(amount * ReprisalFactor);
        if (catalog.RoleActionsLoaded) amount = RoleActionOutgoing(enemy, attack.DamageKind, amount, at);
        return MitigatedDamage(actor, amount, at, attack.DamageKind, basedOnMaxHp: percent);
    }

    private int MonsterSkillDamage(EnemyState enemy, ActorState actor, EnemyAttackDefinition attack)
    {
        var diff = actor.PermanentLevel > 0 && enemy.Definition.Level > 0 ? actor.PermanentLevel - enemy.Definition.Level : 0;
        var factor = diff > 2 ? Math.Max(0.1, 1 - 0.1 * (diff - 2)) : diff < 0 ? Math.Min(1.5, 1 - 0.05 * diff) : 1;
        return (int)Math.Round(actor.MaxHealth * attack.DamagePercent / 100.0 * factor * MobDamageScale);
    }

    private void Afflict(ActorState actor, EnemyState enemy, EnemyAttackDefinition attack, IReadOnlyList<AfflictionDefinition> list)
    {
        foreach (var a in list)
        {
            if (a.StatusId == 18)
            {   // 中毒: a DoT of 1 % max HP per 3 s (implementation_choice), removable (Esuna), shown with TC Status 18
                ApplyPoison(actor, enemy.Definition.Id, new PoisonEffectDefinition("mob-poison-" + attack.ActionId,
                    Math.Max(1, (int)Math.Round(actor.MaxHealth * 0.01)), a.Seconds, 3, true, 18));
                continue;
            }
            actor.Afflictions[a.StatusId] = new StatusSnapshot("mob-status-" + a.StatusId, enemy.Definition.Id, Tick + Seconds(a.Seconds), 0, 0, a.StatusId, Tick);
            if (a.StatusId is 1 or 2 or 3) { CancelCast(actor, "incapacitated"); actor.MoveInput = default; }
            Emit("status-inflicted", enemy.Definition.Id, actor.Id, attack.Id, (int)Math.Round(a.Seconds * 10), attack.ActionId, null, a.Name + " " + a.StatusId);
        }
    }

    /// <summary>E25: a status from outside the combat rules (duty director gimmick); 18 = poison DoT as a monster action's.</summary>
    public bool Afflict(string actorId, int statusId, string name, double seconds, string source)
    {
        if (!actors.TryGetValue(actorId, out var actor) || actor.Health <= 0 || seconds <= 0) return false;
        if (statusId == 18)
            ApplyPoison(actor, source, new PoisonEffectDefinition("director-poison", Math.Max(1, (int)Math.Round(actor.MaxHealth * 0.01)), seconds, 3, true, 18));
        else actor.Afflictions[statusId] = new StatusSnapshot("director-status-" + statusId, source, Tick + Seconds(seconds), 0, 0, statusId, Tick);
        Emit("status-inflicted", source, actorId, "director", (int)Math.Round(seconds * 10), 0, null, name + " " + statusId);
        return true;
    }

    /// <summary>E25: 石化 1, 眩暈 2, 睡眠 3 stop every action and movement of a rules-driven actor.</summary>
    internal bool Incapacitated(ActorState actor) => actor.Afflictions.Any(p => p.Key is 1 or 2 or 3 && p.Value.ExpiresAt > Tick);
    internal bool Silenced(ActorState actor) => actor.Afflictions.TryGetValue(7, out var s) && s.ExpiresAt > Tick;

    // Intersect a finite segment at chest height with a vertical cylindrical
    // blocker. Cover beyond the victim, behind the source, or on another floor
    // cannot shield a hit. A target standing inside the blocker is not behind it.
    internal static bool Sheltered(CombatPoint from, CombatPoint to, IReadOnlyList<CombatCover> cover)
    {
        double dx = to.X - from.X, dz = to.Z - from.Z, len2 = dx * dx + dz * dz;
        if (len2 < 1e-9) return false;
        foreach (var block in cover)
        {
            double x = block.Center.X - from.X, z = block.Center.Z - from.Z;
            double t = (dx * x + dz * z) / len2;
            if (!(t > 0 && t < 1)) continue;
            double rr = block.Radius * block.Radius;
            if (x*x + z*z <= rr || (x-dx)*(x-dx) + (z-dz)*(z-dz) <= rr) continue;
            x -= t * dx;
            z -= t * dz;
            double offset = rr - x*x - z*z;
            if (offset < 0) continue;
            double half = Math.Sqrt(offset / len2) * Math.Abs(to.Y - from.Y);
            double height = from.Y + 1.25 + t * (to.Y - from.Y) - block.Center.Y;
            if (height + half >= 0 && height - half <= block.Height) return true;
        }
        return false;
    }

    internal static bool InTelegraph(CombatPoint point, TelegraphSnapshot warning)
    {
        if(warning.Shape=="single") return false;
        var distance = point.Distance(warning.Origin);
        if (warning.Cover is { Count: > 0 } cover && Sheltered(warning.Origin, point, cover)) return false;
        if (warning.Shape == "line")
        {
            var x = point.X - warning.Origin.X;
            var z = point.Z - warning.Origin.Z;
            var forward = x * warning.Direction.X + z * warning.Direction.Z;
            var sideways = Math.Abs(x * warning.Direction.Z - z * warning.Direction.X);
            return forward >= 0 && forward <= warning.Radius && sideways <= Math.Max(0.5, warning.InnerRadius);
        }
        if (distance > warning.Radius) return false;
        if (warning.Shape == "donut") return distance >= warning.InnerRadius;
        if (warning.Shape == "cone")
        {
            if (distance < 0.0001) return true;
            var direction = Direction(warning.Origin, point);
            return direction.X * warning.Direction.X + direction.Z * warning.Direction.Z >=
                Math.Cos(warning.AngleDegrees * Math.PI / 360);
        }
        return true;
    }
}
