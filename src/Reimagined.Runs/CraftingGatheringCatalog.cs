using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// Join the supplied stage-1 pack to the original-client adapters. The offline Stage1 simulator strips bonus/perception
/// columns, so verify the source projection here. The count column, exported map radius and item level rows are NOT
/// attempts, an interaction range, or yield rates. No number for those is inferred here.
/// </summary>
public static class CraftingGatheringCatalog
{
    public const string RelativePath = "data/original-client/systems/doh-stage1/stage1.json";
    public const string Switch = "OF_DOH";

    private static JsonDocument Read(string path)
    {
        var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        if (doc.RootElement.ValueKind == JsonValueKind.Object &&
            doc.RootElement.TryGetProperty("schema", out var s) && s.ValueKind == JsonValueKind.String &&
            s.GetString() == "e27-doh-stage1/1") return doc;
        doc.Dispose();
        throw new InvalidDataException("Unexpected DoH stage-1 schema.");
    }

    private static int I(JsonElement row, string key) => row.GetProperty(key).GetInt32();
    private static JsonElement.ArrayEnumerator Rows(JsonElement row, string key) => row.GetProperty(key).EnumerateArray();
    private static void Require(bool ok)
    {
        if (!ok) throw new InvalidDataException("Conflicting or invalid DoH stage-1 rows.");
    }

    // Merge only matching duplicate ids. In the supplied tables the overlap is Recipe 1.
    internal static Dictionary<string, int> MergeRecipes(string path, Dictionary<int, CraftRecipe> recipes)
    {
        using var doc = Read(path);
        var source = doc.RootElement;
        var classes = Rows(source, "classes").Where(c => c.GetProperty("role").GetString() == "crafter")
            .ToDictionary(c => c.GetProperty("abbr").GetString()!, c => I(c, "craftType"), StringComparer.Ordinal);
        Require(classes.Count == 8 && classes.Values.Order().SequenceEqual(Enumerable.Range(0, 8)) &&
                QuestCatalog.DohClasses.Where(c => c.Id is >= 8 and <= 15)
                    .All(c => classes.TryGetValue(c.Abbr, out var t) && t == c.Id - 8));
        var seen = new HashSet<int>();
        foreach (var r in Rows(source, "recipes"))
        {
            var id = I(r, "recipe");
            var type = I(r, "craftType");
            var level = I(r.GetProperty("level"), "classJobLevel");
            var output = I(r, "result");
            var amount = I(r, "amountResult");
            var materials = Rows(r, "ingredients").Select(m => new CraftMaterial(I(m, "item"), I(m, "amount"))).ToList();
            Require(id > 0 && seen.Add(id) && classes.ContainsValue(type) && level > 0 && output > 1 && amount > 0 &&
                    materials.Count > 0 && materials.All(m => m.Item > 1 && m.Quantity > 0));
            bool simple = !r.GetProperty("gates").EnumerateObject().Any();
            if (recipes.TryGetValue(id, out var existing))
            {
                Require(simple && existing.CraftType == type && existing.Level == level && existing.Result == output &&
                        existing.Quantity == amount && existing.Materials.OrderBy(m => m.Item).SequenceEqual(materials.OrderBy(m => m.Item)));
            }
            else if (simple) recipes.Add(id, new(id, type, level, output, amount, materials, true));
        }
        Require(seen.Contains(1));
        return classes;
    }

    /// <summary>Only explicitly placed, visible members without extra perception requirements are eligible.
    /// Keep special nodes in the index so GatheringRules.Open can refuse them. Never infer missing slots.</summary>
    public static void MergeGathering(string path, Dictionary<int, GatherPoint> points,
        Dictionary<(int Point, int Slot), string> names, ItemCatalog items)
    {
        using var doc = Read(path);
        var source = doc.RootElement;
        var placements = Rows(source, "points").ToDictionary(p => I(p, "point"));
        var seen = new HashSet<(int Point, int Slot)>();
        foreach (var group in Rows(source, "gather"))
        {
            var item = I(group, "item");
            var entry = items.Find(item);
            Require(item > 1 && entry != null);
            foreach (var r in Rows(group, "rows"))
            {
                if (r.GetProperty("isHidden").GetBoolean() || I(r, "perceptionReq") != 0) continue;
                var row = I(r, "gatheringItem");
                var slot = I(r, "slot");
                var type = I(r, "gatheringType");
                var nodeBase = I(r, "base");
                Require(row > 0 && slot >= 0 && type is >= 0 and <= 3 && nodeBase > 0);
                foreach (var link in Rows(r, "placedPoints"))
                {
                    var id = link.GetInt32();
                    var p = placements[id];
                    var slots = p.GetProperty("baseItems");
                    var territory = I(p, "territory");
                    Require(id is > 0 and <= ushort.MaxValue && territory > 0 && seen.Add((id, slot)) &&
                            I(p, "base") == nodeBase && I(p, "gatheringType") == type &&
                            I(p, "type") == 1 && slot < slots.GetArrayLength() && slots[slot].GetInt32() == row);
                    var bonus = Rows(p, "bonus").Select(b => b.GetInt32()).ToList();
                    var category = I(p, "subCategory");
                    if (!points.TryGetValue(id, out var point))
                        points.Add(id, point = new(id, nodeBase, territory, type, bonus, category, []));
                    Require(point.Base == nodeBase && point.Territory == territory && point.Type == type &&
                            point.Bonus.SequenceEqual(bonus) && point.Subcategory == category);
                    var member = new GatherMember(slot, row, item, false);
                    var previous = point.Members.SingleOrDefault(m => m.Slot == slot);
                    if (previous is not null) Require(previous == member);
                    else point.Members.Add(member);
                    names[(id, slot)] = entry!.Name;
                }
            }
        }
        foreach (var p in points.Values) p.Members.Sort((a, b) => a.Slot.CompareTo(b.Slot));
    }
}
