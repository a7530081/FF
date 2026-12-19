using System.Reflection;
using Reimagined.Runs;

internal static class AtomicChecks
{
    public static bool Stale(RunService service, Operation op)
    {
        const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic;
        var read = typeof(RunService).GetMethod("Revision5060", flags)
            ?? throw new MissingMethodException("Revision5060");
        var settle = typeof(RunService).GetMethod("SettleCastrum5060", flags)
            ?? throw new MissingMethodException("SettleCastrum5060");
        long Revision() => (long)read.Invoke(service, [op])!;
        object? Attempt(long revision) => settle.Invoke(service,
            [op, Array.Empty<CastrumPhaseRules.Observation>(), revision]);

        // A stale attempt must roll back before even a normal denial is recorded.
        var before = Revision();
        if (before <= 0 || Attempt(before - 1) != null || Revision() != before)
            return false;

        // Retry the identical operation at the current revision. An empty trace
        // now reaches the rules, records one denial and leaves stage 3 intact.
        return Attempt(before) is QuestOutcome { Accepted: false, Reason: "unfinished" }
            && Revision() == before + 1;
    }
}
