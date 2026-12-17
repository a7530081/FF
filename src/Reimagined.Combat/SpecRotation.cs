using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E22 data-driven rotation (owner 2026-12-08: each job automatically uses the best rotation its owned skills allow; rotations are judged
/// from the skills' own content). The planner input is the job's spec rotation (data/jobs/spec-rotations/&lt;job&gt;.json, translated by
/// tools/job_audit/spec_rotations.py from work/lane-rotations/derive/derived-rotations.json). Role duties stay in front: healer support
/// (raise, heals), tank duties (interrupt, provoke, mitigation, stance), Second Wind. Players and AI companions use the same path.
/// List choice per bracket: AoE when enemies within 5 m of the target reach the spec's aoeMinTargets; the solo list (chain of at-level field
/// monsters facing the player, no positionals) when the actor fights alone against a non-boss; else the party single-target list.
/// An entry fires when its conditions hold and its ability is owned (level, job quest: the original kit), ready and in reach. When no
/// GCD entry fires the previous planner runs, so the actor never idles while a legal attack exists.
/// </summary>
public sealed partial class CombatWorld
{
    private SpecBracket? SpecFor(ActorState actor) =>
        rules.SpecRotations && catalog.Kits.TryGetValue(actor.JobId, out var kit) && kit.Spec is { } spec ? spec.For(actor.PermanentLevel) : null;

    private bool SpecSolo(ActorState actor, EnemyState enemy) =>
        !enemy.Definition.IsBoss && !actors.Values.Any(a => a != actor && a.Health > 0);

    private List<SpecEntry> SpecGcdList(ActorState actor, SpecBracket bracket, EnemyState enemy, out string name)
    {
        if (bracket.AoeMinTargets is { } n && bracket.Aoe.Count > 0 && EnemiesAround(enemy.Position, 5) >= n) { name = "aoe"; return bracket.Aoe; }
        if (bracket.Solo is { Count: > 0 } solo && SpecSolo(actor, enemy)) { name = "solo"; return solo; }
        name = "st";
        return bracket.St;
    }

    /// <summary>Off the GCD: flagged oGCDs and utilities (no attack, transition, heal, raise or cast role: they never start the GCD, BeginAbility).</summary>
    private bool SpecOffGlobal(AbilityDefinition a) =>
        IsOffGlobal(a) || !DancerGcdAction(a) && !Gameplay.IsAttack(a) && !Gameplay.IsTransition(a) && !Gameplay.IsHeal(a) && !Raises(a) && !CastRole(a) && !CastSelfUtility(a);

    private bool SpecConditionsHold(SpecEntry entry, PlanContext plan)
    {
        foreach (var condition in entry.Parsed)
            if (Evaluate(condition, plan) == condition.Negate) return false;
        return true;
    }

    private string SpecTarget(ActorState actor, AbilityDefinition ability, EnemyState enemy) =>
        Gameplay.IsAttack(ability) || Gameplay.Number(ability, "dotPotency") > 0 || Gameplay.Number(ability, "potency") > 0 ? enemy.Definition.Id : actor.Id;

    /// <summary>GCD from the spec. Returns true when an ability started.</summary>
    private bool PlanSpecGcd(ActorState actor, EnemyState enemy)
    {
        if (SpecFor(actor) is not { } bracket) return false;
        var list = SpecGcdList(actor, bracket, enemy, out var name);
        var plan = new PlanContext(actor, catalog.Build(actor.BuildId)) { Enemy = enemy, TargetAcquired = true, Known = Acquired(actor) };
        foreach (var entry in list)
        {
            var ability = catalog.Ability(entry.Do);
            if (!OwnedAction(actor, ability) || SpecOffGlobal(ability) || !ReadyAction(actor, ability)) continue;
            var target = SpecTarget(actor, ability, enemy);
            if (target == enemy.Definition.Id && !(Gameplay.Flag(ability, "areaCenteredOnCaster") ? AreaHits(actor, ability, enemy) > 0 : CanReachSpellTarget(actor, ability, enemy.Position)))
                continue;
            if (!SpecConditionsHold(entry, plan)) continue;
            if (RoleUse(actor, ability, target, "spec." + name)) return true;
        }
        // No GCD entry holds (THM in Astral Fire without MP for Fire: the spec leaves the turn to Transpose). The derived simulator lets an
        // oGCD that missed its weave slot clip the GCD once (derive notes-head.md 2: a 2.0 s hard cast on a 2.5 s GCD leaves no 0.6 s slot).
        return PlanSpecOgcd(actor, bracket, enemy, plan, weaving: false);
    }

    private bool PlanSpecOgcd(ActorState actor, SpecBracket bracket, EnemyState enemy, PlanContext plan, bool weaving)
    {
        var solo = bracket.SoloOgcd is not null && SpecSolo(actor, enemy);
        foreach (var entry in solo ? bracket.SoloOgcd! : bracket.Ogcd)
        {
            var ability = catalog.Ability(entry.Do);
            if (!OwnedAction(actor, ability) || !SpecOffGlobal(ability) || !ReadyAction(actor, ability) || weaving && !CanWeave(actor, ability)) continue;
            var target = SpecTarget(actor, ability, enemy);
            if (target == enemy.Definition.Id && !(Gameplay.Flag(ability, "areaCenteredOnCaster") ? AreaHits(actor, ability, enemy) > 0 : CanReachSpellTarget(actor, ability, enemy.Position)))
                continue;
            if (!SpecConditionsHold(entry, plan)) continue;
            if (RoleUse(actor, ability, target, (solo ? "spec.soloOgcd" : "spec.ogcd") + (weaving ? "" : ".clip"), weaving)) return true;
        }
        return false;
    }

    /// <summary>oGCD weave from the spec (solo list when alone). Returns true when the bracket exists (the spec owns the weave decision).</summary>
    private bool PlanSpecWeave(ActorState actor, EnemyState? enemy)
    {
        if (SpecFor(actor) is not { } bracket) return false;
        if (enemy is null || !InCombat()) return true;
        var plan = new PlanContext(actor, catalog.Build(actor.BuildId)) { Enemy = enemy, TargetAcquired = true, Known = Acquired(actor) };
        PlanSpecOgcd(actor, bracket, enemy, plan, weaving: true);
        return true;
    }
}
