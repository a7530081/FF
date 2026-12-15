// Engineering checks for the TC inventory model (ClientInventory.cs, StarterGear.cs, RunService.Items.cs).
// They read the project's data files (read-only) and write saves only under a directory named lane-items/.../tmp (or the
// directory in REIMAGINED_ITEMS_TMP). Nothing here was run in the original client.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_ITEMS_TMP") ?? Path.Combine(FindUpDir("lane-items"), "build/tmp");
if (!tmpRoot.Replace('\\', '/').Contains("lane-items/")) { Console.WriteLine("refusing to write outside lane-items: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var rules = new InventoryRules(cat);
var starters = StarterData.Load(project);
var loot = LootTable.Load(Path.Combine(project, "data/original-client/items/loot.json"), cat);
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }
string Dump(ClientInventory i) => string.Join(";", i.All().Select(x => $"{x.Container}/{x.Slot}={x.Stack.ItemId}x{x.Stack.Quantity}{(x.Stack.Hq ? "hq" : "")}")) + "|gil" + i.Gil;
ItemStack S(int id, int q = 1, bool hq = false) => new() { ItemId = id, Quantity = q, Hq = hq };
InventoryRequest Req(string op, int sc, int ss, int dc, int ds, int sq = 0, int dq = 0) => new(op, sc, ss, sq, 0, dc, ds, dq, 0);
InventoryResult Refused(ClientInventory inv, InventoryRequest r, EquipContext? ctx, string reason)
{
    var before = Dump(inv);
    var res = rules.Apply(inv, r, ctx);
    True(!res.Accepted, "refused " + reason);
    Eq(reason, res.Reason, "reason");
    Eq(before, Dump(inv), "state unchanged after refusal");
    True(res.Changed.Count == 0 && res.Truth.All(t => t.Primary), "truth only");
    return res;
}
var thm1 = new EquipContext("THM", 1);

// ------------------------------------------------------------------------------------------------------ catalog
Check("catalog_rows_and_real_starter_weapons", () =>
{
    Eq(32337, cat.Rows.Count, "rows");
    foreach (var (abbr, id, name) in new[] { ("THM", 2055, "風化咒杖"), ("CNJ", 1995, "風化牧杖"), ("MRD", 1749, "風化戰斧"), ("GLA", 1601, "風化短劍") })
    { Eq(id, cat.StartingWeapons[abbr], abbr + " starting weapon"); Eq(name, cat.Find(id)!.Name, "name " + id); True(cat.UsableBy(cat.Find(id)!, abbr), abbr); }
    Eq(0, cat.StartingWeapons["ROG"], "ROG has no sheet starter weapon");
});
Check("two_hand_flags_from_sheet", () =>
{
    True(cat.Find(1995)!.TwoHanded && cat.Find(1749)!.TwoHanded, "CNJ and MRD starter weapons are two-handed");
    True(!cat.Find(2055)!.TwoHanded, "THM staff one-handed");
    Eq(4, cat.Find(6107)!.Blocked.Count, "body 6107 blocks 4 slots");
});

// ------------------------------------------------------------------------------------------------------ add
Check("add_plain_item_takes_first_free_bag_slot", () =>
{
    var inv = new ClientInventory();
    var r = rules.Add(inv, 5594, 5);
    True(r.Accepted && r.Changed.Count == 1, "accepted"); Eq(0, r.Changed[0].Container); Eq(0, r.Changed[0].Slot); Eq(5, r.Changed[0].Quantity);
});
Check("add_merges_into_existing_stack_then_overflows", () =>
{
    var inv = new ClientInventory();
    rules.Add(inv, 5594, 500); var r = rules.Add(inv, 5594, 600);
    Eq(999, inv.Get(0, 0)!.Quantity); Eq(101, inv.Get(0, 1)!.Quantity); Eq(2, r.Changed.Count);
});
Check("add_large_quantity_spreads_over_slots", () =>
{
    var inv = new ClientInventory(); rules.Add(inv, 5594, 3000);
    Eq(4, inv.All().Count()); Eq(3000, inv.Count(5594)); Eq(3, inv.Get(0, 3)!.Quantity);
});
Check("add_equipment_goes_to_its_armoury_container", () =>
{
    var inv = new ClientInventory();
    rules.Add(inv, 2055, 1); rules.Add(inv, 15133, 1); rules.Add(inv, 14838, 1);
    Eq(2055, inv.Get(3500, 0)!.ItemId); Eq(15133, inv.Get(3300, 0)!.ItemId); Eq(14838, inv.Get(3201, 0)!.ItemId);
});
Check("add_hq_stacks_do_not_merge_with_nq", () =>
{
    var inv = new ClientInventory(); rules.Add(inv, 5594, 1); rules.Add(inv, 5594, 1, hq: true);
    Eq(2, inv.All().Count()); True(inv.Get(0, 1)!.Hq, "hq separate");
});
Check("add_crystals_use_container_2001_slot_id_minus_2", () =>
{
    var inv = new ClientInventory();
    rules.Add(inv, 2, 10); rules.Add(inv, 19, 5); rules.Add(inv, 2, 5);
    Eq(15, inv.Get(2001, 0)!.Quantity); Eq(5, inv.Get(2001, 17)!.Quantity);
    var before = Dump(inv); var r = rules.Add(inv, 2, 9990);
    True(!r.Accepted && r.Reason == "stack-full", "crystal cap"); Eq(before, Dump(inv));
});
Check("add_gil_changes_gil_slot_and_respects_cap", () =>
{
    var inv = new ClientInventory(); var r = rules.Add(inv, 1, 250);
    Eq(250L, inv.Gil); Eq(2000, r.Changed.Single().Container); Eq(1, r.Changed.Single().ItemId); Eq(250, r.Changed.Single().Quantity);
    var r2 = rules.Add(inv, 1, 999_999_999);
    Eq("gil-cap", r2.Reason); Eq(250L, inv.Gil);
});
Check("change_gil_down_and_refuse_below_zero", () =>
{
    var inv = new ClientInventory { Gil = 100 };
    True(rules.ChangeGil(inv, -40).Accepted, "spend"); Eq(60L, inv.Gil);
    var r = rules.ChangeGil(inv, -61); Eq("not-enough-gil", r.Reason); Eq(60L, inv.Gil);
});
Check("add_refuses_when_bags_full_and_changes_nothing", () =>
{
    var inv = new ClientInventory();
    for (var b = 0; b < 4; b++) for (var s = 0; s < 35; s++) inv.Set(b, s, S(5594, 999));
    var before = Dump(inv);
    var r = rules.Add(inv, 5594, 1); Eq("bag-full", r.Reason); Eq(before, Dump(inv));
    Eq("unknown-item", rules.Add(inv, 9_999_999, 1).Reason);
});
Check("add_refuses_bad_quantity_and_unique_duplicates", () =>
{
    var inv = new ClientInventory();
    Eq("bad-quantity", rules.Add(inv, 5594, 0).Reason);
    True(rules.Add(inv, 4548, 1).Accepted, "first soul crystal"); Eq(4548, inv.Get(3400, 0)!.ItemId);
    Eq("unique-already-owned", rules.Add(inv, 4548, 1).Reason);
});

// ------------------------------------------------------------------------------------------------------ move / swap
Check("move_to_empty_bag_slot", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 7));
    var r = rules.Apply(inv, Req("move", 0, 0, 1, 4), null);
    True(r.Accepted, "ok"); Eq(2, r.Changed.Count); True(r.Changed.All(c => c.Primary), "both primary");
    True(inv.Get(0, 0) is null && inv.Get(1, 4)!.Quantity == 7, "moved");
});
Check("move_to_occupied_slot_is_refused_with_server_truth", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 7)); inv.Set(0, 1, S(5594, 3));
    var r = Refused(inv, Req("move", 0, 0, 0, 1), null, "destination-occupied");
    Eq(2, r.Truth.Count); Eq(7, r.Truth.Single(t => t.Slot == 0).Quantity); Eq(3, r.Truth.Single(t => t.Slot == 1).Quantity);
});
Check("exchange_swaps_two_bag_slots", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 7)); inv.Set(2, 9, S(5595, 40));
    True(rules.Apply(inv, Req("exchange", 0, 0, 2, 9), null).Accepted, "ok");
    Eq(5595, inv.Get(0, 0)!.ItemId); Eq(5594, inv.Get(2, 9)!.ItemId);
});
// E14 owner bug "放到倒數兩排的裝備會出現問題": every slot index of every container. Sizes MEASURED in the client's container init 0x8270e0.
Check("e14_container_sizes_are_the_client_sizes", () =>
{
    foreach (var b in InvContainers.Bags) Eq(35, InvContainers.Capacity(b));
    foreach (var a in new[] { 3200, 3201, 3202, 3203, 3204, 3205, 3206, 3207, 3208, 3209 }) Eq(35, InvContainers.Capacity(a));
    Eq(50, InvContainers.Capacity(3500)); Eq(50, InvContainers.Capacity(3300)); Eq(25, InvContainers.Capacity(3400)); Eq(14, InvContainers.Capacity(1000));
});
Check("e14_unequip_into_every_slot_of_every_bag_and_armoury_container_and_refuse_past_the_end", () =>
{
    var tested = 0;
    for (var eq = 0; eq < InvContainers.EquippedSlots; eq++)
    {
        var arm = InvContainers.ArmouryForSlot(eq);
        var item = cat.Rows.Values.Where(r => r.Slots.Contains(eq) && (eq != 12 || r.Slots.Contains(11)) && !r.TwoHanded).Select(r => r.Id).FirstOrDefault();
        if (item == 0 || arm == 3204) continue;   // no catalog row for the slot (waist is gone from the game)
        foreach (var dest in InvContainers.Bags.Append(arm))
        {
            var cap = InvContainers.Capacity(dest);
            for (var s = 0; s < cap; s++)
            {
                var inv = new ClientInventory(); inv.Set(1000, eq, S(item));
                var r = rules.Apply(inv, Req("move", 1000, eq, dest, s), null);
                True(r.Accepted, $"unequip slot {eq} item {item} -> {dest}/{s}: {r.Reason}");
                Eq(item, inv.Get(dest, s)!.ItemId);
                tested++;
            }
            var past = new ClientInventory(); past.Set(1000, eq, S(item));
            Refused(past, Req("move", 1000, eq, dest, cap), null, "slot-out-of-range");
        }
    }
    True(tested > 13 * 35 * 4, "slots tested " + tested);
});
Check("e14_every_refusal_carries_the_truth_of_both_client_slots", () =>
{
    // destination-occupied, container-rejects-item, source-empty, stale-source, same-slot: the front resends both slots (835) so an optimistic
    // client move is undone (owner bug: ghost copy after a refused move into the last rows)
    var cases = new (InventoryRequest req, string why)[] {
        (Req("move", 0, 0, 0, 34), "destination-occupied"), (Req("move", 3500, 0, 3202, 34), "container-rejects-item"),
        (Req("move", 0, 5, 3205, 33), "source-empty"), (Req("move", 0, 0, 0, 0), "same-slot") };
    foreach (var (req, why) in cases)
    {
        var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 7)); inv.Set(0, 34, S(5594, 3)); inv.Set(3500, 0, S(2055));
        var r = rules.Apply(inv, req, null);
        True(!r.Accepted, why); Eq(why, r.Reason);
        var keys = r.Truth.Select(t => (t.Container, t.Slot)).ToHashSet();
        True(keys.Contains((req.SrcContainer, req.SrcSlot)) && keys.Contains((req.DstContainer, req.DstSlot)), $"{why}: truth {string.Join(",", keys)}");
    }
});
Check("armoury_slot_to_empty_slot_in_same_container_and_wrong_container_refused", () =>
{
    var inv = new ClientInventory(); inv.Set(3500, 0, S(2055)); inv.Set(3202, 0, S(2994));
    True(rules.Apply(inv, Req("move", 3500, 0, 3500, 5), null).Accepted, "same armoury");
    Refused(inv, Req("move", 3500, 5, 3202, 3), null, "container-rejects-item");
    Refused(inv, Req("move", 3202, 0, 3500, 0), null, "container-rejects-item");
});
Check("equipment_may_go_to_a_bag_and_back_but_crystals_not_into_bags", () =>
{
    var inv = new ClientInventory(); inv.Set(3500, 0, S(2055)); inv.Set(2001, 0, S(2, 5));
    True(rules.Apply(inv, Req("move", 3500, 0, 1, 0), null).Accepted, "to bag");
    True(rules.Apply(inv, Req("move", 1, 0, 3500, 2), null).Accepted, "back");
    Refused(inv, Req("move", 2001, 0, 0, 0), null, "container-not-movable");
});
Check("exchange_refuses_when_swapped_item_does_not_fit_source_container", () =>
{
    var inv = new ClientInventory(); inv.Set(3500, 0, S(2055)); inv.Set(0, 0, S(5594, 7));
    Refused(inv, Req("exchange", 3500, 0, 0, 0), null, "container-rejects-swapped-item");
});
Check("refuses_empty_source_stale_source_out_of_range_same_slot_and_bad_container", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 7));
    Refused(inv, Req("move", 0, 5, 0, 6), null, "source-empty");
    Refused(inv, new InventoryRequest("move", 0, 0, 7, 3, 0, 6, 0, 0), null, "stale-source");
    Refused(inv, Req("move", 0, 0, 0, 35), null, "slot-out-of-range");
    Refused(inv, Req("move", 0, 0, 0, 0), null, "same-slot");
    Refused(inv, Req("move", 0, 0, 9999, 0), null, "container-not-movable");
    Refused(inv, Req("move", 0, 0, 2000, 0), null, "container-not-movable");
    Refused(inv, Req("bogus", 0, 0, 0, 3), null, "unknown-operation");
    Refused(inv, Req("move", 0, 0, 3201, 0), null, "container-rejects-item");
});
Check("stale_destination_is_refused_on_exchange", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 7)); inv.Set(0, 1, S(3, 2));
    Refused(inv, new InventoryRequest("exchange", 0, 0, 0, 0, 0, 1, 0, 5595), null, "stale-destination");
});

// ------------------------------------------------------------------------------------------------------ split / merge / discard
Check("split_moves_part_of_a_stack_to_an_empty_slot", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 10));
    var r = rules.Apply(inv, Req("split", 0, 0, 1, 2, dq: 4), null);
    True(r.Accepted, "ok"); Eq(6, inv.Get(0, 0)!.Quantity); Eq(4, inv.Get(1, 2)!.Quantity); Eq(2, r.Changed.Count);
});
Check("split_refusals", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 10)); inv.Set(0, 1, S(5594, 2)); inv.Set(3500, 0, S(2055));
    Refused(inv, Req("split", 0, 0, 1, 2, dq: 10), null, "bad-split-quantity");
    Refused(inv, Req("split", 0, 0, 1, 2, dq: 0), null, "bad-split-quantity");
    Refused(inv, Req("split", 0, 0, 0, 1, dq: 3), null, "destination-occupied");
    Refused(inv, Req("split", 0, 0, 3500, 1, dq: 3), null, "container-rejects-item");
    Refused(inv, Req("split", 3500, 0, 3500, 1, dq: 1), null, "bad-split-quantity");
});
Check("merge_full_partial_and_refusals", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 10)); inv.Set(0, 1, S(5594, 5)); inv.Set(0, 2, S(5594, 995)); inv.Set(0, 3, S(3, 1)); inv.Set(0, 4, S(5594, 1, hq: true));
    True(rules.Apply(inv, Req("merge", 0, 0, 0, 1), null).Accepted, "full merge"); Eq(15, inv.Get(0, 1)!.Quantity); True(inv.Get(0, 0) is null, "source gone");
    True(rules.Apply(inv, Req("merge", 0, 1, 0, 2), null).Accepted, "partial merge"); Eq(999, inv.Get(0, 2)!.Quantity); Eq(11, inv.Get(0, 1)!.Quantity);
    Refused(inv, Req("merge", 0, 1, 0, 2), null, "stack-full");
    Refused(inv, Req("merge", 0, 1, 0, 3), null, "items-differ");
    Refused(inv, Req("merge", 0, 1, 0, 4), null, "items-differ");
    Refused(inv, Req("merge", 0, 1, 0, 9), null, "destination-empty");
});
Check("discard_removes_and_refuses_equipped_indisposable_and_empty", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 10)); inv.Set(3400, 0, S(4548)); inv.Set(1000, 0, S(2055));
    var r = rules.Apply(inv, new InventoryRequest("discard", 0, 0), null);
    True(r.Accepted && inv.Get(0, 0) is null, "discarded"); Eq(1, r.Changed.Count);
    Refused(inv, new InventoryRequest("discard", 1000, 0), null, "cannot-discard-equipped");
    Refused(inv, new InventoryRequest("discard", 3400, 0), null, "item-indisposable");
    Refused(inv, new InventoryRequest("discard", 0, 4), null, "source-empty");
});

// ------------------------------------------------------------------------------------------------------ equip
Check("equip_from_armoury_into_empty_slot_reports_equipped_change", () =>
{
    var inv = new ClientInventory(); inv.Set(3500, 4, S(2055));
    var r = rules.Apply(inv, Req("exchange", 3500, 4, 1000, 0), thm1);
    True(r.Accepted && r.EquippedChanged, "ok"); Eq(2055, inv.Get(1000, 0)!.ItemId); True(inv.Get(3500, 4) is null, "armoury emptied");
    Eq(2055, r.Changed.Single(c => c.Container == 1000).ItemId);
});
Check("equip_by_move_to_equipped_slot_also_works", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 3, S(2055));
    True(rules.Apply(inv, Req("move", 0, 3, 1000, 0), thm1).Accepted, "bag to equipped");
});
Check("equip_replaced_item_returns_to_the_vacated_slot", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 0, S(2055)); inv.Set(3500, 7, S(2056));
    var r = rules.Apply(inv, Req("exchange", 3500, 7, 1000, 0), new EquipContext("THM", 5));
    True(r.Accepted, "ok"); Eq(2056, inv.Get(1000, 0)!.ItemId); Eq(2055, inv.Get(3500, 7)!.ItemId);
});
Check("equip_level_job_and_slot_refusals", () =>
{
    var inv = new ClientInventory(); inv.Set(3500, 0, S(2056)); inv.Set(3500, 1, S(1601)); inv.Set(3300, 0, S(15133)); inv.Set(3400, 0, S(4548));
    Refused(inv, Req("exchange", 3500, 0, 1000, 0), thm1, "level-too-low");
    Refused(inv, Req("exchange", 3500, 1, 1000, 0), new EquipContext("THM", 50), "job-mismatch");
    Refused(inv, Req("exchange", 3300, 0, 1000, 2), thm1, "wrong-equip-slot");
    Refused(inv, Req("exchange", 3500, 0, 1000, 0), null, "no-equip-context");
    Refused(inv, Req("exchange", 3400, 0, 1000, 13), new EquipContext("THM", 29), "level-too-low");
    Refused(inv, Req("exchange", 3400, 0, 1000, 13), new EquipContext("GLA", 50), "job-mismatch");
    True(rules.Apply(inv, Req("exchange", 3400, 0, 1000, 13), new EquipContext("BLM", 30)).Accepted, "BLM Lv30 soul crystal");
});
Check("a_weapon_of_another_class_is_never_an_equip_effect", () =>
{
    var inv = new ClientInventory(); inv.Set(3500, 0, S(1995));
    Refused(inv, Req("exchange", 3500, 0, 1000, 0), thm1, "job-mismatch");
});
Check("rings_go_to_either_ring_slot_and_nowhere_else", () =>
{
    var inv = new ClientInventory(); inv.Set(3300, 0, S(15133)); inv.Set(3300, 1, S(22356));
    True(rules.Apply(inv, Req("exchange", 3300, 0, 1000, 11), thm1).Accepted, "right");
    True(rules.Apply(inv, Req("exchange", 3300, 1, 1000, 12), thm1).Accepted, "left");
    Eq(15133, inv.Get(1000, 11)!.ItemId); Eq(22356, inv.Get(1000, 12)!.ItemId);
});
Check("two_hand_weapon_moves_the_off_hand_to_its_armoury", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 1, S(2219)); inv.Set(3500, 0, S(17174));
    var r = rules.Apply(inv, Req("exchange", 3500, 0, 1000, 0), new EquipContext("THM", 50));
    True(r.Accepted, "ok " + r.Reason); Eq(17174, inv.Get(1000, 0)!.ItemId); True(inv.Get(1000, 1) is null, "off hand emptied");
    Eq(2219, inv.Get(3200, 0)!.ItemId); True(r.Changed.Any(c => c.Container == 3200 && !c.Primary), "side effect listed as non-primary");
});
Check("off_hand_under_a_two_hander_is_refused", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 0, S(17174)); inv.Set(3201, 0, S(2219));
    Refused(inv, Req("exchange", 3201, 0, 1000, 1), new EquipContext("THM", 50), "slot-blocked-by-equipped");
});
Check("body_that_blocks_slots_displaces_head_and_feet", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 2, S(366)); inv.Set(3202, 0, S(6107));
    var r = rules.Apply(inv, Req("exchange", 3202, 0, 1000, 3), thm1);
    True(r.Accepted, "ok " + r.Reason); Eq(6107, inv.Get(1000, 3)!.ItemId); True(inv.Get(1000, 2) is null, "head displaced"); Eq(366, inv.Get(3201, 0)!.ItemId);
    var inv2 = new ClientInventory(); inv2.Set(1000, 3, S(6107)); inv2.Set(3201, 0, S(366));
    Refused(inv2, Req("exchange", 3201, 0, 1000, 2), thm1, "slot-blocked-by-equipped");
});
Check("displaced_items_with_no_room_refuse_the_whole_equip", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 1, S(2219)); inv.Set(3500, 0, S(17174));
    for (var s = 0; s < InvContainers.Capacity(3200); s++) inv.Set(3200, s, S(2219));   // E14: fill the whole armoury (35, MEASURED), was 25
    for (var b = 0; b < 4; b++) for (var s = 0; s < 35; s++) inv.Set(b, s, S(5594, 999));
    Refused(inv, Req("exchange", 3500, 0, 1000, 0), new EquipContext("THM", 50), "no-room-for-displaced");
});
Check("unequip_to_empty_armoury_slot_bag_and_wrong_container", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 0, S(2055)); inv.Set(1000, 3, S(2994));
    True(rules.Apply(inv, Req("move", 1000, 0, 3500, 2), thm1).Accepted, "armoury"); Eq(2055, inv.Get(3500, 2)!.ItemId);
    Refused(inv, Req("move", 1000, 3, 3500, 3), thm1, "container-rejects-item");
    True(rules.Apply(inv, Req("move", 1000, 3, 2, 8), thm1).Accepted, "bag"); True(inv.Get(1000, 3) is null, "slot empty");
    Refused(inv, Req("move", 1000, 0, 3500, 2), thm1, "source-empty");
});
Check("exchange_equipped_with_occupied_armoury_slot_swaps_gear", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 0, S(2055)); inv.Set(3500, 3, S(2056));
    True(rules.Apply(inv, Req("exchange", 1000, 0, 3500, 3), new EquipContext("THM", 5)).Accepted, "swap");
    Eq(2056, inv.Get(1000, 0)!.ItemId); Eq(2055, inv.Get(3500, 3)!.ItemId);
});
Check("equipped_to_equipped_is_refused", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 11, S(15133));
    Refused(inv, Req("exchange", 1000, 11, 1000, 12), thm1, "equipped-to-equipped");
});
Check("item_level_formula_two_hander_counts_twice", () =>
{
    var inv = new ClientInventory(); inv.Set(1000, 0, S(2056));
    Eq(cat.Find(2056)!.ItemLevel / 12, rules.ItemLevel(inv), "single");
    inv.Set(1000, 0, S(17174)); inv.Set(1000, 2, S(366));
    Eq((cat.Find(17174)!.ItemLevel * 2 + cat.Find(366)!.ItemLevel) / 12, rules.ItemLevel(inv), "2h x2");
    Eq(0, rules.ItemLevel(new ClientInventory()), "empty");
});
Check("json_round_trip_of_inventory_and_results", () =>
{
    var inv = new ClientInventory(); inv.Set(0, 0, S(5594, 10)); inv.Set(3500, 0, S(2055));
    var o = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, PropertyNameCaseInsensitive = true };
    var copy = JsonSerializer.Deserialize<ClientInventory>(JsonSerializer.Serialize(inv, o), o)!;
    Eq(Dump(inv), Dump(copy));
    var res = rules.Apply(inv, Req("move", 0, 0, 3500, 0), null);
    var back = JsonSerializer.Deserialize<InventoryResult>(JsonSerializer.Serialize(res, o), o)!;
    Eq(res.Reason, back.Reason); Eq(res.Truth.Count, back.Truth.Count);
});

// ------------------------------------------------------------------------------------------------------ starter gear
Check("starter_gear_thm_hyur_male_and_female", () =>
{
    foreach (var (gender, ids) in new[] { (0, new[] { 2983, 3520, 3296, 3750 }), (1, new[] { 2984, 3521, 3297, 3751 }) })
    {
        var inv = new ClientInventory(); var notes = StarterGear.Seed(inv, rules, starters, "THM", 1, gender, false);
        Eq(0, notes.Count, string.Join("|", notes)); Eq(2055, inv.Get(1000, 0)!.ItemId);
        Eq(ids[0], inv.Get(1000, 3)!.ItemId); Eq(ids[1], inv.Get(1000, 4)!.ItemId); Eq(ids[2], inv.Get(1000, 6)!.ItemId); Eq(ids[3], inv.Get(1000, 7)!.ItemId);
    }
});
Check("starter_weapon_for_every_creatable_class_is_the_real_tc_row", () =>
{
    var expect = new Dictionary<string, (int, string)> { ["GLA"] = (1601, "風化短劍"), ["PGL"] = (1680, "風化骨拳"), ["MRD"] = (1749, "風化戰斧"), ["LNC"] = (1819, "風化長槍"),
        ["ARC"] = (1889, "風化短弓"), ["CNJ"] = (1995, "風化牧杖"), ["THM"] = (2055, "風化咒杖"), ["ACN"] = (2142, "風化魔導書") };
    foreach (var (abbr, (id, name)) in expect)
    {
        var inv = new ClientInventory(); var notes = StarterGear.Seed(inv, rules, starters, abbr, 1, 0, false);
        Eq(0, notes.Count, abbr + " " + string.Join("|", notes)); Eq(id, inv.Get(1000, 0)!.ItemId, abbr); Eq(name, cat.Find(id)!.Name, abbr);
    }
    var rog = new ClientInventory(); var rn = StarterGear.Seed(rog, rules, starters, "ROG", 1, 0, false);
    True(rog.Get(1000, 0) is null && rn.Any(n => n.StartsWith("gap:")), "ROG gap recorded, nothing invented");
});
Check("starter_clothes_exist_and_are_wearable_for_all_8_races_both_genders", () =>
{
    for (var race = 1; race <= 8; race++) for (var g = 0; g < 2; g++)
    {
        Eq(4, starters.RaceClothes(race, g).Count, $"race {race} gender {g}");
        var inv = new ClientInventory(); var notes = StarterGear.Seed(inv, rules, starters, "THM", race, g, false);
        Eq(0, notes.Count, $"race {race}/{g}: " + string.Join("|", notes)); Eq(5, inv.Containers[1000].Count);
    }
});
Check("test_kit_pieces_land_in_the_armoury_and_each_can_be_equipped", () =>
{
    foreach (var abbr in new[] { "THM", "CNJ", "MRD" })
    {
        var probe = new ClientInventory(); var notes = StarterGear.Seed(probe, rules, starters, abbr, 1, 0, true);
        True(probe.All().Any(x => InvContainers.IsArmoury(x.Container)), abbr + " has kit pieces in the armoury");
        foreach (var (c, s, st) in probe.All().Where(x => InvContainers.IsArmoury(x.Container)).ToList())
        {
            var inv = new ClientInventory(); StarterGear.Seed(inv, rules, starters, abbr, 1, 0, true);
            var row = cat.Find(st.ItemId)!;
            var res = rules.Apply(inv, Req("exchange", c, s, 1000, row.Slots[0]), new EquipContext(abbr, 1));
            True(res.Accepted, $"{abbr} kit item {st.ItemId} {row.Name}: {res.Reason}");
        }
        Eq(0, notes.Count, abbr + " " + string.Join("|", notes));
    }
});
Check("legacy_ids_map_to_real_tc_rows", () =>
{
    Eq(1995, LegacyItemIds.ToTcId("starter.cnj.cane", []));
    Eq(1749, LegacyItemIds.ToTcId("starter.mrd.axe", []));
    Eq(2055, LegacyItemIds.ToTcId("starter.thm.staff", []));
    Eq(1601, LegacyItemIds.ToTcId("item.1601", []));
    Eq(3016, LegacyItemIds.ToTcId("item.3016.d48", []));
    True(LegacyItemIds.ToTcId("field.woven-vest", []) is null, "synthetic dungeon ids stay unmapped (no TC row)");
    foreach (var (k, id) in LegacyItemIds.Synthetic) True(cat.Find(id) is not null, k);
});

// ------------------------------------------------------------------------------------------------------ loot
Check("loot_table_matches_loot_json_and_never_invents", () =>
{
    Eq(982, loot.NameCount, "BNpcName ids with relations");
    True(loot.HasTable(2) && !loot.HasTable(999999), "tables");
    Eq(0, loot.Roll(999999, 1).Count, "no relation, no drop");
    using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/items/loot.json")));
    var missing = doc.RootElement.GetProperty("mobDropRelations").EnumerateArray().Count(r => cat.Find(r.GetProperty("item").GetInt32()) is null);
    Eq(0, missing, "every relation item has an items.json row");
});
Check("loot_roll_is_deterministic_bounded_and_only_from_the_relation", () =>
{
    var cand = loot.Candidates(2).ToHashSet(); True(cand.Count > 0, "candidates");
    var hits = 0;
    for (ulong seed = 1; seed <= 3000; seed++)
    {
        var a = loot.Roll(2, seed); var b = loot.Roll(2, seed);
        True(a.SequenceEqual(b), "deterministic"); True(a.Count <= 2, "<= 2 drops"); True(a.All(d => cand.Contains(d.ItemId) && d.Quantity == 1), "from relation");
        True(a.Count(d => cat.Find(d.ItemId)!.SlotCat != 0) <= 1, "<= 1 equipment"); if (a.Count > 0) hits++;
    }
    True(hits > 100 && hits < 3000, "some kills drop, not all: " + hits);
    True(LootTable.StableSeed("a") != LootTable.StableSeed("b"), "seed differs");
});

// ------------------------------------------------------------------------------------------------------ RunService persistence
SkillCatalog Catalog() => JobData.LoadManifest(Path.Combine(project, "data/jobs"));
string FreshSave(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return Path.Combine(d, "careers.json"); }
var seq = 0;
Operation Op() => new("op-" + ++seq, "owner", "character");
RunService NewService(string save, bool kit = false)
{
    var s = new RunService(Catalog(), save);
    s.AttachItems(cat, starters, loot, testKit: kit);
    return s;
}
Check("original_soul_arr_promotions_matching_tracks_and_single_reward", () =>
{
    var skills = Catalog();
    var promotions = skills.JobQuests.Where(q => q.Kind == "promotion" && q.RequiredMsqId == 66049 &&
        skills.Jobs.Any(j => j.Id == q.TargetJobId && j.BaseJobId == q.BaseJobId)).ToArray();
    Eq(10, promotions.Length);
    foreach (var group in promotions.GroupBy(q => q.BaseJobId))
    {
        var job = group.Key;
        var save = FreshSave("soul-matrix-" + job);
        using var service = new RunService(skills, save) { OriginalSoulCrystals = true };
        service.AttachItems(cat, starters, loot);
        // The fixture deliberately omits explicit prerequisites, so the service must enforce them.
        var quests = group.Select(p => new QuestDef(p.QuestId, p.Name, p.RequiredLevel, skills.Job(job).Name, 0,
            [], "all", p.Issuer.Id, p.Receiver.Id,
            [new(0, "accept", [p.Issuer.Id], []), new(1, "talk", [p.Receiver.Id], []),
             new(255, "report", [p.Receiver.Id], [])], new QuestRewardDef(0, 0, [new(p.SoulCrystalItemId, 1)], []))).ToList();
        service.AttachQuests(new QuestCatalog(quests, new Dictionary<int, HashSet<int>>()));
        service.CreateCharacter(Op(), job);
        service.GrantCareerExperience(Op(), job, Enumerable.Range(1, 29).Sum(RunService.CareerExperienceToNext) + 17);
        if (job == "ROG")
        {
            True(service.GrantItem(Op(), 7952, 1).Result.Accepted, "starter daggers");
            var blades = service.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == 7952);
            if (blades.Container != 1000)
                True(service.InventoryOperate(Op(), Req("exchange", blades.Container, blades.Slot, 1000, 0)).Result.Accepted, "equip daggers");
        }
        var first = group.First();
        Eq("promotion-requirements", service.QuestAccept(Op(), first.QuestId, first.Issuer.Id).Reason);
        service.QuestGrant(Op(), [first.RequiredClassQuestId]);
        Eq("promotion-requirements", service.QuestAccept(Op(), first.QuestId, first.Issuer.Id).Reason);
        service.QuestGrant(Op(), [66049]);
        foreach (var p in group)
        {
            Eq(job, skills.ProgressionTrack(p.TargetJobId));
            var accept = service.QuestAccept(Op(), p.QuestId, p.Issuer.Id);
            True(accept.Accepted, job + " accept " + accept.Reason);
            True(service.QuestTalk(Op(), p.QuestId, p.Receiver.Id).Accepted, job + " talk");
            var done = service.QuestComplete(Op(), p.QuestId, p.Receiver.Id, -1);
            True(done.Accepted, job + " report " + done.Reason);
            var at = service.GetInventorySnapshot(Op()).Slots.Single(x => x.ItemId == p.SoulCrystalItemId);
            Eq(1, at.Quantity);
            var equip = service.InventoryOperate(Op(), Req("exchange", at.Container, at.Slot, 1000, 13));
            True(equip.Result.Accepted, p.TargetJobId + " equip " + equip.Result.Reason);
            Eq(p.TargetJobId, equip.Job);
            Eq(30, equip.Level);
            var after = service.GetCharacter("owner", "character").Career;
            Eq(17L, after.Progress[job].Experience);
            True(!after.Progress.ContainsKey(p.TargetJobId), "no duplicate track");
            var remove = service.InventoryOperate(Op(), Req("move", 1000, 13, at.Container, at.Slot));
            True(remove.Result.Accepted, job + " remove " + remove.Result.Reason);
            Eq(job, remove.Job);
            Eq(30, remove.Level);
        }
    }
});
// Only the dialogue is synthetic. Real MNK metadata, TC item rules, quest settlement and save receipts.
// This deliberately omits the crystal from normal rewards: 66597 grants it via QuestRewardOther.
Check("original_soul_crystal_requires_promotion_and_matching_class", () =>
{
    foreach (var job in new[] { "PGL", "THM" })
    {
        using var service = NewService(FreshSave("soul-denied-" + job));
        service.OriginalSoulCrystals = true;
        service.AttachQuests(new QuestCatalog([], new Dictionary<int, HashSet<int>>()));
        service.CreateCharacter(Op(), job);
        service.GrantCareerExperience(Op(), job, Enumerable.Range(1, 29).Sum(RunService.CareerExperienceToNext));
        service.QuestGrant(Op(), job == "THM" ? new[] { 66103, 66049, 66597 } : new[] { 66103, 66049 });
        True(service.GrantItem(Op(), 4543, 1).Result.Accepted, "seed physical crystal");
        var before = service.GetInventorySnapshot(Op());
        Eq(30, before.Level);
        var at = before.Slots.Single(v => v.ItemId == 4543);
        var denied = service.InventoryOperate(Op(), Req("exchange", at.Container, at.Slot, 1000, 13));
        True(!denied.Result.Accepted, job == "THM" ? "wrong base job" : "missing promotion");
        Eq("soul-job-locked", denied.Result.Reason);
        var after = service.GetInventorySnapshot(Op());
        Eq(job, after.Job);
        True(before.Slots.SequenceEqual(after.Slots), "refusal must preserve inventory");
        True(!service.GetCharacter("owner", "character").Career.UnlockedJobs.Contains("MNK"), "no accidental unlock");
    }
});
Check("original_soul_crystal_66597_settlement_equip_reload_unequip_and_replay", () =>
{
    var save = FreshSave("soul-66597");
    var skills = Catalog();
    var source = skills.JobQuestIndex.Single(row => row.QuestId == 66597);
    Eq("MNK", source.JobId);
    Eq(4543, source.SoulCrystalItemId);
    True(source.SourcePreviousQuestIds.Order().SequenceEqual(new[] { 66049, 66103 }), "both prerequisites");
    var quest = new QuestDef(source.QuestId, source.Name, source.RequiredLevel, "格鬥士", 0,
        source.SourcePreviousQuestIds, "all", source.Issuer.Id, source.Receiver.Id,
        [new(0, "accept", [source.Issuer.Id], []), new(1, "talk", [source.Receiver.Id], []),
         new(255, "report", [source.Receiver.Id], [])], new QuestRewardDef(0, 0, [], []));
    RunService Open()
    {
        var service = new RunService(skills, save) { OriginalSoulCrystals = true };
        service.AttachItems(cat, starters, loot);
        service.AttachQuests(new QuestCatalog([quest], new Dictionary<int, HashSet<int>>()));
        return service;
    }
    SlotChange Crystal(RunService service, string job)
    {
        var snapshot = service.GetInventorySnapshot(Op());
        Eq(job, snapshot.Job);
        Eq(30, snapshot.Level, "shared progression");
        var crystal = snapshot.Slots.Single(v => v.ItemId == 4543);
        Eq(1, crystal.Quantity);
        Eq(job == "MNK", crystal.Container == 1000 && crystal.Slot == 13, "soul slot");
        return crystal;
    }
    var report = Op();
    var equip = Op();
    var remove = Op();
    InventoryRequest putOn;
    var takeOff = Req("move", 1000, 13, 3400, 0);
    using (var service = Open())
    {
        service.CreateCharacter(Op(), "PGL");
        service.GrantCareerExperience(Op(), "PGL", Enumerable.Range(1, 29).Sum(RunService.CareerExperienceToNext));
        service.QuestGrant(Op(), [66103, 66049]);
        True(service.QuestAccept(Op(), quest.Id, quest.IssuerNpc).Accepted, "accept");
        True(service.QuestTalk(Op(), quest.Id, quest.ReceiverNpc).Accepted, "talk");
        True(!service.GetInventorySnapshot(Op()).Slots.Any(v => v.ItemId == 4543), "no early grant");
        var done = service.QuestComplete(report, quest.Id, quest.ReceiverNpc, -1);
        True(done.Accepted && done.Cleared && done.CompleteFlag, "report " + done.Reason);
        True(done.Reward!.Changed.Any(v => v.ItemId == 4543 && v.Quantity == 1), "crystal in inventory delta");
        var career = service.GetCharacter("owner", "character").Career;
        True(career.QualifiedJobs.Contains("MNK") && career.UnlockedJobs.Contains("MNK"), "promotion recorded");
        Eq("completed", career.JobQuests[66597].Status);
        True(service.QuestComplete(report, quest.Id, quest.ReceiverNpc, -1).Accepted, "replay report");
        True(!service.QuestComplete(Op(), quest.Id, quest.ReceiverNpc, -1).Accepted, "no second turn-in");
        var at = Crystal(service, "PGL");
        putOn = Req("exchange", at.Container, at.Slot, 1000, 13);
        var blocked = service.PreviewSoulChange("owner", "character", putOn, true);
        True(!blocked.Result.Accepted && blocked.Result.Truth.Count > 0, "combat/duty restores slots");
        var preview = service.PreviewSoulChange("owner", "character", putOn, false);
        True(preview.Result.Accepted && preview.Job == "MNK", "preview target");
        Crystal(service, "PGL");
        var result = service.InventoryOperate(equip, putOn).Result;
        True(result.Accepted, "equip " + result.Reason);
        Crystal(service, "MNK");
    }
    using (var service = Open())
    {
        Crystal(service, "MNK");
        True(service.GetQuestSnapshot(Op()).Completed.Contains(66597), "persisted completion");
        True(service.InventoryOperate(equip, putOn).Result.Accepted, "replay equip after reload");
        Crystal(service, "MNK");
        True(service.InventoryOperate(remove, takeOff).Result.Accepted, "remove crystal");
        var at = Crystal(service, "PGL");
        Eq(3400, at.Container);
        Eq(0, at.Slot);
        True(service.InventoryOperate(equip, putOn).Result.Accepted, "old equipment receipt");
        Crystal(service, "PGL");
    }
    using (var service = Open())
    {
        Crystal(service, "PGL");
        True(service.InventoryOperate(remove, takeOff).Result.Accepted, "replay removal after reload");
        var at = Crystal(service, "PGL");
        True(service.InventoryOperate(Op(), Req("exchange", at.Container, at.Slot, 1000, 13)).Result.Accepted, "re-equip");
        Crystal(service, "MNK");
    }
});
Check("snapshot_seeds_starter_gear_persists_and_reloads", () =>
{
    var save = FreshSave("seed");
    using (var s = NewService(save))
    {
        s.CreateCharacter(Op(), "THM");
        var snap = s.GetInventorySnapshot(Op());
        Eq(2055, snap.Slots.Single(x => x.Container == 1000 && x.Slot == 0).ItemId); Eq(5, snap.Slots.Count(x => x.Container == 1000), "5 equipped");
        Eq("THM", snap.Job); Eq(0L, snap.Gil);
        True(snap.Slots.Any(x => x.Container == 2000 && x.Slot == 0 && x.ItemId == 1), "gil slot");
        Eq(5, snap.Equipped.Count); Eq("38655689605", snap.Equipped.Single(e => e.Slot == 0).MainModel, "weapon raw model u64");
    }
    using (var s2 = NewService(save))
    {
        var snap = s2.GetInventorySnapshot(Op());
        Eq(2055, snap.Slots.Single(x => x.Container == 1000 && x.Slot == 0).ItemId, "persisted");
        Eq(0, snap.Notes.Count, "not seeded twice");
    }
});
Check("coffer_full_crystal_stack_retry_is_not_duplicate", () =>
{
    const string flag = "OF_E27_LOOT_COFFERS";
    var previous = Environment.GetEnvironmentVariable(flag);
    try
    {
        foreach (var enabled in new[] { false, true })
        {
            Environment.SetEnvironmentVariable(flag, enabled ? "1" : null);
            using var s = NewService(FreshSave("coffer-full"), kit: true);
            s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
            True(s.GrantItem(Op(), 2, 9999).Result.Accepted);
            var host = new InventoryHost(s, _ => Op(), _ => {});
            Eq("stack-full", host.OnCofferItem(2, "same").Reason);
            Eq(enabled ? "stack-full" : "already-granted", host.OnCofferItem(2, "same").Reason);
            True(host.OnCofferItem(5594, "other").Accepted);
            Eq("already-granted", host.OnCofferItem(5594, "other").Reason);
        }
    }
    finally { Environment.SetEnvironmentVariable(flag, previous); }
});

Check("operations_persist_and_gil_is_career_gil", () =>
{
    var save = FreshSave("ops");
    using (var s = NewService(save, kit: true))
    {
        s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
        var g = s.GrantItem(Op(), 5594, 12); True(g.Result.Accepted, "grant");
        var mv = s.InventoryOperate(Op(), Req("move", 0, 0, 2, 5)); True(mv.Result.Accepted, "move");
        var gil = s.ChangeGil(Op(), 500); Eq(500L, gil.Gil); Eq(500L, s.GetCharacter("owner", "character").Career.Gil);
        var one = s.GrantItem(Op(), 1, 100); Eq(600L, one.Gil, "gil item adds to Career.Gil");
        var bad = s.InventoryOperate(Op(), Req("move", 2, 5, 2, 5)); True(!bad.Result.Accepted && bad.Result.Reason == "same-slot", "refusal is a result");
    }
    using (var s2 = NewService(save, kit: true))
    {
        var snap = s2.GetInventorySnapshot(Op());
        Eq(12, snap.Slots.Single(x => x.Container == 2 && x.Slot == 5).Quantity, "moved stack persisted"); Eq(600L, snap.Gil);
    }
});
Check("equip_and_unequip_through_the_service_keep_the_rules_equipment_in_step", () =>
{
    var save = FreshSave("equip");
    using var s = NewService(save);
    s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
    Eq("item.2055", s.GetCharacter("owner", "character").Career.Equipment["weapon"], "a new inventory adds the starter weapon to the rules");
    var un = s.InventoryOperate(Op(), Req("move", 1000, 0, 3500, 10)); True(un.Result.Accepted, "unequip " + un.Result.Reason);
    True(!s.GetCharacter("owner", "character").Career.Equipment.ContainsKey("weapon"), "rules weapon cleared");
    var eq = s.InventoryOperate(Op(), Req("exchange", 3500, 10, 1000, 0));
    True(eq.Result.Accepted && eq.Result.EquippedChanged, "equip " + eq.Result.Reason);
    Eq("item.2055", s.GetCharacter("owner", "character").Career.Equipment["weapon"], "rules weapon follows");
    // an item the rules do not know (a TC head piece) is equipped on the client side only; the rules equipment is untouched
    var g = s.GrantItem(Op(), 14838, 1); var at = g.Result.Changed.Single(c => c.Primary);
    True(s.InventoryOperate(Op(), Req("exchange", at.Container, at.Slot, 1000, 2)).Result.Accepted, "head equipped");
    True(!s.GetCharacter("owner", "character").Career.Equipment.ContainsKey("head"), "unknown item not mirrored");
});
Check("equip_is_refused_as_a_result_during_a_non_field_run", () =>
{
    var save = FreshSave("run");
    using var s = NewService(save);
    s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
    var g = s.GrantItem(Op(), 2056, 1);
    var at = g.Result.Changed.Single(c => c.Primary);
    var build = s.Catalog.Builds.FirstOrDefault(b => b.Id.StartsWith("thm."))?.Id;
    if (build is null) { Console.WriteLine("  (no THM build in the catalog: skipped)"); return; }
    s.EnterRun(Op(), new DungeonDefinition("lane-test", 1, ["boss"]), build, 7);
    var r = s.InventoryOperate(Op(), Req("exchange", at.Container, at.Slot, 1000, 0));
    True(!r.Result.Accepted && r.Result.Reason == "career-change-during-run", "got " + r.Result.Reason);
    True(s.InventoryOperate(Op(), Req("move", at.Container, at.Slot, at.Container, at.Slot + 4)).Result.Accepted, "armoury moves still allowed in a run");
});
Check("enemy_loot_is_idempotent_stable_and_empty_without_a_table", () =>
{
    var save = FreshSave("loot");
    using var s = NewService(save);
    s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
    var none = s.GrantEnemyLoot(Op(), 999999, "k"); True(none.Result.Accepted && none.Loot!.Count == 0 && none.Result.Changed.Count == 0, "no table -> nothing");
    var total = 0;
    for (var i = 0; i < 400; i++)
    {
        var r = s.GrantEnemyLoot(Op(), 2, "kill-" + i);
        total += r.Loot!.Count;
        foreach (var d in r.Loot) True(loot.Candidates(2).Contains(d.ItemId), "from relation");
    }
    True(total > 20, "some kills dropped " + total);
    var op = Op(); var a = s.GrantEnemyLoot(op, 2, "kill-x"); var b = s.GrantEnemyLoot(op, 2, "kill-x");
    Eq(a.Loot!.Count, b.Loot!.Count, "replay of the same operation returns the same result");
});
Check("starter appearance and non-weapon moves with class change enabled", () =>
{
    var msg = new JsonObject { ["race"] = 8, ["tribe"] = 16, ["gender"] = 1 };
    True(InventoryHost.StarterAppearance(msg, false) is null);
    var look = InventoryHost.StarterAppearance(msg, true)!;
    Eq(8, look.RaceId); Eq(16, look.TribeId); Eq(1, look.Gender);
    msg["tribe"] = 1;
    True(InventoryHost.StarterAppearance(msg, true) is null);
    using var s = NewService(FreshSave("starter-receipt"));
    s.CreateCharacter(Op(), "THM", appearance: look);
    var host = new InventoryHost(s, _ => Op(), _ => {}) {
        SafeReceipt = true, ClassChange = _ => throw new Exception("body is not a weapon") };
    var slots = JsonSerializer.SerializeToNode(host.Sync())!["slots"]!.AsArray();
    var body = (int)slots.Single(x => (int)x!["c"]! == 1000 && (int)x["s"]! == 3)!["item"]!;
    True(starters.RaceClothes(8, 1).Contains(body));
    var probe = Op();
    var request = new InventoryRequest("move", 1000, 3, 1, body, 3202, 11);
    True(s.WeaponClassChangeTarget(probe, request, true) is null);
    True(s.WeaponClassChangeTarget(probe, request, true) is null);
    var move = new JsonObject { ["ctx"] = 1L, ["op"] = "move", ["srcC"] = 1000, ["srcS"] = 3,
        ["srcQ"] = 1, ["srcItem"] = body, ["dstC"] = 3202, ["dstS"] = 11 };
    var result = JsonSerializer.SerializeToNode(host.Operate(move))!;
    True((bool)result["accepted"]!, result.ToJsonString());
    Eq(false, (bool)JsonSerializer.SerializeToNode(host.Operate(move))!["accepted"]!);
});
Check("host_messages_have_the_shape_the_python_front_reads_and_are_written_for_the_contract_test", () =>
{
    var save = FreshSave("host");
    using var s = NewService(save, kit: true);
    var said = new List<string>();
    var host = new InventoryHost(s, w => new Operation("host-" + w + "-" + ++seq, "owner", "character"), said.Add);
    s.CreateCharacter(Op(), "THM");
    var dir = Path.Combine(tmpRoot, "contract"); Directory.CreateDirectory(dir);
    string Write(string name, object message) { var text = JsonSerializer.Serialize(message); File.WriteAllText(Path.Combine(dir, name + ".json"), text); return text; }
    var inv = JsonNode.Parse(Write("inv", host.Sync()))!;
    Eq("inv", (string?)inv["type"]); Eq("THM", (string?)inv["job"]); True(inv["slots"]!.AsArray().Count >= 6, "slots");
    var first = inv["slots"]!.AsArray()[0]!;
    True(first["c"] is not null && first["s"] is not null && first["item"] is not null && first["qty"] is not null && first["hq"] is not null && first["cond"] is not null, "slot keys");
    True(inv["equipped"]!.AsArray().Any(e => (int?)e!["slot"] == 0 && (string?)e["main"] == "38655689605"), "weapon model as decimal text");
    // the test-kit armoury piece: a body 2994 陸行鳥套裝 (blocks hands/legs) into the body slot via a client-shaped request
    var kitBody = inv["slots"]!.AsArray().First(x => (int?)x!["c"] == 3202);
    var req = new JsonObject { ["ctx"] = 0x10000002L, ["op"] = "exchange", ["srcC"] = 3202, ["srcS"] = (int?)kitBody!["s"], ["srcQ"] = 1, ["srcItem"] = (int?)kitBody!["item"], ["dstC"] = 1000, ["dstS"] = 3, ["dstQ"] = 0, ["dstItem"] = 0 };
    var ok = JsonNode.Parse(Write("inv-result-equip", host.Operate(req)))!;
    Eq(true, (bool?)ok["accepted"]); Eq(0x10000002L, (long?)ok["ctx"]); Eq(true, (bool?)ok["equippedChanged"]);
    True(ok["changed"]!.AsArray().Any(c => (bool?)c!["primary"] == false), "the displaced hands/legs are non-primary side effects: " + ok["changed"]);
    var bad = new JsonObject { ["ctx"] = 0x10000004L, ["op"] = "move", ["srcC"] = 0, ["srcS"] = 9, ["dstC"] = 0, ["dstS"] = 10 };
    var no = JsonNode.Parse(Write("inv-result-refused", host.Operate(bad)))!;
    Eq(false, (bool?)no["accepted"]); Eq("source-empty", (string?)no["reason"]); Eq(2, no["truth"]!.AsArray().Count);
    var gain = JsonNode.Parse(Write("inv-loot", host.TestGrant("grant 5594 3")!))!;
    Eq("grant", (string?)gain["source"]); Eq(3, (int?)gain["drops"]!.AsArray()[0]!["qty"]); True(gain["changed"]!.AsArray().Count == 1, "one slot");
    var gil = JsonNode.Parse(Write("inv-loot-gil", host.TestGrant("gil 250")!))!;
    Eq(250L, (long?)gil["gil"]); Eq(2000, (int?)gil["changed"]!.AsArray()[0]!["c"]);
    True(host.TestGrant("grant nonsense") is null && said.Any(x => x.Contains("usage")), "bad test aid is refused politely");
    var drops = 0;
    for (var i = 0; i < 300; i++) if (host.OnEnemyDefeated(2, "k" + i) is { } d) { drops++; if (drops == 1) Write("inv-loot-kill", d); }
    True(drops > 5, "kill loot happened " + drops);
    True(host.OnEnemyDefeated(2, "k1") is null, "the same kill key never pays twice");
    True(host.OnEnemyDefeated(999999, "none") is null, "no relation, no message");
});

Check("existing_career_equipment_migrates_into_the_inventory", () =>
{
    var save = FreshSave("migrate");
    using var s = NewService(save);
    s.CreateCharacter(Op(), "THM");
    s.GrantEquipment(Op(), "starter.thm.staff"); s.Equip(Op(), "weapon", "starter.thm.staff");
    s.GrantEquipment(Op(), "item.15133");
    var snap = s.GetInventorySnapshot(Op());
    Eq(2055, snap.Slots.Single(x => x.Container == 1000 && x.Slot == 0).ItemId, "legacy weapon id mapped");
    True(snap.Slots.Any(x => x.Container == 3300 && x.ItemId == 15133), "owned ring went to the armoury");
});

Console.WriteLine($"ITEMS CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string relative)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, relative))) return d.FullName;
    throw new Exception("project root not found from " + Directory.GetCurrentDirectory());
}
static string FindUpDir(string name)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (d.Name == name) return d.FullName;
    throw new Exception("no '" + name + "' directory above " + Directory.GetCurrentDirectory());
}
