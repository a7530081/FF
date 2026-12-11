namespace Reimagined.Combat;

/// <summary>
/// Open-field plumbing: a field visit keeps one long-lived world whose enemy set is exactly the monsters currently
/// engaged (added when they aggro or are pulled, removed when they die, leash or the party wipes). Nothing here
/// changes encounter rules; the same auto-casting, AI movement and enemy logic run on whatever is present.
/// </summary>
public sealed partial class CombatWorld
{
    /// <summary>Encounter id reported while no encounter was spawned (open-field worlds).</summary>
    public const string OpenFieldEncounterId = "open-field";

    public IReadOnlyCollection<string> ActorIds => actors.Keys;
    public IReadOnlyCollection<string> EnemyIds => enemies.Keys;
    public int EnemyCount => enemies.Count;

    /// <summary>
    /// Add one enemy without resetting the encounter (other enemies, casts and targets stay). With
    /// <paramref name="aggroActorId"/> the enemy starts with that much enmity on the actor (aggro or pull).
    /// </summary>
    public void AddEnemy(EnemyDefinition definition, string? aggroActorId = null, double enmity = 1, string spawnEvent = "enemy-spawned")
    {
        var ids = new HashSet<string>(enemies.Keys, StringComparer.Ordinal);
        ValidateEnemyDefinition(definition, 0, ids);
        foreach (var attack in definition.Attacks ?? [])
            if (attack.TelegraphSeconds <= 0 || attack.RecoverySeconds <= 0 || attack.Radius <= 0 || attack.Damage < 0 ||
                attack.InnerRadius < 0 || attack.InnerRadius >= attack.Radius)
                throw new ArgumentException("Invalid readable attack definition.");
        if (encounterId.Length == 0) encounterId = OpenFieldEncounterId;
        SpawnEnemy(definition, spawnEvent);
        if (aggroActorId is not null && enemies.TryGetValue(definition.Id, out var added) && actors.ContainsKey(aggroActorId))
            added.Enmity[aggroActorId] = Math.Max(enmity, 1e-6);
    }

    /// <summary>Add enmity on an actor (a pull, or an ally joining an engaged monster).</summary>
    public void AddEnmity(string enemyId, string actorId, double amount)
    {
        if (!enemies.TryGetValue(enemyId, out var enemy) || !actors.ContainsKey(actorId)) return;
        enemy.Enmity[actorId] = enemy.Enmity.GetValueOrDefault(actorId) + Math.Max(amount, 1e-6);
    }

    /// <summary>Remove an enemy (defeated, leashed or despawned): targets, pulls, casts and areas that point at it are dropped.</summary>
    public bool RemoveEnemy(string enemyId, string reason)
    {
        if (!enemies.Remove(enemyId)) return false;
        foreach (var actor in actors.Values)
        {
            // A limit break is aimed at a ground point (TC TargetArea): it still lands when its target is removed.
            if (actor.Cast is { } cast && cast.TargetId == enemyId && cast.Ability.Category != Reimagined.Runs.AbilityCategory.Limit) CancelCast(actor, "target-removed");
            if (actor.TargetId == enemyId) actor.TargetId = null;
            if (actor.PreferredTargetId == enemyId) actor.PreferredTargetId = null;
            if (actor.PullTargetId == enemyId) actor.PullTargetId = null;
            actor.Nav.Reset();
        }
        foreach (var area in areas.Values.Where(area => area.SourceEnemyId == enemyId).ToArray()) areas.Remove(area.Id);
        Emit("enemy-removed", "world", enemyId, null, 0, 0, enemyId, reason);
        return true;
    }

    public bool TryGetEnemy(string enemyId, out CombatPoint position, out int health, out bool engaged)
    {
        position = default; health = 0; engaged = false;
        if (!enemies.TryGetValue(enemyId, out var enemy)) return false;
        position = enemy.Position; health = enemy.Health;
        engaged = enemy.Enmity.Any(pair => pair.Value > 0 && actors.TryGetValue(pair.Key, out var actor) && actor.Health > 0);
        return true;
    }

    /// <summary>The actor this enemy is currently attacking (highest enmity), if any.</summary>
    public string? EnemyTarget(string enemyId) =>
        enemies.TryGetValue(enemyId, out var enemy) && enemy.Health > 0 ? EnmityTarget(enemy)?.Id : null;

    public bool TryGetActor(string actorId, out CombatPoint position, out int health, out int maxHealth)
    {
        position = default; health = maxHealth = 0;
        if (!actors.TryGetValue(actorId, out var actor)) return false;
        position = actor.Position; health = actor.Health; maxHealth = actor.MaxHealth;
        return true;
    }

    /// <summary>Route-cache state of an enemy's AI movement (diagnostics and checks only).</summary>
    public string? EnemyNavDebug(string enemyId) => enemies.TryGetValue(enemyId, out var e)
        ? $"direct {e.Nav.Direct} path {e.Nav.Path.Count} index {e.Nav.Index} stuck {e.Nav.StuckTicks} unsticks {e.Nav.Unsticks} replans {e.Nav.Replans} next {e.Nav.NextCheck - Tick} preferPath {e.Nav.PreferPathUntil - Tick} sidestep {e.Nav.SidestepUntil - Tick}"
        : null;

    public bool IsCasting(string actorId) => actors.TryGetValue(actorId, out var actor) && actor.Cast is not null;
    public CombatPoint MoveInputOf(string actorId) => RequireActor(actorId).MoveInput;
    public string? TargetOf(string actorId) => RequireActor(actorId).TargetId;

    /// <summary>Put an actor at a point (mount travel, catch-up of a companion left behind). Cancels a cast and route.</summary>
    public void PlaceActor(string actorId, CombatPoint position)
    {
        var actor = RequireActor(actorId);
        if (!position.IsFinite) throw new ArgumentException("Position must be finite.");
        CancelCast(actor, "relocated");
        actor.Position = Grounded(position);
        actor.MoveInput = default;
        actor.Nav.Reset();
    }

    /// <summary>Full health and mana, statuses cleared (revive after a wipe, rest after a fight).</summary>
    public void RestoreActor(string actorId)
    {
        var actor = RequireActor(actorId);
        var wasDown = actor.Health <= 0;
        actor.Health = actor.MaxHealth;
        actor.Mana = actor.MaxMana;
        actor.Poisons.Clear();
        actor.Bind = null;
        actor.Barrier = 0;
        if (wasDown) Emit("actor-revived", actorId, null, null, actor.Health, 0, null);
    }

    /// <summary>Health to zero (server checks of defeat paths only; no combat rule calls this).</summary>
    public void DownActorForCheck(string actorId)
    {
        var actor = RequireActor(actorId);
        CancelCast(actor, "downed");
        actor.Health = 0;
    }

    /// <summary>E9 test aid (original-client route, labelled; only the OriginalFront "test hurt"/"test down" commands call it, no
    /// combat rule does): set an actor's health. Zero downs it with the same cancel and actor-downed event as a monster hit.</summary>
    public void SetHealthForTestAid(string actorId, int health)
    {
        var actor = RequireActor(actorId);
        actor.Health = Math.Clamp(health, 0, actor.MaxHealth);
        if (actor.Health > 0) return;
        CancelCast(actor, "actor-downed");
        actor.MoveInput = default;
        Emit("actor-downed", actor.Id, null, null, 0, 0, null);
    }

    /// <summary>Events with a sequence above <paramref name="after"/> (no snapshot copy).</summary>
    public void EventsSince(long after, List<CombatEvent> into)
    {
        into.Clear();
        var start = events.Count;
        while (start > 0 && events[start - 1].Sequence > after) start--;
        for (var i = start; i < events.Count; i++) into.Add(events[i]);
    }

    public long LastEventSequence => sequence;
}
