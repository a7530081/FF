using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>Executes data strategies (rules and selectors) and oGCD weaving. No ability ids appear here.</summary>
public sealed partial class CombatWorld
{
    private static readonly IReadOnlyList<StrategyStepData> DefaultStrategy =
        StrategyConditions.DefaultSteps.Select(selector => new StrategyStepData { Selector = selector }).ToArray();

    private IReadOnlyList<StrategyStepData> StrategySteps(ActorState actor)
    {
        if (catalog.Kits.TryGetValue(actor.JobId, out var kit) && kit.Strategy is { } strategy)
            foreach (var bracket in strategy.Brackets)
                if (bracket.FromLevel <= actor.PermanentLevel && actor.PermanentLevel <= bracket.ToLevel) return bracket.Steps;
        return DefaultStrategy;
    }

    /// <summary>A rule: when all conditions hold, try its abilities in order. Weave rules wait for an oGCD window.</summary>
    private bool RunRule(StrategyStepData step, PlanContext plan, bool weaving = false)
    {
        var actor = plan.Actor;
        if (step.Weave != weaving) return false;
        if (!plan.TargetAcquired && step.Target is "enemy" && AcquireTarget(plan)) return !weaving;
        if (step.Target is "enemy" && plan.Enemy is null) return false;
        foreach (var condition in step.Parsed)
            if (Evaluate(condition, plan) == condition.Negate) return false;
        foreach (var id in step.Do)
        {
            if (!actor.Abilities.ContainsKey(id)) continue;
            var ability = catalog.Ability(id);
            if (ability.MinPermanentLevel > actor.PermanentLevel) continue;
            if (actor.Cooldowns.GetValueOrDefault(id) > Tick) continue;
            if (weaving && !CanWeave(actor, ability)) continue;
            var target = RuleTarget(step.Target, actor, plan.Enemy);
            if (step.Target != "enemy" && step.Target != "self" && target is null) continue;
            if (BeginAbility(actor, ability, target, null, false).Accepted)
            {
                Emit("strategy-rule", actor.Id, target, ability.Id, 0, SourceAction(ability), null, step.Id ?? "");
                return !step.Weave;
            }
        }
        return false;
    }

    private string? RuleTarget(string kind, ActorState actor, EnemyState? enemy) => kind switch
    {
        "self" => actor.Id,
        "ally-lowest" => actors.Values.Where(a => a.Health > 0).OrderBy(a => (double)a.Health / a.MaxHealth)
            .ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault()?.Id,
        "ally-dead" => actors.Values.Where(a => a.Health <= 0).OrderBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault()?.Id,
        "cotank" => actors.Values.FirstOrDefault(a => a != actor && a.Health > 0 && catalog.Job(a.JobId).PartyRole == "tank")?.Id,
        _ => enemy?.Definition.Id
    };


    /// <summary>Called every tick while the GCD rolls: fires weave rules of the actor's data strategy.</summary>
    private void PlanWeave(ActorState actor) => AutoDecide(() => { PlanWeaveCore(actor); return true; });

    private void PlanWeaveCore(ActorState actor)
    {
        if (!actor.AutoCast || !actor.JobWeaponReady || actor.Cast is not null || actor.NextCastAt <= Tick || actor.AnimationLockUntil > Tick) return;
        if (actor.Intent is not null) return;      // E8: a client-timed actor waits for its client's request (ClientTimed.cs)
        if (UsesElementalRotation(actor)) { if (!PlanSpecWeave(actor, NearestEnemy(actor))) PlanElementalWeave(actor); return; }
        if (UsesRoleRotation(actor)) { PlanRoleWeave(actor); return; }
        var steps = StrategySteps(actor);
        if (ReferenceEquals(steps, DefaultStrategy) || !steps.Any(s => s.Weave)) return;
        var plan = new PlanContext(actor, catalog.Build(actor.BuildId));
        foreach (var step in steps.Where(s => s.Weave))
            if (RunRule(step, plan, weaving: true) || actor.AnimationLockUntil > Tick) return;
    }

    private bool Evaluate(StrategyCondition c, PlanContext plan)
    {
        var actor = plan.Actor;
        var enemy = plan.Enemy;
        double Pct(int value, int max) => max <= 0 ? 0 : 100.0 * value / max;
        bool Num(double value) => StrategyConditions.Compare(value, c.Op!, c.Number);
        AbilityDefinition? Owned(string id) => actor.Abilities.ContainsKey(id) ? catalog.Ability(id) : null;
        KitStatus? TargetStatus(string id) => enemy is null ? null : EnemyStatus(enemy, actor.Id, id);
        switch (c.Kind)
        {
            case "target.boss": return enemy?.Definition.IsBoss == true;
            case "target.exists": return enemy is { Attackable: true };
            case "moving": return actor.MoveInput != default && !IsBound(actor);
            case "in_combat": return enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0);
            case "tank.role": return catalog.Job(actor.JobId).PartyRole == "tank";
            case "burst.window":
                return actor.BurstPolicy == "cooldown" || actor.BurstPolicy == "situational" && enemy is not null &&
                    (enemy.Definition.IsBoss || enemies.Values.Count(t => t.Attackable && t.Position.Distance(enemy.Position) <= 5) >= 3);
            case "tank.has_enmity":
                return enemies.Values.Where(e => e.Attackable && e.Enmity.Count > 0).All(e => EnmityTarget(e) == actor);
            case "target.not_targeting_self": return enemy is not null && EnmityTarget(enemy) != actor;
            case "target.casting" or "enemy.casting.interruptible": return enemy is not null && CastInterruptible(enemy);
            case "incoming.raidwide": return enemies.Values.Any(e => e.Telegraph is { } t && t.Shape != "single" &&
                actors.Values.Count(a => a.Health > 0 && InTelegraph(a.Position, t)) >= Math.Min(2, actors.Count));
            case "incoming.knockback": return enemies.Values.Any(e => e.Telegraph is { } t && e.PendingAttack is { KnockbackMeters: > 0 } && InTelegraph(actor.Position, t));
            case "enemy.on_other_than_self": return enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0 && EnmityTarget(e) is { } v && v != actor);
            case "combat.in_melee_range" or "enemy.in_melee_of_me": return enemy is not null && actor.Position.Distance(enemy.Position) <= 3.5;
            case "not_in_combat": return !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0);
            case "combat.imminent": return enemies.Values.Any(e => e.Attackable) && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0);
            case "party.debuff.cleansable" or "ally.has_debuff": return actors.Values.Any(a => a.Health > 0 && RemovableStatus(a) is not null);
            case "time.since.combat.start": return Num(CombatSeconds());
            case "party.member.hp.pct":
                return Num(actors.Values.Where(a => a.Health > 0).Select(a => Pct(a.Health, a.MaxHealth)).DefaultIfEmpty(100).Min());
            case "party.avg.hp.pct": return Num(actors.Values.Where(a => a.Health > 0).Select(a => Pct(a.Health, a.MaxHealth)).DefaultIfEmpty(100).Average());
            case "tank.hp.pct": return Num(actors.Values.Where(a => a.Health > 0 && catalog.Job(a.JobId).PartyRole == "tank")
                .Select(a => Pct(a.Health, a.MaxHealth)).DefaultIfEmpty(100).Min());
            case "combo.window": return actor.LastWeaponskill is not null && Tick < actor.ComboUntil;
            case "gcd.ready": return actor.NextCastAt <= Tick && actor.Cast is null;
            case "weave.window": return actor.NextCastAt > Tick && actor.Cast is null && actor.AnimationLockUntil <= Tick;
            case "incoming.tankbuster":
                return enemies.Values.Any(e => e.Telegraph is { } t && t.Shape == "single" && e.AttackTargetId == actor.Id);
            case "party.cotank.present": return RuleTarget("cotank", actor, enemy) is not null;
            case "party.healer.dead": return actors.Values.Any(a => a.Health <= 0 && catalog.Job(a.JobId).PartyRole == "healer");
            case "level": return Num(actor.PermanentLevel);
            case "mp": return Num(actor.Mana);
            case "mp.pct": return Num(Pct(actor.Mana, actor.MaxMana));
            case "self.hp.pct": return Num(Pct(actor.Health, actor.MaxHealth));
            case "target.hp.pct": return enemy is not null && Num(Pct(enemy.Health, enemy.Definition.MaxHealth));
            case "party.lowest.hp.pct":
                return Num(actors.Values.Where(a => a.Health > 0).Select(a => Pct(a.Health, a.MaxHealth)).DefaultIfEmpty(100).Min());
            case "party.below.hp.pct": return Num(actors.Values.Count(a => a.Health > 0 && Pct(a.Health, a.MaxHealth) < 80));
            case "party.dead": return Num(actors.Values.Count(a => a.Health <= 0));
            case "target.ttk": return enemy is not null && Num(TimeToKill(enemy));
            case "gcd.remaining": return Num(Math.Max(0, actor.NextCastAt - Tick) / (double)TicksPerSecond);
            case "combo.remaining": return Num(Math.Max(0, actor.ComboUntil - Tick) / (double)TicksPerSecond);
            case "enemies.near.target" or "enemies.near.self":
            {
                var center = c.Kind == "enemies.near.self" ? actor.Position : enemy?.Position ?? actor.Position;
                var radius = double.Parse(c.Argument!, System.Globalization.CultureInfo.InvariantCulture);
                return Num(enemies.Values.Count(e => e.Attackable && e.Position.Distance(center) <= radius));
            }
            case "gauge": return Num(actor.Gauge(c.Argument!));
            case "charges": return Owned(c.Argument!) is { } charged && Num(ChargesAvailable(actor, charged));
            case "cooldown.remaining": return Num(Math.Max(0, actor.Cooldowns.GetValueOrDefault(c.Argument!) - Tick) / (double)TicksPerSecond);
            case "cooldown.ready": return Owned(c.Argument!) is { } ready && actor.Cooldowns.GetValueOrDefault(ready.Id) <= Tick;
            case "can_use": return Owned(c.Argument!) is { } usable && usable.MinPermanentLevel <= actor.PermanentLevel &&
                actor.Cooldowns.GetValueOrDefault(usable.Id) <= Tick && GaugeRestriction(actor, usable) is null && ResourceRestriction(actor, usable) is null;
            case "combo.last": return actor.LastWeaponskill == c.Argument && Tick < actor.ComboUntil;
            // E22 spec atoms: MP (and aspect cost rules) cover the ability now; engine proc flags.
            case "afford": return Owned(c.Argument!) is { } affordable && ResourceRestriction(actor, affordable) is null && ManaCost(actor, affordable).Cost <= actor.Mana;
            case "proc": return (c.Argument switch
            {
                "thunderhead" => actor.Thunderhead,
                "firestarter" => actor.Firestarter,
                "hawkseye" => (actor.HawksEye?.ExpiresAt ?? 0) > Tick,
                _ => false
            }) == (c.Mode != "absent");
            case "status.self": return (ActiveStatus(actor, c.Argument!) is not null) == (c.Mode != "absent");
            case "status.target": return c.Argument!.Split('|').Any(arg => TargetStatus(arg) is not null || enemy?.Dots.TryGetValue(actor.Id, out var dot) == true &&
                dot.AbilityId == arg && dot.ExpiresAt > Tick) == (c.Mode != "absent");
            case "status.ally": return actors.Values.Any(a => a.Health > 0 && ActiveStatus(a, c.Argument!) is not null) == (c.Mode != "absent");
            case "status.self.remaining":
                return Num(ActiveStatus(actor, c.Argument!) is { } own ? (own.ExpiresAt - Tick) / (double)TicksPerSecond : 0);
            case "status.target.remaining":
            {
                // E22: "a|b|name" = any of the alternatives (a DoT name applied by several abilities); the longest remaining counts.
                var remaining = c.Argument!.Split('|').Select(arg => TargetStatus(arg) is { } s ? (s.ExpiresAt - Tick) / (double)TicksPerSecond
                    : enemy?.Dots.TryGetValue(actor.Id, out var d) == true && d.AbilityId == arg ? (d.ExpiresAt - Tick) / (double)TicksPerSecond : 0).Max();
                return Num(Math.Max(0, remaining));
            }
            default: throw new InvalidOperationException("Unhandled strategy condition " + c.Kind);
        }
    }

    private long combatStartedAt = -1;
    private double CombatSeconds()
    {
        var engaged = enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0);
        if (!engaged) { combatStartedAt = -1; return 0; }
        if (combatStartedAt < 0) combatStartedAt = Tick;
        return (Tick - combatStartedAt) / (double)TicksPerSecond;
    }
}
