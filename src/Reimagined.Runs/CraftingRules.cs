namespace Reimagined.Runs;

public sealed record CraftMaterial(int Item, int Quantity);
public sealed record CraftRecipe(int Id, int CraftType, int Level, int Result, int Quantity,
    List<CraftMaterial> Materials, bool Simple);

// Persist this alongside the character inventory under the same SaveStore mutation.
public sealed class CraftAttempt
{
    public int RecipeId { get; set; }
    public string Phase { get; set; } = "idle";
}

public sealed class CraftingRules(IReadOnlyDictionary<int, CraftRecipe> recipes, InventoryRules inventory)
{
    public string? Start(CraftAttempt attempt, ClientInventory bag, int recipeId, int craftType, int level)
    {
        if (attempt.Phase != "idle") return "attempt-already-used";
        if (!recipes.TryGetValue(recipeId, out var r)) return "unknown-recipe";
        if (!r.Simple || r.Result <= 1 || r.Quantity <= 0 || r.Materials.Count == 0
            || r.Materials.Any(m => m.Item <= 1 || m.Quantity <= 0)) return "unsupported-recipe";
        if (r.CraftType != craftType || level < r.Level) return "profession-level";
        if (!TakeMaterials(bag.Clone(), r)) return "materials";
        attempt.RecipeId = r.Id;
        attempt.Phase = "working";
        return null;
    }

    public static string? Cancel(CraftAttempt attempt)
    {
        if (attempt.Phase != "working") return "not-working";
        attempt.Phase = "cancelled";
        return null;
    }

    // Only a trusted, completed normal-quality synthesis may be settled here.
    public string? CompleteNormal(CraftAttempt attempt, ClientInventory bag)
    {
        if (attempt.Phase != "working") return "not-working";
        if (!recipes.TryGetValue(attempt.RecipeId, out var r) || !r.Simple) return "unknown-or-unsupported-recipe";
        var work = bag.Clone();
        if (!TakeMaterials(work, r)) return "materials";
        var grant = inventory.Add(work, r.Result, r.Quantity);
        if (!grant.Accepted) return grant.Reason ?? "delivery-refused";
        bag.Containers = work.Containers;
        attempt.Phase = "completed";
        return null;
    }

    private static bool TakeMaterials(ClientInventory work, CraftRecipe recipe)
    {
        foreach (var material in recipe.Materials)
        {
            var left = material.Quantity;
            // HQ input affects synthesis quality; preserve it until that path is verified.
            var sources = work.All().Where(s => s.Stack.ItemId == material.Item && !s.Stack.Hq &&
                (material.Item is >= 2 and <= 19
                    ? s.Container == InvContainers.Crystals && s.Slot == material.Item - 2
                    : InvContainers.IsBag(s.Container))).ToList();
            foreach (var source in sources)
            {
                var take = Math.Min(left, source.Stack.Quantity);
                source.Stack.Quantity -= take;
                if (source.Stack.Quantity == 0) work.Set(source.Container, source.Slot, null);
                left -= take;
                if (left == 0) break;
            }
            if (left != 0) return false;
        }
        return true;
    }
}
