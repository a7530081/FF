using System.Reflection;
using Reimagined.Runs;

internal static class AtomicChecks
{
    public static bool Stale(RunService service, Operation op, Guid previous, Guid current)
    {
        const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
        var settle = typeof(RunService).GetMethod("SettleCastrum5060", flags)
            ?? throw new MissingMethodException("SettleCastrum5060");
        object? Attempt(Guid operation, Guid expected) => settle.Invoke(service,
            [op with { Id = $"stage-5060-{operation:N}" }, Array.Empty<CastrumPhaseRules.Observation>(), expected]);

        // The first key and ticket match one another, but have been superseded.
        // Neither an old key nor a mismatched generation may record a denial.
        var before = service.Revision;
        if (before <= 0 || previous == current || Attempt(previous, previous) != null ||
            Attempt(current, previous) != null || Attempt(current, Guid.Empty) != null ||
            service.Revision != before) return false;

        // Retry the identical operation with its current generation. Only now
        // may the empty trace record a denial. An exact retry must only read it.
        return Attempt(current, current) is QuestOutcome { Accepted: false, Reason: "unfinished" }
            && Attempt(current, current) is QuestOutcome { Accepted: false, Reason: "unfinished" }
            && service.Revision == before + 1;
    }
}
