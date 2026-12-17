using System.Text.Json;

namespace Reimagined.Runs;

public sealed record ManualCraftResult(int Item, int Quantity, List<SlotChange> Changed);

// Manual normal-quality TEST AID. There is no synthesis simulator or success packet here.
public sealed class ManualCrafting
{
    private readonly Dictionary<int, CraftRecipe> recipes;
    private readonly Dictionary<string, int> craftTypes;
    public int RecipeCount => recipes.Count;

    public ManualCrafting(string path, string? stage1Path = null)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var rows = doc.RootElement.GetProperty("rows").Deserialize<List<CraftRecipe>>(
            new JsonSerializerOptions { PropertyNameCaseInsensitive = true }) ?? throw new InvalidDataException("Missing recipes.");
        if (rows.Any(r => r is null || r.Result <= 1 || r.Quantity <= 0 || r.Materials is not { Count: > 0 } ||
            r.Materials.Any(m => m is null || m.Item <= 1 || m.Quantity <= 0)))
            throw new InvalidDataException("Invalid sample ingredients or output.");
        recipes = rows.ToDictionary(x => x.Id);
        if (!recipes.Keys.Order().SequenceEqual(new[] { 1, 2, 3 }) ||
            rows.Any(r => r.CraftType != 1 || r.Level < 1 || !r.Simple))
            throw new InvalidDataException("Expected only the three verified blacksmith recipes.");
        string[] gates = ["RequiredQuality", "RequiredCraftsmanship", "RequiredControl", "Quest", "ItemRequired",
            "StatusRequired", "SecretRecipeBook", "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel"];
        foreach (var raw in doc.RootElement.GetProperty("rows").EnumerateArray())
        {
            var requirements = raw.GetProperty("requirements");
            if (gates.Any(name => !requirements.TryGetProperty(name, out _)) ||
                requirements.EnumerateObject().Any(f => f.Value.ValueKind != JsonValueKind.False &&
                    !(f.Value.ValueKind == JsonValueKind.Number && f.Value.GetInt32() == 0)) ||
                raw.GetProperty("level").GetInt32() != raw.GetProperty("levelData").GetProperty("ClassJobLevel").GetInt32())
                throw new InvalidDataException("Unsupported manual recipe requirements.");
        }
        craftTypes = stage1Path is null ? new(StringComparer.Ordinal) { ["BSM"] = 1 }
            : CraftingGatheringCatalog.MergeRecipes(stage1Path, recipes);
    }

    public ManualCraftResult Check(Career career, InventoryRules inventory, int recipeId, bool settle)
    {
        var selected = career.SelectedJobId;
        if (!craftTypes.TryGetValue(selected, out var type) || !career.UnlockedJobs.Contains(selected) ||
            !career.Progress.TryGetValue(selected, out var job) || job.Level < 1)
            throw new RuleException("profession-level", "An unlocked, selected crafting profession is required.");
        var bag = career.ClientInventory ?? throw new RuleException("inventory-unavailable", "Open the bag first.");
        var rules = new CraftingRules(recipes, inventory);
        var attempt = new CraftAttempt();
        if (rules.Start(attempt, bag, recipeId, type, job.Level) is { } denied) throw new RuleException(denied, denied);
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
    // Recheck the actual job reward and currently equipped tool while holding the same save lock as consumption.
    private void RequireArtisanEquipment(Career career, string job)
    {
        if (!QuestCatalog.DohEnabled || catalog.Artisans?.Find(job) is not { } entry) throw Error("doh-disabled");
        if (career.ClientQuests?.Completed.Contains(entry.IntroQuest) != true || !career.RewardedQuestIds.Contains(entry.IntroQuest))
            throw Error("artisan-enrollment-required");
        if (!EnrolledArtisan(career, entry)) throw Error("artisan-tool-required");
    }

    // Begin and cancel reserve nothing. The live host owns the attempt and the character check.
    public ManualCraftResult ManualCraft(Operation op, ManualCrafting rules, int recipeId, string? attemptKey)
    {
        ManualCraftResult Apply(SaveState state)
        {
            var career = Own(state, op);
            RequireOutsideRunOrField(state, career);
            if (!ArtisanCatalog.IsClass(career.SelectedJobId)) throw Error("profession-level");
            RequireArtisanEquipment(career, career.SelectedJobId);
            return rules.Check(career, ItemRules(), recipeId, attemptKey != null);
        }
        if (attemptKey == null) return store.Read(Apply);
        if (!attemptKey.StartsWith("craft/", StringComparison.Ordinal)) throw Error("unknown-attempt");
        // Failed validations throw before commit, so a retry after freeing a slot is not poisoned by a refusal receipt.
        return store.Mutate(op with { Id = attemptKey }, new { kind = "manual-craft", op.CharacterId, recipeId }, Apply);
    }
}
