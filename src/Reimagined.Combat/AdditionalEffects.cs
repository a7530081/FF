using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private AbilityDefinition? Passive(ActorState actor, string key) => actor.Abilities.Keys.Select(catalog.Ability)
        .FirstOrDefault(ability => ability.UsesPassiveSlot &&
            (Gameplay.Flag(ability, key) || Gameplay.Number(ability, key) > 0));

    private bool Roll(ActorState actor, double chance)
    {
        var value = actor.RandomState;
        value ^= value << 13; value ^= value >> 17; value ^= value << 5;
        actor.RandomState = value;
        return value / ((double)uint.MaxValue + 1) < chance;
    }

    private void GrantHearts(ActorState actor, int amount)
    {
        var maximum = HeartsMaximum(actor);
        if (maximum == 0) return;
        var excess = Math.Max(0, actor.UmbralHearts + amount - maximum);
        actor.UmbralHearts = Math.Min(maximum, actor.UmbralHearts + amount);
        var shelter = Passive(actor, "convertExcessHeartsToBarrier");
        if (excess == 0 || shelter is null) return;
        actor.Barrier = Math.Min(actor.MaxHealth * 3 / 10, actor.Barrier + actor.MaxHealth * excess / 20);
        actor.BarrierUntil = Tick + 600;
        Emit("passive-triggered", actor.Id, actor.Id, shelter.Id, excess, 0, null, "excess-hearts-barrier");
    }

    private int Shatter(ActorState actor, EnemyState enemy, AbilityDefinition ability, int damage)
    {
        var passive = Passive(actor, "brittleAfterIceHits");
        if (passive is null) return damage;
        if (Gameplay.Number(ability, "potency") >= 300 && enemy.BrittleByActor.GetValueOrDefault(actor.Id) > Tick)
        {
            enemy.BrittleByActor.Remove(actor.Id);
            Emit("passive-triggered", actor.Id, enemy.Definition.Id, passive.Id, damage / 2, 0, null, "shatter");
            return damage + damage / 2;
        }
        if (Gameplay.Element(ability) != "ice") return damage;
        var hits = enemy.IceHitsByActor.GetValueOrDefault(actor.Id) + 1;
        if (hits >= Gameplay.Number(passive, "brittleAfterIceHits", 3))
        {
            enemy.IceHitsByActor[actor.Id] = 0;
            enemy.BrittleByActor[actor.Id] = Tick + 900;
            Emit("passive-triggered", actor.Id, enemy.Definition.Id, passive.Id, 0, 0, null, "brittle");
        }
        else enemy.IceHitsByActor[actor.Id] = hits;
        return damage;
    }

    private void Conduct(ActorState actor, EnemyState primary, int potency, string instance,
        IReadOnlySet<string>? alreadyHit = null)
    {
        var passive = Passive(actor, "conductOnDottedTargets");
        if (passive is null || !primary.Dots.ContainsKey(actor.Id)) return;
        foreach (var enemy in enemies.Values.Where(enemy => enemy.Attackable && enemy != primary &&
                     enemy.Dots.ContainsKey(actor.Id) && enemy.Position.Distance(primary.Position) <= 8 &&
                     (alreadyHit is null || !alreadyHit.Contains(enemy.Definition.Id)))
                     .OrderBy(enemy => enemy.Definition.Id, StringComparer.Ordinal)
                     .Take((int)Gameplay.Number(passive, "maximumSecondaryTargets", 2)).ToArray())
            DamageEnemy(enemy, actor, passive, Math.Max(1, potency * 3 / 10), instance + ":conduction");
    }

    private CombatCommandResult? UseRole(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        var duration = Seconds(Gameplay.AtLevel(ability, "durationByPermanentLevel", actor.PermanentLevel,
            Gameplay.Number(ability, "durationSeconds")));
        var effect = Gameplay.Text(ability, "roleEffect");
        switch (effect)
        {
            case "swiftcast":
                if (actor.InstantCharges > 0) return new(false, "instant-buff-already-active");
                actor.InstantCharges = 1;
                actor.InstantUntil = Tick + duration;
                break;
            case "lucid":
                actor.LucidUntil = Tick + duration; actor.LucidNextTick = Tick + 180;
                actor.LucidAbilityId = ability.Id; actor.LucidSourceAction = SourceAction(ability);
                break;
            case "surecast":
                actor.SurecastUntil = Tick + duration;
                break;
            case "rescue":
            {
                // E22: TC Action 7571 營救 (healer role, Lv48): draws the target party member to the caster. Range is the action's (30 m).
                if (targetId is null || !actors.TryGetValue(targetId, out var ally) || ally == actor || ally.Health <= 0 ||
                    ally.Position.Distance(actor.Position) > Gameplay.Number(ability, "rangeMeters", 30)) return new(false, "invalid-role-target");
                ally.Position = actor.Position;
                ally.MoveInput = default;
                break;
            }
            case "reprisal":
            {
                // TC Action 7535 雪仇: description "10%" (Lv22-97, 10 s; Lv98+, 15 s) and EffectRange 5 (data/jobs/generated/mrd/actions.json). Hook only: no catalog
                // ability carries roleEffect "reprisal" yet (curated disposition stays "tactical, later slice").
                var hit = enemies.Values.Where(enemy => enemy.Attackable && enemy.Health > 0 &&
                    enemy.Position.Distance(actor.Position) <= 5).ToArray();
                if (hit.Length == 0) return new(false, "invalid-role-target");
                foreach (var enemy in hit) enemy.ReprisalUntil = Math.Max(enemy.ReprisalUntil, Tick + duration);
                break;
            }
            case "addle":
            case "sleep":
                var target = targetId is null ? NearestEnemy(actor) : enemies.GetValueOrDefault(targetId);
                if (target is null || !target.Attackable || actor.Position.Distance(target.Position) > 25 ||
                    !geometry.HasLineOfSight(actor.Position, target.Position)) return new(false, "invalid-role-target");
                if (effect == "addle")
                {
                    target.AddleUntil = Math.Max(target.AddleUntil, Tick + duration);
                }
                else
                {
                    if (target.Definition.IsBoss || target.ControlImmuneUntil > Tick) return new(false, "target-control-immune");
                    foreach (var enemy in enemies.Values.Where(enemy => enemy.Attackable && !enemy.Definition.IsBoss &&
                                 enemy.ControlImmuneUntil <= Tick && enemy.Position.Distance(target.Position) <= 5))
                        enemy.SleepUntil = Tick + duration;
                }
                break;
            default: return null;
        }
        var cooldown = Gameplay.AtLevel(ability, "cooldownByPermanentLevel", actor.PermanentLevel,
            Gameplay.Number(ability, "cooldownSeconds"));
        actor.StartCooldown(ability.Id, Tick, Seconds(cooldown));
        // Role oGCDs lock like every other oGCD (0 for catalogs without kits, so legacy traces are unchanged).
        if (AnimationLockTicks(actor, ability) is var roleLock and > 0) actor.AnimationLockUntil = Tick + roleLock;
        Emit("utility-used", actor.Id, targetId, ability.Id, 0, SourceAction(ability), actor.Id + ":utility:" + ++actor.CastCounter,
            "role-effect", Tick, Tick);
        return new(true, "accepted");
    }

    private void ProtectAgainstWarnings(ActorState actor)
    {
        AbilityDefinition? Role(string effect) => actor.Abilities.Keys.Select(catalog.Ability)
            .FirstOrDefault(ability => Gameplay.Text(ability, "roleEffect") == effect);
        var addle = Role("addle");
        var surecast = Role("surecast");
        bool Ready(AbilityDefinition? ability) => ability is not null && actor.Cooldowns.GetValueOrDefault(ability.Id) <= Tick;
        var canAddle = Ready(addle);
        var canSurecast = Ready(surecast);
        if (!canAddle && !canSurecast) return;
        foreach (var enemy in enemies.Values)
        {
            if (enemy.Health <= 0 || enemy.Telegraph is not { } warning || enemy.PendingAttack is not { } attack) continue;
            var impact = Math.Max(warning.ResolvesAt, Math.Max(enemy.SleepUntil, enemy.FrozenUntil));
            if (impact > Tick + 2 * TicksPerSecond) continue;
            bool Threatened(ActorState target) => target.Health > 0 && (warning.Shape == "single"
                ? enemy.AttackTargetId == target.Id : InTelegraph(ExpectedPosition(target, impact), warning));
            if (canSurecast && (attack.KnockbackMeters > 0 || attack.InterruptsCast && actor.Cast?.CompletesAt > impact) &&
                Threatened(actor) && BeginAbility(actor, surecast!, null, null, false).Accepted)
                canSurecast = false;
            if (canAddle && enemy.Attackable && attack.Damage > 0 && enemy.AddleUntil <= impact && actors.Values.Any(Threatened) &&
                BeginAbility(actor, addle!, enemy.Definition.Id, null, false).Accepted)
                canAddle = false;
            if (!canAddle && !canSurecast) break;
        }
    }
}
