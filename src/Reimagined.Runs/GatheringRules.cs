namespace Reimagined.Runs;

public sealed record GatherMember(int Slot, int GatherRow, int Item, bool Hidden);
public sealed record GatherPoint(int Id, int Base, int Territory, int Type, List<int> Bonus,
    int Subcategory, List<GatherMember> Members);

// Only completed attempts survive a restart. The transient pending selection never reserves a bag slot.
public sealed record GatherNodeProgress(int Point, int Attempt, int Remaining);
public sealed class ClientGatheringState
{
    public GatheringJournal Journal { get; set; } = new();
    public SortedDictionary<long, GatherNodeProgress> Nodes { get; set; } = [];
}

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
    internal GatheringRules WithInventory(InventoryRules trusted) => new(points, trusted);

    // Same inferred map as the E27 host. Tool ownership and reach still require an independent host witness.
    public int ToolFor(string job, int point)
        => points.TryGetValue(point, out var p) && (job, p.Type) is ("MIN", 0 or 1) or ("BTN", 2 or 3) ? p.Type : -1;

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
        if (member is null || member.GatherRow != gatherRow || member.Hidden || member.Item <= 1 || member.GatherRow <= 0)
            return "unavailable-member";
        if (visit.Attempt == int.MaxValue) return "attempt-limit";
        visit.PendingSlot = slot;
        visit.Attempt++;
        return null;
    }

    // Authoritative outcome only: quantity and the post-action node uses come from the verified resolver.
    public string? Resolve(GatherVisit visit, GatheringJournal journal, ClientInventory bag, long instance, int attempt, int quantity, int remaining)
        => Resolve(visit, journal, bag, instance, attempt, quantity, remaining, out _);

    internal string? Resolve(GatherVisit visit, GatheringJournal journal, ClientInventory bag, long instance, int attempt, int quantity, int remaining,
        out InventoryResult? delivery)
    {
        delivery = null;
        if (visit.Phase != "open" || visit.Instance != instance || visit.Attempt != attempt ||
            visit.PendingSlot is not int slot) return "stale-result";
        if (quantity < 0 || remaining < 0 || remaining > visit.Remaining) return "invalid-result";
        var member = points[visit.Point].Members.Single(m => m.Slot == slot);
        if (quantity > 0)
        {
            // The crystal container has one bounded stack. Reject impossible inputs before its integer addition.
            if (member.Item <= 19 && inventory.Items.Find(member.Item) is { } crystal &&
                quantity > crystal.Stack - (bag.Get(InvContainers.Crystals, member.Item - 2)?.Quantity ?? 0))
                return "stack-full";
            delivery = inventory.Add(bag, member.Item, quantity);
            if (!delivery.Accepted) return delivery.Reason ?? "delivery-refused";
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
