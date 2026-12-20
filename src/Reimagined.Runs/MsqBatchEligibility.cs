namespace Reimagined.Runs;

/// <summary>Read-only offer checks for the pinned batch. Being eligible does not enable a
/// route or prove the NPC, scene, position, objective or reward of a transaction.</summary>
public static class MsqBatchEligibility
{
    public static string? Block(MsqBatchRoute route, QuestSnapshot snapshot, IReadOnlySet<int> clears, ItemCatalog items)
    {
        var def = route.Definition;
        if (!def.BatchRoute || !MatchesChecks(route)) return "batch-definition";
        if (string.IsNullOrEmpty(snapshot.Job) || snapshot.JobId <= 0 ||
            QuestCatalog.ClassJobIds.GetValueOrDefault(snapshot.Job) != snapshot.JobId ||
            !items.CategoryAllows(142, snapshot.Job)) return "class";

        // A snapshot comes from the server. Reject contradictory records rather than
        // counting a malformed active entry as an available slot or as a completion.
        if (snapshot.Active.Count > ClientQuestLog.Slots) return "quest-log-full";
        var active = new HashSet<int>();
        uint slots = 0;
        foreach (var entry in snapshot.Active)
        {
            if (entry.Quest <= 0 || entry.Slot is < 0 or >= ClientQuestLog.Slots || entry.Seq is < 0 or > 255 ||
                (slots & (1u << entry.Slot)) != 0 || !active.Add(entry.Quest) || snapshot.Completed.Contains(entry.Quest))
                return "invalid-quest-log";
            slots |= 1u << entry.Slot;
        }
        var reason = Check(def, snapshot.Job, snapshot.Level, snapshot.Completed.Contains,
            active.Contains, active.Count == ClientQuestLog.Slots);
        if (reason != null) return reason;
        return route.Clears.All(clears.Contains) ? null : "pillars-clears-required";
    }

    // The transaction also checks historical duty clears on the actual career.
    // Dedicated trials and the existing catalogue retain their own acceptance rules.
    public static string? Block(QuestDef def, ClientQuestLog log, string job, int level) =>
        def.BatchRoute ? Check(def, job, level, log.Completed.Contains, log.Active.ContainsKey,
            log.Active.Count >= ClientQuestLog.Slots || log.FreeSlot() < 0) : null;

    private static bool MatchesChecks(MsqBatchRoute route) => route.Definition.Id switch
    {
        65899 => route.Checks is [] && route.Clears is [59, 60, 61],
        66992 => route.Checks is [66990, 66991] && route.Clears is [],
        70127 => route.Checks is [65955] && route.Clears is [],
        _ => route.Checks is [] && route.Clears is []
    };

    private static string? Check(QuestDef def, string job, int level, Func<int, bool> done,
        Func<int, bool> active, bool full)
    {
        // The batch has no origin/class variants or aliases. Its direct
        // prerequisites use ALL, including the ten multi-quest joins.
        if (def.Id == MsqBatchCatalog.DedicatedEscort) return "escort-required";
        if (!def.IsTrial || def.Id <= 0 || def.CategoryName != MsqBatchCatalog.Category142 ||
            def.StartClassJobId != 0 || def.ClassJobUnlock != 0 || def.Level is < 50 or > 100 ||
            def.PreviousJoin != "all" || def.Previous.Count is < 1 or > 3 ||
            def.Previous.Any(id => id <= 0 || id == def.Id) ||
            def.Previous.Distinct().Count() != def.Previous.Count) return "batch-definition";
        if (done(def.Id)) return "already-completed";
        if (active(def.Id)) return "already-active";
        if (level < def.Level || level > 100) return "level";
        if (string.IsNullOrEmpty(job) || QuestCatalog.ClassJobIds.GetValueOrDefault(job) <= 0 ||
            !QuestRules.ClassAllows(def, job, 0)) return "class";
        if (!def.Previous.All(done)) return "prerequisite";

        // 66992 retains the existing two exclusions. 70127 scene 0 cancels for
        // IsQuestAccepted(65955). A historical completion is never an active conflict.
        if ((def.Id == 66992 && (active(66990) || active(66991))) ||
            (def.Id == 70127 && active(65955))) return "legacy-quest-active";

        // Scene 0 of 67199 checks reward 17. As on 70057, infer the unlock from one
        // completed personal mount quest. 69307 does not export its constants. Its
        // prompts and 66031 scene 6 identify the same mount gate and tower finale.
        if (def.Id is 67199 or 69307 && !done(66236) && !done(66237) && !done(66238))
            return "personal-chocobo-required";
        if (def.Id == 69307 && !done(66031)) return "crystal-tower-required";

        // Inferred from the two scene 0 warnings and the chain into 70414. Either
        // branch can go first. Finishing it must release the other branch.
        if ((def.Id == 70401 && InProgress(70407, 70413)) ||
            (def.Id == 70407 && InProgress(70401, 70406))) return "branch-in-progress";
        return full ? "quest-log-full" : null;

        bool InProgress(int first, int last)
        {
            if (done(last)) return false;
            for (int id = first; id <= last; ++id)
                if (active(id) || done(id)) return true;
            return false;
        }
    }

    // 69186 hooks.IsQualified tests the four role finales at SEQ_FINISH only.
    public static string? ReportBlock(int quest, ClientQuestLog log) =>
        quest == 69186 && !log.Completed.Overlaps([68784, 68808, 68814, 69164])
            ? "role-quest-required" : null;
}
