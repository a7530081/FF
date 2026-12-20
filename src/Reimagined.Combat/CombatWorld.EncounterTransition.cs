namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // One opt-in, single-opponent encounter. The held identity is the live
    // object, not its ID: re-adding an identically named enemy never inherits it.
    private sealed record EncounterHold(EnemyState Enemy, ActorState Player, string Phase);
    private EncounterHold? encounterHold;

    /// <summary>Reserve the last point for a declared, single checkpoint.
    /// Only a server-side field director can arm it, before the first hit.</summary>
    public bool ReserveLastHealth(string actorId, string runId, string enemyId, string phase)
    {
        if (encounterHold != null || string.IsNullOrWhiteSpace(runId) || string.IsNullOrWhiteSpace(phase) ||
            actors.Count != 1 || enemies.Count != 1 ||
            !actors.TryGetValue(actorId, out var player) || player.Health <= 0 || player.RunId != runId ||
            !enemies.TryGetValue(enemyId, out var enemy) || !enemy.Attackable ||
            enemy.Health < 3 || enemy.Health != enemy.Definition.MaxHealth ||
            enemy.Definition.Phases is not [{ Spawns.Count: 0 } checkpoint] || checkpoint.Id != phase ||
            Math.Floor(checkpoint.HealthFraction * enemy.Health) != 1 ||
            enemy.TriggeredPhases.Count != 0) return false;
        encounterHold = new(enemy, player, phase);
        return true;
    }

    /// <summary>Re-enter combat after the live phase event. The actor and
    /// enemy must still be the original generation and the enemy at 1 HP.</summary>
    public bool ResumeLastHealth(string actorId, string runId, string enemyId, string phase,
        int healthPercent, int bindSeconds, out int restoredHp)
    {
        restoredHp = 0;
        if (healthPercent is < 1 or > 100 || bindSeconds is < 1 or > 3600 ||
            encounterHold is not { } hold || hold.Phase != phase || actors.Count != 1 || enemies.Count != 1 ||
            !actors.TryGetValue(actorId, out var player) || !ReferenceEquals(player, hold.Player) ||
            player.Health <= 0 || player.RunId != runId ||
            !enemies.TryGetValue(enemyId, out var enemy) || !ReferenceEquals(enemy, hold.Enemy) ||
            enemy.Health != 1 || !enemy.TriggeredPhases.Contains(phase)) return false;

        encounterHold = null;
        restoredHp = enemy.Health = (int)((enemy.Definition.MaxHealth * (long)healthPercent + 99) / 100);
        // Use the existing removable bind. Casting and ordinary attacks continue.
        long expires = Tick + Seconds(bindSeconds);
        if (!ConsumePaeanWard(player, "bind") && (player.Bind is null || player.Bind.ExpiresAt < expires))
            player.Bind = new StatusSnapshot("bind", enemyId, expires, 0, 0, 13, Tick);
        Emit("enemy-phase-resumed", enemyId, actorId, phase, restoredHp, 0, null);
        return true;
    }

    public bool EncounterBound(string actorId, string enemyId) =>
        actors.TryGetValue(actorId, out var player) && IsBound(player) && player.Bind!.SourceId == enemyId;
}
