using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E8 (docs/original-client-play.md E8 item 1): client-timed casting for the one actor whose own game client really casts
/// (the original-client route's player). Off by default; nothing changes for any other actor or host.
///
/// An automatic decision (Tier E, GCD plan, weave) for a client-timed actor does not start the cast. It records one
/// <see cref="CastIntent"/> (after the same legality checks: cooldown, lock, GCD, target, range, line of sight, resources,
/// MP) and emits "cast-intent". The host asks the client to perform it; when the client's own request arrives the host calls
/// <see cref="ConfirmIntent"/> and the cast starts at that tick (range/LOS checked again by BeginAbility), so the rules' cast,
/// GCD and animation lock start where the client's do. While an intent is outstanding no new decision is taken; the next
/// decision reads the state after the previous cast resolved. An unanswered intent expires (target gone, timeout, or the host
/// reports the client refused it) with "cast-intent-expired".
/// </summary>
public sealed partial class CombatWorld
{
    /// <summary>implementation_choice: how long an intent waits for the client's request (client keeps a queued action through
    /// its own cast, at most one Fire III, 3.5 s, minus the rules' 0.85 passive; plus round trip).
    /// E10: 6.0 (was 3.0): the front now holds a queued oGCD through the client's running cast (hold = 1.6 s + cast left, up to a
    /// 3.5 s Fire III), and reports a missing request itself ("intent-failed"); the rules' own timeout is only the backstop.</summary>
    public const double IntentTimeoutSeconds = 6.0;
    /// <summary>implementation_choice: a client request may arrive this many ticks before the rules' GCD/lock/cast end
    /// (the client started its GCD one rules tick plus the loopback delay earlier). Within it the rules close the gap.</summary>
    public const long ConfirmSlackTicks = 12;

    private bool confirmingIntent;

    // ---------------------------------------------------------------- E9 (docs/original-client-play.md E9 item 1)
    /// <summary>implementation_choice (rule client-refusal-lockout-v1): after this many consecutive client refusals of one ability
    /// (no request in the host's window, or the intent timed out) the ability is not offered to the client again for
    /// <see cref="ClientRefusalBlockSeconds"/>; the planners then fall through to their next legal choice.</summary>
    public const int ClientRefusalLimit = 2;
    public const double ClientRefusalBlockSeconds = 6.0;
    /// <summary>implementation_choice (rule client-range-margin-v1): a client-timed intent needs the target this much inside the
    /// action's range (at most 1.5 m, 10% of the range). MEASURED e8b/e8c: the client refused at 25.1-25.45 m by the last position
    /// sent to it while the rules (centre distance &lt;= 25 m) were in range; the client tests 2D distance &lt;= range + both hitbox
    /// radii (exe 0x894b67-0x894b92) against its own, later copy of an approaching monster.</summary>
    /// E10 (client-range-margin-v2): e10b intent 32 (Thunder 144) was refused 「目標在射程之外。」 at 23.43 m by the front's copy of the
    /// positions (frame e10b-51); the margin is 2.5 m (at most 10% of the range) for a moving target the client sees later.
    public const double ClientRangeMarginMeters = 2.5;

    private static double ClientRangeMargin(double range) => Math.Min(ClientRangeMarginMeters, range * 0.1);

    /// <summary>What the unmodified client would refuse although the rules allow it: a refusal lockout, a target at the range
    /// edge, or a cost the client computes without the project's run passives (thm.frugal_formula 0.8: the client knows only the
    /// TC cost). Null when the client should accept.</summary>
    private string? ClientIntentRestriction(ActorState actor, AbilityDefinition ability, string targetId, CombatPoint target)
    {
        if (ClientRefusalBlocked(actor, ability)) return "client-refused";
        if (ClientTargetBlocked(actor, targetId)) return "client-refused-target";
        var range = Gameplay.Number(ability, "rangeMeters", 25);
        if (actor.Position.Distance(target) > range - ClientRangeMargin(range)) return "client-range-margin";
        if (actor.Mana < ManaCost(actor, ability, 1.0).Cost) return "client-insufficient-mana";
        return null;
    }

    private bool ClientRefusalBlocked(ActorState actor, AbilityDefinition ability) =>
        actor.ClientRefusals.TryGetValue(ability.Id, out var r) && r.BlockedUntil > Tick;

    // the target lockout applies only while another enemy is open to the client; with none the ability lockout alone decides
    // (Combat.Checks client_timed_intent_locks_out_an_action...: one enemy, the planner falls through to another action)
    private bool ClientTargetBlocked(ActorState actor, string? targetId) =>
        targetId is not null && TargetLocked(actor, targetId) &&
        enemies.Values.Any(e => e.Definition.Id != targetId && e.Attackable && e.Health > 0 && !TargetLocked(actor, e.Definition.Id));

    private bool TargetLocked(ActorState actor, string targetId) =>
        actor.ClientTargetRefusals.TryGetValue(targetId, out var r) && r.BlockedUntil > Tick;

    /// <summary>E10 (rule client-refusal-lockout-v2): a utility intent aimed at an enemy is not offered when the enemy is locked out
    /// for the client or is expected to die before the client can request it (TimeToKill below
    /// <see cref="ClientUtilityMinimumTtkSeconds"/>). e9c: three Addle intents on enemies the party killed 0-1 s later stayed in the
    /// client queue and came back as requests the rules refused (invalid-role-target).</summary>
    public const double ClientUtilityMinimumTtkSeconds = 2.5;
    private string? ClientUtilityRestriction(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        if (ClientRefusalBlocked(actor, ability)) return "client-refused";
        if (targetId is null || !enemies.TryGetValue(targetId, out var enemy)) return null;
        if (ClientTargetBlocked(actor, targetId)) return "client-refused-target";
        if (!enemy.Attackable || TimeToKill(enemy) < ClientUtilityMinimumTtkSeconds) return "client-target-dying";
        // E10: an enemy-targeted utility (Addle) is checked for reach like a spell (range with the client margin, the rules' sight);
        // offline study 138 seed 2: 567 Addle requests refused "invalid-role-target" on an engaged monster without line of sight
        var range = Gameplay.Number(ability, "rangeMeters", 25);
        if (actor.Position.Distance(enemy.Position) > range - ClientRangeMargin(range) || !geometry.HasLineOfSight(actor.Position, enemy.Position))
            return "client-target-unreachable";
        return null;
    }

    /// <summary>Counts a client refusal; at <see cref="ClientRefusalLimit"/> the ability is locked out and "client-refused" is
    /// emitted (amount = consecutive refusals, detail = the host's reason). E10 (client-refusal-lockout-v2): the same count is kept
    /// per enemy target, and a locked-out target is not offered to the client by any ability (line of sight is about the target:
    /// e8c seq 32 「看不到目標。」 behind a wagon prop the rules' terrain lacks); "client-refused-target" is emitted then.</summary>
    private void NoteClientRefusal(ActorState actor, CastIntent intent, string reason)
    {
        var id = intent.Ability.Id;
        var count = actor.ClientRefusals.GetValueOrDefault(id).Count + 1;
        var blocked = count >= ClientRefusalLimit ? Tick + Seconds(ClientRefusalBlockSeconds) : 0;
        actor.ClientRefusals[id] = (blocked > 0 ? 0 : count, blocked);
        if (blocked > 0)
            Emit("client-refused", actor.Id, intent.TargetId, id, count, SourceAction(intent.Ability), intent.Id, reason);
        if (intent.TargetId is { } t && enemies.ContainsKey(t))
        {
            var tc = actor.ClientTargetRefusals.GetValueOrDefault(t).Count + 1;
            var tb = tc >= ClientRefusalLimit ? Tick + Seconds(ClientRefusalBlockSeconds) : 0;
            actor.ClientTargetRefusals[t] = (tb > 0 ? 0 : tc, tb);
            if (tb > 0)
            {
                Emit("client-refused-target", actor.Id, t, id, tc, SourceAction(intent.Ability), intent.Id, reason);
                if (actor.TargetId == t && BestClientTarget(actor, t, null) is { } other) actor.TargetId = other.Definition.Id;
            }
        }
    }

    /// <summary>E10: another engaged, attackable enemy the actor can reach with <paramref name="ability"/> (range and the rules' line of
    /// sight; any spell range 25 m when null), not locked out for the client, preferring the actor's own target and then the enemy
    /// with the most health (longest time to kill). Null when there is none.</summary>
    private EnemyState? BestClientTarget(ActorState actor, string? excluded, AbilityDefinition? ability)
    {
        bool Reach(EnemyState e) => ability is null
            ? actor.Position.Distance(e.Position) <= 25 && geometry.HasLineOfSight(actor.Position, e.Position)
            : CanReachSpellTarget(actor, ability, e.Position);
        var pool = enemies.Values.Where(e => e.Definition.Id != excluded && e.Attackable && e.Health > 0 && e.Enmity.Count > 0 &&
                                             AllowedObjective(actor, e.Definition.Id) &&
                                             !ClientTargetBlocked(actor, e.Definition.Id) && Reach(e)).ToList();
        return pool.FirstOrDefault(e => e.Definition.Id == actor.TargetId)
            ?? pool.OrderByDescending(e => e.Health).ThenBy(e => e.Definition.Id, StringComparer.Ordinal).FirstOrDefault();
    }

    private bool InClientReach(ActorState actor, AbilityDefinition ability, EnemyState enemy) =>
        actor.Position.Distance(enemy.Position) <= Gameplay.Number(ability, "rangeMeters", 25) + 0.5 &&
        geometry.HasLineOfSight(actor.Position, enemy.Position);

    private bool Hostile(AbilityDefinition ability) =>
        !Gameplay.IsHeal(ability) && !Raises(ability) && (Gameplay.IsAttack(ability) || Gameplay.IsTransition(ability) ||
            Gameplay.Text(ability, "roleEffect") is "addle" or "sleep" or "reprisal" || Gameplay.Flag(ability, "provoke") ||
            Gameplay.Flag(ability, "interrupt") || Gameplay.Number(ability, "stunSeconds") > 0);

    /// <summary>E10 (rule client-cast-retarget-v1, implementation_choice, client-timed actors only): the enemy a running client-timed
    /// hostile cast is aimed at was removed (killed by the party). The unmodified client keeps its own cast running; a rules cancel
    /// ends it with ACS 700, a visible interruption (e9c seq 10 / 27, e9d x2). Instead the cast continues on another engaged enemy
    /// in reach ("cast-retargeted", amount 0, detail = new target) or, with none, resolves at its end without effect, MP or gauge
    /// change ("cast-fizzled"). Listed separately from cancels in every report.</summary>
    private bool RetargetClientCast(ActorState actor, string removedEnemyId)
    {
        // E24 owner decision (2026-12-08): on the original-kit route the original behaviour is kept: the cast is interrupted when its
        // target dies (RemoveEnemy -> CancelCast "target-removed" -> front ACS 700 ends the client cast). No retarget, no fizzle.
        if (actor.OriginalKit) return false;
        if (!actor.ClientTimed || actor.Cast is not { } cast || cast.TargetId != removedEnemyId || !Hostile(cast.Ability) ||
            Gameplay.Flag(cast.Ability, "areaCenteredOnCaster")) return false;
        if (BestClientTarget(actor, removedEnemyId, cast.Ability) is { } other)
        {
            actor.Cast = cast with { TargetId = other.Definition.Id };
            if (actor.TargetId == removedEnemyId || actor.TargetId is null) actor.TargetId = other.Definition.Id;
            Emit("cast-retargeted", actor.Id, other.Definition.Id, cast.Ability.Id, 0, SourceAction(cast.Ability), cast.Id, removedEnemyId,
                cast.StartedAt, cast.CompletesAt);
            return true;
        }
        actor.CastFizzles = true;
        Emit("cast-fizzling", actor.Id, removedEnemyId, cast.Ability.Id, 0, SourceAction(cast.Ability), cast.Id, "no-other-target",
            cast.StartedAt, cast.CompletesAt);
        return true;
    }

    /// <summary>E10: the fizzling cast's end (see <see cref="RetargetClientCast"/>): no effect, no cost; the GCD and lock stand.</summary>
    private bool FizzleClientCast(ActorState actor)
    {
        if (!actor.CastFizzles || actor.Cast is not { } cast) return false;
        actor.CastFizzles = false;
        actor.Cast = null;
        Emit("cast-fizzled", actor.Id, cast.TargetId, cast.Ability.Id, 0, SourceAction(cast.Ability), cast.Id, "target-removed",
            cast.StartedAt, cast.CompletesAt);
        return true;
    }

    /// <summary>The reasons a host reports that mean the client itself did not perform the queued action (as opposed to the
    /// target dying, the rules moving on, or a drop before the client was ready).</summary>
    public static bool IsClientRefusalReason(string reason)
    {
        if (reason.StartsWith("client:", StringComparison.Ordinal)) reason = reason["client:".Length..];
        return reason.StartsWith("no-request", StringComparison.Ordinal) || reason == "timeout";
    }

    public void SetClientTimed(string actorId, bool enabled)
    {
        var actor = RequireActor(actorId);
        actor.ClientTimed = enabled;
        if (!enabled) actor.Intent = null;
    }

    /// <summary>E10: the enemy the actor is casting at, has an outstanding intent for, or targets (in that order).</summary>
    public string? FocusOf(string actorId) =>
        actors.TryGetValue(actorId, out var a) ? a.Cast?.TargetId ?? a.Intent?.TargetId ?? a.TargetId : null;

    public bool IsClientTimed(string actorId) => actors.TryGetValue(actorId, out var a) && a.ClientTimed;

    /// <summary>The outstanding intent (id, ability, target, decided tick) or null.</summary>
    public (string Id, string AbilityId, string? TargetId, long DecidedAt)? PendingIntent(string actorId) =>
        actors.TryGetValue(actorId, out var a) && a.Intent is { } i ? (i.Id, i.Ability.Id, i.TargetId, i.DecidedAt) : null;

    private CombatCommandResult Intend(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        var id = actor.Id + ":intent:" + ++actor.IntentCounter;
        actor.Intent = new CastIntent(id, ability, targetId, Tick, Tick + Seconds(IntentTimeoutSeconds));
        var gcd = !IsOffGlobal(ability) && (Gameplay.IsAttack(ability) || Gameplay.IsTransition(ability) || Gameplay.IsHeal(ability) || Raises(ability) || CastRole(ability));
        Emit("cast-intent", actor.Id, targetId, ability.Id, gcd ? 1 : 0, SourceAction(ability), id, gcd ? "gcd" : "ogcd");
        return new(true, "intent");
    }

    private void ExpireIntent(ActorState actor)
    {
        var intent = actor.Intent!;
        string? reason = null;
        if (Tick >= intent.ExpiresAt) reason = "timeout";
        else if (intent.TargetId is { } t && enemies.TryGetValue(t, out var enemy) && !enemy.Attackable) reason = "target-gone";
        else if (intent.TargetId is { } t2 && !enemies.ContainsKey(t2) && !actors.ContainsKey(t2)) reason = "target-gone";
        if (reason is null) return;
        actor.Intent = null;
        Emit("cast-intent-expired", actor.Id, intent.TargetId, intent.Ability.Id, 0, SourceAction(intent.Ability), intent.Id, reason);
        if (IsClientRefusalReason(reason)) NoteClientRefusal(actor, intent, reason);
    }

    /// <summary>The host reports the client refused or never performed the intent (no request in time).</summary>
    public void DropIntent(string actorId, string intentId, string reason)
    {
        var actor = RequireActor(actorId);
        if (actor.Intent is not { } intent || intent.Id != intentId) return;
        actor.Intent = null;
        Emit("cast-intent-expired", actor.Id, intent.TargetId, intent.Ability.Id, 0, SourceAction(intent.Ability), intent.Id, reason);
        if (IsClientRefusalReason(reason)) NoteClientRefusal(actor, intent, reason);
    }

    /// <summary>E9: the ability's refusal count and lockout (checks and logs).</summary>
    public (int Count, double BlockedSeconds) ClientRefusalState(string actorId, string abilityId) =>
        actors.TryGetValue(actorId, out var a) && a.ClientRefusals.TryGetValue(abilityId, out var r)
            ? (r.Count, Math.Max(0, r.BlockedUntil - Tick) / (double)TicksPerSecond) : (0, 0);

    /// <summary>
    /// The client's own request for an action arrived. When it matches the outstanding intent's ability the intent's target is
    /// kept unless the client named another living one; otherwise the request is treated as the client's own choice. The cast
    /// starts now; the rules' GCD, cast and lock are closed up to <see cref="ConfirmSlackTicks"/> early. Emits
    /// "cast-confirmed" (amount = slack ticks closed, detail = intent id or "client") before the cast's own events.
    /// Returns the result and the started instance id.
    /// </summary>
    public (CombatCommandResult Result, string? Instance) ConfirmIntent(string actorId, string abilityId, string? clientTargetId)
    {
        var actor = RequireActor(actorId);
        abilityId = OwnedAlias(actor, abilityId);
        if (!actor.Abilities.ContainsKey(abilityId)) return (new(false, "ability-not-acquired"), null);
        var ability = catalog.Ability(abilityId);
        var intent = actor.Intent is { } i && i.Ability.Id == abilityId ? i : null;
        var target = intent?.TargetId;
        if (clientTargetId is not null && (enemies.TryGetValue(clientTargetId, out var e) && e.Attackable || actors.ContainsKey(clientTargetId)))
            target = clientTargetId;
        // E10 (rule client-confirm-retarget-v1, implementation_choice): the client's request names an enemy that is gone (the party
        // killed it between the intent and the request; e9c seq 19/25/30 Addle came back after its intent expired and was refused
        // "invalid-role-target", ending the client's action with ACS 700). The request is taken on another engaged enemy in reach
        // ("confirm-retargeted") or, with none, accepted without effect ("confirm-fizzled": no cost; a GCD keeps its recast).
        if (Hostile(ability) && (target is null || !actors.ContainsKey(target) && !(enemies.TryGetValue(target, out var te) && te.Attackable &&
                                 InClientReach(actor, ability, te))))
        {
            if (BestClientTarget(actor, target, ability) is { } other)
            {
                Emit("confirm-retargeted", actor.Id, other.Definition.Id, ability.Id, 0, SourceAction(ability), intent?.Id, target ?? "none");
                target = other.Definition.Id;
            }
            else
            {
                if (intent is not null) actor.Intent = null;
                if (!IsOffGlobal(ability))
                {
                    actor.NextCastAt = Math.Max(actor.NextCastAt, Tick + Seconds(2.5));
                    actor.AnimationLockUntil = Math.Max(actor.AnimationLockUntil, Tick + CastDuration(actor, ability));
                }
                Emit("confirm-fizzled", actor.Id, target, ability.Id, 0, SourceAction(ability), intent?.Id, "target-gone");
                return (new(true, "fizzled"), null);
            }
        }
        long slack = 0;
        if (actor.Cast is { } cast && cast.CompletesAt - Tick <= ConfirmSlackTicks) { slack = Math.Max(slack, cast.CompletesAt - Tick); ResolveCast(actor); }
        if (actor.Cast is null && !IsOffGlobal(ability) && actor.NextCastAt > Tick && actor.NextCastAt - Tick <= ConfirmSlackTicks)
        { slack = Math.Max(slack, actor.NextCastAt - Tick); actor.NextCastAt = Tick; }
        if (actor.AnimationLockUntil > Tick && actor.AnimationLockUntil - Tick <= ConfirmSlackTicks)
        { slack = Math.Max(slack, actor.AnimationLockUntil - Tick); actor.AnimationLockUntil = Tick; }
        var counter = actor.CastCounter;
        var before = sequence;
        Emit("cast-confirmed", actor.Id, target, ability.Id, (int)slack, SourceAction(ability), intent?.Id, intent is null ? "client" : intent.Id);
        CombatCommandResult result;
        var previous = confirmingIntent;
        confirmingIntent = true;
        try { result = AutoDecide(() => BeginAbility(actor, ability, target, null, false)); }
        finally { confirmingIntent = previous; }
        if (intent is not null || result.Accepted) actor.Intent = null;
        if (result.Accepted) actor.ClientRefusals.Remove(ability.Id);      // E9: the client performs it again
        string? instance = null;
        if (result.Accepted && actor.CastCounter > counter)
            instance = StartedInstance(actor, ability.Id, before);
        if (!result.Accepted)
            Emit("cast-intent-expired", actor.Id, target, ability.Id, 0, SourceAction(ability), intent?.Id, "confirm-refused:" + result.Reason);
        return (result, instance);
    }

    // E8 e8a: the instance this confirm started (an oGCD confirmed while a cast is still running must not report the cast's id:
    // seq 2 Addle during Fire III came back as the Fire III instance and would have re-mapped its request seq)
    private string? StartedInstance(ActorState actor, string abilityId, long after)
    {
        for (var k = events.Count - 1; k >= 0 && events[k].Sequence > after; k--)
            if (events[k].ActorId == actor.Id && events[k].AbilityId == abilityId && events[k].Kind is "cast-started" or "utility-used" &&
                events[k].InstanceId is { } id) return id;
        return null;
    }
}
