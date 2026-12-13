namespace Reimagined.Runs;

// Default-off gate for the gathering rules. GatheringWireHost checks Enabled before attachment.
// The host (never client data) decides: env OF_GATHER=1 enables it. Unset or any other value = off.
public static class GatheringGate
{
    public const string EnvName = "OF_GATHER";
    public const string Disabled = "gathering-disabled";

    public static bool Enabled(Func<string, string?>? env = null)
        => (env ?? Environment.GetEnvironmentVariable)(EnvName) == "1";

    // Same arguments as GatheringRules.Open; refuses before touching the visit when the switch is off.
    public static string? Open(GatheringRules rules, GatherVisit visit, int point, long instance,
        int territory, int toolType, int remaining, Func<string, string?>? env = null)
        => Enabled(env) ? rules.Open(visit, point, instance, territory, toolType, remaining) : Disabled;
}
