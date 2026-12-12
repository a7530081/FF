namespace Reimagined.Runs;

/// <summary>
/// E28 event-abort-cleanup (work/e28/specs/event-abort-cleanup.md; switch OF_EVENT_ABORT, default off): the rules-host half of the capability
/// token "event-abort-cleanup". The front (work/original-client-run/event_abort.py) closes the events it would otherwise drop (zone change,
/// death, quest-battle prompt timeout, `unstick`) and reports each closing with a front -> rules message <c>event-abort</c>; the rules host only
/// logs it and ends a paused cutscene hold (Program.cs). The token counts as served only while the switch is on (<see cref="On"/>, same parsing as
/// event_abort.on: unset, empty or 0 = off). No quest definition carries the token, so offers and Reachable do not change. ENGINEERING CHECK ONLY.
/// </summary>
public static class EventAbort
{
    public const string Capability = "event-abort-cleanup";
    public const string Switch = "OF_EVENT_ABORT";

    /// <summary>The reasons the front sends (spec section 4.1); any other value is logged and ignored.</summary>
    public static readonly IReadOnlySet<string> Reasons = new HashSet<string>(StringComparer.Ordinal) { "zone", "late", "death", "prompt-timeout", "reopen", "command" };

    /// <summary>Reasons after which a cutscene hold (InScene) must not outlive the front's EventFinish (zone and late are covered by ZoneChanged).</summary>
    public static readonly IReadOnlySet<string> EndsScene = new HashSet<string>(StringComparer.Ordinal) { "death", "prompt-timeout", "command" };

    /// <summary>OF_EVENT_ABORT set to anything but empty or 0 (read on every call, never cached).</summary>
    public static bool On => (Environment.GetEnvironmentVariable(Switch) ?? "").Trim() is { Length: > 0 } v && v != "0";
}
