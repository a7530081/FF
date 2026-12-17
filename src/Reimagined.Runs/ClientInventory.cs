using System.Text.Json.Serialization;

namespace Reimagined.Runs;

/// <summary>
/// Container ids of the TC 7.3 client (MEASURED table, docs/original-client-inventory-packets.md section 1.3 and 3.1) and their sizes.
/// E14 (owner bug "放到倒數兩排的裝備會出現問題"): sizes are now the client's own, MEASURED in the container init 0x8270e0 (size at
/// container +0x14): bags 0..3 = 35, armoury 3200..3209 = 35, main hand 3500 = 50, rings 3300 = 50, soul crystal 3400 = 25, equipped
/// 1000 = 14, crystals 2001 = 18, currency 2000 = 11. The earlier implementation_choice of 25 for every armoury container refused
/// slots 25..34, i.e. the last two rows of the 5 x 7 armoury grid (e14-t2: client 355 moves to 3205/27, 3205/31, 3203/26 refused
/// "slot-out-of-range").
/// </summary>
public static class InvContainers
{
    public const int Equipped = 1000, Gil = 2000, Crystals = 2001;
    public static readonly int[] Bags = [0, 1, 2, 3];
    /// <summary>Main hand, off hand .. wrists (3200..3209), rings, soul crystal. 3204 (waist) is known to the client table.</summary>
    public static readonly int[] Armoury = [3500, 3200, 3201, 3202, 3203, 3204, 3205, 3206, 3207, 3208, 3209, 3300, 3400];
    public const int BagSize = 35, ArmourySize = 35, ArmouryLargeSize = 50, SoulCrystalSize = 25, EquippedSlots = 14, CrystalSlots = 18, MaxGil = 999_999_999;
    public static readonly string[] SlotNames = ["MainHand", "OffHand", "Head", "Body", "Hands", "Waist", "Legs", "Feet", "Ears", "Neck",
        "Wrists", "RingRight", "RingLeft", "SoulCrystal"];

    public static bool IsBag(int c) => c is >= 0 and <= 3;
    public static bool IsArmoury(int c) => Array.IndexOf(Armoury, c) >= 0;
    public static bool IsKnown(int c) => IsBag(c) || IsArmoury(c) || c is Equipped or Gil or Crystals;
    /// <summary>MEASURED 0x833c70: equipped slot -> armoury container (0 -> 3500, 1..10 -> 3200..3209, 11/12 -> 3300, 13 -> 3400).</summary>
    public static int ArmouryForSlot(int slot) => slot == 0 ? 3500 : slot is 11 or 12 ? 3300 : slot == 13 ? 3400 : slot is >= 1 and <= 10 ? 3199 + slot : -1;
    public static int Capacity(int c) => IsBag(c) ? BagSize : c is 3500 or 3300 ? ArmouryLargeSize : c == 3400 ? SoulCrystalSize : IsArmoury(c) ? ArmourySize : c == Equipped ? EquippedSlots :
        c == Crystals ? CrystalSlots : c == Gil ? 1 : 0;
    /// <summary>The containers a client drag/drop may name as source or destination (not gil, not crystals).</summary>
    public static bool Movable(int c) => IsBag(c) || IsArmoury(c) || c == Equipped;
}

/// <summary>Immutable display metadata of this exact equipment piece, never an equipment stat.</summary>
public sealed record ItemLook(int Glamour, byte Stain1, byte Stain2);

/// <summary>One item stack. Condition 30000 = 100 % (REFERENCE ClientStructs; ItemInfo +0x22).</summary>
public sealed class ItemStack
{
    public int ItemId { get; set; }
    public int Quantity { get; set; } = 1;
    public bool Hq { get; set; }
    public int Condition { get; set; } = 30000;
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public ItemLook? Look { get; set; }
    public ItemStack Copy() => new() { ItemId = ItemId, Quantity = Quantity, Hq = Hq, Condition = Condition, Look = Look };
    public bool Same(ItemStack o) => ItemId == o.ItemId && Quantity == o.Quantity && Hq == o.Hq && Condition == o.Condition && Look == o.Look;
}

/// <summary>A slot after an operation (ItemId 0 / Quantity 0 = empty). Primary = the slot the request named (the client changed it locally).</summary>
public sealed record SlotChange(int Container, int Slot, int ItemId, int Quantity, bool Hq, int Condition, bool Primary)
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public ItemLook? Look { get; init; }
}

/// <summary>
/// Result of one inventory operation. Accepted = false never changes state; Truth then holds the server's contents of the slots the request
/// named, so the front can restore the client's local change (835 for each, then 836 type 7).
/// </summary>
public sealed record InventoryResult(bool Accepted, string? Reason, List<SlotChange> Changed, List<SlotChange> Truth, bool EquippedChanged, int ItemLevel);

/// <summary>A client InventoryModify 355 reduced to the rules vocabulary. Op = move | exchange | split | merge | discard.</summary>
public sealed record InventoryRequest(string Op, int SrcContainer, int SrcSlot, int SrcQty = 0, int SrcItem = 0,
    int DstContainer = 0, int DstSlot = 0, int DstQty = 0, int DstItem = 0);

/// <summary>Who is equipping: the current ClassJob abbreviation (THM, BLM, ...) and its level. A permanent job change is never done by an equip.</summary>
/// <summary>Equip context. E24: race 1..8 / gender 0 male, 1 female (unknown = -1: not checked); GrandCompany 0 = no verified membership.</summary>
public sealed record EquipContext(string Job, int Level, int RaceId = -1, int Gender = -1, int GrandCompany = 0);

/// <summary>
/// The inventory of one character in TC container/slot terms. Gil (container 2000 slot 0, item 1) is NOT stored here: it lives in
/// Career.Gil and is copied in and out by RunService around each operation, so there is one source of truth.
/// </summary>
public sealed class ClientInventory
{
    public int Version { get; set; } = 1;
    public SortedDictionary<int, SortedDictionary<int, ItemStack>> Containers { get; set; } = new();
    [JsonIgnore] public long Gil { get; set; }

    public ItemStack? Get(int container, int slot) =>
        Containers.TryGetValue(container, out var c) && c.TryGetValue(slot, out var s) ? s : null;

    public void Set(int container, int slot, ItemStack? stack)
    {
        if (stack is null)
        {
            if (Containers.TryGetValue(container, out var c) && c.Remove(slot) && c.Count == 0) Containers.Remove(container);
            return;
        }
        if (!Containers.TryGetValue(container, out var d)) Containers[container] = d = new SortedDictionary<int, ItemStack>();
        d[slot] = stack;
    }

    public IEnumerable<(int Container, int Slot, ItemStack Stack)> All() =>
        Containers.SelectMany(c => c.Value.Select(s => (c.Key, s.Key, s.Value)));

    public int Count(int itemId) => All().Where(x => x.Stack.ItemId == itemId).Sum(x => x.Stack.Quantity);

    public ClientInventory Clone()
    {
        var o = new ClientInventory { Version = Version, Gil = Gil };
        foreach (var (c, s, st) in All()) o.Set(c, s, st.Copy());
        return o;
    }

    /// <summary>Every occupied slot as a flat map, including the virtual gil slot (2000, 0).</summary>
    public Dictionary<(int, int), ItemStack> Flatten()
    {
        var m = All().ToDictionary(x => (x.Container, x.Slot), x => x.Stack);
        m[(InvContainers.Gil, 0)] = new ItemStack { ItemId = 1, Quantity = (int)Math.Min(Gil, int.MaxValue) };
        return m;
    }
}

/// <summary>
/// The operations, over a <see cref="ClientInventory"/>. Every operation is atomic (it runs on a copy and is committed only when it is
/// accepted) and reports the changed slots by comparing before and after, so side effects (a displaced off hand, a swapped item) are listed too.
/// Rules marked implementation_choice are not from a source.
/// </summary>
public sealed class InventoryRules(ItemCatalog items)
{
    public ItemCatalog Items { get; } = items;

    // ------------------------------------------------------------------------------------------------ queries
    /// <summary>
    /// implementation_choice: average item level of the 12 gear slots (no waist, no soul crystal), a two-handed main hand counting twice,
    /// empty slots counting 0, floor. Shown by ActorControlSelf 521. The client's own formula was not read.
    /// </summary>
    public int ItemLevel(ClientInventory inv)
    {
        var sum = 0;
        foreach (var slot in new[] { 0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12 })
        {
            if (inv.Get(InvContainers.Equipped, slot) is not { } st || Items.Find(st.ItemId) is not { } row) continue;
            sum += row.ItemLevel;
            if (slot == 0 && row.TwoHanded) sum += row.ItemLevel;
        }
        return sum / 12;
    }

    public bool CanHold(int container, ItemRow row)
    {
        if (InvContainers.IsBag(container)) return row.Id > 19;
        if (InvContainers.IsArmoury(container)) return row.Slots.Count > 0 && InvContainers.ArmouryForSlot(row.Slots[0]) == container;
        return false;
    }

    // ------------------------------------------------------------------------------------------------ atomic runner
    private InventoryResult Run(ClientInventory inv, (int, int)[] primary, Func<ClientInventory, string?> body)
    {
        var work = inv.Clone();
        var before = inv.Flatten();
        var reason = body(work);
        if (reason is not null)
        {
            var truth = new List<SlotChange>();
            foreach (var (c, s) in primary)
            {
                if (!InvContainers.IsKnown(c) || s < 0 || s >= Math.Max(1, InvContainers.Capacity(c))) continue;
                var st = before.GetValueOrDefault((c, s));
                truth.Add(ToChange(c, s, st, true));
            }
            return new InventoryResult(false, reason, [], truth, false, ItemLevel(inv));
        }
        var after = work.Flatten();
        inv.Containers = work.Containers;
        inv.Gil = work.Gil;
        var changed = new List<SlotChange>();
        foreach (var key in before.Keys.Union(after.Keys).OrderBy(k => k.Item1).ThenBy(k => k.Item2))
        {
            before.TryGetValue(key, out var b); after.TryGetValue(key, out var a);
            if (b is not null && a is not null && b.Same(a)) continue;
            if (b is null && a is null) continue;
            changed.Add(ToChange(key.Item1, key.Item2, a, primary.Contains(key)));
        }
        return new InventoryResult(true, null, changed, [], changed.Any(c => c.Container == InvContainers.Equipped), ItemLevel(inv));
    }

    private static SlotChange ToChange(int c, int s, ItemStack? st, bool primary) =>
        st is null ? new SlotChange(c, s, 0, 0, false, 0, primary) : new SlotChange(c, s, st.ItemId, st.Quantity, st.Hq, st.Condition, primary) { Look = st.Look };

    /// <summary>A refusal with a reason of the caller's own (for example a run state), carrying the server truth of the named slots.</summary>
    public InventoryResult Refuse(ClientInventory inv, string reason, params (int, int)[] primary) => Run(inv, primary, _ => reason);

    // ------------------------------------------------------------------------------------------------ client requests
    /// <summary>One client InventoryModify, already reduced to the rules vocabulary. A stale source (the client names an item the slot does not hold) is refused.</summary>
    public InventoryResult Apply(ClientInventory inv, InventoryRequest req, EquipContext? ctx)
    {
        var primary = new List<(int, int)> { (req.SrcContainer, req.SrcSlot) };
        if (req.Op is not ("discard" or "consume")) primary.Add((req.DstContainer, req.DstSlot));
        return Run(inv, primary.ToArray(), w =>
        {
            var single = req.Op is "discard" or "consume";
            if (!InvContainers.Movable(req.SrcContainer) || !single && !InvContainers.Movable(req.DstContainer)) return "container-not-movable";
            if (req.SrcSlot < 0 || req.SrcSlot >= InvContainers.Capacity(req.SrcContainer) ||
                !single && (req.DstSlot < 0 || req.DstSlot >= InvContainers.Capacity(req.DstContainer))) return "slot-out-of-range";
            if (w.Get(req.SrcContainer, req.SrcSlot) is not { } src) return "source-empty";
            if (req.SrcItem != 0 && req.SrcItem % 1_000_000 != src.ItemId) return "stale-source";
            if (Items.Find(src.ItemId) is not { } srcRow) return "unknown-item";
            switch (req.Op)
            {
                case "move": return Transfer(w, req, srcRow, ctx, swap: false);
                case "exchange": return Transfer(w, req, srcRow, ctx, swap: true);
                case "split": return Split(w, req, src, srcRow);
                case "merge": return Merge(w, req, src, srcRow);
                case "consume":
                    // E19 item use (client 473 type 2): one item of the stack is used up
                    if (req.SrcContainer == InvContainers.Equipped) return "cannot-use-equipped";
                    if (src.Quantity <= 1) w.Set(req.SrcContainer, req.SrcSlot, null); else src.Quantity -= 1;
                    return null;
                case "discard":
                    if (req.SrcContainer == InvContainers.Equipped) return "cannot-discard-equipped";
                    if (srcRow.Indisposable) return "item-indisposable";
                    w.Set(req.SrcContainer, req.SrcSlot, null);
                    return null;
                default: return "unknown-operation";
            }
        });
    }

    private string? Transfer(ClientInventory w, InventoryRequest r, ItemRow srcRow, EquipContext? ctx, bool swap)
    {
        if (r.SrcContainer == r.DstContainer && r.SrcSlot == r.DstSlot) return "same-slot";
        if (r.SrcContainer == InvContainers.Equipped && r.DstContainer == InvContainers.Equipped) return "equipped-to-equipped";
        var dst = w.Get(r.DstContainer, r.DstSlot);
        if (dst is not null && !swap) return "destination-occupied";
        if (r.DstItem != 0 && dst is not null && r.DstItem % 1_000_000 != dst.ItemId) return "stale-destination";
        if (r.DstContainer == InvContainers.Equipped) return EquipInto(w, r.SrcContainer, r.SrcSlot, r.DstSlot, ctx);
        var src = w.Get(r.SrcContainer, r.SrcSlot)!;
        if (r.SrcContainer == InvContainers.Equipped)
        {
            if (!CanHold(r.DstContainer, srcRow)) return "container-rejects-item";
            // exchange with an occupied slot = equip that item into the vacated equipped slot
            if (dst is not null) return EquipInto(w, r.DstContainer, r.DstSlot, r.SrcSlot, ctx);
            w.Set(r.SrcContainer, r.SrcSlot, null);
            w.Set(r.DstContainer, r.DstSlot, src);
            return null;
        }
        if (!CanHold(r.DstContainer, srcRow)) return "container-rejects-item";
        if (dst is not null && (Items.Find(dst.ItemId) is not { } dstRow || !CanHold(r.SrcContainer, dstRow))) return "container-rejects-swapped-item";
        w.Set(r.DstContainer, r.DstSlot, src);
        w.Set(r.SrcContainer, r.SrcSlot, dst);
        return null;
    }

    /// <summary>
    /// Equip the item at (container, slot) into equipped slot eslot. Validates slot, ClassJobCategory (the current job only: a weapon or soul crystal of
    /// another class is refused, job change is not an equip effect here), level, and slots blocked by already-equipped items.
    /// implementation_choice: items in slots the new item blocks (off hand for a two-handed weapon, head/hands/legs/feet for some bodies) and the replaced
    /// item are moved to the source slot when it can hold them, else to their own armoury container, else to a bag; equipping into a slot that an equipped
    /// item blocks (an off hand under a two-hander) is refused.
    /// </summary>
    private string? EquipInto(ClientInventory w, int sc, int ss, int eslot, EquipContext? ctx)
    {
        var item = w.Get(sc, ss)!;
        var row = Items.Find(item.ItemId)!;
        if (eslot < 0 || eslot >= InvContainers.EquippedSlots || !row.Slots.Contains(eslot)) return "wrong-equip-slot";
        if (ctx is null) return "no-equip-context";
        if (!Items.UsableBy(row, ctx.Job)) return "job-mismatch";
        if (ctx.Level < row.LevelEquip) return "level-too-low";
        // E24 gear audit (a)1: Item.EquipRestriction (race/gender, same test as the store) and Item.GrandCompany (requires a matching membership)
        if (!Items.CanWear(row, ctx.RaceId, ctx.Gender)) return "race-gender-restricted";
        if (row.GrandCompany != 0 && row.GrandCompany != ctx.GrandCompany) return "grand-company-restricted";
        for (var k = 0; k < InvContainers.EquippedSlots; k++)
            if (k != eslot && w.Get(InvContainers.Equipped, k) is { } other && Items.Find(other.ItemId) is { } orow && orow.Blocked.Contains(eslot) &&
                !row.Blocked.Contains(k)) return "slot-blocked-by-equipped";
        var displaced = new List<ItemStack>();
        var old = w.Get(InvContainers.Equipped, eslot);
        w.Set(sc, ss, null);
        w.Set(InvContainers.Equipped, eslot, item);
        // the replaced item goes back to the vacated slot when that container can hold it
        if (old is not null)
        {
            if (Items.Find(old.ItemId) is { } oldRow && CanHold(sc, oldRow)) w.Set(sc, ss, old); else displaced.Add(old);
        }
        foreach (var b in row.Blocked)
            if (b != eslot && w.Get(InvContainers.Equipped, b) is { } blockedItem) { displaced.Add(blockedItem); w.Set(InvContainers.Equipped, b, null); }
        foreach (var d in displaced) if (!PlaceAnywhere(w, d)) return "no-room-for-displaced";
        return null;
    }

    /// <summary>Own armoury container first, then the bags.</summary>
    private bool PlaceAnywhere(ClientInventory w, ItemStack st)
    {
        var row = Items.Find(st.ItemId);
        var order = new List<int>();
        if (row is { Slots.Count: > 0 }) order.Add(InvContainers.ArmouryForSlot(row.Slots[0]));
        order.AddRange(InvContainers.Bags);
        foreach (var c in order)
            for (var s = 0; s < InvContainers.Capacity(c); s++)
                if (w.Get(c, s) is null) { w.Set(c, s, st); return true; }
        return false;
    }

    private string? Split(ClientInventory w, InventoryRequest r, ItemStack src, ItemRow row)
    {
        if (r.SrcContainer == InvContainers.Equipped || r.DstContainer == InvContainers.Equipped) return "cannot-split-equipped";
        if (r.SrcContainer == r.DstContainer && r.SrcSlot == r.DstSlot) return "same-slot";
        var n = r.DstQty > 0 ? r.DstQty : r.SrcQty;
        if (n <= 0 || n >= src.Quantity) return "bad-split-quantity";
        if (w.Get(r.DstContainer, r.DstSlot) is not null) return "destination-occupied";
        if (!CanHold(r.DstContainer, row)) return "container-rejects-item";
        src.Quantity -= n;
        w.Set(r.DstContainer, r.DstSlot, new ItemStack { ItemId = src.ItemId, Quantity = n, Hq = src.Hq, Condition = src.Condition });
        return null;
    }

    private string? Merge(ClientInventory w, InventoryRequest r, ItemStack src, ItemRow row)
    {
        if (r.SrcContainer == InvContainers.Equipped || r.DstContainer == InvContainers.Equipped) return "cannot-merge-equipped";
        if (r.SrcContainer == r.DstContainer && r.SrcSlot == r.DstSlot) return "same-slot";
        if (w.Get(r.DstContainer, r.DstSlot) is not { } dst) return "destination-empty";
        if (dst.ItemId != src.ItemId || dst.Hq != src.Hq) return "items-differ";
        var room = row.Stack - dst.Quantity;
        if (room <= 0) return "stack-full";
        var n = Math.Min(room, src.Quantity);
        dst.Quantity += n;
        src.Quantity -= n;
        if (src.Quantity == 0) w.Set(r.SrcContainer, r.SrcSlot, null);
        return null;
    }

    // ------------------------------------------------------------------------------------------------ server-side changes
    /// <summary>
    /// Add an item (loot, reward, test grant). Gil (item 1) changes the gil value; crystals (items 2..19) go to container 2001 slot id-2 (REFERENCE
    /// ClientStructs layout). Everything else merges into existing same-item stacks of the bags (or its armoury container for equipment), then takes
    /// first free slots. implementation_choice: equipment goes to its armoury container first, then the bags (the retail Armoury Chest behaviour as
    /// remembered, not read). All or nothing: when it does not fit, nothing changes ("bag-full").
    /// </summary>
    public InventoryResult Add(ClientInventory inv, int itemId, int quantity, bool hq = false)
    {
        var result = Run(inv, [], w =>
        {
            if (quantity <= 0) return "bad-quantity";
            if (Items.Find(itemId) is not { } row) return "unknown-item";
            if (hq && !row.CanHq && row.IsEquipment) hq = false;   // E24 gear audit (a)3: an item that cannot be HQ (TC Item.CanBeHq) is stored NQ
            if (itemId == 1)
            {
                if (w.Gil + quantity > InvContainers.MaxGil) return "gil-cap";
                w.Gil += quantity; return null;
            }
            if (row.Unique && w.Count(itemId) > 0) return "unique-already-owned";
            if (itemId is >= 2 and <= 19)
            {
                var cur = w.Get(InvContainers.Crystals, itemId - 2);
                if ((cur?.Quantity ?? 0) + quantity > row.Stack) return "stack-full";
                if (cur is null) w.Set(InvContainers.Crystals, itemId - 2, new ItemStack { ItemId = itemId, Quantity = quantity });
                else cur.Quantity += quantity;
                return null;
            }
            var order = new List<int>();
            if (row.Slots.Count > 0) order.Add(InvContainers.ArmouryForSlot(row.Slots[0]));
            order.AddRange(InvContainers.Bags);
            var left = quantity;
            foreach (var c in order)
                for (var s = 0; s < InvContainers.Capacity(c) && left > 0; s++)
                    if (w.Get(c, s) is { } st && st.ItemId == itemId && st.Hq == hq && st.Quantity < row.Stack)
                    { var n = Math.Min(left, row.Stack - st.Quantity); st.Quantity += n; left -= n; }
            foreach (var c in order)
                for (var s = 0; s < InvContainers.Capacity(c) && left > 0; s++)
                    if (w.Get(c, s) is null)
                    { var n = Math.Min(left, row.Stack); w.Set(c, s, new ItemStack { ItemId = itemId, Quantity = n, Hq = hq }); left -= n; }
            return left > 0 ? "bag-full" : null;
        });
        // every slot of an add is "primary" for the front's purposes (the client did not change anything locally): re-flag
        return result with { Changed = result.Changed.Select(c => c with { Primary = true }).ToList() };
    }

    /// <summary>Spend or gain gil (delta may be negative). Never below 0.</summary>
    public InventoryResult ChangeGil(ClientInventory inv, long delta) =>
        Run(inv, [], w =>
        {
            var next = w.Gil + delta;
            if (next < 0) return "not-enough-gil";
            if (next > InvContainers.MaxGil) return "gil-cap";
            w.Gil = next; return null;
        });
}
