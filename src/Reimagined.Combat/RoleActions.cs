using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E27 lane data-role-actions: rules of the role actions (職能技能) added by data/jobs/role-actions/catalog-extension.json.
/// No ability id appears here; every effect is a key inside the ability's <c>applyStatus</c> definition (a <see cref="KitStatus"/>
/// on the actor or the enemy, so expiry, the snapshot EffectStatuses view and client right-click removal work as for other data
/// statuses). Status keys read here:
/// <list type="bullet">
/// <item><c>physicalLifestealFraction</c> (浴血 7542 / Status 84): HP restored = fraction x damage dealt by a physical hit of the
/// wearer (element "physical", a weaponskill, tag "physical", or the auto-attack); damage-over-time ticks excluded. The fraction is not in the TC
/// text (「一部分」); the data value is INFERRED (Status 84 raw Column3 = 25, web-sourced pre-5.0 tooltip 25%, to verify).</item>
/// <item><c>ignorePositionals</c> (真北 7546 / Status 1250): positional requirements are treated as met.</item>
/// <item><c>outgoingPhysicalMultiplier</c> / <c>outgoingMagicalMultiplier</c> on an enemy (牽制 7549 / Status 1195, TC text
/// 物理 -10% / 魔法 -5%): the enemy's hits are scaled; several such statuses do not stack (the strongest applies).</item>
/// <item><c>movementMultiplier</c> on an enemy (傷腿 7554, TC text 40% 加重 -> 0.6) and <c>bind</c> (傷足 7553 束縛): pursuit step.</item>
/// <item><c>endsOnCombat</c> (速行 7557 / Status 1199, text 進入戰鬥狀態後效果消失): removed once the party is in combat. The speed
/// factor of 速行 is not in local data (OPEN); no movement change is applied.</item>
/// </list>
/// Ability-level <c>roleEffect</c> values handled here (hostile targeting with range and sight like Addle): "feint", "leg-graze",
/// "foot-graze"; and "peloton" (refused in combat, TC text 戰鬥狀態下也無法重新生效). The status itself comes from applyStatus via
/// <see cref="FinishUtility"/>. Self statuses without a roleEffect (浴血, 真北) take the existing generic utility path.
/// </summary>
public sealed partial class CombatWorld
{
    private static bool RoleStatusFlag(KitStatus s, string key) =>
        s.Definition.ValueKind == JsonValueKind.Object && s.Definition.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.True;

    private static double RoleStatusNumber(KitStatus s, string key, double fallback) =>
        s.Definition.ValueKind == JsonValueKind.Object && s.Definition.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number
            ? v.GetDouble() : fallback;

    /// <summary>HOOK (UseUtility, after UseRole): role effects of the extension. Null when the ability carries none of them.</summary>
    private CombatCommandResult? UseRoleAction(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        var effect = Gameplay.Text(ability, "roleEffect");
        switch (effect)
        {
            case "feint":
            case "leg-graze":
            case "foot-graze":
            {
                var target = targetId is null ? NearestEnemy(actor) : enemies.GetValueOrDefault(targetId);
                if (target is null || !target.Attackable || actor.Position.Distance(target.Position) > Gameplay.Number(ability, "rangeMeters", 25) ||
                    !geometry.HasLineOfSight(actor.Position, target.Position)) return new(false, "invalid-role-target");
                FinishUtility(actor, ability, target.Definition.Id);
                return new(true, "accepted");
            }
            case "peloton":
                if (InCombat()) return new(false, "in-combat");
                FinishUtility(actor, ability, null);
                return new(true, "accepted");
            default:
                return null;
        }
    }

    /// <summary>HOOK (DamageEnemy, after "dealt" is known): 浴血 heals the attacker by a fraction of physical damage dealt.</summary>
    private void RoleActionLifesteal(ActorState actor, AbilityDefinition ability, int dealt, string instance)
    {
        if (dealt <= 0 || actor.Health <= 0 || actor.Statuses.Count == 0 || instance.Contains(":dot:", StringComparison.Ordinal)) return;
        var physical = ability.Id is AutoAttackId or AutoShotId || Gameplay.Element(ability) == "physical" || Gameplay.Flag(ability, "weaponskill") ||
            ability.Tags.Contains("physical");          // drg.dragonfire_dive: element fire, tag physical
        if (!physical) return;
        var fraction = 0.0;
        foreach (var s in ActiveStatuses(actor, Tick)) fraction = Math.Max(fraction, RoleStatusNumber(s, "physicalLifestealFraction", 0));
        if (fraction <= 0) return;
        var amount = Math.Clamp((int)Math.Floor(dealt * fraction), 0, actor.MaxHealth - actor.Health);
        if (amount <= 0) return;
        actor.Health += amount;
        Emit("healed", actor.Id, actor.Id, ability.Id, amount, SourceAction(ability), instance, "lifesteal");
    }

    /// <summary>HOOK (Enemies.cs hit and Healing.cs forecast, after Reprisal): 牽制-type outgoing damage factors on the enemy.</summary>
    private int RoleActionOutgoing(EnemyState enemy, string? damageKind, int damage, long at)
    {
        if (damage <= 0 || enemy.Statuses.Count == 0) return damage;
        var key = damageKind == "magical" ? "outgoingMagicalMultiplier" : "outgoingPhysicalMultiplier";
        var factor = 1.0;
        foreach (var s in enemy.Statuses.Values)
            if (s.ExpiresAt > at) factor = Math.Min(factor, RoleStatusNumber(s, key, 1));
        return factor >= 1 ? damage : (int)Math.Ceiling(damage * factor);
    }

    /// <summary>HOOK (PositionalMet, first line): 真北 makes every positional count as met.</summary>
    private bool RoleActionIgnoresPositionals(ActorState actor) =>
        actor.Statuses.Count > 0 && ActiveStatuses(actor, Tick).Any(s => RoleStatusFlag(s, "ignorePositionals"));

    /// <summary>HOOK (enemy pursuit, after the step is computed): 束縛 stops the step, 加重 scales it.</summary>
    private double RoleActionPursuitStep(EnemyState enemy, double step)
    {
        if (step <= 0 || enemy.Statuses.Count == 0) return step;
        var factor = 1.0;
        foreach (var s in enemy.Statuses.Values)
        {
            if (s.ExpiresAt <= Tick) continue;
            if (RoleStatusFlag(s, "bind")) return 0;
            factor = Math.Min(factor, RoleStatusNumber(s, "movementMultiplier", 1));
        }
        return step * Math.Max(0, factor);
    }

    /// <summary>HOOK (UpdateKit, per actor per tick): statuses flagged endsOnCombat (速行) end once the party is in combat.</summary>
    private void RoleActionTick(ActorState actor)
    {
        if (actor.Statuses.Count == 0) return;
        var gone = actor.Statuses.Where(kv => kv.Value.ExpiresAt > Tick && RoleStatusFlag(kv.Value, "endsOnCombat")).Select(kv => kv.Key).ToList();
        if (gone.Count == 0 || !InCombat()) return;
        foreach (var key in gone) actor.Statuses.Remove(key);
    }

    /// <summary>
    /// OPTIONAL HOOK (PlanRoleWeave, after the Second Wind rule): automatic use where the effect is unambiguous.
    /// role.bloodbath: in combat, HP below the planner's selfHealBelowFraction (the Second Wind threshold, project rule) and within
    /// melee reach of the enemy (the heal needs physical hits). role.feint: an enemy's telegraphed damaging attack resolves within 2 s,
    /// threatens a living party member and no feint-type status is on it (the same rule ProtectAgainstWarnings uses for Addle).
    /// 真北, 傷腿, 傷足 and 速行 are left to the player (manual); 親疏自行 is used by ProtectAgainstWarnings (roleEffect surecast).
    /// </summary>
    private bool PlanRoleActionWeave(ActorState actor, IReadOnlyList<AbilityDefinition> owned, EnemyState? enemy, double selfHealBelowFraction = 0.5)
    {
        static bool HasStatusKey(AbilityDefinition a, string key) =>
            StatusDefinitions(a, "applyStatus").Any(d => d.ValueKind == JsonValueKind.Object && d.TryGetProperty(key, out _));
        var bloodbath = owned.FirstOrDefault(a => IsOffGlobal(a) && HasStatusKey(a, "physicalLifestealFraction"));
        if (bloodbath is not null && enemy is not null && actor.Health < actor.MaxHealth * selfHealBelowFraction &&
            actor.Position.Distance(enemy.Position) <= 3.5 && !ActiveStatuses(actor, Tick).Any(s => RoleStatusNumber(s, "physicalLifestealFraction", 0) > 0) &&
            RoleUse(actor, bloodbath, actor.Id, "role.bloodbath", true)) return true;
        var feint = owned.FirstOrDefault(a => Gameplay.Text(a, "roleEffect") == "feint");
        if (feint is null || actor.Cooldowns.GetValueOrDefault(feint.Id) > Tick) return false;
        foreach (var e in enemies.Values.OrderBy(e => e.Definition.Id, StringComparer.Ordinal))
        {
            if (!e.Attackable || e.Telegraph is not { } warning || e.PendingAttack is not { } attack || attack.Damage <= 0 && attack.DamagePercent <= 0) continue;
            var impact = Math.Max(warning.ResolvesAt, Math.Max(e.SleepUntil, e.FrozenUntil));
            if (impact > Tick + 2 * TicksPerSecond) continue;
            if (e.Statuses.Values.Any(s => s.ExpiresAt > impact && RoleStatusNumber(s, "outgoingPhysicalMultiplier", 1) < 1)) continue;
            bool Threatened(ActorState target) => target.Health > 0 && (warning.Shape == "single"
                ? e.AttackTargetId == target.Id : InTelegraph(ExpectedPosition(target, impact), warning));
            if (actors.Values.Any(Threatened) && RoleUse(actor, feint, e.Definition.Id, "role.feint", true)) return true;
        }
        return false;
    }
}
