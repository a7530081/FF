namespace Reimagined.Runs;

/// <summary>Keep the normal inventory contract unchanged unless this particular stack carries a look.</summary>
public static class CosmeticFields
{
    public const string Switch = "OF_E27_GLAMOUR";
    public static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";

    public static object Slot(SlotChange c)
    {
        if (c.Look is { } look && Enabled)
            return new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq,
                cond = c.Condition, primary = c.Primary, glamour = look.Glamour, stains = new int[] { look.Stain1, look.Stain2 } };
        return new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary };
    }

    public static object Buyback(BuybackLine b)
    {
        if (b.Look is { } look && Enabled)
            return new { shopId = b.ShopId, item = b.Item, qty = b.Qty, price = b.UnitPrice, hq = b.Hq,
                cond = b.Condition, glamour = look.Glamour, stains = new int[] { look.Stain1, look.Stain2 } };
        return new { shopId = b.ShopId, item = b.Item, qty = b.Qty, price = b.UnitPrice, hq = b.Hq, cond = b.Condition };
    }

    public static object Equipped(EquippedModel e)
    {
        if (e.Look is { } look && Enabled)
            return new { slot = e.Slot, item = e.ItemId, main = e.MainModel, sub = e.SubModel, hq = e.Hq,
                glamour = look.Glamour, glamourMain = e.GlamourMain, glamourSub = e.GlamourSub,
                stains = new int[] { look.Stain1, look.Stain2 } };
        return new { slot = e.Slot, item = e.ItemId, main = e.MainModel, sub = e.SubModel, hq = e.Hq };
    }

    // Unverified race / company and multi-slot combinations are not safe to project.
    internal static bool Wearable(ItemCatalog items, ItemRow item, int slot, EquipContext who) =>
        item.Slots.Contains(slot) && items.UsableBy(item, who.Job) && item.LevelEquip <= who.Level &&
        (item.GrandCompany == 0 || item.GrandCompany == who.GrandCompany) &&
        (item.Restrict <= 1 || (who.RaceId is >= 1 and <= 8 && who.Gender is 0 or 1 &&
            items.EquipRace.TryGetValue(item.Restrict, out var r) && r.Length >= 10 && items.CanWear(item, who.RaceId, who.Gender)));

    internal static bool Compatible(ItemCatalog items, ItemRow physical, ItemRow appearance, int slot, EquipContext who) =>
        appearance.Id != physical.Id && appearance.Ui == physical.Ui &&
        appearance.SlotCat == physical.SlotCat && appearance.Blocked.SequenceEqual(physical.Blocked) &&
        appearance.LevelEquip <= physical.LevelEquip && appearance.MainModel != 0 && appearance.Stack == 1 &&
        Wearable(items, appearance, slot, who);

    internal static EquippedModel Model(int slot, ItemStack stack, ItemRow row, ItemCatalog items, EquipContext? wearer)
    {
        var model = new EquippedModel(slot, stack.ItemId, row.MainModel.ToString(), row.SubModel.ToString(), stack.Hq);
        if (stack.Look is not { } look || wearer == null || !Enabled || !Wearable(items, row, slot, wearer)) return model;
        if (look.Glamour == 0) return model with { Look = look };
        // A job change can hide a projection. Never re-equip the appearance, or change physical damage/defence.
        if (items.Find(look.Glamour) is not { } from || !Compatible(items, row, from, slot, wearer)) return model;
        return model with { Look = look, GlamourMain = from.MainModel.ToString(), GlamourSub = from.SubModel.ToString() };
    }
}
