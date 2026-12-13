namespace Reimagined.Runs;

public sealed record InventorySlotView(List<SlotChange> Slots, long Gil);

public sealed partial class RunService
{
    // Unlike login snapshots, these observations never seed inventory or create operation receipts.
    public List<int> ReadCompletedQuests(string ownerId, string characterId) =>
        store.Read(state => Own(state, ownerId, characterId).ClientQuests?.Completed.ToList() ?? new List<int>());

    public InventorySlotView ReadInventorySlots(string ownerId, string characterId) => store.Read(state =>
    {
        var career = Own(state, ownerId, characterId);
        var slots = career.ClientInventory?.Flatten().OrderBy(k => k.Key.Item1).ThenBy(k => k.Key.Item2)
            .Select(k => new SlotChange(k.Key.Item1, k.Key.Item2, k.Value.ItemId, k.Value.Quantity, k.Value.Hq, k.Value.Condition, false)).ToList();
        return new InventorySlotView(slots ?? [], career.Gil);
    });
}
