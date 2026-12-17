using System.Text.Json.Serialization;

namespace Reimagined.Runs;

/// <summary>Only a trusted server-side issuer can populate this per-career account.
/// A rescue/enlistment pair alone proves neither a rank nor an initial balance.</summary>
public sealed record ClientCompanyAccount(int Company, int Rank, int Seals, long Revision);

public sealed partial class Career
{
    [JsonInclude, JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public ClientCompanyAccount? ClientCompany { get; internal set; }
}

public static class CompanyActivityRules
{
    public const string Switch = "OF_E27_GC";
    public static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";

    // Use the existing exact, non-conflicting pair mapping. A granted quest flag alone
    // cannot authorize currency, shops, hunting or real estate.
    public static int PaidCompany(Career career)
    {
        if (!Enabled || career.ClientQuests?.Completed is not { } completed ||
            career.RewardedQuestIds is not { } paid) return 0;
        var gc = QuestRules.InitialCompany(completed);
        return gc != 0 && QuestRules.InitialCompany(paid) == gc ? gc : 0;
    }

    public static (int Company, int Rank)? VerifiedRank(Career career)
    {
        if (career.ClientCompany is not { Company: >= 1 and <= 3, Rank: >= 1 and <= 19,
            Seals: >= 0 and <= 200_000, Revision: >= 0 } account ||
            PaidCompany(career) != account.Company) return null;
        return (account.Company, account.Rank);
    }
}
