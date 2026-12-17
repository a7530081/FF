using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

public sealed class CraftingRunsPort(Func<Operation, int, string?, ManualCraftResult> invoke) : ICraftingWirePort
{
    public const string ManualSwitch = "OF_CRAFT_MANUAL";
    public const string DataPath = "data/original-client/systems/crafting/recipes.sample.json";

    public static CraftingRunsPort? TryAttach(RunService runs, string project, Action<string> say,
        Func<string, string?>? env = null)
    {
        env ??= Environment.GetEnvironmentVariable;
        bool Enabled() => env(CraftingWireHost.Switch) == "1" && env(ManualSwitch) == "1";
        if (!Enabled()) return null;
        try
        {
            bool expanded = env(CraftingGatheringCatalog.Switch) == "1";
            var rules = new ManualCrafting(Path.Combine(project, DataPath),
                expanded ? Path.Combine(project, CraftingGatheringCatalog.RelativePath) : null);
            say($"Manual NQ test aid: {rules.RecipeCount} recipe rows. Client synthesis is not enabled by this switch.");
            return new((op, id, key) =>
            {
                if (!Enabled() || (expanded && env(CraftingGatheringCatalog.Switch) != "1"))
                    throw new RuleException("crafting-disabled", "Manual crafting is disabled.");
                return runs.ManualCraft(op, rules, id, key);
            });
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or
            ArgumentException or FormatException or OverflowException or System.Text.Json.JsonException or InvalidOperationException or KeyNotFoundException)
        {
            say("Manual crafting unavailable: missing or invalid recipe table.");
            return null;
        }
    }

    public CraftingWireBegin Begin(Operation operation, int recipeId)
    {
        var r = invoke(operation, recipeId, null);
        return new(null, r.Item, r.Quantity);
    }

    public CraftingWireSettle Settle(Operation operation, int recipeId, string attemptKey)
    {
        var r = invoke(operation, recipeId, attemptKey);
        return new(null, r.Item, r.Quantity, false, r.Changed);
    }

    // The host checks the attempt and character. There is nothing to reverse before settlement.
    public string? Cancel(Operation operation, int recipeId, string attemptKey) => null;
}
