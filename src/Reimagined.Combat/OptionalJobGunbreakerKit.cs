// Adapted from work/e27/lanes/kit-GNB/kit-GNB.patch, GunbreakerKit.cs.
// Only the isolated job catalogue enters these handlers. See the optional-jobs audit for source limits.
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private static bool StatusReachedLevel(ActorState actor, JsonElement definition) => actor.PermanentLevel >= Prop(definition, "fromLevel", 1);

    private bool ConsumeSkipped(KitStatus status) => status.StartedAt == Tick && FlagOf(status.Definition, "survivesSameAction");

    private void GnbStatusApplied(ActorState recipient, JsonElement definition)
    {
        var fraction = Prop(definition, "healthCapFraction");
        if (fraction <= 0 || recipient.Health <= 0) return;
        var limit = Math.Max(1, (int)Math.Round(recipient.MaxHealth * fraction));
        if (recipient.Health > limit) recipient.Health = limit;
    }

    /// <summary>A gap closer with no damage cannot take the attack path (AfterAttackResolved); it is a utility. Null when the ability is not one.</summary>
    private CombatCommandResult? GapCloserUtility(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        if (!Gameplay.Flag(ability, "gapCloser") || Gameplay.IsAttack(ability)) return null;
        var enemy = targetId is not null ? enemies.GetValueOrDefault(targetId) : NearestEnemy(actor);
        if (enemy is not { Attackable: true } || !CanReachSpellTarget(actor, ability, enemy.Position)) return new(false, "invalid-role-target");
        ApplyGapCloser(actor, ability, enemy);
        return new(true, "accepted");
    }
}
