namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private void ValidateEnemyDefinition(EnemyDefinition enemy, int depth, HashSet<string> ids, bool reserveId = true)
    {
        if (depth > 8 || string.IsNullOrWhiteSpace(enemy.Id) || enemy.MaxHealth <= 0 || enemy.ExperienceReward < 0 ||
            enemy.NativeMaterialVariant <= 0 || !FiniteRange(enemy.ModelScale, 0.001, 1000) ||
            !FiniteRange(enemy.PursuitSpeed,0,12) || !FiniteRange(enemy.MeleeReach,0.1,15) ||
            !geometry.CanStand(enemy.Position) || reserveId && !ids.Add(enemy.Id)) throw new ArgumentException("Invalid/duplicate encounter enemy definition.");
        if (enemy.OnDefeat is { } defeat)
        {
            if (!FiniteRange(defeat.StunSeconds, 0, 3600) || !FiniteRange(defeat.VulnerabilitySeconds, 0, 3600) ||
                !FiniteRange(defeat.DamageTakenMultiplier, 1, 100)) throw new ArgumentException("Invalid linked defeat effect.");
            if (defeat.Area is { } area) ValidateArea(area);
        }
        var phaseIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (var phase in enemy.Phases ?? [])
        {
            if (string.IsNullOrWhiteSpace(phase.Id) || !phaseIds.Add(phase.Id) ||
                !double.IsFinite(phase.HealthFraction) || phase.HealthFraction <= 0 || phase.HealthFraction >= 1)
                throw new ArgumentException("Invalid encounter phase.");
            foreach (var child in phase.Spawns) ValidateEnemyDefinition(child, depth + 1, ids, reserveId);
            ValidateSequence(phase.ReplaceAttacks);
            foreach (var attack in phase.ReplaceAttacks ?? []) ValidateAttack(attack, depth, ids);
        }
        ValidateSequence(enemy.Attacks);
        foreach (var attack in enemy.Attacks ?? []) ValidateAttack(attack, depth, ids);
    }

    private static void ValidateSequence(IReadOnlyList<EnemyAttackDefinition>? kit)
    {
        if (kit is null) return;
        for (int i=0; i<kit.Count; i++)
        {
            var a = kit[i];
            if (!a.Once && a.AfterResolved is null) continue;
            if (a.IsAuto || a.ActionId <= 0 || kit.Count(k => k.Id == a.Id) != 1 ||
                (a.AfterResolved is { } prev && !kit.Take(i).Any(k => k.Once && k.Id == prev)))
                throw new ArgumentException("Invalid one-shot skill sequence.");
        }
    }

    private void ValidateAttack(EnemyAttackDefinition attack, int depth, HashSet<string> ids)
    {
        if (string.IsNullOrWhiteSpace(attack.Id) || !FiniteRange(attack.TelegraphSeconds, 0.01, 3600) ||
            !FiniteRange(attack.RecoverySeconds, 0.01, 3600) || !FiniteRange(attack.Radius, 0.01, 10000) ||
            !FiniteRange(attack.InnerRadius, 0, attack.Radius - 0.000001) || !FiniteRange(attack.AngleDegrees, 0.01, 360) ||
            attack.Damage < 0 || !FiniteRange(attack.KnockbackMeters, 0, 1000) ||
            !FiniteRange(attack.BindSeconds, 0, 3600) || attack.SourceBindStatusId < 0 ||
            (attack.BindSeconds > 0) != (attack.SourceBindStatusId > 0) ||
            !new[] { "circle", "cone", "donut", "line", "single" }.Contains(attack.Shape) ||
            !new[] { "physical", "magical" }.Contains(attack.DamageKind)) throw new ArgumentException("Invalid encounter attack.");
        if (attack.Cover is { } blocks && (attack.Shape == "single" || blocks.Count is 0 or > 64 ||
            blocks.Any(b => b is null || !b.Center.IsFinite || !FiniteRange(b.Radius, .01, 100) || !FiniteRange(b.Height,.01,100))))
            throw new ArgumentException("Invalid ground attack cover.");
        if (attack.Poison is { } poison) ValidatePoison(poison);
        if (attack.PersistentArea is { } area) ValidateArea(area);
        if (attack.SpawnOnResolve is { } enemy) ValidateEnemyDefinition(enemy, depth + 1, ids, false);
    }
    private static bool FiniteRange(double value, double minimum, double maximum) => double.IsFinite(value) && value >= minimum && value <= maximum;
    private static void ValidatePoison(PoisonEffectDefinition poison)
    {
        if (string.IsNullOrWhiteSpace(poison.Id) || poison.DamagePerTick < 0 ||
            !FiniteRange(poison.DurationSeconds, 0.01, 3600) || !FiniteRange(poison.TickSeconds, 0.01, poison.DurationSeconds))
            throw new ArgumentException("Invalid poison status definition.");
    }
    private static void ValidateArea(AreaEffectDefinition area)
    {
        if (string.IsNullOrWhiteSpace(area.Id) || area.DamagePerTick < 0 || !FiniteRange(area.DurationSeconds, 0.01, 3600) ||
            !FiniteRange(area.TickSeconds, 0.01, area.DurationSeconds) || !FiniteRange(area.Radius, 0.01, 10000) ||
            !FiniteRange(area.SlowMultiplier, 0.05, 1)) throw new ArgumentException("Invalid persistent area definition.");
        if (area.Poison is { } poison) ValidatePoison(poison);
    }
}
