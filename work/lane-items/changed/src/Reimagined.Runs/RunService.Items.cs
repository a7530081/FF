namespace Reimagined.Runs;

/// <summary>An equipped item with the raw Item.ModelMain / ModelSub (u64 as decimal text) so the protocol front needs no item table.</summary>
public sealed record EquippedModel(int Slot, int ItemId, string MainModel, string SubModel, bool Hq);

/// <summary>What one inventory call did: the result, the equipped models after it, the current job and level, and any loot lines.</summary>
public sealed record InventoryOutcome(InventoryResult Result, List<EquippedModel> Equipped, string Job, int Level, long Gil,
    List<LootDrop>? Loot = null, List<string>? Notes = null);

/// <summary>The whole inventory for the login batches: every occupied slot (gil included as container 2000 slot 0), item level, equipped models.</summary>
public sealed record InventorySnapshot(List<SlotChange> Slots, long Gil, int ItemLevel, List<EquippedModel> Equipped, string Job, int Level, List<string> Notes);

/// <summary>
/// TC container/slot inventory of the original-client route (docs/original-client-inventory-packets.md). New file: the persistence is
/// Career.ClientInventory, gil stays Career.Gil, and the rules equipment (Career.Equipment/OwnedEquipment) is kept in step for the items the rules know.
/// </summary>
public sealed partial class RunService
{
    private ItemCatalog? items;
    private StarterData? starters;
    private LootTable? lootTable;
    private bool starterTestKit;
    private bool mirrorRules = true;

    /// <summary>Attach the item data (host start-up). testKit = implementation_choice test aid: new inventories also get the level-1 recommended pieces in the armoury.</summary>
    public void AttachItems(ItemCatalog itemCatalog, StarterData starterData, LootTable? loot = null, bool testKit = false, bool mirrorToRules = true)
    {
        items = itemCatalog; starters = starterData; lootTable = loot; starterTestKit = testKit; mirrorRules = mirrorToRules;
    }

    private InventoryRules ItemRules() => new(items ?? throw Error("items-unavailable"));

    /// <summary>The career's inventory (created on first use: starter gear, or a migration of the rules' own equipment/owned/inventory records).</summary>
    private ClientInventory InventoryOf(Career career, InventoryRules rules, List<string> notes)
    {
        if (career.ClientInventory is null)
        {
            var inv = new ClientInventory { Gil = career.Gil };
            var abbr = career.OriginalClass;
            notes.AddRange(StarterGear.Seed(inv, rules, starters ?? throw Error("items-unavailable"), abbr, career.Appearance.RaceId, career.Appearance.Gender, starterTestKit));
            // existing careers: what the rules already record wins over the generic starter gear
            var natives = catalog.NativeItems;
            foreach (var (slotName, key) in career.Equipment)
            {
                if (LegacyItemIds.ToTcId(key, natives) is not { } tc || rules.Items.Find(tc) is not { Slots.Count: > 0 } row ||
                    !rules.Items.UsableBy(row, career.SelectedJobId) && !rules.Items.UsableBy(row, abbr)) { notes.Add($"migration: equipment {slotName}={key} has no usable TC item"); continue; }
                var slot = slotName == "ring" ? 11 : row.Slots[0];
                inv.Set(InvContainers.Equipped, slot, new ItemStack { ItemId = tc });
            }
            foreach (var key in career.OwnedEquipment)
                if (LegacyItemIds.ToTcId(key, natives) is { } tc && rules.Items.Find(tc) is { Slots.Count: > 0 } && inv.Count(tc) == 0)
                    rules.Add(inv, tc, 1);
            foreach (var (key, count) in career.Inventory)
            {
                if (LegacyItemIds.ToTcId(key, natives) is { } tc && count > 0 && rules.Items.Find(tc) is not null && rules.Add(inv, tc, count).Accepted) continue;
                notes.Add($"migration: inventory {key} x{count} not mapped to a TC item");
            }
            career.ClientInventory = inv;
            MirrorToRules(career, inv, removeMissing: false);   // a new inventory only adds what the rules did not record yet
        }
        career.ClientInventory.Gil = career.Gil;
        return career.ClientInventory;
    }

    /// <summary>Keep Career.Equipment/OwnedEquipment/PreferredWeapons in step with the equipped container for the items the rules know (NativeItem.SourceItemId or a legacy key).</summary>
    private void MirrorToRules(Career career, ClientInventory inv, bool removeMissing = true)
    {
        if (!mirrorRules) return;
        for (var slot = 0; slot < 12; slot++)
        {
            var name = LegacyItemIds.RulesSlot[slot];
            if (inv.Get(InvContainers.Equipped, slot) is not { } st) { if (removeMissing) career.Equipment.Remove(name); continue; }
            var key = LegacyItemIds.ToRulesId(st.ItemId, catalog.NativeItems, career.OwnedEquipment);
            if (key is null)
            {
                if (!(career.Equipment.TryGetValue(name, out var cur) && LegacyItemIds.ToTcId(cur, catalog.NativeItems) == st.ItemId)) if (removeMissing) career.Equipment.Remove(name);
                continue;
            }
            career.OwnedEquipment.Add(key);
            career.Equipment[name] = key;
            if (slot == 0) career.PreferredWeapons[catalog.ProgressionTrack(career.SelectedJobId)] = key;
        }
    }

    private List<EquippedModel> EquippedModels(ClientInventory inv, InventoryRules rules) =>
        inv.Containers.GetValueOrDefault(InvContainers.Equipped)?.Select(e => (Slot: e.Key, Stack: e.Value, Row: rules.Items.Find(e.Value.ItemId)))
            .Where(x => x.Row is not null).Select(x => new EquippedModel(x.Slot, x.Stack.ItemId, x.Row!.MainModel.ToString(), x.Row.SubModel.ToString(), x.Stack.Hq)).ToList() ?? [];

    private InventoryOutcome Outcome(Career career, ClientInventory inv, InventoryRules rules, InventoryResult result, List<string> notes, List<LootDrop>? loot = null)
    {
        if (result.Accepted)
        {
            career.Gil = inv.Gil;
            if (result.EquippedChanged) MirrorToRules(career, inv);
        }
        return new InventoryOutcome(result, EquippedModels(inv, rules), career.SelectedJobId, Level(career, career.SelectedJobId), career.Gil, loot, notes);
    }

    /// <summary>Create the inventory when missing and return all of it (login batches). Persisted: the first call seeds the starter gear.</summary>
    public InventorySnapshot GetInventorySnapshot(Operation operation) => store.Mutate(operation,
        new { kind = "inventory-snapshot", operation.CharacterId }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            var slots = inv.Flatten().OrderBy(k => k.Key.Item1).ThenBy(k => k.Key.Item2)
                .Select(k => new SlotChange(k.Key.Item1, k.Key.Item2, k.Value.ItemId, k.Value.Quantity, k.Value.Hq, k.Value.Condition, false)).ToList();
            return new InventorySnapshot(slots, career.Gil, rules.ItemLevel(inv), EquippedModels(inv, rules), career.SelectedJobId, Level(career, career.SelectedJobId), notes);
        });

    /// <summary>A client InventoryModify (move, exchange, split, merge, discard). Refusals are results, never exceptions.</summary>
    public InventoryOutcome InventoryOperate(Operation operation, InventoryRequest request) => store.Mutate(operation,
        new { kind = "inventory-op", operation.CharacterId, request }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            var touchesGear = request.SrcContainer == InvContainers.Equipped || request.DstContainer == InvContainers.Equipped;
            if (touchesGear && career.ActiveRunId is not null && !InFieldRun(state, career))
                return Outcome(career, inv, rules, rules.Refuse(inv, "career-change-during-run", (request.SrcContainer, request.SrcSlot), (request.DstContainer, request.DstSlot)), notes);
            var ctx = new EquipContext(career.SelectedJobId, Level(career, career.SelectedJobId));
            return Outcome(career, inv, rules, rules.Apply(inv, request, ctx), notes);
        });

    /// <summary>Server grant: loot, a reward, a test aid. Gil is item 1.</summary>
    public InventoryOutcome GrantItem(Operation operation, int itemId, int quantity, bool hq = false) => store.Mutate(operation,
        new { kind = "inventory-grant", operation.CharacterId, itemId, quantity, hq }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            return Outcome(career, inv, rules, rules.Add(inv, itemId, quantity, hq), notes);
        });

    public InventoryOutcome ChangeGil(Operation operation, long delta) => store.Mutate(operation,
        new { kind = "inventory-gil", operation.CharacterId, delta }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            return Outcome(career, inv, rules, rules.ChangeGil(inv, delta), notes);
        });

    /// <summary>
    /// Monster loot into the bag from the loot.json BNpcName relations (IC-DROP-1 chances, implementation_choice). Nothing when the BNpcName has no
    /// relation. killKey makes the roll stable and the operation idempotent. A drop that does not fit is skipped and reported in Notes.
    /// </summary>
    public InventoryOutcome GrantEnemyLoot(Operation operation, int bnpcNameId, string killKey) => store.Mutate(operation,
        new { kind = "inventory-loot", operation.CharacterId, bnpcNameId, killKey }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            var drops = lootTable?.Roll(bnpcNameId, LootTable.StableSeed("loot/" + operation.CharacterId + "/" + killKey)) ?? [];
            var got = new List<LootDrop>();
            var merged = new Dictionary<(int, int), SlotChange>();
            foreach (var d in drops)
            {
                var r = rules.Add(inv, d.ItemId, d.Quantity);
                if (!r.Accepted) { notes.Add($"loot {d.ItemId} x{d.Quantity} skipped: {r.Reason}"); continue; }
                got.Add(d);
                foreach (var c in r.Changed) merged[(c.Container, c.Slot)] = c;
            }
            var result = new InventoryResult(true, null, merged.Values.OrderBy(c => c.Container).ThenBy(c => c.Slot).ToList(), [], false, rules.ItemLevel(inv));
            return Outcome(career, inv, rules, result, notes, got);
        });
}
