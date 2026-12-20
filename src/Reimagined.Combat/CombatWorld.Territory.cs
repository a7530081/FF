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
        if (castTrace!=null && enemies.TryGetValue(enemyId,out var active))
            castTrace.Capture(this,active,"removed","field-remove");
        if (!enemies.Remove(enemyId)) return false;
        foreach (var actor in actors.Values)
        {
            // A limit break is aimed at a ground point (TC TargetArea): it still lands when its target is removed.
            if (actor.Cast is { } cast && cast.TargetId == enemyId && cast.Ability.Category != Reimagined.Runs.AbilityCategory.Limit &&
                !RetargetClientCast(actor, enemyId)) CancelCast(actor, "target-removed");     // E10 client-cast-retarget-v1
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

    /// <summary>E11 (rule original-front-manual-move-v1, implementation_choice): the human of a client-timed actor walked by itself
    /// (keyboard/pad in its own client). The client's position is taken as truth (never snapped back), the actor counts as
    /// moving for <paramref name="holdSeconds"/> after this report (planners: instants only; no hard-cast intent), a running hard
    /// cast is cancelled with reason "movement" (the unmodified client interrupts its own cast when the character walks, as in
    /// the original) unless less than <see cref="ClientSlidecastSeconds"/> of it is left (INFERRED slidecast window), and an
    /// outstanding hard-cast intent is dropped with reason "client-walking" (not a client refusal: no lockout).
    /// Not used for any other actor; inert unless a host calls it.</summary>
    public const double ClientSlidecastSeconds = 0.5;
    public void NoteClientWalk(string actorId, CombatPoint position, double holdSeconds)
    {
        var actor = RequireActor(actorId);
        if (!position.IsFinite) throw new ArgumentException("Position must be finite.");
        if (actor.Cast is { Instant: false } cast && cast.CompletesAt - Tick > Seconds(ClientSlidecastSeconds)) CancelCast(actor, "movement");
        if (actor.Intent is { } intent && !IsOffGlobal(intent.Ability) && !NaturallyInstant(actor, intent.Ability) && actor.InstantCharges == 0)
        {
            actor.Intent = null;
            Emit("cast-intent-expired", actor.Id, intent.TargetId, intent.Ability.Id, 0, SourceAction(intent.Ability), intent.Id, "client-walking");
        }
        actor.Position = Grounded(position);
        actor.MoveInput = default;
        actor.Nav.Reset();
        actor.LastMovedAt = Tick;
        actor.ClientWalkUntil = Math.Max(actor.ClientWalkUntil, Tick + Seconds(holdSeconds));
    }

    /// <summary>E11: the actor walks by its own client now (see <see cref="NoteClientWalk"/>).</summary>
    public bool IsClientWalking(string actorId) => actors.TryGetValue(actorId, out var a) && a.ClientWalkUntil > Tick;
    private bool ClientWalking(ActorState actor) => actor.ClientWalkUntil > Tick;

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
        actor.Afflictions.Clear();
        actor.Bind = null;
        actor.Barrier = 0;
        if (wasDown) Emit("actor-revived", actorId, null, null, actor.Health, 0, null);
    }

    /// <summary>E11 (rule field-rest-keeps-raise-v1): a living actor is casting a raise on this downed actor.</summary>
    public bool RaiseInProgress(string actorId) =>
        actors.TryGetValue(actorId, out var target) && target.Health <= 0 &&
        actors.Values.Any(a => a.Health > 0 && a.Cast is { } c && c.TargetId == actorId && Raises(c.Ability));

    /// <summary>Health to zero (server checks of defeat paths only; no combat rule calls this).</summary>
    public void DownActorForCheck(string actorId)
    {
        var actor = RequireActor(actorId);
        CancelCast(actor, "downed");
        actor.Health = 0;
    }

    /// <summary>E9 test aid (original-client route, labelled; only the OriginalFront "test hurt"/"test down" commands call it, no
    /// combat rule does): set an actor's health. Zero downs it with the same cancel and actor-downed event as a monster hit.</summary>
    /// <summary>E10 TEST AID only (OriginalFront `test fire3low`): set MP and the Firestarter marker, so the client's Fire III cost rule
    /// with Status 165 can be observed at MP below 4000 in Astral Fire III. Not a combat rule.</summary>
    public void SetResourcesForTestAid(string actorId, int mana, bool firestarter)
    {
        var actor = RequireActor(actorId);
        actor.Mana = Math.Clamp(mana, 0, actor.MaxMana);
        actor.Firestarter = firestarter;
    }

    /// <summary>E19 item use (original-client route): HP restored by an item (TC ItemAction 847); returns the HP actually gained.</summary>
    public int RestoreHealthFromItem(string actorId, int amount)
    {
        var actor = RequireActor(actorId);
        if (actor.Health <= 0 || amount <= 0) return 0;
        var before = actor.Health;
        actor.Health = Math.Min(actor.MaxHealth, actor.Health + amount);
        return actor.Health - before;
    }

    /// <summary>E19 item use: MP restored by an item (TC ItemAction 848, INFERRED layout).</summary>
    public int RestoreManaFromItem(string actorId, int amount)
    {
        var actor = RequireActor(actorId);
        if (actor.Health <= 0 || amount <= 0) return 0;
        var before = actor.Mana;
        actor.Mana = Math.Min(actor.MaxMana, actor.Mana + amount);
        return actor.Mana - before;
    }

    /// <summary>E19 (client ClientTrigger 105, MEASURED sender 0xa4e280): the human cancelled its own cast.</summary>
    public bool CancelCastByClient(string actorId)
    {
        var actor = RequireActor(actorId);
        if (actor.Cast is null) return false;
        CancelCast(actor, "client-cancel");
        return true;
    }

    /// <summary>E19 (client ClientTrigger 104 ManuallyRemoveEffect): the human removed one of its own statuses (right-click).
    /// Removes the data statuses whose TC Status row is <paramref name="sourceStatusId"/>; returns how many.</summary>
    public int RemoveStatusByClient(string actorId, int sourceStatusId)
    {
        var actor = RequireActor(actorId);
        var gone = actor.Statuses.Where(kv => (int)Prop(kv.Value.Definition, "sourceStatusId") == sourceStatusId).Select(kv => kv.Key).ToList();
        foreach (var k in gone) actor.Statuses.Remove(k);
        if (sourceStatusId == 1204 && actor.LucidUntil > Tick) { actor.LucidUntil = Tick; gone.Add("lucid"); }
        // E19: tank stance statuses (PLD 79 / WAR 91 / DRK 743 / GNB 1833, shown from StanceEnmityMultiplier > 1) are toggled off by the client too
        if (sourceStatusId is 79 or 91 or 743 or 1833 && actor.StanceEnmityMultiplier > 1) { actor.StanceEnmityMultiplier = 1; gone.Add("stance"); }
        return gone.Count;
    }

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
