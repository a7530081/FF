using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

public sealed class CraftingRunsPort(Func<Operation, int, string?, ManualCraftResult> invoke) : ICraftingWirePort
{
    public const string ManualSwitch = "OF_CRAFT_MANUAL";
    public const string DataPath = "data/original-client/systems/crafting/recipes.sample.json";

    public static CraftingRunsPort? TryAttach(RunService runs, string project, Action<string> say)
    {
        if (Environment.GetEnvironmentVariable(CraftingWireHost.Switch) != "1" ||
            Environment.GetEnvironmentVariable(ManualSwitch) != "1") return null;
        try
        {
            var rules = new ManualCrafting(Path.Combine(project, DataPath));
            return new((op, id, key) => runs.ManualCraft(op, rules, id, key));
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or
            ArgumentException or System.Text.Json.JsonException or InvalidOperationException or KeyNotFoundException)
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
