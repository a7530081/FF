using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 wire-repair-materia: read-only view of RunService's inventory for <see cref="RepairMateriaHost"/>. It only converts the public
/// <see cref="InventorySlotView"/> (SlotChange carries Condition, ClientInventory.cs). There is deliberately no writer here: RunService has no
/// public method that sets ItemStack.Condition, and composing ChangeGil with anything else would not be atomic (STATUS.md, blocker B1).
/// </summary>
public static class RepairMateriaRunsAdapter
{
    public static RepairView View(InventorySlotView snap) =>
        new(snap.Slots.Select(s => new RepairSlot(s.Container, s.Slot, s.ItemId, s.Quantity, s.Hq, s.Condition)).ToList(), snap.Gil);
}
