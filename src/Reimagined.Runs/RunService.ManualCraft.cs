using System.Text.Json;

namespace Reimagined.Runs;

public sealed record ManualCraftResult(int Item, int Quantity, List<SlotChange> Changed);

// Manual normal-quality TEST AID. There is no synthesis simulator or success packet here.
public sealed class ManualCrafting
{
    private readonly Dictionary<int, CraftRecipe> recipes;
    public ManualCrafting(string path)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var rows = doc.RootElement.GetProperty("rows").Deserialize<List<CraftRecipe>>(
            new JsonSerializerOptions { PropertyNameCaseInsensitive = true }) ?? throw new InvalidDataException("Missing recipes.");
        recipes = rows.ToDictionary(x => x.Id);
        if (!recipes.Keys.Order().SequenceEqual(new[] { 1, 2, 3 }) ||
            rows.Any(r => r.CraftType != 1 || r.Level < 1 || !r.Simple || r.Materials is not { Count: > 0 }))
            throw new InvalidDataException("Expected only the three verified blacksmith recipes.");
    }

    public ManualCraftResult Check(Career career, InventoryRules inventory, int recipeId, bool settle)
    {
        if (career.SelectedJobId != "BSM" || !career.UnlockedJobs.Contains("BSM") ||
            !career.Progress.TryGetValue("BSM", out var job)) throw new RuleException("profession-level", "BSM required.");
        var bag = career.ClientInventory ?? throw new RuleException("inventory-unavailable", "Open the bag first.");
        var rules = new CraftingRules(recipes, inventory);
        var attempt = new CraftAttempt();
        if (rules.Start(attempt, bag, recipeId, 1, job.Level) is { } denied) throw new RuleException(denied, denied);
        var r = recipes[recipeId];
        if (!settle) return new(r.Result, r.Quantity, []);

        var work = bag.Clone();
        if (rules.CompleteNormal(attempt, work) is { } failed) throw new RuleException(failed, failed);
        var before = bag.Flatten();
        var after = work.Flatten();
        var changes = new List<SlotChange>();
        foreach (var key in before.Keys.Union(after.Keys).Order())
        {
            before.TryGetValue(key, out var a);
            after.TryGetValue(key, out var b);
            if (a != null && b != null && a.Same(b)) continue;
            changes.Add(new(key.Item1, key.Item2, b?.ItemId ?? 0, b?.Quantity ?? 0, b?.Hq ?? false, b?.Condition ?? 0, false));
        }
        bag.Containers = work.Containers;
        return new(r.Result, r.Quantity, changes);
    }
}

public sealed partial class RunService
{
    // Begin and cancel reserve nothing. The live host owns the attempt and the character check.
    public ManualCraftResult ManualCraft(Operation op, ManualCrafting rules, int recipeId, string? attemptKey)
    {
        ManualCraftResult Apply(SaveState state)
        {
            var career = Own(state, op);
            RequireOutsideRunOrField(state, career);
            return rules.Check(career, ItemRules(), recipeId, attemptKey != null);
        }
        if (attemptKey == null) return store.Read(Apply);
        if (!attemptKey.StartsWith("craft/", StringComparison.Ordinal)) throw Error("unknown-attempt");
        // Failed validations throw before commit, so a retry after freeing a slot is not poisoned by a refusal receipt.
        return store.Mutate(op with { Id = attemptKey }, new { kind = "manual-craft", op.CharacterId, recipeId }, Apply);
    }
}
