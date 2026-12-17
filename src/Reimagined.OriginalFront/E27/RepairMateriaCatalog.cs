using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>Read-only preflight. Item col 86 and Materia grade item IDs are available locally.
/// No inference about col 87, caps, learning, bonuses, failure, extraction or overmelding.</summary>
internal sealed class RepairMateriaCatalog
{
    private readonly HashSet<int> stones = [];
    private readonly Dictionary<int, int> slotCounts = [];

    internal static RepairMateriaCatalog Load(string project)
    {
        var dir = Path.Combine(project, "data", "original-client", "e27-open-materia");
        var result = new RepairMateriaCatalog();
        using var items = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir, "item-materia-slots.json")));
        using var grades = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir, "materia-table.json")));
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
            foreach (var stone in row.GetProperty("grades").EnumerateArray())
                result.stones.Add(stone.GetProperty("itemId").GetInt32());
        if (result.slotCounts.Count != items.RootElement.GetProperty("itemsWithSlotsOrCol87").GetInt32() ||
            result.stones.Count == 0) throw new InvalidDataException("Incomplete materia table.");
        return result;
    }

    internal string Check(InventorySlotView view, RepairTarget gear, RepairTarget stone)
    {
        if (!RepairMateriaHost.Repairable(gear.Container) || !InvContainers.IsBag(stone.Container) ||
            gear.Slot >= InvContainers.Capacity(gear.Container) || stone.Slot >= InvContainers.Capacity(stone.Container) ||
            (gear.Container, gear.Slot) == (stone.Container, stone.Slot)) return "bad-target";
        bool Match(RepairTarget t, bool equipment) => view.Slots.Any(s =>
            s.Container == t.Container && s.Slot == t.Slot && s.ItemId == t.ItemId &&
            (equipment ? s.Quantity == 1 : s.Quantity > 0));
        if (!Match(gear, true) || !Match(stone, false)) return "item-mismatch";
        if (!stones.Contains(stone.ItemId)) return "unknown-materia";
        if (slotCounts.GetValueOrDefault(gear.ItemId) <= 0) return "no-standard-slot";
        // A static match never grants a meld or consumes a stone.
        return "materia-open";
    }
}
