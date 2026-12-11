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
    /// its own cast, at most one Fire III, 3.5 s, minus the rules' 0.85 passive; plus round trip).</summary>
    public const double IntentTimeoutSeconds = 3.0;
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
    public const double ClientRangeMarginMeters = 1.5;

    private static double ClientRangeMargin(double range) => Math.Min(ClientRangeMarginMeters, range * 0.1);

    /// <summary>What the unmodified client would refuse although the rules allow it: a refusal lockout, a target at the range
    /// edge, or a cost the client computes without the project's run passives (thm.frugal_formula 0.8: the client knows only the
    /// TC cost). Null when the client should accept.</summary>
    private string? ClientIntentRestriction(ActorState actor, AbilityDefinition ability, CombatPoint target)
    {
        if (ClientRefusalBlocked(actor, ability)) return "client-refused";
        var range = Gameplay.Number(ability, "rangeMeters", 25);
        if (actor.Position.Distance(target) > range - ClientRangeMargin(range)) return "client-range-margin";
        if (actor.Mana < ManaCost(actor, ability, 1.0).Cost) return "client-insufficient-mana";
        return null;
    }

    private bool ClientRefusalBlocked(ActorState actor, AbilityDefinition ability) =>
        actor.ClientRefusals.TryGetValue(ability.Id, out var r) && r.BlockedUntil > Tick;

    /// <summary>Counts a client refusal; at <see cref="ClientRefusalLimit"/> the ability is locked out and "client-refused" is
    /// emitted (amount = consecutive refusals, detail = the host's reason).</summary>
    private void NoteClientRefusal(ActorState actor, CastIntent intent, string reason)
    {
        var id = intent.Ability.Id;
        var count = actor.ClientRefusals.GetValueOrDefault(id).Count + 1;
        var blocked = count >= ClientRefusalLimit ? Tick + Seconds(ClientRefusalBlockSeconds) : 0;
        actor.ClientRefusals[id] = (blocked > 0 ? 0 : count, blocked);
        if (blocked > 0)
            Emit("client-refused", actor.Id, intent.TargetId, id, count, SourceAction(intent.Ability), intent.Id, reason);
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

    public bool IsClientTimed(string actorId) => actors.TryGetValue(actorId, out var a) && a.ClientTimed;

    /// <summary>The outstanding intent (id, ability, target, decided tick) or null.</summary>
    public (string Id, string AbilityId, string? TargetId, long DecidedAt)? PendingIntent(string actorId) =>
        actors.TryGetValue(actorId, out var a) && a.Intent is { } i ? (i.Id, i.Ability.Id, i.TargetId, i.DecidedAt) : null;

    private CombatCommandResult Intend(ActorState actor, AbilityDefinition ability, string? targetId)
    {
        var id = actor.Id + ":intent:" + ++actor.IntentCounter;
        actor.Intent = new CastIntent(id, ability, targetId, Tick, Tick + Seconds(IntentTimeoutSeconds));
        var gcd = !IsOffGlobal(ability) && (Gameplay.IsAttack(ability) || Gameplay.IsTransition(ability) || Gameplay.IsHeal(ability) || Raises(ability));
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
        if (!actor.Abilities.ContainsKey(abilityId)) return (new(false, "ability-not-acquired"), null);
        var ability = catalog.Ability(abilityId);
        var intent = actor.Intent is { } i && i.Ability.Id == abilityId ? i : null;
        var target = intent?.TargetId;
        if (clientTargetId is not null && (enemies.TryGetValue(clientTargetId, out var e) && e.Attackable || actors.ContainsKey(clientTargetId)))
            target = clientTargetId;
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
