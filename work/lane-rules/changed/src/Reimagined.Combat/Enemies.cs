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

    private void UpdateEnemy(EnemyState enemy)
    {
        if (enemy.FrozenUntil > Tick || enemy.SleepUntil > Tick) return;
        if (enemy.Telegraph is not null)
        {
            if (enemy.Telegraph.ResolvesAt > Tick) return;
            var warning = enemy.Telegraph;
            var attack = enemy.PendingAttack!;
            var targetAtImpact = enemy.AttackTargetId is {} id ? actors.GetValueOrDefault(id) : null;
            foreach (var actor in actors.Values)
            {
                if (actor.Health <= 0 || !(warning.Shape=="single" ? actor==targetAtImpact : InTelegraph(actor.Position,warning))) continue;
                var incoming = enemy.AddleUntil > Tick ? (int)Math.Ceiling(attack.Damage *
                    (attack.DamageKind == "magical" ? 0.9 : 0.95)) : attack.Damage;
                if (enemy.ReprisalUntil > Tick) incoming = (int)Math.Ceiling(incoming * ReprisalFactor);
                incoming = MitigatedDamage(actor,incoming,damageKind:attack.DamageKind);
                var blocked = Math.Min(actor.Barrier, incoming);
                actor.Barrier -= blocked;
                var damage = ClampToHealthFloor(actor, incoming - blocked);
                FillLimitFromDamageTaken(actor, Math.Min(actor.Health, damage));
                actor.Health = Math.Max(0, actor.Health - damage);
                if (actor.Health > 0 && attack.Poison is { } poison) ApplyPoison(actor, enemy.Definition.Id, poison);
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
                var avoidable = attack.AvoidableGroundWarning && (attack.Damage > 0 || attack.Poison != null ||
                    attack.KnockbackMeters > 0 || attack.InterruptsCast || attack.BindSeconds > 0);
                Emit("enemy-hit", enemy.Definition.Id, actor.Id, attack.Id, damage, 0, warning.InstanceId,
                    avoidable ? "avoidable-ground" : "", attackFootprint: warning);
                if (actor.Health == 0)
                {
                    CancelCast(actor, "actor-downed");
                    actor.MoveInput = default;
                    Emit("actor-downed", actor.Id, null, null, 0, 0, warning.InstanceId);
                }
            }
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
            Emit("enemy-attack-resolved", enemy.Definition.Id, null, attack.Id, 0, 0, warning.InstanceId,
                attackFootprint: warning, presentationId: attack.PresentationId);
            return;
        }
        var pursuing=enemy.Definition.PursuitSpeed>0;
        if (!pursuing && enemy.NextAttackAt > Tick) return;
        var attacks = enemy.AttackOverride ?? enemy.Definition.Attacks ?? [new EnemyAttackDefinition("tail-strike")];
        if (attacks.Count == 0) return;
        var attackDefinition = attacks[enemy.AttackCounter % attacks.Count];
        var target=EnmityTarget(enemy);
        if (target==null) return;
        if (attackDefinition.RandomTarget)
        {
            var candidates=actors.Values.Where(a=>a.Health>0).OrderBy(a=>enemy.Position.Distance(a.Position))
                .ThenBy(a=>a.Id,StringComparer.Ordinal).ToArray();
            target=candidates[RandomIndex(candidates.Length)];
        }
        if(pursuing)
        {
            var distance=enemy.Position.Distance(target.Position)-enemy.Definition.MeleeReach;
            if(distance>0.001)
            {
                var step=Math.Min(distance,enemy.Definition.PursuitSpeed/TicksPerSecond);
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
        enemy.PendingTargetPosition = target.Position;
        enemy.AttackTargetId = target.Id;
        var origin = attackDefinition.TargetsPlayerPosition ? target.Position : enemy.Position;
        var instance = encounterId + ":" + enemy.Definition.Id + ":" + enemy.AttackCounter;
        enemy.PendingAttack = attackDefinition;
        enemy.Telegraph = new TelegraphSnapshot(instance, enemy.Definition.Id, attackDefinition.Id,
            attackDefinition.Shape, origin, Direction(enemy.Position, target.Position), attackDefinition.Radius,
            attackDefinition.InnerRadius, attackDefinition.AngleDegrees, Tick,
            Tick + (long)(attackDefinition.TelegraphSeconds * TicksPerSecond));
        Emit("enemy-telegraph", enemy.Definition.Id, target.Id, attackDefinition.Id, 0, 0, instance, attackDefinition.Shape,
            attackFootprint: enemy.Telegraph, presentationId: attackDefinition.PresentationId);
    }

    internal static bool InTelegraph(CombatPoint point, TelegraphSnapshot warning)
    {
        if(warning.Shape=="single") return false;
        var distance = point.Distance(warning.Origin);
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
