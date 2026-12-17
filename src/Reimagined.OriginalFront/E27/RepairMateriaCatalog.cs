using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>Read-only preflight. Total standard sockets and unadjusted candidate bonuses only.
/// No inference about open sockets, effective stats, learning, success, extraction or overmelding.</summary>
internal sealed class RepairMateriaCatalog
{
    private sealed record Stone(string Name, int Grade, int Param, int MinimumLevel, int Value);
    internal sealed record Preview(int Grade, int BaseParamId, int EstimatedBaseValue,
        int MinimumItemLevel, int GearItemLevel, int TotalStandardSlots);
    private readonly HashSet<int> stones = [];
    private readonly Dictionary<int, Stone> reviewed = [];
    private readonly Dictionary<int, int> slotCounts = [];

    // Positive rows were checked individually. Do not promote new values or a changed
    // column layout on schema alone. Normalize checkout line endings before comparison.
    private static JsonDocument ReviewedTable(string file, string digest)
    {
        var text = File.ReadAllText(file).Replace("\r\n", "\n", StringComparison.Ordinal);
        var bytes = Encoding.UTF8.GetBytes(text);
        if (Convert.ToHexString(SHA256.HashData(bytes)) != digest)
            throw new InvalidDataException("Unreviewed materia data.");
        return JsonDocument.Parse(bytes);
    }

    internal static RepairMateriaCatalog Load(string project)
    {
        var dir = Path.Combine(project, "data", "original-client", "e27-open-materia");
        var result = new RepairMateriaCatalog();
        using var items = ReviewedTable(Path.Combine(dir, "item-materia-slots.json"),
            "081E9AA871A1DBAE19EA7B2E6F543E418EB11DBEECDCDCDC304146821AB4D8A1");
        using var grades = ReviewedTable(Path.Combine(dir, "materia-table.json"),
            "EF534A814430D23E639E552BE98BEA7032AD99EA9F50DF99E04AAAC9D0266A86");
        if (items.RootElement.GetProperty("schema").GetString() != "e27-open-materia-item-slots/1" ||
            grades.RootElement.GetProperty("schema").GetString() != "e27-open-materia-table/1")
            throw new InvalidDataException("Unexpected materia schema.");
        foreach (var group in items.RootElement.GetProperty("groups").EnumerateObject())
        {
            var key = group.Name.Split(',')[0];
            if (!key.StartsWith("slots=", StringComparison.Ordinal) || !int.TryParse(key.AsSpan(6), out int count) ||
                count is < 0 or > 5) throw new InvalidDataException("Invalid materia slot count.");
            foreach (var item in group.Value.EnumerateArray())
                if (!result.slotCounts.TryAdd(item.GetInt32(), count)) throw new InvalidDataException("Duplicate materia gear.");
        }
        foreach (var row in grades.RootElement.GetProperty("rows").EnumerateArray())
        {
            int param = row.GetProperty("baseParamId").GetInt32();
            foreach (var stone in row.GetProperty("grades").EnumerateArray())
            {
                int id = stone.GetProperty("itemId").GetInt32();
                if (!result.stones.Add(id)) throw new InvalidDataException("Duplicate materia item.");
                int value = stone.GetProperty("value").GetInt32();
                if (value <= 0) continue;
                int grade = stone.GetProperty("grade").GetInt32() + 1;
                int minimum = stone.GetProperty("itemLevel").GetInt32();
                string? name = stone.GetProperty("itemName").GetString();
                if (param is not (6 or 19 or 22 or 27 or 44 or 45 or 46 or 10 or 11 or 70 or 71 or 72 or 73) ||
                    grade is < 1 or > 12 || minimum <= 0 || string.IsNullOrEmpty(name) ||
                    stone.GetProperty("itemUICategory").GetInt32() != 58)
                    throw new InvalidDataException("Invalid materia candidate.");
                result.reviewed.Add(id, new(name, grade, param, minimum, value));
            }
        }
        if (result.slotCounts.Count != items.RootElement.GetProperty("itemsWithSlotsOrCol87").GetInt32() ||
            result.reviewed.Count != 156) throw new InvalidDataException("Incomplete materia table.");
        return result;
    }

    internal string Check(InventorySlotView view, RepairTarget gear, RepairTarget stone,
        Func<int, ItemRow?> find, out Preview? preview)
    {
        preview = null;
        if (!RepairMateriaHost.Repairable(gear.Container) || !InvContainers.IsBag(stone.Container) ||
            gear.Slot < 0 || stone.Slot < 0 ||
            gear.Slot >= InvContainers.Capacity(gear.Container) || stone.Slot >= InvContainers.Capacity(stone.Container) ||
            (gear.Container, gear.Slot) == (stone.Container, stone.Slot)) return "bad-target";
        bool Match(RepairTarget t, bool equipment) => view.Slots.Where(s =>
            s.Container == t.Container && s.Slot == t.Slot).Take(2).ToArray() is [var slot] &&
            slot.ItemId == t.ItemId && (equipment ? slot.Quantity == 1 : slot.Quantity > 0);
        if (!Match(gear, true) || !Match(stone, false)) return "item-mismatch";
        if (!stones.Contains(stone.ItemId)) return "unknown-materia";
        int slots = slotCounts.GetValueOrDefault(gear.ItemId);
        if (slots <= 0) return "no-standard-slot";
        // A historical zero-value stone keeps the old refusal without a preview.
        if (!reviewed.TryGetValue(stone.ItemId, out var candidate)) return "materia-open";
        if (find(stone.ItemId) is not { Ui: 58, IsEquipment: false } item ||
            item.Id != stone.ItemId || item.ItemLevel != candidate.MinimumLevel || item.Name != candidate.Name ||
            find(gear.ItemId) is not { IsEquipment: true, ItemLevel: > 0 } equipped || equipped.Id != gear.ItemId)
            return "materia-data-unavailable";
        preview = new(candidate.Grade, candidate.Param, candidate.Value,
            candidate.MinimumLevel, equipped.ItemLevel, slots);
        // The minimum is per stone, including the crafting/gathering exceptions.
        // Meeting it is never a successful meld or a guarantee of available capacity.
        return equipped.ItemLevel < candidate.MinimumLevel ? "materia-item-level" : "materia-open";
    }
}
