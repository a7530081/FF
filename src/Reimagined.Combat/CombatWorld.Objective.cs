namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // A timed objective can share the arena with actors the automatic rotation must not attack.
    // Honour intentional target changes and let manual attacks keep their normal consequences.
    public string? AutomaticObjective { get; set; }

    private bool AllowedObjective(ActorState actor, string candidate) =>
        AutomaticObjective == null || candidate == (actor.PreferredTargetId is { } selected &&
            enemies.TryGetValue(selected, out var enemy) && enemy.Attackable ? selected : AutomaticObjective);

    /// <summary>
    /// A scripted race can pit two already spawned, passive objective actors against each other.
    /// This is a world operation, not a player hit. No enmity, XP, damage sample, limit gauge or
    /// player defeat event is created. Both definitions must still match their live placements.
    /// </summary>
    public bool TryStrikeObjective(EnemyDefinition source, EnemyDefinition target, int damage, out int remaining)
    {
        remaining = 0;
        static bool Passive(EnemyDefinition def) => def is
        {
            Attacks.Count: 0, ExperienceReward: 0, IsBoss: false, Targetable: true,
            PursuitSpeed: 0, Phases: null, OnDefeat: null
        };
        if (damage <= 0 || source.Id == target.Id || !Passive(source) || !Passive(target) ||
            !enemies.TryGetValue(source.Id, out var caster) || caster.Definition != source || !caster.Attackable ||
            !enemies.TryGetValue(target.Id, out var goal) || goal.Definition != target || !goal.Attackable)
            return false;
        int applied = Math.Min(goal.Health, damage);
        remaining = goal.Health -= applied;
        if (remaining == 0) goal.Dots.Clear();
        Emit("objective-strike", source.Id, target.Id, null, applied, 0, source.Id);
        return true;
    }
}
