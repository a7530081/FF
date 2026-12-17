namespace Reimagined.Runs;

// Counts only. A missing ledger must not be initialized, earn a reward, or
// mint a capability token just because the user opened the status view.
public sealed partial class RunService
{
    public Dictionary<string, int?> ReadServiceProgress(string owner, string character,
        IReadOnlySet<string> routes) => store.Read(state =>
    {
        var c = Own(state, owner, character);
        var completed = c.ClientQuests?.Completed;
        var accomplishments = routes.Contains("achievement-op") && c.ClientAchievements != null
            ? achievementRules?.View(c) : null;
        bool collection = routes.Contains("collection-op");
        int? emotes = collection && completed != null && questRules != null ? QuestEmotes(c).Count : null;
        return new Dictionary<string, int?>(StringComparer.Ordinal)
        {
            ["achievements"] = accomplishments?.Earned.Length,
            ["titles"] = accomplishments?.Titles.Length,
            ["pendingRewards"] = accomplishments?.Pending.Length,
            ["emotes"] = emotes,
            ["songs"] = collection ? c.ClientStore?.Orchestrion.Count : null,
            ["leves"] = routes.Contains("leves-op") ? c.ClientLeves?.Accepted?.Length : null,
            ["cards"] = routes.Contains("cards-op") ? c.ClientCards?.Draft?.Length : null,
            ["questsCompleted"] = completed?.Count,
            ["questsActive"] = c.ClientQuests?.Active.Count,
            ["jobs"] = c.UnlockedJobs.Count
        };
    });
}
