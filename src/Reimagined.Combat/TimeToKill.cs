using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// Time-to-kill estimator (docs/auto-rotation-design.md 3.6.3, plan step 4). Rolling party damage rate on each enemy over the
/// last <see cref="TtkWindowTicks"/>; at least <see cref="TtkMinimumSpanTicks"/> of samples and two hits are needed.
/// Below that: a boss reads 999 s, a non-boss whose remaining HP is within one party volley (the sum of every living ally's
/// most recent single hit) reads 0 s, anything else 999 s. All numbers are implementation_choice: none of the tools read
/// (RSR, BMR, Wrath at the revisions recorded in the design) exposes its estimator; RSR's BLM_Reborn only consumes one
/// (ThunderTtkThreshold 9.0, ab85a41d0d).
/// </summary>
public sealed partial class CombatWorld
{
    private const long TtkWindowTicks = 8 * TicksPerSecond;
    private const long TtkMinimumSpanTicks = 3 * TicksPerSecond;
    private const double TtkUnknownSeconds = 999;

    /// <summary>Called by DamageEnemy for every friendly hit that removed HP.</summary>
    private void RecordDamageSample(EnemyState enemy, ActorState actor, int dealt)
    {
        if (dealt <= 0) return;
        enemy.DamageSamples.Enqueue((Tick, dealt));
        actor.LastHitDamage = dealt;
        actor.LastHitAt = Tick;
        PruneDamageSamples(enemy);
    }

    private void PruneDamageSamples(EnemyState enemy)
    {
        while (enemy.DamageSamples.Count > 0 && enemy.DamageSamples.Peek().Tick < Tick - TtkWindowTicks) enemy.DamageSamples.Dequeue();
    }

    /// <summary>Seconds until the party kills this enemy at its recent damage rate (see the class comment for defaults).</summary>
    private double TimeToKill(EnemyState enemy)
    {
        if (!enemy.Attackable) return 0;
        PruneDamageSamples(enemy);
        if (enemy.DamageSamples.Count >= 2)
        {
            var span = Tick - enemy.DamageSamples.Peek().Tick;
            if (span >= TtkMinimumSpanTicks)
            {
                var total = enemy.DamageSamples.Sum(sample => (double)sample.Amount);
                var rate = total / (span / (double)TicksPerSecond);
                return rate <= 0 ? TtkUnknownSeconds : Math.Min(TtkUnknownSeconds, enemy.Health / rate);
            }
        }
        if (enemy.Definition.IsBoss) return TtkUnknownSeconds;
        var volley = actors.Values.Where(ally => ally.Health > 0).Sum(ally => (long)ally.LastHitDamage);
        return volley > 0 && enemy.Health <= volley ? 0 : TtkUnknownSeconds;
    }

    /// <summary>Diagnostic view of the estimator for rules-level checks (not used by the host).</summary>
    public double EstimateTimeToKill(string enemyId) =>
        enemies.TryGetValue(enemyId, out var enemy) ? TimeToKill(enemy) : 0;
}
