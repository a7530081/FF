namespace Reimagined.Runs;

public sealed record GatherMember(int Slot, int GatherRow, int Item, bool Hidden);
public sealed record GatherPoint(int Id, int Base, int Territory, int Type, List<int> Bonus,
    int Subcategory, List<GatherMember> Members);

// Store one visit under the character and commit it atomically with ClientInventory.
public sealed class GatherVisit
{
    public string Phase { get; set; } = "new";
    public int Point { get; set; }
    public long Instance { get; set; }
    public int Remaining { get; set; }
    public int Attempt { get; set; }
    public int? PendingSlot { get; set; }

}

public sealed class GatheringJournal
{
    public SortedSet<int> DiscoveredGatherRows { get; set; } = [];
}

public sealed class GatheringRules(IReadOnlyDictionary<int, GatherPoint> points, InventoryRules inventory)
{
    // The calling server must already have verified visibility, distance and current uses.
    public string? Open(GatherVisit visit, int point, long instance, int territory, int toolType, int remaining)
    {
        if (visit.Phase != "new") return "visit-used";
        if (!points.TryGetValue(point, out var node)) return "unknown-point";
        if (instance <= 0 || node.Territory != territory || node.Type != toolType) return "wrong-node-context";
        if (node.Bonus.Count != 0 || node.Subcategory != 0) return "special-node-unverified";
        if (remaining <= 0) return "depleted";
        visit.Point = point;
        visit.Instance = instance;
        visit.Remaining = remaining;
        visit.Phase = "open";
        return null;
    }

    public string? Select(GatherVisit visit, long instance, int slot, int gatherRow)
    {
        if (visit.Phase != "open" || visit.Instance != instance) return "inactive-or-wrong-instance";
        if (visit.PendingSlot != null) return "attempt-pending";
        var member = points[visit.Point].Members.SingleOrDefault(m => m.Slot == slot);
        if (member is null || member.GatherRow != gatherRow || member.Hidden) return "unavailable-member";
        visit.PendingSlot = slot;
        visit.Attempt++;
        return null;
    }

    // Authoritative outcome only: quantity and the post-action node uses come from the verified resolver.
    public string? Resolve(GatherVisit visit, GatheringJournal journal, ClientInventory bag, long instance, int attempt, int quantity, int remaining)
    {
        if (visit.Phase != "open" || visit.Instance != instance || visit.Attempt != attempt ||
            visit.PendingSlot is not int slot) return "stale-result";
        if (quantity < 0 || remaining < 0 || remaining > visit.Remaining) return "invalid-result";
        var member = points[visit.Point].Members.Single(m => m.Slot == slot);
        if (quantity > 0)
        {
            var result = inventory.Add(bag, member.Item, quantity);
            if (!result.Accepted) return result.Reason ?? "delivery-refused";
            journal.DiscoveredGatherRows.Add(member.GatherRow);
        }
        visit.PendingSlot = null;
        visit.Remaining = remaining;
        if (remaining == 0) visit.Phase = "depleted";
        return null;
    }

    public static void Close(GatherVisit visit)
    {
        visit.PendingSlot = null;
        visit.Phase = "closed";
    }
}
